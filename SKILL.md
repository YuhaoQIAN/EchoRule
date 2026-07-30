---
name: instep
description: Local-first work-compounding skill that captures corrections as evidence-backed episodes, recalls relevant learnings before similar tasks, and promotes repeated validated patterns into working rules or reusable skills. Use when the user corrects the assistant, asks to remember a working method, starts a task similar to prior work, or wants to compound learnings from completed work.
version: 2.0.0a1
author: CAAIC
license: MIT
platforms: [claude-code, qwen-code, generic-cli, coze]
metadata:
  category: work-compounding
  tags: [memory, learning, correction, evidence, rules, skill-pack, collaboration-review]
---

# InStep ｜ 步迹

A local-first work-compounding skill that turns corrections into accumulated evidence,
and evidence into validated working rules.

## Purpose

InStep captures corrections and confirmations from AI-assisted work sessions,
extracts candidate learnings, recalls relevant experience before similar tasks,
and consolidates repeated evidence into promoted working rules.

**Core principle:** A correction is evidence, not automatically a permanent rule.

## When to Trigger

- User explicitly corrects the assistant ("太AI了", "不要这样", "rewrite this")
- User says "remember this", "记住这个", "save this as a rule"
- User confirms a good output ("这就对了", "this is exactly right")
- User asks to recall relevant experience before a new task
- User wants to review, approve, or consolidate pending learnings
- Session ends and corrections should be captured

## When NOT to Trigger

- Casual conversation without correction signals
- One-off tasks the user explicitly marks as non-recurring
- Requests to silently modify AGENTS.md, CLAUDE.md, or root instruction files
- When the user hasn't provided any feedback or context

## Memory Lifecycle

```
correction → episode → candidate learning → more evidence → working rule → skill candidate
```

1. **Episode** — Raw interaction captured as append-only JSONL
2. **Candidate Learning** — Extracted pattern with confidence score
3. **Working Rule** — Promoted after evidence accumulates (confidence ≥0.65, support ≥2)
4. **Skill Candidate** — Multi-step workflow pattern (**Deferred experimental capability — NOT implemented**)

**One correction creates candidates, not permanent rules.**

### Implementation Status

| Stage | Status |
|---|---|
| Episode → Candidate | Implemented |
| Candidate → Working Rule | Implemented (evidence-based promotion) |
| Repeated Workflow → Skill Candidate | **NOT implemented** (data model exists, detection pipeline does not) |

## Commands

| Command | Purpose | Example |
|---|---|---|
| `capture` | Record correction/confirmation | `python -m instep.cli capture --message "..." --task "..."` |
| `recall` | Retrieve relevant experience | `python -m instep.cli recall --task "write a proposal"` |
| `compound` | Consolidate and promote | `python -m instep.cli compound` |
| `review` | Human review of candidates | `python -m instep.cli review --pending` |
| `inspect` | View memory system | `python -m instep.cli inspect` |
| `forget` | Disable/delete memories | `python -m instep.cli forget --rule <id>` |

Detailed command docs: `commands/`

## Memory Policy

- Episodes are append-only (JSONL), never deleted
- Candidates require evidence accumulation before promotion
- Rules can be disabled, superseded, or archived — hard-delete requires explicit flag
- Contradictions are detected and recorded for human review
- Stale rules (>90 days) have confidence decay applied
- Repeated failures (>3x) auto-disable a rule

## Privacy

- Default scope: project-level (not global)
- Secrets auto-redacted from captured text (API keys, tokens)
- No network access by default
- No silent modification of root instruction files
- All writes are auditable (atomic tempfile → fsync → replace)

## Storage

```
memory/
├── episodes.jsonl    # append-only event log
├── candidates.json   # pending learnings
├── rules.json        # promoted working rules
├── skills.json       # skill candidates
├── conflicts.json    # detected contradictions
├── index.json        # content-hash index for dedup
└── archive/          # corrupted/superseded files
```

## Optional Integrations

- **LLM**: Set `INSTEP_LLM_BASE_URL` for enhanced extraction (falls back safely)
- **Hooks**: Configure `hooks/hooks.json` for platform integration
- **Adapters**: Claude Code, Qwen Code, Coze adapters available in `instep/adapters/`

### Adapter Maturity

| Adapter | Level | Status |
|---|---|---|
| Generic (BaseAdapter) | B | Unit-tested hook logic, works via CLI |
| Claude Code | A | Unit-tested payload parser only |
| Qwen Code | A | Unit-tested payload parser only |

**Level A** = payload parsing tested in isolation. NOT installed or triggered in a real platform environment.
**Level B** = hook logic tested end-to-end via direct function calls.

No adapter has been verified against a real platform's hook protocol.

## Reference

- `docs/PRODUCT.md` — Product vision and scope
- `docs/ARCHITECTURE.md` — System architecture
- `docs/MEMORY_MODEL.md` — Data model and lifecycle
- `docs/SAFETY_AND_PRIVACY.md` — Safety boundaries
- `docs/MIGRATION.md` — Migration from old project
