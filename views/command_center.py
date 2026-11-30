"""Page 1: Home & Assistant — Everyday AI Task Assistant, Quick Upload, and Live Results."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from kernel.agent import AgenticKernel
from ui.shared import (
    DB_PATH,
    PLAIN_TEMPLATES,
    WORKSPACE_DIR,
    active_model_name,
    init_os_state,
    render_file_preview,
    render_kernel_event,
    render_os_header,
    render_sidebar_telemetry,
)
from ui.voice_component import render_voice_component


def render() -> None:
    registry, memory = init_os_state()
    render_sidebar_telemetry(registry, memory)
    render_os_header(
        "AOS Assistant Workspace",
        "Ask in plain English to create charts, analyze files, or research the web",
    )

    # Clear 3-step onboarding strip so any new user immediately understands how to use the app
    st.markdown(
        """
        <div class="aos-guide-grid">
          <div class="aos-guide-step">
            <span class="aos-step-num">Step 1</span>
            <div class="aos-step-title">Describe what you need</div>
            <div class="aos-step-desc">Type a request, click a starter example below, or upload a spreadsheet/document on the right.</div>
          </div>
          <div class="aos-guide-step">
            <span class="aos-step-num">Step 2</span>
            <div class="aos-step-title">Assistant builds & auto-fixes</div>
            <div class="aos-step-desc">AOS plans the work, runs safe calculations, and automatically fixes errors if anything breaks.</div>
          </div>
          <div class="aos-guide-step">
            <span class="aos-step-num">Step 3</span>
            <div class="aos-step-title">Preview & download results</div>
            <div class="aos-step-desc">Charts, spreadsheets, and reports appear instantly in the Results panel ready to download.</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    main_col, side_col = st.columns([2.1, 1.15], gap="large")

    with main_col:
        st.markdown('<div class="aos-section-heading">💬 What would you like me to do?</div>', unsafe_allow_html=True)

        render_voice_component(
            wake_word=st.session_state["wake_word"],
            listening_enabled=st.session_state["voice_listening"],
            tts_message=st.session_state["tts_message"],
            tts_nonce=st.session_state["tts_nonce"],
        )

        # Starter templates with plain-English explanations
        st.caption("Try a one-click example, or type your own request below:")
        t_cols = st.columns(len(PLAIN_TEMPLATES))
        for idx, (label, desc, demo_prompt) in enumerate(PLAIN_TEMPLATES):
            with t_cols[idx]:
                if st.button(label, use_container_width=True, key=f"cc_demo_{idx}", help=desc):
                    st.session_state["command_input"] = demo_prompt
                    st.session_state["pending_prompt"] = demo_prompt

        prompt_col, run_col, clear_col = st.columns([4.1, 1.1, 0.7])
        with prompt_col:
            user_prompt = st.text_input(
                "AOS Command Prompt",
                value=st.session_state["command_input"],
                placeholder="Example: Make a bar chart from my sales.csv file, or research top AI tools...",
                label_visibility="collapsed",
            )
            st.session_state["command_input"] = user_prompt
        with run_col:
            run_clicked = st.button("Run Task", type="primary", use_container_width=True)
        with clear_col:
            if st.button("Clear", use_container_width=True):
                st.session_state["last_events"] = []
                st.session_state["command_input"] = ""
                st.rerun()

        prompt_to_run = None
        if run_clicked and user_prompt.strip():
            prompt_to_run = user_prompt.strip()
        elif st.session_state.get("pending_prompt"):
            prompt_to_run = st.session_state.pop("pending_prompt")

        hdr_left, hdr_right = st.columns([2.2, 1.2])
        with hdr_left:
            st.markdown('<div class="aos-section-heading">📋 Live Progress & Answer</div>', unsafe_allow_html=True)
        with hdr_right:
            st.session_state["show_tech_details"] = st.toggle(
                "Show code & technical logs",
                value=st.session_state["show_tech_details"],
            )

        activity_box = st.container()

        if prompt_to_run:
            events_log: list[dict[str, Any]] = []
            with activity_box:
                try:
                    kernel = AgenticKernel(
                        workspace_dir=WORKSPACE_DIR,
                        db_path=DB_PATH,
                        provider=st.session_state["llm_provider"],
                        model=active_model_name(),
                        ollama_url=st.session_state["ollama_url"],
                    )
                    for ev in kernel.run_task(prompt_to_run):
                        ev_dict = ev.to_dict()
                        events_log.append(ev_dict)
                        render_kernel_event(ev_dict, show_technical=st.session_state["show_tech_details"])

                    st.session_state["last_events"] = events_log
                    if events_log:
                        last_ev = events_log[-1]
                        if last_ev.get("artifacts"):
                            st.session_state["selected_file"] = last_ev["artifacts"][0]["rel_path"]
                        st.session_state["tts_message"] = (
                            f"All done. {last_ev.get('summary', '')[:120]}"
                            if last_ev.get("phase") == "complete"
                            else f"Something went wrong. {last_ev.get('summary', '')[:100]}"
                        )
                        st.session_state["tts_nonce"] += 1
                except Exception as exc:
                    err_ev = {
                        "phase": "error",
                        "title": "Assistant Connection Issue",
                        "stderr": str(exc),
                        "summary": f"Could not reach the AI service: {exc}",
                    }
                    events_log.append(err_ev)
                    st.session_state["last_events"] = events_log
                    render_kernel_event(err_ev, show_technical=st.session_state["show_tech_details"])
            st.rerun()
        else:
            with activity_box:
                if st.session_state["last_events"]:
                    for ev_dict in st.session_state["last_events"]:
                        render_kernel_event(ev_dict, show_technical=st.session_state["show_tech_details"])
                else:
                    st.info("Ready when you are! Type a task above or click one of the 3 starter examples.")

    with side_col:
        st.markdown('<div class="aos-section-heading">📎 Your Files & Results</div>', unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Upload a file for the assistant (CSV, TXT, MD, JSON)",
            accept_multiple_files=False,
            key="home_uploader",
        )
        if uploaded is not None:
            dest = WORKSPACE_DIR / Path(uploaded.name).name
            dest.write_bytes(uploaded.getvalue())
            st.session_state["selected_file"] = dest.name
            st.success(f"Uploaded **{dest.name}**! You can now ask the assistant about it.")

        files = registry.list_workspace().get("files", [])
        if not files:
            st.info("Your generated charts, tables, and uploaded files will appear here.")
        else:
            names = [f["rel_path"] for f in files]
            idx = names.index(st.session_state["selected_file"]) if st.session_state.get("selected_file") in names else 0
            selected = st.selectbox("Choose a file to view or download", options=names, index=idx, key="cc_artifact_select")
            st.session_state["selected_file"] = selected
            render_file_preview((WORKSPACE_DIR / selected).resolve(), selected)


render()
