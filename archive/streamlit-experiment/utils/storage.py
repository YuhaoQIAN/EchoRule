"""EchoRule storage layer with schema compatibility and local JSON persistence."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RULES_FILE = DATA_DIR / "echorules.json"


def _now_iso() -> str:
    return datetime.now().isoformat()


def _normalize_rule(rule: dict[str, Any]) -> dict[str, Any]:
    now = _now_iso()
    rule_id = str(rule.get("id") or uuid.uuid4())

    task_context = (rule.get("task_context") or rule.get("task_type") or "General Task").strip()
    source_correction = (rule.get("source_correction") or rule.get("source_feedback") or "").strip()

    normalized = {
        "id": rule_id,
        "rule_name": str(rule.get("rule_name") or "Unnamed EchoRule").strip(),
        "task_context": task_context,
        "trigger_condition": str(rule.get("trigger_condition") or "Apply when the task context is similar.").strip(),
        "rule_content": str(rule.get("rule_content") or "Clarify concrete context before drafting.").strip(),
        "not_applicable_scenario": str(rule.get("not_applicable_scenario") or "When user explicitly asks for free-form brainstorming.").strip(),
        "source_ai_draft": str(rule.get("source_ai_draft") or "").strip(),
        "source_correction": source_correction,
        "hidden_delivery_standard": str(rule.get("hidden_delivery_standard") or "Correction moments should produce reusable delivery constraints.").strip(),
        "confidence": float(rule.get("confidence", 0.65) or 0.65),
        "created_at": str(rule.get("created_at") or now),
        "updated_at": str(rule.get("updated_at") or rule.get("created_at") or now),
        "usage_count": int(rule.get("usage_count", 0) or 0),
        "status": "active" if str(rule.get("status", "active")).lower() == "active" else "disabled",
    }

    normalized["confidence"] = max(0.0, min(1.0, normalized["confidence"]))
    normalized["usage_count"] = max(0, normalized["usage_count"])
    return normalized


def _normalize_rules(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [_normalize_rule(rule) for rule in rules if isinstance(rule, dict)]


def _ensure_parent() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_rules() -> list[dict[str, Any]]:
    """Load rules from local storage with backward compatibility.

    Behavior:
    - Missing file -> create empty storage and return [].
    - Corrupted JSON -> keep a .corrupted backup, reset to [].
    - Non-list payload -> reset to [].
    - Legacy schema fields are normalized.
    """
    _ensure_parent()
    if not RULES_FILE.exists():
        save_rules([])
        return []

    try:
        raw = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        corrupted_path = RULES_FILE.with_suffix(".corrupted.json")
        RULES_FILE.replace(corrupted_path)
        save_rules([])
        return []
    except OSError:
        return []

    if not isinstance(raw, list):
        save_rules([])
        return []

    normalized = _normalize_rules(raw)
    if normalized != raw:
        save_rules(normalized)
    return normalized


def save_rules(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Save normalized rules to local JSON file and return saved list."""
    _ensure_parent()
    normalized = _normalize_rules(rules if isinstance(rules, list) else [])
    RULES_FILE.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    return normalized


def add_rules(new_rules: list[dict[str, Any]] | dict[str, Any]) -> list[dict[str, Any]]:
    """Append new rule(s) into local storage and return merged list."""
    if not new_rules:
        return load_rules()

    incoming = new_rules if isinstance(new_rules, list) else [new_rules]
    existing = load_rules()
    combined = existing + _normalize_rules(incoming)
    return save_rules(combined)


def update_rule(rule_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    """Update one rule by id. Returns updated rule or None when not found."""
    if not rule_id or not isinstance(updates, dict):
        return None

    rules = load_rules()
    updated_rule = None
    for idx, rule in enumerate(rules):
        if rule.get("id") != rule_id:
            continue
        merged = dict(rule)
        merged.update(updates)
        merged["updated_at"] = _now_iso()
        rules[idx] = _normalize_rule(merged)
        updated_rule = rules[idx]
        break

    if updated_rule is None:
        return None

    save_rules(rules)
    return updated_rule


def delete_rule(rule_id: str) -> bool:
    """Delete one rule by id. Returns False when id does not exist."""
    rules = load_rules()
    remaining = [rule for rule in rules if rule.get("id") != rule_id]
    if len(remaining) == len(rules):
        return False
    save_rules(remaining)
    return True


def set_rule_status(rule_id: str, status: str) -> bool:
    """Set rule status to active/disabled. Returns False if rule does not exist."""
    safe_status = "active" if str(status).lower() == "active" else "disabled"
    return update_rule(rule_id, {"status": safe_status}) is not None


def increment_usage(rule_id: str) -> bool:
    """Increase rule usage count by 1. Returns False if rule does not exist."""
    rules = load_rules()
    for idx, rule in enumerate(rules):
        if rule.get("id") != rule_id:
            continue
        next_count = int(rule.get("usage_count", 0)) + 1
        rules[idx] = _normalize_rule({**rule, "usage_count": next_count, "updated_at": _now_iso()})
        save_rules(rules)
        return True
    return False


def export_rules_markdown() -> str:
    """Export rules as a readable Markdown document."""
    rules = load_rules()
    if not rules:
        return "# EchoRule Memory Export\n\nNo rules saved yet."

    lines = [
        "# EchoRule Memory Export",
        "",
        "Rules captured from real corrections.",
        "",
    ]
    for i, rule in enumerate(rules, start=1):
        lines.extend(
            [
                f"## {i}. {rule['rule_name']}",
                f"- Task context: {rule['task_context']}",
                f"- When this should echo back: {rule['trigger_condition']}",
                f"- Rule: {rule['rule_content']}",
                f"- Do not use when: {rule['not_applicable_scenario']}",
                f"- Source correction: {rule['source_correction']}",
                f"- Hidden delivery standard: {rule['hidden_delivery_standard']}",
                f"- Confidence: {rule['confidence']:.2f}",
                f"- Status: {rule['status']}",
                f"- Usage count: {rule['usage_count']}",
                f"- Created at: {rule['created_at']}",
                "",
            ]
        )
    return "\n".join(lines)


def export_rules_json() -> str:
    """Export all normalized rules as JSON string."""
    return json.dumps(load_rules(), ensure_ascii=False, indent=2)
