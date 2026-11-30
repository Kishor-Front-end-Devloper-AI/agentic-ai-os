"""Page 1: Command Center — AI Kernel Command Dock, Voice I/O, and Live Execution Stream."""

from __future__ import annotations

from typing import Any

import streamlit as st

from kernel.agent import AgenticKernel
from ui.shared import (
    DB_PATH,
    DEMO_PROMPTS,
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
        "AOS // Command Center",
        "Autonomous Plan -> Act -> Observe -> Self-Heal -> Verify Kernel",
    )

    main_col, side_col = st.columns([2.25, 1.15], gap="large")

    with main_col:
        st.markdown('<div class="aos-section-label">Voice I/O & Command Dock</div>', unsafe_allow_html=True)
        render_voice_component(
            wake_word=st.session_state["wake_word"],
            listening_enabled=st.session_state["voice_listening"],
            tts_message=st.session_state["tts_message"],
            tts_nonce=st.session_state["tts_nonce"],
        )

        # Launchpad preset cards
        preset_cols = st.columns(len(DEMO_PROMPTS))
        for idx, (label, subtitle, demo_prompt) in enumerate(DEMO_PROMPTS):
            with preset_cols[idx]:
                if st.button(label, use_container_width=True, key=f"cc_demo_{idx}", help=subtitle):
                    st.session_state["command_input"] = demo_prompt
                    st.session_state["pending_prompt"] = demo_prompt

        prompt_col, run_col, clear_col = st.columns([4.2, 1.0, 0.7])
        with prompt_col:
            user_prompt = st.text_input(
                "AOS Command Prompt",
                value=st.session_state["command_input"],
                placeholder=f'Enter an OS task or say "{st.session_state["wake_word"]} ..."',
                label_visibility="collapsed",
            )
            st.session_state["command_input"] = user_prompt
        with run_col:
            run_clicked = st.button("Execute", type="primary", use_container_width=True)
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

        st.markdown('<div class="aos-section-label">Live Kernel Terminal</div>', unsafe_allow_html=True)
        terminal_container = st.container()

        if prompt_to_run:
            events_log: list[dict[str, Any]] = []
            with terminal_container:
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
                        render_kernel_event(ev_dict)

                    st.session_state["last_events"] = events_log
                    if events_log:
                        last_ev = events_log[-1]
                        if last_ev.get("artifacts"):
                            st.session_state["selected_file"] = last_ev["artifacts"][0]["rel_path"]
                        st.session_state["tts_message"] = (
                            f"Task complete. {last_ev.get('summary', '')[:120]}"
                            if last_ev.get("phase") == "complete"
                            else f"Task failed. {last_ev.get('summary', '')[:100]}"
                        )
                        st.session_state["tts_nonce"] += 1
                except Exception as exc:
                    err_ev = {
                        "phase": "error",
                        "title": "Kernel Initialization Error",
                        "stderr": str(exc),
                        "summary": str(exc),
                    }
                    events_log.append(err_ev)
                    st.session_state["last_events"] = events_log
                    render_kernel_event(err_ev)
            st.rerun()
        else:
            with terminal_container:
                if st.session_state["last_events"]:
                    for ev_dict in st.session_state["last_events"]:
                        render_kernel_event(ev_dict)
                else:
                    st.info("Kernel standing by. Enter a prompt above or launch one of the 3 presets.")

    with side_col:
        st.markdown('<div class="aos-section-label">Quick Artifact Inspector</div>', unsafe_allow_html=True)
        files = registry.list_workspace().get("files", [])
        if not files:
            st.info("No artifacts in `workspace/` yet. Run a command or open Workspace & Files.")
        else:
            names = [f["rel_path"] for f in files]
            idx = names.index(st.session_state["selected_file"]) if st.session_state.get("selected_file") in names else 0
            selected = st.selectbox("Select Artifact", options=names, index=idx, key="cc_artifact_select")
            st.session_state["selected_file"] = selected
            render_file_preview((WORKSPACE_DIR / selected).resolve(), selected)


render()
