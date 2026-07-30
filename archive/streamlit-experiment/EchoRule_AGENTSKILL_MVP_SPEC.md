# EchoRule｜回声规则 MVP — Coding Skill Specification

> **给 coding agent 的定位：** 你不是产品经理，不需要重新设计产品。你是一个执行型工程 Agent。你的任务是严格按照本文件，一步一步实现一个可本地运行、可测试、可演示的 EchoRule MVP。

---

## 0. 开场执行指令 / Agent Operating Instruction

请你完整阅读本文件后再开始写代码。

你需要把自己当成一个非常细心但不擅长猜测用户意图的初级工程师。不要自行扩展产品范围，不要添加未要求的功能，不要为了“看起来更高级”而引入复杂架构。你的目标是做出一个**简单、稳定、可运行、可验证**的本地 MVP。

如果遇到不明确的地方，请遵循以下原则：

1. 优先选择最简单、最稳定的实现方式；
2. 不要停下来问用户确认，除非项目完全无法继续；
3. 做出合理假设，并记录在 README.md 的 “Assumptions” 部分；
4. 每完成一个模块，立刻进行自查；
5. 如果代码报错，先自己 debug 并修复；
6. 最终必须交付一个可以运行的 Streamlit app；
7. 最终必须包含基础测试；
8. 最终必须对照 Acceptance Criteria 完成自检。

**不要把这个项目做成完整商业产品。只做 MVP。**

---

## 1. 产品名称

**EchoRule｜回声规则**

---

## 2. 产品口号

**让每一次修改，都在下一次交付中回响。**

---

## 3. 产品核心概念

EchoRule 是一个本地 AI 工作流 MVP，用于帮助用户把对 AI 输出的纠正，转化为下一次可复用的交付规则。

用户经常遇到这种情况：

- AI 很快生成了初稿；
- 但初稿太虚、太模板、太像 AI；
- 用户需要反复说“不对，不是这个意思”；
- 当前稿子改好了，但下次 AI 又犯同样的错。

EchoRule 要解决的问题是：

> **先把当前这版改好，再把这次纠错背后的交付标准沉淀成下次可复用的规则。**

核心工作流：

```text
Fix current draft → Extract quality rules → Save rules → Reuse rules next time
```

中文理解：

```text
修复当前稿件 → 提炼质量守卫规则 → 保存规则 → 下次任务复用
```

---

## 4. MVP 范围

第一版只做一个**本地 Streamlit Web App**。

不要接真实 LLM API。  
不要做浏览器插件。  
不要做登录系统。  
不要做后台监控。  
不要做团队协作。  
不要做文件上传。  
不要做数据库。

第一版使用**确定性的 keyword-based mock generator** 来模拟 AI 规则生成能力。

MVP 的目标不是证明 AI 改写质量完美，而是证明完整用户流程成立：

1. 用户粘贴当前不满意的 AI 输出；
2. 用户粘贴纠正意见；
3. 系统生成修复版本；
4. 系统提炼候选质量规则；
5. 用户保存规则；
6. 下次新任务可以加载相关规则。

---

## 5. 技术选择

使用：

- Python 3.10+
- Streamlit
- pytest
- JSON file storage

不要使用：

- 外部数据库
- 云服务
- API key
- LangChain
- LlamaIndex
- 复杂 agent framework
- 前后端分离框架
- Docker

---

## 6. 项目文件结构

请创建以下文件结构：

```text
echorule-mvp/
├── README.md
├── AGENT_TASK.md
├── app.py
├── rules.json
├── requirements.txt
├── sample_inputs/
│   ├── sample_bad_output.txt
│   └── sample_correction.txt
├── utils/
│   ├── __init__.py
│   ├── rule_engine.py
│   ├── storage.py
│   └── templates.py
└── tests/
    ├── __init__.py
    └── test_rule_engine.py
```

说明：

- `app.py`：Streamlit 主应用；
- `rules.json`：本地规则库；
- `utils/rule_engine.py`：生成修复版本和候选规则；
- `utils/storage.py`：读取、保存、删除规则；
- `utils/templates.py`：生成 prompt patch、checklist、starting prompt；
- `tests/test_rule_engine.py`：基础测试；
- `sample_inputs/`：演示用样例输入。

---

## 7. Requirements 文件

创建 `requirements.txt`：

```text
streamlit>=1.32.0
pytest>=8.0.0
```

不要加入不必要依赖。

---

## 8. UI 总体要求

使用 Streamlit 创建一个简单、清晰、稳定的界面。

页面标题：

```text
EchoRule｜回声规则
```

页面副标题：

```text
让每一次修改，都在下一次交付中回响。
```

页面说明：

```text
Paste an unsatisfactory AI output and your correction feedback. EchoRule will help fix the current draft, extract reusable quality guardrail rules, and let you reuse them next time.
```

界面必须包含 3 个 Tabs：

1. `Fix Current Draft`
2. `Rule Library`
3. `Start New Task`

---

## 9. Tab 1 — Fix Current Draft

### 9.1 功能目标

这个 Tab 是 MVP 的主流程。

用户输入当前不满意的 AI 输出和纠正意见。系统生成：

1. 修复后的版本；
2. 修改依据；
3. 候选质量守卫规则；
4. 下次启动 Prompt Patch；
5. 提交前 Checklist。

---

### 9.2 输入区域

需要包含以下输入字段：

#### Field 1: Task Type

类型：`st.text_input`

Label：

```text
Task Type
```

Placeholder：

```text
例如：正式作品说明材料 / 客户邮件 / 项目 proposal / 审计底稿说明
```

默认值：

```text
正式作品说明材料
```

---

#### Field 2: Current AI Output

类型：`st.text_area`

Label：

```text
Current AI Output
```

Height：250

Placeholder：

```text
Paste the current unsatisfactory AI output here...
```

---

#### Field 3: User Correction Feedback

类型：`st.text_area`

Label：

```text
Your Correction Feedback
```

Height：180

Placeholder：

```text
例如：这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。请改得更像正式作品说明材料。
```

---

### 9.3 按钮

Button：

```text
Generate Fix & Rules
```

点击后调用：

```python
generate_fix_and_rules(task_type, current_output, correction_feedback)
```

---

### 9.4 空值校验

如果 `current_output` 为空：

```text
Please paste the current AI output first.
```

如果 `correction_feedback` 为空：

```text
Please provide correction feedback first.
```

不要让 app crash。

---

### 9.5 输出区域

生成后依次展示以下 sections。

#### Section 1: Revised Version

标题：

```text
1. Revised Version
```

展示 `result["revised_version"]`。

使用 `st.text_area` 或 `st.markdown` 均可。推荐用 `st.text_area`，方便复制。

---

#### Section 2: Revision Rationale

标题：

```text
2. Revision Rationale
```

展示 `result["revision_rationale"]`，用 bullet list。

---

#### Section 3: Candidate Quality Guardrail Rules

标题：

```text
3. Candidate Quality Guardrail Rules
```

对每条 rule 用 `st.expander` 展示：

- Rule name
- Task type
- Trigger condition
- Rule content
- Not applicable scenario
- Source feedback

---

#### Section 4: Next-Time Prompt Patch

标题：

```text
4. Next-Time Prompt Patch
```

展示 `result["prompt_patch"]`。

---

#### Section 5: Pre-Delivery Checklist

标题：

```text
5. Pre-Delivery Checklist
```

展示 `result["checklist"]`，用 checkbox 或 bullet list。

MVP 中不需要真的保存 checklist 状态。

---

### 9.6 保存按钮

Button：

```text
Save Candidate Rules
```

点击后调用：

```python
add_rules(result["candidate_rules"])
```

成功后显示：

```text
Candidate rules saved successfully.
```

如果没有 candidate rules，显示：

```text
No candidate rules to save.
```

---

## 10. Tab 2 — Rule Library

### 10.1 功能目标

展示已保存的规则，允许用户删除规则，并导出 Markdown。

---

### 10.2 加载规则

进入 Tab 时调用：

```python
rules = load_rules()
```

如果没有规则，显示：

```text
No saved rules yet. Generate and save rules from the Fix Current Draft tab.
```

---

### 10.3 展示规则

每条规则用 `st.expander` 展示。

Expander 标题格式：

```text
[Task Type] Rule Name
```

例如：

```text
[正式作品说明材料] 避免 AI 腔和模板化表达
```

Expander 内容展示：

- Rule ID
- Rule name
- Task type
- Trigger condition
- Rule content
- Not applicable scenario
- Source feedback
- Created at
- Usage count
- Status

---

### 10.4 删除规则

每条规则下方有按钮：

```text
Delete this rule
```

点击后调用：

```python
delete_rule(rule_id)
```

删除后显示：

```text
Rule deleted. Please refresh or rerun the app if needed.
```

如果可以实现 `st.rerun()`，删除后自动 rerun。

---

### 10.5 导出 Markdown

Button：

```text
Export Rules as Markdown
```

点击后调用：

```python
export_rules_markdown()
```

然后用 `st.download_button` 提供下载。

文件名：

```text
echorule_rules_export.md
```

---

## 11. Tab 3 — Start New Task

### 11.1 功能目标

用户开始新任务时，加载可能相关的历史规则，并生成一个 suggested starting prompt。

---

### 11.2 输入字段

#### Field 1: New Task Type

类型：`st.text_input`

Label：

```text
New Task Type
```

Placeholder：

```text
例如：正式作品说明材料
```

---

#### Field 2: New Task Description

类型：`st.text_area`

Label：

```text
New Task Description
```

Height：180

Placeholder：

```text
Describe what you want to create next...
```

---

### 11.3 按钮

Button：

```text
Load Relevant Rules
```

---

### 11.4 匹配逻辑

MVP 不做复杂语义搜索。

匹配规则：

1. 加载所有 `status == "active"` 的规则；
2. 如果 `new_task_type` 非空，优先匹配 `rule["task_type"]` 中包含 `new_task_type`，或 `new_task_type` 中包含 `rule["task_type"]` 的规则；
3. 如果没有匹配，则显示所有 active rules，并提示用户手动 review；
4. 不要使用 embeddings；
5. 不要调用外部 API。

---

### 11.5 输出内容

输出三个 sections：

#### Section 1: Matched Rules

展示匹配到的规则。

#### Section 2: Combined Prompt Patch

调用：

```python
build_prompt_patch(matched_rules, new_task_type)
```

#### Section 3: Suggested Starting Prompt

调用：

```python
build_starting_prompt(task_description, matched_rules)
```

---

## 12. Rule JSON Schema

每条规则必须使用以下结构：

```json
{
  "id": "unique string",
  "rule_name": "string",
  "task_type": "string",
  "trigger_condition": "string",
  "rule_content": "string",
  "not_applicable_scenario": "string",
  "source_feedback": "string",
  "created_at": "ISO datetime string",
  "usage_count": 0,
  "status": "active"
}
```

字段说明：

- `id`：唯一 ID，可用 uuid4；
- `rule_name`：规则名称；
- `task_type`：任务类型；
- `trigger_condition`：什么时候触发该规则；
- `rule_content`：规则内容，必须具体可执行；
- `not_applicable_scenario`：不适用场景，避免过度泛化；
- `source_feedback`：用户原始纠正意见；
- `created_at`：创建时间；
- `usage_count`：使用次数，默认 0；
- `status`：默认 active。

---

## 13. utils/rule_engine.py 实现说明

创建函数：

```python
def generate_fix_and_rules(task_type, current_output, correction_feedback):
    pass
```

返回结构：

```python
{
    "revised_version": "...",
    "revision_rationale": ["...", "..."],
    "candidate_rules": [rule_dict_1, rule_dict_2],
    "prompt_patch": "...",
    "checklist": ["...", "..."]
}
```

---

### 13.1 输入清洗

函数开头应处理 None 和空字符串：

- 如果 `task_type` 为空，使用 `"General Task"`；
- 如果 `current_output` 为空，使用空字符串；
- 如果 `correction_feedback` 为空，使用空字符串。

不要因为空值报错。

---

### 13.2 Keyword-based Rule Generation

根据 correction feedback 生成规则。

#### Rule Group 1: 内容太虚 / 痛点不具体

如果 feedback 包含任一关键词：

```text
太虚
空泛
不具体
痛点不痛
没有故事感
```

生成规则：

```text
Rule name: 避免空泛表达，先写真实场景
Rule content: 在正式材料中，先描述具体工作摩擦和真实业务场景，再介绍功能和价值，避免直接堆抽象概念。
Trigger condition: 用户要求内容更具体、有故事感、痛点更抓人。
Not applicable scenario: 仅需快速列功能清单的内部草稿。
```

---

#### Rule Group 2: 太 AI / 模板化

如果 feedback 包含任一关键词：

```text
太 AI
AI味
模板
不像人话
corporate
机器人
```

生成规则：

```text
Rule name: 避免 AI 腔和模板化表达
Rule content: 避免使用“赋能”“闭环”“智能化”“全面提升”“打造”等空泛词，优先使用自然、具体、像真实工作者会说的话。
Trigger condition: 用户要求文案自然、有活人感、不要模板化。
Not applicable scenario: 需要高度正式、制度化表达的政策文件。
```

---

#### Rule Group 3: 格式 / 结构 / 逻辑

如果 feedback 包含任一关键词：

```text
格式
结构
顺序
逻辑
框架
章节
```

生成规则：

```text
Rule name: 起草前先确认交付结构
Rule content: 在生成正式材料前，先确认受众、用途、输出格式、章节结构和是否需要中英双语。
Trigger condition: 用户指出结构不对、格式不对、逻辑不顺。
Not applicable scenario: 用户明确要求自由发散或头脑风暴。
```

---

#### Rule Group 4: 正式提交 / 比赛 / 评审

如果 feedback 包含任一关键词：

```text
正式
提交
比赛
评审
作品说明
申报
提案
```

生成规则：

```text
Rule name: 正式提交材料必须完整呈现业务价值
Rule content: 正式提交材料应包含背景、业务场景、痛点、主要功能、使用工具、数据来源、预期价值和推广可能。
Trigger condition: 用户要求用于正式提交、比赛、评审、申报或作品说明。
Not applicable scenario: 仅用于个人记录或临时讨论。
```

---

#### Rule Group 5: 中英文夹杂

如果 feedback 包含任一关键词：

```text
中英文夹杂
不要英文
中文为主
英文太多
```

生成规则：

```text
Rule name: 中文正式材料应保持中文主叙事
Rule content: 除必要术语、产品名或口号外，正式中文材料应保持中文主叙事，避免无必要的中英文夹杂。
Trigger condition: 用户要求中文表达自然、不要中英文混杂。
Not applicable scenario: 双语提案、英文评审材料或需要保留英文术语的技术文档。
```

---

#### Fallback Rule

如果没有任何关键词匹配，生成一条 fallback rule：

```text
Rule name: 根据本次纠正形成的临时质量规则
Rule content: 根据用户纠正意见调整当前输出，并在下次类似任务开始前先询问用户是否沿用该标准。
Trigger condition: 用户对 AI 输出表达不满意但未提供明确分类。
Not applicable scenario: 用户明确表示这只是一次性要求。
```

---

### 13.3 Rule 去重

如果多个关键词命中同一个 rule group，只生成一条规则。

不要重复生成同名规则。

---

### 13.4 Revised Version 生成逻辑

MVP 不需要完美重写，但必须比原文更像一个“被修复的版本”。

如果 current output 非空，生成格式：

```text
【修复后版本】

基于你的纠正意见，我将原内容调整为更具体、自然、适合交付的表达：

[根据 correction feedback 生成一段说明]

原始内容的核心意思是：
[current_output]

建议改写方向：
- 先呈现真实业务场景；
- 避免空泛或模板化表达；
- 保持结构清晰；
- 对正式提交材料补充背景、场景、功能和价值。
```

如果 current output 为空，生成：

```text
请先提供当前 AI 输出。EchoRule 需要基于原始版本和纠正意见来生成修复稿。
```

注意：不要假装这是完美成稿。MVP 可以明确说这是 workflow testing draft。

---

### 13.5 Revision Rationale 生成逻辑

根据命中的规则生成 rationale。

例如：

- 如果命中“太虚”：加入 `将抽象描述改为更具体的业务场景表达。`
- 如果命中“太 AI”：加入 `减少模板化和 AI 腔表达，增强自然语言感。`
- 如果命中“正式提交”：加入 `补充正式材料所需的背景、场景、功能和价值结构。`

如果没有命中：

```text
根据用户纠正意见生成临时质量规则，供本次修改和下次参考。
```

---

### 13.6 Prompt Patch 生成逻辑

Prompt Patch 格式：

```text
下次处理类似任务时，请先遵循以下质量守卫规则：

1. [rule_content]
2. [rule_content]

在开始写作前，请先确认：
- 目标受众是谁；
- 这是正式提交还是内部讨论；
- 需要中文、英文还是双语；
- 是否需要故事感或真实业务场景；
- 最终交付格式是什么。
```

---

### 13.7 Checklist 生成逻辑

根据规则生成 checklist。

基础 checklist 至少包含：

```text
是否先说明真实业务场景？
是否避免空泛、模板化、AI 腔表达？
是否符合目标受众和正式程度？
是否结构清晰，方便直接交付？
是否避免不必要的中英文夹杂？
```

如果有特定规则，可以追加相关检查项。

---

## 14. utils/storage.py 实现说明

创建以下函数：

```python
def load_rules():
    pass

def save_rules(rules):
    pass

def add_rules(new_rules):
    pass

def delete_rule(rule_id):
    pass

def export_rules_markdown():
    pass
```

---

### 14.1 rules.json 路径

使用项目根目录下的：

```text
rules.json
```

如果文件不存在，自动创建，内容为：

```json
[]
```

---

### 14.2 load_rules()

要求：

- 如果 `rules.json` 不存在，创建空文件并返回 `[]`；
- 如果 JSON 读取失败，返回 `[]`，不要 crash；
- 返回 list。

---

### 14.3 save_rules(rules)

要求：

- 将 rules 保存为 JSON；
- 使用 `ensure_ascii=False`；
- 使用 `indent=2`；
- 如果传入不是 list，应保存空 list 或做安全处理。

---

### 14.4 add_rules(new_rules)

要求：

- 加载现有 rules；
- 将 new_rules append 进去；
- 如果 new_rules 为空，不改变文件；
- 保存后返回合并后的 rules。

---

### 14.5 delete_rule(rule_id)

要求：

- 删除 id 匹配的规则；
- 保存剩余规则；
- 返回 True/False 表示是否删除成功。

---

### 14.6 export_rules_markdown()

返回 markdown string。

格式：

```markdown
# EchoRule Saved Rules

## 1. Rule Name

- Task type: ...
- Trigger condition: ...
- Rule content: ...
- Not applicable scenario: ...
- Created at: ...
```

如果没有规则，返回：

```markdown
# EchoRule Saved Rules

No saved rules yet.
```

---

## 15. utils/templates.py 实现说明

创建以下函数：

```python
def build_prompt_patch(rules, task_type=""):
    pass

def build_checklist(rules):
    pass

def build_starting_prompt(task_description, matched_rules):
    pass
```

---

### 15.1 build_prompt_patch(rules, task_type)

输入 rules list。

输出 string。

如果 rules 为空：

```text
No saved rules matched this task. Please proceed with normal drafting and consider saving useful corrections afterward.
```

如果有 rules：

```text
For this task type: [task_type], please apply the following EchoRule quality guardrails:

1. [rule_content]
2. [rule_content]

Before drafting, confirm audience, purpose, format, tone, and whether this is for formal submission.
```

---

### 15.2 build_checklist(rules)

输入 rules list。

输出 list of strings。

基础 checklist：

```text
Confirm the target audience.
Confirm whether this is formal submission or internal discussion.
Avoid vague and generic wording.
Check whether the structure matches the expected deliverable.
Review whether any saved EchoRule guardrail should apply.
```

如果有 rules，把每条 rule_content 转成：

```text
Check: [rule_content]
```

---

### 15.3 build_starting_prompt(task_description, matched_rules)

输出一个可复制的 starting prompt。

格式：

```text
I am starting a new task:
[task_description]

Please apply these EchoRule quality guardrails:
1. ...
2. ...

Before drafting, ask clarifying questions if audience, format, tone, or submission context is unclear.
Then produce a clear, practical, delivery-ready draft.
```

如果没有 matched rules：

```text
I am starting a new task:
[task_description]

No saved EchoRule rules matched this task. Please first clarify audience, format, tone, and submission context, then produce a practical draft.
```

---

## 16. sample_inputs 文件

### 16.1 sample_bad_output.txt

创建内容：

```text
本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。
```

### 16.2 sample_correction.txt

创建内容：

```text
这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。请改得更像正式作品说明材料，不要中英文夹杂。
```

---

## 17. tests/test_rule_engine.py

至少创建以下测试。

### Test 1

输入 feedback 包含 `太虚`。

期望 candidate_rules 中包含：

```text
避免空泛表达，先写真实场景
```

### Test 2

输入 feedback 包含 `太 AI`。

期望 candidate_rules 中包含：

```text
避免 AI 腔和模板化表达
```

### Test 3

输入 feedback 包含 `正式提交`。

期望 candidate_rules 中包含：

```text
正式提交材料必须完整呈现业务价值
```

### Test 4

输入 feedback 包含 `中英文夹杂`。

期望 candidate_rules 中包含：

```text
中文正式材料应保持中文主叙事
```

### Test 5

空 feedback 不应 crash。

期望返回 dict，并包含 fallback rule。

### Test 6

返回 dict 必须包含以下 keys：

```text
revised_version
revision_rationale
candidate_rules
prompt_patch
checklist
```

---

## 18. README.md 要求

README 必须包含以下章节：

```markdown
# EchoRule｜回声规则 MVP

## What is EchoRule?
## MVP Scope
## Features
## File Structure
## Installation
## How to Run
## How to Test
## What is Included
## What is Not Included
## Assumptions
## Known Limitations
## Next Possible Improvements
```

### Installation 示例

```bash
pip install -r requirements.txt
```

### Run 示例

```bash
streamlit run app.py
```

### Test 示例

```bash
pytest
```

---

## 19. app.py 实现建议

`app.py` 应该保持简单。

建议结构：

```python
import streamlit as st
from utils.rule_engine import generate_fix_and_rules
from utils.storage import load_rules, add_rules, delete_rule, export_rules_markdown
from utils.templates import build_prompt_patch, build_starting_prompt

st.set_page_config(page_title="EchoRule｜回声规则", layout="wide")

st.title("EchoRule｜回声规则")
st.caption("让每一次修改，都在下一次交付中回响。")

tab1, tab2, tab3 = st.tabs(["Fix Current Draft", "Rule Library", "Start New Task"])

with tab1:
    ...

with tab2:
    ...

with tab3:
    ...
```

不要把所有逻辑都塞进 app.py。核心逻辑应放在 utils 中。

---

## 20. Start New Task 匹配函数建议

可以在 app.py 中写一个简单 helper：

```python
def match_rules(rules, new_task_type):
    active_rules = [r for r in rules if r.get("status") == "active"]
    if not new_task_type:
        return active_rules
    matched = []
    for rule in active_rules:
        rt = rule.get("task_type", "")
        if new_task_type in rt or rt in new_task_type:
            matched.append(rule)
    return matched if matched else active_rules
```

MVP 接受这种简单匹配。

---

## 21. 视觉风格要求

保持简洁、专业、干净。

允许使用：

- `st.info`
- `st.warning`
- `st.success`
- `st.expander`
- `st.download_button`
- `st.text_area`
- `st.button`

不要做：

- 复杂 CSS
- 动画
- 过度设计
- 图表
- dashboard

---

## 22. 错误处理要求

必须处理：

1. `rules.json` 不存在；
2. `rules.json` 内容损坏；
3. 输入为空；
4. candidate_rules 为空；
5. 删除不存在的 rule_id；
6. 导出空规则库。

遇到这些情况不要 crash。

---

## 23. 不要构建的内容

MVP 严禁构建以下内容：

- 登录系统；
- 云数据库；
- 用户认证；
- Chrome 插件；
- 后台监控用户对话；
- 自动读取 ChatGPT / Claude；
- 文件上传；
- 截图 OCR；
- 语音识别；
- manager feedback 多模态解析；
- 团队协作；
- 付款系统；
- 部署脚本；
- 复杂 dashboard；
- 复杂语义搜索；
- 任何本文件没有要求的功能。

---

## 24. Acceptance Criteria

只有满足以下全部条件，MVP 才算完成：

1. 用户可以运行：

```bash
streamlit run app.py
```

2. App 有三个 tabs：
   - Fix Current Draft
   - Rule Library
   - Start New Task

3. 用户可以输入：
   - task type
   - current AI output
   - correction feedback

4. 用户可以生成：
   - revised version
   - revision rationale
   - candidate quality guardrail rules
   - prompt patch
   - checklist

5. 用户可以保存 candidate rules 到 `rules.json`。

6. 用户可以在 Rule Library 查看已保存规则。

7. 用户可以删除规则。

8. 用户可以导出规则为 Markdown。

9. 用户可以在 Start New Task 中加载相关规则。

10. 如果 `rules.json` 不存在，app 会自动创建。

11. 空输入不会导致 app crash。

12. README.md 说明如何安装、运行和测试。

13. tests 至少覆盖 rule generation 的核心逻辑。

14. 不需要外部数据库。

15. 不需要登录。

16. 不需要真实 LLM API。

17. 不包含后台监控。

18. 不包含 Chrome 插件。

---

## 25. Autonomous Work Loop

你必须按照以下循环执行：

1. 完整阅读本文件；
2. 创建项目结构；
3. 创建 requirements.txt；
4. 创建 sample inputs；
5. 实现 storage.py；
6. 实现 templates.py；
7. 实现 rule_engine.py；
8. 实现 app.py；
9. 编写 tests；
10. 编写 README；
11. 运行 syntax check；
12. 运行 pytest；
13. 如果失败，修复错误；
14. 再次运行测试；
15. 对照 Acceptance Criteria 自查；
16. 如果有缺漏，补齐；
17. 最终输出完成总结。

不要跳步骤。

---

## 26. Final Response Format

完成后，你的最终回复必须包含：

```markdown
# EchoRule MVP Build Summary

## What was built

## How to run

## How to test

## Test results

## Assumptions made

## Known limitations

## Acceptance criteria checklist
```

Acceptance criteria checklist 应该逐项标注：

```text
[x] Completed
[ ] Not completed
```

如果有未完成项，必须说明原因。

---

## 27. 最重要的提醒

不要追求聪明。  
不要追求复杂。  
不要扩展范围。  
不要设计新产品。  
不要问用户确认。  
不要中途停止。  

先做出一个能跑、能保存规则、能复用规则的本地 MVP。

**EchoRule 的第一版成功标准不是“AI 写得多好”，而是“用户流程是否完整跑通”。**
