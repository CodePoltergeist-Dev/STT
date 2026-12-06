# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Compression rule for directory listings (`ls`, `dir`, `tree`)
- Compression rule for git diff and git status
- Compression rule for pytest and jest test output
- STT plugin with PostToolUse hook, PreToolUse wrapper, and CLI
- Fail-safe fallback: original output passes through on any error
- Real fixtures from this repo for pytest (passing/failing) and git diff

### Changed
- Refactored compression registry to support subcommand matching
- Added `matches_command()` to `CompressionRule` base class

### Fixed
- Git diff compression now correctly handles `--stat`, `--name-only`, `--name-status` (passes through unchanged)

## [0.1.0] - TBD

### Added
- Core compression framework with rule registry
- `compress_dir_listing()` for directory listing output
- `compress_git_diff()` for git diff and git status output
- `compress_pytest()` for pytest output (dot and verbose modes)
- `compress_jest()` for jest output
- STT plugin with three integration points:
  - `stt_hook.py`: PostToolUse hook for output replacement (Design A)
  - `stt_wrapper.py`: PreToolUse wrapper for command rewrite (Design B)
  - `stt_cli.py`: CLI for manual testing
- All compression rules preserve errors, failures, tracebacks, and summary lines
- Directory listing compression with file extension breakdown in summaries
- Git diff compression with omitted file list showing `+/-` counts (truncated at 10)
- Test runner compression preserving failures, errors, assertions, tracebacks, summary

### Security
- Fail-safe fallback: original output always passes through on any error
- No API keys or secrets in code; use environment variables
- `.gitignore` covers indexes, embeddings, logs, and caches