# InStep Integration Contract

**Version:** 1.0-draft
**Status:** Platform-agnostic contract — pending real platform validation
**Date:** 2026-07-23

This document defines the minimal operations any external platform (Coze, Claude, Qwen, etc.)
must call to integrate with InStep Core Engine.

---

## Design Principles

1. **Platform-agnostic**: No assumption about host platform lifecycle.
2. **Stateless calls**: Each operation is self-contained; state lives in the store.
3. **User isolation**: All operations are scoped to a user namespace.
4. **No privilege escalation**: Callers cannot access other users' data.
5. **Honest capability**: Operations report what they actually did, not what they wish they did.

---

## Operation 1: capture

Record a correction or explicit instruction from a user session.

### Input

```json
{
  "user_id": "platform-scoped identifier (required)",
  "project_scope": "string (default: 'default')",
  "session_id": "string (optional, for grouping)",
  "task_context": "string (what the user was doing)",
  "assistant_before": "string (AI output before correction)",
  "user_correction": "string (the user's correction — required)",
  "assistant_after": "string (optional, AI output after correction)",
  "explicit_remember": false
}
```

### Output

```json
{
  "status": "captured|ignored|duplicate|needs_review",
  "episode_id": "string|null",
  "candidate_ids": ["string"],
  "candidate_summaries": ["string"],
  "reason": "string (human-readable explanation)"
}
```

### Semantics

- `captured`: New episode created, candidates extracted.
- `ignored`: Signal too weak (low-value patterns, empty message).
- `duplicate`: Content hash matches existing candidate; evidence attached.
- `needs_review`: Signal detected but ambiguous (confidence 0.10-0.30).

### Constraints

- `user_correction` is required and must be non-empty after trim.
- `explicit_remember: true` elevates signal confidence to 0.95.
- Sensitive data (API keys, tokens) is auto-redacted before storage.
- Maximum 3 auto-candidates per session (hook source); explicit has no cap.

---

## Operation 2: recall

Retrieve relevant working rules for a given task.

### Input

```json
{
  "user_id": "platform-scoped identifier (required)",
  "project_scope": "string (default: 'default')",
  "task_description": "string (required)",
  "top_k": 3
}
```

### Output

```json
{
  "status": "matched|no_match",
  "matches": [
    {
      "rule_id": "string",
      "instruction": "string",
      "match_reason": "string",
      "exceptions": ["string"],
      "relevance": 0.0
    }
  ],
  "context_block": "string (prompt-ready injection text)"
}
```

### Semantics

- `matched`: At least one rule passed the relevance gate.
- `no_match`: No rules met threshold, or no active rules exist.
- `relevance` is normalized 0.0-1.0.
- `context_block` is empty string when no matches.

### Constraints

- Confidence CANNOT create relevance. A rule with 0 base relevance is excluded.
- Exception match excludes the rule entirely.
- Recall does NOT update usage_count.
- Default threshold: 0.10 (not 0).
- Chinese text uses character bigram/trigram tokenization.

---

## Operation 3: feedback

Record outcome of a rule that was actually applied.

### Input

```json
{
  "user_id": "platform-scoped identifier (required)",
  "rule_id": "string (required)",
  "outcome": "helpful|not_helpful|wrong_scope|outdated|conflicting"
}
```

### Output

```json
{
  "status": "recorded|not_found|invalid_outcome",
  "rule_id": "string",
  "new_confidence": 0.0,
  "reason": "string"
}
```

### Semantics

- `helpful`: success_count +1, confidence +0.05
- `not_helpful`: failure_count +1, confidence -0.05
- `outdated`: confidence -0.10
- `wrong_scope` / `conflicting`: flagged for review, no automatic change
- Only call this when the rule was ACTUALLY applied, not merely recalled.

### Constraints

- `rule_id` must exist in the user's namespace.
- `outcome` must be one of the 5 valid values.
- This is the ONLY way usage_count/success_count changes.

---

## Operation 4: forget

Disable, supersede, archive, or delete a memory item.

### Input

```json
{
  "user_id": "platform-scoped identifier (required)",
  "memory_id": "string (required, rule or candidate ID)",
  "action": "disable|supersede|archive|hard_delete"
}
```

### Output

```json
{
  "status": "done|not_found|invalid_action",
  "memory_id": "string",
  "action_taken": "string",
  "reason": "string"
}
```

### Semantics

- `disable`: Set status to disabled (recoverable).
- `supersede`: Mark as superseded (replaced by newer rule).
- `archive`: Move to archive directory (recoverable).
- `hard_delete`: Permanently remove from store (irreversible).

### Constraints

- `hard_delete` requires explicit confirmation in production.
- Episodes (JSONL) are NEVER deleted (append-only principle).
- Only rules and candidates can be forgotten.

---

## User Isolation

All operations receive `user_id` which maps to a storage namespace:

```
memory/<user_namespace_hash>/<project_scope>/
```

- `user_namespace_hash` = SHA-256(user_id)[:16] (no raw usernames in paths)
- Path traversal (`../`, absolute paths) is rejected
- Cross-user reads are impossible by construction
- Default `project_scope` = "default"

---

## Integration Modes

### Mode 1: In-process (Python import)

```python
from instep.integration import capture, recall, feedback, forget

result = capture(user_id="u123", user_correction="...", task_context="...")
result = recall(user_id="u123", task_description="...")
```

### Mode 2: CLI subprocess

```bash
python -m instep capture --message "..." --context "..." --json
python -m instep recall --task "..." --json
```

### Mode 3: HTTP API (contract only, not deployed)

```
POST /api/v1/capture
POST /api/v1/recall
POST /api/v1/feedback
POST /api/v1/forget
```

This mode is defined for future use. No server is deployed in this phase.

---

## Error Handling

All operations return structured JSON. Errors are reported as:

```json
{
  "status": "error",
  "error_code": "INVALID_INPUT|NOT_FOUND|ISOLATION_VIOLATION|INTERNAL",
  "reason": "human-readable message"
}
```

---

## What This Contract Does NOT Cover

- Platform lifecycle hooks (pre-prompt, post-response)
- Automatic triggering (platform must explicitly call)
- Cross-session data persistence guarantees (platform-dependent)
- Hidden context injection (platform capability varies)
- Skill Candidate Detection (deferred, not implemented)
