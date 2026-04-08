"""Orchestrator agent module."""

from __future__ import annotations

from datetime import datetime, timezone

from agents.execution import ExecutionAgent
from agents.knowledge import KnowledgeAgent
from agents.performance import PerformanceAgent
from agents.planner import PlannerAgent
from agents.scheduler import SchedulerAgent
from db.database import Database
from db.models import WorkflowResult


class OrchestratorAgent:
    """Primary controller that coordinates all specialized agents."""

    def __init__(
        self,
        db: Database,
        planner_agent: PlannerAgent,
        scheduler_agent: SchedulerAgent,
        knowledge_agent: KnowledgeAgent,
        performance_agent: PerformanceAgent,
        execution_agent: ExecutionAgent,
    ) -> None:
        """Initialize orchestrator dependencies and workflow state."""
        self.db = db
        self.planner_agent = planner_agent
        self.scheduler_agent = scheduler_agent
        self.knowledge_agent = knowledge_agent
        self.performance_agent = performance_agent
        self.execution_agent = execution_agent
        self.workflow_state: dict[str, dict] = {}

    async def run(self, user_id: str, user_query: str, note: str | None = None, note_tags: list[str] | None = None) -> WorkflowResult:
        """Run full multi-agent workflow from user query to persisted actions and analytics."""
        try:
            agent_timeline: list[dict[str, str]] = []

            def mark(step: str) -> None:
                """Append compact timestamped workflow step for observability."""
                agent_timeline.append({"step": step, "at": datetime.now(timezone.utc).isoformat()})

            mark("Orchestrator received query")
            await self.db.ensure_user(user_id)
            intent = self._parse_intent(user_query)
            agent_flow = [
                "Orchestrator → Planner",
                "Planner → Scheduler",
                "Scheduler → Execution",
                "Execution → Tools",
            ]

            mark("Orchestrator → Planner")
            tasks = await self.planner_agent.plan(goal=user_query)
            mark("Planner → Scheduler")
            schedule = await self.scheduler_agent.schedule(tasks=tasks, start_time=datetime.now(timezone.utc))
            mark("Scheduler → Execution")
            actions = await self.execution_agent.execute_plan(user_id=user_id, tasks=tasks, schedule=schedule)
            mark("Execution → Tools")

            notes_result = None
            if note:
                stored_note = await self.knowledge_agent.store_note(user_id=user_id, note=note, tags=note_tags or [])
                notes_result = {"stored": stored_note}
                agent_flow.append("Tools → Knowledge")
                mark("Tools → Knowledge")

            mark("Tools → Performance")
            perf_data = await self.db.get_performance(user_id=user_id)
            performance_result = (await self.performance_agent.analyze(perf_data)).model_dump()
            agent_flow.append("Tools → Performance")
            agent_flow.append("Performance → Orchestrator")
            mark("Performance → Orchestrator")

            result = WorkflowResult(
                intent=intent,
                agent_flow=agent_flow,
                agent_timeline=agent_timeline,
                tasks=tasks,
                schedule=schedule,
                actions=actions,
                notes=notes_result,
                performance=performance_result,
            )

            self.workflow_state[user_id] = {
                "query": user_query,
                "intent": intent,
                "task_count": len(tasks),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            return result
        except Exception as exc:
            raise RuntimeError(f"Orchestrator failed workflow execution: {exc}") from exc

    def _parse_intent(self, user_query: str) -> str:
        """Parse user intent category from natural language query."""
        lowered = user_query.lower()
        if "improve" in lowered or "study" in lowered:
            return "study_planning"
        if "task" in lowered or "todo" in lowered:
            return "task_management"
        if "note" in lowered:
            return "knowledge_management"
        return "general_productivity"
