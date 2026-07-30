# instep-inspect

Inspect the memory system transparently.

## Usage

```bash
python -m instep inspect
python -m instep inspect --episodes
python -m instep inspect --candidates
python -m instep inspect --rules
python -m instep inspect --skills
python -m instep inspect --conflicts
python -m instep inspect --json
python -m instep inspect --verbose
```

## Filters

| Filter | Flag | Description |
|---|---|---|
| Task pattern | `--pattern` | Match by task pattern string |
| Status | `--status` | Filter by status (active, pending, disabled, etc.) |
| Scope | `--scope` | project or global |
| Evidence ID | `--evidence` | Find by episode ID |
| Age | `--age-days` | Items older than N days |
| Confidence | `--min-confidence` | Minimum confidence threshold |

## Output

Summary view:

```
InStep Memory System
─────────────────────
Episodes:    12
Candidates:  5 (3 pending, 1 approved, 1 rejected)
Rules:       3 (2 active, 1 disabled)
Skills:      1 (proposed)
Conflicts:   1 (open)
```

Detailed view shows full records with evidence links and timestamps.
