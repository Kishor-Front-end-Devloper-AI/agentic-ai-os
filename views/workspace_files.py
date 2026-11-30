"""Page 2: Workspace & Files — Virtual File System, Upload/Download, Preview & Editor."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from ui.shared import (
    WORKSPACE_DIR,
    init_os_state,
    render_file_preview,
    render_os_header,
    render_sidebar_telemetry,
)


def render() -> None:
    registry, memory = init_os_state()
    render_sidebar_telemetry(registry, memory)
    render_os_header(
        "AOS // Workspace & Files",
        "Contained Virtual File System (workspace/) • Artifact Preview & Editor",
    )

    files = registry.list_workspace().get("files", [])
    total_bytes = sum(f["size_bytes"] for f in files)

    st.markdown(
        f"""
        <div class="aos-kpi-grid">
          <div class="aos-kpi">
            <div class="aos-kpi-label">Workspace Files</div>
            <div class="aos-kpi-value">{len(files)}</div>
          </div>
          <div class="aos-kpi">
            <div class="aos-kpi-label">Total Volume</div>
            <div class="aos-kpi-value">{total_bytes / 1024:.1f} KB</div>
          </div>
          <div class="aos-kpi">
            <div class="aos-kpi-label">Containment Root</div>
            <div class="aos-kpi-value" style="font-size:1.05rem;">workspace/</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.05, 1.95], gap="large")

    with left_col:
        st.markdown('<div class="aos-section-label">Upload & Filter</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader("Upload file into workspace/", accept_multiple_files=False, key="wf_uploader")
        if uploaded is not None:
            dest = WORKSPACE_DIR / Path(uploaded.name).name
            dest.write_bytes(uploaded.getvalue())
            st.session_state["selected_file"] = dest.name
            st.toast(f"Uploaded {dest.name}")
            st.rerun()

        search_q = st.text_input("Filter by filename", placeholder="e.g. .png, sales, report").strip().lower()
        cat = st.segmented_control(
            "Type Filter",
            options=["All", "Images", "CSV", "Code", "Docs"],
            default="All",
        )

        ext_groups = {
            "Images": {".png", ".jpg", ".jpeg", ".webp"},
            "CSV": {".csv"},
            "Code": {".py", ".json", ".yaml", ".yml"},
            "Docs": {".md", ".txt", ".log"},
        }

        filtered = []
        for item in files:
            if search_q and search_q not in item["rel_path"].lower():
                continue
            if cat and cat != "All" and item["ext"] not in ext_groups.get(cat, set()):
                continue
            filtered.append(item)

        if not filtered:
            st.info("No matching files in workspace/.")
        else:
            names = [f["rel_path"] for f in filtered]
            default_idx = names.index(st.session_state["selected_file"]) if st.session_state.get("selected_file") in names else 0
            selected = st.radio("Workspace Directory", options=names, index=default_idx, key="wf_file_radio")
            st.session_state["selected_file"] = selected

    with right_col:
        st.markdown('<div class="aos-section-label">Artifact Inspector & Editor</div>', unsafe_allow_html=True)
        sel = st.session_state.get("selected_file")
        if not sel:
            st.info("Select a file on the left to inspect, edit, or download.")
            return

        target = (WORKSPACE_DIR / sel).resolve()
        if not target.exists():
            st.info("Selected file no longer exists.")
            return

        preview_tab, edit_tab = st.tabs(["Preview & Download", "Inline Text Editor"])
        with preview_tab:
            render_file_preview(target, sel)
            if st.button(f"Delete {target.name}", type="secondary"):
                target.unlink(missing_ok=True)
                st.session_state["selected_file"] = None
                st.toast(f"Deleted {target.name}")
                st.rerun()

        with edit_tab:
            if target.suffix.lower() in {".py", ".md", ".txt", ".csv", ".json", ".yaml", ".yml", ".log"}:
                content = target.read_text(encoding="utf-8", errors="replace")
                updated = st.text_area("Edit File Content", value=content, height=360, key=f"editor_{sel}")
                if st.button("Save Changes", type="primary"):
                    target.write_text(updated, encoding="utf-8")
                    st.success(f"Saved {sel}")
            else:
                st.info("Inline editing is available for UTF-8 text, CSV, Markdown, JSON, and Python files.")


render()
