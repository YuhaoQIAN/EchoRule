from utils.rule_engine import generate_fix_and_rules


def test_rule_generation_detects_too_ai():
    result = generate_fix_and_rules(
        task_context="正式作品说明材料",
        ai_draft="本工具通过智能化能力赋能知识工作者，打造高效闭环。",
        human_correction="这个太 AI 了，不像真实写作。",
    )
    all_text = " ".join(rule["rule_content"] for rule in result["candidate_rules"])
    assert "口号" in all_text or "模板" in all_text or "AI" in all_text


def test_rule_generation_detects_too_vague():
    result = generate_fix_and_rules(
        task_context="正式作品说明材料",
        ai_draft="该方案将全面提升效率。",
        human_correction="太虚了，痛点不痛，请具体。",
    )
    standards = " ".join(result["hidden_delivery_standards"])
    assert "工作摩擦" in standards or "具体" in standards


def test_rule_generation_detects_formal_submission():
    result = generate_fix_and_rules(
        task_context="正式提交材料",
        ai_draft="我们将提供创新能力。",
        human_correction="这是正式提交材料，请按正式结构改。",
    )
    all_rules = " ".join(rule["rule_name"] + rule["rule_content"] for rule in result["candidate_rules"])
    assert "正式" in all_rules or "评审" in all_rules


def test_repaired_draft_is_not_equal_to_ai_draft():
    ai_draft = "本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。"
    result = generate_fix_and_rules(
        task_context="正式作品说明材料",
        ai_draft=ai_draft,
        human_correction="太 AI 了，也太虚了。",
    )
    assert result["repaired_draft"] != ai_draft


def test_repaired_draft_does_not_contain_workflow_testing_draft():
    result = generate_fix_and_rules(
        task_context="正式作品说明材料",
        ai_draft="本工具通过智能化能力赋能知识工作者。",
        human_correction="请改得可以正式提交。",
    )
    repaired = result["repaired_draft"].lower()
    assert "workflow testing draft" not in repaired


def test_v1_output_schema_fields_exist():
    result = generate_fix_and_rules(
        task_context="proposal",
        ai_draft="This solution empowers teams.",
        human_correction="Too AI-like and too generic.",
    )

    required_keys = {
        "repaired_draft",
        "hidden_delivery_standards",
        "candidate_rules",
        "next_time_prompt_patch",
        "pre_delivery_checklist",
        "engine_mode",
    }
    assert required_keys.issubset(result.keys())
