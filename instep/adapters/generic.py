"""Generic platform adapter for InStep.

Provides a base adapter interface that platform-specific adapters
(Claude Code, Qwen Code, etc.) can extend.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from instep.capture import run_capture, create_episode
from instep.retrieval import run_recall, RecallResult
from instep.store import MemoryStore

logger = logging.getLogger(__name__)


@dataclass
class HookConfig:
    """Hook safety configuration."""

    enabled: bool = False
    base_dir: str = ""
    session_cap: int = 3
    timeout_seconds: int = 10
    allow_network: bool = False
    allow_root_instruction_edits: bool = False
    auto_promote: bool = False
    log_file: str = ""

    @classmethod
    def from_file(cls, path: str) -> HookConfig:
        p = Path(path)
        if not p.exists():
            return cls()
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return cls(
                enabled=data.get("enabled", False),
                base_dir=data.get("base_dir", ""),
                session_cap=data.get("session_cap", 3),
                timeout_seconds=data.get("timeout_seconds", 10),
                allow_network=data.get("allow_network", False),
                allow_root_instruction_edits=data.get("allow_root_instruction_edits", False),
                auto_promote=data.get("auto_promote", False),
                log_file=data.get("log_file", ""),
            )
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Failed to load hook config: %s", e)
            return cls()


@dataclass
class AdapterContext:
    """Context passed from the host platform to the adapter."""

    session_id: str = ""
    task_context: str = ""
    user_message: str = ""
    assistant_before: str = ""
    assistant_after: str = ""
    artifact_type: str = "other"
    project_scope: str = "project"
    extra: dict = field(default_factory=dict)


class BaseAdapter:
    """Base platform adapter. All adapters must implement these methods."""

    name: str = "generic"

    def __init__(self, config: HookConfig | None = None):
        self.config = config or HookConfig()
        self._session_candidates: int = 0
        self._store: MemoryStore | None = None

    @property
    def store(self) -> MemoryStore:
        if self._store is None:
            base_dir = self.config.base_dir or ""
            self._store = MemoryStore(base_dir=base_dir if base_dir else None)
        return self._store

    def is_enabled(self) -> bool:
        return self.config.enabled

    # --- Hook: on user prompt ---

    def on_user_prompt(self, ctx: AdapterContext) -> str:
        """Retrieve relevant rules and return prompt injection block.

        Safety: read-only, no writes, timeout-protected.
        """
        if not self.is_enabled():
            return ""
        try:
            start = time.monotonic()
            result = run_recall(
                self.store,
                task=ctx.task_context or ctx.user_message,
                top_k=3,
                threshold=0.0,
            )
            elapsed = time.monotonic() - start
            if elapsed > self.config.timeout_seconds:
                logger.warning("Recall timed out (%.1fs)", elapsed)
                return ""
            return result.to_prompt_block() or ""
        except Exception as e:
            logger.warning("Adapter %s on_user_prompt failed: %s", self.name, e)
            return ""

    # --- Hook: on session end ---

    def on_session_end(self, ctx: AdapterContext) -> dict:
        """Scan session for corrections, append candidate episodes.

        Safety: max 3 auto-candidates, no promotion, no network.
        """
        if not self.is_enabled():
            return {"message": "hooks disabled"}
        if self.config.allow_network:
            logger.warning("Network not allowed in session end hook")
        try:
            if self._session_candidates >= self.config.session_cap:
                return {"message": f"Session cap reached ({self.config.session_cap})"}

            result = run_capture(
                store=self.store,
                user_message=ctx.user_message,
                assistant_before=ctx.assistant_before,
                task_context=ctx.task_context,
                session_id=ctx.session_id,
                source="hook",
            )
            if result.episode:
                self._session_candidates += len(result.candidates)
            return {
                "message": result.message,
                "candidates": len(result.candidates),
                "duplicates_skipped": result.duplicates_skipped,
            }
        except Exception as e:
            logger.warning("Adapter %s on_session_end failed: %s", self.name, e)
            return {"message": f"error: {e}"}

    # --- Hook: on explicit correction ---

    def on_explicit_correction(self, ctx: AdapterContext) -> dict:
        """Capture explicit correction as candidate episode.

        Safety: creates candidates, not permanent rules.
        """
        if not self.is_enabled():
            return {"message": "hooks disabled"}
        try:
            result = run_capture(
                store=self.store,
                user_message=ctx.user_message,
                assistant_before=ctx.assistant_before,
                task_context=ctx.task_context,
                session_id=ctx.session_id,
                source="explicit",
            )
            return {
                "message": result.message,
                "candidates": len(result.candidates),
                "duplicates_skipped": result.duplicates_skipped,
            }
        except Exception as e:
            logger.warning("Adapter %s on_explicit_correction failed: %s", self.name, e)
            return {"message": f"error: {e}"}

    def reset_session(self):
        """Reset session counter for a new session."""
        self._session_candidates = 0
