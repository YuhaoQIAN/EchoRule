"""Storage layer with atomic writes, JSONL episodes, and corruption recovery."""

from __future__ import annotations

import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    CandidateLearning,
    Conflict,
    Episode,
    SkillCandidate,
    WorkingRule,
)


class MemoryStore:
    """Local-first memory store with atomic writes and corruption recovery."""

    def __init__(self, base_dir: str | Path = "memory"):
        self.base_dir = Path(base_dir)
        self.episodes_file = self.base_dir / "episodes.jsonl"
        self.candidates_file = self.base_dir / "candidates.json"
        self.rules_file = self.base_dir / "rules.json"
        self.skills_file = self.base_dir / "skills.json"
        self.conflicts_file = self.base_dir / "conflicts.json"
        self.index_file = self.base_dir / "index.json"
        self.archive_dir = self.base_dir / "archive"
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    # --- Atomic write helpers ---

    def _atomic_write_json(self, path: Path, data: Any) -> None:
        """Write JSON atomically: temp file → fsync → replace."""
        self._ensure_dirs()
        fd, tmp_path = tempfile.mkstemp(
            dir=str(path.parent), suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except OSError:
                    pass
            # Retry os.replace on Windows (Defender/OneDrive may lock briefly)
            for attempt in range(3):
                try:
                    os.replace(tmp_path, str(path))
                    break
                except PermissionError:
                    if attempt < 2:
                        time.sleep(0.05)
                    else:
                        raise
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def _read_json(self, path: Path, default: Any = None) -> Any:
        """Read JSON with corruption recovery."""
        if not path.exists():
            return default if default is not None else []
        try:
            raw = path.read_text(encoding="utf-8").strip()
            if not raw:
                return default if default is not None else []
            return json.loads(raw)
        except (json.JSONDecodeError, OSError):
            self._backup_corrupted(path)
            return default if default is not None else []

    def _backup_corrupted(self, path: Path) -> None:
        """Create a timestamped backup of a corrupted file."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        backup_name = f"{path.stem}_corrupted_{ts}{path.suffix}"
        backup_path = self.archive_dir / backup_name
        try:
            path.replace(backup_path)
        except OSError:
            pass

    # --- Episodes (JSONL, append-only) ---

    def append_episode(self, episode: Episode) -> Episode:
        """Append one episode to the JSONL file."""
        self._ensure_dirs()
        line = json.dumps(episode.to_dict(), ensure_ascii=False)
        with open(self.episodes_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
        self._update_index("episodes", episode.id)
        return episode

    def load_episodes(self) -> list[Episode]:
        """Load all episodes from JSONL."""
        if not self.episodes_file.exists():
            return []
        episodes: list[Episode] = []
        for line_num, line in enumerate(
            self.episodes_file.read_text(encoding="utf-8").splitlines(), 1
        ):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                episodes.append(Episode.from_dict(data))
            except (json.JSONDecodeError, TypeError):
                continue
        return episodes

    # --- Candidates (JSON list) ---

    def load_candidates(self) -> list[CandidateLearning]:
        data = self._read_json(self.candidates_file, [])
        return [CandidateLearning.from_dict(d) for d in data if isinstance(d, dict)]

    def save_candidates(self, candidates: list[CandidateLearning]) -> None:
        self._atomic_write_json(
            self.candidates_file, [c.to_dict() for c in candidates]
        )

    def add_candidate(self, candidate: CandidateLearning) -> CandidateLearning:
        candidates = self.load_candidates()
        candidates.append(candidate)
        self.save_candidates(candidates)
        self._update_index("candidates", candidate.id)
        return candidate

    def update_candidate(self, candidate_id: str, updates: dict[str, Any]) -> CandidateLearning | None:
        candidates = self.load_candidates()
        for i, c in enumerate(candidates):
            if c.id == candidate_id:
                d = c.to_dict()
                d.update(updates)
                d["updated_at"] = datetime.now(timezone.utc).isoformat()
                candidates[i] = CandidateLearning.from_dict(d)
                self.save_candidates(candidates)
                return candidates[i]
        return None

    # --- Rules (JSON list) ---

    def load_rules(self) -> list[WorkingRule]:
        data = self._read_json(self.rules_file, [])
        return [WorkingRule.from_dict(d) for d in data if isinstance(d, dict)]

    def save_rules(self, rules: list[WorkingRule]) -> None:
        self._atomic_write_json(self.rules_file, [r.to_dict() for r in rules])

    def add_rule(self, rule: WorkingRule) -> WorkingRule:
        rules = self.load_rules()
        rules.append(rule)
        self.save_rules(rules)
        self._update_index("rules", rule.id)
        return rule

    def update_rule(self, rule_id: str, updates: dict[str, Any]) -> WorkingRule | None:
        rules = self.load_rules()
        for i, r in enumerate(rules):
            if r.id == rule_id:
                d = r.to_dict()
                d.update(updates)
                d["updated_at"] = datetime.now(timezone.utc).isoformat()
                rules[i] = WorkingRule.from_dict(d)
                self.save_rules(rules)
                return rules[i]
        return None

    # --- Skill candidates (JSON list) ---

    def load_skill_candidates(self) -> list[SkillCandidate]:
        data = self._read_json(self.skills_file, [])
        return [SkillCandidate.from_dict(d) for d in data if isinstance(d, dict)]

    def save_skill_candidates(self, skills: list[SkillCandidate]) -> None:
        self._atomic_write_json(self.skills_file, [s.to_dict() for s in skills])

    def add_skill_candidate(self, skill: SkillCandidate) -> SkillCandidate:
        skills = self.load_skill_candidates()
        skills.append(skill)
        self.save_skill_candidates(skills)
        return skill

    # --- Conflicts (JSON list) ---

    def load_conflicts(self) -> list[Conflict]:
        data = self._read_json(self.conflicts_file, [])
        return [Conflict.from_dict(d) for d in data if isinstance(d, dict)]

    def save_conflicts(self, conflicts: list[Conflict]) -> None:
        self._atomic_write_json(self.conflicts_file, [c.to_dict() for c in conflicts])

    def add_conflict(self, conflict: Conflict) -> Conflict:
        conflicts = self.load_conflicts()
        conflicts.append(conflict)
        self.save_conflicts(conflicts)
        return conflict

    # --- Index ---

    def _update_index(self, category: str, item_id: str) -> None:
        index = self._read_json(self.index_file, {})
        if not isinstance(index, dict):
            index = {}
        if category not in index:
            index[category] = []
        if item_id not in index[category]:
            index[category].append(item_id)
        self._atomic_write_json(self.index_file, index)

    # --- Migration ---

    def migrate_legacy_rules(self, legacy_file: Path) -> int:
        """Migrate old rules.json format into new WorkingRule model."""
        if not legacy_file.exists():
            return 0
        try:
            raw = json.loads(legacy_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return 0
        if not isinstance(raw, list):
            return 0

        migrated = 0
        existing = self.load_rules()
        existing_hashes = {
            r.instruction.strip().lower() for r in existing
        }

        for old in raw:
            if not isinstance(old, dict):
                continue
            instruction = str(
                old.get("rule_content") or old.get("instruction") or ""
            ).strip()
            if not instruction or instruction.lower() in existing_hashes:
                continue

            rule = WorkingRule(
                name=str(old.get("rule_name") or "Migrated rule"),
                description=str(old.get("hidden_delivery_standard") or ""),
                scope="project",
                task_pattern=str(old.get("task_context") or old.get("task_type") or ""),
                trigger_condition=str(old.get("trigger_condition") or ""),
                instruction=instruction,
                exceptions=[str(old.get("not_applicable_scenario", ""))],
                evidence_ids=[],
                confidence=float(old.get("confidence", 0.5)),
                status="active",
                usage_count=int(old.get("usage_count", 0)),
            )
            existing.append(rule)
            existing_hashes.add(instruction.lower())
            migrated += 1

        if migrated:
            self.save_rules(existing)
        return migrated

    # --- Summary ---

    def summary(self) -> dict[str, int]:
        return {
            "episodes": len(self.load_episodes()),
            "candidates": len(self.load_candidates()),
            "rules": len(self.load_rules()),
            "skill_candidates": len(self.load_skill_candidates()),
            "conflicts": len(self.load_conflicts()),
        }
