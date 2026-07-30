#!/usr/bin/env python3
"""Hook: on_session_end — scan session for corrections and confirmations.

Called at session end. Appends candidate episodes (max 3).
Does NOT promote rules. No network access.

Usage:
    python hooks/on_session_end.py --base-dir /path/to/instep --session-file session.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from instep.adapters.generic import BaseAdapter, AdapterContext, HookConfig
from instep.store import MemoryStore
from instep.capture import run_capture


def main():
    parser = argparse.ArgumentParser(description="InStep on_session_end hook")
    parser.add_argument("--base-dir", default="", help="InStep data directory")
    parser.add_argument("--session-file", default="", help="Path to session JSON file")
    parser.add_argument("--session-id", default="", help="Session ID")
    parser.add_argument("--task", default="", help="Task context")
    parser.add_argument("--user-message", default="", help="Last user correction")
    parser.add_argument("--assistant-before", default="", help="Assistant text before correction")
    parser.add_argument("--hook-config", default="hooks/hooks.json", help="Hook config path")
    args = parser.parse_args()

    config = HookConfig.from_file(args.hook_config)
    if not config.enabled:
        print(json.dumps({"message": "hooks disabled"}))
        return 0

    # Load session data if file provided
    session_messages = []
    if args.session_file:
        p = Path(args.session_file)
        if p.exists():
            try:
                session_messages = json.loads(p.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as e:
                print(json.dumps({"message": f"session file error: {e}"}))
                return 1

    store = MemoryStore(base_dir=args.base_dir or config.base_dir or None)
    adapter = BaseAdapter(config)
    candidates_total = 0

    if session_messages:
        # Scan each message pair for corrections
        for i, msg in enumerate(session_messages):
            if candidates_total >= config.session_cap:
                break
            if msg.get("role") == "user":
                user_msg = msg.get("content", msg.get("text", ""))
                assistant_before = ""
                if i > 0 and session_messages[i - 1].get("role") == "assistant":
                    assistant_before = session_messages[i - 1].get("content", "")

                ctx = AdapterContext(
                    session_id=args.session_id,
                    task_context=args.task,
                    user_message=user_msg,
                    assistant_before=assistant_before,
                )
                result = adapter.on_session_end(ctx)
                candidates_total += result.get("candidates", 0)
    else:
        # Single correction from args
        ctx = AdapterContext(
            session_id=args.session_id,
            task_context=args.task,
            user_message=args.user_message,
            assistant_before=args.assistant_before,
        )
        result = adapter.on_session_end(ctx)
        candidates_total = result.get("candidates", 0)

    print(json.dumps({
        "message": f"session end: {candidates_total} candidates captured",
        "candidates": candidates_total,
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
