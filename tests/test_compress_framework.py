"""Tests for compression framework (base, registry, rule integration)."""

from stt.compress.base import FALLBACK_RULE, CompressionRule
from stt.compress.dir_listings import DirListingRule, is_important_line
from stt.compress.registry import CompressionRegistry, compress, get_registry


class TestCompressionRule:
    """Tests for the CompressionRule interface."""

    def test_interface_requires_command_names(self):
        """CompressionRule requires command_names property."""

        # Can't instantiate abstract class directly
        class IncompleteRule(CompressionRule):
            def compress(self, command: str, output: str) -> str:
                return output

        # Should fail if command_names not implemented
        try:
            IncompleteRule()
            raise AssertionError("Should have raised TypeError")
        except TypeError:
            pass

    def test_interface_requires_compress(self):
        """CompressionRule requires compress method."""

        class IncompleteRule(CompressionRule):
            @property
            def command_names(self) -> tuple[str, ...]:
                return ("test",)

        try:
            IncompleteRule()
            raise AssertionError("Should have raised TypeError")
        except TypeError:
            pass


class TestFallbackRule:
    """Tests for the fallback rule."""

    def test_fallback_returns_output_unchanged(self):
        """Fallback rule returns output unchanged."""
        rule = FALLBACK_RULE
        output = "some output\nwith multiple\nlines"
        assert rule.compress("unknown-command", output) == output

    def test_fallback_command_names_empty(self):
        """Fallback rule has empty command names."""
        assert FALLBACK_RULE.command_names == ()


class TestDirListingRule:
    """Tests for the DirListingRule implementation."""

    def test_command_names(self):
        """Rule handles ls, dir, tree commands."""
        rule = DirListingRule()
        assert rule.command_names == ("ls", "dir", "tree")

    def test_compress_delegates_to_function(self):
        """Rule's compress calls the compress_dir_listing function."""
        rule = DirListingRule()
        output = "\n".join([f"file{i}.txt" for i in range(1, 51)])
        result = rule.compress("ls -la", output)
        assert "30 lines omitted" in result and "txt: 30" in result
        assert "file1.txt" in result
        assert "file50.txt" in result

    def test_compress_preserves_errors(self):
        """Rule preserves error lines in directory listings."""
        rule = DirListingRule()
        lines = [f"file{i}.txt" for i in range(50)]
        lines[5] = "ERROR: permission denied"
        output = "\n".join(lines)
        result = rule.compress("ls", output)
        assert "ERROR: permission denied" in result


class TestCompressionRegistry:
    """Tests for the CompressionRegistry."""

    def test_register_and_get_rule(self):
        """Registry returns registered rule for matching command."""
        registry = CompressionRegistry()
        rule = DirListingRule()
        registry.register(rule)

        # Should match 'ls' command
        assert registry.get_rule("ls -la") is rule
        assert registry.get_rule("ls") is rule
        assert registry.get_rule("dir") is rule
        assert registry.get_rule("tree") is rule

    def test_fallback_for_unknown_command(self):
        """Registry returns fallback for unknown commands."""
        registry = CompressionRegistry()
        rule = registry.get_rule("git diff")
        assert rule is FALLBACK_RULE

    def test_first_rule_wins(self):
        """First registered rule takes priority."""
        registry = CompressionRegistry()

        class RuleA(CompressionRule):
            @property
            def command_names(self) -> tuple[str, ...]:
                return ("cmd",)

            def compress(self, command: str, output: str) -> str:
                return "A"

        class RuleB(CompressionRule):
            @property
            def command_names(self) -> tuple[str, ...]:
                return ("cmd",)

            def compress(self, command: str, output: str) -> str:
                return "B"

        registry.register(RuleA())
        registry.register(RuleB())

        assert registry.get_rule("cmd").compress("cmd", "") == "A"

    def test_compress_uses_correct_rule(self):
        """Registry.compress uses the correct rule."""
        registry = CompressionRegistry()
        registry.register(DirListingRule())

        output = "\n".join([f"file{i}.txt" for i in range(50)])
        result = registry.compress("ls -la", output)
        assert "30 lines omitted" in result and "txt: 30" in result

    def test_compress_fallback_for_unknown(self):
        """Registry.compress returns unchanged for unknown commands."""
        registry = CompressionRegistry()

        output = "some output"
        result = registry.compress("unknown-cmd", output)
        assert result == output

    def test_compress_safe_fallback_on_exception(self):
        """Registry.compress falls back safely if rule raises."""
        registry = CompressionRegistry()

        class BrokenRule(CompressionRule):
            @property
            def command_names(self) -> tuple[str, ...]:
                return ("broken",)

            def compress(self, command: str, output: str) -> str:
                raise ValueError("compression failed")

        registry.register(BrokenRule())

        output = "original output"
        result = registry.compress("broken", output)
        assert result == output  # Falls back to original


class TestGlobalRegistry:
    """Tests for the global registry functions."""

    def test_get_registry_returns_same_instance(self):
        """get_registry returns singleton."""
        r1 = get_registry()
        r2 = get_registry()
        assert r1 is r2

    def test_global_compress_function(self):
        """Global compress function works."""
        # DirListingRule is auto-registered on import
        output = "\n".join([f"file{i}.txt" for i in range(50)])
        result = compress("ls", output)
        assert "30 lines omitted" in result and "txt: 30" in result

    def test_global_compress_fallback(self):
        """Global compress falls back for unknown commands."""
        result = compress("unknown", "output")
        assert result == "output"


class TestIsImportantLine:
    """Tests for is_important_line function."""

    def test_detects_error(self):
        assert is_important_line("ERROR: something failed")
        assert is_important_line("error: connection refused")
        assert is_important_line("Error: file not found")

    def test_detects_fail(self):
        assert is_important_line("FAILED: build failed")
        assert is_important_line("failure: test failed")
        assert is_important_line("fail: something")

    def test_detects_exception(self):
        assert is_important_line("Exception: ValueError")
        assert is_important_line("Traceback (most recent call last):")

    def test_detects_exit_codes(self):
        assert is_important_line("exit code: 1")
        assert is_important_line("Exited with status 2")
        assert is_important_line("non-zero exit")

    def test_detects_permission_denied(self):
        assert is_important_line("permission denied")
        assert is_important_line("Permission Denied")

    def test_detects_connection_errors(self):
        assert is_important_line("connection refused")
        assert is_important_line("connection timeout")
        assert is_important_line("connection error")

    def test_does_not_flag_filenames(self):
        """File names containing keywords should not be flagged."""
        assert not is_important_line("error_handler.py")
        assert not is_important_line("test_failure.py")
        assert not is_important_line("exception_handler.py")
        assert not is_important_line("permission_utils.py")
        assert not is_important_line("connection_pool.py")
        assert not is_important_line("failed_attempts.log")

    def test_empty_line(self):
        assert not is_important_line("")
        assert not is_important_line("   ")

    def test_normal_file_listing(self):
        assert not is_important_line("file.txt")
        assert not is_important_line("src/main.py")
        assert not is_important_line("dir/file.txt")
