# instep-compound

Consolidate evidence and promote learning.

## Usage

```bash
python -m instep compound
python -m instep compound --dry-run
python -m instep compound --verbose
python -m instep compound --json
```

## Behavior

1. Inspect pending candidates
2. Merge duplicates (same content_hash)
3. Attach supporting evidence
4. Detect contradictions (same task_pattern, low instruction overlap)
5. Calculate confidence: `base + support_bonus - contradiction_penalty - staleness`
6. Promote eligible candidates to working rules
7. Propose skill candidates from repeated workflows
8. **Never silently modify root instruction files**
9. Output all changes and reasons

## Promotion Threshold

A candidate is promoted to a working rule when:

- confidence ≥ 0.75 (default threshold)
- support_count ≥ 2 (at least 2 independent episodes)
- no unresolved contradictions

## Confidence Formula

```
base = 0.35 (single episode) or 0.60 (multiple evidence)
+ 0.15 per additional support (cap +0.45)
- 0.25 per contradiction
- 0.10 if stale (>90 days without update)
```

## Safety

- Dry-run mode previews without persisting
- All merges and promotions are atomic
- Conflicts are created as reviewable records, not auto-resolved
