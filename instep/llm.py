"""Optional OpenAI-compatible LLM service with safe fallback."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv


class LLMService:
    """OpenAI-compatible LLM client with validation and fallback."""

    def __init__(self) -> None:
        load_dotenv()
        self.base_url = (os.getenv("INSTEP_LLM_BASE_URL") or "").strip().rstrip("/")
        self.api_key = (os.getenv("INSTEP_LLM_API_KEY") or "").strip()
        self.model = (os.getenv("INSTEP_LLM_MODEL") or "").strip()
        self.timeout = int(os.getenv("INSTEP_LLM_TIMEOUT", "60"))

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def extract_candidates(
        self,
        user_message: str,
        assistant_before: str = "",
        assistant_after: str = "",
        task_context: str = "",
    ) -> list[dict[str, Any]] | None:
        """Use LLM to extract candidate learnings. Returns None on failure."""
        if not self.is_configured():
            return None

        try:
            import requests
        except ImportError:
            return None

        sys_prompt = (
            "You are InStep extraction engine. Return strict JSON only. "
            "Extract reusable learnings from this correction. "
            "Never output generic rules like 'be professional'."
        )

        schema_hint = {
            "candidates": [
                {
                    "proposed_learning": "string",
                    "action_instruction": "string",
                    "trigger_condition": "string",
                    "scope": "project|global|task-pattern",
                    "exceptions": ["string"],
                    "confidence": 0.0,
                }
            ]
        }

        user_prompt = (
            f"Task Context: {task_context}\n"
            f"AI Before: {assistant_before}\n"
            f"AI After: {assistant_after}\n"
            f"User Correction: {user_message}\n\n"
            f"Return JSON: {json.dumps(schema_hint, ensure_ascii=False)}"
        )

        payload = {
            "model": self.model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        try:
            endpoint = f"{self.base_url}/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            response = requests.post(
                endpoint, headers=headers, json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()

            content = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            result = json.loads(content)

            if not isinstance(result.get("candidates"), list):
                return None

            # Validate each candidate
            for c in result["candidates"]:
                if not isinstance(c.get("proposed_learning"), str):
                    return None
                if not isinstance(c.get("action_instruction"), str):
                    return None
                c["provenance"] = "llm"

            return result["candidates"]

        except Exception:
            return None
