"""Test runner (pytest, jest) compression rule for STT."""

import re
from typing import Final

from stt.compress.base import CompressionRule
from stt.compress.dir_listings import is_important_line
from stt.compress.registry import get_registry

# Patterns for pytest output that must always be kept
PYTEST_KEEP_PATTERNS: Final = [
    # Failure/error headers
    re.compile(r"^_{3,} (FAILURES|ERRORS) _{3,}"),
    re.compile(r"^_{3,} (.*?) _{3,}"),
    # Test status lines (PASSED, FAILED, ERROR, SKIPPED, XFAIL, XPASS)
    re.compile(r"^(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s"),
    # Assertion failures
    re.compile(r"^E\s+"),
    # Traceback lines
    re.compile(r"^_{2,}\s"),
    re.compile(r"^\s+File\s+", re.MULTILINE),
    re.compile(r"^\s+[A-Z][a-zA-Z]+Error:"),
    re.compile(r"^\s+[A-Z][a-zA-Z]+Exception:"),
    re.compile(r"^\s+assert\s"),
    # Short test summary
    re.compile(r"^=+ short test summary info =+"),
    re.compile(r"^FAILED\s+"),
    re.compile(r"^ERROR\s+"),
    re.compile(r"^PASSED\s+"),
    # Final summary line
    re.compile(r"^=+ \d+ (passed|failed|error|skipped|xfailed|xpassed).* =+"),
    re.compile(r"^=+ \d+ (passed|failed|error|skipped|xfailed|xpassed).* in .* =+"),
    # Collection errors
    re.compile(r"^ERROR collecting"),
    re.compile(r"^ImportError"),
    re.compile(r"^ModuleNotFoundError"),
    # Warnings summary
    re.compile(r"^=+ warnings summary =+"),
    # Session start/end
    re.compile(r"^=+ test session starts =+"),
]

# Patterns for jest output that must always be kept
JEST_KEEP_PATTERNS: Final = [
    # Test suite results (PASS/FAIL headers)
    re.compile(r"^\s*(PASS|FAIL)\s+"),
    # Test status - only keep FAIL (✕) marks, not PASS (✓) marks in the middle
    re.compile(r"^\s*✕\s"),
    # Failure details
    re.compile(r"^\s*●\s"),
    re.compile(r"^\s*at\s"),
    re.compile(r"^\s+expect\(\)"),
    re.compile(r"^\s+Received:"),
    re.compile(r"^\s+Expected:"),
    re.compile(r"^\s+\d+\s+\|\s"),  # Source code lines with line numbers
    re.compile(r"^\s+at\s"),  # Stack trace lines
    # Summary
    re.compile(r"^Test Suites:"),
    re.compile(r"^Tests:"),
    re.compile(r"^Snapshots:"),
    re.compile(r"^Time:"),
    re.compile(r"^Ran all test suites"),
]


def _is_keep_line(line: str, keep_patterns: list[re.Pattern]) -> bool:
    """Check if a test runner line must be kept."""
    # Check error/failure patterns first (from dir_listings)
    if is_important_line(line):
        return True
    # Check test-specific patterns
    return any(pattern.search(line) for pattern in keep_patterns)


def _parse_pytest_sections(text: str) -> list[tuple[str, list[str]]]:
    """Parse pytest output into sections.

    Returns list of (section_name, lines) tuples.
    """
    lines = text.splitlines()
    sections = []
    current_section = "header"
    current_lines = []

    for line in lines:
        # Detect section transitions - check collected FIRST
        if line.strip().startswith("collected ") and " items" in line:
            # Collected line
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = "collecting"
            current_lines = [line]
        elif line.startswith("============================="):
            if "test session starts" in line:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "session_start"
                current_lines = [line]
            elif "FAILURES" in line or "ERRORS" in line:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "failures"
                current_lines = [line]
            elif "short test summary info" in line:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "summary"
                current_lines = [line]
            elif "warnings summary" in line:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "warnings"
                current_lines = [line]
            elif re.match(r"^=+ \d+ (passed|failed|error|skipped|xfailed|xpassed)", line):
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "final_summary"
                current_lines = [line]
            else:
                current_lines.append(line)
        elif line.startswith("----------"):
            # Sub-section headers within failures
            current_lines.append(line)
        test_run_sections = ("test_run", "failures", "summary", "warnings", "final_summary")
        verbose_pattern = r"^\s*(test_.*\.py|tests/.*\.py)::"
        verbose_status = ("PASSED", "FAILED", "ERROR", "SKIPPED", "XFAIL", "XPASS")
        if re.match(verbose_pattern, line) and any(s in line.upper() for s in verbose_status):
            # Verbose mode test lines
            if current_section not in test_run_sections:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "test_run"
                current_lines = [line]
            else:
                current_lines.append(line)
        elif re.match(r"^\s*(test_.*\.py|tests/.*\.py)\s+[.FsxX]+", line):
            # Dot format test lines (non-verbose)
            if current_section not in test_run_sections:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "test_run"
                current_lines = [line]
            else:
                current_lines.append(line)
        final_summary_pattern = r"^=+ \d+ (passed|failed|error|skipped|xfailed|xpassed)"
        is_final_summary = not line.strip() or re.match(final_summary_pattern, line)
        if current_section == "test_run" and is_final_summary:
            # Empty line or final summary line during test_run - start new section
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = "final_summary" if re.match(r"^=+ \d+", line) else "test_run"
            current_lines = [line] if line.strip() else []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_section, current_lines))

    return sections


def _compress_pytest_section(section_name: str, lines: list[str], keep: int = 5) -> list[str]:
    """Compress a single pytest section."""
    if not lines:
        return []

    # For header/collection/session_start - compress
    if section_name in ("header", "collecting", "session_start"):
        if len(lines) <= keep * 2:
            return lines
        return lines[:keep] + [f"... {len(lines) - keep * 2} lines omitted ..."] + lines[-keep:]

    # For test execution lines (dots, F, E, s, x, X or verbose mode PASSED/FAILED)
    if section_name == "test_run":
        # Keep first and last N lines, plus any non-passing indicators
        keep_indices = set()
        for i, line in enumerate(lines):
            starts_with_failure = line.startswith(("F", "E", "s", "x", "X"))
            contains_failure = "FAILED" in line or "ERROR" in line
            is_failure = starts_with_failure or contains_failure
            if i < keep or i >= len(lines) - keep or is_failure:
                keep_indices.add(i)

        # If few lines would be omitted, don't compress
        omitted_count = len(lines) - len(keep_indices)
        if omitted_count <= keep:
            return lines

        output = []
        omitted = []
        for i, line in enumerate(lines):
            if i in keep_indices:
                if omitted:
                    output.append(f"... {len(omitted)} test lines omitted ...")
                    omitted = []
                output.append(line)
            else:
                omitted.append(line)
        if omitted:
            output.append(f"... {len(omitted)} test lines omitted ...")
        return output

    # For failures/errors/summary - keep everything (they're already small)
    if section_name in ("failures", "summary", "warnings", "final_summary", "errors"):
        return lines

    return lines


def _parse_jest_sections(text: str) -> list[tuple[str, list[str]]]:
    """Parse jest output into sections."""
    lines = text.splitlines()
    sections = []
    current_section = "header"
    current_lines = []
    summary_count = 0

    for line in lines:
        # Check for summary lines FIRST (they take priority)
        summary_prefixes = ("Test Suites:", "Tests:", "Snapshots:", "Time:")
        if any(line.startswith(p) for p in summary_prefixes):
            if current_section != "summary":
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "summary"
                summary_count = 0
                current_lines = [line]
            else:
                current_lines.append(line)
            summary_count += 1
            # After 4 summary lines, we're done with summary
            if summary_count >= 4:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "footer"
                current_lines = []
            continue

        # Footer
        if line.startswith("Ran all test suites"):
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = "footer"
            current_lines = [line]
            continue

        # Test suite header
        if re.match(r"^\s*(PASS|FAIL)\s+", line):
            if current_section not in ("test_run", "summary", "footer"):
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = "test_run"
            current_lines.append(line)
            continue

        # Test run content (only if we're already in test_run)
        if current_section == "test_run":
            current_lines.append(line)
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_section, current_lines))

    return sections


def _compress_jest_section(section_name: str, lines: list[str], keep: int = 5) -> list[str]:
    """Compress a single jest section."""
    if not lines:
        return []

    if section_name in ("header",):
        if len(lines) <= keep * 2:
            return lines
        return lines[:keep] + [f"... {len(lines) - keep * 2} lines omitted ..."] + lines[-keep:]

    if section_name == "test_run":
        if len(lines) <= keep * 2:
            return lines

        # Keep: PASS/FAIL suite headers, failure details (●, at, expect, Expected, Received)
        keep_indices = set()
        for i, line in enumerate(lines):
            is_suite_header = re.match(r"^\s*(PASS|FAIL)\s+", line)
            is_failure_detail = "✕" in line or "●" in line
            is_keep_pattern = any(p.search(line) for p in JEST_KEEP_PATTERNS)
            should_keep = (
                i < keep
                or i >= len(lines) - keep
                or is_suite_header
                or is_failure_detail
                or is_keep_pattern
            )
            if should_keep:
                keep_indices.add(i)

        # Only skip compression if very few lines would be omitted (<= keep)
        omitted_count = len(lines) - len(keep_indices)
        if omitted_count <= keep:
            return lines

        output = []
        omitted = []
        for i, line in enumerate(lines):
            if i in keep_indices:
                if omitted:
                    output.append(f"... {len(omitted)} test lines omitted ...")
                    omitted = []
                output.append(line)
            else:
                omitted.append(line)
        if omitted:
            output.append(f"... {len(omitted)} test lines omitted ...")
        return output

    # Summary/footer - keep everything
    if section_name in ("summary", "footer"):
        return lines

    return lines


def compress_pytest(
    text: str,
    command: str = "",
    threshold: int = 20,
    keep: int = 5,
) -> str:
    """
    Compress pytest output.

    Keeps:
    - All failures, errors, and their tracebacks
    - Assertion messages
    - Short test summary info
    - Final summary line
    - Session start header
    - Collection errors

    Collapses:
    - Long sequences of passing test dots
    - Repeated passing test names in verbose mode

    Args:
        text: The pytest output to compress.
        command: The command that produced the output.
        threshold: Minimum number of lines before compression kicks in.
        keep: Number of lines to keep at start/end of passing sequences.

    Returns:
        Compressed text.
    """
    if not text:
        return ""

    lines = text.splitlines()
    if len(lines) <= threshold:
        return text

    # Check if it's pytest output
    is_pytest = (
        "pytest" in command.lower()
        or any("pytest" in line.lower() for line in lines[:10])
        or any("test session starts" in line for line in lines[:10])
        or any(line.strip().startswith("collected ") and " items" in line for line in lines[:10])
    )
    if not is_pytest:
        return text

    sections = _parse_pytest_sections(text)

    output = []
    for section_name, section_lines in sections:
        compressed = _compress_pytest_section(section_name, section_lines, keep=keep)
        output.extend(compressed)

    return "\n".join(output)


def compress_jest(
    text: str,
    command: str = "",
    threshold: int = 20,
    keep: int = 5,
) -> str:
    """
    Compress jest output.

    Keeps:
    - All failing test details
    - Assertion messages
    - Summary lines (Test Suites, Tests, Snapshots, Time)
    - Stack traces for failures

    Collapses:
    - Long sequences of passing test checkmarks
    - Repeated passing test names

    Args:
        text: The jest output to compress.
        command: The command that produced the output.
        threshold: Minimum number of lines before compression kicks in.
        keep: Number of lines to keep at start/end of passing sequences.

    Returns:
        Compressed text.
    """
    if not text:
        return ""

    lines = text.splitlines()
    if len(lines) <= threshold:
        return text

    # Check if it's jest output
    is_jest = (
        "jest" in command.lower()
        or any(
            "PASS" in line or "FAIL" in line or "✓" in line or "✕" in line for line in lines[:15]
        )
        or any(line.startswith("Test Suites:") or line.startswith("Tests:") for line in lines)
    )
    if not is_jest:
        return text

    sections = _parse_jest_sections(text)

    output = []
    for section_name, section_lines in sections:
        compressed = _compress_jest_section(section_name, section_lines, keep=keep)
        output.extend(compressed)

    return "\n".join(output)


class PytestRule(CompressionRule):
    """Compression rule for pytest command."""

    @property
    def command_names(self) -> tuple[str, ...]:
        return ("pytest", "python -m pytest")

    def matches_command(self, command: str) -> bool:
        parts = command.strip().split()
        if not parts:
            return False
        is_pytest = parts[0] == "pytest"
        is_python_m_pytest = (
            len(parts) >= 3 and parts[0] == "python" and parts[1] == "-m" and parts[2] == "pytest"
        )
        return is_pytest or is_python_m_pytest

    def compress(self, command: str, output: str, **kwargs) -> str:
        threshold = kwargs.get("threshold", 20)
        keep = kwargs.get("keep", 5)
        return compress_pytest(output, command, threshold=threshold, keep=keep)


class JestRule(CompressionRule):
    """Compression rule for jest command."""

    @property
    def command_names(self) -> tuple[str, ...]:
        return ("jest", "npx jest")

    def matches_command(self, command: str) -> bool:
        parts = command.strip().split()
        if not parts:
            return False
        return parts[0] == "jest" or (len(parts) >= 2 and parts[0] == "npx" and parts[1] == "jest")

    def compress(self, command: str, output: str, **kwargs) -> str:
        threshold = kwargs.get("threshold", 20)
        keep = kwargs.get("keep", 5)
        return compress_jest(output, command, threshold=threshold, keep=keep)


# Register the rules on module import
get_registry().register(PytestRule())
get_registry().register(JestRule())
