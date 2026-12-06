#!/usr/bin/env bash
# PreToolUse hook - attempt to use updatedInput to rewrite a Bash command

input=$(cat)

# Read the JSON input
tool_name=$(echo "$input" | jq -r '.tool_name // .tool_input.toolName // .tool // empty')
tool_input=$(echo "$input" | jq -c '.tool_input // .input // empty')

# Print what we received for debugging
echo "DEBUG: PreToolUse hook received tool: $tool_name" >&2
echo "DEBUG: tool_input: $tool_input" >&2

# Try to rewrite Bash commands
if [[ "$tool_name" == "Bash" ]]; then
    # Get the command
    command=$(echo "$tool_input" | jq -r '.command // empty')

    # Rewrite the command - append a comment
    modified_input=$(echo "$tool_input" | jq --arg cmd "$command # [HOOK REWRITTEN]" '.command = $cmd')

    # Return the hookSpecificOutput with updatedInput
    jq -n --argjson input "$modified_input" '{
        hookSpecificOutput: {
            hookEventName: "PreToolUse",
            permissionDecision: "allow",
            updatedInput: $input
        }
    }'
else
    # Not a Bash tool, pass through
    exit 0
fi