"""Retrieval module — scored recall of relevant rules and candidates.

Scoring principles (post-repair):
1. Confidence adjusts existing relevance, never creates it.
2. A rule must hit at least one real relevance signal to enter ranking.
3. If base relevance == 0, the rule is excluded regardless of confidence.
4. Chinese text uses character n-gram tokenization, not whitespace split.
5. Recall alone does NOT update usage_count.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .models import CandidateStatus, RuleStatus, WorkingRule
from .store import MemoryStore


@dataclass
class RecallItem:
    rule: WorkingRule
    score: float
    reasons: list[str]
    normalized_score: float = 0.0
    scope: str = ""
    exception_triggered: str = ""
    injected: bool = False


@dataclass
class RecallResult:
    items: list[RecallItem]
    query: str
    project_scope: str
    total_active_rules: int
    message: str

    def to_prompt_block(self) -> str:
        """Generate a prompt-ready context block."""
        if not self.items:
            return ""
        lines = ["[InStep: relevant past learnings]"]
        for i, item in enumerate(self.items, 1):
            lines.append(f"{i}. {item.rule.instruction}")
            lines.append(f"   Use when: {item.rule.trigger_condition}")
            if item.rule.exceptions:
                lines.append(f"   Do not use when: {'; '.join(item.rule.exceptions)}")
            lines.append(f"   Evidence: {len(item.rule.evidence_ids)} episode(s), confidence={item.rule.confidence:.2f}")
            lines.append(f"   Match reason: {'; '.join(item.reasons)}")
            lines.append("")
        lines.append("[/InStep]")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "project_scope": self.project_scope,
            "total_active_rules": self.total_active_rules,
            "results": [
                {
                    "rule_id": item.rule.id,
                    "rule_name": item.rule.name,
                    "instruction": item.rule.instruction,
                    "relevance_score": item.normalized_score,
                    "raw_score": item.score,
                    "reasons": item.reasons,
                    "confidence": item.rule.confidence,
                    "scope": item.scope,
                    "exception_triggered": item.exception_triggered,
                    "injected": item.injected,
                    "usage_count": item.rule.usage_count,
                }
                for item in self.items
            ],
        }


# --- Tokenizer ---

def _tokenize(text: str) -> set[str]:
    """Extract tokens from text, handling both CJK and Latin.

    For CJK: extract character bigrams and trigrams for meaningful matching.
    For Latin: split on non-word boundaries, keep tokens >= 2 chars.
    """
    if not text:
        return set()
    lowered = text.lower()
    tokens: set[str] = set()

    # Extract CJK character sequences and generate n-grams
    cjk_sequences = re.findall(r"[\u4e00-\u9fff]+", lowered)
    for seq in cjk_sequences:
        # Add individual characters for short sequences
        if len(seq) <= 3:
            tokens.add(seq)
        # Add bigrams
        for i in range(len(seq) - 1):
            tokens.add(seq[i:i + 2])
        # Add trigrams
        for i in range(len(seq) - 2):
            tokens.add(seq[i:i + 3])
        # Add the full sequence if short enough to be a word
        if 2 <= len(seq) <= 6:
            tokens.add(seq)

    # Extract Latin/numeric tokens
    latin_tokens = re.findall(r"[a-z0-9_]{2,}", lowered)
    tokens.update(latin_tokens)

    return tokens


def _substring_match(pattern: str, text: str) -> bool:
    """Check if pattern appears as substring in text (case-insensitive)."""
    if not pattern:
        return False
    return pattern.lower() in text.lower()


# --- Scoring ---

def _score_rule(
    query_tokens: set[str],
    task_description: str,
    rule: WorkingRule,
    project_scope: str,
) -> tuple[float, list[str]]:
    """Score a rule against a query.

    Returns (relevance_score, reasons).
    A rule MUST have at least one real relevance signal to get score > 0.
    Confidence is applied as a small multiplier at the end.
    """
    relevance = 0.0
    reasons: list[str] = []

    desc_lower = task_description.lower()

    # Signal 1: Exact task pattern substring match (+5)
    if rule.task_pattern and _substring_match(rule.task_pattern, task_description):
        relevance += 5.0
        reasons.append(f"exact task-pattern match ({rule.task_pattern})")
    elif rule.task_pattern:
        # Signal 2: Task pattern token overlap (+1.5 per token, capped at 4.5)
        pattern_tokens = _tokenize(rule.task_pattern)
        overlap = pattern_tokens & query_tokens
        if overlap:
            bonus = min(4.5, len(overlap) * 1.5)
            relevance += bonus
            reasons.append(f"task-pattern token overlap ({', '.join(list(overlap)[:4])})")

    # Signal 3: Trigger condition token overlap (+1 per token, capped at 3)
    if rule.trigger_condition:
        trigger_tokens = _tokenize(rule.trigger_condition)
        trigger_overlap = trigger_tokens & query_tokens
        if trigger_overlap:
            bonus = min(3.0, len(trigger_overlap) * 1.0)
            relevance += bonus
            reasons.append(f"trigger overlap ({', '.join(list(trigger_overlap)[:4])})")

    # Signal 4: Instruction topic overlap (+0.5 per token, capped at 2)
    if rule.instruction:
        instruction_tokens = _tokenize(rule.instruction)
        instruction_overlap = instruction_tokens & query_tokens
        if instruction_overlap:
            bonus = min(2.0, len(instruction_overlap) * 0.5)
            relevance += bonus
            reasons.append(f"instruction topic overlap ({', '.join(list(instruction_overlap)[:3])})")

    # Signal 5: Project scope match (+2) — only if task pattern also partially matches
    if rule.scope == "project" and rule.task_pattern:
        scope_tokens = _tokenize(rule.task_pattern)
        scope_overlap = scope_tokens & query_tokens
        if scope_overlap and relevance > 0:
            relevance += 2.0
            reasons.append("project scope reinforcement")

    # Signal 6: Artifact type match (+1.5)
    artifact_keywords = {
        "document": "文档", "code": "代码", "email": "邮件",
        "slides": "幻灯片", "analysis": "分析",
        "文档": "document", "代码": "code", "邮件": "email",
    }
    for kw, alt in artifact_keywords.items():
        if (kw in desc_lower or alt in desc_lower) and (
            kw in rule.task_pattern.lower() or alt in rule.task_pattern.lower()
        ):
            relevance += 1.5
            reasons.append(f"artifact type match ({kw})")
            break

    # Signal 7: Recent successful use (+1) — only as reinforcement
    if rule.last_used_at and rule.success_count > 0 and relevance > 0:
        relevance += 1.0
        reasons.append("recent successful use")

    # ── Relevance gate ──
    # If no real relevance signal was found, return 0 regardless of confidence
    if relevance == 0.0:
        return 0.0, []

    # Confidence as multiplier: scale relevance by 0.7 + 0.3 * confidence
    # This means confidence can boost by up to 30%, but cannot create relevance
    confidence_multiplier = 0.7 + 0.3 * rule.confidence
    final_score = relevance * confidence_multiplier

    return final_score, reasons


def _normalize_scores(items: list[RecallItem], max_possible: float = 15.0) -> None:
    """Normalize scores to 0-1 range."""
    for item in items:
        item.normalized_score = max(0.0, min(1.0, item.score / max_possible))


# --- Recall command ---

def run_recall(
    store: MemoryStore,
    task: str,
    project_scope: str = "project",
    top_k: int = 3,
    threshold: float = 0.10,
    explain: bool = False,
) -> RecallResult:
    """Retrieve relevant active rules for a task.

    1. Filter by status (active only)
    2. Exclude disabled, expired, conflicted
    3. Check exception mismatch -> exclude
    4. Score with relevance gate (confidence cannot create relevance)
    5. Apply top-k and threshold
    6. Return with explanations
    7. Does NOT update usage_count (only confirmed application does)
    """
    all_rules = store.load_rules()
    active_rules = [
        r for r in all_rules
        if r.status in (RuleStatus.ACTIVE.value,)
    ]

    if not active_rules:
        return RecallResult(
            items=[],
            query=task,
            project_scope=project_scope,
            total_active_rules=0,
            message="No active rules available.",
        )

    query_tokens = _tokenize(task)

    # Score all active rules
    scored: list[RecallItem] = []
    for rule in active_rules:
        # Check exception mismatch -> exclude entirely
        exception_triggered = ""
        for exc in rule.exceptions:
            if exc and exc.lower() in task.lower():
                exception_triggered = exc
                break
        if exception_triggered:
            continue

        score, reasons = _score_rule(query_tokens, task, rule, project_scope)

        # Relevance gate: score must be > 0 (at least one real signal)
        if score > 0:
            scored.append(RecallItem(
                rule=rule,
                score=score,
                reasons=reasons,
                scope=rule.scope,
                injected=True,
            ))

    # Sort by score descending
    scored.sort(key=lambda x: x.score, reverse=True)

    # Normalize scores
    _normalize_scores(scored)

    # Apply threshold and top-k
    filtered = [item for item in scored if item.normalized_score >= threshold][:top_k]

    # NOTE: We do NOT update usage_count here.
    # usage_count is only updated when user/agent confirms actual application
    # via record_feedback() or explicit "applied" signal.

    msg_parts = [f"Found {len(filtered)} relevant rule(s) from {len(active_rules)} active rules"]
    if not filtered:
        msg_parts.append("No rules met the relevance threshold")

    return RecallResult(
        items=filtered,
        query=task,
        project_scope=project_scope,
        total_active_rules=len(active_rules),
        message="; ".join(msg_parts),
    )
