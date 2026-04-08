"""Execution agent module."""

from __future__ import annotations

from typing import Any

from db.models import ActionRequest, PlannedTask, ScheduledTask
from tools.mcp import MCPToolManager


class ExecutionAgent:
    """Executes concrete system actions by calling MCP tools."""

    def __init__(self, tool_manager: MCPToolManager) -> None:
        """Initialize execution agent with MCP tool manager."""
        self.tool_manager = tool_manager

    async def execute_action(self, action_request: ActionRequest) -> dict[str, Any]:
        """Execute a single tool action request and return result."""
        try:
            return await self.tool_manager.call(action=action_request.action, payload=action_request.payload)
        except Exception as exc:
            raise RuntimeError(f"Execution agent failed action {action_request.action}: {exc}") from exc

    async def execute_plan(self, user_id: str, tasks: list[PlannedTask], schedule: list[ScheduledTask]) -> list[dict[str, Any]]:
        """Persist tasks and schedule entries by chaining MCP tool actions."""
        try:
            action_log: list[dict[str, Any]] = []
            task_id_map: dict[str, int] = {}

            for item in tasks:
                matching_schedule = next((s for s in schedule if s.task == item.task), None)
                deadline = matching_schedule.deadline if matching_schedule else schedule[0].deadline
                task_result = await self.tool_manager.call(
                    action="create_task",
                    payload={
                        "user_id": user_id,
                        "task": item.task,
                        "priority": item.priority,
                        "deadline": deadline.isoformat(),
                    },
                )
                action_log.append(task_result)
                task_id = int(task_result["result"]["id"])
                task_id_map[item.task] = task_id

            for slot in schedule:
                task_id = task_id_map[slot.task]
                event_result = await self.tool_manager.call(
                    action="create_event",
                    payload={
                        "title": slot.task,
                        "datetime": slot.scheduled_at.isoformat(),
                        "task_id": task_id,
                    },
                )
                action_log.append(event_result)

            return action_log
        except Exception as exc:
            raise RuntimeError(f"Execution agent failed workflow execution: {exc}") from exc
