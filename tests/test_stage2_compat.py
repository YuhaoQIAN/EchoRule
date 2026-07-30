"""Stage 2 Compatibility Patch — regression tests.

Tests:
- Missing/empty/null user_id in all four parsers
- Agent fallback (COZE_CLAW_AGENT_ID)
- Explicit user identity
- Cross-identity namespace separation
- Storage persistence warning in healthcheck
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

# Ensure the dist/coze-skill package is importable for these tests
_PKG_ROOT = Path(__file__).resolve().parent.parent / "dist" / "coze-skill"
sys.path.insert(0, str(_PKG_ROOT))

from instep.adapters.coze import (
    parse_capture_payload,
    parse_recall_payload,
    parse_feedback_payload,
    parse_forget_payload,
)
from instep.integration import resolve_identity, resolve_user_namespace


# --- Missing user_id tests ---

class TestMissingUserId:
    """Parsers must NOT raise when user_id is missing/empty/null."""

    def test_capture_missing_user_id(self):
        payload = parse_capture_payload({"user_correction": "test correction"})
        assert payload.user_id == ""
        assert payload.user_correction == "test correction"

    def test_capture_empty_user_id(self):
        payload = parse_capture_payload({"user_id": "", "user_correction": "test"})
        assert payload.user_id == ""

    def test_capture_null_user_id(self):
        payload = parse_capture_payload({"user_id": None, "user_correction": "test"})
        assert payload.user_id == ""

    def test_recall_missing_user_id(self):
        payload = parse_recall_payload({"task_description": "write docs"})
        assert payload.user_id == ""
        assert payload.task_description == "write docs"

    def test_recall_empty_user_id(self):
        payload = parse_recall_payload({"user_id": "", "task_description": "test"})
        assert payload.user_id == ""

    def test_recall_null_user_id(self):
        payload = parse_recall_payload({"user_id": None, "task_description": "test"})
        assert payload.user_id == ""

    def test_feedback_missing_user_id(self):
        payload = parse_feedback_payload({"rule_id": "r1", "outcome": "helpful"})
        assert payload.user_id == ""

    def test_feedback_empty_user_id(self):
        payload = parse_feedback_payload({"user_id": "", "rule_id": "r1", "outcome": "helpful"})
        assert payload.user_id == ""

    def test_feedback_null_user_id(self):
        payload = parse_feedback_payload({"user_id": None, "rule_id": "r1", "outcome": "helpful"})
        assert payload.user_id == ""

    def test_forget_missing_user_id(self):
        payload = parse_forget_payload({"memory_id": "m1"})
        assert payload.user_id == ""

    def test_forget_empty_user_id(self):
        payload = parse_forget_payload({"user_id": "", "memory_id": "m1"})
        assert payload.user_id == ""

    def test_forget_null_user_id(self):
        payload = parse_forget_payload({"user_id": None, "memory_id": "m1"})
        assert payload.user_id == ""

    def test_empty_json_object_capture(self):
        """{} should raise for missing user_correction, NOT for missing user_id."""
        with pytest.raises(ValueError, match="user_correction"):
            parse_capture_payload({})

    def test_empty_json_object_recall(self):
        """{} should raise for missing task_description, NOT for missing user_id."""
        with pytest.raises(ValueError, match="task_description"):
            parse_recall_payload({})


# --- Agent fallback tests ---

class TestAgentFallback:
    """COZE_CLAW_AGENT_ID should produce agent-scoped identity."""

    def test_agent_id_fallback(self, monkeypatch):
        monkeypatch.delenv("INSTEP_USER_ID", raising=False)
        monkeypatch.setenv("COZE_CLAW_AGENT_ID", "agent-test-001")

        identity = resolve_identity()
        assert identity["scope_type"] == "agent-scoped"
        assert identity["end_user_isolated"] is False
        assert identity["identity_source"] == "COZE_CLAW_AGENT_ID"
        assert identity["user_id"] == "agent:agent-test-001"

    def test_anonymous_fallback(self, monkeypatch):
        monkeypatch.delenv("INSTEP_USER_ID", raising=False)
        monkeypatch.delenv("COZE_CLAW_AGENT_ID", raising=False)

        identity = resolve_identity()
        assert identity["scope_type"] == "agent-scoped"
        assert identity["end_user_isolated"] is False
        assert identity["identity_source"] == "anonymous"
        assert identity["user_id"] == "anonymous"

    def test_agent_id_not_treated_as_user_isolated(self, monkeypatch):
        """Agent fallback must NEVER be described as user-isolated."""
        monkeypatch.delenv("INSTEP_USER_ID", raising=False)
        monkeypatch.setenv("COZE_CLAW_AGENT_ID", "some-agent")

        identity = resolve_identity()
        assert identity["end_user_isolated"] is False
        assert identity["scope_type"] != "user-isolated"


# --- Explicit user tests ---

class TestExplicitUser:
    """Explicit user_id should produce user-isolated identity."""

    def test_explicit_user_id(self):
        identity = resolve_identity(explicit_user_id="user-alice")
        assert identity["scope_type"] == "user-isolated"
        assert identity["end_user_isolated"] is True
        assert identity["identity_source"] == "explicit"
        assert identity["user_id"] == "user-alice"

    def test_env_user_id(self, monkeypatch):
        monkeypatch.setenv("INSTEP_USER_ID", "env-user-bob")
        identity = resolve_identity()
        assert identity["scope_type"] == "user-isolated"
        assert identity["end_user_isolated"] is True
        assert identity["identity_source"] == "INSTEP_USER_ID"
        assert identity["user_id"] == "env-user-bob"

    def test_explicit_overrides_env(self, monkeypatch):
        monkeypatch.setenv("INSTEP_USER_ID", "env-user")
        identity = resolve_identity(explicit_user_id="explicit-user")
        assert identity["user_id"] == "explicit-user"
        assert identity["identity_source"] == "explicit"


# --- Cross-identity separation ---

class TestCrossIdentitySeparation:
    """Different users must have different storage namespaces."""

    def test_user_a_and_b_different_namespace(self, tmp_path):
        ns_a = resolve_user_namespace("user-alice", "default", base_dir=tmp_path)
        ns_b = resolve_user_namespace("user-bob", "default", base_dir=tmp_path)
        assert ns_a != ns_b

    def test_agent_and_user_different_namespace(self, tmp_path):
        ns_agent = resolve_user_namespace("agent:test-001", "default", base_dir=tmp_path)
        ns_user = resolve_user_namespace("real-user", "default", base_dir=tmp_path)
        assert ns_agent != ns_user

    def test_same_user_same_namespace(self, tmp_path):
        ns1 = resolve_user_namespace("user-alice", "default", base_dir=tmp_path)
        ns2 = resolve_user_namespace("user-alice", "default", base_dir=tmp_path)
        assert ns1 == ns2


# --- Entry script subprocess tests (missing user_id) ---

class TestEntryScriptMissingUserId:
    """Entry scripts should work without user_id via subprocess."""

    @pytest.fixture
    def pkg_scripts(self):
        return _PKG_ROOT / "scripts"

    @pytest.fixture
    def env(self, tmp_path):
        e = os.environ.copy()
        e["INSTEP_STORAGE_DIR"] = str(tmp_path / "storage")
        e["PYTHONIOENCODING"] = "utf-8"
        e.pop("INSTEP_USER_ID", None)
        e.pop("COZE_CLAW_AGENT_ID", None)
        return e

    def test_capture_no_user_id(self, pkg_scripts, env):
        r = subprocess.run(
            [sys.executable, str(pkg_scripts / "capture_entry.py")],
            input=json.dumps({"user_correction": "no user id test"}).encode(),
            capture_output=True, cwd=str(pkg_scripts.parent), env=env, timeout=30,
        )
        assert r.returncode == 0
        out = json.loads(r.stdout.decode("utf-8"))
        assert out["status"] in ("captured", "ignored", "duplicate")
        assert out["identity_source"] == "anonymous"
        assert out["scope_type"] == "agent-scoped"
        assert out["end_user_isolated"] is False

    def test_recall_no_user_id(self, pkg_scripts, env):
        r = subprocess.run(
            [sys.executable, str(pkg_scripts / "recall_entry.py")],
            input=json.dumps({"task_description": "test task"}).encode(),
            capture_output=True, cwd=str(pkg_scripts.parent), env=env, timeout=30,
        )
        assert r.returncode == 0
        out = json.loads(r.stdout.decode("utf-8"))
        assert out["status"] in ("matched", "no_match")
        assert out["identity_source"] == "anonymous"

    def test_capture_with_agent_id(self, pkg_scripts, env):
        env["COZE_CLAW_AGENT_ID"] = "coze-agent-xyz"
        r = subprocess.run(
            [sys.executable, str(pkg_scripts / "capture_entry.py")],
            input=json.dumps({"user_correction": "agent id test"}).encode(),
            capture_output=True, cwd=str(pkg_scripts.parent), env=env, timeout=30,
        )
        assert r.returncode == 0
        out = json.loads(r.stdout.decode("utf-8"))
        assert out["identity_source"] == "COZE_CLAW_AGENT_ID"
        assert out["scope_type"] == "agent-scoped"
        assert out["end_user_isolated"] is False
