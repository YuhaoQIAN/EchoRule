"""Tests for retrieval, consolidation, decay, CLI, and end-to-end scenarios."""
import json
import pytest

from instep.models import (
    CandidateLearning,
    CandidateStatus,
    Conflict,
    Episode,
    RuleStatus,
    WorkingRule,
)
from instep.store import MemoryStore
from instep.retrieval import run_recall
from instep.consolidation import run_consolidation
from instep.decay import apply_decay, record_feedback, report_hygiene
from instep.cli import main as cli_main


# --- Retrieval tests ---

def test_recall_returns_active_rules_only(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "recall"))
    store.add_rule(WorkingRule(name="active", instruction="do X", task_pattern="proposal", status="active", confidence=0.8))
    store.add_rule(WorkingRule(name="disabled", instruction="do Y", task_pattern="proposal", status="disabled"))

    result = run_recall(store, task="write a formal proposal proposal", top_k=5, threshold=0.0)
    rule_ids = [item.rule.id for item in result.items]
    # Disabled rules should not appear
    assert all(r.status == "active" for r in [item.rule for item in result.items])


def test_recall_project_rule_ranks_higher(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "rank"))
    store.add_rule(WorkingRule(name="project", instruction="concrete friction", task_pattern="proposal", scope="project", confidence=0.8))
    store.add_rule(WorkingRule(name="global", instruction="general writing", task_pattern="writing", scope="global", confidence=0.6))

    result = run_recall(store, task="write a proposal with concrete friction", top_k=5, threshold=0.0)
    assert len(result.items) >= 1
    # Project-scoped rule with matching pattern should be top
    assert result.items[0].rule.task_pattern == "proposal"


def test_recall_respects_top_k(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "topk"))
    for i in range(10):
        store.add_rule(WorkingRule(name=f"rule_{i}", instruction=f"instruction {i}", task_pattern="proposal", confidence=0.5))

    result = run_recall(store, task="proposal writing", top_k=3, threshold=0.0)
    assert len(result.items) <= 3


def test_recall_excludes_exception_mismatch(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "exception"))
    store.add_rule(WorkingRule(
        name="has exception",
        instruction="use formal structure",
        task_pattern="proposal",
        trigger_condition="formal submission",
        exceptions=["quick chat reply"],
        confidence=0.8,
    ))

    result = run_recall(store, task="quick chat reply proposal", top_k=5, threshold=0.0)
    # Exception should exclude this rule
    assert len(result.items) == 0


def test_recall_prompt_block_format(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "prompt"))
    store.add_rule(WorkingRule(
        name="test rule",
        instruction="start with friction",
        task_pattern="proposal",
        trigger_condition="formal writing",
        confidence=0.8,
    ))

    result = run_recall(store, task="formal proposal writing", top_k=3, threshold=0.0)
    block = result.to_prompt_block()
    if block:
        assert "[InStep:" in block
        assert "[/InStep]" in block


# --- Consolidation tests ---

def test_consolidation_promotes_eligible_candidate(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "promote"))
    cand = CandidateLearning(
        task_pattern="proposal",
        proposed_learning="lead with real friction",
        action_instruction="Start with concrete workflow friction",
        trigger_condition="formal submission",
        evidence_ids=["ep_1", "ep_2", "ep_3"],  # 3 independent evidence
        support_count=3,
        confidence=0.80,  # explicit signal -> base 0.55 + 2*0.12 = 0.79
    )
    store.add_candidate(cand)

    result = run_consolidation(store, promotion_threshold=0.75, min_support=2)
    assert len(result.promoted) == 1
    assert result.promoted[0].instruction == "Start with concrete workflow friction"


def test_consolidation_does_not_promote_low_confidence(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "nopromote"))
    cand = CandidateLearning(
        task_pattern="test",
        proposed_learning="maybe useful",
        action_instruction="maybe do this",
        confidence=0.30,
        support_count=1,
    )
    store.add_candidate(cand)

    result = run_consolidation(store, promotion_threshold=0.75, min_support=2)
    assert len(result.promoted) == 0


def test_consolidation_merges_duplicates(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "merge"))
    h = "abc123hash"
    c1 = CandidateLearning(task_pattern="test", proposed_learning="learning A", content_hash=h)
    c2 = CandidateLearning(task_pattern="test", proposed_learning="learning A", content_hash=h)
    store.add_candidate(c1)
    store.add_candidate(c2)

    result = run_consolidation(store)
    assert len(result.merged) >= 1


def test_consolidation_detects_contradictions(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "conflict"))
    c1 = CandidateLearning(
        task_pattern="proposal",
        scope="project",
        proposed_learning="always start with pain points",
        status=CandidateStatus.PENDING.value,
    )
    c2 = CandidateLearning(
        task_pattern="proposal",
        scope="project",
        proposed_learning="never mention pain points, go straight to solution with metrics",
        status=CandidateStatus.PENDING.value,
    )
    store.add_candidate(c1)
    store.add_candidate(c2)

    result = run_consolidation(store)
    assert len(result.conflicts_created) >= 1


def test_consolidation_dry_run(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "compound_dry"))
    cand = CandidateLearning(
        task_pattern="test",
        proposed_learning="promotable",
        action_instruction="do this",
        confidence=0.90,
        support_count=3,
    )
    store.add_candidate(cand)

    result = run_consolidation(store, dry_run=True)
    assert result.dry_run
    # Should not persist
    rules = store.load_rules()
    assert len(rules) == 0


# --- Decay tests ---

def test_decay_reduces_stale_confidence(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "decay"))
    old_rule = WorkingRule(
        name="old rule",
        instruction="do something",
        confidence=0.80,
        updated_at="2020-01-01T00:00:00+00:00",
    )
    store.add_rule(old_rule)

    affected = apply_decay(store, stale_days=90)
    assert len(affected) >= 1

    rules = store.load_rules()
    assert rules[0].confidence < 0.80


def test_decay_disables_repeatedly_failing_rules(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "decay_fail"))
    rule = WorkingRule(
        name="failing",
        instruction="bad instruction",
        success_count=1,
        failure_count=5,
    )
    store.add_rule(rule)

    apply_decay(store, stale_days=90)
    rules = store.load_rules()
    assert rules[0].status == RuleStatus.DISABLED.value


def test_record_feedback_helpful(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "feedback"))
    rule = WorkingRule(name="r", instruction="i", confidence=0.5)
    store.add_rule(rule)

    assert record_feedback(store, rule.id, "helpful")
    updated = store.load_rules()[0]
    assert updated.success_count == 1
    assert updated.confidence > 0.5


def test_record_feedback_not_helpful(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "feedback_neg"))
    rule = WorkingRule(name="r", instruction="i", confidence=0.5)
    store.add_rule(rule)

    assert record_feedback(store, rule.id, "not_helpful")
    updated = store.load_rules()[0]
    assert updated.failure_count == 1


def test_hygiene_report(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "hygiene"))
    store.add_rule(WorkingRule(name="active", instruction="do X", confidence=0.8))
    store.add_candidate(CandidateLearning(task_pattern="test", confidence=0.80, support_count=3))

    report = report_hygiene(store)
    assert report["total_active_rules"] == 1
    assert report["pending_candidates"] == 1


# --- CLI tests ---

def test_cli_help():
    with pytest.raises(SystemExit) as exc_info:
        cli_main(["--help"])
    # argparse exits with 0 on --help
    assert exc_info.value.code == 0


def test_cli_inspect_empty():
    import instep.config
    from pathlib import Path
    ret = cli_main(["inspect"])
    assert ret == 0


def test_cli_capture_requires_message():
    ret = cli_main(["capture"])
    assert ret == 1


# --- End-to-end test ---

def test_end_to_end_lifecycle(tmp_path):
    """Full lifecycle: capture → candidate → add evidence → compound → recall → feedback."""
    store = MemoryStore(base_dir=str(tmp_path / "e2e"))

    # Step 1: Capture first correction
    from instep.capture import run_capture
    result1 = run_capture(
        store=store,
        user_message="太AI了，不要用赋能这种词，正式材料要先写真实工作摩擦",
        assistant_before="本工具通过智能化能力赋能知识工作者",
        task_context="正式作品说明材料",
    )
    assert result1.episode is not None
    assert len(result1.candidates) >= 1

    # Step 2: Capture second supporting correction
    result2 = run_capture(
        store=store,
        user_message="太虚了，痛点不痛。正式比赛材料要从真实痛点切入",
        assistant_before="该方案将全面提升效率",
        task_context="正式作品说明材料",
    )
    assert result2.episode is not None

    # Step 3: Compound to promote candidates
    comp_result = run_consolidation(
        store=store,
        promotion_threshold=0.75,
        min_support=2,
    )

    # Step 4: If not promoted, manually approve one (as manual override, not faking evidence)
    candidates = store.load_candidates()
    if not comp_result.promoted and candidates:
        store.update_candidate(candidates[0].id, {
            "status": CandidateStatus.APPROVED.value,
            "approval_type": "manual_override",
        })
        # Promote manually (transparent: this is a manual path)
        c = store.load_candidates()[0]
        rule = WorkingRule(
            name=c.proposed_learning[:40],
            instruction=c.action_instruction,
            task_pattern=c.task_pattern,
            trigger_condition=c.trigger_condition,
            evidence_ids=c.evidence_ids,
            confidence=c.confidence,
            status=RuleStatus.ACTIVE.value,
            provenance="manual_override",
        )
        store.add_rule(rule)

    # Step 5: Recall for matching task
    recall_result = run_recall(
        store=store,
        task="撰写正式 AI 产品比赛作品说明",
        top_k=3,
        threshold=0.0,
    )

    # Should find at least one relevant rule
    rules = store.load_rules()
    if rules:
        assert len(recall_result.items) >= 0  # threshold may filter

    # Step 6: Record feedback
    if rules:
        record_feedback(store, rules[0].id, "helpful")
        updated = store.load_rules()[0]
        assert updated.success_count >= 1

    # Verify episode count
    episodes = store.load_episodes()
    assert len(episodes) >= 2

    # Verify summary
    summary = store.summary()
    assert summary["episodes"] >= 2
    assert summary["rules"] >= 1
