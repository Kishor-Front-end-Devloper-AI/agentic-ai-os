"""AOS (Agentic Operating System) — Friendly Multi-Page Assistant Entrypoint."""

from __future__ import annotations

import streamlit as st

from ui.theme import inject_theme

st.set_page_config(
    page_title="AOS | AI Workspace Assistant",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()

pages = [
    st.Page("views/command_center.py", title="Home & Assistant", icon="🏠", default=True),
    st.Page("views/workspace_files.py", title="My Files", icon="📂"),
    st.Page("views/history_telemetry.py", title="Past Tasks", icon="🕒"),
    st.Page("views/tools_sandbox.py", title="Quick Tools", icon="🧰"),
    st.Page("views/settings.py", title="Settings & Voice", icon="⚙️"),
]

navigation = st.navigation(pages, position="sidebar")
navigation.run()
