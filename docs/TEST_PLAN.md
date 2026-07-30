# Test Plan

## Test Suite Overview

77 tests across 5 test files covering the full InStep lifecycle.

## Test Files

| File | Tests | Coverage |
|---|---|---|
| `test_models.py` | 10 | Data models, serialization, enums, content hash |
| `test_store.py` | 15 | Atomic I/O, CRUD, JSONL, corruption recovery, migration |
| `test_capture.py` | 12 | Signal detection, episode creation, extraction, dedup, dry-run |
| `test_end_to_end.py` | 24 | Retrieval, consolidation, decay, CLI, full lifecycle |
| `test_hooks.py` | 16 | Hook config, adapters, safety, platform parsing |

## Test Categories

### Unit Tests
- Model serialization/deserialization
- Content hash computation
- Signal detection thresholds
- Confidence formula
- Scoring weights

### Integration Tests
- Capture → extract → store pipeline
- Retrieval with scoring and filtering
- Consolidation merge/promote/conflict
- Decay and feedback cycles

### Safety Tests
- Hook disabled by default
- No auto-promote from hooks
- Adapter failure doesn't crash
- No network in session end
- Secrets redacted

### End-to-End Tests
- Full lifecycle: capture → compound → recall → feedback
- Fixture-based scenarios (product writing, coding, audit)

## Running Tests

```bash
# All tests
python -m pytest tests/ -q

# Verbose
python -m pytest tests/ -v

# Specific file
python -m pytest tests/test_capture.py -v

# Syntax check
python -m compileall instep tests hooks
```

## Test Principles

- All tests use `tmp_path` fixture (no hardcoded `/tmp/` paths)
- No test requires network access
- No test requires external API keys
- Each test is isolated (clean store per test)
- Tests verify both happy path and edge cases
