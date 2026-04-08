"""Application entrypoint for AI Study Coach + Productivity OS."""

from __future__ import annotations

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from agents.execution import ExecutionAgent
from agents.knowledge import KnowledgeAgent
from agents.llm_client import LLMClient
from agents.orchestrator import OrchestratorAgent
from agents.performance import PerformanceAgent
from agents.planner import PlannerAgent
from agents.scheduler import SchedulerAgent
from api.routes import router
from db.database import Database
from tools.calendar_tool import CalendarTool
from tools.mcp import MCPToolManager
from tools.notes_tool import NotesTool
from tools.task_tool import TaskTool

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build and expose all runtime dependencies on app startup."""
    db = Database()
    await db.initialize()

    calendar_tool = CalendarTool(db=db)
    task_tool = TaskTool(db=db)
    notes_tool = NotesTool(db=db)
    tool_manager = MCPToolManager(
        calendar_tool=calendar_tool,
        task_tool=task_tool,
        notes_tool=notes_tool,
    )

    llm_client = LLMClient()
    planner_agent = PlannerAgent(llm_client=llm_client)
    scheduler_agent = SchedulerAgent()
    knowledge_agent = KnowledgeAgent(db=db)
    performance_agent = PerformanceAgent()
    execution_agent = ExecutionAgent(tool_manager=tool_manager)

    orchestrator = OrchestratorAgent(
        db=db,
        planner_agent=planner_agent,
        scheduler_agent=scheduler_agent,
        knowledge_agent=knowledge_agent,
        performance_agent=performance_agent,
        execution_agent=execution_agent,
    )

    app.state.db = db
    app.state.orchestrator = orchestrator
    app.state.execution_agent = execution_agent
    app.state.knowledge_agent = knowledge_agent
    app.state.performance_agent = performance_agent

    yield


app = FastAPI(title="AI Study Coach + Productivity OS", version="1.0.0", lifespan=lifespan)
app.include_router(router)
