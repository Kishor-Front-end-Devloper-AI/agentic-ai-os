"""Shared state, friendly OS header, sidebar summary, and plain-English step renderers."""

from __future__ import annotations

import csv
import html
import os
from pathlib import Path
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from kernel.agent import GeminiBackend
from kernel.memory import AOSMemory
from tools.registry import ToolRegistry

ROOT_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = ROOT_DIR / "workspace"
DB_PATH = ROOT_DIR / "aos_memory.db"

load_dotenv(ROOT_DIR / ".env")

PLAIN_TEMPLATES: list[tuple[str, str, str]] = [
    (
        "📊 Sales Chart & Table",
        "Creates a 5-row sample sales spreadsheet and draws a clean bar chart image.",
        "Generate a sample sales CSV with 5 rows and plot a bar chart saved as test_chart.png",
    ),
    (
        "🛠️ Auto-Fix Demo",
        "Shows how the assistant detects a broken calculation and fixes itself automatically.",
        "Write a Python script in workspace that demonstrates fixing a missing key or zero-division bug and saves recovery_report.md",
    ),
    (
        "📝 Summarize My Files",
        "Reads every file in your workspace folder and creates a clear summary note.",
        "Analyze all files currently in workspace/ using Python and save a concise markdown summary to workspace_summary.md",
    ),
]

_PHASE_LABELS: dict[str, tuple[str, str]] = {
    "plan": ("🧭", "Step-by-Step Plan"),
    "act": ("⚡", "Running Action"),
    "observe": ("🔎", "Checking Result"),
    "self_heal": ("🛠️", "Found a Bug & Auto-Fixing"),
    "verify": ("✅", "Final Check"),
    "complete": ("🎉", "Completed"),
    "error": ("⚠️", "Could Not Complete"),
}


def init_os_state() -> tuple[ToolRegistry, AOSMemory]:
    """Initialize shared AOS session state, workspace folder, and SQLite memory."""
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    # Hydrate environment variables from Streamlit Cloud secrets if present
    try:
        for secret_key in ("GEMINI_API_KEY", "AOS_WAKE_WORD", "LLM_PROVIDER", "GEMINI_MODEL"):
            if not os.getenv(secret_key) and secret_key in st.secrets:
                os.environ[secret_key] = str(st.secrets[secret_key])
    except Exception:
        pass

    defaults: dict[str, Any] = {
        "wake_word": os.getenv("AOS_WAKE_WORD", "Hey rama"),
        "voice_listening": False,
        "llm_provider": os.getenv("LLM_PROVIDER", "gemini"),
        "gemini_model": os.getenv("GEMINI_MODEL", GeminiBackend.DEFAULT_MODEL),
        "ollama_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "ollama_model": os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b"),
        "sandbox_timeout": 20,
        "command_input": "",
        "last_events": [],
        "selected_file": None,
        "tts_message": "",
        "tts_nonce": 0,
        "pending_prompt": None,
        "show_tech_details": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    return ToolRegistry(WORKSPACE_DIR, timeout_seconds=int(st.session_state["sandbox_timeout"])), AOSMemory(DB_PATH)


def active_model_name() -> str:
    """Return the currently active model name."""
    if st.session_state.get("llm_provider", "gemini") == "gemini":
        return str(st.session_state.get("gemini_model", GeminiBackend.DEFAULT_MODEL))
    return str(st.session_state.get("ollama_model", "qwen2.5-coder:7b"))


def render_os_header(title: str, subtitle: str) -> None:
    """Render a friendly, approachable top bar with clear status pills."""
    provider = "Cloud AI (Gemini)" if st.session_state.get("llm_provider", "gemini") == "gemini" else "Offline AI (Ollama)"
    wake = html.escape(str(st.session_state.get("wake_word", "Hey rama")))
    voice_badge = "Mic On" if st.session_state.get("voice_listening") else "Voice Ready"

    st.markdown(
        f"""
        <div class="aos-hero-bar">
          <div class="aos-brand-wrap">
            <div class="aos-logo-badge">AOS</div>
            <div>
              <div class="aos-page-title">{html.escape(title)}</div>
              <div class="aos-page-sub">{html.escape(subtitle)}</div>
            </div>
          </div>
          <div class="aos-status-group">
            <span class="aos-chip ready">● Assistant Ready</span>
            <span class="aos-chip indigo">{html.escape(provider)}</span>
            <span class="aos-chip">🎙️ "{wake}" ({voice_badge})</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_telemetry(registry: ToolRegistry, memory: AOSMemory) -> None:
    """Render approachable sidebar info below the navigation links."""
    with st.sidebar:
        st.markdown(
            """
            <div class="aos-side-card">
              <div class="aos-side-title">AOS Smart Workspace</div>
              <div class="aos-side-sub">Your personal AI assistant for files, charts, and web tasks</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        files = registry.list_workspace().get("files", [])
        tasks = memory.get_recent_tasks(limit=100)
        completed = sum(1 for t in tasks if t.get("status") == "completed")

        c1, c2 = st.columns(2)
        c1.metric("Saved Files", len(files))
        c2.metric("Tasks Done", completed)

        st.caption("Tip: Upload any file on the Home page or My Files, then ask the assistant to analyze or chart it.")


def render_kernel_event(event: dict[str, Any], show_technical: bool = False) -> None:
    """Render a task progress step in plain English, with optional code/log details."""
    phase = str(event.get("phase", "act"))
    icon, friendly_label = _PHASE_LABELS.get(phase, ("•", phase.title()))
    exit_code = event.get("exit_code")

    status_pill = ""
    if exit_code is not None:
        status_pill = "Success" if int(exit_code) == 0 else "Needs Fix"

    st.markdown(
        f"""
        <div class="aos-activity-item {html.escape(phase)}">
          <div class="aos-activity-head">
            <span>{icon} {html.escape(friendly_label)}</span>
            {f'<span class="aos-activity-badge">{status_pill}</span>' if status_pill else ''}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if event.get("thought"):
        st.write(event["thought"])

    if event.get("plan"):
        for idx, item in enumerate(event["plan"], start=1):
            st.markdown(f"{idx}. {item}")

    if event.get("summary") and phase in {"complete", "error"}:
        if phase == "complete":
            st.success(event["summary"])
        else:
            st.error(event["summary"])

    has_tech = bool(event.get("code") or event.get("stdout") or event.get("stderr"))
    if has_tech:
        if show_technical:
            if event.get("code"):
                st.code(event["code"], language="python")
            if event.get("stdout"):
                st.code(event["stdout"], language="text")
            if event.get("stderr"):
                st.warning(event["stderr"])
        else:
            with st.expander("View technical details (code & output)", expanded=False):
                if event.get("code"):
                    st.code(event["code"], language="python")
                if event.get("stdout"):
                    st.code(event["stdout"], language="text")
                if event.get("stderr"):
                    st.warning(event["stderr"])


def render_file_preview(target_path: Path, rel_label: str) -> None:
    """Render an artifact preview (image, spreadsheet, markdown, or text) with download button."""
    if not target_path.exists() or not target_path.is_file():
        st.warning(f"Could not find file: {rel_label}")
        return

    file_bytes = target_path.read_bytes()
    st.caption(f"File: **{rel_label}** • Size: {len(file_bytes):,} bytes")

    ext = target_path.suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        st.image(str(target_path), caption=rel_label, use_container_width=True)
    elif ext == ".csv":
        try:
            import pandas as pd

            df = pd.read_csv(target_path)
            st.dataframe(df, use_container_width=True, height=260)
        except Exception:
            try:
                with target_path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
                    rows = list(csv.DictReader(handle))
                if rows:
                    st.table(rows[:50])
                else:
                    st.code(target_path.read_text(encoding="utf-8", errors="replace"), language="text")
            except Exception as exc:
                st.code(target_path.read_text(encoding="utf-8", errors="replace"), language="text")
                st.caption(f"Spreadsheet preview note: {exc}")
    elif ext == ".md":
        st.markdown(target_path.read_text(encoding="utf-8", errors="replace"))
    elif ext in {".py", ".json", ".txt", ".log", ".yaml", ".yml"}:
        lang = "python" if ext == ".py" else ("json" if ext == ".json" else "text")
        st.code(target_path.read_text(encoding="utf-8", errors="replace")[:8000], language=lang)
    else:
        st.info("Preview isn't available for this file type, but you can download it below.")

    st.download_button(
        label=f"⬇️ Download {target_path.name}",
        data=file_bytes,
        file_name=target_path.name,
        use_container_width=True,
    )
