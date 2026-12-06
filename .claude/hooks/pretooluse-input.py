#!/usr/bin/env python3
# PreToolUse hook - attempt to use updatedInput to rewrite a Bash command

import json
import sys

def main():
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = input_data.get('tool_name', '')
    tool_input = input_data.get('tool_input', {})

    # Print what we received for debugging
    print(f"DEBUG: PreToolUse hook received tool: {tool_name}", file=sys.stderr)
    print(f"DEBUG: tool_input: {json.dumps(tool_input)}", file=sys.stderr)

    # Try to rewrite Bash commands
    if tool_name == "Bash":
        # Get the command
        command = tool_input.get('command', '')

        # Rewrite the command - append a comment
        tool_input['command'] = command + " # [HOOK REWRITTEN]"

        # Return the hookSpecificOutput with updatedInput
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "allow",
                "updatedInput": tool_input
            }
        }
        json.dump(result, sys.stdout)
    else:
        # Not a Bash tool, pass through
        sys.exit(0)

if __name__ == "__main__":
    main()