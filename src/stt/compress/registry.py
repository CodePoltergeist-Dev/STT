"""Registry for compression rules."""

from stt.compress.base import FALLBACK_RULE, CompressionRule


class CompressionRegistry:
    """Registry that maps command names to compression rules.

    Rules are matched by checking if the command starts with a registered
    command name. The first matching rule is used. If no rule matches,
    the fallback rule returns output unchanged.
    """

    def __init__(self) -> None:
        self._rules: list[CompressionRule] = []

    def register(self, rule: CompressionRule) -> None:
        """Register a compression rule. Earlier rules take priority."""
        self._rules.append(rule)

    def get_rule(self, command: str) -> CompressionRule:
        """Get the first rule that matches the command.

        Args:
            command: The command string (e.g., "ls -la", "git diff").

        Returns:
            The matching rule, or the fallback rule if none matches.
        """
        for rule in self._rules:
            if rule.matches_command(command):
                return rule
        return FALLBACK_RULE

    def compress(self, command: str, output: str, **kwargs) -> str:
        """Compress output using the appropriate rule.

        If the rule raises an exception, falls back to returning
        the output unchanged (safe fallback).

        Args:
            command: The command that produced the output.
            output: The raw output to compress.
            **kwargs: Additional parameters passed to the rule's compress method.

        Returns:
            Compressed output, or original output if compression fails.
        """
        rule = self.get_rule(command)
        try:
            return rule.compress(command, output, **kwargs)
        except Exception:
            # Safe fallback: never let compression break the output
            return output


# Global registry instance
_registry: CompressionRegistry | None = None


def get_registry() -> CompressionRegistry:
    """Get the global registry, initializing it on first call."""
    global _registry
    if _registry is None:
        _registry = CompressionRegistry()
    return _registry


def compress(command: str, output: str, **kwargs) -> str:
    """Convenience function to compress output using the global registry.

    Additional keyword arguments are passed to the rule's compress method.
    """
    return get_registry().compress(command, output, **kwargs)
