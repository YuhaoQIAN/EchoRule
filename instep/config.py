"""Configuration loader and validator for InStep."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


_DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config" / "default.json"

_VALID_SCOPES = {"project", "global", "task-pattern"}


@dataclass
class Config:
    schema_version: int = 1
    storage_dir: str = "memory"
    default_scope: str = "project"
    automatic_capture: bool = False
    max_auto_candidates_per_session: int = 3
    recall_top_k: int = 3
    recall_max: int = 5
    recall_threshold: float = 0.55
    promotion_threshold: float = 0.75
    minimum_support_for_promotion: int = 2
    allow_headless_promotion: bool = False
    allow_root_instruction_edits: bool = False
    store_raw_artifacts: bool = False
    enable_llm: bool = True
    enable_hooks: bool = False
    stale_days: int = 90

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.default_scope not in _VALID_SCOPES:
            errors.append(f"Invalid default_scope '{self.default_scope}', must be one of {_VALID_SCOPES}")
        if not (1 <= self.recall_top_k <= self.recall_max):
            errors.append(f"recall_top_k ({self.recall_top_k}) must be <= recall_max ({self.recall_max})")
        if not (0.0 <= self.recall_threshold <= 1.0):
            errors.append(f"recall_threshold must be 0-1, got {self.recall_threshold}")
        if not (0.0 <= self.promotion_threshold <= 1.0):
            errors.append(f"promotion_threshold must be 0-1, got {self.promotion_threshold}")
        if self.minimum_support_for_promotion < 1:
            errors.append("minimum_support_for_promotion must be >= 1")
        if self.stale_days < 1:
            errors.append("stale_days must be >= 1")
        return errors


def load_config(path: Path | None = None, overrides: dict[str, Any] | None = None) -> Config:
    """Load configuration from JSON file with optional overrides."""
    config_path = path or _DEFAULT_CONFIG_PATH
    data: dict[str, Any] = {}

    if config_path.exists():
        raw = config_path.read_text(encoding="utf-8").strip()
        if raw:
            data = json.loads(raw)

    if overrides:
        data.update(overrides)

    known_fields = {f.name for f in Config.__dataclass_fields__.values()}
    filtered = {k: v for k, v in data.items() if k in known_fields}

    cfg = Config(**filtered)
    errors = cfg.validate()
    if errors:
        raise ValueError(f"Config validation errors: {'; '.join(errors)}")
    return cfg
