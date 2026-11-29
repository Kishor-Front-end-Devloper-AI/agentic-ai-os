"""SQLite persistent memory store for AOS tasks, steps, and workspace artifacts."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AOSMemory:
    """Manages persistent SQLite storage in aos_memory.db."""

    def __init__(self, db_path: str | Path = "aos_memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'running',
                    summary TEXT DEFAULT '',
                    final_exit_code INTEGER,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    step_index INTEGER NOT NULL,
                    phase TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT DEFAULT '',
                    code TEXT DEFAULT '',
                    stdout TEXT DEFAULT '',
                    stderr TEXT DEFAULT '',
                    exit_code INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );
                """
            )

    def create_task(self, prompt: str, provider: str, model: str) -> int:
        """Create a new task record and return its integer ID."""
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (prompt, provider, model, status, created_at)
                VALUES (?, ?, ?, 'running', ?)
                """,
                (prompt, provider, model, _utc_now()),
            )
            return int(cursor.lastrowid)

    def add_step(
        self,
        task_id: int,
        step_index: int,
        phase: str,
        title: str,
        content: str = "",
        code: str = "",
        stdout: str = "",
        stderr: str = "",
        exit_code: Optional[int] = None,
    ) -> int:
        """Log an execution step for a task."""
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO steps (
                    task_id, step_index, phase, title, content, code,
                    stdout, stderr, exit_code, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (task_id, step_index, phase, title, content, code, stdout, stderr, exit_code, _utc_now()),
            )
            return int(cursor.lastrowid)

    def record_artifact(self, task_id: int, filename: str, rel_path: str, size_bytes: int) -> int:
        """Log a generated workspace artifact associated with a task."""
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO artifacts (task_id, filename, rel_path, size_bytes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (task_id, filename, rel_path, size_bytes, _utc_now()),
            )
            return int(cursor.lastrowid)

    def complete_task(
        self,
        task_id: int,
        status: str,
        summary: str = "",
        final_exit_code: Optional[int] = None,
        attempts: int = 1,
    ) -> None:
        """Mark a task as completed/failed with summary and exit code."""
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET status = ?, summary = ?, final_exit_code = ?, attempts = ?, completed_at = ?
                WHERE id = ?
                """,
                (status, summary, final_exit_code, attempts, _utc_now(), task_id),
            )

    def get_recent_tasks(self, limit: int = 25) -> list[dict[str, Any]]:
        """Return most recent tasks ordered newest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_task_steps(self, task_id: int) -> list[dict[str, Any]]:
        """Return ordered kernel steps for a task."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM steps WHERE task_id = ? ORDER BY step_index ASC, id ASC",
                (task_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_task_artifacts(self, task_id: int) -> list[dict[str, Any]]:
        """Return artifacts logged for a task."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM artifacts WHERE task_id = ? ORDER BY id ASC",
                (task_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_task_detail(self, task_id: int) -> Optional[dict[str, Any]]:
        """Return a task along with its steps and artifacts."""
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if row is None:
                return None
            detail = dict(row)
            detail["steps"] = self.get_task_steps(task_id)
            detail["artifacts"] = self.get_task_artifacts(task_id)
            return detail
