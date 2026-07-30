"""Qwen Code platform adapter for InStep.

Implements hook integration for Qwen Code (通义灵码 / Tongyi Lingma).
Extends BaseAdapter with Qwen-specific session payload parsing.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from instep.adapters.generic import BaseAdapter, AdapterContext, HookConfig

logger = logging.getLogger(__name__)


class QwenCodeAdapter(BaseAdapter):
    """Adapter for Qwen Code (通义灵码) platform.

    Parses Qwen Code session payloads and maps them to InStep
    AdapterContext for hook processing.
    """

    name = "qwen-code"

    def parse_session_payload(self, payload: dict) -> AdapterContext:
        """Parse Qwen Code session payload into AdapterContext.

        Expected payload structure (from Qwen Code hooks):
        {
            "session_id": "...",
            "conversation": [
                {"role": "user", "text": "..."},
                {"role": "assistant", "text": "..."},
                ...
            ],
            "context": "optional context string",
            "file_path": "optional file being edited"
        }
        """
        conversation = payload.get("conversation", [])

        # Find last user message and preceding assistant message
        user_message = ""
        assistant_before = ""
        for msg in reversed(conversation):
            if msg.get("role") == "user" and not user_message:
                user_message = msg.get("text", "")
            elif msg.get("role") == "assistant" and user_message and not assistant_before:
                assistant_before = msg.get("text", "")
                break

        return AdapterContext(
            session_id=payload.get("session_id", ""),
            task_context=payload.get("context", ""),
            user_message=user_message,
            assistant_before=assistant_before,
            artifact_type="code",
            project_scope="project",
            extra={
                "file_path": payload.get("file_path", ""),
                "platform": "qwen-code",
            },
        )

    def on_session_complete(self, payload: dict) -> dict:
        """Qwen Code session complete hook: scan for corrections.

        Called at session end. Max 3 auto-candidates, no promotion.
        """
        ctx = self.parse_session_payload(payload)
        return self.on_session_end(ctx)

    def on_before_generate(self, payload: dict) -> str:
        """Qwen Code before-generate hook: inject relevant rules.

        Read-only, no writes.
        """
        ctx = self.parse_session_payload(payload)
        return self.on_user_prompt(ctx)
