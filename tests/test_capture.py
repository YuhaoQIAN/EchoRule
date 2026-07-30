"""Tests for capture and extraction modules."""
import pytest

from instep.capture import create_episode, detect_signal_type, run_capture, is_worth_capturing
from instep.extraction import extract_candidates
from instep.models import (
    CandidateStatus,
    Episode,
    EpisodeSource,
    SignalType,
)
from instep.store import MemoryStore


# --- Signal detection ---

def test_detect_high_confidence_explicit():
    signal, conf = detect_signal_type("记住这个：正式材料要先写痛点")
    assert signal == SignalType.CORRECTION
    assert conf >= 0.90


def test_detect_medium_confidence_correction():
    signal, conf = detect_signal_type("太虚了，痛点不痛，请写得更具体")
    assert signal == SignalType.CORRECTION
    assert 0.50 <= conf <= 0.80


def test_detect_confirmation_signal():
    signal, conf = detect_signal_type("这就对了，保持这个风格")
    assert signal == SignalType.CONFIRMATION
    assert conf >= 0.80


def test_detect_low_value_ignored():
    signal, conf = detect_signal_type("没关系，算了")
    assert conf < 0.10


def test_is_worth_capturing_weak_signal():
    assert not is_worth_capturing(SignalType.CORRECTION, 0.05)
    assert is_worth_capturing(SignalType.CORRECTION, 0.15)


# --- Episode creation ---

def test_create_episode_with_correction():
    ep = create_episode(
        user_message="这个太AI了，不像真实写作",
        assistant_before="本工具通过智能化能力赋能知识工作者",
        task_context="正式作品说明材料",
    )
    assert ep is not None
    assert ep.task_context == "正式作品说明材料"
    assert ep.signal_type == SignalType.CORRECTION.value


def test_create_episode_weak_signal_returns_none():
    ep = create_episode(user_message="没关系")
    assert ep is None


def test_create_episode_redacts_secrets():
    ep = create_episode(
        user_message="api_key=sk-abc123def456ghi789jkl012mno345pqr 这个不对",
        task_context="test",
    )
    assert ep is not None
    assert "sk-abc" not in ep.user_message


# --- Extraction ---

def test_extract_candidates_from_correction():
    ep = Episode(
        task_context="正式作品说明材料",
        user_message="这个太AI了，也太虚了。痛点不痛，不像真实工作场景。",
        assistant_before="本工具通过智能化能力赋能知识工作者，打造高效闭环。",
        signal_type=SignalType.CORRECTION.value,
    )
    candidates = extract_candidates(ep)
    assert len(candidates) >= 1
    # Should detect both too_ai and too_vague intents
    all_text = " ".join(c.proposed_learning for c in candidates)
    assert "AI" in all_text or "空泛" in all_text or "摩擦" in all_text


def test_extract_candidates_from_confirmation():
    ep = Episode(
        task_context="proposal",
        user_message="this is exactly right",
        assistant_before="Draft with concrete friction first",
        signal_type=SignalType.CONFIRMATION.value,
    )
    candidates = extract_candidates(ep)
    assert len(candidates) == 1
    assert candidates[0].confidence == 0.50


def test_extract_avoids_generic_rules():
    ep = Episode(
        task_context="email",
        user_message="rewrite it using this structure",
        signal_type=SignalType.CORRECTION.value,
    )
    candidates = extract_candidates(ep)
    for c in candidates:
        assert "be professional" not in c.proposed_learning.lower()
        assert c.proposed_learning.strip()


def test_extract_one_off_not_globalized():
    ep = Episode(
        task_context="one-off task",
        user_message="这次只需要一句话，先不要写背景",
        signal_type=SignalType.CORRECTION.value,
    )
    candidates = extract_candidates(ep)
    for c in candidates:
        assert c.scope == ep.project_scope  # stays project-scoped


# --- Full capture workflow ---

def test_run_capture_creates_episode_and_candidates(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "capture"))
    result = run_capture(
        store=store,
        user_message="太AI了，痛点不痛",
        assistant_before="本工具赋能知识工作者",
        task_context="正式作品说明材料",
    )
    assert result.episode is not None
    assert len(result.candidates) >= 1
    assert result.duplicates_skipped == 0


def test_run_capture_dry_run_does_not_persist(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "dryrun"))
    result = run_capture(
        store=store,
        user_message="太AI了",
        task_context="test",
        dry_run=True,
    )
    assert result.dry_run
    assert store.load_episodes() == []
    assert store.load_candidates() == []


def test_run_capture_deduplicates(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "dedup"))
    # First capture
    run_capture(
        store=store,
        user_message="太AI了，不要用赋能这种词",
        task_context="正式作品说明",
    )
    # Second capture with same content
    result = run_capture(
        store=store,
        user_message="太AI了，不要用赋能这种词",
        task_context="正式作品说明",
    )
    assert result.duplicates_skipped >= 1


def test_run_capture_ignores_low_value(tmp_path):
    store = MemoryStore(base_dir=str(tmp_path / "lowvalue"))
    result = run_capture(
        store=store,
        user_message="没关系",
        task_context="test",
    )
    assert result.episode is None
    assert result.message.startswith("Signal too weak")
