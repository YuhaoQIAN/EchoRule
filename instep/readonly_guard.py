"""Read-only deployment guard for InStep.

When INSTEP_READ_ONLY is truthy, write operations are rejected.
This is a deployment-level guard, not a core business logic change.

Accepted truthy values: true, 1, yes, on
All other values are treated as false.

Allowed in read-only mode:
- Healthcheck
- Recall
- Review dry-run (without persistence)
- Evidence query without persistence

Blocked in read-only mode:
- Capture
- Feedback mutations
- Forget and disable
- Proposal creation persistence
- Proposal state transition
- Review persistence
- Any operation that changes files
"""

from __future__ import annotations

import os

_TRUTHY_VALUES = {"true", "1", "yes", "on"}


def is_read_only() -> bool:
    """Check if read-only mode is enabled via INSTEP_READ_ONLY env var."""
    return os.environ.get("INSTEP_READ_ONLY", "").strip().lower() in _TRUTHY_VALUES


def check_read_only(operation: str) -> bool:
    """Check if a mutation operation should be blocked.

    Returns True if the operation is BLOCKED (read-only is active).
    Returns False if the operation is ALLOWED (read-only is inactive).

    This function does NOT raise exceptions. Callers should return
    a structured result when blocked.
    """
    return is_read_only()


def read_only_response(operation: str) -> dict:
    """Build a structured response for a blocked mutation."""
    return {
        "status": "read_only",
        "operation": operation,
        "mutation_performed": False,
    }
