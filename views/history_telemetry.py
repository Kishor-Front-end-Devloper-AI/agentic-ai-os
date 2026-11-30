"""Page 3: Task History & Telemetry — Persistent SQLite Execution Logs & Replay."""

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
        "AOS // Task History & Telemetry",
        "SQLite Persistent Kernel Memory (aos_memory.db)",
    )

    tasks = memory.get_recent_tasks(limit=100)
    total = len(tasks)
    completed = sum(1 for t in tasks if t["status"] == "completed")
    failed = sum(1 for t in tasks if t["status"] == "failed")
    success_rate = (completed / total * 100.0) if total else 0.0

    st.markdown(
        f"""
        <div class="aos-kpi-grid">
          <div class="aos-kpi">
            <div class="aos-kpi-label">Total Logged Tasks</div>
            <div class="aos-kpi-value">{total}</div>
          </div>
          <div class="aos-kpi">
            <div class="aos-kpi-label">Completed</div>
            <div class="aos-kpi-value" style="color:#34d399;">{completed}</div>
          </div>
          <div class="aos-kpi">
            <div class="aos-kpi-label">Failed</div>
            <div class="aos-kpi-value" style="color:#fb7185;">{failed}</div>
          </div>
          <div class="aos-kpi">
            <div class="aos-kpi-label">Success Rate</div>
            <div class="aos-kpi-value" style="color:#22d3ee;">{success_rate:.0f}%</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not tasks:
        st.info("No tasks logged in `aos_memory.db` yet. Run a command in Command Center.")
        return

    f1, f2 = st.columns([2.2, 1.0])
    with f1:
        query = st.text_input("Search prompt history", placeholder="Filter by keyword...").strip().lower()
    with f2:
        status_filter = st.selectbox("Status Filter", options=["all", "completed", "failed", "running"])

    filtered = [
        t
        for t in tasks
        if (status_filter == "all" or t["status"] == status_filter)
        and (not query or query in t["prompt"].lower())
    ]

    if not filtered:
        st.warning("No tasks match the current filter.")
        return

    labels = [
        f"#{t['id']} [{t['status'].upper()}] {t['provider']}/{t['model']} — {t['prompt'][:72]}"
        for t in filtered
    ]
    chosen_idx = st.selectbox("Select Logged Task", options=range(len(filtered)), format_func=lambda i: labels[i])
    selected_task = filtered[chosen_idx]
    detail = memory.get_task_detail(selected_task["id"])

    if not detail:
        return

    c_info, c_action = st.columns([3.2, 1.0])
    with c_info:
        st.markdown(f"**Prompt:** {detail['prompt']}")
        st.caption(
            f"ID #{detail['id']} • Provider: `{detail['provider']}/{detail['model']}` • "
            f"Exit Code: `{detail['final_exit_code']}` • Attempts: `{detail['attempts']}` • Created: `{detail['created_at']}`"
        )
        if detail.get("summary"):
            st.info(detail["summary"])
    with c_action:
        if st.button("Re-run in Command Center", type="primary", use_container_width=True):
            st.session_state["command_input"] = detail["prompt"]
            st.session_state["pending_prompt"] = detail["prompt"]
            st.switch_page("views/command_center.py")

    if detail.get("artifacts"):
        st.markdown('<div class="aos-section-label">Generated Artifacts</div>', unsafe_allow_html=True)
        st.write(", ".join(f"`{a['rel_path']}` ({a['size_bytes']:,} bytes)" for a in detail["artifacts"]))

    st.markdown('<div class="aos-section-label">Kernel Execution Trace</div>', unsafe_allow_html=True)
    if not detail.get("steps"):
        st.caption("No kernel steps recorded for this task.")
    else:
        for step in detail["steps"]:
            render_kernel_event(step)


render()
