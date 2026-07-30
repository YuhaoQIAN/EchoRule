"""Optional OpenAI-compatible LLM service with automatic local fallback."""

from __future__ import annotations

import json
import os
from typing import Any

import requests
from dotenv import load_dotenv

from utils.rule_engine import generate_fix_and_rules as generate_local_fix_and_rules


class LLMService:
    def __init__(self) -> None:
        load_dotenv()
        self.base_url = (os.getenv("ECHORULE_LLM_BASE_URL") or "").strip().rstrip("/")
        self.api_key = (os.getenv("ECHORULE_LLM_API_KEY") or "").strip()
        self.model = (os.getenv("ECHORULE_LLM_MODEL") or "").strip()

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def _build_payload(self, task_context: str, ai_draft: str, human_correction: str) -> dict[str, Any]:
        schema_hint = {
            "repaired_draft": "string",
            "hidden_delivery_standards": ["string"],
            "candidate_rules": [
                {
                    "id": "uuid",
                    "rule_name": "string",
                    "task_context": "string",
                    "trigger_condition": "string",
                    "rule_content": "string",
                    "not_applicable_scenario": "string",
                    "source_ai_draft": "string",
                    "source_correction": "string",
                    "hidden_delivery_standard": "string",
                    "confidence": 0.0,
                    "created_at": "ISO datetime",
                    "updated_at": "ISO datetime",
                    "usage_count": 0,
                    "status": "active",
                }
            ],
            "next_time_prompt_patch": "string",
            "pre_delivery_checklist": ["string"],
            "engine_mode": "llm",
        }

        sys_prompt = (
            "You are EchoRule extraction engine. "
            "Return strict JSON only. Do not wrap in markdown. "
            "Repair the current draft first, then extract concrete reusable rules. "
            "Never output generic rules such as 'be professional'."
        )
        user_prompt = (
            f"Task Context:\n{task_context}\n\n"
            f"AI Draft:\n{ai_draft}\n\n"
            f"Human Correction:\n{human_correction}\n\n"
            f"Return JSON matching this schema:\n{json.dumps(schema_hint, ensure_ascii=False)}"
        )

        return {
            "model": self.model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

    def _validate_result(self, result: dict[str, Any]) -> bool:
        required = {
            "repaired_draft",
            "hidden_delivery_standards",
            "candidate_rules",
            "next_time_prompt_patch",
            "pre_delivery_checklist",
        }
        if not required.issubset(result.keys()):
            return False
        if not isinstance(result.get("candidate_rules"), list):
            return False
        if not isinstance(result.get("hidden_delivery_standards"), list):
            return False
        if not isinstance(result.get("pre_delivery_checklist"), list):
            return False
        return bool(str(result.get("repaired_draft", "")).strip())

    def _request_llm(self, task_context: str, ai_draft: str, human_correction: str) -> dict[str, Any]:
        payload = self._build_payload(task_context, ai_draft, human_correction)
        endpoint = f"{self.base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        response = requests.post(endpoint, headers=headers, json=payload, timeout=35)
        response.raise_for_status()
        data = response.json()

        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        result = json.loads(content)
        if not self._validate_result(result):
            raise ValueError("Invalid LLM JSON schema")

        result["engine_mode"] = "llm"
        return result

    def generate_fix_and_rules(self, task_context: str, ai_draft: str, human_correction: str) -> dict[str, Any]:
        if self.is_configured():
            try:
                return self._request_llm(task_context, ai_draft, human_correction)
            except Exception:
                pass

        fallback = generate_local_fix_and_rules(task_context, ai_draft, human_correction, mode="local_fallback")
        fallback["engine_mode"] = "local_fallback"
        return fallback
