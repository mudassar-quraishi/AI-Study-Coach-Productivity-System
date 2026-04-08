"""MCP-style tool registry and dispatcher used by the execution agent."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from tools.calendar_tool import CalendarTool
from tools.notes_tool import NotesTool
from tools.task_tool import TaskTool


class MCPToolManager:
    """Provides a unified interface to execute named tool actions."""

    def __init__(self, calendar_tool: CalendarTool, task_tool: TaskTool, notes_tool: NotesTool) -> None:
        """Initialize the manager with concrete tool instances."""
        self.calendar_tool = calendar_tool
        self.task_tool = task_tool
        self.notes_tool = notes_tool

    async def call(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch action to the appropriate MCP tool implementation."""
        try:
            if action == "create_event":
                return await self.calendar_tool.create_event(
                    title=payload["title"],
                    when=self._to_datetime(payload["datetime"]),
                    task_id=int(payload["task_id"]),
                )
            if action == "create_task":
                return await self.task_tool.create_task(
                    user_id=payload["user_id"],
                    task=payload["task"],
                    priority=payload["priority"],
                    deadline=self._to_datetime(payload["deadline"]),
                )
            if action == "update_task":
                return await self.task_tool.update_task(
                    task_id=int(payload["task_id"]),
                    status=payload["status"],
                )
            if action == "save_note":
                return await self.notes_tool.save_note(
                    user_id=payload["user_id"],
                    content=payload["content"],
                    tags=payload.get("tags", []),
                )
            if action == "get_notes":
                return await self.notes_tool.get_notes(
                    user_id=payload["user_id"],
                    query=payload.get("query"),
                    tags=payload.get("tags", []),
                )
            raise ValueError(f"Unsupported tool action: {action}")
        except Exception as exc:
            raise RuntimeError(f"Tool dispatch failed for action {action}: {exc}") from exc

    def _to_datetime(self, value: str | datetime) -> datetime:
        """Normalize datetime values from ISO strings or datetime instances."""
        if isinstance(value, datetime):
            return value
        return datetime.fromisoformat(value)
