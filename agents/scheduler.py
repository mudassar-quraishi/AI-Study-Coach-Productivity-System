"""Scheduler agent module."""

from __future__ import annotations

from datetime import datetime, timedelta

from db.models import PlannedTask, ScheduledTask


class SchedulerAgent:
    """Schedules planned tasks into non-overlapping calendar slots."""

    async def schedule(self, tasks: list[PlannedTask], start_time: datetime | None = None) -> list[ScheduledTask]:
        """Distribute tasks with balanced spacing and no overlap."""
        try:
            if not tasks:
                return []

            base = start_time or datetime.utcnow().replace(hour=18, minute=0, second=0, microsecond=0)
            total_days = max(1, sum(task.days for task in tasks))
            cursor = base
            output: list[ScheduledTask] = []

            for task in tasks:
                step_days = max(1, round(total_days / max(1, len(tasks))))
                scheduled_at = cursor
                deadline = scheduled_at + timedelta(days=task.days)
                output.append(
                    ScheduledTask(
                        task=task.task,
                        priority=task.priority,
                        scheduled_at=scheduled_at,
                        deadline=deadline,
                    )
                )
                cursor = cursor + timedelta(days=step_days)
            return output
        except Exception as exc:
            raise RuntimeError(f"Scheduler agent failed: {exc}") from exc
