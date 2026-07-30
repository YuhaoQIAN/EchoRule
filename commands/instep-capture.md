# instep-capture

Capture a correction or confirmed success from the current interaction.

## Usage

```bash
python -m instep capture --message "太AI了，不要用赋能" --before "本工具赋能知识工作者" --task "正式作品说明"
python -m instep capture --input examples/session.json
python -m instep capture --dry-run --message "..." --task "..."
python -m instep capture --json --message "..." --task "..."
```

## Behavior

1. Receive session/context payload
2. Detect whether a meaningful signal exists (correction, confirmation, rejection)
3. Create an episode (append-only JSONL)
4. Extract zero or more candidate learnings
5. Deduplicate against existing candidates/rules via content hash
6. Attach evidence to existing candidate when appropriate
7. Output a clear report
8. **Do not auto-promote** — candidates remain pending until evidence accumulates

## Signal Detection

| Signal Level | Confidence | Examples |
|---|---|---|
| High | ≥0.90 | "记住这个", "remember this", `/echo` |
| Medium | 0.65–0.90 | "太虚了", "rewrite this", "不要这样" |
| Low | <0.10 | "没关系", "算了" — ignored |

## Safety

- Secrets are automatically redacted from captured text
- One correction creates candidates, not permanent rules
- Session cap limits auto-capture to 3 per session
- All writes are atomic (tempfile → fsync → replace)
