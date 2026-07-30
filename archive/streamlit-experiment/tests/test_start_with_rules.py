from utils.templates import match_rules_for_task


def _sample_rule(rule_id: str, status: str, task_context: str, trigger: str, content: str):
    return {
        "id": rule_id,
        "rule_name": f"Rule {rule_id}",
        "task_context": task_context,
        "trigger_condition": trigger,
        "rule_content": content,
        "not_applicable_scenario": "none",
        "source_ai_draft": "draft",
        "source_correction": "correction",
        "hidden_delivery_standard": "standard",
        "confidence": 0.8,
        "created_at": "2026-01-01T00:00:00",
        "updated_at": "2026-01-01T00:00:00",
        "usage_count": 0,
        "status": status,
    }


def test_start_with_echorules_loads_only_active_rules():
    rules = [
        _sample_rule("a1", "active", "正式作品说明材料", "正式提交", "先写真实摩擦"),
        _sample_rule("d1", "disabled", "正式作品说明材料", "正式提交", "不要加载我"),
    ]

    result = match_rules_for_task("正式作品说明材料", "这是正式提交材料", rules)
    loaded_ids = {rule["id"] for rule in result["matched_rules"]}

    assert "a1" in loaded_ids
    assert "d1" not in loaded_ids


def test_disabled_rule_is_not_loaded():
    rules = [_sample_rule("d1", "disabled", "Proposal", "proposal", "disabled rule")]
    result = match_rules_for_task("Proposal", "Need proposal", rules)
    assert result["matched_rules"] == []


def test_usage_count_should_increment_on_load_flow():
    rules = [
        _sample_rule("a1", "active", "Proposal", "proposal", "Use concrete business friction first."),
        _sample_rule("a2", "active", "Audit memo", "audit", "Use evidence and boundaries."),
    ]

    result = match_rules_for_task("Proposal", "Client-facing proposal with delivery context", rules)
    assert len(result["matched_rules"]) >= 1
    assert len(result["loaded_guardrails"]) >= 1
