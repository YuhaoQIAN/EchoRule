"""InStep CLI — main entry point for all commands."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .capture import run_capture
from .config import load_config
from .consolidation import run_consolidation
from .decay import apply_decay, record_feedback, report_hygiene
from .formatter import format_candidate, format_episode, format_rule, format_summary
from .models import EpisodeSource, CandidateStatus, RuleStatus
from .retrieval import run_recall
from .store import MemoryStore


def _get_store(config_path: Path | None = None) -> tuple[MemoryStore, Any]:
    """Load config and create store."""
    cfg = load_config(config_path)
    store = MemoryStore(base_dir=cfg.storage_dir)
    return store, cfg


# --- Commands ---

def cmd_capture(args: argparse.Namespace) -> int:
    """Execute capture command."""
    store, cfg = _get_store()

    # Load input from file or arguments
    user_message = args.message or ""
    assistant_before = args.before or ""
    assistant_after = args.after or ""
    task_context = args.context or ""
    session_id = args.session or ""
    source = EpisodeSource.EXPLICIT.value

    if args.input:
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"Error: input file not found: {args.input}", file=sys.stderr)
            return 1
        data = json.loads(input_path.read_text(encoding="utf-8"))
        task_context = data.get("task_context", task_context)
        session_id = data.get("session_id", session_id)
        source = data.get("source", source)

        # Support session-format JSON with messages array
        messages = data.get("messages", [])
        if messages:
            # Find last user message and preceding assistant message
            for i in range(len(messages) - 1, -1, -1):
                if messages[i].get("role") == "user" and not user_message:
                    user_message = messages[i].get("content", "")
                elif messages[i].get("role") == "assistant" and user_message and not assistant_before:
                    assistant_before = messages[i].get("content", "")
                    break
        else:
            user_message = data.get("user_message", user_message)
            assistant_before = data.get("assistant_before", assistant_before)
            assistant_after = data.get("assistant_after", assistant_after)

    if not user_message.strip():
        print("Error: --message or --input with user_message is required.", file=sys.stderr)
        return 1

    result = run_capture(
        store=store,
        user_message=user_message,
        assistant_before=assistant_before,
        assistant_after=assistant_after,
        task_context=task_context,
        session_id=session_id,
        source=source,
        project_scope=cfg.default_scope,
        dry_run=args.dry_run,
        max_candidates_per_session=cfg.max_auto_candidates_per_session,
    )

    print(result.message)

    if args.json_output:
        output = {
            "episode": result.episode.to_dict() if result.episode else None,
            "candidates": [c.to_dict() for c in result.candidates],
            "duplicates_skipped": result.duplicates_skipped,
            "session_cap_reached": result.session_cap_reached,
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        if result.episode:
            print(format_episode(result.episode.to_dict()))
        for cand in result.candidates:
            print(format_candidate(cand.to_dict()))

    return 0


def cmd_recall(args: argparse.Namespace) -> int:
    """Execute recall command."""
    store, cfg = _get_store()

    task = args.task or ""
    if args.task_file:
        task_path = Path(args.task_file)
        if not task_path.exists():
            print(f"Error: task file not found: {args.task_file}", file=sys.stderr)
            return 1
        task = task_path.read_text(encoding="utf-8").strip()

    if not task:
        print("Error: --task or --task-file is required.", file=sys.stderr)
        return 1

    result = run_recall(
        store=store,
        task=task,
        project_scope=cfg.default_scope,
        top_k=args.top_k or cfg.recall_top_k,
        threshold=cfg.recall_threshold,
        explain=args.explain,
    )

    print(result.message)

    if args.json_output:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(result.to_prompt_block())

    return 0


def cmd_compound(args: argparse.Namespace) -> int:
    """Execute compound command."""
    store, cfg = _get_store()

    # Apply decay first
    decayed = apply_decay(store, stale_days=cfg.stale_days)
    if decayed:
        print(f"Decay applied to {len(decayed)} rule(s).")

    # Run consolidation
    result = run_consolidation(
        store=store,
        promotion_threshold=cfg.promotion_threshold,
        min_support=cfg.minimum_support_for_promotion,
        allow_headless_promotion=cfg.allow_headless_promotion,
        dry_run=args.dry_run,
    )

    print(result.message)

    if args.json_output:
        output = {
            "promoted": [r.to_dict() for r in result.promoted],
            "merged": result.merged,
            "conflicts": [c.to_dict() for c in result.conflicts_created],
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))

    # Hygiene report
    report = report_hygiene(store, stale_days=cfg.stale_days)
    if report["stale_rules"]:
        print(f"\nStale rules: {len(report['stale_rules'])}")
        for r in report["stale_rules"]:
            print(f"  - {r['name']} ({r['days_idle']} days idle)")
    if report["promotable_candidates"] > 0:
        print(f"\nCandidates ready for promotion: {report['promotable_candidates']}")
    if report["open_conflicts"] > 0:
        print(f"\nConflicts awaiting resolution: {report['open_conflicts']}")

    return 0


def cmd_review(args: argparse.Namespace) -> int:
    """Execute review command."""
    store, cfg = _get_store()

    if args.approve:
        # Manual approval: changes status but does NOT fabricate evidence
        # Records approval_type as manual_override for audit trail
        result = store.update_candidate(args.approve, {
            "status": CandidateStatus.APPROVED.value,
            "approval_type": "manual_override",
        })
        if result:
            print(f"Candidate {args.approve} approved (manual override).")
            print(f"  Evidence confidence: {result.confidence:.2f}")
            print(f"  Support count: {result.support_count} (from {len(result.evidence_ids)} evidence IDs)")
        else:
            print(f"Candidate {args.approve} not found.", file=sys.stderr)
            return 1
        return 0

    if args.reject:
        result = store.update_candidate(args.reject, {
            "status": CandidateStatus.REJECTED.value,
        })
        if result:
            print(f"Candidate {args.reject} rejected.")
        else:
            print(f"Candidate {args.reject} not found.", file=sys.stderr)
            return 1
        return 0

    # List pending or conflicts
    if args.conflicts:
        conflicts = store.load_conflicts()
        open_conflicts = [c for c in conflicts if c.status == "open"]
        if not open_conflicts:
            print("No open conflicts.")
        else:
            for c in open_conflicts:
                print(f"Conflict {c.id}: {c.description}")
                print(f"  Candidates: {c.candidate_ids}")
                print(f"  Rules: {c.rule_ids}")
                print()
        return 0

    # Default: show pending candidates
    candidates = store.load_candidates()
    pending = [c for c in candidates if c.status == CandidateStatus.PENDING.value]
    if not pending:
        print("No pending candidates.")
    else:
        print(f"{len(pending)} pending candidate(s):")
        for c in pending:
            print(format_candidate(c.to_dict(), as_json=args.json_output))
            print()
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    """Execute inspect command."""
    store, cfg = _get_store()

    # Summary mode
    if not any([args.status, args.scope, args.task_pattern]):
        summary = store.summary()
        print(format_summary(summary, as_json=args.json_output))
        return 0

    # Filter rules
    rules = store.load_rules()
    filtered = rules

    if args.status:
        filtered = [r for r in filtered if r.status == args.status]
    if args.scope:
        filtered = [r for r in filtered if r.scope == args.scope]
    if args.task_pattern:
        tp = args.task_pattern.lower()
        filtered = [r for r in filtered if tp in r.task_pattern.lower()]

    if args.json_output:
        print(json.dumps([r.to_dict() for r in filtered], ensure_ascii=False, indent=2))
    else:
        if not filtered:
            print("No matching rules.")
        else:
            print(f"{len(filtered)} rule(s):")
            for r in filtered:
                print(format_rule(r.to_dict()))
                print()
    return 0


def cmd_forget(args: argparse.Namespace) -> int:
    """Execute forget command."""
    store, cfg = _get_store()

    target_id = args.id
    hard_delete = args.hard_delete

    if hard_delete:
        # Hard delete from rules
        rules = store.load_rules()
        remaining = [r for r in rules if r.id != target_id]
        if len(remaining) == len(rules):
            print(f"ID {target_id} not found in rules.", file=sys.stderr)
            return 1
        store.save_rules(remaining)
        print(f"Hard-deleted {target_id}.")
    else:
        # Default: disable/archive
        result = store.update_rule(target_id, {"status": RuleStatus.DISABLED.value})
        if result:
            print(f"Rule {target_id} disabled (archived). Use --hard-delete to permanently remove.")
        else:
            # Try candidates
            result = store.update_candidate(target_id, {"status": CandidateStatus.REJECTED.value})
            if result:
                print(f"Candidate {target_id} rejected.")
            else:
                print(f"ID {target_id} not found.", file=sys.stderr)
                return 1
    return 0


# --- Main ---

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="instep",
        description="InStep — Local-first work-compounding skill",
    )
    parser.add_argument("--config", type=str, help="Config file path")
    parser.add_argument("--json", dest="json_output", action="store_true", help="JSON output")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    sub = parser.add_subparsers(dest="command", help="Available commands")

    # capture
    cap = sub.add_parser("capture", help="Capture a correction episode")
    cap.add_argument("--message", "-m", help="User correction message")
    cap.add_argument("--before", help="AI output before correction")
    cap.add_argument("--after", help="AI output after correction")
    cap.add_argument("--context", "-c", help="Task context")
    cap.add_argument("--session", "-s", help="Session ID")
    cap.add_argument("--input", "-i", help="Input JSON file")
    cap.add_argument("--dry-run", action="store_true", help="Do not persist")

    # recall
    rec = sub.add_parser("recall", help="Recall relevant past learnings")
    rec.add_argument("--task", "-t", help="Task description")
    rec.add_argument("--task-file", help="Task description from file")
    rec.add_argument("--top-k", type=int, help="Max results")
    rec.add_argument("--explain", action="store_true", help="Show match reasons")

    # compound
    comp = sub.add_parser("compound", help="Consolidate evidence and promote")
    comp.add_argument("--dry-run", action="store_true", help="Do not persist")
    comp.add_argument("--session", "-s", help="Session ID scope")

    # review
    rev = sub.add_parser("review", help="Review candidates and conflicts")
    rev.add_argument("--pending", action="store_true", help="Show pending candidates")
    rev.add_argument("--conflicts", action="store_true", help="Show conflicts")
    rev.add_argument("--approve", help="Approve candidate ID")
    rev.add_argument("--reject", help="Reject candidate ID")
    rev.add_argument("--merge", nargs=2, help="Merge two candidate IDs")

    # inspect
    ins = sub.add_parser("inspect", help="Inspect memory system")
    ins.add_argument("--status", help="Filter by status")
    ins.add_argument("--scope", help="Filter by scope")
    ins.add_argument("--task-pattern", help="Filter by task pattern")

    # forget
    forg = sub.add_parser("forget", help="Disable or delete a memory")
    forg.add_argument("id", help="Memory ID to forget")
    forg.add_argument("--hard-delete", action="store_true", help="Permanently delete")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    cmd_map = {
        "capture": cmd_capture,
        "recall": cmd_recall,
        "compound": cmd_compound,
        "review": cmd_review,
        "inspect": cmd_inspect,
        "forget": cmd_forget,
    }

    handler = cmd_map.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    try:
        return handler(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
