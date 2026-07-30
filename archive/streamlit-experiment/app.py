"""EchoRule v1 local-first workspace application."""

from __future__ import annotations

import streamlit as st

from utils.llm_service import LLMService
from utils.storage import (
    add_rules,
    delete_rule,
    export_rules_json,
    export_rules_markdown,
    increment_usage,
    load_rules,
    set_rule_status,
    update_rule,
)
from utils.templates import build_starting_prompt, match_rules_for_task


st.set_page_config(page_title="EchoRule｜回声规则", page_icon="ER", layout="wide")


def inject_css() -> None:
    st.markdown(
        """
        <style>
        #MainMenu, footer {visibility: hidden;}
        .main .block-container {max-width: 1280px; padding-top: 1.1rem; padding-bottom: 2rem;}
        .er-header {
            border: 1px solid #d6dbe5;
            border-radius: 14px;
            padding: 14px 18px;
            background:
                radial-gradient(circle at top left, rgba(37, 99, 235, 0.10), transparent 30%),
                radial-gradient(circle at top right, rgba(20, 184, 166, 0.11), transparent 34%),
                #fbfcff;
            margin-bottom: 14px;
        }
        .er-title {font-size: 1.22rem; font-weight: 700; margin: 0; color: #102140;}
        .er-subtitle {font-size: 0.89rem; margin: 4px 0 0 0; color: #334155;}
        .er-badges {display: flex; gap: 8px; justify-content: flex-end; flex-wrap: wrap;}
        .er-badge {
            border: 1px solid #d5deea;
            background: #f7fbff;
            padding: 4px 10px;
            border-radius: 999px;
            font-size: 0.74rem;
            color: #36506f;
            white-space: nowrap;
        }
        .er-card {
            border: 1px solid #dce3ef;
            background: #fcfdff;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .er-card-title {font-size: 0.88rem; font-weight: 650; color: #1f334f; margin: 0 0 4px 0;}
        .er-card-desc {font-size: 0.78rem; color: #5a6f89; margin: 0;}
        .er-panel-title {font-size: 1.02rem; font-weight: 700; color: #0f2548; margin-bottom: 2px;}
        .er-panel-sub {font-size: 0.82rem; color: #516784; margin-bottom: 10px;}
        .er-rule {
            border: 1px solid #cfe0f8;
            background: linear-gradient(180deg, #f8fbff, #f3f8ff);
            border-radius: 12px;
            padding: 12px;
            margin: 8px 0;
        }
        .er-rule h4 {margin: 0 0 6px 0; font-size: 0.92rem; color: #193252;}
        .er-rule p {margin: 3px 0; font-size: 0.81rem; color: #324c6b; line-height: 1.45;}
        .er-muted {color: #5e7491; font-size: 0.82rem;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(mode_label: str) -> None:
    left, right = st.columns([1.4, 1.0])
    with left:
        st.markdown(
            """
            <div class="er-header">
              <p class="er-title">EchoRule｜回声规则</p>
              <p class="er-subtitle">让每一次修改，都在下一次交付中回响。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            f"""
            <div class="er-header">
                <div class="er-badges">
                    <span class="er-badge">Local-first</span>
                    <span class="er-badge">Explicit capture</span>
                    <span class="er-badge">No background monitoring</span>
                    <span class="er-badge">{mode_label}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def capture_tab(service: LLMService) -> None:
    st.subheader("Capture from Conversation")
    left, right = st.columns([1.08, 0.92])

    with left:
        st.markdown("### Simulated AI Conversation")
        st.caption(
            "In the final product, EchoRule would capture this correction from the AI conversation with one click. "
            "This local version simulates that moment."
        )

        st.markdown(
            """
            <div class="er-card">
              <p class="er-card-title">Task Context</p>
              <p class="er-card-desc">Used to decide when this EchoRule should echo back.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        task_context = st.text_input(
            "Task Context",
            value=st.session_state.get("task_context", "正式作品说明材料"),
            placeholder="正式作品说明材料 / Client email / Proposal / Audit memo",
            label_visibility="collapsed",
        )

        st.markdown(
            """
            <div class="er-card">
              <p class="er-card-title">AI Draft</p>
              <p class="er-card-desc">The draft that failed your delivery standard.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        ai_draft = st.text_area(
            "AI Draft",
            value=st.session_state.get("ai_draft", ""),
            height=180,
            placeholder="Paste the AI draft that needs to be repaired.",
            label_visibility="collapsed",
        )

        st.markdown(
            """
            <div class="er-card">
              <p class="er-card-title">Human Correction</p>
              <p class="er-card-desc">The correction that reveals your hidden delivery standard.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        human_correction = st.text_area(
            "Human Correction",
            value=st.session_state.get("human_correction", ""),
            height=150,
            placeholder="Describe how this draft should be corrected.",
            label_visibility="collapsed",
        )

        run = st.button("Repair Draft & Capture EchoRule", type="primary", use_container_width=True)
        st.caption("First repair the current draft, then capture what should echo back next time.")

        if run:
            if not ai_draft.strip() or not human_correction.strip() or not task_context.strip():
                st.error("Task Context, AI Draft, and Human Correction are all required.")
            else:
                with st.spinner("Repairing current draft and capturing EchoRules..."):
                    result = service.generate_fix_and_rules(task_context, ai_draft, human_correction)
                st.session_state["capture_result"] = result
                st.session_state["task_context"] = task_context
                st.session_state["ai_draft"] = ai_draft
                st.session_state["human_correction"] = human_correction

    with right:
        st.markdown('<div class="er-panel-title">EchoRule Capture Panel</div>', unsafe_allow_html=True)
        st.markdown('<div class="er-panel-sub">What should echo back next time?</div>', unsafe_allow_html=True)

        result = st.session_state.get("capture_result")
        if not result:
            st.info(
                "No EchoRule captured yet.\n\n"
                "When a correction is captured, this panel will show:\n"
                "- repaired draft\n"
                "- hidden delivery standard\n"
                "- candidate EchoRules\n"
                "- next-time prompt patch"
            )
            return

        st.caption(f"Engine mode: {result.get('engine_mode', 'local_fallback')}")

        st.markdown("#### Repaired Draft")
        st.text_area("Repaired Draft", value=result.get("repaired_draft", ""), height=240, label_visibility="collapsed")

        st.markdown("#### Hidden Delivery Standard")
        for line in result.get("hidden_delivery_standards", []):
            st.write(f"- {line}")

        st.markdown("#### Candidate EchoRules")
        for rule in result.get("candidate_rules", []):
            st.markdown(
                f"""
                <div class="er-rule">
                    <h4>{rule.get('rule_name', '')}</h4>
                    <p><strong>When this should echo back:</strong> {rule.get('trigger_condition', '')}</p>
                    <p><strong>Rule:</strong> {rule.get('rule_content', '')}</p>
                    <p><strong>Do not use when:</strong> {rule.get('not_applicable_scenario', '')}</p>
                    <p><strong>Source correction:</strong> {rule.get('source_correction', '')}</p>
                    <p><strong>Confidence:</strong> {rule.get('confidence', 0.0):.2f}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if st.button("Save EchoRules for Next Time", use_container_width=True):
            rules = result.get("candidate_rules", [])
            if rules:
                add_rules(rules)
                st.success("Saved. These rules can echo back when a similar task starts.")
            else:
                st.warning("No candidate rules were generated.")

        with st.expander("Next-Time Prompt Patch"):
            st.text_area(
                "Next-Time Prompt Patch",
                value=result.get("next_time_prompt_patch", ""),
                height=150,
                label_visibility="collapsed",
            )

        with st.expander("Pre-Delivery Checklist"):
            for item in result.get("pre_delivery_checklist", []):
                st.write(f"- {item}")


def memory_tab() -> None:
    st.subheader("EchoRule Memory")
    st.caption("Rules captured from real corrections")
    st.caption("These are not generic preferences. They are delivery standards captured from correction moments.")

    rules = load_rules()
    if not rules:
        st.info("No rules yet. Capture from conversation first.")
        return

    c1, c2, c3 = st.columns([1.2, 1.0, 0.9])
    with c1:
        search = st.text_input("Search rules", placeholder="Search by name, rule text, or correction")
    with c2:
        task_options = ["All"] + sorted({rule.get("task_context", "General Task") for rule in rules})
        selected_task = st.selectbox("Filter by Task Context", options=task_options)
    with c3:
        status_filter = st.selectbox("Filter by Status", options=["all", "active", "disabled"])

    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(
            "Export Markdown",
            data=export_rules_markdown(),
            file_name="echorules_export.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with ex2:
        st.download_button(
            "Export JSON",
            data=export_rules_json(),
            file_name="echorules_export.json",
            mime="application/json",
            use_container_width=True,
        )

    filtered = []
    q = search.strip().lower()
    for rule in rules:
        if selected_task != "All" and rule.get("task_context") != selected_task:
            continue
        if status_filter != "all" and rule.get("status") != status_filter:
            continue
        blob = " ".join(
            [
                str(rule.get("rule_name", "")),
                str(rule.get("rule_content", "")),
                str(rule.get("source_correction", "")),
            ]
        ).lower()
        if q and q not in blob:
            continue
        filtered.append(rule)

    if not filtered:
        st.warning("No rules matched current search/filters.")
        return

    for rule in filtered:
        st.markdown(
            f"""
            <div class="er-rule">
                <h4>{rule.get('rule_name', '')}</h4>
                <p><strong>Task context:</strong> {rule.get('task_context', '')}</p>
                <p><strong>When this should echo back:</strong> {rule.get('trigger_condition', '')}</p>
                <p><strong>Rule:</strong> {rule.get('rule_content', '')}</p>
                <p><strong>Do not use when:</strong> {rule.get('not_applicable_scenario', '')}</p>
                <p><strong>Source correction:</strong> {rule.get('source_correction', '')}</p>
                <p><strong>Created at:</strong> {rule.get('created_at', '')}</p>
                <p><strong>Status:</strong> {rule.get('status', '')}</p>
                <p><strong>Usage count:</strong> {rule.get('usage_count', 0)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        a, b, c = st.columns([1, 1, 1])
        with a:
            next_status = "disabled" if rule.get("status") == "active" else "active"
            btn_label = "Disable" if rule.get("status") == "active" else "Enable"
            if st.button(btn_label, key=f"status_{rule.get('id')}", use_container_width=True):
                set_rule_status(rule.get("id"), next_status)
                st.rerun()
        with b:
            if st.button("Delete", key=f"delete_{rule.get('id')}", use_container_width=True):
                delete_rule(rule.get("id"))
                st.rerun()
        with c:
            st.caption("Status and delete")

        with st.expander("Edit Rule"):
            new_name = st.text_input("Rule name", value=rule.get("rule_name", ""), key=f"name_{rule.get('id')}")
            new_task = st.text_input("Task context", value=rule.get("task_context", ""), key=f"task_{rule.get('id')}")
            new_trigger = st.text_area(
                "When this should echo back",
                value=rule.get("trigger_condition", ""),
                key=f"trigger_{rule.get('id')}",
                height=80,
            )
            new_content = st.text_area("Rule", value=rule.get("rule_content", ""), key=f"content_{rule.get('id')}", height=90)
            new_not_use = st.text_area(
                "Do not use when",
                value=rule.get("not_applicable_scenario", ""),
                key=f"notuse_{rule.get('id')}",
                height=70,
            )
            new_source = st.text_area(
                "Source correction",
                value=rule.get("source_correction", ""),
                key=f"source_{rule.get('id')}",
                height=70,
            )
            new_conf = st.slider(
                "Confidence",
                min_value=0.0,
                max_value=1.0,
                value=float(rule.get("confidence", 0.7)),
                step=0.01,
                key=f"conf_{rule.get('id')}",
            )
            if st.button("Save Edit", key=f"save_{rule.get('id')}", use_container_width=True):
                update_rule(
                    rule.get("id"),
                    {
                        "rule_name": new_name,
                        "task_context": new_task,
                        "trigger_condition": new_trigger,
                        "rule_content": new_content,
                        "not_applicable_scenario": new_not_use,
                        "source_correction": new_source,
                        "confidence": new_conf,
                    },
                )
                st.success("Rule updated.")
                st.rerun()


def start_tab() -> None:
    st.subheader("Start with EchoRules")
    st.markdown("Start a new task with previous corrections echoing back")
    st.caption("EchoRule loads relevant guardrails before the next similar task starts.")

    left, right = st.columns([1.0, 1.0])
    with left:
        new_task_context = st.text_input("New task context", key="new_task_context")
        new_task_description = st.text_area("New task description", height=170, key="new_task_description")
        if st.button("Let Previous Corrections Echo Back", type="primary", use_container_width=True):
            rules = load_rules()
            match_result = match_rules_for_task(new_task_context, new_task_description, rules)
            for rule in match_result.get("matched_rules", []):
                increment_usage(rule.get("id"))
            st.session_state["start_result"] = {
                **match_result,
                "new_task_context": new_task_context,
                "new_task_description": new_task_description,
            }

    with right:
        result = st.session_state.get("start_result")
        if not result:
            st.info("Enter task details and click the button to load relevant EchoRules.")
            return

        matched_rules = result.get("matched_rules", [])
        if result.get("no_exact_match"):
            st.warning("No exact EchoRule matched this task yet. You can still review active rules manually.")

        st.markdown("#### Matched EchoRules")
        if not matched_rules:
            st.write("No matched EchoRules.")
        else:
            for rule in matched_rules:
                st.markdown(
                    f"""
                    <div class="er-rule">
                        <h4>{rule.get('rule_name', '')}</h4>
                        <p><strong>Task context:</strong> {rule.get('task_context', '')}</p>
                        <p><strong>Rule:</strong> {rule.get('rule_content', '')}</p>
                        <p><strong>Status:</strong> {rule.get('status', '')}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("#### Loaded Guardrails")
        loaded_guardrails = result.get("loaded_guardrails", [])
        if loaded_guardrails:
            for guardrail in loaded_guardrails:
                st.write(guardrail)
        else:
            st.write("No guardrails loaded.")

        st.markdown("#### Suggested Starting Prompt")
        prompt = build_starting_prompt(
            result.get("new_task_context", ""),
            result.get("new_task_description", ""),
            matched_rules,
        )
        st.text_area("Suggested Starting Prompt", value=prompt, height=220, label_visibility="collapsed")


def main() -> None:
    inject_css()
    service = LLMService()
    mode_label = "LLM mode" if service.is_configured() else "Local fallback mode"
    render_header(mode_label)

    tab1, tab2, tab3 = st.tabs(["Capture from Conversation", "EchoRule Memory", "Start with EchoRules"])
    with tab1:
        capture_tab(service)
    with tab2:
        memory_tab()
    with tab3:
        start_tab()


if __name__ == "__main__":
    main()
