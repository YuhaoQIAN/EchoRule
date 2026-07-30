# InStep Hooks

Optional hook integration for AI coding platforms.

## Setup

1. Copy `hooks.example.json` to `hooks.json`
2. Set `"enabled": true`
3. Configure your platform in the `platforms` section

## Hook Scripts

| Script | Trigger | Purpose |
|---|---|---|
| `on_user_prompt.py` | User submits prompt | Retrieve relevant rules (read-only) |
| `on_session_end.py` | Session ends | Scan for corrections, max 3 candidates |
| `on_explicit_correction.py` | User corrects assistant | Capture as candidate episode |

## Safety

- All hooks are opt-in (disabled by default)
- Hooks create candidates, never permanent rules
- Session cap limits auto-capture (default: 3)
- No network access by default
- Timeouts protect against hangs (default: 10s)
- Adapter failures don't break the main AI workflow

## Usage

```bash
# Retrieve relevant rules for a task
python hooks/on_user_prompt.py --base-dir ./memory --task "write a proposal"

# Capture correction
python hooks/on_explicit_correction.py --message "太AI了" --task "正式文档" --base-dir ./memory

# Session end scan
python hooks/on_session_end.py --session-file session.json --base-dir ./memory
```

## Platform Adapters

See `instep/adapters/` for platform-specific integrations:
- `generic.py` — Base adapter interface
- `claude_code.py` — Claude Code integration
- `qwen_code.py` — Qwen Code (通义灵码) integration
