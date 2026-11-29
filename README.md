---
title: AOS - Agentic Operating System
emoji: 🖥️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# AOS — Agentic Operating System

A browser-based, desktop-styled **Agentic Operating System** powered by an autonomous self-debugging kernel (`Plan -> Act -> Observe -> Self-Heal -> Verify`), an isolated Python execution sandbox, a contained virtual workspace, SQLite persistent memory, and browser-native continuous wake-word voice control.

## Architecture

```mermaid
flowchart TD
    User["User (Text / Voice Wake Word)"] --> UI["Desktop OS Web Shell (app.py + ui/voice_component.py)"]
    UI --> Kernel["Agentic Kernel (kernel/agent.py)"]
    Kernel -->|"Cloud API"| Gemini["Google Gemini (gemini-3.8-flash + fallback)"]
    Kernel -->|"Offline Local"| Ollama["Local Ollama (/api/chat)"]
    Kernel --> Tools["Tool Registry (tools/registry.py)"]
    Tools --> Sandbox["Sandboxed Executor (sandbox/executor.py, 20s timeout)"]
    Sandbox --> Workspace["workspace/ (Contained Artifacts)"]
    Tools --> Web["DuckDuckGo Search & Webpage Fetcher"]
    Kernel -->|"Non-zero exit_code + stderr (up to 3x)"| Kernel
    Kernel --> Memory["SQLite Persistent Memory (aos_memory.db)"]
    Memory --> UI
    Workspace --> UI
```

## Key Features

- **Autonomous Self-Healing Kernel (`kernel/agent.py`):** Executes tasks in a structured `Plan -> Act -> Observe -> Self-Heal -> Verify` loop, streaming live `KernelEvent` telemetry to the terminal. Automatically feeds `stderr` back into the LLM for up to 3 self-healing retries on non-zero exit codes.
- **Dual LLM Support:** Runs with **Google Gemini** (`GEMINI_API_KEY`) out of the box and supports **Local Ollama** (`http://localhost:11434`) for offline laptop execution.
- **Contained Python Sandbox (`sandbox/executor.py`):** Isolates script execution inside `workspace/` with a strict 20-second timeout, path-traversal containment, dangerous-command pattern filtering, headless `MPLBACKEND=Agg`, and full `stdout`/`stderr`/`exit_code` capture.
- **SQLite Persistent Memory (`kernel/memory.py`):** Logs all tasks, kernel steps, exit codes, and generated artifacts in `aos_memory.db` for the History Drawer.
- **Browser-Native Voice I/O (`ui/voice_component.py`):** Continuous Web Speech API passive wake-word listener (customizable, default `"Hey rama"`), push-to-talk capture, and spoken TTS status feedback on completion.
- **Desktop OS Web Shell (`app.py`):** Dark-mode workspace with Top OS Status Bar, Live File Explorer & Artifact Previewer (`.png`, `.csv`, `.md`, `.py`, upload & download), Command Dock with 3 one-click demo presets, Live Kernel Terminal, and SQLite History Drawer.

## Setup & Usage

### 1. Local Setup (Cloud Gemini or Local Ollama)

```bash
git clone https://github.com/Kishor-Front-end-Devloper-AI/agentic-ai-os.git
cd agentic-ai-os
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your GEMINI_API_KEY (or set LLM_PROVIDER=ollama)
streamlit run app.py
```

### 2. Local Offline Mode (Ollama)

```bash
ollama pull qwen2.5-coder:7b
ollama serve
```
In the Top OS Control Strip, switch **LLM Backend** from `gemini` to `ollama`.

### 3. Running Tests

```bash
pytest -v
```

## Deployment & Verification Status

- **GitHub Repository:** https://github.com/Kishor-Front-end-Devloper-AI/agentic-ai-os
- **Hugging Face Space (`Kishuu-K/agentic-ai-os`):**
  - Ready for one-command deployment (`python deploy_hf.py` using `Dockerfile` + `sdk: docker` + `app_port: 7860`).
  - *Note:* Direct automated creation on `Kishuu-K` currently returns `402 Payment Required` because Hugging Face deprecated the native `streamlit` Space SDK (`400 Bad Request`) and requires a Hugging Face PRO subscription for `docker`/`gradio` compute Spaces.
- **Verified E2E Suite:** `pytest -v` (`10 passed` including Playwright headless Streamlit + live Gemini `test_chart.png` & `sales_data.csv` generation). To verify against any deployed URL, run:
  ```bash
  AOS_APP_URL=https://your-space-url pytest tests/test_live_deployment.py -v
  ```
