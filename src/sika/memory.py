"""Small SQLite-backed store for user-approved local memories."""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Memory:
    id: int
    title: str
    content: str
    created_at: str
    updated_at: str


def default_memory_path() -> Path:
    """Return a per-user data path without requiring an extra dependency."""
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return root / "SIKA" / "memory.sqlite3"


class MemoryStore:
    """Persistent local memory with title-based upsert and literal text search."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_memory_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _to_memory(row: sqlite3.Row) -> Memory:
        return Memory(
            id=int(row["id"]),
            title=str(row["title"]),
            content=str(row["content"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def save(self, title: str, content: str) -> int:
        title = title.strip()
        content = content.strip()
        if not title or len(title) > 120:
            raise ValueError("Memory title must contain 1 to 120 characters.")
        if not content or len(content) > 4000:
            raise ValueError("Memory content must contain 1 to 4000 characters.")

        now = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO memories (title, content, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(title) DO UPDATE SET
                    content = excluded.content,
                    updated_at = excluded.updated_at
                """,
                (title, content, now, now),
            )
            row = connection.execute(
                "SELECT id FROM memories WHERE title = ? COLLATE NOCASE", (title,)
            ).fetchone()
        return int(row["id"])

    def search(self, query: str, limit: int = 10) -> list[Memory]:
        query = query.strip()
        if not query:
            return []
        safe_limit = max(1, min(int(limit), 100))
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                """
                SELECT id, title, content, created_at, updated_at
                FROM memories
                WHERE instr(lower(title), lower(?)) > 0
                   OR instr(lower(content), lower(?)) > 0
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                (query, query, safe_limit),
            ).fetchall()
        return [self._to_memory(row) for row in rows]

    def list_recent(self, limit: int = 20) -> list[Memory]:
        safe_limit = max(1, min(int(limit), 100))
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                """
                SELECT id, title, content, created_at, updated_at
                FROM memories
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [self._to_memory(row) for row in rows]

    def delete(self, memory_id: int) -> bool:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute("DELETE FROM memories WHERE id = ?", (int(memory_id),))
        return cursor.rowcount > 0
