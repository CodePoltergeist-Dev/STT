"""Directory listing compression rule for STT."""

import re
from collections import Counter
from pathlib import PurePath

from stt.compress.base import CompressionRule
from stt.compress.registry import get_registry

# Patterns that indicate important lines that must never be dropped
# These match command output errors, NOT file names
IMPORTANT_PATTERNS = [
    re.compile(r"\berror\b", re.IGNORECASE),
    re.compile(r"\bfail(?:ed|ure)?\b", re.IGNORECASE),
    re.compile(r"\bexception\b", re.IGNORECASE),
    re.compile(r"\btraceback\b", re.IGNORECASE),
    re.compile(r"\bexit code:\s*\d+", re.IGNORECASE),
    re.compile(r"\bexited with status\s+\d+", re.IGNORECASE),
    re.compile(r"\bnon-zero\b", re.IGNORECASE),
    re.compile(r"\bpermission denied\b", re.IGNORECASE),
    re.compile(r"\bconnection (refused|timeout|error)\b", re.IGNORECASE),
]


def is_important_line(line: str) -> bool:
    """Check if a line contains important signal that must be preserved.

    Matches error/failure patterns in command output.
    Does NOT flag file names like 'error_handler.py'.
    """
    return any(pattern.search(line) for pattern in IMPORTANT_PATTERNS)


def _file_extension(path: str) -> str:
    """Extract file extension from a path, or 'no-ext' if none."""
    suffix = PurePath(path).suffix
    return suffix.lower()[1:] if suffix else "no-ext"


def _build_omitted_summary(omitted_lines: list[str]) -> str:
    """Build a summary line for omitted lines with total count and extension breakdown."""
    if not omitted_lines:
        return ""
    total = len(omitted_lines)
    ext_counts = Counter(_file_extension(line.strip()) for line in omitted_lines if line.strip())
    ext_summary = ", ".join(f"{ext}: {count}" for ext, count in sorted(ext_counts.items()))
    return f"... {total} lines omitted ({ext_summary}) ..."


class DirListingRule(CompressionRule):
    """Compression rule for directory listing commands (ls, dir, tree)."""

    @property
    def command_names(self) -> tuple[str, ...]:
        return ("ls", "dir", "tree")

    def compress(self, command: str, output: str, **kwargs) -> str:
        """Compress directory listing output."""
        threshold = kwargs.get("threshold", 20)
        keep = kwargs.get("keep", 10)
        return compress_dir_listing(output, threshold=threshold, keep=keep)


def compress_dir_listing(
    text: str,
    threshold: int = 20,
    keep: int = 10,
) -> str:
    """
    Compress directory listing output by keeping first/last N lines and a summary.

    Important lines (errors, failures, exceptions, non-zero exits) are always preserved
    in their original positions.

    Args:
        text: The directory listing text to compress.
        threshold: Minimum number of lines before compression kicks in.
        keep: Number of lines to keep at start and end.

    Returns:
        Compressed text with omitted lines replaced by a summary
        showing total omitted count and breakdown by file extension.
    """
    if not text:
        return ""

    lines = text.splitlines()

    # If under threshold, return as-is
    if len(lines) <= threshold:
        return text

    # Identify important lines that must be kept
    important_indices = {i for i, line in enumerate(lines) if is_important_line(line)}

    # Determine which indices to keep: first N, last N, and all important
    keep_start = set(range(min(keep, len(lines))))
    keep_end = set(range(max(0, len(lines) - keep), len(lines)))
    keep_indices = keep_start | keep_end | important_indices

    # Build output
    output_lines: list[str] = []
    omitted_block: list[str] = []

    for i, line in enumerate(lines):
        if i in keep_indices:
            # Close any omitted block
            if omitted_block:
                output_lines.append(_build_omitted_summary(omitted_block))
                omitted_block = []
            output_lines.append(line)
        else:
            omitted_block.append(line)

    # Close final omitted block if needed
    if omitted_block:
        output_lines.append(_build_omitted_summary(omitted_block))

    return "\n".join(output_lines)


# Register the rule on module import
get_registry().register(DirListingRule())
