"""
EchoRule - Internationalization Module
Supports Chinese (zh) and English (en) switching.
"""

_TEXTS = {
    "zh": {
        # Page
        "page_title": "EchoRule｜回声规则",
        "slogan": "让每一次修改，都在下一次交付中回响。",

        # Header badges
        "badge_mvp": "MVP 模拟",
        "badge_local": "本地规则",
        "badge_monitor": "无后台监控",

        # Tabs
        "tab_capture": "从对话中捕捉",
        "tab_memory": "回声规则记忆",
        "tab_start": "以回声规则开始",

        # Left panel - Capture
        "left_title": "模拟 AI 对话",
        "left_desc": "此框架模拟 AI 协作场景。在 MVP 中，输入示例体验 EchoRule 如何捕捉规则。",
        "ai_draft_label": "AI 草稿",
        "ai_draft_desc": "未能达到交付标准的草稿。",
        "ai_draft_placeholder": "示例：本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。",
        "human_correction_label": "人工纠正",
        "human_correction_desc": "揭示你隐藏交付标准的纠正。",
        "human_correction_placeholder": "示例：这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。请改得更像正式作品说明材料。",
        "task_context_label": "任务上下文",
        "task_context_desc": "仅用于决定此规则应在何时回响。",
        "task_context_value": "正式作品说明材料",
        "task_context_placeholder": "正式作品说明材料 / 客户邮件 / 提案",
        "btn_capture": "修复草稿并捕捉回声规则",
        "btn_capture_caption": "先修复当前草稿，再保存有用的标准供下次使用。",
        "error_no_draft": "请先模拟一个 AI 草稿。",
        "error_no_correction": "请先模拟一个人工纠正。",
        "spinner_capturing": "正在从此纠正中捕捉回声规则...",

        # Right panel - Capture
        "right_title": "回声规则捕捉面板",
        "right_desc": "下次应该回响什么？",
        "empty_state_title": "尚未捕捉到回声规则。",
        "empty_state_desc": "捕捉到纠正后，EchoRule 将显示：修复后的草稿、隐藏的交付标准、候选回声规则、下次提示补丁。",
        "repaired_draft": "修复后的草稿",
        "hidden_standard": "隐藏的交付标准",
        "hidden_standard_desc": "这次纠正揭示了你真正的交付标准。",
        "candidate_rules": "候选回声规则",
        "rule_when": "何时应该回响",
        "rule_content": "规则",
        "rule_not_applicable": "不适用场景",
        "btn_save": "保存回声规则供下次使用",
        "save_success": "已保存。当类似任务开始时，这些规则可以回响。",
        "save_warning": "没有规则可保存。",
        "prompt_patch": "下次提示补丁",
        "prompt_patch_desc": "这模拟了 EchoRule 在下次类似任务前会加载的内容。",

        # Tab 2 - Memory
        "memory_title": "回声规则记忆",
        "memory_desc": "从真实纠正中捕捉的规则。这些不是通用偏好，而是从纠正时刻捕捉的交付标准。",
        "memory_empty_title": "尚未保存回声规则。",
        "memory_empty_desc": "从 AI 协作时刻捕捉回声规则。它们将作为你的个人交付标准显示在这里。",
        "btn_export": "导出规则为 Markdown",
        "source_correction": "来源纠正",
        "btn_delete": "删除",
        "delete_success": "规则已删除。",

        # Tab 3 - Start
        "start_title": "以回声规则开始新任务",
        "start_desc": "模拟 EchoRule 在类似任务开始前加载相关护栏的方式。过往纠正为你的新任务回响。",
        "new_task_title": "新任务",
        "new_task_desc": "让过往纠正为此任务回响。",
        "task_type_label": "任务类型",
        "task_type_placeholder": "例如：正式作品说明材料",
        "task_desc_label": "任务描述",
        "task_desc_placeholder": "描述你接下来想创建的内容...",
        "btn_load": "让过往纠正回响",
        "match_no_exact": "尚未有精确匹配。你仍可以手动查看活跃的回声规则。",
        "activated_rules": "已激活的回声规则",
        "no_matching": "未找到匹配的规则。",
        "suggested_prompt": "建议的起始提示",
        "suggested_prompt_desc": "将此复制到你的 AI 对话中以立即激活护栏。",

        # Tab 3 empty state
        "start_empty_title": "输入新任务详情",
        "start_empty_desc": "EchoRule 会从你过往工作中找到相关纠正并应用。",

        # Language toggle
        "lang_toggle": "EN",
        "theme_toggle_dark": "深色",
        "theme_toggle_light": "浅色",
    },
    "en": {
        # Page
        "page_title": "EchoRule",
        "slogan": "Every correction echoes in the next delivery.",

        # Header badges
        "badge_mvp": "MVP simulation",
        "badge_local": "Local rules",
        "badge_monitor": "No monitoring",

        # Tabs
        "tab_capture": "Capture from Conversation",
        "tab_memory": "EchoRule Memory",
        "tab_start": "Start with EchoRules",

        # Left panel - Capture
        "left_title": "Simulated AI Conversation",
        "left_desc": "This frame simulates an AI collaboration. For MVP, type examples to experience how EchoRule captures rules.",
        "ai_draft_label": "AI Draft",
        "ai_draft_desc": "The draft that failed your delivery standard.",
        "ai_draft_placeholder": "Example: This tool empowers knowledge workers through intelligent capabilities, creating efficient closed loops for comprehensive improvement.",
        "human_correction_label": "Human Correction",
        "human_correction_desc": "The correction that reveals your hidden delivery standard.",
        "human_correction_placeholder": "Example: This sounds too AI-generated and vague. The pain points aren't real. Please make it read like a formal project description.",
        "task_context_label": "Task Context",
        "task_context_desc": "Used only to decide when this rule should echo back.",
        "task_context_value": "Formal Project Description",
        "task_context_placeholder": "Formal project description / Client email / Proposal",
        "btn_capture": "Repair Draft & Capture EchoRule",
        "btn_capture_caption": "First repair the current draft, then save the useful standard for next time.",
        "error_no_draft": "Please simulate an AI draft first.",
        "error_no_correction": "Please simulate a human correction.",
        "spinner_capturing": "Capturing EchoRule from this correction...",

        # Right panel - Capture
        "right_title": "EchoRule Capture Panel",
        "right_desc": "What should echo back next time?",
        "empty_state_title": "No EchoRule captured yet.",
        "empty_state_desc": "When a correction is captured, EchoRule will show: repaired draft, hidden delivery standard, candidate EchoRules, next-time prompt patch.",
        "repaired_draft": "Repaired Draft",
        "hidden_standard": "Hidden Delivery Standard",
        "hidden_standard_desc": "What this correction revealed about your true delivery standard.",
        "candidate_rules": "Candidate EchoRules",
        "rule_when": "When this should echo back",
        "rule_content": "Rule",
        "rule_not_applicable": "Do not use when",
        "btn_save": "Save EchoRules for Next Time",
        "save_success": "Saved. These rules can echo back when a similar task starts.",
        "save_warning": "No rules to save.",
        "prompt_patch": "Next-Time Prompt Patch",
        "prompt_patch_desc": "This simulates what EchoRule would load before a similar task next time.",

        # Tab 2 - Memory
        "memory_title": "EchoRule Memory",
        "memory_desc": "Rules captured from real corrections. These are not generic preferences. They are delivery standards captured from correction moments.",
        "memory_empty_title": "No saved EchoRules yet.",
        "memory_empty_desc": "Capture EchoRules from AI collaboration moments. They will appear here as your personal delivery standards.",
        "btn_export": "Export Rules as Markdown",
        "source_correction": "Source correction",
        "btn_delete": "Delete",
        "delete_success": "Rule deleted.",

        # Tab 3 - Start
        "start_title": "Start a New Task with EchoRules",
        "start_desc": "Simulate how EchoRule loads relevant guardrails before a similar task starts. Previous corrections echoing back for your new task.",
        "new_task_title": "New Task",
        "new_task_desc": "Let previous corrections echo back for this task.",
        "task_type_label": "Task Type",
        "task_type_placeholder": "e.g., Formal project description",
        "task_desc_label": "Task Description",
        "task_desc_placeholder": "Describe what you want to create next...",
        "btn_load": "Let Previous Corrections Echo Back",
        "match_no_exact": "No exact match yet. You can still review active EchoRules manually.",
        "activated_rules": "Activated EchoRules",
        "no_matching": "No matching rules found.",
        "suggested_prompt": "Suggested Starting Prompt",
        "suggested_prompt_desc": "Copy this to your AI conversation to activate guardrails immediately.",

        # Tab 3 empty state
        "start_empty_title": "Enter your new task details",
        "start_empty_desc": "EchoRule will find relevant corrections from your past work and apply them.",

        # Language toggle
        "lang_toggle": "中文",
        "theme_toggle_dark": "Dark",
        "theme_toggle_light": "Light",
    }
}


def get_text(lang: str, key: str) -> str:
    """Get text by language and key. Falls back to English if key missing."""
    return _TEXTS.get(lang, _TEXTS["en"]).get(key, _TEXTS["en"].get(key, key))


def t(key: str) -> str:
    """Shorthand to get text using session state language. Must be called after streamlit import."""
    import streamlit as st
    lang = st.session_state.get("language", "zh")
    return get_text(lang, key)
