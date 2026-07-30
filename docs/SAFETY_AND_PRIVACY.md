# Safety and Privacy

## Storage Safety

- **Atomic writes**: All file updates use tempfile → fsync → os.replace pattern
- **Corruption recovery**: Corrupted JSON files are backed up to `archive/` and reset
- **Append-only episodes**: JSONL episode log is never truncated or rewritten
- **Content fingerprinting**: SHA-256 hashes prevent duplicate storage

## Privacy Boundaries

- **Default scope**: Project-level (not global). Memories don't leak across projects
- **Secret redaction**: API keys, tokens, and passwords auto-redacted from captured text
  - Patterns: `sk-*`, `Bearer *`, `api_key=*`, `password=*`, base64-encoded secrets
- **No network**: Core functionality requires no internet access
- **No silent edits**: Never modifies AGENTS.md, CLAUDE.md, or root instruction files
- **User control**: All memories are inspectable, editable, and forgettable

## Hook Safety

- Opt-in configuration (disabled by default)
- Local files only
- Configurable timeouts (default 10s)
- No network by default
- No silent root-instruction edits
- Structured logging
- Idempotent operations
- Platform adapter failures don't break the main AI workflow
- Session cap: max 3 auto-candidates per session

## LLM Safety

- Never hardcode credentials
- Never log credentials
- Request strict JSON output
- Validate all model output before storage
- Retry at most once
- Fall back safely to local extraction
- Mark provenance as `llm` or `local`
- Deterministic store behavior regardless of extraction source

## Memory Lifecycle Safety

| Action | Reversible | Evidence | Audit |
|---|---|---|---|
| Capture episode | No (append-only) | Always | JSONL log |
| Create candidate | Yes | Linked episodes | content_hash |
| Promote to rule | Yes | Linked candidates | source_candidate_ids |
| Disable rule | Yes | Preserved | status change |
| Hard-delete | No | Lost | Requires explicit flag |
| Supersede | Yes | Linked | superseded_by field |

## Credential Security

- No credentials committed to repository
- `.env.example` template provided (no actual values)
- Environment variables only: `INSTEP_LLM_API_KEY`
- `.env` in `.gitignore`
