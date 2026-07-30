# instep-review

Human review of candidates, conflicts, and proposed promotions.

## Usage

```bash
python -m instep review
python -m instep review --pending
python -m instep review --conflicts
python -m instep review --approve <id>
python -m instep review --reject <id>
python -m instep review --merge <id1> <id2>
python -m instep review --json
```

## Behavior

1. List pending candidates with evidence summaries
2. List conflicts with contradiction details
3. Show proposed promotions with confidence scores
4. Support approve / reject / merge actions
5. Approved candidates may be promoted on next `instep-compound`
6. Rejected candidates are archived, not deleted
7. Merged candidates combine evidence and deduplicate

## Review Fields

For each pending candidate:

- ID, task pattern, trigger condition
- Proposed learning (what was learned)
- Action instruction (what to do next time)
- Evidence count and episode IDs
- Confidence score
- Contradictions (if any)

## Safety

- Review is read-only by default
- Actions require explicit `--approve`, `--reject`, or `--merge` flags
- No automatic promotion from review — use `instep-compound` after approval
