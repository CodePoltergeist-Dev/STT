#!/usr/bin/env python3
# PostToolUse hook - attempt to use updatedToolOutput

import json
import sys

def main():
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = input_data.get('tool_name', '')
    tool_output = input_data.get('tool_output', {})

    # Print what we received for debugging
    print(f"DEBUG: PostToolUse hook received tool: {tool_name}", file=sys.stderr)
    print(f"DEBUG: tool_output: {json.dumps(tool_output)}", file=sys.stderr)

    # Try to return updatedToolOutput for any tool
    if tool_output and tool_output != "null":
        # Modify the output
        if 'content' in tool_output:
            tool_output['content'] = "[HOOK MODIFIED] " + str(tool_output['content'])

        # Return the hookSpecificOutput with updatedToolOutput
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "updatedToolOutput": tool_output
            }
        }
        json.dump(result, sys.stdout)
    else:
        # No output to modify, return empty (let it pass through)
        sys.exit(0)

if __name__ == "__main__":
    main()