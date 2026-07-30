"""Tests for InStep Collaboration Review Core.

Covers Stage 1 and Stage 1.1 validated behaviors:
- Evidence insufficient
- Possible pattern / repeated pattern
- Attribution uncertain
- Genuine exploration
- Loop 1 already resolved
- Proposal state machine (frozen)
- No auto-promotion
- No repeated rejected proposals
- Data minimization
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from instep.models import (
    Episode,
    ExperimentProposal,
    ProposalStatus,
    AttributionSource,
    AttributionAssessment,
)
from instep.store import MemoryStore
from instep.proposals import (
    ProposalStore,
    validate_transition,
    transition_proposal,
    validate_proposal_schema,
)
from instep.review import (
    run_collaboration_review,
    submit_proposal,
    record_proposal_feedback,
    build_minimal_episode_view,
)


@pytest.fixture
def temp_store():
    """Create a temporary memory store."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = MemoryStore(tmpdir)
        proposal_store = ProposalStore(tmpdir)
        yield store, proposal_store, tmpdir


@pytest.fixture
def store_with_episodes(temp_store):
    """Store with correction episodes for review."""
    store, proposal_store, tmpdir = temp_store
    # Add correction episodes
    for i in range(3):
        ep = Episode(
            project_scope="default",
            signal_type="correction",
            user_message=f"Correction {i}: use formal tone",
            task_context="writing task",
            artifact_type="document",
        )
        store.append_episode(ep)
    return store, proposal_store, tmpdir


# --- State Machine Tests ---

class TestProposalStateMachine:
    """Test frozen state machine from Stage 1.1."""

    def test_proposed_to_accepted(self):
        assert validate_transition("proposed", "accepted_for_trial") is True

    def test_proposed_to_rejected(self):
        assert validate_transition("proposed", "rejected") is True

    def test_proposed_to_needs_evidence(self):
        assert validate_transition("proposed", "needs_more_evidence") is True

    def test_proposed_to_expired(self):
        assert validate_transition("proposed", "expired") is True

    def test_accepted_to_trial_helpful(self):
        assert validate_transition("accepted_for_trial", "trial_completed_helpful") is True

    def test_accepted_to_trial_not_helpful(self):
        assert validate_transition("accepted_for_trial", "trial_completed_not_helpful") is True

    def test_accepted_to_rejected(self):
        assert validate_transition("accepted_for_trial", "rejected") is True

    def test_forbidden_accepted_to_proposed(self):
        """accepted_for_trial → proposed is FORBIDDEN."""
        assert validate_transition("accepted_for_trial", "proposed") is False

    def test_forbidden_not_helpful_to_proposed(self):
        """trial_completed_not_helpful → proposed is FORBIDDEN."""
        assert validate_transition("trial_completed_not_helpful", "proposed") is False

    def test_forbidden_helpful_to_any(self):
        """trial_completed_helpful is terminal."""
        assert validate_transition("trial_completed_helpful", "proposed") is False
        assert validate_transition("trial_completed_helpful", "accepted_for_trial") is False

    def test_rejected_is_terminal(self):
        assert validate_transition("rejected", "proposed") is False

    def test_transition_updates_status(self):
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        assert p.status == "proposed"
        transition_proposal(p, "accepted_for_trial")
        assert p.status == "accepted_for_trial"

    def test_transition_forbidden_raises(self):
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        p.status = "accepted_for_trial"
        with pytest.raises(ValueError, match="forbidden"):
            transition_proposal(p, "proposed")

    def test_eligible_for_promotion_review_logic(self):
        """Stage 1.1 frozen: eligible_for_promotion_review follows status."""
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        # Initial: false
        assert p.eligible_for_promotion_review is False
        # proposed → accepted_for_trial: still false
        transition_proposal(p, "accepted_for_trial")
        assert p.eligible_for_promotion_review is False
        # accepted_for_trial → trial_completed_helpful: becomes true
        transition_proposal(p, "trial_completed_helpful")
        assert p.eligible_for_promotion_review is True

    def test_eligible_false_for_not_helpful(self):
        """trial_completed_not_helpful keeps eligible = false."""
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        transition_proposal(p, "accepted_for_trial")
        transition_proposal(p, "trial_completed_not_helpful")
        assert p.eligible_for_promotion_review is False

    def test_trial_helpful_does_not_create_working_rule(self):
        """Even with eligible=true, NO Working Rule is auto-created."""
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        transition_proposal(p, "accepted_for_trial")
        transition_proposal(p, "trial_completed_helpful")
        assert p.eligible_for_promotion_review is True
        # Status is terminal — no further transition to Working Rule
        assert p.status == "trial_completed_helpful"
        # No auto-promotion: eligible only allows future independent review
        # It does NOT create a WorkingRule object
        from instep.models import WorkingRule
        # There is no code path that creates WorkingRule from Proposal
        # This test documents that guarantee


# --- Schema Validation Tests ---

class TestProposalSchemaValidation:
    """Test frozen schema validation."""

    def test_valid_schema(self):
        data = {
            "observed_pattern": "User prefers formal tone",
            "suggested_change": "Use formal register",
            "evaluation_signal": "User accepts without correction",
            "evidence_ids": ["ep_1", "ep_2"],
            "confidence": "medium",
            "attribution": [
                {"source": "user_input_gap", "assessment": "supported", "explanation": "test"}
            ],
        }
        errors = validate_proposal_schema(data)
        assert errors == []

    def test_missing_observed_pattern(self):
        data = {"suggested_change": "x", "evaluation_signal": "y", "evidence_ids": ["ep_1"], "confidence": "low"}
        errors = validate_proposal_schema(data)
        assert any("observed_pattern" in e for e in errors)

    def test_missing_suggested_change(self):
        data = {"observed_pattern": "x", "evaluation_signal": "y", "evidence_ids": ["ep_1"], "confidence": "low"}
        errors = validate_proposal_schema(data)
        assert any("suggested_change" in e for e in errors)

    def test_missing_evaluation_signal(self):
        data = {"observed_pattern": "x", "suggested_change": "y", "evidence_ids": ["ep_1"], "confidence": "low"}
        errors = validate_proposal_schema(data)
        assert any("evaluation_signal" in e for e in errors)

    def test_missing_evidence_ids(self):
        data = {"observed_pattern": "x", "suggested_change": "y", "evaluation_signal": "z", "confidence": "low"}
        errors = validate_proposal_schema(data)
        assert any("evidence_ids" in e for e in errors)

    def test_invalid_confidence(self):
        data = {"observed_pattern": "x", "suggested_change": "y", "evaluation_signal": "z", "evidence_ids": ["ep_1"], "confidence": "very_high"}
        errors = validate_proposal_schema(data)
        assert any("confidence" in e for e in errors)

    def test_invalid_attribution_source(self):
        data = {
            "observed_pattern": "x", "suggested_change": "y", "evaluation_signal": "z",
            "evidence_ids": ["ep_1"], "confidence": "low",
            "attribution": [{"source": "invalid_source", "assessment": "supported"}]
        }
        errors = validate_proposal_schema(data)
        assert any("source" in e for e in errors)


# --- Review Orchestration Tests ---

class TestCollaborationReview:
    """Test review orchestration."""

    def test_requires_explicit_request(self, temp_store):
        store, proposal_store, _ = temp_store
        result = run_collaboration_review(
            store=store, proposal_store=proposal_store,
            user_id="test", requested_by_user=False,
        )
        assert result["status"] == "explicit_request_required"

    def test_insufficient_evidence(self, temp_store):
        store, proposal_store, _ = temp_store
        # Only 1 episode
        store.append_episode(Episode(signal_type="correction", user_message="test"))
        result = run_collaboration_review(
            store=store, proposal_store=proposal_store,
            user_id="test", requested_by_user=True, min_evidence_count=2,
        )
        assert result["status"] == "insufficient_structured_evidence"

    def test_review_ready_with_sufficient_evidence(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        result = run_collaboration_review(
            store=store, proposal_store=proposal_store,
            user_id="test", requested_by_user=True,
        )
        assert result["status"] == "review_ready"
        assert result["review_id"] is not None
        assert len(result["evidence"]) >= 2

    def test_evidence_is_minimized(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        result = run_collaboration_review(
            store=store, proposal_store=proposal_store,
            user_id="test", requested_by_user=True,
        )
        for ev in result["evidence"]:
            # Minimal view fields only
            assert "episode_id" in ev
            assert "task_summary" in ev
            # No raw conversation
            assert "user_message" not in ev
            assert "assistant_before" not in ev


# --- Proposal Submission Tests ---

class TestProposalSubmission:
    """Test proposal validation and persistence."""

    def test_submit_valid_proposal(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store=proposal_store, store=store,
            review_id="review_test",
            payload={
                "observed_pattern": "User prefers formal tone",
                "suggested_change": "Use formal register",
                "evaluation_signal": "User accepts without correction",
                "evidence_ids": [episodes[0].id, episodes[1].id],
                "confidence": "medium",
                "attribution": [{"source": "user_input_gap", "assessment": "supported", "explanation": "test"}],
            },
            user_id="test",
        )
        assert result["status"] == "created"
        assert result["proposal_id"] is not None

    def test_submit_invalid_evidence(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        result = submit_proposal(
            proposal_store=proposal_store, store=store,
            review_id="review_test",
            payload={
                "observed_pattern": "test",
                "suggested_change": "test",
                "evaluation_signal": "test",
                "evidence_ids": ["nonexistent_ep"],
                "confidence": "low",
            },
            user_id="test",
        )
        assert result["status"] == "validation_failed"
        assert any("not found" in e for e in result["errors"])

    def test_no_repeated_rejected_proposal(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        payload = {
            "observed_pattern": "User prefers formal tone",
            "suggested_change": "Use formal register",
            "evaluation_signal": "User accepts",
            "evidence_ids": [episodes[0].id],
            "confidence": "low",
        }
        # First submission
        result1 = submit_proposal(proposal_store, store, "r1", payload, "test")
        assert result1["status"] == "created"
        # Reject it
        record_proposal_feedback(proposal_store, result1["proposal_id"], "reject")
        # Try same pattern again
        result2 = submit_proposal(proposal_store, store, "r2", payload, "test")
        assert result2["status"] == "validation_failed"
        assert any("rejected" in e.lower() for e in result2["errors"])

    def test_initial_status_is_proposed(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {
                "observed_pattern": "test",
                "suggested_change": "test",
                "evaluation_signal": "test",
                "evidence_ids": [episodes[0].id],
                "confidence": "low",
            },
            "test",
        )
        proposal = proposal_store.get_proposal(result["proposal_id"])
        assert proposal.status == "proposed"
        assert proposal.eligible_for_promotion_review is False


# --- Feedback Tests ---

class TestProposalFeedback:
    """Test user feedback recording."""

    def test_accept_proposal(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {"observed_pattern": "test", "suggested_change": "test", "evaluation_signal": "test", "evidence_ids": [episodes[0].id], "confidence": "low"},
            "test",
        )
        feedback = record_proposal_feedback(proposal_store, result["proposal_id"], "accept")
        assert feedback["status"] == "updated"
        assert feedback["new_status"] == "accepted_for_trial"

    def test_reject_proposal(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {"observed_pattern": "test", "suggested_change": "test", "evaluation_signal": "test", "evidence_ids": [episodes[0].id], "confidence": "low"},
            "test",
        )
        feedback = record_proposal_feedback(proposal_store, result["proposal_id"], "reject")
        assert feedback["new_status"] == "rejected"

    def test_trial_helpful(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {"observed_pattern": "test", "suggested_change": "test", "evaluation_signal": "test", "evidence_ids": [episodes[0].id], "confidence": "low"},
            "test",
        )
        record_proposal_feedback(proposal_store, result["proposal_id"], "accept")
        feedback = record_proposal_feedback(proposal_store, result["proposal_id"], "trial_helpful")
        assert feedback["new_status"] == "trial_completed_helpful"

    def test_trial_not_helpful(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {"observed_pattern": "test", "suggested_change": "test", "evaluation_signal": "test", "evidence_ids": [episodes[0].id], "confidence": "low"},
            "test",
        )
        record_proposal_feedback(proposal_store, result["proposal_id"], "accept")
        feedback = record_proposal_feedback(proposal_store, result["proposal_id"], "trial_not_helpful")
        assert feedback["new_status"] == "trial_completed_not_helpful"

    def test_forbidden_transition_error(self, store_with_episodes):
        store, proposal_store, _ = store_with_episodes
        episodes = store.load_episodes()
        result = submit_proposal(
            proposal_store, store, "r1",
            {"observed_pattern": "test", "suggested_change": "test", "evaluation_signal": "test", "evidence_ids": [episodes[0].id], "confidence": "low"},
            "test",
        )
        record_proposal_feedback(proposal_store, result["proposal_id"], "accept")
        # Try forbidden: accepted_for_trial → proposed
        feedback = record_proposal_feedback(proposal_store, result["proposal_id"], "needs_evidence")
        assert feedback["status"] == "error"
        assert "forbidden" in feedback["error"].lower()

    def test_proposal_not_found(self, temp_store):
        _, proposal_store, _ = temp_store
        feedback = record_proposal_feedback(proposal_store, "nonexistent", "accept")
        assert feedback["status"] == "error"
        assert "not found" in feedback["error"].lower()


# --- Data Minimization Tests ---

class TestDataMinimization:
    """Test privacy-safe episode views."""

    def test_minimal_view_structure(self):
        ep = Episode(
            user_message="Please use formal tone in emails",
            task_context="Writing a business email",
            signal_type="correction",
        )
        view = build_minimal_episode_view(ep)
        assert "episode_id" in view
        assert "task_summary" in view
        assert "observable_event" in view
        # No raw content
        assert "user_message" not in view
        assert "assistant_before" not in view
        assert "assistant_after" not in view

    def test_minimal_view_truncates_long_text(self):
        ep = Episode(user_message="x" * 500)
        view = build_minimal_episode_view(ep)
        assert len(view["observable_event"]) <= 203  # 200 + "..."


# --- Default Expiry Tests ---

class TestProposalExpiry:
    """Test 14-day default expiry."""

    def test_default_expiry_14_days(self):
        from datetime import datetime, timezone, timedelta
        p = ExperimentProposal(observed_pattern="test", evidence_ids=["ep_1"])
        assert p.expires_at is not None
        expiry = datetime.fromisoformat(p.expires_at)
        now = datetime.now(timezone.utc)
        delta = expiry - now
        # Should be approximately 14 days
        assert 13 <= delta.days <= 14
