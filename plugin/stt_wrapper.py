#!/usr/bin/env python3
"""
STT (Save That Token) - Command Wrapper for Claude Code.

This wrapper intercepts commands before they run, compresses their output,
and preserves the original exit code and stderr.

Usage:
    # In .claude/settings.json:
    # {
    #   "hooks": {
    #     "PreToolUse": [
    #       {"matcher": "Bash",
    #        "hooks": [{"type": "command",
    #                  "command": "python -m plugin.stt_wrapper"}]}
    #     ]
    #   }
    # }

    # Or run manually for testing:
    # python -m plugin.stt_wrapper "command" "arg1" "arg2" ...

Design B: PreToolUse with command rewrite
- Preserves real command's exit code and stderr
- Does not break quoting, pipes, or compound commands
- Compresses stdout through STT rules
"""

import json
import subprocess
import sys

from stt.compress import compress


def main() -> int:
    """
    Main entry point for the PreToolUse wrapper.

    Reads hook input from stdin, runs the command with compression,
    and returns the original exit code.

    Returns:
        Original command's exit code
    """
    try:
        # Read hook input from stdin
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            return 0

        input_data = json.loads(raw_input)
    except json.JSONDecodeError:
        return 0
    except Exception:
        return 0

    # Extract tool info
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # Only process Bash tool
    if tool_name != "Bash":
        return 0

    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""

    # Get the original command arguments for proper execution
    # We need to run the command through a shell to support pipes, compound commands, etc.
    try:
        # Run the command and capture output
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )

        # Compress stdout using STT
        compressed_stdout = compress(command, result.stdout)

        # Output the compressed result
        output_data = {
            "stdout": compressed_stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode,
        }
        print(json.dumps(output_data))

        return result.returncode

    except Exception:
        # Fail-safe: any error means we pass through
        return 1


if __name__ == "__main__":
    # Allow manual testing: python -m plugin.stt_wrapper "command" "arg1" "arg2" ...
    if len(sys.argv) > 1:
        cmd = " ".join(sys.argv[1:])
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        compressed = compress(cmd, result.stdout)
        print(compressed)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        sys.exit(result.returncode)

    sys.exit(main())
