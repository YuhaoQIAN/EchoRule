# EchoRule｜回声规则

让每一次修改，都在下一次交付中回响。

## What EchoRule Is

EchoRule is a local-first workspace that simulates an embedded AI collaboration skill.

Core loop:
1. Correction happens in an AI collaboration moment.
2. EchoRule repairs the current draft first.
3. EchoRule captures hidden delivery standards as reusable rules.
4. Similar tasks can load those rules before drafting.

## What EchoRule Is Not

EchoRule is not a copy-paste form tool.

It is not designed as a static page where users paste large outputs and feedback as the final product experience.

The final product vision is an embedded AI collaboration skill or side panel that captures correction moments from a live AI conversation.

## Product Philosophy

- Fix-to-Rule: repair this draft first, then capture what should echo next time.
- Local-first by default.
- Explicit capture only.
- No background monitoring.
- Delivery standards over generic preferences.

## Features

1. Capture from conversation workspace (simulated embedded moment).
2. Real repaired draft generation.
3. Hidden delivery standard extraction.
4. Candidate EchoRule generation.
5. Save/Edit/Delete rules.
6. Enable/Disable rule status.
7. Search and task-context filter.
8. Export Markdown and JSON.
9. Start new task with matched active rules.
10. Build suggested starting prompt with loaded guardrails.
11. Optional OpenAI-compatible LLM mode.
12. Automatic local fallback when API is missing or fails.

## Architecture

- app.py: Streamlit UI and workflow orchestration.
- utils/rule_engine.py: local deterministic repair and rule extraction engine.
- utils/llm_service.py: optional OpenAI-compatible chat completion client with fallback.
- utils/storage.py: schema-aware local JSON persistence and compatibility migration.
- utils/templates.py: rule matching, guardrail loading, and starting prompt construction.
- tests/: pytest coverage for engine, storage, and matching logic.

## Local-first Storage

Rules are stored in:
- data/echorules.json

Storage layer behavior:
- Creates file automatically if missing.
- Resets safely on corrupted JSON (with .corrupted backup).
- Normalizes legacy fields (for example task_type -> task_context, source_feedback -> source_correction).
- Maintains created_at, updated_at, status, usage_count.

## Optional LLM Mode

EchoRule supports two modes.

1. LLM mode
- Triggered when all environment variables are configured.
- Uses OpenAI-compatible chat completion endpoint.
- Requires strict JSON output.
- Validates output schema.

2. Local fallback mode
- Used when API is not configured or request/JSON parsing fails.
- Uses deterministic local engine.

## How to Configure .env

Create a .env file in project root:

ECHORULE_LLM_BASE_URL=
ECHORULE_LLM_API_KEY=
ECHORULE_LLM_MODEL=

Example:

ECHORULE_LLM_BASE_URL=https://api.openai.com
ECHORULE_LLM_API_KEY=your_api_key_here
ECHORULE_LLM_MODEL=gpt-4o-mini

If any value is missing, EchoRule runs in local fallback mode.

## How to Run

1. Install dependencies:

pip install -r requirements.txt

2. Run app:

streamlit run app.py

3. Open browser URL printed by Streamlit.

## How to Test

Run:

pytest

Optional syntax check:

python -m py_compile app.py
python -m py_compile utils/storage.py
python -m py_compile utils/rule_engine.py
python -m py_compile utils/llm_service.py
python -m py_compile utils/templates.py

## File Structure

EchoRule/
- app.py
- README.md
- requirements.txt
- data/
  - echorules.json
- sample_inputs/
  - sample_bad_output.txt
  - sample_correction.txt
- tests/
  - test_rule_engine.py
  - test_storage.py
  - test_start_with_rules.py
- utils/
  - rule_engine.py
  - llm_service.py
  - storage.py
  - templates.py
  - i18n.py
  - themes.py

## Known Limitations

1. Local engine is heuristic-based and does not use semantic embeddings.
2. Matching is weighted keyword/context matching, not vector search.
3. No team workspace or cloud sync.
4. No import UI yet (export JSON/Markdown supported).
5. Streamlit UI simulates embedded capture; direct conversation integration is future work.

## Future Extension Path

1. Native side panel integration in AI collaboration clients.
2. Rule import workflow (JSON/Markdown).
3. Better conflict resolution between multiple matched rules.
4. Rule quality analytics and curation tools.
5. Multi-language rule packs with stronger style controls.
