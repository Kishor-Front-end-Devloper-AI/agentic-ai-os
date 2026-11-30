"""Page 5: System Settings — LLM Backend, Voice Wake-Word Studio & Sandbox Policy."""

from __future__ import annotations

import os
import requests
import streamlit as st

from kernel.agent import GeminiBackend
from ui.shared import (
    WORKSPACE_DIR,
    init_os_state,
    render_os_header,
    render_sidebar_telemetry,
)
from ui.voice_component import render_voice_component


def render() -> None:
    registry, memory = init_os_state()
    render_sidebar_telemetry(registry, memory)
    render_os_header(
        "AOS // System Settings",
        "LLM Engine Switcher • Voice Wake-Word Studio • Sandbox Guardrails",
    )

    col_llm, col_voice = st.columns(2, gap="large")

    with col_llm:
        st.markdown('<div class="aos-section-label">LLM Kernel Backend</div>', unsafe_allow_html=True)
        provider = st.selectbox(
            "Active Provider",
            options=["gemini", "ollama"],
            index=0 if st.session_state["llm_provider"] == "gemini" else 1,
        )
        st.session_state["llm_provider"] = provider

        if provider == "gemini":
            st.session_state["gemini_model"] = st.text_input(
                "Primary Gemini Model",
                value=st.session_state["gemini_model"],
                help=f"Fallback chain: {', '.join(GeminiBackend.FALLBACK_MODELS)}",
            )
            key_present = bool(os.getenv("GEMINI_API_KEY", "").strip())
            st.caption(f"GEMINI_API_KEY configured: `{'Yes' if key_present else 'Missing'}`")
            if st.button("Test Gemini Connection"):
                try:
                    backend = GeminiBackend(model=st.session_state["gemini_model"])
                    reply = backend.generate([{"role": "user", "content": 'Return JSON {"status":"ok"}'}])
                    st.success(f"Gemini responded cleanly: {reply[:120]}")
                except Exception as exc:
                    st.error(f"Gemini test failed: {exc}")
        else:
            st.session_state["ollama_url"] = st.text_input("Ollama Base URL", value=st.session_state["ollama_url"])
            st.session_state["ollama_model"] = st.text_input("Ollama Model", value=st.session_state["ollama_model"])
            if st.button("Probe Local Ollama"):
                try:
                    resp = requests.get(f"{st.session_state['ollama_url'].rstrip('/')}/api/tags", timeout=5)
                    resp.raise_for_status()
                    models = [m.get("name") for m in resp.json().get("models", [])]
                    st.success(f"Ollama online! Available models: {models[:8]}")
                except Exception as exc:
                    st.error(f"Ollama unreachable: {exc}")

    with col_voice:
        st.markdown('<div class="aos-section-label">Voice Wake-Word Studio</div>', unsafe_allow_html=True)
        st.session_state["wake_word"] = st.text_input("Custom Wake Word", value=st.session_state["wake_word"])
        st.session_state["voice_listening"] = st.toggle(
            "Continuous Passive Wake Listener",
            value=st.session_state["voice_listening"],
        )
        render_voice_component(
            wake_word=st.session_state["wake_word"],
            listening_enabled=st.session_state["voice_listening"],
            tts_message=st.session_state["tts_message"],
            tts_nonce=st.session_state["tts_nonce"],
        )
        if st.button("Test Browser TTS Feedback"):
            st.session_state["tts_message"] = f"AOS voice system online. Wake word is {st.session_state['wake_word']}."
            st.session_state["tts_nonce"] += 1
            st.rerun()

    st.divider()
    st.markdown('<div class="aos-section-label">Sandbox & Maintenance</div>', unsafe_allow_html=True)
    s1, s2 = st.columns([1.4, 1.6])
    with s1:
        st.session_state["sandbox_timeout"] = st.slider(
            "Execution Timeout (seconds)",
            min_value=5,
            max_value=60,
            value=int(st.session_state["sandbox_timeout"]),
        )
        st.caption(f"Containment Directory: `{WORKSPACE_DIR}`")
    with s2:
        st.write("Clean temporary `_aos_run_*.py` runner scripts from `workspace/` without touching generated artifacts.")
        if st.button("Purge Temporary Runner Scripts"):
            removed = 0
            for item in WORKSPACE_DIR.glob("_aos_run_*.py"):
                item.unlink(missing_ok=True)
                removed += 1
            st.success(f"Removed {removed} temporary runner script(s).")


render()
