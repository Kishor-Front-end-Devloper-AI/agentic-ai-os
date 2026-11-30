"""Centralized Neural-Glass OS design system and CSS for AOS."""

from __future__ import annotations

import streamlit as st

AOS_THEME_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

  :root {
    --aos-bg: #07090e;
    --aos-panel: rgba(14, 19, 30, 0.80);
    --aos-panel-strong: rgba(18, 25, 39, 0.94);
    --aos-border: rgba(148, 163, 184, 0.14);
    --aos-border-glow: rgba(34, 211, 238, 0.34);
    --aos-text: #f1f5f9;
    --aos-muted: #94a3b8;
    --aos-cyan: #22d3ee;
    --aos-mint: #34d399;
    --aos-violet: #a78bfa;
    --aos-amber: #fbbf24;
    --aos-rose: #fb7185;
  }

  html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }

  .stApp {
    background:
      radial-gradient(900px 520px at 8% -5%, rgba(34, 211, 238, 0.11), transparent 60%),
      radial-gradient(800px 480px at 92% 4%, rgba(167, 139, 250, 0.10), transparent 60%),
      radial-gradient(700px 500px at 50% 100%, rgba(16, 185, 129, 0.06), transparent 65%),
      #07090e;
    color: var(--aos-text);
  }

  header[data-testid="stHeader"] {
    background: rgba(7, 9, 14, 0.72);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid rgba(148, 163, 184, 0.08);
  }

  section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b0f18 0%, #07090f 100%);
    border-right: 1px solid rgba(148, 163, 184, 0.12);
  }

  .block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.2rem;
    max-width: 1440px;
  }

  /* OS Window Header */
  .aos-os-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    padding: 16px 22px;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(16, 22, 36, 0.92), rgba(11, 15, 24, 0.88));
    border: 1px solid var(--aos-border);
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    margin-bottom: 18px;
  }

  .aos-header-left {
    display: flex;
    align-items: center;
    gap: 14px;
  }

  .aos-traffic {
    display: flex;
    gap: 7px;
    padding: 6px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.06);
  }

  .aos-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
  }

  .aos-page-title {
    font-family: 'Space Grotesk', 'Inter', sans-serif;
    font-size: 1.28rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: #f8fafc;
    line-height: 1.2;
  }

  .aos-page-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    color: var(--aos-muted);
    margin-top: 2px;
  }

  .aos-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .aos-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.73rem;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: #cbd5e1;
  }

  .aos-pill.online {
    border-color: rgba(52, 211, 153, 0.42);
    background: rgba(16, 185, 129, 0.12);
    color: #6ee7b7;
  }

  .aos-pill.accent {
    border-color: rgba(34, 211, 238, 0.35);
    background: rgba(34, 211, 238, 0.10);
    color: #67e8f9;
  }

  .aos-section-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--aos-cyan);
    margin: 6px 0 10px 0;
  }

  .aos-glass-card {
    border-radius: 14px;
    padding: 16px 18px;
    background: var(--aos-panel);
    border: 1px solid var(--aos-border);
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
    margin-bottom: 12px;
  }

  .aos-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }

  .aos-kpi {
    padding: 14px 16px;
    border-radius: 14px;
    background: linear-gradient(160deg, rgba(17, 24, 39, 0.92), rgba(10, 14, 23, 0.9));
    border: 1px solid var(--aos-border);
  }

  .aos-kpi-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    color: var(--aos-muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }

  .aos-kpi-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.55rem;
    font-weight: 700;
    color: #f8fafc;
    margin-top: 4px;
  }

  /* Kernel Step Timeline Cards */
  .kernel-step {
    border-radius: 12px;
    padding: 11px 15px;
    margin-bottom: 8px;
    background: rgba(15, 23, 42, 0.86);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-left: 4px solid var(--aos-cyan);
  }

  .kernel-step.plan { border-left-color: var(--aos-violet); }
  .kernel-step.self_heal { border-left-color: var(--aos-amber); }
  .kernel-step.complete, .kernel-step.verify { border-left-color: var(--aos-mint); }
  .kernel-step.error { border-left-color: var(--aos-rose); }

  .kernel-step-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 600;
    color: #e2e8f0;
  }

  .kernel-step.plan .kernel-step-tag { color: #c4b5fd; }
  .kernel-step.act .kernel-step-tag, .kernel-step.observe .kernel-step-tag { color: #67e8f9; }
  .kernel-step.self_heal .kernel-step-tag { color: #fcd34d; }
  .kernel-step.complete .kernel-step-tag, .kernel-step.verify .kernel-step-tag { color: #6ee7b7; }
  .kernel-step.error .kernel-step-tag { color: #fda4af; }

  .kernel-exit {
    font-size: 0.71rem;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.10);
    color: #cbd5e1;
  }

  /* Sidebar brand block */
  .aos-side-brand {
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(34, 211, 238, 0.06);
    border: 1px solid rgba(34, 211, 238, 0.20);
    margin-bottom: 12px;
  }

  .aos-side-brand-title {
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
    font-size: 0.98rem;
    color: #f8fafc;
  }

  .aos-side-brand-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.70rem;
    color: #94a3b8;
    margin-top: 2px;
  }

  /* Input & button polish */
  .stTextInput > div > div > input,
  .stTextArea > div > div > textarea,
  .stSelectbox > div > div {
    background-color: rgba(15, 23, 42, 0.88) !important;
    border-color: rgba(148, 163, 184, 0.22) !important;
    color: #f1f5f9 !important;
    border-radius: 10px !important;
  }

  .stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: transform 0.12s ease, border-color 0.15s ease !important;
  }

  .stButton > button:hover {
    transform: translateY(-1px);
  }
</style>
"""


def inject_theme() -> None:
    """Inject the global Neural-Glass OS theme CSS."""
    st.markdown(AOS_THEME_CSS, unsafe_allow_html=True)
