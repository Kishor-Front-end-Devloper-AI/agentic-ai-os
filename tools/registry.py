"""Modular OS tool registry for AOS."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import requests
from bs4 import BeautifulSoup

from sandbox.executor import SandboxExecutor


TOOL_DEFINITIONS: list[dict[str, str]] = [
    {
        "name": "run_python",
        "description": "Execute Python code inside the isolated workspace/ directory and capture stdout, stderr, and exit_code.",
        "args": "code: str, filename: str | None = None",
    },
    {
        "name": "read_file",
        "description": "Read a UTF-8 text file inside workspace/.",
        "args": "path: str",
    },
    {
        "name": "write_file",
        "description": "Write UTF-8 text content to a file inside workspace/.",
        "args": "path: str, content: str",
    },
    {
        "name": "list_workspace",
        "description": "List all non-hidden files currently in workspace/ with metadata.",
        "args": "(no arguments)",
    },
    {
        "name": "web_search",
        "description": "Search the web using DuckDuckGo and return titles, URLs, and snippets.",
        "args": "query: str, max_results: int = 5",
    },
    {
        "name": "fetch_webpage",
        "description": "Fetch a web page over HTTP and extract readable title and body text.",
        "args": "url: str, max_chars: int = 8000",
    },
]


class ToolRegistry:
    """Provides sandboxed file, execution, and web tools for the AOS kernel."""

    def __init__(self, workspace_dir: str | Path = "workspace", timeout_seconds: int = 20) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.executor = SandboxExecutor(self.workspace_dir, timeout_seconds=timeout_seconds)
        self._tools: dict[str, Callable[..., dict[str, Any]]] = {
            "run_python": self.run_python,
            "read_file": self.read_file,
            "write_file": self.write_file,
            "list_workspace": self.list_workspace,
            "web_search": self.web_search,
            "fetch_webpage": self.fetch_webpage,
        }

    def list_tools(self) -> list[dict[str, str]]:
        return list(TOOL_DEFINITIONS)

    def execute(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """Dispatch a tool call by name."""
        tool_fn = self._tools.get(name)
        if tool_fn is None:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        return tool_fn(**kwargs)

    def run_python(
        self,
        code: str,
        filename: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> dict[str, Any]:
        result = self.executor.run_python(code=code, filename=filename, timeout_seconds=timeout)
        payload = result.to_dict()
        payload["ok"] = result.exit_code == 0
        return payload

    def read_file(self, path: str) -> dict[str, Any]:
        try:
            target = self.executor.resolve_in_workspace(path)
            if not target.exists() or not target.is_file():
                return {"ok": False, "error": f"File not found: {path}"}
            content = target.read_text(encoding="utf-8", errors="replace")
            return {
                "ok": True,
                "path": str(target.relative_to(self.workspace_dir)).replace("\\", "/"),
                "content": content,
                "size_bytes": target.stat().st_size,
            }
        except (ValueError, PermissionError) as exc:
            return {"ok": False, "error": str(exc)}

    def write_file(self, path: str, content: str) -> dict[str, Any]:
        try:
            target = self.executor.resolve_in_workspace(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return {
                "ok": True,
                "path": str(target.relative_to(self.workspace_dir)).replace("\\", "/"),
                "size_bytes": target.stat().st_size,
            }
        except (ValueError, PermissionError) as exc:
            return {"ok": False, "error": str(exc)}

    def list_workspace(self, include_temp: bool = False) -> dict[str, Any]:
        files: list[dict[str, Any]] = []
        for item in sorted(self.workspace_dir.rglob("*")):
            if not item.is_file():
                continue
            rel = str(item.relative_to(self.workspace_dir)).replace("\\", "/")
            if item.name == ".gitkeep":
                continue
            if not include_temp and item.name.startswith("_aos_run_"):
                continue
            stat = item.stat()
            files.append(
                {
                    "name": item.name,
                    "rel_path": rel,
                    "ext": item.suffix.lower(),
                    "size_bytes": stat.st_size,
                    "modified_ts": stat.st_mtime,
                }
            )
        return {"ok": True, "files": files, "count": len(files)}

    def web_search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        try:
            from duckduckgo_search import DDGS

            results: list[dict[str, str]] = []
            with DDGS() as ddgs:
                for row in ddgs.text(query, max_results=max_results):
                    results.append(
                        {
                            "title": row.get("title", ""),
                            "href": row.get("href", ""),
                            "body": row.get("body", ""),
                        }
                    )
            return {"ok": True, "query": query, "results": results}
        except Exception as exc:
            return {"ok": False, "query": query, "error": str(exc), "results": []}

    def fetch_webpage(self, url: str, max_chars: int = 8000) -> dict[str, Any]:
        if not url.startswith(("http://", "https://")):
            return {"ok": False, "error": "URL must start with http:// or https://"}
        try:
            resp = requests.get(
                url,
                timeout=12,
                headers={"User-Agent": "AOS-Agentic-OS/1.0"},
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            title = soup.title.string.strip() if soup.title and soup.title.string else ""
            text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
            return {
                "ok": True,
                "url": url,
                "title": title,
                "content": text[:max_chars],
                "truncated": len(text) > max_chars,
            }
        except Exception as exc:
            return {"ok": False, "url": url, "error": str(exc)}
