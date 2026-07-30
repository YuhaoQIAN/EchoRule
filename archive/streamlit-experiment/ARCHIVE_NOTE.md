# Archive Note: Streamlit Experiment

## Why archived

The Streamlit web app was a useful prototype that proved the correction-capture concept, but it positioned EchoRule as a standalone copy-paste form product. This contradicts the core thesis: EchoRule should be an embedded capability inside AI collaboration workflows, not a separate browser tab.

The authoritative brief (`EchoRule_SkillPack_Overnight_Build_Brief.md`) requires EchoRule to be a Skill Pack + Memory Layer + Optional Hooks, not a web app.

## What was learned

1. **Intent detection works** — keyword-based signal detection (too_ai, too_vague, formal, etc.) is a viable first-pass capture mechanism
2. **Bilingual support matters** — Chinese/English auto-detection and dual-language rule generation is important for the target user
3. **Rule matching needs more context** — simple token overlap scoring is insufficient; scope, exceptions, and evidence links are essential
4. **Permanent rules from single corrections are wrong** — the prototype created permanent rules from every correction, which violates the evidence-lifecycle principle
5. **LLM fallback works** — optional LLM mode with automatic local fallback is a sound architecture

## What may be reused

- Intent keyword lists → `echorule/capture.py` signal detection
- `_is_chinese_text()` → `echorule/models.py`
- Token-based scoring → `echorule/retrieval.py`
- LLM service pattern → `echorule/llm.py`
- Schema normalization → `echorule/store.py` migration logic
- Test patterns → `tests/` (adapted)

## Why it is not the product core

The Streamlit app requires users to:
1. Open a separate browser tab
2. Manually copy AI draft text
3. Manually paste correction text
4. Manually click capture
5. Manually copy rules back to their AI workspace

This reintroduces the exact friction EchoRule is designed to eliminate. The real product must be embedded in the AI collaboration flow via CLI commands and optional hooks.

## Contents

- `app.py` — Streamlit entry point
- `utils/` — Python modules (rule_engine, llm_service, storage, templates, themes, i18n)
- `tests/` — Original pytest tests (13 passing)
- `rules.json` — Empty legacy rules file
- `data/` — Storage directory
- `.streamlit/` — Streamlit configuration
- `EchoRule_AGENTSKILL_MVP_SPEC.md` — Original MVP specification
- `EchoRule_MODERN_UI_SKILL_ADDENDUM.md` — UI design addendum
- `README.md` — Original README
- `test_output.py`, `verify_output.py` — Ad-hoc verification scripts
- `sample_inputs/` — Example text files
- `requirements.txt` — Original dependencies
