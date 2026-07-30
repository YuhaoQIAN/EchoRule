# Memory Model

## Entity Types

### Episode

Raw interaction event. Append-only, never deleted.

| Field | Type | Description |
|---|---|---|
| id | string | `ep_<hash>` |
| timestamp | ISO 8601 | Creation time |
| project_scope | string | `project` or `global` |
| session_id | string | Optional session identifier |
| task_context | string | What the user was working on |
| artifact_type | enum | document, code, email, slides, analysis, other |
| source | enum | explicit, hook, session-review, import |
| signal_type | enum | correction, confirmation, rejection, success, failure |
| user_message | string | What the user said |
| assistant_before | string | Assistant output before correction |
| assistant_after | string | Revised output (if any) |
| content_hash | string | SHA-256 fingerprint for dedup |

### Candidate Learning

Extracted pattern awaiting evidence accumulation.

| Field | Type | Description |
|---|---|---|
| id | string | `cand_<hash>` |
| task_pattern | string | Type of task this applies to |
| trigger_condition | string | When to apply this |
| proposed_learning | string | What was learned |
| action_instruction | string | What to do next time |
| evidence_ids | list | Linked episode IDs |
| support_count | int | Number of supporting episodes |
| contradiction_ids | list | Conflicting candidate IDs |
| confidence | float | 0.0–1.0 |
| status | enum | pending, approved, rejected, promoted, expired |

### Working Rule

Promoted, evidence-backed rule.

| Field | Type | Description |
|---|---|---|
| id | string | `rule_<hash>` |
| name | string | Human-readable name |
| instruction | string | What to do |
| trigger_condition | string | When to apply |
| exceptions | list | When NOT to apply |
| confidence | float | 0.0–1.0 |
| status | enum | active, disabled, expired, superseded |
| usage_count | int | Times recalled |
| success_count | int | Helpful feedback count |
| failure_count | int | Not-helpful feedback count |

### Skill Candidate

Multi-step workflow pattern (future).

### Conflict

Detected contradiction between candidates/rules.

## Confidence Formula

```
base = 0.35 (single episode) or 0.60 (multiple evidence)
+ 0.15 per additional support (cap +0.45)
- 0.25 per contradiction
- 0.10 if stale (>90 days)
```

## Promotion Threshold

- confidence ≥ 0.75
- support_count ≥ 2
- no unresolved contradictions

## Deduplication

Content fingerprinting via SHA-256 hash of:
- task_context + user_message + assistant_before (for episodes)
- task_pattern + proposed_learning (for candidates)
