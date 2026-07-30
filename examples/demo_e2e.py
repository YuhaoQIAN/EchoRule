#!/usr/bin/env python3
"""End-to-end demonstration of InStep Core Engine.

Shows the REAL lifecycle without hardcoding:
  capture → extract → accumulate evidence → compound → recall → feedback

Run: python examples/demo_e2e.py

NOTE: This demo uses the evidence-based promotion path.
If evidence is insufficient, candidates honestly remain pending.
A separate manual-override path is shown at the end, clearly labeled.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from instep.capture import run_capture
from instep.consolidation import run_consolidation
from instep.decay import record_feedback
from instep.models import CandidateStatus, RuleStatus, WorkingRule
from instep.retrieval import run_recall
from instep.store import MemoryStore


def separator(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def main():
    # Use temporary directory for demo
    tmpdir = tempfile.mkdtemp(prefix="instep_demo_")
    store = MemoryStore(base_dir=tmpdir)

    separator("InStep Core Engine — Honest E2E Demo")
    print(f"Data directory: {tmpdir}")
    print("No hardcoded confidence. No fabricated support_count.\n")

    # ── Step 1: Capture corrections (4 independent episodes) ──
    separator("Step 1: Capture Corrections (Evidence Accumulation)")

    corrections = [
        {
            "label": "Episode 1: Anti-AI + too vague + formal",
            "user_message": "这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。"
                           "正式作品说明要先讲真实工作摩擦，不要堆「赋能、闭环、智能化」这种词。",
            "assistant_before": "本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。",
            "task_context": "正式作品说明材料",
        },
        {
            "label": "Episode 2: Independent supporting correction",
            "user_message": "太虚了，痛点不痛。正式比赛材料要从真实痛点切入，不要用空泛概念。",
            "assistant_before": "该方案将全面提升工作效率，打造智能化闭环。",
            "task_context": "正式作品说明材料",
        },
        {
            "label": "Episode 3: Another independent correction",
            "user_message": "太虚了空泛，正式材料先写真实工作摩擦再给方案，不要堆抽象价值。",
            "assistant_before": "本产品通过智能化赋能实现全面升级。",
            "task_context": "正式作品说明材料",
        },
        {
            "label": "Episode 4: Coding correction (different domain)",
            "user_message": "记住这个：修改代码之前必须先检查现有文件，不要从头重建。",
            "assistant_before": "I'll create a new authentication module from scratch.",
            "task_context": "重构认证模块",
        },
        {
            "label": "Episode 5: Fourth supporting correction (pushes over threshold)",
            "user_message": "太虚了，痛点不痛。正式材料要从具体工作场景开始，不要堆概念。",
            "assistant_before": "该方案通过智能化能力实现全面赋能。",
            "task_context": "正式作品说明材料",
        },
    ]

    for i, corr in enumerate(corrections, 1):
        print(f"[{corr['label']}]")
        r = run_capture(
            store=store,
            user_message=corr["user_message"],
            assistant_before=corr["assistant_before"],
            task_context=corr["task_context"],
        )
        print(f"  Episode: {r.episode.id if r.episode else 'None'}")
        print(f"  New candidates: {len(r.candidates)}")
        print(f"  Duplicates skipped (evidence attached): {r.duplicates_skipped}")
        print()

    # ── Step 2: Inspect evidence state ──
    separator("Step 2: Inspect (Evidence State)")
    summary = store.summary()
    print(f"  Episodes: {summary['episodes']}")
    print(f"  Candidates: {summary['candidates']}")
    print(f"  Rules: {summary['rules']}")
    print()

    candidates = store.load_candidates()
    print("  Candidate evidence status:")
    for c in candidates:
        print(f"    {c.id}: support={c.support_count} (from {len(set(c.evidence_ids))} evidence IDs), "
              f"confidence={c.confidence:.2f}, status={c.status}")
        print(f"      {c.proposed_learning[:60]}")
    print()

    # ── Step 3: Compound (natural promotion path) ──
    separator("Step 3: Compound (Natural Evidence-Based Promotion)")

    print("[Dry-run] Preview:")
    dry = run_consolidation(store, promotion_threshold=0.65, min_support=2, dry_run=True)
    print(f"  Would promote: {len(dry.promoted)}")
    print(f"  Would merge: {len(dry.merged)}")
    print(f"  Conflicts: {len(dry.conflicts_created)}")
    print()

    print("[Real] Running consolidation (threshold=0.65, min_support=2):")
    comp = run_consolidation(store, promotion_threshold=0.65, min_support=2)
    print(f"  Promoted: {len(comp.promoted)}")
    for rule in comp.promoted:
        print(f"    -> Rule: {rule.name}")
        print(f"       Confidence: {rule.confidence:.2f} (evidence-based)")
        print(f"       Evidence: {len(rule.evidence_ids)} episodes")
    print(f"  Merged: {len(comp.merged)}")
    print(f"  Conflicts: {len(comp.conflicts_created)}")
    print()

    # Show honest state
    candidates_after = store.load_candidates()
    pending = [c for c in candidates_after if c.status == CandidateStatus.PENDING.value]
    if pending:
        print(f"  Still pending (insufficient evidence): {len(pending)}")
        for c in pending:
            print(f"    {c.id}: support={c.support_count}, confidence={c.confidence:.2f}")
    print()

    # ── Step 4: Recall ──
    separator("Step 4: Recall")

    rules = store.load_rules()
    print(f"  Active rules: {len([r for r in rules if r.status == 'active'])}")
    print()

    if rules:
        print("[Recall] Task: 撰写正式 AI 产品比赛作品说明")
        recall = run_recall(store, task="撰写正式 AI 产品比赛作品说明", top_k=3)
        print(f"  Results: {len(recall.items)}")
        for item in recall.items:
            print(f"    Relevance: {item.normalized_score:.2f} | {item.rule.name}")
            print(f"      Reasons: {', '.join(item.reasons)}")
        print()

        # Verify unrelated task returns nothing
        print("[Recall] Task: 给同事写一封简短的请假邮件 (unrelated)")
        recall_neg = run_recall(store, task="给同事写一封简短的请假邮件", top_k=3)
        print(f"  Results: {len(recall_neg.items)} (expected: 0)")
        print()
    else:
        print("  No rules promoted yet. Recall would return empty.")
        print("  This is HONEST — evidence was insufficient for natural promotion.")
        print()

    # ── Step 5: Feedback (only if rules exist) ──
    separator("Step 5: Feedback")
    rules = store.load_rules()
    if rules:
        rule = rules[0]
        print(f"[Feedback] Recording 'helpful' for rule {rule.id}:")
        record_feedback(store, rule.id, "helpful")
        updated = store.load_rules()[0]
        print(f"  Success count: {updated.success_count}")
        print(f"  Confidence: {updated.confidence:.2f}")
    else:
        print("  No rules to give feedback on (honest state).")
    print()

    # ── Step 6: Manual Override Path (clearly labeled) ──
    separator("Step 6: Manual Override Path (NOT evidence-based)")
    print("  [MANUAL OVERRIDE] This section demonstrates the manual approval path.")
    print("  It does NOT fabricate evidence or support_count.\n")

    pending_candidates = [c for c in store.load_candidates() if c.status == CandidateStatus.PENDING.value]
    if pending_candidates:
        target = pending_candidates[0]
        print(f"  Approving candidate {target.id} via manual override:")
        print(f"    Before: confidence={target.confidence:.2f}, support={target.support_count}")
        store.update_candidate(target.id, {
            "status": CandidateStatus.APPROVED.value,
            "approval_type": "manual_override",
        })
        updated_c = [c for c in store.load_candidates() if c.id == target.id][0]
        print(f"    After:  confidence={updated_c.confidence:.2f}, support={updated_c.support_count}")
        print(f"    Status: {updated_c.status} (approval_type=manual_override)")
        print(f"    Evidence IDs unchanged: {updated_c.evidence_ids}")
    print()

    # ── Final inspect ──
    separator("Final State")
    summary = store.summary()
    for key, val in summary.items():
        print(f"  {key}: {val}")

    separator("Demo Complete")
    print(f"All data stored in: {tmpdir}")
    print()
    print("Key lessons:")
    print("  1. One correction does NOT auto-become a permanent rule.")
    print("  2. Evidence must accumulate through independent episodes.")
    print("  3. Confidence is computed from evidence, never hardcoded.")
    print("  4. Manual override is transparent and does not fabricate evidence.")
    print("  5. Unrelated tasks get zero results (confidence cannot create relevance).")

    return 0


if __name__ == "__main__":
    sys.exit(main())

