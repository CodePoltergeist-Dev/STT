# Hook Discovery: Owner Steps

Run these steps in a **fresh** Claude Code session opened in the repo folder.

## 1. Register the capture hook

```bash
cp spike/settings.example.json .claude/settings.json
```

## 2. Restart Claude Code

Close and reopen Claude Code in this repo folder so the new hooks are loaded.

## 3. Confirm hook registration

Run the `/hooks` command in Claude Code. You should see:
- PreToolUse hook registered for matcher `Bash` → `python ${CLAUDE_PROJECT_DIR}/spike/capture_hook.py`
- PostToolUse hook registered for matcher `Bash` → `python ${CLAUDE_PROJECT_DIR}/spike/capture_hook.py`

## 4. Trigger PreToolUse and PostToolUse events

Ask Claude to run these commands (one at a time, wait for each to complete):

```bash
echo hello
git status
```

## 5. Collect captured files

After running the commands above, check the `spike/captured/` directory:

```bash
ls -la spike/captured/
```

You should see files like:
- `pre-tool-use-20261207-123456-789.json`
- `post-tool-use-20261207-123456-789.json`

## 6. Paste the raw captured JSON

**For each captured file**, paste its full contents here (or in the session):

- PreToolUse JSON:
- PostToolUse JSON:

## Notes

- The `spike/captured/` directory is gitignored (add it if not already).
- This capture hook only records; it does not modify anything.
- If no files appear, the hooks may not be firing. Check `/hooks` output and Claude Code logs.

---

**Reference:** Official Claude Code hooks documentation used: https://docs.anthropic.com/en/docs/claude-code/hooks

The config keys used (`hooks.PreToolUse`, `hooks.PostToolUse`, `matcher`, `hooks[].type`, `hooks[].command`, `hooks[].args`, `timeout`, `onFailure`) match the official documentation for the current Claude Code version.