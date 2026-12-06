"""Base interface for compression rules."""

from abc import ABC, abstractmethod
from typing import Final


class CompressionRule(ABC):
    """Interface for a compression rule.

    Each rule handles a specific command type (e.g., "ls", "git diff").
    The rule receives the command that produced the output and the raw output,
    and returns compressed output.
    """

    @property
    @abstractmethod
    def command_names(self) -> tuple[str, ...]:
        """Command names this rule handles (e.g., ("ls", "dir"))."""

    def matches_command(self, command: str) -> bool:
        """Check if this rule matches the full command.

        Default implementation checks if the first word of the command
        is in command_names. Subclasses can override for subcommand matching.
        """
        cmd = command.strip().split()[0] if command.strip() else ""
        return cmd in self.command_names

    @abstractmethod
    def compress(self, command: str, output: str, **kwargs) -> str:
        """
        Compress the output for the given command.

        Args:
            command: The command that produced the output (e.g., "ls -la").
            output: The raw output to compress.
            **kwargs: Additional parameters (threshold, keep, etc.)

        Returns:
            Compressed output. Must never drop errors, failures, or stack traces.
        """


class FallbackRule(CompressionRule):
    """Fallback rule that returns output unchanged."""

    @property
    def command_names(self) -> tuple[str, ...]:
        return ()

    def compress(self, command: str, output: str) -> str:
        return output


# Singleton fallback instance
FALLBACK_RULE: Final[CompressionRule] = FallbackRule()
