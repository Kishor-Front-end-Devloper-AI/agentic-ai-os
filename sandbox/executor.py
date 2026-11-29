"""Isolated Python subprocess executor contained within the AOS workspace."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

DEFAULT_TIMEOUT_SECONDS = 20

_DANGEROUS_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bos\.system\s*\(", re.IGNORECASE), "Direct shell execution via os.system() is blocked."),
    (re.compile(r"\bsubprocess\.(Popen|run|call|check_output|check_call)\s*\(", re.IGNORECASE), "Nested subprocess execution is blocked in sandbox."),
    (re.compile(r"\bshutil\.rmtree\s*\(\s*['\"](\/|\\|[A-Za-z]:|\.\.)", re.IGNORECASE), "Recursive deletion outside workspace is blocked."),
    (re.compile(r"rm\s+-rf\s+(/|\.\.)", re.IGNORECASE), "Destructive rm -rf pattern is blocked."),
    (re.compile(r"\b(mkfs|shutdown|reboot|halt|poweroff)\b", re.IGNORECASE), "System power/filesystem command is blocked."),
    (re.compile(r"\b(ctypes\.windll|winreg)\b", re.IGNORECASE), "Low-level OS API access is blocked in sandbox."),
)


@dataclass
class ExecutionResult:
    """Structured result from sandboxed Python execution."""

    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    blocked: bool
    duration_ms: int
    script_path: str

    def to_dict(self) -> dict:
        return asdict(self)


class SandboxExecutor:
    """Executes Python scripts inside a contained workspace directory."""

    def __init__(self, workspace_dir: str | Path, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.timeout_seconds = timeout_seconds

    def resolve_in_workspace(self, rel_path: str) -> Path:
        """Resolve a relative path strictly inside workspace_dir."""
        if not rel_path or Path(rel_path).is_absolute():
            raise ValueError(f"Path must be relative to workspace: {rel_path!r}")
        candidate = (self.workspace_dir / rel_path).resolve()
        try:
            candidate.relative_to(self.workspace_dir)
        except ValueError as exc:
            raise PermissionError(f"Path escapes workspace containment: {rel_path!r}") from exc
        return candidate

    @staticmethod
    def check_safety(code: str) -> Optional[str]:
        """Return a block reason if code contains dangerous patterns, else None."""
        for pattern, reason in _DANGEROUS_PATTERNS:
            if pattern.search(code):
                return reason
        return None

    def run_python(
        self,
        code: str,
        filename: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> ExecutionResult:
        """Write and execute Python code inside the contained workspace."""
        block_reason = self.check_safety(code)
        if block_reason:
            return ExecutionResult(
                exit_code=126,
                stdout="",
                stderr=f"SandboxSecurityError: {block_reason}",
                timed_out=False,
                blocked=True,
                duration_ms=0,
                script_path="",
            )

        target_name = filename or f"_aos_run_{uuid.uuid4().hex[:8]}.py"
        try:
            script_path = self.resolve_in_workspace(target_name)
        except (ValueError, PermissionError) as exc:
            return ExecutionResult(
                exit_code=126,
                stdout="",
                stderr=f"SandboxPathError: {exc}",
                timed_out=False,
                blocked=True,
                duration_ms=0,
                script_path="",
            )

        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(code, encoding="utf-8")

        effective_timeout = timeout_seconds if timeout_seconds is not None else self.timeout_seconds
        env = os.environ.copy()
        env["MPLBACKEND"] = "Agg"
        env["PYTHONIOENCODING"] = "utf-8"
        env["AOS_WORKSPACE"] = str(self.workspace_dir)

        started = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(self.workspace_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=effective_timeout,
                env=env,
            )
            duration_ms = int((time.perf_counter() - started) * 1000)
            return ExecutionResult(
                exit_code=proc.returncode,
                stdout=proc.stdout or "",
                stderr=proc.stderr or "",
                timed_out=False,
                blocked=False,
                duration_ms=duration_ms,
                script_path=str(script_path.relative_to(self.workspace_dir)).replace("\\", "/"),
            )
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            partial_out = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            partial_err = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            timeout_msg = f"SandboxTimeoutError: Execution exceeded {effective_timeout}s timeout."
            combined_err = f"{partial_err}\n{timeout_msg}".strip()
            return ExecutionResult(
                exit_code=124,
                stdout=partial_out,
                stderr=combined_err,
                timed_out=True,
                blocked=False,
                duration_ms=duration_ms,
                script_path=str(script_path.relative_to(self.workspace_dir)).replace("\\", "/"),
            )
