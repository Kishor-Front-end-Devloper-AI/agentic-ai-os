"""Playwright E2E verification for AOS (local headless or live deployment URL)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Iterator

import pytest
import requests
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def aos_url() -> Iterator[str]:
    """Return AOS_APP_URL if set, otherwise boot a temporary local Streamlit server."""
    live_url = os.getenv("AOS_APP_URL", "").strip()
    if live_url:
        yield live_url.rstrip("/")
        return

    port = 8506
    url = f"http://127.0.0.1:{port}"
    log_file = tempfile.NamedTemporaryFile(mode="w+", suffix=".log", delete=False, encoding="utf-8")
    log_path = Path(log_file.name)
    log_file.close()

    with log_path.open("w", encoding="utf-8") as sink:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "app.py",
                f"--server.port={port}",
                "--server.headless=true",
                "--server.address=127.0.0.1",
            ],
            cwd=str(ROOT_DIR),
            stdout=sink,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(40):
                try:
                    resp = requests.get(url, timeout=2)
                    if resp.status_code == 200:
                        break
                except Exception:
                    time.sleep(0.5)
            else:
                raise RuntimeError("Local Streamlit server failed to become ready on port 8506.")

            yield url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

    out = log_path.read_text(encoding="utf-8", errors="replace")
    log_path.unlink(missing_ok=True)
    assert "Traceback" not in out, f"Runtime traceback detected in Streamlit logs:\n{out}"


def test_ui_renders_cleanly(aos_url: str) -> None:
    resp = requests.get(aos_url, timeout=15)
    assert resp.status_code == 200

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(aos_url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector("text=AOS // Agentic Operating System", timeout=25000)
        page.wait_for_selector("text=File Explorer & Artifacts", timeout=15000)
        page.wait_for_selector("text=Command Dock & Voice I/O", timeout=15000)

        exceptions = page.locator('[data-testid="stException"]').count()
        assert exceptions == 0, f"Found {exceptions} Streamlit exception banner(s)."

        body_text = page.locator("body").inner_text().upper()
        assert "LIVE KERNEL TERMINAL" in body_text

        # Wait briefly for embedded components.html iframe to render
        voice_found = False
        for _ in range(20):
            for frame in page.frames:
                try:
                    if "aos-voice-hud" in frame.content():
                        voice_found = True
                        break
                except Exception:
                    continue
            if voice_found:
                break
            time.sleep(0.3)

        assert voice_found, "Voice component (#aos-voice-hud) was not found in rendered DOM."
        browser.close()


def test_e2e_prompt_execution(aos_url: str) -> None:
    prompt = "Generate a sample sales CSV with 5 rows and plot a bar chart saved as test_chart.png"
    chart_path = ROOT_DIR / "workspace" / "test_chart.png"
    if chart_path.exists() and not os.getenv("AOS_APP_URL"):
        chart_path.unlink()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(aos_url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector('input[aria-label="AOS Command Prompt"]', timeout=25000)

        cmd_input = page.locator('input[aria-label="AOS Command Prompt"]')
        cmd_input.fill(prompt)
        cmd_input.press("Enter")
        page.get_by_role("button", name="Execute").click()

        page.wait_for_selector("text=[COMPLETE]", timeout=90000)
        exceptions = page.locator('[data-testid="stException"]').count()
        assert exceptions == 0, f"Found {exceptions} Streamlit exception banner(s) after execution."

        if not os.getenv("AOS_APP_URL"):
            assert chart_path.exists(), "Expected workspace/test_chart.png to be generated."
            assert chart_path.stat().st_size > 1000, "Generated test_chart.png is unexpectedly small."
        else:
            page.wait_for_selector("text=test_chart.png", timeout=15000)

        browser.close()
