"""Extraction module — derive candidate learnings from episodes."""

from __future__ import annotations

import re

from .models import (
    CandidateLearning,
    CandidateStatus,
    Episode,
    SignalType,
    content_hash,
    is_chinese_text,
)


def extract_candidates(episode: Episode) -> list[CandidateLearning]:
    """Extract zero or more candidate learnings from an episode.

    This uses deterministic heuristics. LLM-enhanced extraction is in llm.py.
    """
    if episode.signal_type == SignalType.CONFIRMATION.value:
        return _extract_from_confirmation(episode)

    if episode.signal_type in (
        SignalType.CORRECTION.value,
        SignalType.REJECTION.value,
    ):
        return _extract_from_correction(episode)

    return []


def _extract_from_confirmation(episode: Episode) -> list[CandidateLearning]:
    """Extract candidates from a confirmation signal.

    Confirmations validate a previous approach — link to existing if possible.
    """
    if not episode.assistant_after and not episode.assistant_before:
        return []

    text = episode.assistant_after or episode.assistant_before
    is_cn = is_chinese_text(text)

    if is_cn:
        learning = f"在「{episode.task_context}」任务中，用户确认了当前做法是正确的。后续类似任务可沿用此方法。"
        action = "保持当前做法，除非后续有明确纠正。"
    else:
        learning = f"For '{episode.task_context}' tasks, the user confirmed the current approach is correct. Continue using this method for similar tasks."
        action = "Maintain current approach unless explicitly corrected later."

    return [
        CandidateLearning(
            scope=episode.project_scope,
            task_pattern=episode.task_context,
            trigger_condition=f"When working on '{episode.task_context}' tasks.",
            proposed_learning=learning,
            action_instruction=action,
            exceptions=[],
            evidence_ids=[episode.id],
            support_count=1,
            confidence=0.50,
            status=CandidateStatus.PENDING.value,
            provenance="local",
            content_hash=content_hash(episode.task_context, learning),
        )
    ]


def _extract_from_correction(episode: Episode) -> list[CandidateLearning]:
    """Extract candidates from a correction or rejection signal."""
    candidates: list[CandidateLearning] = []
    user_msg = episode.user_message.lower()
    is_cn = is_chinese_text(episode.user_message)

    # Detect intent categories
    intents = _detect_intents(user_msg, is_cn)

    # Generate candidates based on detected intents
    if intents["too_ai"]:
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn="正式交付文本应避免 AI 口号化表达（如'赋能''闭环''全面提升'），改用具体行为与结果描述。",
            learning_en="Formal delivery text should avoid AI-marketing buzzwords (e.g., 'empower', 'closed loop', 'comprehensive improvement'). Use concrete actions and outcomes instead.",
            trigger_cn="当任务是正式说明、客户沟通或需要直接提交时。",
            trigger_en="When the task is formal submission, client communication, or direct delivery.",
            exception_cn="品牌口号页、营销短文案且用户明确要求抽象表达时。",
            exception_en="Brand slogans or marketing copy where abstract tone is intentionally requested.",
            confidence=0.55,
        ))

    if intents["too_vague"]:
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn="正式材料应先描述真实工作摩擦（1-2个具体场景），再给出解决步骤和预期收益，避免直接堆抽象价值。",
            learning_en="Formal materials should begin with real workflow friction (1-2 specific scenarios), then present solution steps and expected outcomes, instead of stacking abstract value claims.",
            trigger_cn="当用户指出'太虚''痛点不痛'或要求场景真实时。",
            trigger_en="When correction says pain points are vague or not believable.",
            exception_cn="用户只需要概念提纲或头脑风暴关键词时。",
            exception_en="When the user only needs a conceptual outline or brainstorming keywords.",
            confidence=0.60,
        ))

    if intents["formal"]:
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn="正式提交材料应采用可评审结构：背景与场景 → 当前阻塞 → 方案与步骤 → 交付价值与边界。",
            learning_en="Formal submissions should use a review-ready structure: context → friction → method → delivery value → boundaries.",
            trigger_cn="当任务包含正式提交、提案、评审、审计或作品说明。",
            trigger_en="When task includes formal submission, proposal, review, audit, or project description.",
            exception_cn="即时聊天回复或非正式内部便签。",
            exception_en="Quick chat replies or disposable internal notes.",
            confidence=0.50,
        ))

    if intents["structure"]:
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn="输出前先确认受众、用途、格式和章节顺序，再开始写作，可减少返工。",
            learning_en="Before writing, confirm audience, purpose, format, and section order to reduce rework.",
            trigger_cn="当用户反馈结构、逻辑、顺序问题时。",
            trigger_en="When user feedback mentions structure, logic, or ordering issues.",
            exception_cn="用户明确要求自由散点记录时。",
            exception_en="When user explicitly requests free-form note-taking.",
            confidence=0.45,
        ))

    if intents["language"]:
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn="中文正式交付文本应保持中文主叙事，仅保留必要英文术语（首次出现可括注英文）。",
            learning_en="Chinese formal delivery text should maintain Chinese as the primary narrative language, keeping only necessary English terms.",
            trigger_cn="当纠正指出中英文夹杂影响正式感时。",
            trigger_en="When correction mentions mixed language affecting formality.",
            exception_cn="明确要求双语并排输出时。",
            exception_en="When bilingual side-by-side output is explicitly requested.",
            confidence=0.50,
        ))

    # If no specific intent matched, generate a generic fallback
    if not candidates and episode.user_message.strip():
        candidates.append(_build_candidate(
            episode=episode,
            is_cn=is_cn,
            task_pattern=episode.task_context,
            learning_cn=f"在「{episode.task_context}」任务中，用户对 AI 输出进行了纠正：{episode.user_message[:80]}。后续应参考此反馈调整输出。",
            learning_en=f"For '{episode.task_context}' tasks, the user corrected the AI output: '{episode.user_message[:80]}'. Future output should incorporate this feedback.",
            trigger_cn=f"当处理「{episode.task_context}」相关任务时。",
            trigger_en=f"When handling tasks related to '{episode.task_context}'.",
            exception_cn="用户明确表示这只是一次性要求时。",
            exception_en="When user explicitly states this is a one-time request.",
            confidence=0.35,
        ))

    return candidates


def _detect_intents(text: str, is_cn: bool) -> dict[str, bool]:
    """Detect intent flags from correction text."""
    return {
        "too_ai": any(
            k in text
            for k in [
                "太ai", "ai味", "模板", "too ai", "ai-like", "robotic",
                "corporate", "buzzword", "口号", "赋能", "闭环",
            ]
        ),
        "too_vague": any(
            k in text
            for k in [
                "太虚", "空泛", "痛点不痛", "不具体", "vague", "generic",
                "not specific", "abstract",
            ]
        ),
        "formal": any(
            k in text
            for k in [
                "正式", "提交", "作品说明", "proposal", "audit", "formal",
                "review", "submission",
            ]
        ),
        "structure": any(
            k in text
            for k in [
                "结构", "逻辑", "顺序", "format", "structure", "logic",
                "框架",
            ]
        ),
        "language": any(
            k in text
            for k in [
                "中英文夹杂", "不要英文", "mixed language", "no english",
                "混写", "英文太多",
            ]
        ),
    }


def _build_candidate(
    episode: Episode,
    is_cn: bool,
    task_pattern: str,
    learning_cn: str,
    learning_en: str,
    trigger_cn: str,
    trigger_en: str,
    exception_cn: str,
    exception_en: str,
    confidence: float,
) -> CandidateLearning:
    """Build a bilingual candidate learning."""
    learning = learning_cn if is_cn else learning_en
    trigger = trigger_cn if is_cn else trigger_en
    exception = exception_cn if is_cn else exception_en

    return CandidateLearning(
        scope=episode.project_scope,
        task_pattern=task_pattern,
        trigger_condition=trigger,
        proposed_learning=learning,
        action_instruction=learning,
        exceptions=[exception],
        evidence_ids=[episode.id],
        support_count=1,
        confidence=confidence,
        status=CandidateStatus.PENDING.value,
        provenance="local",
        content_hash=content_hash(task_pattern, learning),
    )
