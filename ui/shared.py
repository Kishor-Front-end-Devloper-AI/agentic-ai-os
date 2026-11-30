"""Shared state, OS header chrome, sidebar telemetry, and artifact renderers."""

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

DEMO_PROMPTS: list[tuple[str, str, str]] = [
    (
        "Sales CSV & Chart",
        "Create 5-row sales CSV and render bar chart as test_chart.png",
        "Generate a sample sales CSV with 5 rows and plot a bar chart saved as test_chart.png",
    ),
    (
        "Self-Heal Stress Test",
        "Verify automated stderr patching & write recovery_report.md",
        "Write a Python script in workspace that demonstrates fixing a missing key or zero-division bug and saves recovery_report.md",
    ),
    (
        "Workspace Intelligence",
        "Inspect workspace artifacts and produce workspace_summary.md",
        "Analyze all files currently in workspace/ using Python and save a concise markdown summary to workspace_summary.md",
    ),
]


def init_os_state() -> tuple[ToolRegistry, AOSMemory]:
    """Initialize shared AOS session state, workspace directory, and SQLite memory."""
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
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
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    return ToolRegistry(WORKSPACE_DIR, timeout_seconds=int(st.session_state["sandbox_timeout"])), AOSMemory(DB_PATH)


def active_model_name() -> str:
    """Return the currently configured LLM model name."""
    if st.session_state.get("llm_provider", "gemini") == "gemini":
        return str(st.session_state.get("gemini_model", GeminiBackend.DEFAULT_MODEL))
    return str(st.session_state.get("ollama_model", "qwen2.5-coder:7b"))


def render_os_header(title: str, subtitle: str) -> None:
    """Render the top OS window bar with live backend, model, and wake-word pills."""
    provider = html.escape(str(st.session_state.get("llm_provider", "gemini")).upper())
    model = html.escape(active_model_name())
    wake = html.escape(str(st.session_state.get("wake_word", "Hey rama")))
    voice_state = "LISTENING" if st.session_state.get("voice_listening") else "STANDBY"

    st.markdown(
        f"""
        <div class="aos-os-header">
          <div class="aos-header-left">
            <div class="aos-traffic">
              <span class="aos-dot" style="background:#fb7185;"></span>
              <span class="aos-dot" style="background:#fbbf24;"></span>
              <span class="aos-dot" style="background:#34d399;"></span>
            </div>
            <div>
              <div class="aos-page-title">{html.escape(title)}</div>
              <div class="aos-page-sub">{html.escape(subtitle)}</div>
            </div>
          </div>
          <div class="aos-pill-row">
            <span class="aos-pill online">● KERNEL ONLINE</span>
            <span class="aos-pill accent">LLM: {provider} / {model}</span>
            <span class="aos-pill">WAKE: "{wake}" ({voice_state})</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_telemetry(registry: ToolRegistry, memory: AOSMemory) -> None:
    """Render OS identity & live telemetry inside the multipage sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="aos-side-brand">
              <div class="aos-side-brand-title">AOS // Neural Shell v2.0</div>
              <div class="aos-side-brand-meta">Multi-Page Agentic Operating System</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        files = registry.list_workspace().get("files", [])
        tasks = memory.get_recent_tasks(limit=100)
        completed = sum(1 for t in tasks if t.get("status") == "completed")

        c1, c2 = st.columns(2)
        c1.metric("Files", len(files))
        c2.metric("Tasks", f"{completed}/{len(tasks)}")
        st.caption(f"Sandbox Timeout: `{st.session_state['sandbox_timeout']}s`")
        st.caption(f"Backend: `{st.session_state['llm_provider']}`")


def render_kernel_event(event: dict[str, Any]) -> None:
    """Render one structured KernelEvent card in the execution stream."""
    phase = str(event.get("phase", "act"))
    title = html.escape(str(event.get("title", phase.upper())))
    exit_code = event.get("exit_code")
    exit_html = f'<span class="kernel-exit">exit={exit_code}</span>' if exit_code is not None else ""

    st.markdown(
        f"""
        <div class="kernel-step {html.escape(phase)}">
          <div class="kernel-step-head">
            <span class="kernel-step-tag">[{html.escape(phase.upper())}] {title}</span>
            {exit_html}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if event.get("thought"):
        st.caption(event["thought"])
    if event.get("plan"):
        for idx, item in enumerate(event["plan"], start=1):
            st.markdown(f"{idx}. {item}")
    if event.get("code"):
        st.code(event["code"], language="python")
    if event.get("stdout"):
        st.code(event["stdout"], language="text")
    if event.get("stderr"):
        st.error(event["stderr"])
    if event.get("summary") and phase in {"complete", "error"}:
        if phase == "complete":
            st.success(event["summary"])
        else:
            st.error(event["summary"])


def render_file_preview(target_path: Path, rel_label: str) -> None:
    """Render an artifact preview (image, CSV, markdown, or code) with download support."""
    if not target_path.exists() or not target_path.is_file():
        st.warning(f"File not found: {rel_label}")
        return

    file_bytes = target_path.read_bytes()
    st.caption(f"Path: `workspace/{rel_label}` • Size: `{len(file_bytes):,} bytes`")

    ext = target_path.suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        st.image(str(target_path), caption=rel_label, use_container_width=True)
    elif ext == ".csv":
        try:
            import pandas as pd

            df = pd.read_csv(target_path)
            st.dataframe(df, use_container_width=True, height=280)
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
                st.caption(f"CSV parse note: {exc}")
    elif ext == ".md":
        st.markdown(target_path.read_text(encoding="utf-8", errors="replace"))
    elif ext in {".py", ".json", ".txt", ".log", ".yaml", ".yml"}:
        lang = "python" if ext == ".py" else ("json" if ext == ".json" else "text")
        st.code(target_path.read_text(encoding="utf-8", errors="replace")[:8000], language=lang)
    else:
        st.info("Binary or unsupported preview format. Use Download below.")

    st.download_button(
        label=f"Download {target_path.name}",
        data=file_bytes,
        file_name=target_path.name,
        use_container_width=True,
    )
