"""Tests for InStep data models."""
from instep.models import (
    CandidateLearning,
    CandidateStatus,
    Conflict,
    Episode,
    EpisodeOutcome,
    EpisodeSource,
    RuleStatus,
    SignalType,
    SkillCandidate,
    WorkingRule,
    content_hash,
    is_chinese_text,
    redact_sensitive,
)


def test_episode_auto_id_and_timestamp():
    ep = Episode(task_context="test", user_message="hello")
    assert ep.id.startswith("ep_")
    assert ep.timestamp
    assert ep.content_hash


def test_episode_from_dict_roundtrip():
    ep = Episode(task_context="proposal", user_message="too vague", signal_type="correction")
    d = ep.to_dict()
    ep2 = Episode.from_dict(d)
    assert ep2.id == ep.id
    assert ep2.task_context == "proposal"
    assert ep2.signal_type == "correction"


def test_candidate_confidence_clamped():
    c = CandidateLearning(confidence=1.5)
    assert c.confidence == 1.0
    c2 = CandidateLearning(confidence=-0.5)
    assert c2.confidence == 0.0


def test_candidate_status_default_pending():
    c = CandidateLearning()
    assert c.status == CandidateStatus.PENDING.value


def test_working_rule_defaults():
    r = WorkingRule(name="test", instruction="do something")
    assert r.id.startswith("rule_")
    assert r.status == RuleStatus.ACTIVE.value
    assert r.usage_count == 0
    assert r.confidence == 0.0


def test_skill_candidate_auto_fields():
    s = SkillCandidate(name="workflow", description="repeated workflow")
    assert s.id.startswith("skillcand_")
    assert s.created_at
    assert s.status == "proposed"


def test_conflict_auto_id():
    c = Conflict(description="test conflict")
    assert c.id.startswith("conflict_")
    assert c.status == "open"


def test_content_hash_deterministic():
    h1 = content_hash("hello", "world")
    h2 = content_hash("hello", "world")
    assert h1 == h2
    h3 = content_hash("hello", "different")
    assert h1 != h3


def test_content_hash_normalizes_case():
    h1 = content_hash("Hello World")
    h2 = content_hash("hello world")
    assert h1 == h2


def test_is_chinese_text_detection():
    assert is_chinese_text("这是一个测试文本用来检测中文")
    assert not is_chinese_text("This is a test for English text detection")
    assert is_chinese_text("")  # empty defaults to True


def test_redact_sensitive_api_key():
    text = "api_key=sk-abc123def456ghi789jkl012mno345pqr"
    result = redact_sensitive(text)
    assert "sk-abc" not in result
    assert "[REDACTED]" in result


def test_redact_sensitive_password():
    text = "password: supersecret123"
    result = redact_sensitive(text)
    assert "supersecret" not in result


def test_candidate_from_dict_ignores_unknown_fields():
    data = {"id": "cand_test", "unknown_field": "ignored", "confidence": 0.5}
    c = CandidateLearning.from_dict(data)
    assert c.id == "cand_test"
    assert c.confidence == 0.5
