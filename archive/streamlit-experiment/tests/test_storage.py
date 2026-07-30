import json

from utils import storage


def _setup_temp_storage(monkeypatch, tmp_path):
    data_dir = tmp_path / "data"
    rules_file = data_dir / "echorules.json"
    monkeypatch.setattr(storage, "DATA_DIR", data_dir)
    monkeypatch.setattr(storage, "RULES_FILE", rules_file)
    return rules_file


def test_storage_load_save_add_update_delete(monkeypatch, tmp_path):
    _setup_temp_storage(monkeypatch, tmp_path)

    assert storage.load_rules() == []

    base_rule = {
        "rule_name": "Rule A",
        "task_context": "Proposal",
        "trigger_condition": "when proposal",
        "rule_content": "Write concrete friction first.",
        "not_applicable_scenario": "brainstorm only",
        "source_ai_draft": "bad draft",
        "source_correction": "too vague",
        "hidden_delivery_standard": "formal should be concrete",
        "confidence": 0.8,
    }

    added = storage.add_rules([base_rule])
    assert len(added) == 1
    rule_id = added[0]["id"]

    updated = storage.update_rule(rule_id, {"rule_name": "Rule A Updated", "confidence": 0.9})
    assert updated is not None
    assert updated["rule_name"] == "Rule A Updated"

    assert storage.set_rule_status(rule_id, "disabled")
    assert storage.increment_usage(rule_id)

    loaded = storage.load_rules()
    assert loaded[0]["status"] == "disabled"
    assert loaded[0]["usage_count"] == 1

    assert storage.delete_rule(rule_id)
    assert storage.load_rules() == []


def test_storage_corrupted_json_does_not_crash(monkeypatch, tmp_path):
    rules_file = _setup_temp_storage(monkeypatch, tmp_path)
    rules_file.parent.mkdir(parents=True, exist_ok=True)
    rules_file.write_text("{bad json", encoding="utf-8")

    loaded = storage.load_rules()
    assert loaded == []
    assert rules_file.exists()


def test_storage_handles_missing_ids_gracefully(monkeypatch, tmp_path):
    _setup_temp_storage(monkeypatch, tmp_path)
    assert storage.update_rule("not-exist", {"rule_name": "x"}) is None
    assert storage.delete_rule("not-exist") is False
    assert storage.set_rule_status("not-exist", "active") is False
    assert storage.increment_usage("not-exist") is False


def test_storage_compat_task_type_fields(monkeypatch, tmp_path):
    rules_file = _setup_temp_storage(monkeypatch, tmp_path)
    rules_file.parent.mkdir(parents=True, exist_ok=True)
    legacy = [
        {
            "id": "legacy-1",
            "rule_name": "legacy",
            "task_type": "Audit memo",
            "trigger_condition": "trigger",
            "rule_content": "rule",
            "not_applicable_scenario": "none",
            "source_feedback": "legacy correction",
            "created_at": "2026-01-01T00:00:00",
            "usage_count": 0,
            "status": "active",
        }
    ]
    rules_file.write_text(json.dumps(legacy), encoding="utf-8")

    loaded = storage.load_rules()
    assert loaded[0]["task_context"] == "Audit memo"
    assert loaded[0]["source_correction"] == "legacy correction"
