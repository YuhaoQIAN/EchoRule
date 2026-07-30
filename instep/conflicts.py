"""Conflict detection and resolution for InStep."""

from __future__ import annotations

from .models import Conflict, CandidateLearning, CandidateStatus, WorkingRule, RuleStatus
from .store import MemoryStore


def detect_rule_conflicts(rules: list[WorkingRule]) -> list[Conflict]:
    """Detect conflicts between active working rules."""
    conflicts: list[Conflict] = []
    active = [r for r in rules if r.status == RuleStatus.ACTIVE.value]

    for i, a in enumerate(active):
        for b in active[i + 1:]:
            if (
                a.task_pattern.lower() == b.task_pattern.lower()
                and a.task_pattern
                and a.scope == b.scope
            ):
                # Same scope + same task pattern but different instructions
                a_tokens = set(a.instruction.lower().split())
                b_tokens = set(b.instruction.lower().split())
                overlap = len(a_tokens & b_tokens) / max(len(a_tokens | b_tokens), 1)
                if overlap < 0.30:
                    conflicts.append(Conflict(
                        rule_ids=[a.id, b.id],
                        description=f"Conflicting rules for '{a.task_pattern}' in scope '{a.scope}' (instruction overlap={overlap:.2f})",
                    ))
    return conflicts


def resolve_conflict(
    store: MemoryStore,
    conflict_id: str,
    resolution: str,
    keep_rule_ids: list[str] | None = None,
) -> bool:
    """Resolve a conflict by marking resolution and optionally keeping specific rules."""
    conflicts = store.load_conflicts()
    for conflict in conflicts:
        if conflict.id == conflict_id:
            conflict.resolution = resolution
            conflict.status = "resolved"
            store.save_conflicts(conflicts)

            # Update affected rules
            if keep_rule_ids:
                rules = store.load_rules()
                for rule in rules:
                    if rule.id in conflict.rule_ids:
                        if rule.id not in keep_rule_ids:
                            store.update_rule(rule.id, {"status": RuleStatus.CONFLICTED.value})
                        else:
                            store.update_rule(rule.id, {"status": RuleStatus.ACTIVE.value})
            return True
    return False


def supersede_rule(
    store: MemoryStore,
    old_rule_id: str,
    new_rule_id: str,
    reason: str = "",
) -> bool:
    """Mark an old rule as superseded by a newer rule."""
    old = store.update_rule(old_rule_id, {
        "status": RuleStatus.SUPERSEDED.value,
        "description": f"Superseded by {new_rule_id}. {reason}",
    })
    if old is None:
        return False

    # Link the new rule to the old one's evidence
    new_rule = store.update_rule(new_rule_id, {})
    if new_rule:
        # Merge evidence
        old_data = old.to_dict() if hasattr(old, 'to_dict') else {}
        new_evidence = list(set(
            (new_rule.evidence_ids if new_rule else []) +
            (old_data.get("evidence_ids", []) if old_data else [])
        ))
        store.update_rule(new_rule_id, {"evidence_ids": new_evidence})

    return True
