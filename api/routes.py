"""FastAPI route definitions for AI Study Coach + Productivity OS."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from db.models import (
    ActionRequest,
    NoteCreateRequest,
    PerformanceCreateRequest,
    TaskCreateRequest,
    TaskUpdateRequest,
    UserQueryRequest,
)

router = APIRouter()


@router.post("/query")
async def query(request_body: UserQueryRequest, request: Request) -> dict:
    """Run the full orchestrator workflow for a user query."""
    try:
        orchestrator = request.app.state.orchestrator
        result = await orchestrator.run(
            user_id=request_body.user_id,
            user_query=request_body.user_query,
            note=request_body.note,
            note_tags=request_body.note_tags,
        )
        return result.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/tasks")
async def create_task(request_body: TaskCreateRequest, request: Request) -> dict:
    """Create a task through the execution agent and MCP task tool."""
    try:
        action = ActionRequest(
            action="create_task",
            payload={
                "user_id": request_body.user_id,
                "task": request_body.title,
                "priority": request_body.priority,
                "deadline": request_body.deadline.isoformat(),
            },
        )
        execution_agent = request.app.state.execution_agent
        return await execution_agent.execute_action(action)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/tasks")
async def get_tasks(request: Request, user_id: str = Query(default="default-user")) -> dict:
    """Return all tasks for a user."""
    try:
        db = request.app.state.db
        tasks = await db.list_tasks(user_id=user_id)
        return {"tasks": tasks}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/tasks/{task_id}")
async def update_task(task_id: int, request_body: TaskUpdateRequest, request: Request) -> dict:
    """Update task status through execution agent and MCP task tool."""
    try:
        db = request.app.state.db
        existing_task = await db.get_task_by_id(task_id=task_id)
        if existing_task is None:
            raise HTTPException(status_code=404, detail="Task not found")

        action = ActionRequest(
            action="update_task",
            payload={"task_id": task_id, "status": request_body.status},
        )
        execution_agent = request.app.state.execution_agent
        return await execution_agent.execute_action(action)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/notes")
async def create_note(request_body: NoteCreateRequest, request: Request) -> dict:
    """Store a note through execution agent and MCP notes tool."""
    try:
        action = ActionRequest(
            action="save_note",
            payload={
                "user_id": request_body.user_id,
                "content": request_body.content,
                "tags": request_body.tags,
            },
        )
        execution_agent = request.app.state.execution_agent
        return await execution_agent.execute_action(action)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/notes")
async def get_notes(
    request: Request,
    user_id: str = Query(default="default-user"),
    query_text: str | None = Query(default=None),
    tags: list[str] = Query(default=[]),
) -> dict:
    """Retrieve notes via knowledge agent with query and tags support."""
    try:
        knowledge_agent = request.app.state.knowledge_agent
        notes = await knowledge_agent.retrieve_notes(user_id=user_id, query=query_text, tags=tags)
        return {"notes": notes}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/performance")
async def create_performance(request_body: PerformanceCreateRequest, request: Request) -> dict:
    """Store performance data and return refreshed analysis."""
    try:
        db = request.app.state.db
        performance_agent = request.app.state.performance_agent
        stored = await db.save_performance(
            user_id=request_body.user_id,
            topic=request_body.topic,
            accuracy=request_body.accuracy,
            time_spent=request_body.time_spent,
        )
        all_records = await db.get_performance(user_id=request_body.user_id)
        analysis = await performance_agent.analyze(all_records)
        return {"stored": stored, "analysis": analysis.model_dump()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/performance")
async def get_performance(request: Request, user_id: str = Query(default="default-user")) -> dict:
    """Return all performance records and computed trend analysis."""
    try:
        db = request.app.state.db
        performance_agent = request.app.state.performance_agent
        records = await db.get_performance(user_id=user_id)
        analysis = await performance_agent.analyze(records)
        return {"performance": records, "analysis": analysis.model_dump()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
