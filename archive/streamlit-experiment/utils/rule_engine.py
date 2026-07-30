"""Local rule engine for EchoRule v1.

This module intentionally uses deterministic heuristics so it can run without API keys.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime


def _now_iso() -> str:
    return datetime.now().isoformat()


def _is_chinese_text(text: str) -> bool:
    if not text:
        return True
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    return cjk_chars >= max(6, len(text) // 10)


def _detect_intents(task_context: str, human_correction: str, ai_draft: str) -> dict[str, bool]:
    corpus = f"{task_context} {human_correction} {ai_draft}".lower()
    return {
        "too_ai": any(k in corpus for k in ["太 ai", "ai味", "模板", "too ai", "ai-like", "robotic", "corporate"]),
        "too_vague": any(k in corpus for k in ["太虚", "空泛", "痛点不痛", "不具体", "vague", "generic", "not specific"]),
        "formal": any(k in corpus for k in ["正式", "提交", "作品说明", "proposal", "audit memo", "formal", "review"]),
        "mixed_language": any(k in corpus for k in ["中英文夹杂", "不要中英文", "不要英文", "mixed language", "no english"]),
        "structure": any(k in corpus for k in ["结构", "逻辑", "顺序", "format", "structure", "logic"]),
    }


def _split_sentences(text: str) -> list[str]:
    if not text:
        return []
    parts = re.split(r"[。！？.!?\n]+", text)
    return [p.strip() for p in parts if p.strip()]


def _replace_empty_phrases(text: str) -> str:
    replacements = {
        "赋能": "帮助",
        "打造高效闭环": "减少重复返工",
        "智能化能力": "可直接落地的步骤",
        "全面提升": "在实际交付中更可用",
        "empower": "help",
        "closed loop": "repeatable workflow",
        "intelligent capability": "practical workflow support",
        "comprehensive improvement": "delivery-ready improvement",
    }
    rewritten = text
    for old, new in replacements.items():
        rewritten = rewritten.replace(old, new)
    return rewritten


def _repair_formal_cn(task_context: str, ai_draft: str, intents: dict[str, bool]) -> str:
    base_friction = "很多知识工作者已经开始用 AI 写材料、改邮件、做方案，但真正耗时的往往不是生成第一版，而是把第一版改到能够交付。"
    issue_line = "AI 可以很快给出初稿，却常常写得空泛、模板化，甚至反复犯同样的表达问题。"

    if intents["too_vague"] and intents["too_ai"]:
        issue_line = "AI 可以很快给出初稿，却常常写得空泛、模板化、像口号，和真实工作场景脱节。"
    elif intents["too_vague"]:
        issue_line = "AI 可以很快给出初稿，却常常只给抽象结论，缺少真实场景和可执行细节。"
    elif intents["too_ai"]:
        issue_line = "AI 可以很快给出初稿，却常常带有明显 AI 腔和模板句，不像真实交付文本。"

    context_line = f"本次任务是“{task_context}”，所以修复稿需要先讲清工作摩擦，再说明做法与价值，而不是先堆概念。"
    if intents["mixed_language"]:
        context_line += "为保证正式交付可读性，正文保持中文叙事，英文只保留必要术语。"

    source_excerpt = _replace_empty_phrases(ai_draft).strip()
    source_excerpt = "；".join(_split_sentences(source_excerpt)[:2])
    if source_excerpt:
        source_line = f"结合原稿意图，可将核心表述改为：{source_excerpt}。"
    else:
        source_line = "结合原稿意图，修复稿将重点补齐业务场景、交付结构和可执行细节。"

    closing = "EchoRule 关注的就是这个反复返工时刻：先修好这次内容，再把纠正背后的标准沉淀为下次可复用的规则，让同类问题不再重复解释。"
    return "\n\n".join([base_friction, issue_line, context_line, source_line, closing])


def _repair_general_cn(task_context: str, ai_draft: str, intents: dict[str, bool]) -> str:
    rewritten = _replace_empty_phrases(ai_draft)
    first_line = f"针对“{task_context}”，先把目标写清楚：这份内容要能直接被使用，而不是停留在概念层面。"
    second_line = "先交代真实场景中的阻塞点，再给出具体做法、边界和预期结果。"
    if intents["too_ai"]:
        second_line += "表达上避免口号化词汇，改用自然、可验证的描述。"
    if intents["mixed_language"]:
        second_line += "正文以中文为主，避免无必要中英文混写。"
    third_line = f"可保留原稿的有效信息，但要改成可执行语句：{';'.join(_split_sentences(rewritten)[:2]) or '补齐场景、步骤和交付标准。'}"
    return "\n\n".join([first_line, second_line, third_line])


def _repair_en(task_context: str, ai_draft: str, intents: dict[str, bool]) -> str:
    rewritten = _replace_empty_phrases(ai_draft)
    lines = [
        f"For {task_context}, this revision focuses on delivery-ready clarity instead of abstract slogans.",
        "Start with real workflow friction, then explain concrete actions, constraints, and expected outcomes.",
    ]
    if intents["too_ai"]:
        lines.append("Remove robotic and template-heavy wording so the draft reads like a real practitioner wrote it.")
    if intents["too_vague"]:
        lines.append("Replace vague claims with specific context, decision criteria, and practical examples.")
    lines.append(f"Keep useful intent from the original draft, but rewrite it in actionable language: {'; '.join(_split_sentences(rewritten)[:2]) or 'add concrete scenario and steps.'}")
    return "\n\n".join(lines)


def _build_candidate_rules(
    task_context: str,
    ai_draft: str,
    human_correction: str,
    intents: dict[str, bool],
    is_cn: bool,
) -> tuple[list[dict], list[str]]:
    rules: list[dict] = []
    standards: list[str] = []

    def add_rule(name: str, trigger: str, content: str, not_use: str, confidence: float, standard: str) -> None:
        rules.append(
            {
                "id": str(uuid.uuid4()),
                "rule_name": name,
                "task_context": task_context.strip() or "General Task",
                "trigger_condition": trigger,
                "rule_content": content,
                "not_applicable_scenario": not_use,
                "source_ai_draft": ai_draft,
                "source_correction": human_correction,
                "hidden_delivery_standard": standard,
                "confidence": confidence,
                "created_at": _now_iso(),
                "updated_at": _now_iso(),
                "usage_count": 0,
                "status": "active",
            }
        )
        standards.append(standard)

    if is_cn:
        if intents["too_ai"]:
            add_rule(
                "正式交付文本禁用 AI 口号化表达",
                "当任务是正式说明、客户沟通或需要直接提交时。",
                "先写事实与动作，再写价值判断；删除“赋能、闭环、全面提升”等口号词，改成具体行为与结果。",
                "品牌口号页、营销短文案且用户明确要求抽象表达时。",
                0.87,
                "正式材料应使用可验证、可执行的自然表达，而不是模板化 AI 语气。",
            )
        if intents["too_vague"]:
            add_rule(
                "正式材料先写工作摩擦再写方案价值",
                "当用户指出“太虚”“痛点不痛”或要求场景真实时。",
                "开头先描述1-2个真实工作摩擦，再给出解决步骤和预期收益，避免直接堆抽象价值。",
                "用户只需要概念提纲或头脑风暴关键词时。",
                0.9,
                "正式材料不能只堆抽象价值，必须先说明真实工作摩擦。",
            )
        if intents["formal"]:
            add_rule(
                "正式提交材料采用可评审结构",
                "当任务上下文包含正式提交、提案、评审、审计或作品说明。",
                "正文结构固定为：背景与场景、当前阻塞、方案与步骤、交付价值与边界，确保评审者可快速判断。",
                "即时聊天回复或非正式内部便签。",
                0.84,
                "正式提交文本需要结构化且可评审，不能只有零散卖点。",
            )
        if intents["mixed_language"]:
            add_rule(
                "中文交付正文保持中文主叙事",
                "当纠正指出中英文夹杂影响正式感时。",
                "除产品名和必要术语外，正文统一中文；首次出现术语可括注英文，后续不再混写。",
                "明确要求双语并排输出时。",
                0.8,
                "中文正式交付应保证语言一致性，减少无必要混写。",
            )
        if intents["structure"]:
            add_rule(
                "起草前先锁定交付结构",
                "当用户反馈结构、逻辑、顺序问题时。",
                "输出前先确认受众、用途、格式和章节顺序，再开始写作，避免返工。",
                "用户明确要求自由散点记录。",
                0.77,
                "先对齐交付结构再写内容，可显著降低二次修改成本。",
            )
    else:
        if intents["too_ai"]:
            add_rule(
                "Ban robotic buzzwords in delivery text",
                "When the output is for formal submission or external communication.",
                "Replace slogan-like wording with concrete actions, evidence, and outcomes.",
                "Brand copy where abstract tone is intentionally requested.",
                0.87,
                "Delivery text should read like a real operator wrote it, not a template bot.",
            )
        if intents["too_vague"]:
            add_rule(
                "Lead with real friction before value claims",
                "When correction says the pain points are vague or not believable.",
                "Open with real workflow friction, then present method and measurable impact.",
                "Idea-only brainstorming notes.",
                0.9,
                "Formal writing needs concrete context before abstract value statements.",
            )
        if intents["formal"]:
            add_rule(
                "Use review-ready structure for formal submissions",
                "When task context includes proposal, review, submission, or audit memo.",
                "Structure as: context, friction, method, delivery value, and boundaries.",
                "Quick chat replies or disposable notes.",
                0.84,
                "Formal submissions require structured and reviewable content.",
            )

    if not rules:
        if is_cn:
            add_rule(
                "从纠正中沉淀下次可复用交付标准",
                "当出现新的纠正模式但尚未命中既有规则时。",
                "先把当前文本改到可交付，再记录本次纠正的触发条件、具体做法与不适用边界。",
                "一次性任务且用户明确说明无需复用。",
                0.7,
                "纠正不应只停留在本次会话，而应沉淀为下次可调用的规则。",
            )
        else:
            add_rule(
                "Capture reusable delivery rule from correction",
                "When a new correction pattern appears and no existing rule matches.",
                "Repair the current text first, then record trigger, action, and boundaries for next time.",
                "One-off tasks explicitly marked as non-reusable.",
                0.7,
                "Corrections should become reusable standards, not one-time fixes.",
            )

    return rules, standards


def _build_prompt_patch(candidate_rules: list[dict], task_context: str, is_cn: bool) -> str:
    if is_cn:
        header = "这些 EchoRules 来自过往纠正时刻，请在起草前先应用，避免同类问题再次出现。"
    else:
        header = "These EchoRules were captured from previous correction moments. Apply them before drafting so the same issue does not happen again."

    lines = [header, f"Task Context: {task_context}", ""]
    for i, rule in enumerate(candidate_rules, start=1):
        lines.append(f"{i}. {rule['rule_content']}")
    return "\n".join(lines)


def _build_checklist(intents: dict[str, bool], is_cn: bool) -> list[str]:
    if is_cn:
        checklist = [
            "开头是否先写真实工作摩擦，而不是直接喊价值口号。",
            "是否删除了空泛词并替换为可执行动作与结果。",
            "是否与任务上下文匹配，可直接复制进入交付材料。",
        ]
        if intents["mixed_language"]:
            checklist.append("是否保持中文主叙事，仅保留必要英文术语。")
        if intents["formal"]:
            checklist.append("是否包含背景、阻塞、方案步骤、价值与边界。")
        return checklist

    checklist = [
        "Does the opening describe real workflow friction before value claims?",
        "Did we replace buzzwords with concrete actions and outcomes?",
        "Is this aligned with task context and ready for direct delivery?",
    ]
    if intents["formal"]:
        checklist.append("Does the draft include context, friction, method, value, and boundaries?")
    return checklist


def generate_fix_and_rules(
    task_context: str | None = None,
    ai_draft: str | None = None,
    human_correction: str | None = None,
    mode: str = "auto",
    **kwargs,
) -> dict:
    """Generate repaired draft and candidate rules using local deterministic heuristics.

    Backward compatible aliases:
    - task_type -> task_context
    - current_output -> ai_draft
    - correction_feedback -> human_correction
    """
    task_context = task_context if task_context is not None else kwargs.get("task_type")
    ai_draft = ai_draft if ai_draft is not None else kwargs.get("current_output")
    human_correction = human_correction if human_correction is not None else kwargs.get("correction_feedback")

    task_context = (task_context or "General Task").strip()
    ai_draft = (ai_draft or "").strip()
    human_correction = (human_correction or "").strip()

    if not ai_draft:
        result = {
            "repaired_draft": "请先提供 AI Draft，EchoRule 才能完成当前稿件修复。",
            "hidden_delivery_standards": ["先修复当前稿件，再沉淀可复用规则。"],
            "candidate_rules": [],
            "next_time_prompt_patch": "",
            "pre_delivery_checklist": [],
            "engine_mode": "local_fallback",
        }
        result["revised_version"] = result["repaired_draft"]
        result["revision_rationale"] = result["hidden_delivery_standards"]
        result["prompt_patch"] = result["next_time_prompt_patch"]
        result["checklist"] = result["pre_delivery_checklist"]
        return result

    intents = _detect_intents(task_context, human_correction, ai_draft)
    is_cn = _is_chinese_text(f"{task_context} {human_correction} {ai_draft}")

    if is_cn:
        repaired_draft = _repair_formal_cn(task_context, ai_draft, intents) if intents["formal"] else _repair_general_cn(task_context, ai_draft, intents)
    else:
        repaired_draft = _repair_en(task_context, ai_draft, intents)

    candidate_rules, standards = _build_candidate_rules(task_context, ai_draft, human_correction, intents, is_cn)
    result = {
        "repaired_draft": repaired_draft,
        "hidden_delivery_standards": standards,
        "candidate_rules": candidate_rules,
        "next_time_prompt_patch": _build_prompt_patch(candidate_rules, task_context, is_cn),
        "pre_delivery_checklist": _build_checklist(intents, is_cn),
        "engine_mode": "local_fallback" if mode in {"auto", "local", "local_fallback"} else "local_fallback",
    }
    result["revised_version"] = result["repaired_draft"]
    result["revision_rationale"] = result["hidden_delivery_standards"]
    result["prompt_patch"] = result["next_time_prompt_patch"]
    result["checklist"] = result["pre_delivery_checklist"]
    return result


def _generate_candidate_rules(task_type, feedback, lang="zh"):
    """
    Generate candidate rules based on keyword matching in feedback.
    Implements deduplication to avoid generating same rule multiple times.
    """
    if not feedback:
        return [_generate_fallback_rule(task_type, feedback, lang)]
    
    rules = []
    generated_rule_names = set()
    
    # Rule Group 1: 内容太虚 / 痛点不具体
    vague_keywords = ["太虚", "空泛", "不具体", "痛点不痛", "没有故事感", "vague", "generic", "not specific", "no story"]
    if any(kw in feedback for kw in vague_keywords):
        rule_def = _RULE_DEFINITIONS["vague"][lang]
        rule_name = rule_def["rule_name"]
        if rule_name not in generated_rule_names:
            rules.append(_build_rule(task_type, feedback, rule_def))
            generated_rule_names.add(rule_name)
    
    # Rule Group 2: 太 AI / 模板化
    ai_keywords = ["太 AI", "AI味", "模板", "不像人话", "corporate", "机器人", "too AI", "AI-like", "template", "robotic"]
    if any(kw in feedback for kw in ai_keywords):
        rule_def = _RULE_DEFINITIONS["ai_like"][lang]
        rule_name = rule_def["rule_name"]
        if rule_name not in generated_rule_names:
            rules.append(_build_rule(task_type, feedback, rule_def))
            generated_rule_names.add(rule_name)
    
    # Rule Group 3: 格式 / 结构 / 逻辑
    structure_keywords = ["格式", "结构", "顺序", "逻辑", "框架", "章节", "format", "structure", "order", "logic", "framework"]
    if any(kw in feedback for kw in structure_keywords):
        rule_def = _RULE_DEFINITIONS["structure"][lang]
        rule_name = rule_def["rule_name"]
        if rule_name not in generated_rule_names:
            rules.append(_build_rule(task_type, feedback, rule_def))
            generated_rule_names.add(rule_name)
    
    # Rule Group 4: 正式提交 / 比赛 / 评审
    formal_keywords = ["正式", "提交", "比赛", "评审", "作品说明", "申报", "提案", "formal", "submit", "competition", "review", "proposal"]
    if any(kw in feedback for kw in formal_keywords):
        rule_def = _RULE_DEFINITIONS["formal"][lang]
        rule_name = rule_def["rule_name"]
        if rule_name not in generated_rule_names:
            rules.append(_build_rule(task_type, feedback, rule_def))
            generated_rule_names.add(rule_name)
    
    # Rule Group 5: 中英文夹杂
    language_keywords = ["中英文夹杂", "不要英文", "中文为主", "英文太多", "mixed language", "no English", "Chinese only", "too much English"]
    if any(kw in feedback for kw in language_keywords):
        rule_def = _RULE_DEFINITIONS["language"][lang]
        rule_name = rule_def["rule_name"]
        if rule_name not in generated_rule_names:
            rules.append(_build_rule(task_type, feedback, rule_def))
            generated_rule_names.add(rule_name)
    
    # Fallback if no keywords matched
    if not rules:
        rules.append(_generate_fallback_rule(task_type, feedback, lang))
    
    return rules


def _build_rule(task_type, feedback, rule_def):
    """Build a rule dict from definition."""
    return {
        "id": str(uuid.uuid4()),
        "rule_name": rule_def["rule_name"],
        "task_type": task_type,
        "trigger_condition": rule_def["trigger_condition"],
        "rule_content": rule_def["rule_content"],
        "not_applicable_scenario": rule_def["not_applicable_scenario"],
        "source_feedback": feedback,
        "created_at": datetime.now().isoformat(),
        "usage_count": 0,
        "status": "active"
    }


def _generate_fallback_rule(task_type, feedback, lang="zh"):
    """Generate a fallback rule when no keywords match."""
    if lang == "zh":
        return {
            "id": str(uuid.uuid4()),
            "rule_name": "根据本次纠正形成的临时质量规则",
            "task_type": task_type,
            "trigger_condition": "用户对 AI 输出表达不满意但未提供明确分类。",
            "rule_content": "根据用户纠正意见调整当前输出，并在下次类似任务开始前先询问用户是否沿用该标准。",
            "not_applicable_scenario": "用户明确表示这只是一次性要求。",
            "source_feedback": feedback,
            "created_at": datetime.now().isoformat(),
            "usage_count": 0,
            "status": "active"
        }
    else:
        return {
            "id": str(uuid.uuid4()),
            "rule_name": "Temporary quality rule from this correction",
            "task_type": task_type,
            "trigger_condition": "User is dissatisfied with AI output but did not provide clear categorization.",
            "rule_content": "Adjust current output based on user feedback, and ask the user before the next similar task whether to apply this standard.",
            "not_applicable_scenario": "User explicitly states this is a one-time request.",
            "source_feedback": feedback,
            "created_at": datetime.now().isoformat(),
            "usage_count": 0,
            "status": "active"
        }


def _detect_intent_flags(feedback):
    """Detect intent flags from correction feedback."""
    if not feedback:
        return {"vague": False, "ai_like": False, "structure": False, "formal": False, "language": False}
    
    return {
        "vague": any(kw in feedback for kw in ["太虚", "空泛", "不具体", "痛点不痛", "没有故事感", "vague", "generic", "not specific"]),
        "ai_like": any(kw in feedback for kw in ["太 AI", "AI味", "模板", "不像人话", "corporate", "机器人", "too AI", "template", "robotic"]),
        "structure": any(kw in feedback for kw in ["格式", "结构", "顺序", "逻辑", "框架", "章节", "format", "structure", "order", "logic"]),
        "formal": any(kw in feedback for kw in ["正式", "提交", "比赛", "评审", "作品说明", "申报", "提案", "formal", "submit", "competition", "review", "proposal"]),
        "language": any(kw in feedback for kw in ["中英文夹杂", "不要英文", "中文为主", "英文太多", "mixed language", "no English", "Chinese only"])
    }


def _generate_revised_version(current_output, feedback, rules, lang="zh"):
    """Generate a real revised version based on flags and rules."""
    if not current_output:
        if lang == "zh":
            return "请先提供当前 AI 输出。EchoRule 需要基于原始版本和纠正意见来生成修复稿。"
        else:
            return "Please provide the current AI output first. EchoRule needs the original version and correction feedback to generate a fix."
    
    flags = _detect_intent_flags(feedback)
    
    # Check if this is formal material
    is_formal = flags["formal"] or any(kw in current_output for kw in ["作品说明", "提案", "正式", "申报", "project", "proposal", "formal"])
    
    # Generate based on flags
    if flags["vague"] or flags["ai_like"]:
        if is_formal:
            return _generate_formal_rewrite(current_output, flags, lang)
        else:
            return _generate_general_rewrite(current_output, flags, lang)
    
    # Fallback: still generate a better version
    return _generate_natural_rewrite(current_output, lang)


def _generate_formal_rewrite(current_output, flags, lang="zh"):
    """Generate a formal material rewrite."""
    if lang == "zh":
        issues = []
        if flags["vague"]:
            issues.append("空泛")
        if flags["ai_like"]:
            issues.append("AI腔")
        if flags["language"]:
            issues.append("中英文夹杂")
        
        issue_str = "、".join(issues) if issues else "表达不够自然"
        
        return f"""【修复后版本】

很多知识工作者已经开始用 AI 写材料、改邮件、做方案，但真正耗时的往往不是生成第一版，而是把第一版改到能够交付。AI 可以很快给出初稿，却常常写得{issue_str}，甚至反复犯同样的表达问题。用户每次都要重新解释"不要太 AI""痛点要具体""这不是正式提交材料的写法"。

EchoRule 关注的正是这个反复返工的时刻。它在用户纠正 AI 输出时，先帮助用户修复当前内容，再把这次修改背后的交付标准沉淀为下次可复用的 EchoRule。这样，每一次关键修改都不会消失在一次性对话里，而会在下一次类似任务开始时被重新调用，帮助用户减少重复解释和同类返工。

正式提交材料应包含背景、业务场景、痛点、主要功能、使用工具、数据来源、预期价值和推广可能，而不能只堆砌抽象概念。"""
    else:
        issues = []
        if flags["vague"]:
            issues.append("vague")
        if flags["ai_like"]:
            issues.append("AI-like")
        if flags["language"]:
            issues.append("mixed language")
        
        issue_str = ", ".join(issues) if issues else "unnatural"
        
        return f"""[Repaired Version]

Many knowledge workers have started using AI to write materials, revise emails, and create proposals. But the real time sink is often not generating the first draft—it's revising that draft until it's deliverable. AI can produce initial drafts quickly, but they often come out {issue_str}, repeating the same expression problems. Users have to explain over and over: "Don't sound too AI," "Make the pain points specific," "This isn't how formal submissions should be written."

EchoRule focuses on this exact moment of repeated rework. When users correct AI output, EchoRule first helps repair the current content, then captures the delivery standards behind that revision into reusable EchoRules for next time. This way, every key revision doesn't disappear into a one-off conversation—it gets recalled at the start of the next similar task, helping users reduce repeated explanations and recurring rework.

Formal submission materials should include background, business scenario, pain points, main features, tools used, data sources, expected value, and promotion potential—not just stack abstract concepts."""


def _generate_general_rewrite(current_output, flags, lang="zh"):
    """Generate a general rewrite for non-formal content."""
    if lang == "zh":
        return f"""【修复后版本】

在实际工作中，我们经常遇到这样的情况：AI 能快速生成初稿，但内容往往不够具体，或者表达过于模板化。用户需要反复纠正，才能让内容真正符合交付标准。

这次修改的核心是：先说清楚真实的工作场景和具体问题，再介绍功能或价值。避免使用空泛的词汇，让表达更像真实工作者会写的内容。

如果需要进一步调整，请告诉我具体的使用场景和目标受众。"""
    else:
        return f"""[Repaired Version]

In real work, we often encounter this situation: AI can quickly generate initial drafts, but the content is often not specific enough or the expression is too templated. Users need repeated corrections before the content truly meets delivery standards.

The core of this revision is: first clarify the real work scenario and specific problems, then introduce features or value. Avoid using empty vocabulary, and make the expression read like something a real worker would write.

If further adjustments are needed, please tell me the specific usage scenario and target audience."""


def _generate_natural_rewrite(current_output, lang="zh"):
    """Generate a natural version when no specific flags match."""
    ai_words = ["赋能", "闭环", "智能化", "全面提升", "打造", "本工具通过"]
    has_ai_words = any(word in current_output for word in ai_words)
    
    if lang == "zh":
        if has_ai_words:
            return f"""【修复后版本】

在实际工作中，AI 可以帮助我们快速生成初稿，但真正重要的是让内容符合具体的交付标准。这次修改去掉了空泛的表达，改用更自然、具体的语言来描述工作场景和实际需求。

如果需要调整方向或补充细节，请告诉我。"""
        else:
            return f"""【修复后版本】

基于你的纠正意见，我已将内容调整为更自然、更适合交付的表达。修改重点包括：使用更具体的场景描述，避免模板化语言，确保结构清晰且符合目标受众的期待。

如有需要进一步调整的地方，请随时告诉我。"""
    else:
        if has_ai_words:
            return f"""[Repaired Version]

In real work, AI can help us quickly generate initial drafts, but what really matters is making the content meet specific delivery standards. This revision removes empty expressions and replaces them with more natural, specific language to describe work scenarios and actual needs.

If you need to adjust the direction or add details, please let me know."""
        else:
            return f"""[Repaired Version]

Based on your correction feedback, I have adjusted the content to be more natural and delivery-ready. Key revisions include: using more specific scenario descriptions, avoiding templated language, and ensuring clear structure that meets the target audience's expectations.

If you need any further adjustments, please feel free to let me know."""


def _generate_revision_rationale(rules, lang="zh"):
    """Generate revision rationale that sounds like delivery standards."""
    if not rules:
        if lang == "zh":
            return ["根据用户纠正意见生成临时质量规则，供本次修改和下次参考。"]
        else:
            return ["Temporary quality rules generated based on user correction feedback, for this revision and future reference."]
    
    rationale_map = _RATIONALE_MAP.get(lang, _RATIONALE_MAP["en"])
    
    rationale = []
    for rule in rules:
        rule_name = rule["rule_name"]
        if rule_name in rationale_map:
            rationale.append(rationale_map[rule_name])
    
    return rationale


def _generate_prompt_patch(rules, lang="zh"):
    """Generate prompt patch with echo-back feeling."""
    if not rules:
        if lang == "zh":
            return "下次处理类似任务时，请根据用户纠正意见调整输出质量。"
        else:
            return "When handling similar tasks next time, please adjust output quality based on user correction feedback."
    
    rule_contents = [rule["rule_content"] for rule in rules]
    numbered_rules = "\n".join([f"{i+1}. {content}" for i, content in enumerate(rule_contents)])
    
    if lang == "zh":
        prompt_patch = f"""下次开始类似任务时，请让以下 EchoRules 提前回响：

{numbered_rules}

在开始写作前，请先确认：
- 目标受众是谁；
- 这是正式提交还是内部讨论；
- 需要中文、英文还是双语；
- 是否需要故事感或真实业务场景；
- 最终交付格式是什么。"""
    else:
        prompt_patch = f"""Before starting a similar task next time, let these EchoRules echo back in advance:

{numbered_rules}

Before writing, please confirm:
- Who is the target audience?
- Is this a formal submission or internal discussion?
- Chinese, English, or bilingual?
- Does it need storytelling or real business scenarios?
- What is the final delivery format?"""
    
    return prompt_patch


def _generate_checklist(lang="zh"):
    """Generate checklist based on language."""
    if lang == "zh":
        return [
            "是否先说明真实业务场景？",
            "是否避免空泛、模板化、AI 腔表达？",
            "是否符合目标受众和正式程度？",
            "是否结构清晰，方便直接交付？",
            "是否避免不必要的中英文夹杂？"
        ]
    else:
        return [
            "Does it start with a real business scenario?",
            "Does it avoid vague, templated, AI-speak expressions?",
            "Does it match the target audience and formality level?",
            "Is the structure clear and ready for delivery?",
            "Does it avoid unnecessary mixed language?"
        ]
