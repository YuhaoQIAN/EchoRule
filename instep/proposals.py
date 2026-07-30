"""Proposal state machine and persistence for InStep Collaboration Review.

Frozen state machine from Stage 1.1 validation:
  null → proposed
  proposed → accepted_for_trial | needs_more_evidence | rejected | expired
  accepted_for_trial → trial_completed_helpful | trial_completed_not_helpful | rejected | expired

Forbidden transitions:
  accepted_for_trial → proposed
  trial_completed_not_helpful → proposed
  trial_completed_helpful → Working Rule (no auto-promotion)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from instep.models import (
    ExperimentProposal,
    ProposalStatus,
    _now_iso,
)

# --- State Machine ---

_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    ProposalStatus.PROPOSED.value: {
        ProposalStatus.ACCEPTED_FOR_TRIAL.value,
        ProposalStatus.NEEDS_MORE_EVIDENCE.value,
        ProposalStatus.REJECTED.value,
        ProposalStatus.EXPIRED.value,
    },
    ProposalStatus.ACCEPTED_FOR_TRIAL.value: {
        ProposalStatus.TRIAL_COMPLETED_HELPFUL.value,
        ProposalStatus.TRIAL_COMPLETED_NOT_HELPFUL.value,
        ProposalStatus.REJECTED.value,
        ProposalStatus.EXPIRED.value,
    },
    # Terminal states — no transitions out
    ProposalStatus.NEEDS_MORE_EVIDENCE.value: set(),
    ProposalStatus.TRIAL_COMPLETED_HELPFUL.value: set(),
    ProposalStatus.TRIAL_COMPLETED_NOT_HELPFUL.value: set(),
    ProposalStatus.REJECTED.value: set(),
    ProposalStatus.EXPIRED.value: set(),
}


def validate_transition(current: str, target: str) -> bool:
    """Check if a state transition is allowed."""
    allowed = _ALLOWED_TRANSITIONS.get(current, set())
    return target in allowed


def transition_proposal(proposal: ExperimentProposal, new_status: str) -> ExperimentProposal:
    """Attempt to transition a proposal to a new status.

    Raises ValueError if transition is not allowed.
    """
    if not validate_transition(proposal.status, new_status):
        raise ValueError(
            f"Transition {proposal.status} → {new_status} is forbidden. "
            f"Allowed: {_ALLOWED_TRANSITIONS.get(proposal.status, set())}"
        )
    proposal.status = new_status
    proposal.updated_at = _now_iso()
    # eligible_for_promotion_review logic (Stage 1.1 frozen):
    # - Only becomes true when status = trial_completed_helpful
    # - Even when true, does NOT auto-create Working Rule
    # - Only allows entry into independent Promotion Review
    if new_status == ProposalStatus.TRIAL_COMPLETED_HELPFUL.value:
        proposal.eligible_for_promotion_review = True
    else:
        proposal.eligible_for_promotion_review = False
    return proposal


# --- Validation ---

def validate_proposal_schema(data: dict[str, Any]) -> list[str]:
    """Validate proposal payload against frozen schema.

    Returns list of validation errors (empty = valid).
    """
    errors = []

    # Required fields
    if not data.get("observed_pattern", "").strip():
        errors.append("observed_pattern is required")
    if not data.get("suggested_change", "").strip():
        errors.append("suggested_change is required (exactly one)")
    if not data.get("evaluation_signal", "").strip():
        errors.append("evaluation_signal is required and must be observable")
    if not data.get("evidence_ids"):
        errors.append("evidence_ids is required (at least one)")

    # Confidence must be valid
    confidence = data.get("confidence", "")
    if confidence not in ("low", "medium", "high"):
        errors.append(f"confidence must be low|medium|high, got: {confidence}")

    # Attribution structure
    attribution = data.get("attribution", [])
    if not isinstance(attribution, list):
        errors.append("attribution must be a list")
    else:
        valid_sources = {
            "user_input_gap", "agent_execution_failure",
            "platform_limitation", "genuine_exploration"
        }
        valid_assessments = {
            "supported", "uncertain", "not_supported", "not_applicable"
        }
        for i, attr in enumerate(attribution):
            if not isinstance(attr, dict):
                errors.append(f"attribution[{i}] must be a dict")
                continue
            if attr.get("source") not in valid_sources:
                errors.append(f"attribution[{i}].source invalid: {attr.get('source')}")
            if attr.get("assessment") not in valid_assessments:
                errors.append(f"attribution[{i}].assessment invalid: {attr.get('assessment')}")

    return errors


# --- Persistence ---

class ProposalStore:
    """Manages proposal persistence in the memory store."""

    def __init__(self, base_dir: str | Path):
        self.base_dir = Path(base_dir)
        self.proposals_file = self.base_dir / "proposals.json"
        self.reviews_file = self.base_dir / "reviews.json"

    def _load_proposals(self) -> list[dict[str, Any]]:
        if not self.proposals_file.exists():
            return []
        return json.loads(self.proposals_file.read_text(encoding="utf-8"))

    def _save_proposals(self, proposals: list[dict[str, Any]]) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.proposals_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(proposals, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.proposals_file)

    def save_proposal(self, proposal: ExperimentProposal) -> None:
        """Save or update a proposal."""
        proposals = self._load_proposals()
        # Update existing or append
        found = False
        for i, p in enumerate(proposals):
            if p.get("proposal_id") == proposal.proposal_id:
                proposals[i] = proposal.to_dict()
                found = True
                break
        if not found:
            proposals.append(proposal.to_dict())
        self._save_proposals(proposals)

    def get_proposal(self, proposal_id: str) -> ExperimentProposal | None:
        """Retrieve a proposal by ID."""
        for p in self._load_proposals():
            if p.get("proposal_id") == proposal_id:
                return ExperimentProposal.from_dict(p)
        return None

    def list_proposals(self, scope: str = "", status: str = "") -> list[ExperimentProposal]:
        """List proposals with optional filters."""
        results = []
        for p in self._load_proposals():
            if scope and p.get("scope", "") != scope:
                continue
            if status and p.get("status", "") != status:
                continue
            results.append(ExperimentProposal.from_dict(p))
        return results

    def find_rejected_pattern(self, observed_pattern: str, scope: str = "") -> bool:
        """Check if a similar pattern was already rejected."""
        pattern_lower = observed_pattern.strip().lower()
        for p in self._load_proposals():
            if p.get("status") == ProposalStatus.REJECTED.value:
                if p.get("observed_pattern", "").strip().lower() == pattern_lower:
                    return True
        return False

    def expire_stale_proposals(self) -> int:
        """Expire proposals past their expiry date. Returns count expired."""
        proposals = self._load_proposals()
        now = datetime.now(timezone.utc)
        expired_count = 0
        for p in proposals:
            if p.get("status") in (
                ProposalStatus.PROPOSED.value,
                ProposalStatus.ACCEPTED_FOR_TRIAL.value,
            ):
                expires_at = p.get("expires_at")
                if expires_at:
                    try:
                        expiry = datetime.fromisoformat(expires_at)
                        if expiry < now:
                            p["status"] = ProposalStatus.EXPIRED.value
                            p["updated_at"] = _now_iso()
                            expired_count += 1
                    except (ValueError, TypeError):
                        pass
        if expired_count > 0:
            self._save_proposals(proposals)
        return expired_count
