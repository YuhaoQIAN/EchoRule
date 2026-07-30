"""Coze platform adapter for InStep.

Status: Level A — contract adapter, pending real platform validation.

This adapter provides platform-agnostic payload parsing and response formatting
for the Coze (扣子) platform. It does NOT claim working integration.

Verified capabilities:
- parse_capture_payload(): Parse Coze skill input into Core capture format
- parse_recall_payload(): Parse Coze skill input into Core recall format
- format_skill_response(): Format Core output into Coze-compatible response

NOT verified:
- Coze skill lifecycle (pre-prompt / post-response hooks)
- Coze persistent storage availability
- Coze cross-session data access
- Coze hidden context injection
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class CozeCapturePayload:
    """Parsed capture payload from Coze skill input."""

    user_correction: str
    user_id: str = ""
    project_scope: str = "default"
    session_id: str = ""
    task_context: str = ""
    assistant_before: str = ""
    assistant_after: str = ""
    explicit_remember: bool = False


@dataclass
class CozeRecallPayload:
    """Parsed recall payload from Coze skill input."""

    task_description: str
    user_id: str = ""
    project_scope: str = "default"
    top_k: int = 3


@dataclass
class CozeFeedbackPayload:
    """Parsed feedback payload from Coze skill input."""

    rule_id: str
    outcome: str
    user_id: str = ""
    project_scope: str = "default"


@dataclass
class CozeForgetPayload:
    """Parsed forget payload from Coze skill input."""

    memory_id: str
    user_id: str = ""
    action: str = "disable"
    project_scope: str = "default"


def parse_capture_payload(raw: str | dict[str, Any]) -> CozeCapturePayload:
    """Parse raw Coze skill input into a capture payload.

    Accepts either a JSON string or a dict.
    Handles Coze's potential wrapping formats.

    Raises:
        ValueError: If required fields are missing.
    """
    data = _parse_raw_input(raw)

    user_correction = data.get("user_correction", "").strip()

    if not user_correction:
        raise ValueError("user_correction is required")

    return CozeCapturePayload(
        user_correction=user_correction,
        user_id=data.get("user_id") or "",
        project_scope=data.get("project_scope", "default").strip() or "default",
        session_id=data.get("session_id", ""),
        task_context=data.get("task_context", ""),
        assistant_before=data.get("assistant_before", ""),
        assistant_after=data.get("assistant_after", ""),
        explicit_remember=bool(data.get("explicit_remember", False)),
    )


def parse_recall_payload(raw: str | dict[str, Any]) -> CozeRecallPayload:
    """Parse raw Coze skill input into a recall payload.

    Raises:
        ValueError: If required fields are missing.
    """
    data = _parse_raw_input(raw)

    task_description = data.get("task_description", "").strip()

    if not task_description:
        raise ValueError("task_description is required")

    top_k = data.get("top_k", 3)
    if not isinstance(top_k, int) or top_k < 1:
        top_k = 3

    return CozeRecallPayload(
        task_description=task_description,
        user_id=data.get("user_id") or "",
        project_scope=data.get("project_scope", "default").strip() or "default",
        top_k=min(top_k, 10),  # Cap at 10
    )


def parse_feedback_payload(raw: str | dict[str, Any]) -> CozeFeedbackPayload:
    """Parse raw Coze skill input into a feedback payload.

    Raises:
        ValueError: If required fields are missing.
    """
    data = _parse_raw_input(raw)

    rule_id = data.get("rule_id", "").strip()
    outcome = data.get("outcome", "").strip()

    if not rule_id:
        raise ValueError("rule_id is required")
    if not outcome:
        raise ValueError("outcome is required")

    return CozeFeedbackPayload(
        rule_id=rule_id,
        outcome=outcome,
        user_id=data.get("user_id") or "",
        project_scope=data.get("project_scope", "default").strip() or "default",
    )


def parse_forget_payload(raw: str | dict[str, Any]) -> CozeForgetPayload:
    """Parse raw Coze skill input into a forget payload.

    Raises:
        ValueError: If required fields are missing.
    """
    data = _parse_raw_input(raw)

    memory_id = data.get("memory_id", "").strip()

    if not memory_id:
        raise ValueError("memory_id is required")

    action = data.get("action", "disable").strip()

    return CozeForgetPayload(
        memory_id=memory_id,
        user_id=data.get("user_id") or "",
        action=action,
        project_scope=data.get("project_scope", "default").strip() or "default",
    )


def format_skill_response(result: dict[str, Any]) -> str:
    """Format a Core operation result into a Coze-compatible response string.

    Coze skills typically return plain text or markdown to the agent.
    This formats the structured result into a readable response.
    """
    status = result.get("status", "unknown")

    if status == "error":
        return f"[InStep Error] {result.get('reason', 'Unknown error')}"

    # Capture response
    if "episode_id" in result:
        if status == "captured":
            lines = [f"[InStep] Captured. Episode: {result['episode_id']}"]
            for i, summary in enumerate(result.get("candidate_summaries", []), 1):
                lines.append(f"  Candidate {i}: {summary}")
            return "\n".join(lines)
        elif status == "duplicate":
            return f"[InStep] Duplicate detected — evidence attached to existing candidate."
        elif status == "ignored":
            return f"[InStep] Ignored: {result.get('reason', 'signal too weak')}"

    # Recall response
    if "matches" in result:
        if status == "no_match":
            return "[InStep] No relevant rules found for this task."
        lines = ["[InStep: relevant past learnings]"]
        for i, match in enumerate(result["matches"], 1):
            lines.append(f"{i}. {match['instruction']}")
            lines.append(f"   Relevance: {match['relevance']:.2f} | Reason: {match['match_reason']}")
            if match.get("exceptions"):
                lines.append(f"   Exceptions: {'; '.join(match['exceptions'])}")
        lines.append("[/InStep]")
        return "\n".join(lines)

    # Feedback response
    if "new_confidence" in result:
        if status == "recorded":
            return f"[InStep] Feedback recorded. New confidence: {result['new_confidence']:.2f}"
        return f"[InStep] Feedback failed: {result.get('reason', 'unknown')}"

    # Forget response
    if "action_taken" in result:
        if status == "done":
            return f"[InStep] Done: {result['action_taken']} on {result['memory_id']}"
        return f"[InStep] Forget failed: {result.get('reason', 'unknown')}"

    # Fallback
    return json.dumps(result, ensure_ascii=False, indent=2)


# --- Internal helpers ---

def _parse_raw_input(raw: str | dict[str, Any]) -> dict[str, Any]:
    """Parse raw input that may be a JSON string or dict.

    Handles Coze's potential formats:
    - Direct JSON string
    - Dict (already parsed)
    - Wrapped in a 'input' or 'data' key
    """
    if isinstance(raw, dict):
        data = raw
    elif isinstance(raw, str):
        raw = raw.strip()
        if not raw:
            raise ValueError("Empty input")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON input: {raw[:100]}")
    else:
        raise ValueError(f"Unsupported input type: {type(raw)}")

    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object")

    # Handle Coze wrapping
    if "input" in data and isinstance(data["input"], dict):
        data = data["input"]
    elif "data" in data and isinstance(data["data"], dict):
        data = data["data"]

    return data
