# InStep Architecture

## System Layers

```
┌──────────────────────────────────────────────────────────┐
│  CLI / Hook Interface                                     │
│  capture · recall · compound · review · inspect · forget  │
├──────────────────────────────────────────────────────────┤
│  Core Modules                                             │
│  capture · extraction · retrieval · consolidation         │
│  conflicts · decay · formatter · llm                      │
├──────────────────────────────────────────────────────────┤
│  Storage Layer                                            │
│  store.py — atomic writes, JSONL, corruption recovery     │
│  episodes · candidates · rules · skills · archive · index │
├──────────────────────────────────────────────────────────┤
│  Optional Platform Adapters                               │
│  hooks · Claude Code · Qwen Code · generic CLI            │
└──────────────────────────────────────────────────────────┘
```

## Module Responsibilities

| Module | Responsibility |
|---|---|
| `models.py` | Data classes: Episode, CandidateLearning, WorkingRule, SkillCandidate, Conflict |
| `store.py` | MemoryStore: atomic JSON/JSONL I/O, CRUD, migration, corruption recovery |
| `capture.py` | Signal detection (3-tier confidence), episode creation, dedup, session cap |
| `extraction.py` | Intent detection (5 categories), candidate building, bilingual output |
| `retrieval.py` | Weighted scoring (scope + pattern + trigger + instruction + recency + status) |
| `consolidation.py` | Merge duplicates, detect contradictions, compute confidence, promote |
| `conflicts.py` | Contradiction detection via instruction overlap < 0.30 |
| `decay.py` | Stale confidence reduction (-0.10), failure auto-disable, hygiene reporting |
| `formatter.py` | Human-readable and JSON output formatting |
| `llm.py` | Optional OpenAI-compatible LLM with fallback, JSON validation, no hardcoded creds |
| `cli.py` | argparse CLI with 6 subcommands, --json, --dry-run support |
| `config.py` | Configuration loading from default.json + env vars |

## Data Flow

### Capture
```
user_message → detect_signal_type() → create_episode() → extract_candidates()
→ deduplicate (content_hash) → attach evidence or create new → persist
```

### Recall
```
task → load active rules → score each rule → filter exceptions/disabled
→ sort by score → top-k → format prompt block
```

### Compound
```
load candidates → merge (content_hash match) → detect contradictions
→ compute confidence → promote eligible (conf ≥ 0.75, support ≥ 2)
```

## Storage Format

- **Episodes**: JSONL (append-only, one JSON object per line)
- **Candidates/Rules/Skills/Conflicts/Index**: JSON arrays (atomic replace)
- **Archive**: Corrupted files backed up to `memory/archive/`

## Safety Boundaries

- Atomic writes: tempfile → fsync → os.replace
- No network by default
- No silent root-instruction file edits
- Hooks create candidates, never promote automatically
- Session cap: max 3 auto-candidates per session
- Secrets auto-redacted via regex patterns
