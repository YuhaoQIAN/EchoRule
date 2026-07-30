"""Template and matching helpers for EchoRule v1."""

from __future__ import annotations

import re
from typing import Any


def _tokenize(text: str) -> set[str]:
    if not text:
        return set()
    lowered = text.lower()
    raw = re.split(r"[^\w\u4e00-\u9fff]+", lowered)
    return {token for token in raw if len(token) >= 2}


def _score_rule(new_task_context: str, new_task_description: str, rule: dict[str, Any]) -> int:
    score = 0
    task_context = str(rule.get("task_context", "")).lower()
    trigger = str(rule.get("trigger_condition", "")).lower()
    content = str(rule.get("rule_content", "")).lower()

    new_ctx = (new_task_context or "").lower()
    new_desc = (new_task_description or "").lower()

    # Priority 1: task context match
    if new_ctx and task_context:
        if new_ctx == task_context:
            score += 70
        elif new_ctx in task_context or task_context in new_ctx:
            score += 45

    # Priority 2: trigger condition keywords
    trigger_tokens = _tokenize(trigger)
    desc_tokens = _tokenize(f"{new_ctx} {new_desc}")
    trigger_overlap = len(trigger_tokens & desc_tokens)
    score += min(22, trigger_overlap * 6)

    # Priority 3: rule content keywords
    content_tokens = _tokenize(content)
    content_overlap = len(content_tokens & desc_tokens)
    score += min(15, content_overlap * 3)

    return score


def match_rules_for_task(
    new_task_context: str,
    new_task_description: str,
    rules: list[dict[str, Any]],
    top_k: int = 8,
) -> dict[str, Any]:
    """Match active rules for a new task using lightweight prioritized scoring."""
    active_rules = [rule for rule in rules if str(rule.get("status", "active")).lower() == "active"]
    if not active_rules:
        return {
            "matched_rules": [],
            "loaded_guardrails": [],
            "no_exact_match": True,
            "active_rules_for_manual_review": [],
        }

    scored = [(rule, _score_rule(new_task_context, new_task_description, rule)) for rule in active_rules]
    scored.sort(key=lambda item: item[1], reverse=True)

    matched = [rule for rule, score in scored if score >= 28][:top_k]
    no_exact_match = len(matched) == 0
    if no_exact_match:
        matched = [rule for rule, _ in scored[: min(top_k, len(scored))]]

    loaded_guardrails = [f"- {rule.get('rule_content', '').strip()}" for rule in matched if rule.get("rule_content")]
    return {
        "matched_rules": matched,
        "loaded_guardrails": loaded_guardrails,
        "no_exact_match": no_exact_match,
        "active_rules_for_manual_review": active_rules,
    }


def build_starting_prompt(new_task_context: str, new_task_description: str, matched_rules: list[dict[str, Any]]) -> str:
    """Build a copy-ready prompt that applies matched EchoRules before drafting."""
    prefix = "These EchoRules were captured from previous correction moments. Apply them before drafting so the same issue does not happen again."

    if not matched_rules:
        return (
            f"Task Context: {new_task_context}\n"
            f"Task Description: {new_task_description}\n\n"
            f"{prefix}\n"
            "No exact EchoRule matched this task yet. You can still review active rules manually."
        )

    guardrails = "\n".join(
        [
            f"{idx}. {rule.get('rule_content', '').strip()}"
            for idx, rule in enumerate(matched_rules, start=1)
            if rule.get("rule_content")
        ]
    )
    return (
        f"Task Context: {new_task_context}\n"
        f"Task Description: {new_task_description}\n\n"
        f"{prefix}\n\n"
        "Loaded Guardrails:\n"
        f"{guardrails}\n\n"
        "Before drafting, confirm audience, format, and delivery constraints. Then produce a direct, delivery-ready first draft."
    )
