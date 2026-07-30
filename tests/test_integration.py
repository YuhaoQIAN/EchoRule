"""Tests for InStep Integration Contract, user isolation, Coze adapter, and entry scripts."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from instep.integration import (
    capture,
    feedback,
    forget,
    get_user_store,
    recall,
    resolve_user_namespace,
)
from instep.adapters.coze import (
    format_skill_response,
    parse_capture_payload,
    parse_feedback_payload,
    parse_forget_payload,
    parse_recall_payload,
)
from instep.consolidation import _detect_contradictions
from instep.models import CandidateLearning, WorkingRule


# --- Fixtures ---

@pytest.fixture
def tmp_base(tmp_path):
    """Temporary base directory for isolated stores."""
    return str(tmp_path / "memory")


# ============================================================
# Integration Contract Schema Tests
# ============================================================

class TestCaptureContract:
    """Verify capture operation conforms to contract."""

    def test_capture_returns_required_keys(self, tmp_base):
        result = capture(
            user_id="schema_user",
            user_correction="太虚了，先写痛点",
            task_context="正式材料",
            base_dir=tmp_base,
        )
        assert "status" in result
        assert "episode_id" in result
        assert "candidate_ids" in result
        assert "candidate_summaries" in result
        assert "reason" in result

    def test_capture_status_values(self, tmp_base):
        result = capture(
            user_id="schema_user",
            user_correction="不对，重写。正式材料先写摩擦。",
            task_context="正式材料",
            base_dir=tmp_base,
        )
        assert result["status"] in ("captured", "ignored", "duplicate", "needs_review")

    def test_capture_empty_correction_ignored(self, tmp_base):
        result = capture(
            user_id="schema_user",
            user_correction="",
            base_dir=tmp_base,
        )
        assert result["status"] == "ignored"

    def test_capture_explicit_remember(self, tmp_base):
        result = capture(
            user_id="schema_user",
            user_correction="正式材料先写摩擦",
            explicit_remember=True,
            base_dir=tmp_base,
        )
        assert result["status"] == "captured"
        assert result["episode_id"] is not None


class TestRecallContract:
    """Verify recall operation conforms to contract."""

    def test_recall_returns_required_keys(self, tmp_base):
        result = recall(
            user_id="schema_user",
            task_description="写一个脚本",
            base_dir=tmp_base,
        )
        assert "status" in result
        assert "matches" in result
        assert "context_block" in result

    def test_recall_no_match_structure(self, tmp_base):
        result = recall(
            user_id="schema_user",
            task_description="给同事写请假邮件",
            base_dir=tmp_base,
        )
        assert result["status"] == "no_match"
        assert result["matches"] == []
        assert result["context_block"] == ""

    def test_recall_match_structure(self, tmp_base):
        # First create a rule via store
        store = get_user_store("recall_user", "default", tmp_base)
        store.add_rule(WorkingRule(
            name="test_rule",
            instruction="正式材料先写摩擦",
            task_pattern="正式作品说明",
            trigger_condition="写正式材料",
            confidence=0.80,
            status="active",
        ))
        result = recall(
            user_id="recall_user",
            task_description="撰写正式作品说明",
            base_dir=tmp_base,
        )
        assert result["status"] == "matched"
        assert len(result["matches"]) >= 1
        match = result["matches"][0]
        assert "rule_id" in match
        assert "instruction" in match
        assert "match_reason" in match
        assert "exceptions" in match
        assert "relevance" in match
        assert 0.0 <= match["relevance"] <= 1.0


class TestFeedbackContract:
    """Verify feedback operation conforms to contract."""

    def test_feedback_returns_required_keys(self, tmp_base):
        result = feedback(
            user_id="schema_user",
            rule_id="nonexistent",
            outcome="helpful",
            base_dir=tmp_base,
        )
        assert "status" in result
        assert "rule_id" in result
        assert "reason" in result

    def test_feedback_invalid_outcome(self, tmp_base):
        result = feedback(
            user_id="schema_user",
            rule_id="rule_x",
            outcome="invalid_value",
            base_dir=tmp_base,
        )
        assert result["status"] == "invalid_outcome"

    def test_feedback_not_found(self, tmp_base):
        result = feedback(
            user_id="schema_user",
            rule_id="nonexistent_rule",
            outcome="helpful",
            base_dir=tmp_base,
        )
        assert result["status"] == "not_found"


class TestForgetContract:
    """Verify forget operation conforms to contract."""

    def test_forget_returns_required_keys(self, tmp_base):
        result = forget(
            user_id="schema_user",
            memory_id="nonexistent",
            action="disable",
            base_dir=tmp_base,
        )
        assert "status" in result
        assert "memory_id" in result
        assert "reason" in result

    def test_forget_invalid_action(self, tmp_base):
        result = forget(
            user_id="schema_user",
            memory_id="rule_x",
            action="explode",
            base_dir=tmp_base,
        )
        assert result["status"] == "invalid_action"

    def test_forget_disable_rule(self, tmp_base):
        store = get_user_store("forget_user", "default", tmp_base)
        rule = store.add_rule(WorkingRule(
            name="to_forget",
            instruction="test instruction",
            status="active",
        ))
        result = forget(
            user_id="forget_user",
            memory_id=rule.id,
            action="disable",
            base_dir=tmp_base,
        )
        assert result["status"] == "done"
        assert result["action_taken"] == "disable"
        # Verify rule is disabled
        rules = store.load_rules()
        updated = next(r for r in rules if r.id == rule.id)
        assert updated.status == "disabled"


# ============================================================
# User Isolation Tests
# ============================================================

class TestUserIsolation:
    """Verify complete isolation between users."""

    def test_two_users_fully_isolated(self, tmp_base):
        """User A captures, User B cannot see it."""
        # User A captures
        capture(
            user_id="user_alpha",
            user_correction="太虚了痛点不痛，正式材料先写摩擦",
            task_context="正式材料",
            project_scope="shared_project",
            base_dir=tmp_base,
        )

        # User B recalls same topic — should get nothing
        result = recall(
            user_id="user_beta",
            task_description="撰写正式作品说明",
            project_scope="shared_project",
            base_dir=tmp_base,
        )
        assert result["status"] == "no_match"
        assert result["matches"] == []

    def test_same_user_can_recall_own_data(self, tmp_base):
        """User A can recall their own rules after promotion."""
        store = get_user_store("user_gamma", "proj", tmp_base)
        store.add_rule(WorkingRule(
            name="gamma_rule",
            instruction="正式材料先写摩擦",
            task_pattern="正式作品说明",
            confidence=0.80,
            status="active",
        ))
        result = recall(
            user_id="user_gamma",
            task_description="撰写正式作品说明",
            project_scope="proj",
            base_dir=tmp_base,
        )
        assert result["status"] == "matched"

    def test_different_projects_isolated(self, tmp_base):
        """Same user, different project scopes are isolated."""
        store = get_user_store("user_delta", "project_a", tmp_base)
        store.add_rule(WorkingRule(
            name="delta_rule",
            instruction="项目A的规则",
            task_pattern="项目A任务",
            confidence=0.80,
            status="active",
        ))
        # Recall from project_b should find nothing
        result = recall(
            user_id="user_delta",
            task_description="项目A任务",
            project_scope="project_b",
            base_dir=tmp_base,
        )
        assert result["status"] == "no_match"

    def test_namespace_uses_hash_not_raw_id(self, tmp_base):
        """Directory name should be a hash, not the raw user_id."""
        ns_path = resolve_user_namespace("sensitive_username", "default", tmp_base)
        # The user_id should NOT appear in the path
        assert "sensitive_username" not in str(ns_path)
        # Should contain a hex hash
        parts = Path(ns_path).parts
        user_dir = parts[-2]  # second to last
        assert len(user_dir) == 16
        assert all(c in "0123456789abcdef" for c in user_dir)


# ============================================================
# Path Traversal Tests
# ============================================================

class TestPathTraversal:
    """Verify path traversal attacks are rejected."""

    def test_dotdot_in_user_id_rejected(self, tmp_base):
        with pytest.raises(ValueError, match="traversal"):
            resolve_user_namespace("../../etc/passwd", "default", tmp_base)

    def test_slash_in_user_id_rejected(self, tmp_base):
        with pytest.raises(ValueError, match="traversal"):
            resolve_user_namespace("user/../../root", "default", tmp_base)

    def test_backslash_in_user_id_rejected(self, tmp_base):
        with pytest.raises(ValueError, match="traversal"):
            resolve_user_namespace("user\\..\\..\\root", "default", tmp_base)

    def test_absolute_path_user_id_rejected(self, tmp_base):
        with pytest.raises(ValueError):
            resolve_user_namespace("/etc/passwd", "default", tmp_base)

    def test_empty_user_id_rejected(self, tmp_base):
        with pytest.raises(ValueError, match="required"):
            resolve_user_namespace("", "default", tmp_base)

    def test_dotdot_scope_sanitized(self, tmp_base):
        ns_path = resolve_user_namespace("valid_user", "../../evil", tmp_base)
        assert ".." not in str(ns_path).replace(str(tmp_base), "")

    def test_capture_with_traversal_user_returns_error(self, tmp_base):
        result = capture(
            user_id="../../etc",
            user_correction="test",
            base_dir=tmp_base,
        )
        assert result.get("status") == "error"
        assert result.get("error_code") == "ISOLATION_VIOLATION"


# ============================================================
# Coze Adapter Parsing Tests
# ============================================================

class TestCozeAdapterParsing:
    """Verify Coze adapter payload parsing."""

    def test_parse_capture_from_json_string(self):
        raw = json.dumps({
            "user_id": "coze_u1",
            "user_correction": "太虚了",
            "task_context": "正式材料",
        })
        payload = parse_capture_payload(raw)
        assert payload.user_id == "coze_u1"
        assert payload.user_correction == "太虚了"
        assert payload.project_scope == "default"

    def test_parse_capture_from_dict(self):
        payload = parse_capture_payload({
            "user_id": "coze_u2",
            "user_correction": "重写",
            "explicit_remember": True,
        })
        assert payload.user_id == "coze_u2"
        assert payload.explicit_remember is True

    def test_parse_capture_wrapped_input(self):
        raw = json.dumps({
            "input": {
                "user_id": "coze_u3",
                "user_correction": "不对",
            }
        })
        payload = parse_capture_payload(raw)
        assert payload.user_id == "coze_u3"

    def test_parse_capture_missing_user_id_ok(self):
        """user_id is optional — resolved by resolve_identity()."""
        payload = parse_capture_payload({"user_correction": "test"})
        assert payload.user_id == ""

    def test_parse_capture_missing_correction_raises(self):
        with pytest.raises(ValueError, match="user_correction"):
            parse_capture_payload({"user_id": "u1"})

    def test_parse_recall_valid(self):
        payload = parse_recall_payload({
            "user_id": "u1",
            "task_description": "写正式材料",
            "top_k": 5,
        })
        assert payload.top_k == 5

    def test_parse_recall_caps_top_k(self):
        payload = parse_recall_payload({
            "user_id": "u1",
            "task_description": "test",
            "top_k": 99,
        })
        assert payload.top_k == 10

    def test_parse_recall_missing_task_raises(self):
        with pytest.raises(ValueError, match="task_description"):
            parse_recall_payload({"user_id": "u1"})

    def test_parse_feedback_valid(self):
        payload = parse_feedback_payload({
            "user_id": "u1",
            "rule_id": "rule_abc",
            "outcome": "helpful",
        })
        assert payload.outcome == "helpful"

    def test_parse_forget_valid(self):
        payload = parse_forget_payload({
            "user_id": "u1",
            "memory_id": "rule_xyz",
            "action": "hard_delete",
        })
        assert payload.action == "hard_delete"

    def test_parse_invalid_json_raises(self):
        with pytest.raises(ValueError, match="Invalid JSON"):
            parse_capture_payload("not json at all")

    def test_parse_empty_string_raises(self):
        with pytest.raises(ValueError, match="Empty"):
            parse_capture_payload("")


class TestFormatSkillResponse:
    """Verify response formatting."""

    def test_format_capture_response(self):
        result = {
            "status": "captured",
            "episode_id": "ep_123",
            "candidate_ids": ["cand_1"],
            "candidate_summaries": ["先写摩擦"],
            "reason": "ok",
        }
        text = format_skill_response(result)
        assert "ep_123" in text
        assert "先写摩擦" in text

    def test_format_no_match_response(self):
        result = {"status": "no_match", "matches": [], "context_block": ""}
        text = format_skill_response(result)
        assert "No relevant rules" in text

    def test_format_error_response(self):
        result = {"status": "error", "reason": "something broke"}
        text = format_skill_response(result)
        assert "Error" in text
        assert "something broke" in text


# ============================================================
# Entry Script Subprocess Tests
# ============================================================

class TestEntryScriptSubprocess:
    """Verify entry scripts work as subprocesses."""

    @pytest.fixture
    def scripts_dir(self):
        return Path(__file__).resolve().parent.parent / "dist" / "coze-skill" / "scripts"

    def test_capture_entry_subprocess(self, scripts_dir, tmp_base):
        payload = json.dumps({
            "user_id": "sub_user",
            "user_correction": "太虚了痛点不痛，正式材料先写摩擦",
            "task_context": "正式材料",
        })
        result = subprocess.run(
            [sys.executable, str(scripts_dir / "capture_entry.py"), payload],
            capture_output=True, timeout=30,
            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
        )
        assert result.returncode == 0
        stdout = result.stdout.decode("utf-8", errors="replace")
        out = json.loads(stdout)
        assert out["status"] in ("captured", "ignored", "duplicate")

    def test_recall_entry_subprocess(self, scripts_dir):
        payload = json.dumps({
            "user_id": "sub_user",
            "task_description": "写一个脚本",
        })
        result = subprocess.run(
            [sys.executable, str(scripts_dir / "recall_entry.py"), payload],
            capture_output=True, timeout=30,
            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
        )
        assert result.returncode == 0
        stdout = result.stdout.decode("utf-8", errors="replace")
        out = json.loads(stdout)
        assert out["status"] in ("matched", "no_match")

    def test_capture_entry_no_input(self, scripts_dir):
        result = subprocess.run(
            [sys.executable, str(scripts_dir / "capture_entry.py")],
            capture_output=True, timeout=30,
            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
        )
        assert result.returncode == 1

    def test_feedback_entry_subprocess(self, scripts_dir):
        payload = json.dumps({
            "user_id": "sub_user",
            "rule_id": "nonexistent",
            "outcome": "helpful",
        })
        result = subprocess.run(
            [sys.executable, str(scripts_dir / "feedback_entry.py"), payload],
            capture_output=True, timeout=30,
            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
        )
        assert result.returncode == 0

    def test_forget_entry_subprocess(self, scripts_dir):
        payload = json.dumps({
            "user_id": "sub_user",
            "memory_id": "nonexistent",
            "action": "disable",
        })
        result = subprocess.run(
            [sys.executable, str(scripts_dir / "forget_entry.py"), payload],
            capture_output=True, timeout=30,
            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
        )
        assert result.returncode == 0


# ============================================================
# Conflict Detection Integration Tests
# ============================================================

class TestConflictIntegration:
    """Verify conflict detection via integration test data scenarios."""

    def test_true_contradiction_detected(self):
        c1 = CandidateLearning(
            task_pattern="正式比赛材料", scope="project",
            proposed_learning="正式比赛材料必须先写痛点。",
            status="pending",
        )
        c2 = CandidateLearning(
            task_pattern="正式比赛材料", scope="project",
            proposed_learning="正式比赛材料不要先写痛点，直接写解决方案。",
            status="pending",
        )
        conflicts = _detect_contradictions([c1, c2])
        assert len(conflicts) >= 1

    def test_compatible_guidance_no_conflict(self):
        c1 = CandidateLearning(
            task_pattern="正式作品说明材料", scope="project",
            proposed_learning="正式交付文本应避免 AI 口号化表达，改用具体行为与结果描述。",
            status="pending",
        )
        c2 = CandidateLearning(
            task_pattern="正式作品说明材料", scope="project",
            proposed_learning="正式材料应先描述真实工作摩擦，再给出解决步骤和预期收益。",
            status="pending",
        )
        conflicts = _detect_contradictions([c1, c2])
        assert len(conflicts) == 0

    def test_different_contexts_coexist(self):
        c1 = CandidateLearning(
            task_pattern="比赛材料", scope="project",
            proposed_learning="比赛材料先写痛点。",
            status="pending",
        )
        c2 = CandidateLearning(
            task_pattern="内部高层周报", scope="project",
            proposed_learning="内部高层周报先写结论。",
            status="pending",
        )
        conflicts = _detect_contradictions([c1, c2])
        assert len(conflicts) == 0


# ============================================================
# End-to-End Integration Scenario
# ============================================================

class TestEndToEndIntegration:
    """Full lifecycle through integration API."""

    def test_capture_compound_recall_lifecycle(self, tmp_base):
        """Capture multiple corrections → compound → recall."""
        from instep.consolidation import run_consolidation

        # Capture 4 independent corrections
        corrections = [
            "太虚了痛点不痛，正式材料要从真实痛点切入",
            "太虚了不要堆概念，正式比赛材料要写摩擦",
            "痛点不痛，正式作品说明要从场景开始",
            "太虚了空泛，正式材料先写摩擦再给方案",
        ]
        for msg in corrections:
            capture(
                user_id="lifecycle_user",
                user_correction=msg,
                task_context="正式作品说明材料",
                project_scope="competition",
                base_dir=tmp_base,
            )

        # Compound
        store = get_user_store("lifecycle_user", "competition", tmp_base)
        run_consolidation(store, promotion_threshold=0.65, min_support=2)

        # Recall relevant task
        result = recall(
            user_id="lifecycle_user",
            task_description="撰写正式 AI 产品比赛作品说明",
            project_scope="competition",
            base_dir=tmp_base,
        )
        assert result["status"] == "matched"
        assert len(result["matches"]) >= 1

        # Recall unrelated task
        result_neg = recall(
            user_id="lifecycle_user",
            task_description="给同事写一封简短的请假邮件",
            project_scope="competition",
            base_dir=tmp_base,
        )
        assert result_neg["status"] == "no_match"

    def test_forget_supersedes_rule(self, tmp_base):
        """Forget with supersede removes rule from recall."""
        store = get_user_store("forget_lifecycle", "default", tmp_base)
        rule = store.add_rule(WorkingRule(
            name="to_supersede",
            instruction="旧规则：先写背景",
            task_pattern="正式报告",
            confidence=0.80,
            status="active",
        ))

        # Verify it's recalled
        result = recall(
            user_id="forget_lifecycle",
            task_description="撰写正式报告",
            base_dir=tmp_base,
        )
        assert result["status"] == "matched"

        # Supersede it
        forget_result = forget(
            user_id="forget_lifecycle",
            memory_id=rule.id,
            action="supersede",
            base_dir=tmp_base,
        )
        assert forget_result["status"] == "done"

        # Verify it's no longer recalled
        result_after = recall(
            user_id="forget_lifecycle",
            task_description="撰写正式报告",
            base_dir=tmp_base,
        )
        assert result_after["status"] == "no_match"
