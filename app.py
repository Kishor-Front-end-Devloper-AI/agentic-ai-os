"""AOS (Agentic Operating System) — Multi-Page Neural Shell Entrypoint."""

from __future__ import annotations

import streamlit as st

from ui.theme import inject_theme

st.set_page_config(
    page_title="AOS | Agentic Operating System",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()

pages = [
    st.Page("views/command_center.py", title="Command Center", icon="⚡", default=True),
    st.Page("views/workspace_files.py", title="Workspace & Files", icon="📁"),
    st.Page("views/history_telemetry.py", title="Task History", icon="📜"),
    st.Page("views/tools_sandbox.py", title="Tools & Sandbox", icon="🧪"),
    st.Page("views/settings.py", title="System Settings", icon="⚙️"),
]

navigation = st.navigation(pages, position="sidebar")
navigation.run()
