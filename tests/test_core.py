"""Unit tests for AOS sandbox executor, tool registry, and SQLite memory."""

from __future__ import annotations

from pathlib import Path

from kernel.memory import AOSMemory
from sandbox.executor import SandboxExecutor
from tools.registry import ToolRegistry


def test_sandbox_stdout_and_stderr_capture(tmp_path: Path) -> None:
    executor = SandboxExecutor(tmp_path, timeout_seconds=10)

    ok_res = executor.run_python("print('hello aos')")
    assert ok_res.exit_code == 0
    assert "hello aos" in ok_res.stdout
    assert ok_res.timed_out is False

    err_res = executor.run_python("import sys\nprint('oops', file=sys.stderr)\n1 / 0")
    assert err_res.exit_code != 0
    assert "ZeroDivisionError" in err_res.stderr
    assert "oops" in err_res.stderr


def test_sandbox_timeout_enforcement(tmp_path: Path) -> None:
    executor = SandboxExecutor(tmp_path, timeout_seconds=1)
    res = executor.run_python("import time\ntime.sleep(5)\nprint('never')")
    assert res.timed_out is True
    assert res.exit_code == 124
    assert "SandboxTimeoutError" in res.stderr


def test_sandbox_containment_and_safety_filter(tmp_path: Path) -> None:
    executor = SandboxExecutor(tmp_path, timeout_seconds=5)

    blocked_cmd = executor.run_python("import os\nos.system('echo danger')")
    assert blocked_cmd.blocked is True
    assert blocked_cmd.exit_code == 126
    assert "SandboxSecurityError" in blocked_cmd.stderr

    escaped_script = executor.run_python("print(1)", filename="../outside.py")
    assert escaped_script.blocked is True
    assert escaped_script.exit_code == 126


def test_tool_registry_file_io_and_listing(tmp_path: Path) -> None:
    tools = ToolRegistry(tmp_path, timeout_seconds=10)

    write_res = tools.write_file("notes/hello.txt", "agentic os ready")
    assert write_res["ok"] is True

    read_res = tools.read_file("notes/hello.txt")
    assert read_res["ok"] is True
    assert read_res["content"] == "agentic os ready"

    escape_res = tools.read_file("../../secret.txt")
    assert escape_res["ok"] is False

    listed = tools.list_workspace()
    assert listed["ok"] is True
    assert listed["count"] == 1
    assert listed["files"][0]["rel_path"] == "notes/hello.txt"


def test_sqlite_memory_persistence(tmp_path: Path) -> None:
    db_file = tmp_path / "aos_memory.db"
    mem = AOSMemory(db_file)

    task_id = mem.create_task("Generate chart", provider="gemini", model="gemini-2.5-flash")
    mem.add_step(task_id, 1, "plan", "Plan task", content="Create CSV and chart")
    mem.add_step(
        task_id,
        2,
        "act",
        "Run script",
        code="print('ok')",
        stdout="ok\n",
        stderr="",
        exit_code=0,
    )
    mem.record_artifact(task_id, "chart.png", "chart.png", 1024)
    mem.complete_task(task_id, status="completed", summary="Done", final_exit_code=0, attempts=1)

    recent = mem.get_recent_tasks(limit=5)
    assert len(recent) == 1
    assert recent[0]["status"] == "completed"

    detail = mem.get_task_detail(task_id)
    assert detail is not None
    assert len(detail["steps"]) == 2
    assert len(detail["artifacts"]) == 1
    assert detail["artifacts"][0]["filename"] == "chart.png"
