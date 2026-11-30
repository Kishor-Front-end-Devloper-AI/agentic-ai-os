"""Playwright E2E verification for the friendly Light-Theme Multi-Page AOS Workspace."""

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

        # Page 1: Home & Assistant
        page.wait_for_selector("text=AOS Assistant Workspace", timeout=25000)
        assert page.locator('[data-testid="stException"]').count() == 0

        body_text = page.locator("body").inner_text()
        assert "Describe what you need" in body_text
        assert "What would you like me to do?" in body_text
        assert "Your Files & Results" in body_text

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
        assert voice_found, "Voice component (#aos-voice-hud) was not found on Home & Assistant."

        # Navigate across all remaining multipage views in the sidebar
        nav_targets = [
            ("My Files", "View, upload, edit, and download files"),
            ("Past Tasks", "Review everything your assistant has done"),
            ("Quick Tools", "Run standalone web searches"),
            ("Settings & Voice", "Choose Cloud or Offline AI"),
            ("Home & Assistant", "AOS Assistant Workspace"),
        ]
        for nav_label, expected_text in nav_targets:
            sidebar = page.locator('[data-testid="stSidebar"]')
            sidebar.get_by_text(nav_label, exact=False).first.click()
            page.wait_for_selector(f"text={expected_text}", timeout=15000)
            exceptions = page.locator('[data-testid="stException"]').count()
            assert exceptions == 0, f"Found {exceptions} exception(s) on page {nav_label}."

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
        cmd_input.blur()
        page.get_by_role("button", name="Run Task").click()

        page.wait_for_selector("text=Completed", timeout=120000)
        exceptions = page.locator('[data-testid="stException"]').count()
        assert exceptions == 0, f"Found {exceptions} Streamlit exception banner(s) after execution."

        page.wait_for_selector("text=test_chart.png", timeout=20000)
        if not os.getenv("AOS_APP_URL"):
            assert chart_path.exists(), "Expected workspace/test_chart.png to be generated."
            assert chart_path.stat().st_size > 1000, "Generated test_chart.png is unexpectedly small."

        browser.close()
