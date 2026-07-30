# instep-forget

Disable, expire, supersede, or delete a memory.

## Usage

```bash
python -m instep forget --rule <id>
python -m instep forget --candidate <id>
python -m instep forget --rule <id> --hard-delete
python -m instep forget --json --rule <id>
```

## Behavior

1. **Default: disable/archive** — marks the memory as disabled, preserves evidence trail
2. Hard-delete requires explicit `--hard-delete` flag
3. Superseded rules link to their replacement
4. All forget operations are logged

## Disable vs Delete

| Action | Reversible | Evidence | Use Case |
|---|---|---|---|
| Disable (default) | Yes | Preserved | Rule no longer relevant |
| Archive | Yes | Preserved | Old but may be useful |
| Hard-delete | No | Lost | Privacy / GDPR request |
| Supersede | Yes | Linked | Replaced by better rule |

## Safety

- Hard-delete requires explicit confirmation
- Episodes in JSONL are append-only and never deleted
- Disabled rules remain visible in `instep-inspect`
- Superseded rules show what replaced them

## Examples

```bash
# Disable a rule that's no longer relevant
python -m instep forget --rule rule_abc123

# Hard-delete for privacy (irreversible)
python -m instep forget --candidate cand_xyz --hard-delete

# Supersede: old rule replaced by new one
python -m instep forget --rule old_rule --superseded-by new_rule
```
