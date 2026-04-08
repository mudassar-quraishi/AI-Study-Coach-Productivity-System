"""Calendar tool module in MCP style abstraction."""

from __future__ import annotations

from datetime import datetime

from db.database import Database


class CalendarTool:
    """Tool for creating schedule events in persistent storage."""

    def __init__(self, db: Database) -> None:
        """Initialize calendar tool with database dependency."""
        self.db = db

    async def create_event(self, title: str, when: datetime, task_id: int) -> dict:
        """Create a schedule event for a task and return metadata."""
        try:
            event = await self.db.create_schedule_event(task_id=task_id, when=when)
            return {
                "tool": "calendar_tool",
                "action": "create_event",
                "title": title,
                "result": event,
            }
        except Exception as exc:
            raise RuntimeError(f"Calendar tool failed to create event: {exc}") from exc
