"""Directory listing compression for STT."""

import re

# Patterns that indicate important lines that must never be dropped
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
    """Check if a line contains important signal that must be preserved."""
    return any(pattern.search(line) for pattern in IMPORTANT_PATTERNS)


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
        Compressed text with omitted lines replaced by a summary.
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
    omitted_count = 0
    in_omitted_block = False

    for i, line in enumerate(lines):
        if i in keep_indices:
            # Close any omitted block
            if in_omitted_block:
                output_lines.append(f"... {omitted_count} lines omitted ...")
                omitted_count = 0
                in_omitted_block = False
            output_lines.append(line)
        else:
            omitted_count += 1
            in_omitted_block = True

    # Close final omitted block if needed
    if in_omitted_block:
        output_lines.append(f"... {omitted_count} lines omitted ...")

    return "\n".join(output_lines)
