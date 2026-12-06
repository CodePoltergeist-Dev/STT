# STT: Save That Token

> One free plugin that cuts token waste in Claude Code. Built from scratch, benchmarked honestly.

**Status:** v0.1 (unreleased). Compression rules and CLI are implemented and tested. Hook integration is implemented but NOT yet verified in a real Claude Code session. No benchmark numbers exist yet.

## Why this exists

Coding agents burn context on things that don't need to be there: noisy command output, re-sent history, and files re-read again and again. On free API tiers (small context windows, tight rate limits) this is not a cost problem, it is a "does my agent finish the task before the quota runs out" problem.

STT attacks each leak with a small, independent module and ships them together as a single Claude Code plugin: one install, three savers. Existing tools (ccusage, rtk, graphify and others) inspired the ideas. STT reimplements the core mechanisms from scratch and measures them side by side.

## Install (target experience)

```bash
# Not yet available. Hook integration unverified.
# See docs/HOOK_FACTS.md for current status.
```

Fallback if the plugin format can't bundle everything: a single `install.sh` that registers the hook, the MCP server and the slash command.

## Usage (v0.1: compress)

The compressor filters noisy tool output before it enters the agent's context.

### Quick test from the CLI

```bash
# Run a command and compress its output
python -m plugin.stt_cli "pytest -v" --threshold 10

# Pipe existing output
python -m pytest tests/ -v 2>&1 | head -20 | python -m plugin.stt_cli "pytest -v" --threshold 10
```

### Wired into Claude Code

Add to `.claude/settings.json` (choose one):

**Design A: PostToolUse hook (output replacement)**
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python",
            "args": ["${CLAUDE_PROJECT_DIR}/plugin/stt_hook.py"],
            "timeout": 10,
            "onFailure": "continue"
          }
        ]
      }
    ]
  }
}
```

**Design B: PreToolUse wrapper (command rewrite, preserves exit code + stderr)**
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python",
            "args": ["${CLAUDE_PROJECT_DIR}/plugin/stt_wrapper.py"],
            "timeout": 10,
            "onFailure": "continue"
          }
        ]
      }
    ]
  }
}
```

> **WARNING:** Hook integration (Design A and B) is implemented but NOT yet verified in a real Claude Code session.
> The exact hook event payload shape, field names, and documented output-replacement mechanism have not been confirmed against the official Claude Code hooks documentation for this version.
> See `docs/HOOK_FACTS.md` for the current discovery status.

### What gets compressed (v0.1)

| Command pattern | What's kept | What's dropped |
|-----------------|-------------|----------------|
| `git diff`, `git diff HEAD`, `git diff --cached` | Hunk headers, all `+`/`-` lines, file headers, binary/rename/mode info, errors | Long unchanged context; middle file diffs summarized with `+/-` counts (truncated at 10) |
| `git status`, `git status --short`, `git status -sb` | All status lines if small; first/last N + errors if large | Middle status lines |
| `git diff --stat`, `--name-only`, `--name-status` | Output passes through unchanged (not standard diff format) |
| `pytest`, `python -m pytest` (dot or verbose) | All failures, errors, tracebacks, assertion messages, final summary | Passing test dots/lines |
| `jest`, `npx jest` | All failures, errors, stack traces, summary lines | Passing test checkmarks |

Unrecognized commands or formats pass through unchanged.

## How it fits together

**TODO:** This section describes the planned architecture. The hook integration (Design A/B) has not been verified against the official Claude Code hooks documentation. The MCP server, slash commands, and skills are not yet implemented. This will be updated once hook discovery (Phase 3) is complete.

| Module | What it does | Plugin component | Why this component |
|--------|--------------|------------------|--------------------|
| `compress` | Filters noisy tool output before it enters the context | **Hook** | Runs deterministically on every tool call; a skill would only ask the model to behave, and would cost tokens to load |
| `memory` | Retrieves only relevant past-session and code context | **MCP server** + **slash command** | Needs a background index and a retrieval tool the model can call |
| `graph` | Answers codebase questions without re-reading files | **MCP server** (tool) | Needs a persistent index that rebuilds only changed files |
| `guide` | Tells the model when to use the memory and graph tools | **Skill** (small) | The front door: a short usage guide, kept tiny so it doesn't spend the tokens it saves |
| `bench` | Measures all of the above | CLI + logger (not part of the plugin runtime) | Used in development and for published results |

```
Claude Code
   │
   ├─ STT plugin
   │    ├─ hook        ──> compress   (filters tool output)
   │    ├─ mcp server  ──> memory     (SQLite + vector index)
   │    │               └> graph      (tree-sitter symbol graph)
   │    ├─ slash cmd   ──> memory search / status
   │    └─ skill       ──> guide      (when to call which tool)
   │
   └──> LLM proxy / free API router ──> models
              ▲
              └── bench logger (tokens in/out, latency, rate-limit hits)
```

> **TODO (verify against current Claude Code docs before building):** the plugin manifest format, hook configuration, MCP registration and slash-command format, and what the API router logs by default.

Modules stay **independent**: each works and is testable alone, and the plugin only bundles them. The benchmark depends on that, since it compares each module alone against all combined.

## Design principles

- **Free and local by default.** No paid service required. The summarizer/embedding backend is pluggable: a small local model by default, or a free/cheap API for machines without a GPU.
- **Zero extra tokens for ingestion.** Indexing runs automatically and never calls the LLM unless you opt in.
- **Never drop signal.** Compression must keep errors, failures and anything the agent needs to act on. Every rule has a test proving it.
- **Measure, don't claim.** Every number in this README comes from `bench`, with the task set and raw logs committed. Until then STT is described as a from-scratch alternative, not a replacement.

## Repo layout (planned)

```text
stt/
├── plugin/                    # what users install
│   ├── manifest.json          # plugin definition (format TBD)
│   ├── hooks/                 # compress entry point
│   ├── mcp/                   # server entry point exposing memory + graph tools
│   ├── commands/              # slash commands
│   └── skills/stt-guide/      # small usage-guide skill
├── src/stt/                   # core library, independent of the plugin wrapper
│   ├── compress/
│   ├── memory/  (not yet implemented)
│   ├── graph/   (not yet implemented)
│   └── bench/   (not yet implemented)
├── tests/
├── benchmarks/
│   ├── tasks/                 # fixed task set
│   └── results/               # raw logs + summary tables
├── docs/
├── .github/workflows/         # CI: lint + tests
├── install.sh                 # fallback installer
├── pyproject.toml
├── CHANGELOG.md
└── README.md
```

Keeping the logic in `src/stt/` and only thin wrappers in `plugin/` means the modules can be tested and benchmarked without Claude Code running.

## Roadmap

- [ ] **v0.1**: `compress` for git diff, test output, directory listings, with tests. Hook integration pending verification. No measured savings yet.
- [ ] **v0.2**: `bench` logger + task set; baseline numbers committed
- [ ] **v0.3**: `memory` ingestion + retrieval + MCP server + slash command
- [ ] **v0.4**: `graph` (tree-sitter, incremental rebuild) added to the MCP server
- [ ] **v0.5**: package everything as one plugin, add the guide skill, write the install docs
- [ ] **v1.0**: full benchmark: baseline vs each module vs combined, across at least two free models

## Benchmark (to be filled with real numbers)

| Setup | Tokens / task | Task success | Latency | Notes |
|-------|---------------|--------------|---------|-------|
| Baseline | TBD | TBD | TBD | |
| compress | TBD | TBD | TBD | |
| memory | TBD | TBD | TBD | |
| graph | TBD | TBD | TBD | |
| full plugin | TBD | TBD | TBD | |

Also report: tasks completed per day before rate limits, per model. Measure the plugin's own overhead too (the guide skill and tool descriptions cost tokens), since that has to come out net positive.

## Known limitations

- Only matches simple commands (`git diff`, `pytest`, `jest`, `ls`/`dir`/`tree`). Compound commands (`cd x && git diff`, `pytest | head`, `foo || bar`) pass through untouched.
- No measurements yet — all savings claims are unverified.
- Hook integration (Design A and B) not verified in a live Claude Code session.
- Tested on Windows (primary) and Linux (CI). macOS untested.
- `memory`, `graph`, `bench` modules not yet implemented.
- No MCP server, slash commands, or skills yet.

## Git and GitHub workflow

**Branching**
- `main` is always working and protected: changes go through pull requests, even when solo (it builds the habit and the history).
- Feature branches: `feat/compress-git-diff`, `fix/memory-chunking`, `docs/readme-benchmark`.

**Commits** follow Conventional Commits:
- `feat(compress): add git diff filter`
- `fix(memory): handle empty session files`
- `test(compress): keep failing test lines`
- `docs: update benchmark table`
- Small, focused commits. One logical change each.

**Releases**
- Semantic versioning, tagged releases (`v0.1.0`), and a `CHANGELOG.md` updated per release.
- Each release gets a short GitHub Release note with the measured result.

**Repo hygiene**
- Issues for every planned module and bug; a Project board with Planned / In progress / Done.
- CI on every PR: lint (ruff) and tests (pytest).
- `.gitignore` covers indexes, embeddings, logs and any API keys. **Never commit keys**; use environment variables and a `.env.example`.
- Pin dependencies; document setup so a stranger can run it in under 10 minutes.

## Credits

Inspired by ideas from [ccusage](https://github.com/ryoppippi/ccusage), [rtk](https://github.com/rtk-ai/rtk), [graphify](https://github.com/safishamsi/graphify) and [caveman](https://github.com/JuliusBrussee/caveman). STT is an independent reimplementation; no code is copied.

## Author

<!-- Gokul: add your line here, plus links (LinkedIn, GitHub). -->

## License

MIT License (to be added).
