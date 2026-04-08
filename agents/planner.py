"""Planner agent module."""

from __future__ import annotations

import re

from agents.llm_client import LLMClient
from db.models import PlannedTask


class PlannerAgent:
    """Generates prioritized study and productivity tasks from a user goal."""

    def __init__(self, llm_client: LLMClient) -> None:
        """Initialize planner with an LLM client."""
        self.llm_client = llm_client

    async def plan(self, goal: str) -> list[PlannedTask]:
        """Create a list of task objects with priority and day allocation."""
        try:
            default_days = self._extract_days(goal)
            topic = self._extract_topic(goal)
            fallback_tasks = {"tasks": self._specific_task_templates(topic=topic, days=default_days)}

            completion = await self.llm_client.json_completion(
                system_prompt=(
                    "You are a planning agent. Return strict JSON with key 'tasks'. "
                    "Each task requires fields: task, priority(low|medium|high), days(int)."
                ),
                user_prompt=f"Goal: {goal}",
                fallback=fallback_tasks,
            )

            tasks = completion.get("tasks", fallback_tasks["tasks"])
            if self._contains_vague_task(tasks):
                tasks = fallback_tasks["tasks"]
            parsed: list[PlannedTask] = []
            for item in tasks:
                parsed.append(
                    PlannedTask(
                        task=str(item["task"]),
                        priority=str(item["priority"]).lower(),
                        days=max(1, int(item["days"])),
                    )
                )
            return parsed
        except Exception as exc:
            raise RuntimeError(f"Planner agent failed: {exc}") from exc

    def _extract_days(self, goal: str) -> int:
        """Extract day horizon from goal text."""
        match = re.search(r"(\d+)\s*day", goal.lower())
        if match:
            return max(1, int(match.group(1)))
        return 14

    def _extract_topic(self, goal: str) -> str:
        """Extract a rough topic from the goal text for deterministic fallback planning."""
        lowered = goal.lower()
        for topic in ["math", "algebra", "physics", "chemistry", "biology", "history", "english", "coding"]:
            if topic in lowered:
                return topic
        return "general study"

    def _specific_task_templates(self, topic: str, days: int) -> list[dict[str, str | int]]:
        """Return specific fallback tasks to avoid generic planning output."""
        high_days = max(1, days // 3)
        medium_days = max(1, days // 4)

        templates: dict[str, list[dict[str, str | int]]] = {
            "math": [
                {"task": "Practice Algebra: Linear Equations and Word Problems", "priority": "high", "days": high_days},
                {"task": "Solve 20 MCQs from Probability and Data Interpretation", "priority": "high", "days": high_days},
                {"task": "Revise Algebra: Quadratic Equations (20 MCQs)", "priority": "medium", "days": medium_days},
                {"task": "Timed mixed worksheet: Algebra + Arithmetic accuracy drill", "priority": "medium", "days": max(1, days // 6)},
            ],
            "coding": [
                {"task": "Implement 3 array and string interview problems", "priority": "high", "days": high_days},
                {"task": "Solve 20 algorithm MCQs on complexity and recursion", "priority": "high", "days": high_days},
                {"task": "Refactor one solved problem with tests and complexity notes", "priority": "medium", "days": medium_days},
                {"task": "Mock coding round and retrospective", "priority": "medium", "days": max(1, days // 6)},
            ],
        }

        if topic in templates:
            return templates[topic]

        topic_title = topic.title()
        return [
            {"task": f"Diagnostic quiz on {topic_title} core concepts", "priority": "high", "days": high_days},
            {"task": f"Practice set: 20 MCQs and 5 short answers on {topic_title}", "priority": "high", "days": high_days},
            {"task": f"Summarize mistakes and create {topic_title} revision notes", "priority": "medium", "days": medium_days},
            {"task": f"Timed {topic_title} mock assessment and retrospective", "priority": "medium", "days": max(1, days // 6)},
        ]

    def _contains_vague_task(self, tasks: list[dict]) -> bool:
        """Detect generic task phrasings and trigger deterministic specific fallback output."""
        vague_markers = [
            "your target subject",
            "focused practice",
            "study more",
            "practice topic",
        ]
        for task in tasks:
            text = str(task.get("task", "")).lower()
            if any(marker in text for marker in vague_markers):
                return True
        return False
