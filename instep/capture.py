"""Capture module — detect correction signals and create episodes."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .models import (
    ArtifactType,
    CandidateLearning,
    CandidateStatus,
    Episode,
    EpisodeOutcome,
    EpisodeSource,
    Privacy,
    SignalType,
    content_hash,
    is_chinese_text,
    redact_sensitive,
)
from .store import MemoryStore


# --- Signal detection ---

_HIGH_CONFIDENCE_PATTERNS_CN = [
    "记住这个", "下次这样做", "不要再犯", "终于对了", "保存为规则",
    "记住：", "以后都", "每次都要",
]
_HIGH_CONFIDENCE_PATTERNS_EN = [
    "remember this", "next time", "don't make this mistake again",
    "this is finally right", "save this as a rule", "always do",
    "from now on",
]

_MEDIUM_CONFIDENCE_PATTERNS_CN = [
    "不对", "不是这样", "太虚", "太ai", "太 AI", "痛点不痛", "重写",
    "不要这样", "改一下", "这个不行", "重新写", "不要用",
    "空泛", "模板", "不像人话",
]
_MEDIUM_CONFIDENCE_PATTERNS_EN = [
    "no, use", "that is not what i meant", "rewrite", "too vague",
    "too ai", "too generic", "not specific", "wrong", "don't use",
    "template", "robotic",
]

_CONFIRMATION_PATTERNS_CN = [
    "这就对了", "就是这样", "保持这个", "用这个格式", "完美",
    "可以了", "就这样",
]
_CONFIRMATION_PATTERNS_EN = [
    "this is exactly right", "keep this style", "use this format",
    "perfect", "this works", "looks good",
]

_LOW_VALUE_PATTERNS_CN = [
    "没关系", "算了", "无所谓", "随便", "好的",
]
_LOW_VALUE_PATTERNS_EN = [
    "never mind", "doesn't matter", "whatever", "okay", "fine",
]


def detect_signal_type(
    user_message: str,
    assistant_before: str = "",
    assistant_after: str = "",
) -> tuple[SignalType, float]:
    """Detect signal type and confidence from user message.

    Returns (signal_type, confidence) where confidence is 0.0-1.0.
    """
    msg = user_message.strip().lower()
    if not msg:
        return SignalType.CORRECTION, 0.0

    # Check low-value first
    for pattern in _LOW_VALUE_PATTERNS_CN + _LOW_VALUE_PATTERNS_EN:
        if pattern.lower() in msg:
            return SignalType.CORRECTION, 0.05

    # Check high-confidence explicit signals
    for pattern in _HIGH_CONFIDENCE_PATTERNS_CN + _HIGH_CONFIDENCE_PATTERNS_EN:
        if pattern.lower() in msg:
            return SignalType.CORRECTION, 0.95

    # Check confirmation signals
    for pattern in _CONFIRMATION_PATTERNS_CN + _CONFIRMATION_PATTERNS_EN:
        if pattern.lower() in msg:
            return SignalType.CONFIRMATION, 0.85

    # Check medium-confidence corrections
    for pattern in _MEDIUM_CONFIDENCE_PATTERNS_CN + _MEDIUM_CONFIDENCE_PATTERNS_EN:
        if pattern.lower() in msg:
            return SignalType.CORRECTION, 0.65

    # Default: low-confidence correction if there's a before/after
    if assistant_before and assistant_after:
        return SignalType.CORRECTION, 0.30

    return SignalType.CORRECTION, 0.15


def is_worth_capturing(signal_type: SignalType, confidence: float) -> bool:
    """Decide if this signal is worth creating an episode for."""
    if confidence < 0.10:
        return False
    return True


# --- Episode creation ---

def create_episode(
    user_message: str,
    assistant_before: str = "",
    assistant_after: str = "",
    task_context: str = "",
    session_id: str = "",
    source: str = EpisodeSource.EXPLICIT.value,
    project_scope: str = "project",
    artifact_type: str = ArtifactType.OTHER.value,
) -> Episode | None:
    """Create an episode from a correction signal.

    Returns None if the signal is not worth capturing.
    """
    signal_type, confidence = detect_signal_type(
        user_message, assistant_before, assistant_after
    )

    if not is_worth_capturing(signal_type, confidence):
        return None

    # Determine outcome
    outcome = EpisodeOutcome.UNKNOWN.value
    if assistant_after:
        outcome = EpisodeOutcome.ACCEPTED.value
    elif signal_type == SignalType.CONFIRMATION:
        outcome = EpisodeOutcome.ACCEPTED.value
    elif confidence >= 0.65:
        outcome = EpisodeOutcome.REJECTED.value

    # Redact sensitive data
    safe_message = redact_sensitive(user_message)
    safe_before = redact_sensitive(assistant_before) if assistant_before else ""
    safe_after = redact_sensitive(assistant_after) if assistant_after else ""

    return Episode(
        project_scope=project_scope,
        session_id=session_id,
        task_context=task_context.strip() or "General",
        artifact_type=artifact_type,
        source=source,
        signal_type=signal_type.value,
        user_message=safe_message,
        assistant_before=safe_before,
        assistant_after=safe_after,
        outcome=outcome,
    )


# --- Capture command ---

@dataclass
class CaptureResult:
    episode: Episode | None
    candidates: list[CandidateLearning]
    dry_run: bool
    duplicates_skipped: int
    session_cap_reached: bool
    message: str


def run_capture(
    store: MemoryStore,
    user_message: str,
    assistant_before: str = "",
    assistant_after: str = "",
    task_context: str = "",
    session_id: str = "",
    source: str = EpisodeSource.EXPLICIT.value,
    project_scope: str = "project",
    dry_run: bool = False,
    max_candidates_per_session: int = 3,
) -> CaptureResult:
    """Execute the capture workflow.

    1. Detect signal
    2. Create episode
    3. Extract candidate learnings
    4. Deduplicate against existing
    5. Return result (without persisting if dry_run)
    """
    from .extraction import extract_candidates

    # Step 1-2: Create episode
    episode = create_episode(
        user_message=user_message,
        assistant_before=assistant_before,
        assistant_after=assistant_after,
        task_context=task_context,
        session_id=session_id,
        source=source,
        project_scope=project_scope,
    )

    if episode is None:
        return CaptureResult(
            episode=None,
            candidates=[],
            dry_run=dry_run,
            duplicates_skipped=0,
            session_cap_reached=False,
            message="Signal too weak to capture — no meaningful correction detected.",
        )

    # Step 3: Extract candidates
    candidates = extract_candidates(episode)

    # Step 4: Deduplicate
    existing_candidates = store.load_candidates()
    existing_rules = store.load_rules()
    duplicates_skipped = 0

    deduped: list[CandidateLearning] = []
    for cand in candidates:
        # Check against existing candidates
        is_dup = False
        for existing in existing_candidates:
            if (
                existing.status in (CandidateStatus.PENDING.value, CandidateStatus.APPROVED.value)
                and existing.content_hash == cand.content_hash
            ):
                # Attach evidence instead of creating duplicate
                if episode.id not in existing.evidence_ids:
                    existing.evidence_ids.append(episode.id)
                    existing.support_count += 1
                duplicates_skipped += 1
                is_dup = True
                break

        # Check against existing rules
        if not is_dup:
            for rule in existing_rules:
                if (
                    rule.status == "active"
                    and rule.instruction.strip().lower() == cand.action_instruction.strip().lower()
                ):
                    duplicates_skipped += 1
                    is_dup = True
                    break

        if not is_dup:
            deduped.append(cand)

    # Session cap check (for auto captures)
    session_cap_reached = False
    if source == EpisodeSource.HOOK.value:
        session_candidates = [
            c for c in existing_candidates
            if c.evidence_ids and any(
                eid for eid in c.evidence_ids
                if any(ep.session_id == session_id for ep in store.load_episodes() if ep.id == eid)
            )
        ]
        if len(session_candidates) + len(deduped) > max_candidates_per_session:
            deduped = deduped[:max(0, max_candidates_per_session - len(session_candidates))]
            session_cap_reached = True

    # Step 5: Persist if not dry run
    if not dry_run:
        store.append_episode(episode)
        for cand in deduped:
            store.add_candidate(cand)
        # Also update deduplicated existing candidates
        for existing in existing_candidates:
            if episode.id in existing.evidence_ids:
                store.update_candidate(existing.id, {
                    "evidence_ids": existing.evidence_ids,
                    "support_count": existing.support_count,
                })

    parts = []
    if episode:
        parts.append(f"Episode {episode.id} created (signal={episode.signal_type}, confidence={detect_signal_type(user_message, assistant_before, assistant_after)[1]:.2f})")
    if deduped:
        parts.append(f"{len(deduped)} new candidate(s) extracted")
    if duplicates_skipped:
        parts.append(f"{duplicates_skipped} duplicate(s) skipped (evidence attached)")
    if session_cap_reached:
        parts.append("Session cap reached — excess candidates dropped")
    if dry_run:
        parts.append("(dry-run: nothing persisted)")

    return CaptureResult(
        episode=episode,
        candidates=deduped,
        dry_run=dry_run,
        duplicates_skipped=duplicates_skipped,
        session_cap_reached=session_cap_reached,
        message="; ".join(parts) if parts else "Nothing to capture.",
    )
