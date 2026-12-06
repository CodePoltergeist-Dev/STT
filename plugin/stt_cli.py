#!/usr/bin/env python3
"""
STT (Save That Token) - CLI for testing compression.

Usage:
    python -m plugin.stt_cli <command> [args...]
    echo 'output' | python -m plugin.stt_cli <command>
    python -m plugin.stt_cli --help
"""

import argparse
import sys

from stt.compress import compress


def main() -> int:
    parser = argparse.ArgumentParser(
        description="STT - Compress tool output for Claude Code",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python -m plugin.stt_cli "pytest -v"
    echo 'test output' | python -m plugin.stt_cli "pytest"
    python -m plugin.stt_cli "git diff" < large_diff.txt
        """
    )
    parser.add_argument(
        "command",
        nargs="?",
        help="The command that produced the output (e.g., 'pytest -v')"
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read output from stdin instead of running command"
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=20,
        help="Minimum lines before compression kicks in (default: 20)"
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=5,
        help="Lines to keep at start/end of passing sequences (default: 5)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output"
    )

    args = parser.parse_args()

    if args.stdin or not args.command:
        # Read from stdin
        output = sys.stdin.read()
        if not output:
            print("No input provided", file=sys.stderr)
            return 1
    else:
        # Run the command
        import subprocess
        try:
            result = subprocess.run(
                args.command,
                shell=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace"
            )
            output = result.stdout
            if result.stderr:
                print(result.stderr, file=sys.stderr)
        except Exception as e:
            print(f"Error running command: {e}", file=sys.stderr)
            return 1

    # Compress the output
    compressed = compress(args.command or "stdin", output, threshold=args.threshold, keep=args.keep)

    # Output compressed result
    print(compressed)

    return 0


if __name__ == "__main__":
    sys.exit(main())
