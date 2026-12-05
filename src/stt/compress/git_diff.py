"""Git diff and git status compression rule for STT."""

import re

from stt.compress.base import CompressionRule
from stt.compress.dir_listings import is_important_line
from stt.compress.registry import get_registry

# Patterns for git diff elements that must always be kept
GIT_DIFF_KEEP_PATTERNS = [
    # Hunk headers
    re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@"),
    # Changed lines (additions/deletions)
    re.compile(r"^[+-]"),
    # Binary file notices
    re.compile(r"^Binary files\s", re.IGNORECASE),
    # Rename/copy info
    re.compile(r"^(?:rename|copy)\s+(?:from|to)\s", re.IGNORECASE),
    re.compile(r"^similarity\s+index\s", re.IGNORECASE),
    # New/deleted file markers
    re.compile(r"^new\s+file\s+mode\s", re.IGNORECASE),
    re.compile(r"^deleted\s+file\s+mode\s", re.IGNORECASE),
    # Mode changes
    re.compile(r"^(?:old|new)\s+mode\s", re.IGNORECASE),
    # File headers
    re.compile(r"^diff\s+--git\s", re.IGNORECASE),
    re.compile(r"^---", re.IGNORECASE),
    re.compile(r"^\+\+\+", re.IGNORECASE),
    # Index lines
    re.compile(r"^index\s+[0-9a-f]+\.\.[0-9a-f]+", re.IGNORECASE),
    # Git status prefixes
    re.compile(r"^\s*[MADRCU??]\s"),
    re.compile(r"^\s*\?\?"),
]

# Pattern to detect very large generated/lock files
LOCK_FILE_PATTERNS = [
    re.compile(r"package-lock\.json$", re.IGNORECASE),
    re.compile(r"yarn\.lock$", re.IGNORECASE),
    re.compile(r"pnpm-lock\.yaml$", re.IGNORECASE),
    re.compile(r"composer\.lock$", re.IGNORECASE),
    re.compile(r"Cargo\.lock$", re.IGNORECASE),
    re.compile(r"go\.sum$", re.IGNORECASE),
    re.compile(r"\.min\.(js|css)$", re.IGNORECASE),
    re.compile(r"^vendor/", re.IGNORECASE),
    re.compile(r"^dist/", re.IGNORECASE),
    re.compile(r"^build/", re.IGNORECASE),
]


def _is_lock_file(filepath: str) -> bool:
    """Check if a file path matches known lock/generated file patterns."""
    return any(pattern.search(filepath) for pattern in LOCK_FILE_PATTERNS)


def _is_keep_line(line: str) -> bool:
    """Check if a git diff line must be kept (changed line, hunk header, etc.)."""
    # Check error/failure patterns first (from dir_listings)
    if is_important_line(line):
        return True
    # Check git-specific patterns
    return any(pattern.match(line) for pattern in GIT_DIFF_KEEP_PATTERNS)


def _parse_git_diff_files(diff_text: str) -> list[dict]:
    """Parse git diff into file sections.

    Returns list of dicts with keys: 'header', 'lines', 'is_lock_file',
    'filepath', 'plus_count', 'minus_count'
    """
    if not diff_text.strip():
        return []

    lines = diff_text.splitlines()
    files = []
    current_file = {"header": [], "lines": [], "is_lock_file": False}
    in_file = False

    for line in lines:
        # Check for new file diff header
        if line.startswith("diff --git "):
            # Save previous file if exists
            if in_file and current_file["lines"]:
                # Count +/- lines for summary (exclude --- and +++ header lines)
                plus_count = sum(
                    1
                    for line in current_file["lines"]
                    if line.startswith("+") and not line.startswith("+++")
                )
                minus_count = sum(
                    1
                    for line in current_file["lines"]
                    if line.startswith("-") and not line.startswith("---")
                )
                current_file["plus_count"] = plus_count
                current_file["minus_count"] = minus_count
                files.append(current_file)
            # Start new file
            current_file = {"header": [line], "lines": [], "is_lock_file": False}
            in_file = True
            # Extract file path from diff header
            match = re.search(r"diff\s+--git\s+a/(.+?)\s+b/", line)
            if match:
                filepath = match.group(1)
                current_file["is_lock_file"] = _is_lock_file(filepath)
                current_file["filepath"] = filepath
            else:
                current_file["filepath"] = ""
        elif in_file:
            current_file["lines"].append(line)

    # Don't forget the last file
    if in_file and current_file["lines"]:
        plus_count = sum(
            1
            for line in current_file["lines"]
            if line.startswith("+") and not line.startswith("+++")
        )
        minus_count = sum(
            1
            for line in current_file["lines"]
            if line.startswith("-") and not line.startswith("---")
        )
        current_file["plus_count"] = plus_count
        current_file["minus_count"] = minus_count
        files.append(current_file)

    return files


def _compress_file_diff(file_section: dict, keep: int = 5) -> list[str]:
    """Compress a single file's diff section.

    Returns list of output lines.
    """
    header = file_section["header"]
    lines = file_section["lines"]
    is_lock = file_section.get("is_lock_file", False)
    filepath = file_section.get("filepath", "")

    if not lines:
        return header

    # For lock files, always collapse to summary
    if is_lock and len(lines) > 20:
        return header + [f"... {len(lines)} lines omitted (lock file: {filepath}) ..."]

    # Identify lines that must be kept (patterns like +/-, @@, ---, +++, etc.)
    must_keep_indices = set()
    for i, line in enumerate(lines):
        if _is_keep_line(line):
            must_keep_indices.add(i)

    # Identify context lines (lines that don't match keep patterns)
    context_indices = [i for i in range(len(lines)) if i not in must_keep_indices]

    # If few context lines, just keep all
    if len(context_indices) <= keep * 2:
        return header + lines

    # Determine which context lines to keep: first N and last N context lines
    context_keep = set()
    context_keep.update(context_indices[:keep])
    context_keep.update(context_indices[-keep:])

    # Combine must-keep with context-keep
    keep_indices = must_keep_indices | context_keep

    # Build output
    output = list(header)
    omitted_block = []

    for i, line in enumerate(lines):
        if i in keep_indices:
            if omitted_block:
                output.append(_build_omitted_summary(omitted_block))
                omitted_block = []
            output.append(line)
        else:
            omitted_block.append(line)

    if omitted_block:
        output.append(_build_omitted_summary(omitted_block))

    return output


def _build_omitted_summary(omitted_lines: list[str]) -> str:
    """Build a summary line for omitted lines."""
    if not omitted_lines:
        return ""
    total = len(omitted_lines)
    return f"... {total} lines omitted ..."


def _build_omitted_files_summary(omitted_files: list[dict]) -> str:
    """Build a summary for omitted file diffs, listing each file with +/- counts."""
    if not omitted_files:
        return ""
    parts = []
    for f in omitted_files:
        filepath = f.get("filepath", "unknown")
        plus = f.get("plus_count", 0)
        minus = f.get("minus_count", 0)
        parts.append(f"  {filepath} (+{plus}/-{minus})")
    return "\n".join(["... omitted file diffs ..."] + parts + ["..."])


def compress_git_diff(
    text: str,
    command: str = "",
    threshold: int = 30,
    keep: int = 5,
) -> str:
    """
    Compress git diff or git status output.

    Keeps:
    - All hunk headers (@@ ... @@)
    - All changed lines (+ and -)
    - All file headers (diff --git, ---, +++)
    - Binary file notices
    - Rename/copy information
    - New/deleted file markers
    - Mode changes
    - Error/failure lines
    - First/last N lines of context

    Collapses:
    - Long unchanged context in large diffs
    - Very large lock/generated file diffs to one-line summary
    - Many file diffs: keeps first/last N file diffs, summarizes middle
      with every omitted file name and its +/- counts

    Args:
        text: The git diff or git status output to compress.
        command: The command that produced the output.
        threshold: Minimum number of lines before compression kicks in.
        keep: Number of context lines to keep at start and end of each file diff.

    Returns:
        Compressed text.
    """
    if not text:
        return ""

    # For git status, treat each line as a "file"
    if "status" in command.lower():
        lines = text.splitlines()
        if len(lines) <= threshold:
            return text

        # Keep important lines + first/last N
        important_indices = {i for i, line in enumerate(lines) if is_important_line(line)}
        keep_start = set(range(min(keep, len(lines))))
        keep_end = set(range(max(0, len(lines) - keep), len(lines)))
        keep_indices = keep_start | keep_end | important_indices

        output = []
        omitted = []
        for i, line in enumerate(lines):
            if i in keep_indices:
                if omitted:
                    output.append(f"... {len(omitted)} status lines omitted ...")
                    omitted = []
                output.append(line)
            else:
                omitted.append(line)
        if omitted:
            output.append(f"... {len(omitted)} status lines omitted ...")
        return "\n".join(output)

    # For git diff, parse by file
    total_lines = len(text.splitlines())
    if total_lines <= threshold:
        return text

    files = _parse_git_diff_files(text)
    if not files:
        return text

    # If many file diffs, compress across files too (keep first/last N files)
    if len(files) > keep * 2:
        file_keep = set()
        file_keep.update(range(min(keep, len(files))))
        file_keep.update(range(max(0, len(files) - keep), len(files)))

        output_parts = []
        omitted_files = []

        for idx, file_section in enumerate(files):
            if idx in file_keep:
                if omitted_files:
                    # Summarize omitted file diffs with each file's +/- counts
                    output_parts.append(_build_omitted_files_summary(omitted_files))
                    omitted_files = []
                compressed = _compress_file_diff(file_section, keep=keep)
                output_parts.extend(compressed)
            else:
                omitted_files.append(file_section)

        if omitted_files:
            output_parts.append(_build_omitted_files_summary(omitted_files))

        return "\n".join(output_parts)

    # Few file diffs - compress within each
    output_parts = []
    for file_section in files:
        compressed = _compress_file_diff(file_section, keep=keep)
        output_parts.extend(compressed)

    return "\n".join(output_parts)


class GitDiffRule(CompressionRule):
    """Compression rule for git diff and git status commands."""

    @property
    def command_names(self) -> tuple[str, ...]:
        return ("git",)

    def matches_command(self, command: str) -> bool:
        """Match only 'git diff' and 'git status' subcommands.

        Does NOT match:
        - Other git subcommands (log, push, commit, etc.)
        - GNU diff command
        - Bare 'status' command
        """
        parts = command.strip().split()
        if not parts:
            return False
        if parts[0] != "git":
            return False
        if len(parts) < 2:
            return False
        subcommand = parts[1]
        return subcommand in ("diff", "status")

    def compress(self, command: str, output: str) -> str:
        """Compress git diff or git status output."""
        return compress_git_diff(output, command)


# Register the rule on module import
get_registry().register(GitDiffRule())
