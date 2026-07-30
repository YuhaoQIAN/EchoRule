"""Formatter module — produce human-readable and machine-readable output."""

from __future__ import annotations

import json
from typing import Any


def format_episode(episode_dict: dict[str, Any], as_json: bool = False) -> str:
    if as_json:
        return json.dumps(episode_dict, ensure_ascii=False, indent=2)
    lines = [
        f"Episode: {episode_dict.get('id', '')}",
        f"  Timestamp: {episode_dict.get('timestamp', '')}",
        f"  Scope: {episode_dict.get('project_scope', '')}",
        f"  Task: {episode_dict.get('task_context', '')}",
        f"  Signal: {episode_dict.get('signal_type', '')}",
        f"  User: {episode_dict.get('user_message', '')[:120]}",
    ]
    if episode_dict.get("assistant_before"):
        lines.append(f"  Before: {episode_dict['assistant_before'][:120]}...")
    if episode_dict.get("assistant_after"):
        lines.append(f"  After: {episode_dict['assistant_after'][:120]}...")
    return "\n".join(lines)


def format_candidate(cand_dict: dict[str, Any], as_json: bool = False) -> str:
    if as_json:
        return json.dumps(cand_dict, ensure_ascii=False, indent=2)
    lines = [
        f"Candidate: {cand_dict.get('id', '')}",
        f"  Status: {cand_dict.get('status', '')}",
        f"  Confidence: {cand_dict.get('confidence', 0):.2f}",
        f"  Scope: {cand_dict.get('scope', '')}",
        f"  Task pattern: {cand_dict.get('task_pattern', '')}",
        f"  Learning: {cand_dict.get('proposed_learning', '')[:200]}",
        f"  Evidence: {len(cand_dict.get('evidence_ids', []))} episode(s)",
    ]
    return "\n".join(lines)


def format_rule(rule_dict: dict[str, Any], as_json: bool = False) -> str:
    if as_json:
        return json.dumps(rule_dict, ensure_ascii=False, indent=2)
    lines = [
        f"Rule: {rule_dict.get('id', '')}",
        f"  Name: {rule_dict.get('name', '')}",
        f"  Status: {rule_dict.get('status', '')}",
        f"  Confidence: {rule_dict.get('confidence', 0):.2f}",
        f"  Scope: {rule_dict.get('scope', '')}",
        f"  Task pattern: {rule_dict.get('task_pattern', '')}",
        f"  Trigger: {rule_dict.get('trigger_condition', '')}",
        f"  Instruction: {rule_dict.get('instruction', '')[:200]}",
        f"  Exceptions: {', '.join(rule_dict.get('exceptions', []))}",
        f"  Evidence: {len(rule_dict.get('evidence_ids', []))} episode(s)",
        f"  Usage: {rule_dict.get('usage_count', 0)} (success={rule_dict.get('success_count', 0)}, fail={rule_dict.get('failure_count', 0)})",
    ]
    return "\n".join(lines)


def format_summary(summary: dict[str, int], as_json: bool = False) -> str:
    if as_json:
        return json.dumps(summary, ensure_ascii=False, indent=2)
    lines = ["InStep Memory Summary:"]
    for key, val in summary.items():
        lines.append(f"  {key}: {val}")
    return "\n".join(lines)
