"""Bright, approachable SaaS-style Light Theme & Design System for AOS."""

from __future__ import annotations

import streamlit as st

AOS_THEME_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

  :root {
    --bg-canvas: #f6f7fb;
    --bg-card: #ffffff;
    --bg-soft: #eef2ff;
    --border-subtle: #e2e8f0;
    --border-accent: #c7d2fe;
    --text-main: #0f172a;
    --text-muted: #475569;
    --brand-primary: #4f46e5;
    --brand-hover: #4338ca;
    --mint: #059669;
    --amber: #d97706;
    --rose: #e11d48;
  }

  html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--text-main);
  }

  .stApp {
    background:
      radial-gradient(900px 420px at 0% 0%, rgba(79, 70, 229, 0.08), transparent 60%),
      radial-gradient(800px 420px at 100% 0%, rgba(16, 185, 129, 0.07), transparent 55%),
      #f6f7fb;
    color: var(--text-main);
  }

  header[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
    box-shadow: none !important;
  }

  [data-testid="stAppDeployButton"] {
    display: none !important;
  }

  section[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid var(--border-subtle);
  }

  div[data-testid="stMainBlockContainer"],
  .stMainBlockContainer,
  .block-container {
    padding-top: 4.5rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1380px !important;
  }

  /* Top Hero / Header Banner */
  .aos-hero-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 18px 24px;
    border-radius: 18px;
    background: linear-gradient(135deg, #ffffff 0%, #f5f7ff 100%);
    border: 1px solid var(--border-subtle);
    box-shadow: 0 8px 26px rgba(15, 23, 42, 0.05);
    margin-top: 0.75rem;
    margin-bottom: 28px;
  }

  .aos-brand-wrap {
    display: flex;
    align-items: center;
    gap: 14px;
  }

  .aos-logo-badge {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.05rem;
    box-shadow: 0 6px 16px rgba(79, 70, 229, 0.25);
    flex-shrink: 0;
  }

  .aos-page-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: 1.35rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.2;
  }

  .aos-page-sub {
    font-size: 0.9rem;
    color: #475569;
    margin-top: 3px;
  }

  .aos-status-group {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .aos-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #334155;
  }

  .aos-chip.ready {
    background: #ecfdf5;
    border-color: #a7f3d0;
    color: #065f46;
  }

  .aos-chip.indigo {
    background: #eef2ff;
    border-color: #c7d2fe;
    color: #3730a3;
  }

  /* Onboarding Guide Strip */
  .aos-guide-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }

  .aos-guide-step {
    background: #ffffff;
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
  }

  .aos-step-num {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #4f46e5;
    background: #eef2ff;
    padding: 3px 9px;
    border-radius: 999px;
    margin-bottom: 6px;
  }

  .aos-step-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 700;
    font-size: 0.95rem;
    color: #0f172a;
    margin-bottom: 3px;
  }

  .aos-step-desc {
    font-size: 0.83rem;
    color: #475569;
    line-height: 1.4;
  }

  .aos-section-heading {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.02rem;
    font-weight: 700;
    color: #0f172a;
    margin: 8px 0 8px 0;
  }

  .aos-card {
    background: #ffffff;
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    margin-bottom: 12px;
  }

  .aos-kpi-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }

  .aos-kpi-card {
    background: #ffffff;
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
  }

  .aos-kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: #64748b;
  }

  .aos-kpi-value {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.6rem;
    font-weight: 800;
    color: #0f172a;
    margin-top: 4px;
  }

  /* Plain-English Activity Cards */
  .aos-activity-item {
    border-radius: 12px;
    padding: 12px 15px;
    margin-bottom: 8px;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #4f46e5;
  }
  .aos-activity-item.plan { border-left-color: #7c3aed; background: #faf8ff; }
  .aos-activity-item.self_heal { border-left-color: #d97706; background: #fffbeb; }
  .aos-activity-item.complete, .aos-activity-item.verify { border-left-color: #059669; background: #ecfdf5; }
  .aos-activity-item.error { border-left-color: #e11d48; background: #fff1f2; }

  .aos-activity-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-weight: 600;
    font-size: 0.9rem;
    color: #0f172a;
  }

  .aos-activity-badge {
    font-size: 0.74rem;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.06);
    color: #334155;
  }

  /* Sidebar brand */
  .aos-side-card {
    padding: 12px 14px;
    border-radius: 14px;
    background: linear-gradient(135deg, #eef2ff 0%, #f5f3ff 100%);
    border: 1px solid #c7d2fe;
    margin-bottom: 14px;
  }

  .aos-side-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1rem;
    color: #1e1b4b;
  }

  .aos-side-sub {
    font-size: 0.78rem;
    color: #4338ca;
    margin-top: 2px;
  }

  /* Inputs & Buttons */
  .stTextInput > div > div > input,
  .stTextArea > div > div > textarea {
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    color: #0f172a !important;
    border-radius: 12px !important;
  }

  .stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
  }
</style>
"""


def inject_theme() -> None:
    """Inject the global Light SaaS Assistant theme CSS."""
    st.markdown(AOS_THEME_CSS, unsafe_allow_html=True)
