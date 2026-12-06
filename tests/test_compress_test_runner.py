"""Tests for pytest and jest compression."""

import sys
from pathlib import Path

import pytest

from stt.compress.test_runner import (
    JestRule,
    PytestRule,
    compress_jest,
    compress_pytest,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _read_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


@pytest.fixture
def fresh_compress_jest():
    """Force fresh import of compress_jest to avoid pytest module caching."""
    for mod in list(sys.modules.keys()):
        if "stt" in mod:
            del sys.modules[mod]
    from stt.compress.test_runner import compress_jest as fresh_compress_jest

    return fresh_compress_jest


class TestOmissionNotices:
    """Regression tests: every compression rule must emit a visible omission notice."""

    def test_dir_listing_omission_notice(self):
        from stt.compress.dir_listings import compress_dir_listing

        lines = [f"file_{i}.txt" for i in range(50)]
        output = "\n".join(lines)
        result = compress_dir_listing(output, threshold=20, keep=5)
        assert "omitted" in result.lower()
        assert "lines omitted" in result.lower()

    def test_git_diff_omission_notice(self):
        from stt.compress.git_diff import compress_git_diff

        # Create a large diff with many context lines
        diff = "diff --git a/file.txt b/file.txt\n"
        diff += "--- a/file.txt\n+++ b/file.txt\n"
        diff += "@@ -1,100 +1,100 @@\n"
        for i in range(100):
            diff += f" line {i}\n"
        for i in range(100, 200):
            diff += f"+added line {i}\n"
        result = compress_git_diff(diff, threshold=30, keep=5)
        assert "omitted" in result.lower()

    def test_pytest_omission_notice(self):
        lines = [f"test_foo.py::test_{i} PASSED" for i in range(50)]
        output = "============================= test session starts =============================\n"
        output += "collected 50 items\n\n"
        output += "\n".join(lines)
        output += "\n\n========================= 50 passed in 0.45s ========================="
        result = compress_pytest(output, command="pytest -v", threshold=20, keep=5)
        assert "omitted" in result.lower()
        assert "lines omitted" in result.lower() or "test lines omitted" in result.lower()

    def test_jest_omission_notice(self):
        lines = [f"  ✓ test {i}" for i in range(1, 51)]
        output = "PASS  test/foo.test.js\n" + "\n".join(lines)
        output += (
            "\n\nTest Suites: 1 passed, 1 total\nTests: 50 passed, 50 total\n"
            "Snapshots: 0 total\nTime: 1.234s"
        )
        result = compress_jest(output, command="jest", threshold=20, keep=5)
        assert "omitted" in result.lower()
        assert "lines omitted" in result.lower() or "test lines omitted" in result.lower()


class TestCompressPytest:
    """Tests for compress_pytest function."""

    def test_empty_input(self):
        """Empty input returns empty output."""
        assert compress_pytest("") == ""

    def test_small_output_kept_as_is(self):
        """Small output under threshold kept as-is."""
        output = "1 passed in 0.01s"
        assert compress_pytest(output, threshold=20) == output

    def test_passes_through_non_pytest(self):
        """Non-pytest output passes through unchanged."""
        output = "some other command output\nwith multiple lines"
        assert compress_pytest(output, command="some-command") == output

    def test_real_pytest_passing_compressed(self):
        """Real passing pytest output compressed heavily."""
        fixture = _read_fixture("pytest_passing.txt")
        output = compress_pytest(fixture, threshold=10, keep=3)
        # Should keep header and summary, collapse passing dots
        assert "test session starts" in output
        assert "100 passed in 0.45s" in output
        assert "omitted" in output.lower()

    def test_real_pytest_failing_keeps_failures(self):
        """Real failing pytest output keeps all failure details."""
        fixture = _read_fixture("pytest_failing.txt")
        output = compress_pytest(fixture, threshold=10, keep=3)
        # Should keep all failure details
        assert "FAILURES" in output
        assert "test_fail_1" in output
        assert "assert 1 == 2" in output
        assert "test_fail_2" in output
        assert "assert 1 == 5" in output
        assert "test_error" in output
        assert "ValueError: something went wrong" in output
        assert "test_zero_div" in output
        assert "ZeroDivisionError: division by zero" in output
        assert "short test summary info" in output
        assert "4 failed, 96 passed" in output

    def test_keeps_assertion_messages(self):
        """Assertion failure messages are preserved."""
        output = """============================= test session starts =============================
collected 5 items

test_foo.py F....

================================== FAILURES ===================================
______________________________ test_fail ____________________________________
    def test_fail():
>       assert 1 == 2, "one does not equal two"
E       AssertionError: one does not equal two
E       assert 1 == 2

test_foo.py:3: AssertionError
========================= short test summary info ===========================
FAILED test_foo.py::test_fail - one does not equal two
========================= 1 failed, 4 passed in 0.12s =========================
"""
        result = compress_pytest(output, threshold=10)
        assert "one does not equal two" in result
        assert "assert 1 == 2" in result

    def test_keeps_tracebacks(self):
        """Full tracebacks are preserved for failures."""
        output = """============================= test session starts =============================
collected 1 item

test_foo.py F

================================== FAILURES ===================================
______________________________ test_fail ____________________________________
    def test_fail():
        x = helper()
>       assert x == 2
E       AssertionError: assert 1 == 2

test_foo.py:4: AssertionError
========================= short test summary info ===========================
FAILED test_foo.py::test_fail - assert 1 == 2
========================= 1 failed in 0.12s =========================
"""
        result = compress_pytest(output, threshold=10)
        assert "x = helper()" in result
        assert "assert x == 2" in result

    def test_keeps_errors_and_exceptions(self):
        """Errors and exceptions with tracebacks are preserved."""
        output = """============================= test session starts =============================
collected 2 items

test_foo.py E.

================================== ERRORS ===================================
______________________________ test_error ___________________________________
    def test_error():
>       raise ValueError("something went wrong")
E       ValueError: something went wrong

test_foo.py:3: ValueError
========================= short test summary info ===========================
ERROR test_foo.py::test_error - ValueError: something went wrong
========================= 1 error, 1 passed in 0.12s =========================
"""
        result = compress_pytest(output, threshold=10)
        assert "ERRORS" in result
        assert "ValueError: something went wrong" in result
        assert "raise ValueError" in result

    def test_keeps_collection_errors(self):
        """Collection errors are preserved."""
        output = """============================= test session starts =============================
ERROR collecting test_foo.py
ImportError while importing test module 'test_foo.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
ImportError: No module named 'missing_module'
========================= 1 error in 0.12s =========================
"""
        result = compress_pytest(output, threshold=10)
        assert "ERROR collecting" in result
        assert "ImportError" in result
        assert "No module named 'missing_module'" in result

    def test_keeps_warnings_summary(self):
        """Warnings summary is preserved."""
        output = """============================= test session starts =============================
collected 2 items

test_foo.py ..

============================= warnings summary =============================
test_foo.py:1: DeprecationWarning: deprecated
test_foo.py:2: UserWarning: something
========================= 2 passed, 2 warnings in 0.12s =========================
"""
        result = compress_pytest(output, threshold=10)
        assert "warnings summary" in result
        assert "DeprecationWarning" in result
        assert "UserWarning" in result

    def test_verbose_mode_compressed(self):
        """Verbose mode output with test names is compressed."""
        # Many passing tests with verbose names (pytest -v outputs "PASSED" in uppercase)
        lines = [f"test_foo.py::test_{i} PASSED" for i in range(50)]
        output = "============================= test session starts =============================\n"
        output += "collected 50 items\n\n"
        output += "\n".join(lines)
        output += "\n\n========================= 50 passed in 0.45s ========================="

        result = compress_pytest(output, command="pytest -v", threshold=20, keep=5)
        assert "test_foo.py::test_0 PASSED" in result
        assert "test_foo.py::test_49 PASSED" in result
        assert "omitted" in result.lower()
        # Middle tests should be compressed
        assert "test_foo.py::test_25 PASSED" not in result

    def test_mixed_pass_fail_verbose(self):
        """Mixed pass/fail in verbose mode keeps failures."""
        lines = [
            "test_foo.py::test_0 PASSED",
            "test_foo.py::test_1 FAILED",
            "test_foo.py::test_2 PASSED",
            "test_foo.py::test_3 FAILED",
            "test_foo.py::test_4 PASSED",
        ]
        output = "============================= test session starts =============================\n"
        output += "collected 5 items\n\n"
        output += "\n".join(lines)
        output += (
            "\n\n========================= 2 failed, 3 passed in 0.45s ========================="
        )

        result = compress_pytest(output, threshold=10)
        # All failures should be kept
        assert "test_foo.py::test_1 FAILED" in result
        assert "test_foo.py::test_3 FAILED" in result
        # Some passes may be compressed
        assert "2 failed, 3 passed" in result


class TestCompressJest:
    """Tests for compress_jest function."""

    def test_empty_input(self, fresh_compress_jest):
        """Empty input returns empty output."""
        assert fresh_compress_jest("") == ""

    def test_small_output_kept_as_is(self, fresh_compress_jest):
        """Small output under threshold kept as-is."""
        output = "PASS  test/foo.test.js\n  ✓ test passes (5ms)"
        assert fresh_compress_jest(output, threshold=20) == output

    def test_passes_through_non_jest(self, fresh_compress_jest):
        """Non-jest output passes through unchanged."""
        output = "some other command output\nwith multiple lines"
        assert fresh_compress_jest(output, command="some-command") == output

    def test_jest_passing_compressed(self, fresh_compress_jest):
        """Jest passing output compressed."""
        lines = [f"  ✓ test {i}" for i in range(1, 51)]
        output = "PASS  test/foo.test.js\n" + "\n".join(lines)
        output += (
            "\n\nTest Suites: 1 passed, 1 total\nTests: 50 passed, 50 total\n"
            "Snapshots: 0 total\nTime: 1.234s"
        )

        result = fresh_compress_jest(output, command="jest", threshold=20, keep=5)
        assert "PASS" in result
        assert "test 1" in result
        assert "test 50" in result
        assert "omitted" in result.lower()
        assert "Test Suites: 1 passed" in result
        assert "Tests: 50 passed" in result

    def test_jest_failing_keeps_failures(self, fresh_compress_jest):
        """Jest failing output keeps failure details."""
        output = """PASS  test/bar.test.js
  ✓ test passes

FAIL  test/foo.test.js
  ✕ test fails
    ● test fails › expected 1 to equal 2

    expect(received).toBe(expected)

    Expected: 2
    Received: 1

      2 | test('test fails', () => {
      3 |   expect(1).toBe(2)
      4 | })

    at Object.<anonymous> (test/foo.test.js:3)

Test Suites: 1 failed, 1 passed, 2 total
Tests: 1 failed, 1 passed, 2 total
Snapshots: 0 total
Time: 1.234s
"""
        result = fresh_compress_jest(output, threshold=10)
        assert "FAIL" in result
        assert "expected 1 to equal 2" in result
        assert "Expected: 2" in result
        assert "Received: 1" in result
        assert "at Object.<anonymous>" in result
        assert "Test Suites: 1 failed" in result

    def test_jest_error_kept(self, fresh_compress_jest):
        """Jest test errors are kept."""
        output = """FAIL  test/foo.test.js
  ✕ test throws error
    ● test throws error › TypeError: Cannot read property of undefined

      2 | test('test throws error', () => {
      3 |   undefined.foo()
      4 | })

Test Suites: 1 failed, 1 total
Tests: 1 failed, 1 total
Snapshots: 0 total
Time: 1.234s
"""
        result = fresh_compress_jest(output, threshold=10)
        assert "TypeError" in result
        assert "Cannot read property" in result
        assert "undefined.foo()" in result


class TestPytestRule:
    """Tests for the PytestRule implementation."""

    def test_command_names(self):

        rule = PytestRule()
        assert "pytest" in rule.command_names
        assert "python -m pytest" in rule.command_names

    def test_matches_pytest(self):

        rule = PytestRule()
        assert rule.matches_command("pytest")
        assert rule.matches_command("pytest -v")
        assert rule.matches_command("pytest tests/")
        assert rule.matches_command("python -m pytest")
        assert rule.matches_command("python -m pytest -v")

    def test_does_not_match_other(self):

        rule = PytestRule()
        assert not rule.matches_command("jest")
        assert not rule.matches_command("python -m unittest")
        assert not rule.matches_command("npm test")


class TestJestRule:
    """Tests for the JestRule implementation."""

    def test_command_names(self):

        rule = JestRule()
        assert "jest" in rule.command_names
        assert "npx jest" in rule.command_names

    def test_matches_jest(self):

        rule = JestRule()
        assert rule.matches_command("jest")
        assert rule.matches_command("jest --watch")
        assert rule.matches_command("npx jest")
        assert rule.matches_command("npx jest --coverage")

    def test_does_not_match_other(self):

        rule = JestRule()
        assert not rule.matches_command("pytest")
        assert not rule.matches_command("npm test")
        assert not rule.matches_command("yarn test")
