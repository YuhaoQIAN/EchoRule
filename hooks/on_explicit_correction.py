#!/usr/bin/env python3
"""Hook: on_explicit_correction — capture explicit correction as candidate.

Called when user explicitly corrects the assistant. Creates candidate
episodes, NOT permanent rules.

Usage:
    python hooks/on_explicit_correction.py --base-dir /path --message "..." --before "..."
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from instep.adapters.generic import BaseAdapter, AdapterContext, HookConfig
from instep.store import MemoryStore


def main():
    parser = argparse.ArgumentParser(description="InStep on_explicit_correction hook")
    parser.add_argument("--base-dir", default="", help="InStep data directory")
    parser.add_argument("--message", required=True, help="User correction message")
    parser.add_argument("--before", default="", help="Assistant text before correction")
    parser.add_argument("--task", default="", help="Task context")
    parser.add_argument("--session-id", default="", help="Session ID")
    parser.add_argument("--hook-config", default="hooks/hooks.json", help="Hook config path")
    args = parser.parse_args()

    config = HookConfig.from_file(args.hook_config)
    if not config.enabled:
        print(json.dumps({"message": "hooks disabled"}))
        return 0

    store = MemoryStore(base_dir=args.base_dir or config.base_dir or None)
    adapter = BaseAdapter(config)

    ctx = AdapterContext(
        session_id=args.session_id,
        task_context=args.task,
        user_message=args.message,
        assistant_before=args.before,
    )
    result = adapter.on_explicit_correction(ctx)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
