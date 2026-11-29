"""AOS (Agentic Operating System) — Desktop AI OS Web Shell."""

from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from kernel.agent import AgenticKernel, GeminiBackend
from kernel.memory import AOSMemory
from tools.registry import ToolRegistry
from ui.voice_component import render_voice_component

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR / "workspace"
DB_PATH = BASE_DIR / "aos_memory.db"

load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="AOS | Agentic Operating System",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
  :root {
    --aos-bg: #080c14;
    --aos-surface: rgba(15, 23, 42, 0.86);
    --aos-border: rgba(56, 189, 248, 0.22);
    --aos-accent: #38bdf8;
    --aos-green: #10b981;
    --aos-amber: #f59e0b;
    --aos-red: #ef4444;
  }
  .stApp {
    background: radial-gradient(circle at 12% 10%, #101b30 0%, #080c14 55%, #05070c 100%);
    color: #e2e8f0;
  }
  header[data-testid="stHeader"] {
    background: rgba(8, 12, 20, 0.7);
  }
  .block-container {
    padding-top: 1.2rem;
    padding-bottom: 1.5rem;
    max-width: 1460px;
  }
  .aos-topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 12px 18px;
    border-radius: 14px;
    background: linear-gradient(135deg, rgba(15, 23, 42, 0.96), rgba(17, 24, 39, 0.88));
    border: 1px solid var(--aos-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
    margin-bottom: 14px;
  }
  .aos-brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .aos-dots {
    display: flex;
    gap: 6px;
  }
  .aos-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
  }
  .aos-title {
    font-size: 1.15rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #f8fafc;
  }
  .aos-subtitle {
    font-size: 0.78rem;
    color: #94a3b8;
    font-family: monospace;
  }
  .aos-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .aos-badge {
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-family: monospace;
    border: 1px solid rgba(148, 163, 184, 0.25);
    background: rgba(15, 23, 42, 0.9);
    color: #cbd5e1;
  }
  .aos-badge.online {
    border-color: rgba(16, 185, 129, 0.45);
    color: #6ee7b7;
    background: rgba(16, 185, 129, 0.12);
  }
  .aos-panel-header {
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #7dd3fc;
    margin-bottom: 8px;
  }
  .kernel-card {
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 10px;
    background: rgba(15, 23, 42, 0.88);
    border-left: 4px solid #38bdf8;
    border-top: 1px solid rgba(148, 163, 184, 0.14);
    border-right: 1px solid rgba(148, 163, 184, 0.14);
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  }
  .kernel-card.self_heal { border-left-color: #f59e0b; }
  .kernel-card.complete, .kernel-card.verify { border-left-color: #10b981; }
  .kernel-card.error { border-left-color: #ef4444; }
  .kernel-phase {
    font-family: monospace;
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    color: #93c5fd;
  }
  .kernel-card.self_heal .kernel-phase { color: #fbbf24; }
  .kernel-card.complete .kernel-phase, .kernel-card.verify .kernel-phase { color: #34d399; }
  .kernel-card.error .kernel-phase { color: #f87171; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

DEMO_PROMPTS: list[tuple[str, str]] = [
    (
        "Sales CSV & Chart",
        "Generate a sample sales CSV with 5 rows and plot a bar chart saved as test_chart.png",
    ),
    (
        "Self-Heal Stress Test",
        "Write a Python script in workspace that demonstrates fixing a missing key or zero-division bug and saves recovery_report.md",
    ),
    (
        "System Report",
        "Analyze all files currently in workspace/ using Python and save a concise markdown summary to workspace_summary.md",
    ),
]


def _init_state() -> None:
    defaults: dict[str, Any] = {
        "wake_word": os.getenv("AOS_WAKE_WORD", "Hey rama"),
        "voice_listening": False,
        "llm_provider": os.getenv("LLM_PROVIDER", "gemini"),
        "gemini_model": os.getenv("GEMINI_MODEL", GeminiBackend.DEFAULT_MODEL),
        "ollama_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "ollama_model": os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b"),
        "command_input": "",
        "last_events": [],
        "selected_file": None,
        "tts_message": "",
        "tts_nonce": 0,
        "pending_prompt": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _render_kernel_event(event: dict[str, Any]) -> None:
    phase = event.get("phase", "act")
    title = event.get("title", phase.upper())
    exit_code = event.get("exit_code")
    badge = f" | exit={exit_code}" if exit_code is not None else ""
    st.markdown(
        f"""
        <div class="kernel-card {phase}">
          <div class="kernel-phase">[{phase.upper()}] {title}{badge}</div>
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


def _render_file_explorer(registry: ToolRegistry) -> None:
    st.markdown('<div class="aos-panel-header">File Explorer & Artifacts</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Upload file to workspace/",
        accept_multiple_files=False,
        key="workspace_uploader",
    )
    if uploaded is not None:
        dest = WORKSPACE_DIR / Path(uploaded.name).name
        dest.write_bytes(uploaded.getvalue())
        st.session_state["selected_file"] = dest.name
        st.toast(f"Uploaded {dest.name} to workspace/")

    listing = registry.list_workspace()
    files = listing.get("files", [])
    if not files:
        st.info("Workspace is empty. Run a command or upload a file.")
        return

    file_names = [f["rel_path"] for f in files]
    default_idx = 0
    if st.session_state.get("selected_file") in file_names:
        default_idx = file_names.index(st.session_state["selected_file"])

    selected = st.selectbox(
        "Workspace Files",
        options=file_names,
        index=default_idx,
        key="workspace_file_select",
    )
    st.session_state["selected_file"] = selected

    target_path = (WORKSPACE_DIR / selected).resolve()
    if not target_path.exists() or not target_path.is_file():
        return

    file_bytes = target_path.read_bytes()
    st.caption(f"Size: {len(file_bytes):,} bytes")
    st.download_button(
        label=f"Download {target_path.name}",
        data=file_bytes,
        file_name=target_path.name,
        use_container_width=True,
    )

    ext = target_path.suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        st.image(str(target_path), caption=selected, use_container_width=True)
    elif ext == ".csv":
        try:
            import pandas as pd

            df = pd.read_csv(target_path)
            st.dataframe(df, use_container_width=True, height=240)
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
        st.code(target_path.read_text(encoding="utf-8", errors="replace")[:6000], language=lang)


def _render_history_drawer(memory: AOSMemory) -> None:
    with st.expander("Task History Drawer (SQLite Memory)", expanded=False):
        tasks = memory.get_recent_tasks(limit=15)
        if not tasks:
            st.info("No executed tasks recorded yet.")
            return

        for task in tasks:
            status_icon = "✅" if task["status"] == "completed" else ("❌" if task["status"] == "failed" else "⏳")
            header = f"{status_icon} #{task['id']} [{task['provider']}/{task['model']}] — {task['prompt'][:75]}"
            with st.expander(header, expanded=False):
                st.write(f"**Status:** `{task['status']}` | **Exit Code:** `{task['final_exit_code']}` | **Created:** `{task['created_at']}`")
                if task["summary"]:
                    st.write(task["summary"])
                detail = memory.get_task_detail(task["id"])
                if detail and detail["artifacts"]:
                    st.write("**Artifacts:** " + ", ".join(f"`{a['rel_path']}`" for a in detail["artifacts"]))
                if detail and detail["steps"]:
                    for step in detail["steps"]:
                        st.markdown(f"- **[{step['phase'].upper()}]** {step['title']} (exit={step['exit_code']})")


def main() -> None:
    _init_state()
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    registry = ToolRegistry(WORKSPACE_DIR)
    memory = AOSMemory(DB_PATH)

    active_provider = st.session_state["llm_provider"]
    active_model = (
        st.session_state["gemini_model"]
        if active_provider == "gemini"
        else st.session_state["ollama_model"]
    )
    wake_word = st.session_state["wake_word"]

    # Top OS Status Bar
    st.markdown(
        f"""
        <div class="aos-topbar">
          <div class="aos-brand">
            <div class="aos-dots">
              <span class="aos-dot" style="background:#ef4444;"></span>
              <span class="aos-dot" style="background:#f59e0b;"></span>
              <span class="aos-dot" style="background:#10b981;"></span>
            </div>
            <div>
              <div class="aos-title">AOS // Agentic Operating System</div>
              <div class="aos-subtitle">Self-Healing Kernel • Contained Python Sandbox • SQLite Memory</div>
            </div>
          </div>
          <div class="aos-badges">
            <span class="aos-badge online">KERNEL: ONLINE</span>
            <span class="aos-badge">LLM: {active_provider.upper()} ({active_model})</span>
            <span class="aos-badge">WAKE: "{wake_word}"</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # OS Control Strip (LLM + Voice Controls)
    ctrl_c1, ctrl_c2, ctrl_c3, ctrl_c4 = st.columns([1.3, 1.5, 1.4, 1.0])
    with ctrl_c1:
        st.session_state["llm_provider"] = st.selectbox(
            "LLM Backend",
            options=["gemini", "ollama"],
            index=0 if st.session_state["llm_provider"] == "gemini" else 1,
        )
    with ctrl_c2:
        if st.session_state["llm_provider"] == "gemini":
            st.session_state["gemini_model"] = st.text_input(
                "Gemini Model",
                value=st.session_state["gemini_model"],
            )
        else:
            st.session_state["ollama_model"] = st.text_input(
                "Ollama Model",
                value=st.session_state["ollama_model"],
            )
    with ctrl_c3:
        st.session_state["wake_word"] = st.text_input(
            "Voice Wake Word",
            value=st.session_state["wake_word"],
        )
    with ctrl_c4:
        st.session_state["voice_listening"] = st.toggle(
            "Voice Wake Listener",
            value=st.session_state["voice_listening"],
        )

    left_col, main_col = st.columns([1.15, 2.25], gap="large")

    with left_col:
        _render_file_explorer(registry)

    with main_col:
        st.markdown('<div class="aos-panel-header">Command Dock & Voice I/O</div>', unsafe_allow_html=True)

        render_voice_component(
            wake_word=st.session_state["wake_word"],
            listening_enabled=st.session_state["voice_listening"],
            tts_message=st.session_state["tts_message"],
            tts_nonce=st.session_state["tts_nonce"],
        )

        demo_cols = st.columns(len(DEMO_PROMPTS))
        for idx, (label, demo_text) in enumerate(DEMO_PROMPTS):
            if demo_cols[idx].button(label, use_container_width=True, key=f"demo_btn_{idx}"):
                st.session_state["command_input"] = demo_text
                st.session_state["pending_prompt"] = demo_text

        prompt_col, btn_col = st.columns([4.2, 1.0])
        with prompt_col:
            user_prompt = st.text_input(
                "AOS Command Prompt",
                value=st.session_state["command_input"],
                placeholder='Enter a command or say "' + st.session_state["wake_word"] + ' ..."',
                label_visibility="collapsed",
            )
            st.session_state["command_input"] = user_prompt
        with btn_col:
            run_clicked = st.button("Execute", type="primary", use_container_width=True)

        prompt_to_run = None
        if run_clicked and user_prompt.strip():
            prompt_to_run = user_prompt.strip()
        elif st.session_state.get("pending_prompt"):
            prompt_to_run = st.session_state.pop("pending_prompt")

        st.markdown('<div class="aos-panel-header">Live Kernel Terminal</div>', unsafe_allow_html=True)
        terminal_box = st.container()

        if prompt_to_run:
            events_log: list[dict[str, Any]] = []
            with terminal_box:
                try:
                    kernel = AgenticKernel(
                        workspace_dir=WORKSPACE_DIR,
                        db_path=DB_PATH,
                        provider=st.session_state["llm_provider"],
                        model=(
                            st.session_state["gemini_model"]
                            if st.session_state["llm_provider"] == "gemini"
                            else st.session_state["ollama_model"]
                        ),
                        ollama_url=st.session_state["ollama_url"],
                    )
                    for ev in kernel.run_task(prompt_to_run):
                        ev_dict = ev.to_dict()
                        events_log.append(ev_dict)
                        _render_kernel_event(ev_dict)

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
                    _render_kernel_event(err_ev)
            st.rerun()
        else:
            with terminal_box:
                if st.session_state["last_events"]:
                    for ev_dict in st.session_state["last_events"]:
                        _render_kernel_event(ev_dict)
                else:
                    st.info("Kernel ready. Enter a command or click a demo preset above.")

    _render_history_drawer(memory)


if __name__ == "__main__":
    main()
