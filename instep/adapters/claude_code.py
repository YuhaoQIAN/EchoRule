"""Claude Code platform adapter for InStep.

Implements hook integration for Claude Code (claude.ai / Claude CLI).
Extends BaseAdapter with Claude-specific session payload parsing.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from instep.adapters.generic import BaseAdapter, AdapterContext, HookConfig

logger = logging.getLogger(__name__)


class ClaudeCodeAdapter(BaseAdapter):
    """Adapter for Claude Code platform.

    Parses Claude Code session payloads and maps them to InStep
    AdapterContext for hook processing.
    """

    name = "claude-code"

    def parse_session_payload(self, payload: dict) -> AdapterContext:
        """Parse Claude Code session payload into AdapterContext.

        Expected payload structure (from Claude Code hooks):
        {
            "session_id": "...",
            "messages": [
                {"role": "user", "content": "..."},
                {"role": "assistant", "content": "..."},
                ...
            ],
            "task_context": "optional context string",
            "tool_name": "optional tool name if correction via tool"
        }
        """
        messages = payload.get("messages", [])

        # Find last user message and preceding assistant message
        user_message = ""
        assistant_before = ""
        for msg in reversed(messages):
            if msg.get("role") == "user" and not user_message:
                user_message = msg.get("content", "")
            elif msg.get("role") == "assistant" and user_message and not assistant_before:
                assistant_before = msg.get("content", "")
                break

        return AdapterContext(
            session_id=payload.get("session_id", ""),
            task_context=payload.get("task_context", ""),
            user_message=user_message,
            assistant_before=assistant_before,
            artifact_type="code",
            project_scope="project",
            extra={
                "tool_name": payload.get("tool_name", ""),
                "platform": "claude-code",
            },
        )

    def on_stop_hook(self, payload: dict) -> dict:
        """Claude Code Stop hook: scan session for corrections.

        Called at session end. Max 3 auto-candidates, no promotion.
        """
        ctx = self.parse_session_payload(payload)
        return self.on_session_end(ctx)

    def on_user_prompt_hook(self, payload: dict) -> str:
        """Claude Code UserPromptSubmit hook: inject relevant rules.

        Read-only, no writes.
        """
        ctx = self.parse_session_payload(payload)
        return self.on_user_prompt(ctx)
