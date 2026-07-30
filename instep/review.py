"""Collaboration Review Core — Hybrid architecture.

Core responsibilities:
- Evidence selection (minimal episode view)
- Scope validation
- Attribution structure validation
- Proposal schema validation
- Proposal state machine enforcement
- Review feedback persistence
- Block auto-promotion
- Block repeated rejected proposals

Agent responsibilities (NOT in this module):
- Natural language explanation of evidence
- Alternative explanations
- Suggested experiment language
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from instep.models import (
    CollaborationReview,
    Episode,
    ExperimentProposal,
    ProposalStatus,
    _now_iso,
)
from instep.proposals import (
    ProposalStore,
    transition_proposal,
    validate_proposal_schema,
)
from instep.store import MemoryStore


# --- Data Minimization ---

def build_minimal_episode_view(episode: Episode) -> dict[str, Any]:
    """Build a privacy-safe minimal view of an episode for review.

    Does NOT include full conversation, file content, or credentials.
    """
    return {
        "episode_id": episode.id,
        "project_scope": episode.project_scope,
        "task_type": episode.artifact_type,
        "task_summary": _sanitize_summary(episode.task_context),
        "observable_event": _sanitize_summary(episode.user_message),
        "correction_type": episode.signal_type,
        "outcome": episode.outcome,
        "existing_instruction_present": bool(episode.assistant_before.strip()),
        "platform_limitation_observed": False,  # Agent may override
    }


def _sanitize_summary(text: str, max_len: int = 200) -> str:
    """Truncate and sanitize text for minimal view."""
    if not text:
        return ""
    # Remove potential secrets
    from instep.models import redact_sensitive
    sanitized = redact_sensitive(text)
    if len(sanitized) > max_len:
        return sanitized[:max_len] + "..."
    return sanitized


# --- Review Orchestration ---

def run_collaboration_review(
    store: MemoryStore,
    proposal_store: ProposalStore,
    user_id: str,
    scope: str = "default",
    requested_by_user: bool = False,
    min_evidence_count: int = 2,
    persist: bool = True,
) -> dict[str, Any]:
    """Execute a collaboration review.

    Requires explicit user request. Returns structured evidence for Agent
    to generate natural language explanation.

    Returns:
        {
            "status": "explicit_request_required" | "insufficient_structured_evidence" | "review_ready",
            "review_id": str | None,
            "evidence": [...] | None,
            "proposal_count": int,
            "message": str
        }
    """
    # Gate: must be explicitly requested
    if not requested_by_user:
        return {
            "status": "explicit_request_required",
            "review_id": None,
            "evidence": None,
            "proposal_count": 0,
            "message": "Collaboration review requires explicit user request.",
        }

    # Gather episodes for this user/scope
    all_episodes = store.load_episodes()
    episodes = [
        ep for ep in all_episodes
        if ep.project_scope == scope or scope == "default"
    ]

    # Filter to correction-type episodes (most relevant for review)
    correction_episodes = [
        ep for ep in episodes
        if ep.signal_type in ("correction", "rejection", "failure")
    ]

    # Check minimum evidence threshold
    if len(correction_episodes) < min_evidence_count:
        return {
            "status": "insufficient_structured_evidence",
            "review_id": None,
            "evidence": None,
            "proposal_count": 0,
            "message": (
                f"Need at least {min_evidence_count} correction episodes "
                f"for meaningful review. Found: {len(correction_episodes)}."
            ),
        }

    # Build minimal views (data minimization)
    evidence_views = [build_minimal_episode_view(ep) for ep in correction_episodes]

    # Create review record
    review = CollaborationReview(
        scope=scope,
        requested_by_user=True,
        evidence_episode_ids=[ep.id for ep in correction_episodes],
    )

    # Persist review (skipped in read-only / dry-run mode)
    if persist:
        _save_review(proposal_store, review)
        # Expire stale proposals
        proposal_store.expire_stale_proposals()

    # Count existing proposals for this scope
    existing_proposals = proposal_store.list_proposals(scope=scope)

    return {
        "status": "review_ready",
        "review_id": review.review_id,
        "evidence": evidence_views,
        "proposal_count": len(existing_proposals),
        "message": (
            f"Review prepared with {len(evidence_views)} evidence items. "
            f"Agent may now generate proposal language."
        ),
    }


def _save_review(proposal_store: ProposalStore, review: CollaborationReview) -> None:
    """Persist a review record."""
    reviews_file = proposal_store.reviews_file
    reviews_file.parent.mkdir(parents=True, exist_ok=True)

    reviews = []
    if reviews_file.exists():
        reviews = json.loads(reviews_file.read_text(encoding="utf-8"))

    reviews.append(review.to_dict())

    tmp = reviews_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(reviews, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(reviews_file)


# --- Proposal Submission (Core validation) ---

def submit_proposal(
    proposal_store: ProposalStore,
    store: MemoryStore,
    review_id: str,
    payload: dict[str, Any],
    user_id: str,
    scope: str = "default",
) -> dict[str, Any]:
    """Validate and persist a proposal submitted by Agent.

    Core validates:
    - Schema completeness
    - Evidence IDs exist
    - No duplicate rejected pattern
    - Sets initial status to 'proposed'

    Returns:
        {"status": "created" | "validation_failed", "proposal_id": str | None, "errors": [...]}
    """
    # Validate schema
    errors = validate_proposal_schema(payload)
    if errors:
        return {
            "status": "validation_failed",
            "proposal_id": None,
            "errors": errors,
        }

    # Validate evidence IDs exist
    evidence_ids = payload.get("evidence_ids", [])
    all_episodes = store.load_episodes()
    episode_ids = {ep.id for ep in all_episodes}
    missing_evidence = [eid for eid in evidence_ids if eid not in episode_ids]

    if missing_evidence:
        return {
            "status": "validation_failed",
            "proposal_id": None,
            "errors": [f"Evidence IDs not found: {missing_evidence}"],
        }

    # Check for rejected duplicate
    observed_pattern = payload.get("observed_pattern", "")
    if proposal_store.find_rejected_pattern(observed_pattern, scope):
        return {
            "status": "validation_failed",
            "proposal_id": None,
            "errors": ["A similar proposal was already rejected. Create a new Proposal with parent_proposal_id if needed."],
        }

    # Create proposal with Core-enforced defaults
    proposal = ExperimentProposal(
        review_id=review_id,
        parent_proposal_id=payload.get("parent_proposal_id"),
        observed_pattern=observed_pattern,
        evidence_ids=evidence_ids,
        attribution=payload.get("attribution", []),
        suggested_change=payload.get("suggested_change", ""),
        use_when=payload.get("use_when", ""),
        do_not_use_when=payload.get("do_not_use_when", ""),
        evaluation_signal=payload.get("evaluation_signal", ""),
        confidence=payload.get("confidence", "low"),
        # Core enforces initial status
        status=ProposalStatus.PROPOSED.value,
        # ALWAYS false
        eligible_for_promotion_review=False,
    )

    # Persist
    proposal_store.save_proposal(proposal)

    return {
        "status": "created",
        "proposal_id": proposal.proposal_id,
        "errors": [],
    }


# --- Proposal Feedback ---

def record_proposal_feedback(
    proposal_store: ProposalStore,
    proposal_id: str,
    action: str,
    user_feedback: str = "",
) -> dict[str, Any]:
    """Record user feedback on a proposal.

    Actions:
    - accept: proposed → accepted_for_trial
    - reject: proposed → rejected
    - needs_evidence: proposed → needs_more_evidence
    - trial_helpful: accepted_for_trial → trial_completed_helpful
    - trial_not_helpful: accepted_for_trial → trial_completed_not_helpful

    Returns:
        {"status": "updated" | "error", "proposal_id": str, "new_status": str | None, "error": str | None}
    """
    proposal = proposal_store.get_proposal(proposal_id)
    if proposal is None:
        return {
            "status": "error",
            "proposal_id": proposal_id,
            "new_status": None,
            "error": f"Proposal not found: {proposal_id}",
        }

    # Map action to target status
    action_map = {
        "accept": ProposalStatus.ACCEPTED_FOR_TRIAL.value,
        "reject": ProposalStatus.REJECTED.value,
        "needs_evidence": ProposalStatus.NEEDS_MORE_EVIDENCE.value,
        "trial_helpful": ProposalStatus.TRIAL_COMPLETED_HELPFUL.value,
        "trial_not_helpful": ProposalStatus.TRIAL_COMPLETED_NOT_HELPFUL.value,
    }

    target_status = action_map.get(action)
    if target_status is None:
        return {
            "status": "error",
            "proposal_id": proposal_id,
            "new_status": None,
            "error": f"Unknown action: {action}. Valid: {list(action_map.keys())}",
        }

    # Attempt transition
    try:
        transition_proposal(proposal, target_status)
    except ValueError as e:
        return {
            "status": "error",
            "proposal_id": proposal_id,
            "new_status": None,
            "error": str(e),
        }

    # Record feedback
    if user_feedback:
        proposal.user_feedback = user_feedback

    # Persist
    proposal_store.save_proposal(proposal)

    return {
        "status": "updated",
        "proposal_id": proposal_id,
        "new_status": proposal.status,
        "error": None,
    }
