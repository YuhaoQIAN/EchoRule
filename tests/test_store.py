"""Tests for InStep storage layer."""
import json
import pytest
from pathlib import Path

from instep.models import (
    CandidateLearning,
    CandidateStatus,
    Conflict,
    Episode,
    RuleStatus,
    SkillCandidate,
    WorkingRule,
)
from instep.store import MemoryStore


@pytest.fixture
def store(tmp_path):
    return MemoryStore(base_dir=tmp_path / "memory")


def test_store_creates_directories(store):
    assert store.base_dir.exists()
    assert store.archive_dir.exists()


def test_append_and_load_episodes(store):
    ep = Episode(task_context="test", user_message="hello", session_id="s1")
    store.append_episode(ep)

    episodes = store.load_episodes()
    assert len(episodes) == 1
    assert episodes[0].id == ep.id
    assert episodes[0].user_message == "hello"


def test_episodes_are_append_only(store):
    ep1 = Episode(task_context="t1", user_message="msg1")
    ep2 = Episode(task_context="t2", user_message="msg2")
    store.append_episode(ep1)
    store.append_episode(ep2)

    episodes = store.load_episodes()
    assert len(episodes) == 2
    assert episodes[0].id == ep1.id
    assert episodes[1].id == ep2.id


def test_candidates_crud(store):
    cand = CandidateLearning(
        task_pattern="proposal",
        proposed_learning="lead with friction",
        confidence=0.5,
    )
    store.add_candidate(cand)

    loaded = store.load_candidates()
    assert len(loaded) == 1
    assert loaded[0].task_pattern == "proposal"

    store.update_candidate(cand.id, {"confidence": 0.8})
    loaded = store.load_candidates()
    assert loaded[0].confidence == 0.8


def test_rules_crud(store):
    rule = WorkingRule(
        name="test rule",
        instruction="do X",
        confidence=0.7,
    )
    store.add_rule(rule)

    loaded = store.load_rules()
    assert len(loaded) == 1
    assert loaded[0].name == "test rule"

    store.update_rule(rule.id, {"status": "disabled"})
    loaded = store.load_rules()
    assert loaded[0].status == "disabled"


def test_corrupted_json_recovery(store):
    # Write corrupted JSON
    store.candidates_file.parent.mkdir(parents=True, exist_ok=True)
    store.candidates_file.write_text("{bad json", encoding="utf-8")

    loaded = store.load_candidates()
    assert loaded == []

    # Check backup was created
    backups = list(store.archive_dir.glob("*corrupted*"))
    assert len(backups) == 1


def test_corrupted_episode_line_skipped(store):
    # Write one good + one bad episode line
    store.episodes_file.parent.mkdir(parents=True, exist_ok=True)
    good = Episode(task_context="good", user_message="ok")
    with open(store.episodes_file, "w", encoding="utf-8") as f:
        f.write(json.dumps(good.to_dict()) + "\n")
        f.write("{bad json line\n")

    episodes = store.load_episodes()
    assert len(episodes) == 1
    assert episodes[0].task_context == "good"


def test_atomic_write_creates_file(store):
    store._atomic_write_json(store.rules_file, [{"test": True}])
    assert store.rules_file.exists()
    data = json.loads(store.rules_file.read_text(encoding="utf-8"))
    assert data == [{"test": True}]


def test_conflicts_crud(store):
    conflict = Conflict(
        candidate_ids=["cand_1", "cand_2"],
        description="contradictory learnings",
    )
    store.add_conflict(conflict)

    loaded = store.load_conflicts()
    assert len(loaded) == 1
    assert loaded[0].status == "open"


def test_skill_candidates(store):
    skill = SkillCandidate(
        name="product workflow",
        description="repeated product writing workflow",
        workflow_steps=["analyze", "draft", "review"],
    )
    store.add_skill_candidate(skill)

    loaded = store.load_skill_candidates()
    assert len(loaded) == 1
    assert loaded[0].name == "product workflow"


def test_summary(store):
    store.append_episode(Episode(task_context="t", user_message="m"))
    store.add_candidate(CandidateLearning(task_pattern="p"))
    store.add_rule(WorkingRule(name="r", instruction="i"))

    s = store.summary()
    assert s["episodes"] == 1
    assert s["candidates"] == 1
    assert s["rules"] == 1


def test_migrate_legacy_rules(store, tmp_path):
    legacy = tmp_path / "legacy_rules.json"
    legacy.write_text(json.dumps([
        {
            "rule_name": "Old Rule",
            "task_context": "proposal",
            "trigger_condition": "when proposal",
            "rule_content": "Do X before Y",
            "confidence": 0.7,
            "usage_count": 5,
        }
    ]), encoding="utf-8")

    count = store.migrate_legacy_rules(legacy)
    assert count == 1

    rules = store.load_rules()
    assert len(rules) == 1
    assert rules[0].name == "Old Rule"
    assert rules[0].instruction == "Do X before Y"


def test_migrate_skips_duplicates(store, tmp_path):
    # Add a rule first
    store.add_rule(WorkingRule(name="existing", instruction="do x before y"))

    legacy = tmp_path / "legacy_rules.json"
    legacy.write_text(json.dumps([
        {"rule_name": "dup", "rule_content": "Do X Before Y", "confidence": 0.5}
    ]), encoding="utf-8")

    count = store.migrate_legacy_rules(legacy)
    assert count == 0
