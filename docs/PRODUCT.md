# InStep Product Vision

## What InStep Is

InStep is a **work-compounding skill** embedded in AI-assisted workflows.
It captures corrections as evidence, recalls relevant experience before similar tasks,
and promotes repeated validated patterns into working rules.

## What InStep Is NOT

- Not a standalone web application or dashboard
- Not a copy-paste rule management tool
- Not a background monitoring system
- Not a replacement for AGENTS.md or root instruction files

## Core Capabilities

1. **Capture** — Detect correction/confirmation signals, create episodes, extract candidates
2. **Recall** — Score and retrieve relevant rules before processing a task
3. **Compound** — Merge duplicates, detect contradictions, promote eligible candidates
4. **Review** — Human oversight of candidates, conflicts, and promotions
5. **Inspect** — Transparent view of the memory system
6. **Forget** — Disable, archive, or delete memories

## Evidence Lifecycle

```
raw interaction → correction signal → episode → candidate learning →
additional evidence → working rule → reusable skill candidate →
validated skill or archived memory
```

**Key constraint:** One correction creates candidates, not permanent rules.

## Target Users

- Knowledge workers using AI coding/writing assistants
- Teams that want to reduce repeated corrections
- Users who want local-first, auditable memory

## Differentiators

- **Local-first**: All data stays on disk, no cloud required
- **Evidence-linked**: Every rule links back to episodes
- **Atomic writes**: Data corruption recovery built in
- **Privacy-aware**: Auto-redact secrets, project-scoped by default
- **Bilingual**: Chinese + English extraction and formatting
- **Minimal deps**: Core works with Python stdlib only
