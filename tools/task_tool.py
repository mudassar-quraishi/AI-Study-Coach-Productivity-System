"""Task tool module in MCP style abstraction."""

from __future__ import annotations

from datetime import datetime

from db.database import Database


class TaskTool:
    """Tool for task create and update operations in persistent storage."""

    def __init__(self, db: Database) -> None:
        """Initialize task tool with database dependency."""
        self.db = db

    async def create_task(self, user_id: str, task: str, priority: str, deadline: datetime) -> dict:
        """Create a task row and return the structured result."""
        try:
            created = await self.db.create_task(
                user_id=user_id,
                title=task,
                status="pending",
                priority=priority,
                deadline=deadline,
            )
            return {"tool": "task_tool", "action": "create_task", "result": created}
        except Exception as exc:
            raise RuntimeError(f"Task tool failed to create task: {exc}") from exc

    async def update_task(self, task_id: int, status: str) -> dict:
        """Update task status and return the structured result."""
        try:
            updated = await self.db.update_task(task_id=task_id, status=status)
            return {"tool": "task_tool", "action": "update_task", "result": updated}
        except Exception as exc:
            raise RuntimeError(f"Task tool failed to update task: {exc}") from exc
