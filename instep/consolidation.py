"""Consolidation module — merge evidence, promote candidates, manage lifecycle."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .models import (
    CandidateLearning,
    CandidateStatus,
    Conflict,
    RuleStatus,
    SkillCandidate,
    WorkingRule,
    content_hash,
)
from .store import MemoryStore


@dataclass
class ConsolidationResult:
    promoted: list[WorkingRule]
    merged: list[tuple[str, str]]  # (merged_id, into_id)
    conflicts_created: list[Conflict]
    skill_proposals: list[SkillCandidate]
    dry_run: bool
    message: str


def _compute_confidence(candidate: CandidateLearning) -> float:
    """Compute confidence using transparent, evidence-based formula.

    Principles:
    - support_count is derived from unique evidence_ids (not externally set)
    - implicit correction: lower base
    - explicit remember/confirmation: higher base
    - each independent supporting episode: +0.12
    - contradiction: -0.20 each
    - staleness: -0.10 if old without reuse
    """
    # Derive effective support from unique evidence IDs
    effective_support = max(1, len(set(candidate.evidence_ids)))

    # Base score depends on signal strength
    base = 0.30  # implicit correction (default)
    if candidate.confidence >= 0.80:
        base = 0.55  # explicit confirmation or remember signal
    elif candidate.confidence >= 0.50:
        base = 0.40  # medium-confidence correction

    # Each independent supporting episode: +0.12, capped at 0.48
    support_bonus = min(0.48, max(0, effective_support - 1) * 0.12)

    # Contradictions: -0.20 each
    contradiction_penalty = len(candidate.contradiction_ids) * 0.20

    # Staleness: -0.10 if old without reuse
    stale_penalty = 0.0
    try:
        updated = datetime.fromisoformat(candidate.updated_at)
        age_days = (datetime.now(timezone.utc) - updated).total_seconds() / 86400
        if age_days > 90 and effective_support <= 1:
            stale_penalty = 0.10
    except (ValueError, TypeError):
        pass

    raw = base + support_bonus - contradiction_penalty - stale_penalty
    return max(0.0, min(1.0, raw))


# Direction word pairs that indicate opposition
_DIRECTION_PAIRS_CN = [
    ("必须", "不要"), ("必须", "不先"), ("总是", "从不"), ("总是", "不要"),
    ("应该", "不应该"), ("先", "不先"), ("先", "不要先"),
    ("保留", "删除"), ("使用", "避免"), ("要", "不要"),
    ("先从", "不要先"), ("要先", "不要先"),
]
_DIRECTION_PAIRS_EN = [
    ("must", "must not"), ("always", "never"), ("use", "avoid"),
    ("include", "exclude"), ("start with", "don't start"),
    ("should", "should not"), ("do", "don't"),
]


def _has_opposite_direction(text_a: str, text_b: str) -> bool:
    """Check if two texts express opposite action directions."""
    a_lower = text_a.lower()
    b_lower = text_b.lower()

    for pos, neg in _DIRECTION_PAIRS_CN:
        if (pos in a_lower and neg in b_lower) or (neg in a_lower and pos in b_lower):
            return True

    for pos, neg in _DIRECTION_PAIRS_EN:
        if (pos in a_lower and neg in b_lower) or (neg in a_lower and pos in b_lower):
            return True

    return False


def _shares_topic(text_a: str, text_b: str) -> bool:
    """Check if two texts discuss the same topic/behavior.

    Uses character bigram overlap for CJK and word overlap for Latin.
    Requires meaningful shared content, not just function words.
    """
    from .retrieval import _tokenize
    tokens_a = _tokenize(text_a)
    tokens_b = _tokenize(text_b)
    if not tokens_a or not tokens_b:
        return False
    shared = tokens_a & tokens_b
    # Need at least 2 shared meaningful tokens to establish same-topic
    return len(shared) >= 2


def _detect_contradictions(
    candidates: list[CandidateLearning],
) -> list[tuple[CandidateLearning, CandidateLearning, str]]:
    """Detect contradictory candidates.

    A true contradiction requires ALL of:
    1. Same or compatible scope
    2. Same task pattern (pointing to same task type)
    3. Same topic/behavior being discussed
    4. Opposite action direction

    Returns list of (candidate_a, candidate_b, reason).
    """
    contradictions: list[tuple[CandidateLearning, CandidateLearning, str]] = []
    for i, a in enumerate(candidates):
        for b in candidates[i + 1:]:
            if (
                a.id == b.id
                or a.status != CandidateStatus.PENDING.value
                or b.status != CandidateStatus.PENDING.value
            ):
                continue

            # Criterion 1: scope compatible
            if a.scope != b.scope:
                continue

            # Criterion 2: same task pattern
            if not a.task_pattern or a.task_pattern.lower() != b.task_pattern.lower():
                continue

            # Criterion 3: same topic/behavior
            if not _shares_topic(a.proposed_learning, b.proposed_learning):
                continue

            # Criterion 4: opposite action direction
            if _has_opposite_direction(a.proposed_learning, b.proposed_learning):
                contradictions.append((
                    a, b,
                    f"Same task pattern '{a.task_pattern}' with opposite action direction"
                ))
            # If topic overlaps but direction is unclear, do NOT flag.
            # Return possible_conflict only if we have strong topic overlap
            # but cannot determine direction — for now, we stay conservative.

    return contradictions


def run_consolidation(
    store: MemoryStore,
    promotion_threshold: float = 0.75,
    min_support: int = 2,
    allow_headless_promotion: bool = False,
    dry_run: bool = False,
) -> ConsolidationResult:
    """Consolidate candidates: merge duplicates, detect contradictions, promote eligible.

    Promotion criteria (Brief §15.3):
    - Explicit user approval (handled by review command)
    - confidence >= threshold AND support_count >= min_support
    - Successful recalled application (tracked elsewhere)
    """
    candidates = store.load_candidates()
    pending = [c for c in candidates if c.status == CandidateStatus.PENDING.value]

    if not pending:
        return ConsolidationResult(
            promoted=[],
            merged=[],
            conflicts_created=[],
            skill_proposals=[],
            dry_run=dry_run,
            message="No pending candidates to consolidate.",
        )

    promoted: list[WorkingRule] = []
    merged: list[tuple[str, str]] = []
    conflicts_created: list[Conflict] = []

    # Step 1: Sync support_count from evidence_ids and update confidence
    for cand in pending:
        # support_count is ALWAYS derived from unique evidence IDs
        cand.support_count = max(1, len(set(cand.evidence_ids)))
        cand.confidence = _compute_confidence(cand)

    # Step 2: Merge near-duplicate candidates
    for i, a in enumerate(pending):
        for b in pending[i + 1:]:
            if (
                a.id != b.id
                and a.content_hash == b.content_hash
                and a.status == CandidateStatus.PENDING.value
                and b.status == CandidateStatus.PENDING.value
            ):
                # Merge b into a: combine evidence
                a.evidence_ids = list(set(a.evidence_ids + b.evidence_ids))
                # support_count derived from unique evidence
                a.support_count = len(set(a.evidence_ids))
                a.confidence = _compute_confidence(a)
                b.status = CandidateStatus.MERGED.value
                merged.append((b.id, a.id))

    # Step 3: Detect contradictions
    contradictions = _detect_contradictions(pending)
    for a, b, reason in contradictions:
        if a.status == CandidateStatus.PENDING.value and b.status == CandidateStatus.PENDING.value:
            conflict = Conflict(
                candidate_ids=[a.id, b.id],
                description=reason,
            )
            conflicts_created.append(conflict)
            a.status = CandidateStatus.CONFLICTED.value
            b.status = CandidateStatus.CONFLICTED.value
            a.contradiction_ids.append(b.id)
            b.contradiction_ids.append(a.id)

    # Step 4: Promote eligible candidates
    for cand in pending:
        if cand.status != CandidateStatus.PENDING.value:
            continue

        # Check promotion eligibility
        eligible = False
        if cand.confidence >= promotion_threshold and cand.support_count >= min_support:
            eligible = True
        if allow_headless_promotion and cand.confidence >= 0.90:
            eligible = True

        if eligible:
            rule = WorkingRule(
                name=cand.proposed_learning[:60] if len(cand.proposed_learning) > 60 else cand.proposed_learning,
                description=cand.proposed_learning,
                scope=cand.scope,
                task_pattern=cand.task_pattern,
                trigger_condition=cand.trigger_condition,
                instruction=cand.action_instruction,
                exceptions=cand.exceptions,
                evidence_ids=cand.evidence_ids,
                source_candidate_ids=[cand.id],
                confidence=cand.confidence,
                status=RuleStatus.ACTIVE.value,
                provenance=cand.provenance,
            )
            promoted.append(rule)
            cand.status = CandidateStatus.APPROVED.value

    # Step 5: Save changes
    if not dry_run:
        # Save all updated candidates
        store.save_candidates(candidates)

        # Save promoted rules
        for rule in promoted:
            store.add_rule(rule)

        # Save conflicts
        for conflict in conflicts_created:
            store.add_conflict(conflict)

    # Build message
    parts = []
    if promoted:
        parts.append(f"{len(promoted)} candidate(s) promoted to working rules")
    if merged:
        parts.append(f"{len(merged)} candidate(s) merged")
    if conflicts_created:
        parts.append(f"{len(conflicts_created)} conflict(s) detected")
    if not parts:
        parts.append("No promotions, merges, or conflicts")
    if dry_run:
        parts.append("(dry-run)")

    return ConsolidationResult(
        promoted=promoted,
        merged=merged,
        conflicts_created=conflicts_created,
        skill_proposals=[],
        dry_run=dry_run,
        message="; ".join(parts),
    )
