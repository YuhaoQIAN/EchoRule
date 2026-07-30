# EchoRule｜回声规则 — Modern UI Skill Addendum

> Use this file together with `EchoRule_AGENTSKILL_MVP_SPEC.md`.
>
> This addendum overrides the original UI style requirements. The product logic, MVP scope, data schema, and acceptance criteria remain unchanged.

---

## 0. Purpose of This Addendum

The EchoRule MVP must not look like an old internal admin tool.

It should feel like a modern AI product:

- clean;
- calm;
- futuristic but not noisy;
- professional enough for enterprise users;
- lightweight enough for an MVP demo;
- visually polished enough for a product presentation.

Do not overbuild.  
Do not add unnecessary features.  
Do not introduce heavy UI frameworks.  
Use Streamlit plus carefully written CSS.

---

## 1. Agent Role for UI Work

You are still an execution-focused coding agent.

You are not allowed to redesign the product workflow.  
You are not allowed to add extra product features.  
Your only UI task is to make the existing EchoRule MVP feel modern, polished, and demo-ready.

If you find UI inspiration files in the local folder below, you may read them and extract visual ideas only:

```text
C:\Users\UD378ME\OneDrive - EY\Desktop\CAAIC\Skill\skills
```

Important rules for using that folder:

1. If the folder exists, inspect file names and relevant README / skill files.
2. Do not blindly copy large chunks of code.
3. Extract only reusable UI principles, such as layout, spacing, card style, color usage, typography, and interaction patterns.
4. If the folder is not accessible, continue with this UI addendum and do not stop.
5. Document any UI inspiration used in `README.md` under `UI Notes`.

---

## 2. Visual Direction

EchoRule should feel like:

```text
A modern AI workspace for turning corrections into reusable delivery rules.
```

Keywords:

- AI workspace
- quality guardrails
- delivery intelligence
- modern rule engine
- calm productivity
- premium enterprise tool

Avoid:

- default plain Streamlit look;
- old dashboard style;
- dense forms with no hierarchy;
- grey table-heavy interface;
- rainbow colors;
- childish gradients;
- too many emojis;
- cluttered cards;
- unnecessary animations.

---

## 3. Recommended Color System

Use a dark-modern or light-modern hybrid style.

Preferred palette:

```text
Background: #0B1020 or #F8FAFC
Primary: #4F46E5
Secondary: #06B6D4
Accent: #A78BFA
Success: #10B981
Warning: #F59E0B
Danger: #EF4444
Text Dark: #0F172A
Text Light: #E5E7EB
Muted Text: #64748B
Card Background Light: rgba(255, 255, 255, 0.86)
Card Background Dark: rgba(15, 23, 42, 0.72)
Border: rgba(148, 163, 184, 0.25)
```

Use these colors consistently.

Do not use more than 2 primary accent colors on one screen.

---

## 4. Layout Principles

The app should have a strong product landing feel at the top, then a functional workspace below.

Use this structure:

```text
Hero Header
↓
Workflow Summary Cards
↓
Main Tabs
↓
Tab-specific Work Area
```

---

## 5. Hero Header Requirements

At the top of `app.py`, create a hero section using `st.markdown` with HTML/CSS.

Hero should include:

1. Product name:

```text
EchoRule｜回声规则
```

2. Short subtitle:

```text
让每一次修改，都在下一次交付中回响。
```

3. One-line product explanation:

```text
Turn AI corrections into reusable delivery guardrails.
```

4. Three small pills:

```text
Fix current draft
Extract guardrails
Reuse next time
```

Hero style:

- rounded corners;
- subtle gradient background;
- soft shadow;
- enough padding;
- not too tall;
- premium AI product feeling.

Example CSS direction:

```css
.hero {
  padding: 28px 32px;
  border-radius: 24px;
  background: radial-gradient(circle at top left, rgba(79,70,229,0.28), transparent 30%),
              linear-gradient(135deg, #0B1020 0%, #111827 45%, #1E1B4B 100%);
  border: 1px solid rgba(148, 163, 184, 0.22);
  box-shadow: 0 24px 70px rgba(15, 23, 42, 0.22);
  color: white;
}
```

---

## 6. Workflow Summary Cards

Below hero, add 4 small cards in columns:

1. `1. Fix`
   - Text: `Repair the current unsatisfactory draft.`

2. `2. Extract`
   - Text: `Find the hidden delivery standard behind the correction.`

3. `3. Save`
   - Text: `Store useful guardrails in a local rule library.`

4. `4. Reuse`
   - Text: `Load matched rules before the next similar task.`

Use `st.columns(4)`.

Each card should look modern:

- white or dark translucent background;
- rounded corners;
- light border;
- compact text;
- no heavy table style.

---

## 7. Tabs Style and Labels

Use the same three functional tabs, but make labels clearer:

```python
tab1, tab2, tab3 = st.tabs([
    "✨ Fix Current Draft",
    "🛡️ Rule Library",
    "🚀 Start New Task"
])
```

Emoji are allowed in tab labels only. Do not overuse emojis elsewhere.

---

## 8. Tab 1 UI — Fix Current Draft

Tab 1 is the core demo screen. It must feel like a focused AI workspace.

### 8.1 Layout

Use two columns:

```text
Left column: inputs
Right column: output preview / guidance
```

Recommended ratio:

```python
left, right = st.columns([1.05, 0.95])
```

Left column contains:

- Task Type
- Current AI Output
- Correction Feedback
- Generate button

Right column initially shows a modern info card:

```text
How EchoRule works
1. Paste the draft that feels wrong.
2. Tell EchoRule what is wrong.
3. Get a revised version and reusable guardrails.
```

After generation, right column shows output sections.

### 8.2 Inputs

Use clear labels and helper captions.

For `Task Type`, use placeholder:

```text
正式作品说明材料 / Client email / Proposal / Audit memo
```

For `Current AI Output`, use placeholder:

```text
Paste the AI output that feels wrong, too generic, too AI-like, or not delivery-ready.
```

For `Correction Feedback`, use placeholder:

```text
Example: 这个太 AI 了，也太虚了。痛点不痛，请改得更像正式提交材料。
```

### 8.3 Generate Button

The main button should be visually prominent.

Use:

```python
st.button("Generate Fix & Rules", type="primary", use_container_width=True)
```

### 8.4 Output Cards

Output sections should be displayed as cards, not raw plain blocks.

Cards:

1. Revised Version
2. Revision Rationale
3. Candidate Guardrail Rules
4. Next-Time Prompt Patch
5. Pre-Delivery Checklist

Each section should have:

- short heading;
- concise explanation;
- content block;
- enough spacing.

Use `st.expander` for candidate rules to reduce clutter.

### 8.5 Save Button

Use a secondary but visible button:

```python
st.button("Save Candidate Rules to Library", use_container_width=True)
```

After save:

```text
Saved. These rules can now echo back in your next similar task.
```

---

## 9. Tab 2 UI — Rule Library

This tab should not look like a database table.

It should feel like a curated personal rule library.

### 9.1 Empty State

If no rules exist, show a friendly modern empty state:

```text
No saved rules yet.

Once you fix a draft and save candidate rules, they will appear here as reusable delivery guardrails.
```

### 9.2 Rule Cards

Each rule should be shown as a card or expander.

Expander title:

```text
[Task Type] Rule Name
```

Inside each card, show fields in this order:

1. Rule content
2. Trigger condition
3. Not applicable scenario
4. Source feedback
5. Created at
6. Usage count
7. Status

Rule content should be visually emphasized.

### 9.3 Delete Button

Delete button should be clearly secondary and not visually aggressive.

Use:

```python
st.button("Delete rule", key=f"delete_{rule_id}")
```

### 9.4 Export Markdown

Place export button at the top or bottom:

```python
st.download_button("Export Rules as Markdown", ...)
```

---

## 10. Tab 3 UI — Start New Task

This tab should create the feeling of “AI remembers the useful things at the right moment”.

### 10.1 Layout

Use two columns:

```text
Left: new task input
Right: matched rules and suggested prompt
```

### 10.2 Input fields

- New Task Type
- New Task Description

### 10.3 Load Button

Use:

```python
st.button("Load Relevant Rules", type="primary", use_container_width=True)
```

### 10.4 Output

Show three cards:

1. Matched Rules
2. Combined Prompt Patch
3. Suggested Starting Prompt

If no exact match exists, display:

```text
No exact task-type match found. Showing active rules for manual review.
```

Do not make it sound like an error.

---

## 11. CSS Implementation Instructions

Create a helper function in `app.py`:

```python
def inject_custom_css():
    st.markdown("""
    <style>
    ...
    </style>
    """, unsafe_allow_html=True)
```

Call it immediately after `st.set_page_config()`.

CSS should style:

- main container spacing;
- hero section;
- pill tags;
- workflow cards;
- section cards;
- muted text;
- code-like output blocks if needed.

Do not rely on external CSS files.  
Do not load external fonts from the internet.

---

## 12. Suggested CSS Classes

Use these classes in `st.markdown` HTML blocks:

```text
.hero
.hero-title
.hero-subtitle
.hero-description
.pill-row
.pill
.workflow-card
.section-card
.muted
.rule-chip
```

---

## 13. CSS Quality Rules

The UI should pass this visual checklist:

- Enough white space;
- No cramped text;
- Clear hierarchy;
- Product name is memorable;
- Main CTA is obvious;
- Generated outputs are easy to scan;
- Rule library feels like reusable assets, not raw JSON;
- Start New Task feels like active recall, not search.

---

## 14. Do Not Break Functional Requirements

While improving UI, do not break any original acceptance criteria from `EchoRule_AGENTSKILL_MVP_SPEC.md`.

The app must still:

- generate candidate rules;
- save rules to `rules.json`;
- load saved rules;
- delete rules;
- export rules as markdown;
- load relevant rules for a new task;
- run locally with `streamlit run app.py`;
- pass tests.

---

## 15. Modern UI Acceptance Criteria

In addition to the original acceptance criteria, UI is complete only if:

1. The app has a visually polished hero section.
2. The app has 4 workflow cards under the hero section.
3. Tabs use modern labels with minimal emoji.
4. Tab 1 uses a two-column layout.
5. Tab 2 presents rules as cards or expanders, not raw JSON only.
6. Tab 3 presents matched rules and suggested prompt in readable sections.
7. The UI does not look like default plain Streamlit.
8. The UI does not introduce external dependencies beyond requirements.txt.
9. The UI remains professional and not childish.
10. Functional tests still pass.

---

## 16. README UI Notes

Add a section to README:

```markdown
## UI Notes

The MVP uses a modern Streamlit interface with a hero section, workflow cards, and card-based output sections.
The design goal is to make EchoRule feel like a lightweight AI workspace rather than a traditional admin dashboard.
No external UI framework or online font is required.
```

If inspiration files were read from the local skills folder, add:

```markdown
Some UI inspiration was reviewed from local skill files under:
C:\Users\UD378ME\OneDrive - EY\Desktop\CAAIC\Skill\skills

Only layout and visual principles were reused. No large code blocks were copied directly.
```

---

## 17. Final Instruction

Keep the product simple.  
Make the UI feel modern.  
Do not make the app look like an old form submission system.  
Do not sacrifice functionality for style.  
Do not add features outside the MVP.

The desired feeling is:

```text
A focused AI delivery workspace where corrections become reusable rules.
```
