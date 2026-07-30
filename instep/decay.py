"""Decay and hygiene module for InStep memory maintenance."""

from __future__ import annotations

from datetime import datetime, timezone

from .models import CandidateStatus, RuleStatus, WorkingRule, FeedbackOutcome
from .store import MemoryStore


def apply_decay(
    store: MemoryStore,
    stale_days: int = 90,
) -> list[str]:
    """Apply decay to stale rules. Returns list of affected rule IDs.

    Decay does NOT delete rules — it reduces their retrieval priority.
    """
    rules = store.load_rules()
    now = datetime.now(timezone.utc)
    affected: list[str] = []

    for rule in rules:
        if rule.status != RuleStatus.ACTIVE.value:
            continue

        # Calculate staleness
        last_activity = rule.last_used_at or rule.updated_at
        try:
            last_dt = datetime.fromisoformat(last_activity)
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            age_days = (now - last_dt).total_seconds() / 86400
        except (ValueError, TypeError):
            age_days = 0

        if age_days > stale_days:
            # Reduce confidence by 0.10 for stale rules
            new_confidence = max(0.0, rule.confidence - 0.10)
            if new_confidence < rule.confidence:
                store.update_rule(rule.id, {"confidence": new_confidence})
                affected.append(rule.id)

        # Rules with repeated failures
        if rule.failure_count > rule.success_count * 2 and rule.failure_count >= 3:
            store.update_rule(rule.id, {"status": RuleStatus.DISABLED.value})
            affected.append(rule.id)

    return affected


def record_feedback(
    store: MemoryStore,
    rule_id: str,
    feedback: str,
) -> bool:
    """Record user feedback on a recalled rule.

    Feedback outcomes (Brief §16.3):
    - helpful: increment success_count
    - not_helpful: increment failure_count
    - wrong_scope: no count change, flag for review
    - outdated: reduce confidence
    - conflicting: flag for conflict review
    """
    valid_outcomes = {f.value for f in FeedbackOutcome}
    if feedback not in valid_outcomes:
        return False

    rules = store.load_rules()
    target = None
    for rule in rules:
        if rule.id == rule_id:
            target = rule
            break

    if target is None:
        return False

    updates: dict = {}
    if feedback == FeedbackOutcome.HELPFUL.value:
        updates["success_count"] = target.success_count + 1
        updates["confidence"] = min(1.0, target.confidence + 0.05)
    elif feedback == FeedbackOutcome.NOT_HELPFUL.value:
        updates["failure_count"] = target.failure_count + 1
        updates["confidence"] = max(0.0, target.confidence - 0.05)
    elif feedback == FeedbackOutcome.OUTDATED.value:
        updates["confidence"] = max(0.0, target.confidence - 0.10)
    elif feedback in (FeedbackOutcome.WRONG_SCOPE.value, FeedbackOutcome.CONFLICTING.value):
        pass  # Flag for manual review, no automatic change

    if updates:
        store.update_rule(rule_id, updates)
    return True


def report_hygiene(store: MemoryStore, stale_days: int = 90) -> dict:
    """Generate a hygiene report for echo-compound.

    Reports:
    - Stale rules (not used for stale_days)
    - Rules with repeated failures
    - Potential duplicates
    - Conflicts awaiting resolution
    - Candidates ready for promotion
    """
    rules = store.load_rules()
    candidates = store.load_candidates()
    conflicts = store.load_conflicts()
    now = datetime.now(timezone.utc)

    stale_rules = []
    failing_rules = []
    for rule in rules:
        if rule.status != RuleStatus.ACTIVE.value:
            continue
        last_activity = rule.last_used_at or rule.updated_at
        try:
            last_dt = datetime.fromisoformat(last_activity)
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            age_days = (now - last_dt).total_seconds() / 86400
            if age_days > stale_days:
                stale_rules.append({"id": rule.id, "name": rule.name, "days_idle": int(age_days)})
        except (ValueError, TypeError):
            pass

        if rule.failure_count > rule.success_count * 2 and rule.failure_count >= 3:
            failing_rules.append({"id": rule.id, "name": rule.name, "failures": rule.failure_count})

    pending_candidates = [c for c in candidates if c.status == CandidateStatus.PENDING.value]
    promotable = [c for c in pending_candidates if c.confidence >= 0.75 and c.support_count >= 2]
    open_conflicts = [c for c in conflicts if c.status == "open"]

    return {
        "stale_rules": stale_rules,
        "failing_rules": failing_rules,
        "pending_candidates": len(pending_candidates),
        "promotable_candidates": len(promotable),
        "open_conflicts": len(open_conflicts),
        "total_active_rules": len([r for r in rules if r.status == RuleStatus.ACTIVE.value]),
    }
