"""Page 5: Settings & Voice — Easy AI Mode Switcher, Voice Wake Word & Cleanup."""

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
        "Settings & Voice",
        "Choose Cloud or Offline AI, customize your voice wake phrase, and manage safety limits",
    )

    col_llm, col_voice = st.columns(2, gap="large")

    with col_llm:
        st.markdown('<div class="aos-section-heading">🤖 Choose Your AI Engine</div>', unsafe_allow_html=True)
        st.caption("Use **Cloud AI (Gemini)** for best speed and quality, or **Offline AI (Ollama)** to run privately on your own computer.")

        provider_choice = st.radio(
            "AI Mode",
            options=["gemini", "ollama"],
            index=0 if st.session_state["llm_provider"] == "gemini" else 1,
            format_func=lambda v: "☁️ Cloud AI (Google Gemini)" if v == "gemini" else "💻 Offline AI (Local Ollama)",
        )
        st.session_state["llm_provider"] = provider_choice

        if provider_choice == "gemini":
            st.session_state["gemini_model"] = st.text_input(
                "Gemini Model Name",
                value=st.session_state["gemini_model"],
                help=f"Automatically falls back across: {', '.join(GeminiBackend.FALLBACK_MODELS)}",
            )
            key_present = bool(os.getenv("GEMINI_API_KEY", "").strip())
            st.caption(f"API Key Status: {'✅ Ready' if key_present else '❌ Missing in .env'}")
            if st.button("Check Cloud AI Connection"):
                try:
                    backend = GeminiBackend(model=st.session_state["gemini_model"])
                    reply = backend.generate([{"role": "user", "content": 'Return JSON {"status":"ok"}'}])
                    st.success(f"Connected! Cloud AI replied: {reply[:100]}")
                except Exception as exc:
                    st.error(f"Could not connect: {exc}")
        else:
            st.session_state["ollama_url"] = st.text_input("Local Ollama Address", value=st.session_state["ollama_url"])
            st.session_state["ollama_model"] = st.text_input("Local Model Name", value=st.session_state["ollama_model"])
            if st.button("Check Local Ollama"):
                try:
                    resp = requests.get(f"{st.session_state['ollama_url'].rstrip('/')}/api/tags", timeout=5)
                    resp.raise_for_status()
                    models = [m.get("name") for m in resp.json().get("models", [])]
                    st.success(f"Ollama is running! Installed models: {models[:8]}")
                except Exception as exc:
                    st.error(f"Ollama isn't responding yet: {exc}")

    with col_voice:
        st.markdown('<div class="aos-section-heading">🎙️ Voice Controls & Wake Phrase</div>', unsafe_allow_html=True)
        st.caption("Say your wake phrase (for example, *\"Hey rama create a sales chart\"*) when hands-free listening is on.")
        st.session_state["wake_word"] = st.text_input("Custom Wake Phrase", value=st.session_state["wake_word"])
        st.session_state["voice_listening"] = st.toggle(
            "Enable hands-free wake listening",
            value=st.session_state["voice_listening"],
        )
        render_voice_component(
            wake_word=st.session_state["wake_word"],
            listening_enabled=st.session_state["voice_listening"],
            tts_message=st.session_state["tts_message"],
            tts_nonce=st.session_state["tts_nonce"],
        )
        if st.button("🔊 Test Spoken Voice Feedback"):
            st.session_state["tts_message"] = f"Hello! Voice feedback is working. Your wake phrase is {st.session_state['wake_word']}."
            st.session_state["tts_nonce"] += 1
            st.rerun()

    st.divider()
    st.markdown('<div class="aos-section-heading">🛡️ Safety & Workspace Maintenance</div>', unsafe_allow_html=True)
    s1, s2 = st.columns([1.4, 1.6])
    with s1:
        st.session_state["sandbox_timeout"] = st.slider(
            "Maximum seconds per code run",
            min_value=5,
            max_value=60,
            value=int(st.session_state["sandbox_timeout"]),
        )
        st.caption(f"All files stay safely inside: `{WORKSPACE_DIR}`")
    with s2:
        st.write("Remove temporary helper scripts (`_aos_run_*.py`) without deleting your charts, CSVs, or documents.")
        if st.button("🧹 Clean Temporary Helper Scripts"):
            removed = 0
            for item in WORKSPACE_DIR.glob("_aos_run_*.py"):
                item.unlink(missing_ok=True)
                removed += 1
            st.success(f"Cleaned up {removed} temporary helper file(s).")


render()
