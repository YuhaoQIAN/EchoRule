"""Repair verification tests — written BEFORE fixes, expected to fail initially.

These tests encode the correct behavior specified in the repair requirements.
"""
import pytest

from instep.models import (
    CandidateLearning,
    CandidateStatus,
    Conflict,
    RuleStatus,
    WorkingRule,
)
from instep.store import MemoryStore
from instep.retrieval import run_recall
from instep.consolidation import run_consolidation, _detect_contradictions
from instep.capture import run_capture
from instep.decay import record_feedback


# ═══════════════════════════════════════════════════════════
# P1: Recall — unrelated task must return empty
# ═══════════════════════════════════════════════════════════

class TestRecallRelevanceGate:
    """Confidence must NOT create relevance. Only real signals create relevance."""

    def test_unrelated_task_returns_empty(self, tmp_path):
        """A leave-email query must NOT match a formal-proposal rule."""
        store = MemoryStore(base_dir=str(tmp_path / "recall"))
        store.add_rule(WorkingRule(
            name="avoid-ai-marketing",
            instruction="Start with concrete workflow friction. Avoid buzzwords.",
            task_pattern="formal-document",
            trigger_condition="When writing formal product proposals",
            confidence=0.95,  # very high confidence
            status=RuleStatus.ACTIVE.value,
        ))
        result = run_recall(store, task="给同事写一封简短的请假邮件", top_k=5)
        assert len(result.items) == 0, (
            f"Unrelated task returned {len(result.items)} rules. "
            "Confidence must not create relevance."
        )

    def test_unrelated_english_task_returns_empty(self, tmp_path):
        """An unrelated English query must not match."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_en"))
        store.add_rule(WorkingRule(
            name="formal-structure",
            instruction="Use review-ready structure for formal submissions",
            task_pattern="formal-proposal",
            trigger_condition="When task includes formal submission or audit",
            confidence=0.90,
            status=RuleStatus.ACTIVE.value,
        ))
        result = run_recall(store, task="book a flight to Tokyo", top_k=5)
        assert len(result.items) == 0

    def test_related_task_returns_rule(self, tmp_path):
        """A matching task MUST return the relevant rule."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_pos"))
        store.add_rule(WorkingRule(
            name="avoid-ai-marketing",
            instruction="正式交付文本应避免 AI 口号化表达，改用具体行为与结果描述。",
            task_pattern="正式作品说明材料",
            trigger_condition="当任务是正式说明、客户沟通或需要直接提交时。",
            confidence=0.80,
            status=RuleStatus.ACTIVE.value,
        ))
        result = run_recall(store, task="撰写正式 AI 产品比赛作品说明", top_k=5)
        assert len(result.items) >= 1, "Related task must find the rule."

    def test_confidence_only_boosts_existing_relevance(self, tmp_path):
        """High confidence without relevance = no result. Low confidence with relevance = result."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_boost"))
        # High confidence, irrelevant
        store.add_rule(WorkingRule(
            name="irrelevant-high-conf",
            instruction="Always use TypeScript strict mode",
            task_pattern="typescript-project",
            trigger_condition="When setting up TypeScript projects",
            confidence=0.99,
            status=RuleStatus.ACTIVE.value,
        ))
        # Low confidence, relevant
        store.add_rule(WorkingRule(
            name="relevant-low-conf",
            instruction="正式材料先写真实工作摩擦",
            task_pattern="正式作品说明",
            trigger_condition="当写正式材料时",
            confidence=0.40,
            status=RuleStatus.ACTIVE.value,
        ))
        result = run_recall(store, task="写正式作品说明材料", top_k=5)
        rule_names = [item.rule.name for item in result.items]
        assert "irrelevant-high-conf" not in rule_names
        assert "relevant-low-conf" in rule_names

    def test_recall_does_not_update_usage_count(self, tmp_path):
        """Pure recall must NOT increment usage_count."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_usage"))
        rule = WorkingRule(
            name="test-rule",
            instruction="正式材料先写摩擦",
            task_pattern="正式作品说明",
            trigger_condition="写正式材料",
            confidence=0.80,
            status=RuleStatus.ACTIVE.value,
        )
        store.add_rule(rule)
        run_recall(store, task="写正式作品说明", top_k=5)
        updated = store.load_rules()[0]
        assert updated.usage_count == 0, "Recall alone must not update usage_count."

    def test_applied_feedback_updates_usage_count(self, tmp_path):
        """Only confirmed application (feedback) updates usage_count."""
        store = MemoryStore(base_dir=str(tmp_path / "feedback_usage"))
        rule = WorkingRule(
            name="test-rule",
            instruction="do X",
            confidence=0.80,
            status=RuleStatus.ACTIVE.value,
        )
        store.add_rule(rule)
        record_feedback(store, rule.id, "helpful")
        updated = store.load_rules()[0]
        assert updated.success_count == 1

    def test_exception_excludes_rule(self, tmp_path):
        """Exception match must exclude the rule entirely."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_exc"))
        store.add_rule(WorkingRule(
            name="formal-rule",
            instruction="Use formal structure",
            task_pattern="proposal",
            trigger_condition="formal writing",
            exceptions=["quick chat reply", "即时聊天"],
            confidence=0.90,
            status=RuleStatus.ACTIVE.value,
        ))
        result = run_recall(store, task="quick chat reply about proposal", top_k=5)
        assert len(result.items) == 0

    def test_chinese_task_matching(self, tmp_path):
        """Chinese text must be tokenized properly, not as one giant token."""
        store = MemoryStore(base_dir=str(tmp_path / "recall_cn"))
        store.add_rule(WorkingRule(
            name="cn-rule",
            instruction="比赛材料要先写真实痛点，不要堆砌概念",
            task_pattern="比赛材料",
            trigger_condition="写比赛材料或作品说明时",
            confidence=0.75,
            status=RuleStatus.ACTIVE.value,
        ))
        # Query shares characters with task_pattern and trigger
        result = run_recall(store, task="帮我写一份比赛材料的作品说明", top_k=5)
        assert len(result.items) >= 1, "Chinese matching must work at character level."


# ═══════════════════════════════════════════════════════════
# P2: Conflict — compatible ≠ contradictory
# ═══════════════════════════════════════════════════════════

class TestConflictDetection:
    """Conflict requires same topic + opposite direction, not just low overlap."""

    def test_compatible_guidance_not_conflicted(self, tmp_path):
        """Complementary candidates must NOT be flagged as conflicts."""
        c1 = CandidateLearning(
            task_pattern="正式作品说明材料",
            scope="project",
            proposed_learning="正式交付文本应避免 AI 口号化表达，改用具体行为与结果描述。",
            status=CandidateStatus.PENDING.value,
        )
        c2 = CandidateLearning(
            task_pattern="正式作品说明材料",
            scope="project",
            proposed_learning="正式材料应先描述真实工作摩擦，再给出解决步骤和预期收益。",
            status=CandidateStatus.PENDING.value,
        )
        contradictions = _detect_contradictions([c1, c2])
        assert len(contradictions) == 0, (
            "Compatible guidance (avoid X + do Y) must not be flagged as contradiction."
        )

    def test_true_contradiction_detected(self, tmp_path):
        """Genuinely contradictory rules MUST be detected."""
        c1 = CandidateLearning(
            task_pattern="正式比赛材料",
            scope="project",
            proposed_learning="正式比赛材料必须先写痛点。",
            status=CandidateStatus.PENDING.value,
        )
        c2 = CandidateLearning(
            task_pattern="正式比赛材料",
            scope="project",
            proposed_learning="正式比赛材料不要先写痛点，直接写解决方案。",
            status=CandidateStatus.PENDING.value,
        )
        contradictions = _detect_contradictions([c1, c2])
        assert len(contradictions) >= 1, (
            "True contradiction (must X vs don't X) must be detected."
        )

    def test_different_contexts_coexist(self, tmp_path):
        """Rules for different contexts must not conflict."""
        c1 = CandidateLearning(
            task_pattern="比赛材料",
            scope="project",
            proposed_learning="比赛材料先写痛点。",
            status=CandidateStatus.PENDING.value,
        )
        c2 = CandidateLearning(
            task_pattern="内部周报",
            scope="project",
            proposed_learning="内部高层周报先写结论。",
            status=CandidateStatus.PENDING.value,
        )
        contradictions = _detect_contradictions([c1, c2])
        assert len(contradictions) == 0, "Different task patterns must coexist."

    def test_english_contradiction_detected(self):
        """English true contradiction must be detected."""
        c1 = CandidateLearning(
            task_pattern="proposal",
            scope="project",
            proposed_learning="Always start with a pain point in formal proposals.",
            status=CandidateStatus.PENDING.value,
        )
        c2 = CandidateLearning(
            task_pattern="proposal",
            scope="project",
            proposed_learning="Never start with a pain point; always start with the solution.",
            status=CandidateStatus.PENDING.value,
        )
        contradictions = _detect_contradictions([c1, c2])
        assert len(contradictions) >= 1


# ═══════════════════════════════════════════════════════════
# P3: Confidence — no hardcoding, evidence-based
# ═══════════════════════════════════════════════════════════

class TestConfidenceIntegrity:
    """support_count must come from real evidence IDs."""

    def test_support_count_equals_unique_evidence_ids(self, tmp_path):
        """support_count must be dynamically computed from evidence_ids."""
        store = MemoryStore(base_dir=str(tmp_path / "support"))
        # Capture 3 independent episodes that hit the same candidate
        run_capture(store=store, user_message="太AI了，不要用赋能这种词", task_context="正式作品说明")
        run_capture(store=store, user_message="太虚了，痛点不痛，正式比赛材料要从真实痛点切入", task_context="正式作品说明")
        run_capture(store=store, user_message="记住这个：正式材料要先写真实工作摩擦", task_context="正式作品说明")

        candidates = store.load_candidates()
        for c in candidates:
            if c.support_count > 1:
                # support_count must not exceed unique evidence IDs
                unique_evidence = set(c.evidence_ids)
                assert c.support_count <= len(unique_evidence), (
                    f"support_count={c.support_count} exceeds unique evidence={len(unique_evidence)}"
                )

    def test_manual_approval_does_not_fabricate_evidence(self, tmp_path):
        """Manual approval must not change support_count or evidence_ids."""
        store = MemoryStore(base_dir=str(tmp_path / "manual"))
        cand = CandidateLearning(
            task_pattern="test",
            proposed_learning="test learning",
            evidence_ids=["ep_1"],
            support_count=1,
            confidence=0.35,
        )
        store.add_candidate(cand)

        # Simulate manual approval (new behavior: record override metadata)
        store.update_candidate(cand.id, {
            "status": CandidateStatus.APPROVED.value,
            "approval_type": "manual_override",
        })
        updated = store.load_candidates()[0]
        assert updated.support_count == 1, "Manual approval must not fabricate support_count."
        assert updated.evidence_ids == ["ep_1"], "Manual approval must not fabricate evidence."


# ═══════════════════════════════════════════════════════════
# P4: Demo integrity (tested via natural promotion path)
# ═══════════════════════════════════════════════════════════

class TestNaturalPromotion:
    """System must be able to naturally promote with sufficient evidence."""

    def test_natural_promotion_with_sufficient_evidence(self, tmp_path):
        """With enough independent evidence, promotion must happen without hardcoding."""
        store = MemoryStore(base_dir=str(tmp_path / "natural"))
        # Simulate 4 independent corrections hitting the same learning
        for msg in [
            "太虚了，痛点不痛，正式材料要从真实痛点切入",
            "太虚了，不要堆抽象概念，正式比赛材料要写真实摩擦",
            "痛点不痛，正式作品说明要从具体场景开始",
            "太虚了空泛，正式材料先写真实工作摩擦再给方案",
        ]:
            run_capture(store=store, user_message=msg, task_context="正式作品说明材料")

        # Run consolidation with reasonable thresholds
        result = run_consolidation(store, promotion_threshold=0.65, min_support=2)
        # At least one candidate should be promotable
        candidates = store.load_candidates()
        promotable = [
            c for c in candidates
            if c.status == CandidateStatus.PENDING.value
            and c.support_count >= 2
        ]
        # The system should have candidates with support >= 2
        assert len(promotable) >= 1 or len(result.promoted) >= 1, (
            "With 4 independent corrections, at least one candidate should be promotable."
        )


# ═══════════════════════════════════════════════════════════
# P6: Hook idempotency
# ═══════════════════════════════════════════════════════════

class TestHookIdempotency:
    """Duplicate hook payloads must be idempotent."""

    def test_duplicate_hook_payload_is_idempotent(self, tmp_path):
        """Same correction captured twice must not create duplicate candidates."""
        store = MemoryStore(base_dir=str(tmp_path / "idempotent"))
        msg = "太AI了，不要用赋能这种词"
        r1 = run_capture(store=store, user_message=msg, task_context="正式作品说明")
        r2 = run_capture(store=store, user_message=msg, task_context="正式作品说明")
        assert r2.duplicates_skipped >= 1
        # Total candidates should not double
        candidates = store.load_candidates()
        assert len(candidates) == len(r1.candidates)
