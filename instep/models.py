"""Data models for InStep memory lifecycle."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex[:12]
    return f"{prefix}{uid}" if prefix else uid


def content_hash(*parts: str) -> str:
    """Create a normalized content fingerprint."""
    normalized = " ".join(p.strip().lower() for p in parts if p)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


# --- Enums ---

class ArtifactType(str, Enum):
    DOCUMENT = "document"
    CODE = "code"
    EMAIL = "email"
    SLIDES = "slides"
    ANALYSIS = "analysis"
    OTHER = "other"


class SignalType(str, Enum):
    CORRECTION = "correction"
    CONFIRMATION = "confirmation"
    REJECTION = "rejection"
    SUCCESS = "success"
    FAILURE = "failure"


class EpisodeSource(str, Enum):
    EXPLICIT = "explicit"
    HOOK = "hook"
    SESSION_REVIEW = "session-review"
    IMPORT = "import"


class EpisodeOutcome(str, Enum):
    UNKNOWN = "unknown"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    PARTIALLY_ACCEPTED = "partially_accepted"


class CandidateStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MERGED = "merged"
    CONFLICTED = "conflicted"
    EXPIRED = "expired"


class RuleStatus(str, Enum):
    ACTIVE = "active"
    DISABLED = "disabled"
    SUPERSEDED = "superseded"
    EXPIRED = "expired"
    CONFLICTED = "conflicted"


class SkillCandidateStatus(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    GENERATED = "generated"
    REJECTED = "rejected"


class Privacy(str, Enum):
    PROJECT = "project"
    GLOBAL = "global"
    SENSITIVE = "sensitive"


class FeedbackOutcome(str, Enum):
    HELPFUL = "helpful"
    NOT_HELPFUL = "not_helpful"
    WRONG_SCOPE = "wrong_scope"
    OUTDATED = "outdated"
    CONFLICTING = "conflicting"


class ProposalStatus(str, Enum):
    """Frozen state machine for ExperimentProposal."""
    PROPOSED = "proposed"
    ACCEPTED_FOR_TRIAL = "accepted_for_trial"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"
    TRIAL_COMPLETED_HELPFUL = "trial_completed_helpful"
    TRIAL_COMPLETED_NOT_HELPFUL = "trial_completed_not_helpful"
    REJECTED = "rejected"
    EXPIRED = "expired"


class AttributionSource(str, Enum):
    """Attribution categories for collaboration review."""
    USER_INPUT_GAP = "user_input_gap"
    AGENT_EXECUTION_FAILURE = "agent_execution_failure"
    PLATFORM_LIMITATION = "platform_limitation"
    GENUINE_EXPLORATION = "genuine_exploration"


class AttributionAssessment(str, Enum):
    SUPPORTED = "supported"
    UNCERTAIN = "uncertain"
    NOT_SUPPORTED = "not_supported"
    NOT_APPLICABLE = "not_applicable"


class ProposalConfidence(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# --- Models ---

@dataclass
class Episode:
    id: str = ""
    timestamp: str = ""
    project_scope: str = "project"
    session_id: str = ""
    task_context: str = ""
    artifact_type: str = ArtifactType.OTHER.value
    source: str = EpisodeSource.EXPLICIT.value
    signal_type: str = SignalType.CORRECTION.value
    user_message: str = ""
    assistant_before: str = ""
    assistant_after: str = ""
    outcome: str = EpisodeOutcome.UNKNOWN.value
    tags: list[str] = field(default_factory=list)
    privacy: str = Privacy.PROJECT.value
    content_hash: str = ""
    schema_version: int = 1

    def __post_init__(self):
        if not self.id:
            self.id = _new_id("ep_")
        if not self.timestamp:
            self.timestamp = _now_iso()
        if not self.content_hash:
            self.content_hash = content_hash(
                self.task_context, self.user_message, self.assistant_before
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Episode:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class CandidateLearning:
    id: str = ""
    created_at: str = ""
    updated_at: str = ""
    scope: str = "project"
    task_pattern: str = ""
    trigger_condition: str = ""
    proposed_learning: str = ""
    action_instruction: str = ""
    exceptions: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    support_count: int = 1
    contradiction_ids: list[str] = field(default_factory=list)
    confidence: float = 0.0
    status: str = CandidateStatus.PENDING.value
    provenance: str = "local"
    content_hash: str = ""
    schema_version: int = 1

    def __post_init__(self):
        if not self.id:
            self.id = _new_id("cand_")
        now = _now_iso()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now
        if not self.content_hash:
            self.content_hash = content_hash(
                self.task_pattern, self.proposed_learning
            )
        self.confidence = max(0.0, min(1.0, self.confidence))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CandidateLearning:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class WorkingRule:
    id: str = ""
    name: str = ""
    description: str = ""
    scope: str = "project"
    task_pattern: str = ""
    trigger_condition: str = ""
    instruction: str = ""
    exceptions: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    source_candidate_ids: list[str] = field(default_factory=list)
    confidence: float = 0.0
    status: str = RuleStatus.ACTIVE.value
    created_at: str = ""
    updated_at: str = ""
    last_used_at: Optional[str] = None
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    version: int = 1
    provenance: str = "local"
    schema_version: int = 1

    def __post_init__(self):
        if not self.id:
            self.id = _new_id("rule_")
        now = _now_iso()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now
        self.confidence = max(0.0, min(1.0, self.confidence))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkingRule:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class SkillCandidate:
    id: str = ""
    name: str = ""
    description: str = ""
    trigger_description: str = ""
    workflow_steps: list[str] = field(default_factory=list)
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    guardrails: list[str] = field(default_factory=list)
    evidence_session_ids: list[str] = field(default_factory=list)
    confidence: float = 0.0
    status: str = SkillCandidateStatus.PROPOSED.value
    created_at: str = ""
    updated_at: str = ""
    schema_version: int = 1

    def __post_init__(self):
        if not self.id:
            self.id = _new_id("skillcand_")
        now = _now_iso()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now
        self.confidence = max(0.0, min(1.0, self.confidence))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SkillCandidate:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class Conflict:
    id: str = ""
    created_at: str = ""
    candidate_ids: list[str] = field(default_factory=list)
    rule_ids: list[str] = field(default_factory=list)
    description: str = ""
    resolution: str = ""
    status: str = "open"
    schema_version: int = 1

    def __post_init__(self):
        if not self.id:
            self.id = _new_id("conflict_")
        if not self.created_at:
            self.created_at = _now_iso()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Conflict:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class Attribution:
    """Single attribution entry for a proposal."""
    source: str = AttributionSource.GENUINE_EXPLORATION.value
    assessment: str = AttributionAssessment.UNCERTAIN.value
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Attribution:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class ExperimentProposal:
    """Frozen schema from Stage 1.1 validation."""
    proposal_id: str = ""
    review_id: str = ""
    parent_proposal_id: Optional[str] = None
    observed_pattern: str = ""
    evidence_ids: list[str] = field(default_factory=list)
    attribution: list[dict[str, str]] = field(default_factory=list)
    suggested_change: str = ""
    use_when: str = ""
    do_not_use_when: str = ""
    evaluation_signal: str = ""
    confidence: str = ProposalConfidence.LOW.value
    status: str = ProposalStatus.PROPOSED.value
    eligible_for_promotion_review: bool = False
    user_feedback: str = ""
    created_at: str = ""
    updated_at: str = ""
    expires_at: Optional[str] = None
    schema_version: int = 1

    def __post_init__(self):
        if not self.proposal_id:
            self.proposal_id = _new_id("prop_")
        now = _now_iso()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now
        # Default expiry: 14 days
        if not self.expires_at:
            from datetime import timedelta
            expiry = datetime.now(timezone.utc) + timedelta(days=14)
            self.expires_at = expiry.isoformat()
        # Initial value always false — only becomes true via transition_proposal()
        # when status reaches trial_completed_helpful
        self.eligible_for_promotion_review = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExperimentProposal:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class CollaborationReview:
    """Review record linking evidence to proposals."""
    review_id: str = ""
    created_at: str = ""
    scope: str = "default"
    requested_by_user: bool = False
    evidence_episode_ids: list[str] = field(default_factory=list)
    proposal_ids: list[str] = field(default_factory=list)
    status: str = "completed"
    schema_version: int = 1

    def __post_init__(self):
        if not self.review_id:
            self.review_id = _new_id("review_")
        if not self.created_at:
            self.created_at = _now_iso()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CollaborationReview:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in known})


# --- Helpers ---

def is_chinese_text(text: str) -> bool:
    """Detect whether text is primarily Chinese."""
    if not text:
        return True
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    return cjk_chars >= max(6, len(text) // 10)


_SENSITIVE_PATTERNS = [
    re.compile(r"(?:api[_-]?key|password|secret|token)\s*[:=]\s*\S+", re.IGNORECASE),
    re.compile(r"[A-Za-z0-9+/]{40,}={0,2}"),  # Base64-like long strings
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # OpenAI-style keys
]


def redact_sensitive(text: str) -> str:
    """Redact likely secrets from text."""
    result = text
    for pattern in _SENSITIVE_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result
