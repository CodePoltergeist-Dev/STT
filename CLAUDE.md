# CLAUDE.md: rules for working on STT (Save That Token)

STT is a Claude Code plugin that cuts token waste, built from scratch in Python. Read `README.md` for the full design. This file holds the rules that apply to every session.

## How we work

- The owner is a student building this to learn and to show on a resume and LinkedIn. **Work in small steps. After each step, stop and explain what you did and why**, then wait for approval before the next one.
- Never build more than the current roadmap version (see README). Do not start later modules early.
- If a decision is unclear, ask. If you are unsure whether something is true (a Claude Code format, a library API), say so and check the current docs instead of guessing.
- Keep explanations short and concrete. Point to the exact files and lines you changed.

## Architecture rules

- Language: Python. Core logic lives in `src/stt/` and must work without Claude Code running.
- `plugin/` holds only thin wrappers (hook entry point, MCP server entry point, slash commands, the small guide skill). No business logic there.
- Modules (`compress`, `memory`, `graph`, `bench`) stay independent: each must be usable and testable alone.
- Free and local by default. No paid services required. Embedding/summarizer backends are pluggable.
- Ingestion and indexing must not call an LLM unless the user opts in.

## Correctness rules

- **Compression must never drop signal.** Always keep errors, failures, stack traces, non-zero exit information and anything the agent needs to act on.
- Every compression rule needs tests, including a test proving that errors and failures survive.
- Do not invent benchmark numbers or savings percentages anywhere (code, README, commit messages). Numbers come only from `bench` runs with raw logs committed.
- Until the benchmark proves it, describe STT as a from-scratch alternative, never as a replacement for other tools.
- Do not copy code from ccusage, rtk, graphify, caveman or any other project. Ideas only.

## Git rules

- Never commit directly to `main`. Work on a feature branch (`feat/...`, `fix/...`, `docs/...`, `test/...`).
- Conventional Commits: `feat(compress): ...`, `fix(memory): ...`, `test(...)`, `docs: ...`, `chore: ...`.
- Small, focused commits: one logical change each. Do not bundle unrelated changes.
- Do not push, merge, tag or release unless the owner asks. Propose the commit message and branch name, then wait.
- Update `CHANGELOG.md` when a version is released.

## Security and hygiene

- Never commit API keys, tokens or `.env` files. Use environment variables and keep `.env.example` current.
- `.gitignore` must cover indexes, embeddings, logs, caches and virtual environments.
- Pin dependencies. Keep setup instructions in `README.md` working.

## Code quality

- Lint with ruff and test with pytest. Both must pass before proposing a commit.
- Type hints on public functions. Short docstrings that say what and why.
- Prefer simple, readable code over clever code. The owner must be able to explain every line.

## Definition of done for a step

1. Code written and readable.
2. Tests added and passing.
3. Lint passing.
4. Short explanation given to the owner.
5. Commit message proposed (not yet pushed).
