# AGENTS.md — InStep

This file provides guidance for AI coding agents working on this project.

## Project Overview

InStep is a local-first work-compounding skill (not a web app).
It captures corrections from AI work sessions, builds evidence over time, and
promotes validated patterns into working rules.

## Architecture

- **Core**: `instep/` — Pure Python, minimal dependencies (stdlib only for core)
- **Storage**: Atomic writes (tempfile → fsync → os.replace), JSONL for episodes
- **Models**: Dataclasses (not Pydantic), with `to_dict()`/`from_dict()` serialization
- **CLI**: argparse (not Typer/Click), 6 commands
- **Collaboration Review**: `instep/review.py` + `instep/proposals.py` (Hybrid architecture)

## Key Principles

1. One correction ≠ permanent rule. Evidence must accumulate.
2. Episodes are append-only (JSONL). Never delete or mutate.
3. All writes are atomic. Never write directly to store files.
4. Content fingerprinting (SHA-256) for deduplication.
5. Secrets are auto-redacted from captured text.
6. Hooks/adapters are optional and must not break core functionality.

## Testing

```bash
python -m pytest tests/ -q    # 208 tests
python -m compileall instep tests hooks  # syntax check
```

## Code Style

- Use `from __future__ import annotations` in all modules
- Type hints on public functions
- Docstrings on public classes and functions
- Chinese + English support in extraction/formatter modules

## Adding New Commands

1. Add parser in `cli.py` `build_parser()`
2. Implement `cmd_<name>(args)` function
3. Add command doc in `commands/instep-<name>.md`
4. Add tests in `tests/`

## Data Flow

```
capture: user_message → detect_signal → create_episode → extract_candidates → deduplicate → persist
recall:  task → score_rules → filter_exceptions → top_k → format_prompt_block
compound: load_candidates → merge_dupes → detect_conflicts → compute_confidence → promote_eligible
review:  explicit_trigger → load_evidence → build_minimal_views → validate → submit_proposal
```

## Environment Variables

- `INSTEP_STORAGE_DIR` — Memory store path
- `INSTEP_READ_ONLY` — Deployment guard (blocks writes when true)
- `INSTEP_DEFAULT_SCOPE` — Default project scope
