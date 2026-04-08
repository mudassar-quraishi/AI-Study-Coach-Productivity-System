"""Asynchronous SQLite database layer for the AI Study Coach system."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import aiosqlite


class Database:
    """Handles all database operations for users, tasks, schedule, notes, and performance."""

    def __init__(self, database_url: str | None = None) -> None:
        """Initialize database connection settings."""
        self.database_url = database_url or os.getenv("DATABASE_URL", "project_data.db")

    async def initialize(self) -> None:
        """Create all required tables if they do not already exist."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id TEXT PRIMARY KEY,
                        name TEXT,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        status TEXT NOT NULL,
                        priority TEXT NOT NULL,
                        deadline TEXT NOT NULL,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS schedule (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_id INTEGER NOT NULL,
                        datetime TEXT NOT NULL,
                        FOREIGN KEY(task_id) REFERENCES tasks(id)
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        content TEXT NOT NULL,
                        tags TEXT NOT NULL,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS performance (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        topic TEXT NOT NULL,
                        accuracy REAL NOT NULL,
                        time_spent INTEGER NOT NULL,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )
                    """
                )
                await conn.commit()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize database: {exc}") from exc

    async def ensure_user(self, user_id: str, name: str = "Default User") -> None:
        """Insert user if not already present."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                await conn.execute(
                    """
                    INSERT OR IGNORE INTO users (id, name, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, name, datetime.now(timezone.utc).isoformat()),
                )
                await conn.commit()
        except Exception as exc:
            raise RuntimeError(f"Failed to ensure user: {exc}") from exc

    async def create_task(self, user_id: str, title: str, status: str, priority: str, deadline: datetime) -> dict[str, Any]:
        """Create a task row and return persisted data."""
        try:
            await self.ensure_user(user_id)
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    """
                    INSERT INTO tasks (user_id, title, status, priority, deadline)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, title, status, priority, deadline.isoformat()),
                )
                await conn.commit()
                task_id = cursor.lastrowid
                return {
                    "id": task_id,
                    "user_id": user_id,
                    "title": title,
                    "status": status,
                    "priority": priority,
                    "deadline": deadline.isoformat(),
                }
        except Exception as exc:
            raise RuntimeError(f"Failed to create task: {exc}") from exc

    async def get_task_by_id(self, task_id: int) -> dict[str, Any] | None:
        """Return a task by id, or None when the task does not exist."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    "SELECT id, user_id, title, status, priority, deadline FROM tasks WHERE id = ?",
                    (task_id,),
                )
                row = await cursor.fetchone()
                if row is None:
                    return None
                return {
                    "id": row[0],
                    "user_id": row[1],
                    "title": row[2],
                    "status": row[3],
                    "priority": row[4],
                    "deadline": row[5],
                }
        except Exception as exc:
            raise RuntimeError(f"Failed to fetch task by id: {exc}") from exc

    async def update_task(self, task_id: int, status: str) -> dict[str, Any]:
        """Update task status and return updated record."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                await conn.execute(
                    "UPDATE tasks SET status = ? WHERE id = ?",
                    (status, task_id),
                )
                await conn.commit()
                cursor = await conn.execute(
                    "SELECT id, user_id, title, status, priority, deadline FROM tasks WHERE id = ?",
                    (task_id,),
                )
                row = await cursor.fetchone()
                if row is None:
                    raise LookupError(f"Task id {task_id} not found")
                return {
                    "id": row[0],
                    "user_id": row[1],
                    "title": row[2],
                    "status": row[3],
                    "priority": row[4],
                    "deadline": row[5],
                }
        except LookupError:
            raise
        except Exception as exc:
            raise RuntimeError(f"Failed to update task: {exc}") from exc

    async def list_tasks(self, user_id: str) -> list[dict[str, Any]]:
        """Return all tasks for a user ordered by deadline."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    """
                    SELECT id, user_id, title, status, priority, deadline
                    FROM tasks
                    WHERE user_id = ?
                    ORDER BY deadline ASC
                    """,
                    (user_id,),
                )
                rows = await cursor.fetchall()
                return [
                    {
                        "id": row[0],
                        "user_id": row[1],
                        "title": row[2],
                        "status": row[3],
                        "priority": row[4],
                        "deadline": row[5],
                    }
                    for row in rows
                ]
        except Exception as exc:
            raise RuntimeError(f"Failed to list tasks: {exc}") from exc

    async def create_schedule_event(self, task_id: int, when: datetime) -> dict[str, Any]:
        """Create schedule row linked to a task."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    "INSERT INTO schedule (task_id, datetime) VALUES (?, ?)",
                    (task_id, when.isoformat()),
                )
                await conn.commit()
                return {"id": cursor.lastrowid, "task_id": task_id, "datetime": when.isoformat()}
        except Exception as exc:
            raise RuntimeError(f"Failed to create schedule event: {exc}") from exc

    async def list_schedule(self) -> list[dict[str, Any]]:
        """Return schedule entries ordered by datetime."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    "SELECT id, task_id, datetime FROM schedule ORDER BY datetime ASC"
                )
                rows = await cursor.fetchall()
                return [{"id": r[0], "task_id": r[1], "datetime": r[2]} for r in rows]
        except Exception as exc:
            raise RuntimeError(f"Failed to list schedule: {exc}") from exc

    async def save_note(self, user_id: str, content: str, tags: list[str]) -> dict[str, Any]:
        """Store a tagged note."""
        try:
            await self.ensure_user(user_id)
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    "INSERT INTO notes (user_id, content, tags) VALUES (?, ?, ?)",
                    (user_id, content, json.dumps(tags)),
                )
                await conn.commit()
                return {"id": cursor.lastrowid, "user_id": user_id, "content": content, "tags": tags}
        except Exception as exc:
            raise RuntimeError(f"Failed to save note: {exc}") from exc

    async def get_notes(self, user_id: str, query: str | None = None, tags: list[str] | None = None) -> list[dict[str, Any]]:
        """Retrieve notes by optional content query and tag filtering."""
        tags = tags or []
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    "SELECT id, user_id, content, tags FROM notes WHERE user_id = ?",
                    (user_id,),
                )
                rows = await cursor.fetchall()
                output: list[dict[str, Any]] = []
                for row in rows:
                    record_tags = json.loads(row[3])
                    if query and query.lower() not in row[2].lower():
                        continue
                    if tags and not set(tags).issubset(set(record_tags)):
                        continue
                    output.append(
                        {
                            "id": row[0],
                            "user_id": row[1],
                            "content": row[2],
                            "tags": record_tags,
                        }
                    )
                return output
        except Exception as exc:
            raise RuntimeError(f"Failed to get notes: {exc}") from exc

    async def save_performance(self, user_id: str, topic: str, accuracy: float, time_spent: int) -> dict[str, Any]:
        """Store performance data point for analysis."""
        try:
            await self.ensure_user(user_id)
            created_at = datetime.now(timezone.utc).isoformat()
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    """
                    INSERT INTO performance (user_id, topic, accuracy, time_spent, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, topic, accuracy, time_spent, created_at),
                )
                await conn.commit()
                return {
                    "id": cursor.lastrowid,
                    "user_id": user_id,
                    "topic": topic,
                    "accuracy": accuracy,
                    "time_spent": time_spent,
                    "created_at": created_at,
                }
        except Exception as exc:
            raise RuntimeError(f"Failed to save performance: {exc}") from exc

    async def get_performance(self, user_id: str) -> list[dict[str, Any]]:
        """Retrieve all performance data points for a user."""
        try:
            async with aiosqlite.connect(self.database_url) as conn:
                cursor = await conn.execute(
                    """
                    SELECT id, user_id, topic, accuracy, time_spent, created_at
                    FROM performance
                    WHERE user_id = ?
                    ORDER BY created_at ASC
                    """,
                    (user_id,),
                )
                rows = await cursor.fetchall()
                return [
                    {
                        "id": row[0],
                        "user_id": row[1],
                        "topic": row[2],
                        "accuracy": row[3],
                        "time_spent": row[4],
                        "created_at": row[5],
                    }
                    for row in rows
                ]
        except Exception as exc:
            raise RuntimeError(f"Failed to get performance: {exc}") from exc
