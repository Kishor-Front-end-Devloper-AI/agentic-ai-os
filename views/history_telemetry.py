"""Page 3: Past Tasks — View Completed Work, Summary Stats & One-Click Re-run."""

from __future__ import annotations

import streamlit as st

from ui.shared import (
    init_os_state,
    render_kernel_event,
    render_os_header,
    render_sidebar_telemetry,
)


def render() -> None:
    registry, memory = init_os_state()
    render_sidebar_telemetry(registry, memory)
    render_os_header(
        "Past Tasks",
        "Review everything your assistant has done and re-run any request with one click",
    )

    tasks = memory.get_recent_tasks(limit=100)
    total = len(tasks)
    completed = sum(1 for t in tasks if t["status"] == "completed")
    failed = sum(1 for t in tasks if t["status"] == "failed")
    success_rate = (completed / total * 100.0) if total else 0.0

    st.markdown(
        f"""
        <div class="aos-kpi-row">
          <div class="aos-kpi-card">
            <div class="aos-kpi-label">Total Tasks</div>
            <div class="aos-kpi-value">{total}</div>
          </div>
          <div class="aos-kpi-card">
            <div class="aos-kpi-label">Completed</div>
            <div class="aos-kpi-value" style="color:#059669;">{completed}</div>
          </div>
          <div class="aos-kpi-card">
            <div class="aos-kpi-label">Needs Attention</div>
            <div class="aos-kpi-value" style="color:#e11d48;">{failed}</div>
          </div>
          <div class="aos-kpi-card">
            <div class="aos-kpi-label">Success Rate</div>
            <div class="aos-kpi-value" style="color:#4f46e5;">{success_rate:.0f}%</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not tasks:
        st.info("You haven't run any tasks yet. Head to Home & Assistant to try one!")
        return

    f1, f2 = st.columns([2.2, 1.0])
    with f1:
        query = st.text_input("Search past requests", placeholder="e.g. sales, chart, summary").strip().lower()
    with f2:
        status_filter = st.selectbox("Filter by status", options=["all", "completed", "failed", "running"])

    filtered = [
        t
        for t in tasks
        if (status_filter == "all" or t["status"] == status_filter)
        and (not query or query in t["prompt"].lower())
    ]

    if not filtered:
        st.warning("No matching tasks found.")
        return

    labels = [
        f"Task #{t['id']} ({t['status'].title()}) — {t['prompt'][:75]}"
        for t in filtered
    ]
    chosen_idx = st.selectbox("Pick a task to inspect", options=range(len(filtered)), format_func=lambda i: labels[i])
    selected_task = filtered[chosen_idx]
    detail = memory.get_task_detail(selected_task["id"])

    if not detail:
        return

    c_info, c_action = st.columns([3.0, 1.1])
    with c_info:
        st.markdown(f"**Request:** {detail['prompt']}")
        st.caption(f"Status: {detail['status'].title()} • Created: {detail['created_at']}")
        if detail.get("summary"):
            st.success(detail["summary"]) if detail["status"] == "completed" else st.warning(detail["summary"])
    with c_action:
        if st.button("🔁 Re-run This Task", type="primary", use_container_width=True):
            st.session_state["command_input"] = detail["prompt"]
            st.session_state["pending_prompt"] = detail["prompt"]
            st.switch_page("views/command_center.py")

    if detail.get("artifacts"):
        st.markdown('<div class="aos-section-heading">Files Created</div>', unsafe_allow_html=True)
        st.write(", ".join(f"`{a['rel_path']}` ({a['size_bytes']:,} bytes)" for a in detail["artifacts"]))

    st.markdown('<div class="aos-section-heading">Step-by-Step Activity Log</div>', unsafe_allow_html=True)
    if not detail.get("steps"):
        st.caption("No detailed steps were logged for this task.")
    else:
        for step in detail["steps"]:
            render_kernel_event(step, show_technical=False)


render()
