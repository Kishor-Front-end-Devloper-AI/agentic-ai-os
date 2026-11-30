"""Page 4: Tools & Sandbox — Interactive Tool Registry, Python Sandbox & Web Tools."""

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
        "AOS // Tools & Sandbox",
        "Direct Contained Python Sandbox & Modular OS Tool Playground",
    )

    tab_py, tab_web, tab_reg = st.tabs(["Python Sandbox Runner", "Web Search & Fetch", "Registered OS Tools"])

    with tab_py:
        st.markdown('<div class="aos-section-label">Contained Python REPL (workspace/)</div>', unsafe_allow_html=True)
        sample_code = (
            "import platform, sys\n"
            "from pathlib import Path\n\n"
            "print('Python:', sys.version.split()[0])\n"
            "print('CWD:', Path.cwd())\n"
        )
        code_input = st.text_area("Python Code", value=sample_code, height=220, key="sandbox_code_area")
        filename_opt = st.text_input("Optional script filename inside workspace/", placeholder="e.g. quick_test.py")

        if st.button("Run in Sandbox", type="primary"):
            res = registry.run_python(
                code=code_input,
                filename=filename_opt.strip() or None,
                timeout=int(st.session_state["sandbox_timeout"]),
            )
            m1, m2, m3 = st.columns(3)
            m1.metric("Exit Code", res["exit_code"])
            m2.metric("Duration", f"{res['duration_ms']} ms")
            m3.metric("Blocked / Timed Out", f"{res['blocked']} / {res['timed_out']}")
            if res["stdout"]:
                st.markdown("**STDOUT**")
                st.code(res["stdout"], language="text")
            if res["stderr"]:
                st.markdown("**STDERR**")
                st.error(res["stderr"])

    with tab_web:
        st.markdown('<div class="aos-section-label">DuckDuckGo Web Search</div>', unsafe_allow_html=True)
        q = st.text_input("Search Query", placeholder="e.g. Python 3.15 release notes")
        if st.button("Search Web") and q.strip():
            out = registry.web_search(q.strip(), max_results=5)
            if out.get("ok"):
                for item in out.get("results", []):
                    st.markdown(f"- **[{item['title']}]({item['href']})** — {item['body']}")
            else:
                st.error(out.get("error", "Search failed"))

        st.divider()
        st.markdown('<div class="aos-section-label">Webpage Text Extractor</div>', unsafe_allow_html=True)
        url = st.text_input("URL (http/https)", placeholder="https://example.com")
        if st.button("Fetch Webpage") and url.strip():
            page = registry.fetch_webpage(url.strip())
            if page.get("ok"):
                st.subheader(page.get("title") or url)
                st.code(page.get("content", ""), language="text")
            else:
                st.error(page.get("error", "Fetch failed"))

    with tab_reg:
        st.markdown('<div class="aos-section-label">AOS Tool Registry Schema</div>', unsafe_allow_html=True)
        for tool in registry.list_tools():
            st.markdown(
                f"""
                <div class="aos-glass-card">
                  <div style="font-family:'JetBrains Mono',monospace;color:#22d3ee;font-weight:700;">
                    {tool['name']}({tool['args']})
                  </div>
                  <div style="color:#cbd5e1;font-size:0.9rem;margin-top:4px;">{tool['description']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


render()
