"""Core Agentic Kernel for AOS: Plan -> Act -> Observe -> Self-Heal -> Verify."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

import requests

from kernel.memory import AOSMemory
from tools.registry import ToolRegistry

SYSTEM_PROMPT = """You are the AOS (Agentic Operating System) Kernel.
You execute user tasks autonomously inside a sandboxed Python workspace (`workspace/`).
Available tools:
1. run_python(code: str, filename: str | None = None) - Execute Python inside workspace/. Save generated charts, CSVs, reports, or files in the current working directory (which IS workspace/).
2. read_file(path: str) - Read a text file inside workspace/.
3. write_file(path: str, content: str) - Write a text file inside workspace/.
4. list_workspace() - List files currently in workspace/.
5. web_search(query: str, max_results: int = 5) - Search the web via DuckDuckGo.
6. fetch_webpage(url: str, max_chars: int = 8000) - Fetch and extract text from a webpage.
7. finish(summary: str) - Complete the task once all requested outputs are verified.

Always respond with a SINGLE valid JSON object (no markdown outside JSON) with keys:
{
  "thought": "Your concise reasoning for this step",
  "plan": ["Optional short step 1", "step 2"],
  "action": "run_python | read_file | write_file | list_workspace | web_search | fetch_webpage | finish",
  "args": { ... }
}

Rules:
- For Python plots, always save images cleanly (e.g. plt.savefig('name.png', dpi=150, bbox_inches='tight')) and NEVER call plt.show().
- When run_python fails with non-zero exit_code, inspect stderr carefully, fix the bug in the code, and retry with run_python.
- Only call "finish" after verifying that any requested files/outputs exist and succeeded with exit_code 0.
"""


@dataclass
class KernelEvent:
    """Structured event streamed from the Agentic Kernel to the UI."""

    task_id: int
    step_index: int
    phase: str  # plan | act | observe | self_heal | verify | complete | error
    title: str
    thought: str = ""
    plan: list[str] = field(default_factory=list)
    tool_name: str = ""
    code: str = ""
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    attempt: int = 0
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Parse JSON from model output, handling fenced blocks or surrounding prose."""
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty LLM response.")

    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: locate outermost JSON object
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError(f"Could not parse JSON action from LLM response: {raw_text[:200]}")


class GeminiBackend:
    """Cloud LLM backend using google-genai SDK with transient fallback."""

    DEFAULT_MODEL = "gemini-4-hydrogen"
    FALLBACK_MODELS = (
        "gemini-4-hydrogen",
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
    )

    def __init__(self, api_key: Optional[str] = None, model: str = DEFAULT_MODEL) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is required for Gemini backend.")

    def generate(self, messages: list[dict[str, str]]) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                timeout=45000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        prompt_parts = []
        for msg in messages:
            role = msg["role"].upper()
            prompt_parts.append(f"[{role}]\n{msg['content']}")
        full_prompt = "\n\n".join(prompt_parts)

        candidates = [self.model] + [m for m in self.FALLBACK_MODELS if m != self.model]
        last_exc: Optional[Exception] = None
        for candidate in candidates:
            try:
                response = client.models.generate_content(
                    model=candidate,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                return response.text or ""
            except Exception as exc:
                last_exc = exc
                msg = str(exc).upper()
                if any(
                    code in msg
                    for code in ("404", "429", "503", "504", "UNAVAILABLE", "NOT_FOUND", "DEADLINE", "TIMEOUT")
                ):
                    continue
                raise
        raise RuntimeError(f"All Gemini candidate models failed: {last_exc}")


class OllamaBackend:
    """Local offline LLM backend using Ollama HTTP API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")

    def generate(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        }
        resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=90)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "")


class AgenticKernel:
    """Autonomous OS Kernel implementing Plan -> Act -> Observe -> Self-Heal -> Verify."""

    def __init__(
        self,
        workspace_dir: str | Path = "workspace",
        db_path: str | Path = "aos_memory.db",
        provider: str = "gemini",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        ollama_url: Optional[str] = None,
        max_heal_retries: int = 3,
        max_steps: int = 8,
        llm_callable: Optional[Callable[[list[dict[str, str]]], str]] = None,
    ) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.tools = ToolRegistry(self.workspace_dir)
        self.memory = AOSMemory(db_path)
        self.provider = provider.lower().strip()
        self.max_heal_retries = max_heal_retries
        self.max_steps = max_steps

        if llm_callable is not None:
            self._generate = llm_callable
            self.model_name = model or "custom-mock"
        elif self.provider == "ollama":
            backend = OllamaBackend(base_url=ollama_url, model=model)
            self._generate = backend.generate
            self.model_name = backend.model
        else:
            self.provider = "gemini"
            resolved_model = model or os.getenv("GEMINI_MODEL", GeminiBackend.DEFAULT_MODEL)
            backend = GeminiBackend(api_key=api_key, model=resolved_model)
            self._generate = backend.generate
            self.model_name = backend.model

    def run_task(self, user_prompt: str) -> Iterator[KernelEvent]:
        """Execute a user command and yield live KernelEvent updates."""
        task_id = self.memory.create_task(user_prompt, self.provider, self.model_name)
        before_files = {f["rel_path"]: f for f in self.tools.list_workspace().get("files", [])}

        workspace_snapshot = [f["rel_path"] for f in before_files.values()]
        messages: list[dict[str, str]] = [
            {
                "role": "user",
                "content": (
                    f"User task: {user_prompt}\n"
                    f"Current workspace files: {json.dumps(workspace_snapshot)}\n"
                    "Plan and execute the next step as JSON."
                ),
            }
        ]

        step_index = 0
        heal_retries = 0
        last_exit_code: Optional[int] = None
        total_attempts = 0
        final_summary = ""

        try:
            for turn in range(1, self.max_steps + 1):
                raw_response = self._generate(messages)
                messages.append({"role": "assistant", "content": raw_response})
                decision = extract_json_payload(raw_response)

                thought = str(decision.get("thought", "")).strip()
                plan = decision.get("plan") if isinstance(decision.get("plan"), list) else []
                action = str(decision.get("action", "finish")).strip()
                args = decision.get("args") if isinstance(decision.get("args"), dict) else {}

                if turn == 1 and plan:
                    step_index += 1
                    plan_text = "\n".join(f"- {item}" for item in plan)
                    self.memory.add_step(
                        task_id,
                        step_index,
                        "plan",
                        "Execution Plan",
                        content=f"{thought}\n{plan_text}".strip(),
                    )
                    yield KernelEvent(
                        task_id=task_id,
                        step_index=step_index,
                        phase="plan",
                        title="Kernel Plan",
                        thought=thought,
                        plan=[str(p) for p in plan],
                    )

                if action == "finish":
                    final_summary = str(args.get("summary") or thought or "Task completed.").strip()
                    break

                code_str = str(args.get("code", "")) if action == "run_python" else ""
                step_index += 1
                act_phase = "self_heal" if (action == "run_python" and heal_retries > 0) else "act"
                act_title = (
                    f"Auto-Fix Retry #{heal_retries}"
                    if act_phase == "self_heal"
                    else f"Execute {action}"
                )

                self.memory.add_step(
                    task_id,
                    step_index,
                    act_phase,
                    act_title,
                    content=thought,
                    code=code_str,
                )
                yield KernelEvent(
                    task_id=task_id,
                    step_index=step_index,
                    phase=act_phase,
                    title=act_title,
                    thought=thought,
                    tool_name=action,
                    code=code_str,
                    attempt=heal_retries,
                )

                tool_result = self.tools.execute(action, **args)
                stdout = str(tool_result.get("stdout", ""))
                stderr = str(tool_result.get("stderr", "") or tool_result.get("error", ""))
                exit_code = tool_result.get("exit_code")
                if exit_code is None:
                    exit_code = 0 if tool_result.get("ok") else 1

                if action == "run_python":
                    total_attempts += 1
                    last_exit_code = int(exit_code)

                step_index += 1
                obs_phase = "observe"
                obs_title = f"Observe {action} (exit={exit_code})"
                self.memory.add_step(
                    task_id,
                    step_index,
                    obs_phase,
                    obs_title,
                    content=json.dumps(
                        {k: v for k, v in tool_result.items() if k not in {"stdout", "stderr"}},
                        default=str,
                    )[:2000],
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=int(exit_code),
                )
                yield KernelEvent(
                    task_id=task_id,
                    step_index=step_index,
                    phase=obs_phase,
                    title=obs_title,
                    tool_name=action,
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=int(exit_code),
                    attempt=heal_retries,
                )

                if action == "run_python" and int(exit_code) != 0:
                    if heal_retries >= self.max_heal_retries:
                        final_summary = (
                            f"Execution failed after {self.max_heal_retries} self-healing retries. "
                            f"Last stderr: {stderr.strip()}"
                        )
                        self.memory.complete_task(
                            task_id,
                            status="failed",
                            summary=final_summary,
                            final_exit_code=int(exit_code),
                            attempts=total_attempts,
                        )
                        yield KernelEvent(
                            task_id=task_id,
                            step_index=step_index + 1,
                            phase="error",
                            title="Self-Healing Exhausted",
                            stderr=stderr,
                            exit_code=int(exit_code),
                            attempt=heal_retries,
                            summary=final_summary,
                        )
                        return

                    heal_retries += 1
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"SELF-HEAL TRIGGERED (retry {heal_retries}/{self.max_heal_retries}).\n"
                                f"run_python exited with code {exit_code}.\n"
                                f"STDOUT:\n{stdout}\n"
                                f"STDERR:\n{stderr}\n"
                                "Analyze the error, fix the Python code, and call run_python again."
                            ),
                        }
                    )
                else:
                    # Reset retry budget after a successful run
                    if action == "run_python" and int(exit_code) == 0:
                        heal_retries = 0
                    after_files = self.tools.list_workspace().get("files", [])
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"Tool `{action}` result (exit={exit_code}):\n"
                                f"{json.dumps(tool_result, default=str)[:5000]}\n"
                                f"Workspace files now: {[f['rel_path'] for f in after_files]}\n"
                                "If all user requirements are fulfilled and verified, call finish; otherwise take the next step."
                            ),
                        }
                    )

            # Verify artifacts created/modified during task
            after_files = self.tools.list_workspace().get("files", [])
            new_or_updated = [
                f
                for f in after_files
                if f["rel_path"] not in before_files
                or f["modified_ts"] != before_files[f["rel_path"]]["modified_ts"]
            ]
            for art in new_or_updated:
                self.memory.record_artifact(
                    task_id=task_id,
                    filename=art["name"],
                    rel_path=art["rel_path"],
                    size_bytes=art["size_bytes"],
                )

            if not final_summary:
                final_summary = "Kernel completed execution."

            step_index += 1
            self.memory.add_step(
                task_id,
                step_index,
                "verify",
                "Verification Complete",
                content=final_summary,
                exit_code=last_exit_code if last_exit_code is not None else 0,
            )
            yield KernelEvent(
                task_id=task_id,
                step_index=step_index,
                phase="verify",
                title="Verification Complete",
                artifacts=new_or_updated,
                exit_code=last_exit_code if last_exit_code is not None else 0,
                summary=final_summary,
            )

            self.memory.complete_task(
                task_id,
                status="completed",
                summary=final_summary,
                final_exit_code=last_exit_code if last_exit_code is not None else 0,
                attempts=max(total_attempts, 1),
            )
            yield KernelEvent(
                task_id=task_id,
                step_index=step_index + 1,
                phase="complete",
                title="Task Completed",
                artifacts=new_or_updated,
                exit_code=last_exit_code if last_exit_code is not None else 0,
                summary=final_summary,
            )

        except Exception as exc:
            err_msg = f"KernelError: {exc}"
            self.memory.add_step(
                task_id,
                step_index + 1,
                "error",
                "Kernel Exception",
                stderr=err_msg,
                exit_code=1,
            )
            self.memory.complete_task(
                task_id,
                status="failed",
                summary=err_msg,
                final_exit_code=1,
                attempts=max(total_attempts, 1),
            )
            yield KernelEvent(
                task_id=task_id,
                step_index=step_index + 1,
                phase="error",
                title="Kernel Exception",
                stderr=err_msg,
                exit_code=1,
                summary=err_msg,
            )
