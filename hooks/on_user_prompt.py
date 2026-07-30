#!/usr/bin/env python3
"""Hook: on_user_prompt — retrieve relevant active rules.

Called when user submits a prompt. Read-only, no writes.
Returns prompt injection block with top-k relevant rules.

Usage (from platform hook system):
    python hooks/on_user_prompt.py --base-dir /path/to/instep --task "write a proposal"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from instep.adapters.generic import BaseAdapter, AdapterContext, HookConfig
from instep.store import MemoryStore
from instep.retrieval import run_recall


def main():
    parser = argparse.ArgumentParser(description="InStep on_user_prompt hook")
    parser.add_argument("--base-dir", default="", help="InStep data directory")
    parser.add_argument("--task", default="", help="Current task context")
    parser.add_argument("--user-message", default="", help="User message")
    parser.add_argument("--top-k", type=int, default=3, help="Number of rules to retrieve")
    parser.add_argument("--hook-config", default="hooks/hooks.json", help="Hook config path")
    args = parser.parse_args()

    # Load hook config
    config = HookConfig.from_file(args.hook_config)
    if not config.enabled:
        print("")
        return 0

    # Create store and retrieve
    store = MemoryStore(base_dir=args.base_dir or config.base_dir or None)
    result = run_recall(
        store,
        task=args.task or args.user_message,
        top_k=args.top_k,
        threshold=0.0,
    )

    block = result.to_prompt_block()
    if block:
        print(block)
    return 0


if __name__ == "__main__":
    sys.exit(main())
