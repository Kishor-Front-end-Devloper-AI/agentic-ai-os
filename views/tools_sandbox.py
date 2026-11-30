"""Page 4: Quick Tools — Easy Web Search, Webpage Reader & Direct Python Runner."""

from __future__ import annotations

import streamlit as st

from ui.shared import (
    init_os_state,
    render_os_header,
    render_sidebar_telemetry,
)


def render() -> None:
    registry, memory = init_os_state()
    render_sidebar_telemetry(registry, memory)
    render_os_header(
        "Quick Tools",
        "Run standalone web searches, read any webpage cleanly, or test Python snippets",
    )

    tab_web, tab_py, tab_about = st.tabs(["🌐 Web Search & Reader", "🐍 Run Python Snippet", "🧩 Built-in Capabilities"])

    with tab_web:
        st.markdown('<div class="aos-section-heading">Search the Web</div>', unsafe_allow_html=True)
        q = st.text_input("What do you want to search?", placeholder="e.g. Latest renewable energy statistics 2026")
        if st.button("Search Now", type="primary") and q.strip():
            out = registry.web_search(q.strip(), max_results=5)
            if out.get("ok"):
                for item in out.get("results", []):
                    st.markdown(f"- **[{item['title']}]({item['href']})** — {item['body']}")
            else:
                st.error(out.get("error", "Search failed"))

        st.divider()
        st.markdown('<div class="aos-section-heading">Extract Clean Text from Any Webpage</div>', unsafe_allow_html=True)
        url = st.text_input("Paste a website link", placeholder="https://example.com")
        if st.button("Read Webpage") and url.strip():
            page = registry.fetch_webpage(url.strip())
            if page.get("ok"):
                st.subheader(page.get("title") or url)
                st.text_area("Extracted Page Text", value=page.get("content", ""), height=260)
            else:
                st.error(page.get("error", "Could not load that webpage"))

    with tab_py:
        st.markdown('<div class="aos-section-heading">Safe Python Runner</div>', unsafe_allow_html=True)
        st.caption("Code runs safely inside your `workspace/` folder with a built-in time limit.")
        sample_code = (
            "from datetime import datetime\n"
            "print('Hello from AOS! Current time:', datetime.now().strftime('%H:%M:%S'))\n"
        )
        code_input = st.text_area("Python Code", value=sample_code, height=200, key="sandbox_code_area")
        filename_opt = st.text_input("Optional file name to save as", placeholder="e.g. my_script.py")

        if st.button("Run Code", type="primary"):
            res = registry.run_python(
                code=code_input,
                filename=filename_opt.strip() or None,
                timeout=int(st.session_state["sandbox_timeout"]),
            )
            c1, c2 = st.columns(2)
            c1.metric("Status", "Success" if res["exit_code"] == 0 else f"Error ({res['exit_code']})")
            c2.metric("Run Time", f"{res['duration_ms']} ms")
            if res["stdout"]:
                st.markdown("**Output**")
                st.code(res["stdout"], language="text")
            if res["stderr"]:
                st.markdown("**Error Details**")
                st.error(res["stderr"])

    with tab_about:
        st.markdown('<div class="aos-section-heading">What the Assistant Can Do For You</div>', unsafe_allow_html=True)
        friendly_descriptions = {
            "run_python": ("📊 Calculations, Charts & Data", "Writes and executes Python scripts safely inside workspace/ to crunch numbers, build CSVs, and create PNG charts."),
            "read_file": ("📖 Read Your Files", "Opens spreadsheets, notes, or scripts stored in your workspace folder."),
            "write_file": ("✍️ Create & Save Files", "Saves summaries, reports, and data files directly into workspace/."),
            "list_workspace": ("📁 Check Saved Files", "Lists all files currently available in your workspace folder."),
            "web_search": ("🔍 Search the Internet", "Finds up-to-date information using DuckDuckGo."),
            "fetch_webpage": ("🌐 Read Articles & Pages", "Extracts readable text from any public webpage link."),
        }
        for tool in registry.list_tools():
            title, desc = friendly_descriptions.get(tool["name"], (tool["name"], tool["description"]))
            st.markdown(
                f"""
                <div class="aos-card">
                  <div style="font-weight:700;color:#4f46e5;font-size:0.96rem;">{title}</div>
                  <div style="color:#475569;font-size:0.88rem;margin-top:4px;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


render()
