"""End-to-end tests for the AOS self-healing AgenticKernel."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from kernel.agent import AgenticKernel, OllamaBackend


def test_kernel_self_healing_recovery(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    db_path = tmp_path / "aos_memory.db"

    turn_counter = {"count": 0}
    seen_prompts: list[str] = []

    def mock_llm(messages: list[dict[str, str]]) -> str:
        turn_counter["count"] += 1
        seen_prompts.append(messages[-1]["content"])

        if turn_counter["count"] == 1:
            return json.dumps(
                {
                    "thought": "Write a script to compute metrics and save output.",
                    "plan": ["Run calculation script", "Verify output file"],
                    "action": "run_python",
                    "args": {
                        "code": "value = 42 / 0\nopen('recovered.txt', 'w').write(str(value))"
                    },
                }
            )
        if turn_counter["count"] == 2:
            # Verify stderr was fed back to the LLM
            assert "ZeroDivisionError" in messages[-1]["content"]
            assert "SELF-HEAL TRIGGERED" in messages[-1]["content"]
            return json.dumps(
                {
                    "thought": "Caught ZeroDivisionError; patching divisor to 2.",
                    "action": "run_python",
                    "args": {
                        "code": "value = 42 / 2\nopen('recovered.txt', 'w').write(f'fixed:{value}')\nprint('ok')"
                    },
                }
            )
        return json.dumps(
            {
                "thought": "recovered.txt generated cleanly.",
                "action": "finish",
                "args": {"summary": "Recovered from ZeroDivisionError and wrote recovered.txt."},
            }
        )

    kernel = AgenticKernel(
        workspace_dir=workspace,
        db_path=db_path,
        provider="gemini",
        model="mock-gemini",
        llm_callable=mock_llm,
    )
    events = list(kernel.run_task("Compute metric safely"))
    phases = [e.phase for e in events]

    assert "plan" in phases
    assert "act" in phases
    assert "self_heal" in phases
    assert "verify" in phases
    assert "complete" in phases

    out_file = workspace / "recovered.txt"
    assert out_file.exists()
    assert out_file.read_text(encoding="utf-8") == "fixed:21.0"

    tasks = kernel.memory.get_recent_tasks(limit=5)
    assert len(tasks) == 1
    assert tasks[0]["status"] == "completed"
    detail = kernel.memory.get_task_detail(tasks[0]["id"])
    assert detail is not None
    assert any(a["filename"] == "recovered.txt" for a in detail["artifacts"])


def test_kernel_self_healing_exhaustion(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    db_path = tmp_path / "aos_memory.db"

    def always_broken_llm(messages: list[dict[str, str]]) -> str:
        return json.dumps(
            {
                "thought": "Attempting execution",
                "action": "run_python",
                "args": {"code": "raise RuntimeError('persistent failure')"},
            }
        )

    kernel = AgenticKernel(
        workspace_dir=workspace,
        db_path=db_path,
        max_heal_retries=3,
        llm_callable=always_broken_llm,
    )
    events = list(kernel.run_task("Broken task"))
    assert events[-1].phase == "error"
    assert "Self-Healing Exhausted" in events[-1].title

    tasks = kernel.memory.get_recent_tasks(limit=1)
    assert tasks[0]["status"] == "failed"


def test_ollama_backend_payload() -> None:
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"message": {"content": '{"action":"finish","args":{"summary":"ok"}}'}}
    mock_resp.raise_for_status.return_value = None

    with patch("kernel.agent.requests.post", return_value=mock_resp) as post_mock:
        backend = OllamaBackend(base_url="http://localhost:11434", model="qwen2.5-coder:7b")
        out = backend.generate([{"role": "user", "content": "hi"}])

    assert "finish" in out
    post_mock.assert_called_once()
    assert post_mock.call_args.kwargs["json"]["model"] == "qwen2.5-coder:7b"
