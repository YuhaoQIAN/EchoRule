# InStep

> **让这一次的经验，成为下一次的起点。**

InStep is a stateful learning Skill Pack for AI agents. It captures explicit corrections made during real work, preserves the task context and evidence behind them, and recalls relevant guidance when a similar task appears again.

The result is simple: the user explains less, and the agent starts the next task from a better place.

<p>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="Core dependencies" src="https://img.shields.io/badge/core%20dependencies-stdlib%20only-2E8B57">
  <img alt="Tests" src="https://img.shields.io/badge/tests-208%20passing-4C9A2A">
  <img alt="Status" src="https://img.shields.io/badge/status-Private%20Alpha-C9A35D">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-6E7781">
</p>

---

## Why InStep

AI can produce a first draft quickly. The judgment that makes the draft genuinely useful often appears later, through revision:

```text
First draft
"Redefining collaboration efficiency through intelligent capabilities..."

User correction
"Explain the real work problem first, then introduce the product."

Next related task
The new first draft begins with the real work problem.
```

The correction solved the immediate task. InStep helps the underlying experience remain useful beyond that task.

> **What was said last time was not wasted.**

---

## What InStep does

InStep supports two connected learning loops.

### 1. Agent learning

```text
explicit correction
        ↓
     episode
        ↓
candidate learning
        ↓
context and evidence
        ↓
relevant recall
```

The agent can:

- capture an explicit user correction or confirmation;
- preserve the originating task, scope, evidence, and boundaries;
- recall relevant guidance before or during a related task;
- receive feedback when a recalled experience is useful, inaccurate, too broad, or no longer applicable;
- allow the user to inspect, disable, archive, or delete stored learning.

### 2. Collaboration learning

When the user actively requests a review, InStep can examine a bounded set of collaboration events and distinguish among:

- an agent execution issue;
- missing task information or boundaries;
- a platform limitation;
- a reasonable change of direction during exploration.

Where the evidence supports a recurring pattern, InStep can offer one small experiment with `status: proposed`. The user can try it, adjust it, or reject it.

---

## Product principles

- **A correction is evidence, not an automatic permanent rule.**
- **Context matters.** Guidance carries its task scope and boundaries.
- **Irrelevant tasks should produce no recall.**
- **Collaboration Review is user initiated.**
- **Alternative explanations remain visible.**
- **Users can inspect, correct, limit, disable, or delete learning.**
- **No cross-user analysis.**
- **No personality, capability, attitude, or performance scoring.**

---

## Current status

InStep is currently a **single-user, agent-scoped Private Alpha**.

The repository provides a working local prototype, command-line interface, storage layer, example scenarios, tests, and adapter contracts. The implementation also contains an experimental consolidation path for repeated evidence. This path is part of prototype validation and should not be interpreted as unattended production policy automation.

| Area | Current state |
| --- | --- |
| Capture and episode creation | Implemented |
| Candidate learning extraction | Implemented |
| Context-aware recall | Implemented |
| Local inspect and forget controls | Implemented |
| Collaboration Review core | Implemented as a bounded prototype |
| Generic adapter | End-to-end hook logic tested |
| Claude Code adapter | Payload parsing tested |
| Qwen Code adapter | Payload parsing tested |
| Coze adapter | Integration contract defined |
| Enterprise deployment | Not included |
| Cross-user or team learning | Out of scope |

---

## Quick start

### Requirements

- Python 3.10+
- No external dependencies for the core package
- Optional development tools: `pytest`, `requests`, `python-dotenv`

### Install

```bash
git clone https://github.com/YuhaoQIAN/InStep.git
cd InStep
pip install -e ".[dev]"
```

### Capture a correction

```bash
python -m instep capture \
  --message "先把真实问题说清楚，再展开产品内容" \
  --task "准备项目介绍"
```

### Recall relevant guidance

```bash
python -m instep recall \
  --task "准备下一阶段的项目介绍"
```

### Inspect local learning state

```bash
python -m instep inspect
```

### Request a collaboration review

```bash
python -m instep review --pending
```

### Disable or forget an item

```bash
python -m instep forget --rule <id>
```

### Run the end-to-end demo

```bash
python examples/demo_e2e.py
```

The demonstration covers capture, candidate creation, evidence handling, relevant recall, feedback, and user controls.

---

## Example lifecycle

### Capture

```text
Task
Prepare a project introduction

Explicit correction
Explain the real work problem first, then introduce the product.
```

InStep creates a candidate learning:

```json
{
  "observation": "A project introduction should explain the real problem before presenting the product.",
  "scope": ["project_introduction"],
  "evidence": ["explicit_user_correction"],
  "status": "candidate"
}
```

### Recall

A later task begins:

```text
Please prepare the project introduction for the next phase.
```

InStep finds relevant guidance and makes it available to the agent. The new first draft begins with the real work problem instead of abstract product claims.

### Collaboration Review

The user asks:

```text
Help me review why this type of document often requires several rounds of revision.
```

The review follows a bounded sequence:

```text
authorization
    ↓
evidence
    ↓
observed pattern
    ↓
alternative explanations
    ↓
proposal
    ↓
status: proposed
```

---

## CLI commands

| Command | Purpose |
| --- | --- |
| `capture` | Detect correction signals, create an episode, and extract candidate learning |
| `recall` | Retrieve relevant guidance for the current task |
| `compound` | Consolidate repeated evidence and inspect conflicts in the experimental lifecycle |
| `inspect` | Display human-readable local learning state |
| `review` | Run a user-requested Collaboration Review workflow |
| `forget` | Disable, archive, or delete a stored item |

Run command help with:

```bash
python -m instep --help
python -m instep <command> --help
```

---

## Architecture

```text
InStep/
├── instep/
│   ├── models.py           # Episode, CandidateLearning, WorkingRule, ExperimentProposal
│   ├── store.py            # Atomic local storage
│   ├── capture.py          # Signal detection and episode creation
│   ├── extraction.py       # Bilingual candidate extraction
│   ├── retrieval.py        # Context-aware recall
│   ├── consolidation.py    # Experimental merge, conflict, and promotion logic
│   ├── review.py           # Collaboration Review core
│   ├── proposals.py        # Proposal state machine and persistence
│   ├── conflicts.py        # Contradiction detection
│   ├── decay.py            # Confidence decay and stale-item hygiene
│   ├── formatter.py        # Human-readable and JSON output
│   ├── integration.py      # Platform integration layer
│   ├── cli.py              # argparse CLI
│   ├── config.py           # Configuration loader
│   ├── llm.py              # Optional LLM service with safe fallback
│   ├── readonly_guard.py   # Read-only deployment guard
│   └── adapters/           # Generic, Claude Code, Qwen Code, and Coze adapters
├── commands/               # Command documentation
├── hooks/                  # Optional lifecycle hooks
├── examples/               # Demonstrations and simulated fixture data
├── tests/                  # Automated test suite
├── config/                 # Default configuration and JSON schema
├── docs/                   # Architecture, product, memory, safety, integration
└── memory/                 # Local store, excluded from Git
```

---

## State model

| State | Meaning | User-facing interpretation |
| --- | --- | --- |
| `Episode` | Append-only record of an explicit interaction signal | Source evidence |
| `CandidateLearning` | Extracted learning with scope and evidence | Pending, contextual learning |
| `WorkingRule` | Experimental prototype state produced by repeated supporting evidence | Not an unattended production policy |
| `ExperimentProposal` | Suggested collaboration experiment | Starts with `status: proposed` |

The prototype consolidation path currently applies configurable thresholds and conflict checks. These thresholds are implementation defaults for testing, not claims of proven business accuracy.

---

## Local storage

All prototype data is local, human-readable, and auditable.

```text
memory/
├── episodes.jsonl        # Append-only event log
├── candidates.json       # Pending candidate learnings
├── index.json            # Content-hash deduplication index
└── archive/              # Superseded or corrupted items
```

Storage controls include:

- atomic writes through `tempfile → fsync → os.replace`;
- SHA-256 content fingerprints for deduplication;
- secret redaction for API keys, tokens, and passwords;
- configurable storage directories;
- a read-only deployment guard;
- Git exclusion for local memory data.

---

## Configuration

Create an optional `.env` file:

```dotenv
INSTEP_STORAGE_DIR=
INSTEP_DEFAULT_SCOPE=project
INSTEP_LLM_BASE_URL=
INSTEP_LLM_API_KEY=
INSTEP_READ_ONLY=
```

The core package runs without an external LLM. Optional LLM enhancement uses a safe fallback when the configured service is unavailable.

---

## Testing

Run the test suite:

```bash
python -m pytest tests/ -q
```

Run a syntax check:

```bash
python -m compileall instep tests hooks
```

The repository currently contains 208 automated tests. Before publishing a release, rerun the suite in the target environment and retain the test output with the release artifacts.

Key scenarios include:

- one correction does not automatically generalize;
- irrelevant tasks return no guidance;
- conflicting evidence is surfaced;
- genuine exploration is not classified as avoidable rework;
- agent execution failure is not attributed to the user;
- insufficient review evidence produces no proposal;
- a proposal starts with `status: proposed`;
- rejected proposals are not repeatedly resurfaced;
- users can inspect, limit, disable, and delete learning;
- user and project boundaries remain isolated.

---

## Privacy and responsible AI

InStep is designed around bounded, inspectable learning.

- Local-first prototype storage
- Agent and project scope controls
- No cross-user analysis
- No employee profiling
- No capability, attitude, personality, or performance scoring
- No modification of root instruction files such as `AGENTS.md` or `CLAUDE.md`
- Auditable writes and human-readable records
- User-requested Collaboration Review
- Alternative explanations preserved before proposing a change

### Competition data statement

The competition demonstration uses simulated and sanitized data only. It contains no client data, non-authorized internal data, real employee collaboration logs, or identifiable personal information.

---

## Documentation

| Document | Purpose |
| --- | --- |
| [`SKILL.md`](SKILL.md) | Complete Skill definition and trigger behavior |
| [`AGENTS.md`](AGENTS.md) | Guidance for AI agents working in the repository |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System architecture |
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | Product vision and boundaries |
| [`docs/MEMORY_MODEL.md`](docs/MEMORY_MODEL.md) | Learning and storage model |
| [`docs/SAFETY_AND_PRIVACY.md`](docs/SAFETY_AND_PRIVACY.md) | Safety and privacy controls |
| [`docs/INTEGRATION_CONTRACT.md`](docs/INTEGRATION_CONTRACT.md) | Adapter integration contract |

---

## What InStep does not do

- It does not operate as a standalone SaaS product.
- It does not provide a general-purpose knowledge base or prompt library.
- It does not analyse users without an explicit workflow trigger.
- It does not create shared team memory in the current version.
- It does not train or fine-tune an underlying foundation model.
- It does not claim production readiness, proven accuracy, or measured time savings.

---

## Roadmap

1. **Private Alpha**  
   Validate capture, recall, controls, and failure behavior with simulated data.

2. **Controlled dogfooding**  
   Test whether relevant recall reduces repeated correction in bounded, approved scenarios.

3. **Task-type pilots**  
   Evaluate scope handling across writing, analysis, and project communication tasks.

4. **Governed Skill distribution**  
   Explore internal Skill catalog distribution subject to security, privacy, and AI governance review.

---

## License

MIT

---

<p align="center">
  <strong>InStep</strong><br>
  Let the experience from this task become the starting point for the next.
</p>
