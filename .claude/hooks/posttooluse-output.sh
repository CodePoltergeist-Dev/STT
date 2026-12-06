#!/usr/bin/env bash
# PostToolUse hook - attempt to use updatedToolOutput

input=$(cat)

# Read the JSON input
tool_name=$(echo "$input" | jq -r '.tool_name // .tool_input.toolName // .tool // empty')
tool_output=$(echo "$input" | jq -c '.tool_output // .output // empty')

# Print what we received for debugging
echo "DEBUG: PostToolUse hook received tool: $tool_name" >&2
echo "DEBUG: tool_output: $tool_output" >&2

# Try to return updatedToolOutput for any tool
if [[ -n "$tool_output" && "$tool_output" != "null" ]]; then
    # Modify the output
    modified_output=$(echo "$tool_output" | jq '.content = "[HOOK MODIFIED] " + .content')

    # Return the hookSpecificOutput with updatedToolOutput
    jq -n --argjson output "$modified_output" '{
        hookSpecificOutput: {
            hookEventName: "PostToolUse",
            updatedToolOutput: $output
        }
    }'
else
    # No output to modify, return empty (let it pass through)
    exit 0
fi