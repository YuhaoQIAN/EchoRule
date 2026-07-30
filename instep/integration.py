"""Integration layer — platform-agnostic API for InStep Core.

Provides four minimal operations (capture, recall, feedback, forget)
with user isolation via namespace hashing.

This module is the single entry point for external platforms (Coze, etc.).
It wraps the existing Core without modifying it.

Environment variables:
    INSTEP_STORAGE_DIR: Storage root directory (default: "memory")
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any

from .capture import run_capture
from .decay import record_feedback
from .models import CandidateStatus, FeedbackOutcome, RuleStatus
from .retrieval import run_recall
from .store import MemoryStore


def _default_base_dir() -> str:
    """Get storage root from environment or default.

    Priority:
    1. INSTEP_STORAGE_DIR (explicit)
    2. <package_root>/memory/ (workspace-relative, safe for Coze)

    Never defaults to /root/ or CWD-relative paths.
    """
    explicit = os.environ.get("INSTEP_STORAGE_DIR", "").strip()
    if explicit:
        return explicit
    # Default: memory/ inside the package root (parent of instep/)
    package_root = Path(__file__).resolve().parent.parent
    return str(package_root / "memory")


# --- Identity Resolution ---

def resolve_identity(
    explicit_user_id: str = "",
    explicit_project_scope: str = "",
    explicit_session_id: str = "",
) -> dict[str, Any]:
    """Resolve identity with honest degradation strategy.

    Priority:
    1. Explicit user_id parameter
    2. INSTEP_USER_ID env var
    3. COZE_CLAW_AGENT_ID env var (agent-scoped, NOT end-user)
    4. anonymous (agent-scoped)

    Returns dict with:
        user_id, project_scope, session_id, scope_type,
        identity_source, end_user_isolated
    """
    user_id = explicit_user_id.strip() if explicit_user_id else ""
    project_scope = explicit_project_scope.strip() if explicit_project_scope else ""
    session_id = explicit_session_id.strip() if explicit_session_id else ""
    identity_source = "explicit"
    end_user_isolated = True

    # Fallback to environment
    if not user_id:
        env_uid = os.environ.get("INSTEP_USER_ID", "").strip()
        if env_uid:
            user_id = env_uid
            identity_source = "INSTEP_USER_ID"
        else:
            end_user_isolated = False

    if not project_scope:
        project_scope = os.environ.get("INSTEP_PROJECT_SCOPE", "default").strip()
    if not session_id:
        session_id = os.environ.get("INSTEP_SESSION_ID", "").strip()

    # Determine scope type
    scope_type = "user-isolated" if end_user_isolated else "agent-scoped"
    if not user_id:
        agent_id = os.environ.get("COZE_CLAW_AGENT_ID", "").strip()
        if agent_id:
            user_id = f"agent:{agent_id}"
            identity_source = "COZE_CLAW_AGENT_ID"
        else:
            user_id = "anonymous"
            identity_source = "anonymous"
        scope_type = "agent-scoped"
        end_user_isolated = False

    if not project_scope:
        project_scope = "default"

    return {
        "user_id": user_id,
        "project_scope": project_scope,
        "session_id": session_id,
        "scope_type": scope_type,
        "identity_source": identity_source,
        "end_user_isolated": end_user_isolated,
    }


# --- User Namespace Resolution ---

_UNSAFE_PATH_CHARS = re.compile(r"[^\w\-.]")


def resolve_user_namespace(
    user_id: str,
    project_scope: str = "default",
    base_dir: str | Path | None = None,
) -> Path:
    """Resolve a user-scoped storage path.

    Security:
    - user_id is hashed (SHA-256[:16]) to avoid sensitive data in paths.
    - project_scope is sanitized (alphanumeric, hyphens, underscores only).
    - Path traversal (../, absolute paths) is rejected.

    Returns:
        Path: <base_dir>/<user_hash>/<safe_project_scope>/
    """
    if not user_id or not user_id.strip():
        raise ValueError("user_id is required and cannot be empty")

    # Reject path traversal attempts
    if ".." in user_id or "/" in user_id or "\\" in user_id:
        raise ValueError("user_id contains path traversal characters")
    if Path(user_id).is_absolute():
        raise ValueError("user_id cannot be an absolute path")

    # Hash user_id for safe directory name
    user_hash = hashlib.sha256(user_id.strip().encode("utf-8")).hexdigest()[:16]

    # Sanitize project_scope
    safe_scope = _sanitize_scope(project_scope)

    if base_dir is None:
        base_dir = _default_base_dir()
    base = Path(base_dir)
    return base / user_hash / safe_scope


def _sanitize_scope(scope: str) -> str:
    """Sanitize project scope to a safe directory name."""
    if not scope or not scope.strip():
        return "default"
    # Replace unsafe chars with underscore, limit length
    safe = _UNSAFE_PATH_CHARS.sub("_", scope.strip())
    safe = safe[:64]  # Limit length
    if not safe or safe in (".", ".."):
        return "default"
    # Reject traversal
    if ".." in safe:
        return "default"
    return safe


def get_user_store(
    user_id: str,
    project_scope: str = "default",
    base_dir: str | Path | None = None,
) -> MemoryStore:
    """Create a MemoryStore scoped to a specific user and project.

    This does NOT modify the existing single-user CLI behavior.
    """
    namespace_path = resolve_user_namespace(user_id, project_scope, base_dir)
    return MemoryStore(base_dir=namespace_path)


# --- Integration Operations ---

def capture(
    user_id: str,
    user_correction: str,
    project_scope: str = "default",
    session_id: str = "",
    task_context: str = "",
    assistant_before: str = "",
    assistant_after: str = "",
    explicit_remember: bool = False,
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Capture a correction or explicit instruction.

    Returns structured result per Integration Contract.
    """
    if not user_correction or not user_correction.strip():
        return {
            "status": "ignored",
            "episode_id": None,
            "candidate_ids": [],
            "candidate_summaries": [],
            "reason": "user_correction is empty",
        }

    try:
        store = get_user_store(user_id, project_scope, base_dir)
    except ValueError as e:
        return {
            "status": "error",
            "error_code": "ISOLATION_VIOLATION",
            "reason": str(e),
        }

    # Elevate signal if explicit_remember
    source = "explicit"
    message = user_correction
    if explicit_remember:
        # Prepend a high-confidence trigger pattern
        if not any(p in message for p in ["记住这个", "remember this"]):
            message = f"记住这个：{message}"

    result = run_capture(
        store=store,
        user_message=message,
        assistant_before=assistant_before,
        assistant_after=assistant_after,
        task_context=task_context,
        session_id=session_id,
        source=source,
        project_scope=project_scope,
    )

    if result.episode is None:
        return {
            "status": "ignored",
            "episode_id": None,
            "candidate_ids": [],
            "candidate_summaries": [],
            "reason": result.message,
        }

    # Determine status
    if result.duplicates_skipped > 0 and not result.candidates:
        status = "duplicate"
    else:
        status = "captured"

    return {
        "status": status,
        "episode_id": result.episode.id,
        "candidate_ids": [c.id for c in result.candidates],
        "candidate_summaries": [c.proposed_learning[:80] for c in result.candidates],
        "reason": result.message,
    }


def recall(
    user_id: str,
    task_description: str,
    project_scope: str = "default",
    top_k: int = 3,
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Recall relevant working rules for a task.

    Returns structured result per Integration Contract.
    """
    if not task_description or not task_description.strip():
        return {
            "status": "no_match",
            "matches": [],
            "context_block": "",
        }

    try:
        store = get_user_store(user_id, project_scope, base_dir)
    except ValueError as e:
        return {
            "status": "error",
            "error_code": "ISOLATION_VIOLATION",
            "reason": str(e),
        }

    result = run_recall(
        store=store,
        task=task_description,
        project_scope=project_scope,
        top_k=top_k,
    )

    if not result.items:
        return {
            "status": "no_match",
            "matches": [],
            "context_block": "",
        }

    matches = [
        {
            "rule_id": item.rule.id,
            "instruction": item.rule.instruction,
            "match_reason": "; ".join(item.reasons),
            "exceptions": item.rule.exceptions,
            "relevance": round(item.normalized_score, 4),
        }
        for item in result.items
    ]

    return {
        "status": "matched",
        "matches": matches,
        "context_block": result.to_prompt_block(),
    }


def feedback(
    user_id: str,
    rule_id: str,
    outcome: str,
    project_scope: str = "default",
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Record feedback on an applied rule.

    Returns structured result per Integration Contract.
    """
    valid_outcomes = {f.value for f in FeedbackOutcome}
    if outcome not in valid_outcomes:
        return {
            "status": "invalid_outcome",
            "rule_id": rule_id,
            "new_confidence": None,
            "reason": f"outcome must be one of: {', '.join(sorted(valid_outcomes))}",
        }

    try:
        store = get_user_store(user_id, project_scope, base_dir)
    except ValueError as e:
        return {
            "status": "error",
            "error_code": "ISOLATION_VIOLATION",
            "reason": str(e),
        }

    success = record_feedback(store, rule_id, outcome)
    if not success:
        return {
            "status": "not_found",
            "rule_id": rule_id,
            "new_confidence": None,
            "reason": f"Rule {rule_id} not found in this namespace",
        }

    # Get updated confidence
    rules = store.load_rules()
    updated = next((r for r in rules if r.id == rule_id), None)
    new_conf = updated.confidence if updated else None

    return {
        "status": "recorded",
        "rule_id": rule_id,
        "new_confidence": new_conf,
        "reason": f"Feedback '{outcome}' recorded",
    }


def forget(
    user_id: str,
    memory_id: str,
    action: str = "disable",
    project_scope: str = "default",
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Disable, supersede, archive, or delete a memory item.

    Returns structured result per Integration Contract.
    """
    valid_actions = {"disable", "supersede", "archive", "hard_delete"}
    if action not in valid_actions:
        return {
            "status": "invalid_action",
            "memory_id": memory_id,
            "action_taken": None,
            "reason": f"action must be one of: {', '.join(sorted(valid_actions))}",
        }

    try:
        store = get_user_store(user_id, project_scope, base_dir)
    except ValueError as e:
        return {
            "status": "error",
            "error_code": "ISOLATION_VIOLATION",
            "reason": str(e),
        }

    # Try rules first
    rules = store.load_rules()
    target_rule = next((r for r in rules if r.id == memory_id), None)

    if target_rule:
        if action == "hard_delete":
            remaining = [r for r in rules if r.id != memory_id]
            store.save_rules(remaining)
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": "hard_delete",
                "reason": "Rule permanently deleted",
            }
        elif action == "disable":
            store.update_rule(memory_id, {"status": RuleStatus.DISABLED.value})
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": "disable",
                "reason": "Rule disabled (recoverable)",
            }
        elif action == "supersede":
            store.update_rule(memory_id, {"status": RuleStatus.SUPERSEDED.value})
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": "supersede",
                "reason": "Rule marked as superseded",
            }
        elif action == "archive":
            store.update_rule(memory_id, {"status": RuleStatus.DISABLED.value})
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": "archive",
                "reason": "Rule archived (disabled)",
            }

    # Try candidates
    candidates = store.load_candidates()
    target_cand = next((c for c in candidates if c.id == memory_id), None)

    if target_cand:
        if action == "hard_delete":
            remaining = [c for c in candidates if c.id != memory_id]
            store.save_candidates(remaining)
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": "hard_delete",
                "reason": "Candidate permanently deleted",
            }
        else:
            store.update_candidate(memory_id, {"status": CandidateStatus.REJECTED.value})
            return {
                "status": "done",
                "memory_id": memory_id,
                "action_taken": action,
                "reason": f"Candidate rejected ({action})",
            }

    return {
        "status": "not_found",
        "memory_id": memory_id,
        "action_taken": None,
        "reason": f"ID {memory_id} not found in this namespace",
    }
