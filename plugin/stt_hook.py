#!/usr/bin/env python3
"""
STT (Save That Token) - PostToolUse Hook for Claude Code.

This hook intercepts tool output and compresses it using the STT compression rules.
It uses the PostToolUse hook mechanism to replace noisy output with compressed versions.

Usage:
    # In .claude/settings.json:
    # {
    #   "hooks": {
    #     "PostToolUse": [
    #       {"matcher": "Bash",
    #        "hooks": [{"type": "command",
    #                  "command": "python -m plugin.stt_hook"}]}
    #     ]
    #   }
    # }

    # Or run manually for testing:
    # echo 'tool_output' | python -m plugin.stt_hook "command that produced it"
"""

import json
import sys

from stt.compress import compress


def main() -> int:
    """
    Main entry point for the PostToolUse hook.

    Reads hook input from stdin, compresses the tool output, and writes
    the compressed output back to stdout for Claude Code to use.

    Returns:
        0 on success, 1 on error (falls back to original output)
    """
    try:
        # Read hook input from stdin
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            return 0

        input_data = json.loads(raw_input)
    except json.JSONDecodeError:
        # Invalid input - pass through
        return 0
    except Exception:
        # Any other error - fail safe
        return 0

    # Extract tool name and output
    tool_name = input_data.get("tool_name", "")
    tool_output = input_data.get("tool_output", "")
    tool_input = input_data.get("tool_input", {})

    # Only process Bash tool output
    if tool_name != "Bash":
        return 0

    # Get the command that was run
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""

    try:
        # Compress the output using STT
        compressed = compress(command, tool_output)

        # If compression actually changed something, output the replacement
        if compressed != tool_output:
            # Output the updated tool output for Claude Code
            output_data = {"updatedToolOutput": compressed}
            print(json.dumps(output_data))
    except Exception:
        # Fail-safe: any error means we pass through original output
        pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
