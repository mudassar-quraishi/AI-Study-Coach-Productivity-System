"""Integration tests for AI Study Coach + Productivity OS API."""

from __future__ import annotations

import importlib
from pathlib import Path

from fastapi.testclient import TestClient


def _load_test_client(monkeypatch, tmp_path: Path) -> TestClient:
    """Load app with isolated test database and return client."""
    db_file = tmp_path / "test_project_data.db"
    monkeypatch.setenv("DATABASE_URL", str(db_file))
    import main

    importlib.reload(main)
    return TestClient(main.app)


def test_query_runs_full_multi_agent_workflow(monkeypatch, tmp_path):
    """Validate orchestrated query produces intent, tasks, schedule, and actions."""
    with _load_test_client(monkeypatch, tmp_path) as client:
        payload = {
            "user_id": "test-user",
            "user_query": "I want to improve math in 30 days",
            "note": "Practice algebra daily",
            "note_tags": ["math", "algebra"],
        }
        response = client.post("/query", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["intent"] == "study_planning"
    assert "agent_flow" in data
    assert "agent_timeline" in data
    assert len(data["agent_timeline"]) >= 6
    assert all("step" in item and "at" in item for item in data["agent_timeline"])
    assert any(item["step"] == "Execution → Tools" for item in data["agent_timeline"])
    assert data["agent_flow"][:4] == [
        "Orchestrator → Planner",
        "Planner → Scheduler",
        "Scheduler → Execution",
        "Execution → Tools",
    ]
    assert len(data["tasks"]) > 0
    assert len(data["schedule"]) == len(data["tasks"])
    assert len(data["actions"]) >= len(data["tasks"]) * 2
    assert data["notes"]["stored"]["content"] == "Practice algebra daily"
    assert any("Revise Algebra: Quadratic Equations (20 MCQs)" == task["task"] for task in data["tasks"])

    times = [slot["scheduled_at"] for slot in data["schedule"]]
    assert len(times) == len(set(times))


def test_tasks_notes_and_performance_endpoints(monkeypatch, tmp_path):
    """Validate direct API endpoints for tasks, notes, and performance analytics."""
    with _load_test_client(monkeypatch, tmp_path) as client:
        task_payload = {
            "user_id": "test-user",
            "title": "Study geometry",
            "priority": "high",
            "status": "pending",
            "deadline": "2026-05-01T18:00:00",
        }
        create_task = client.post("/tasks", json=task_payload)
        assert create_task.status_code == 200
        task_id = create_task.json()["result"]["id"]

        update_task = client.post(f"/tasks/{task_id}", json={"status": "in_progress"})
        assert update_task.status_code == 200
        assert update_task.json()["result"]["status"] == "in_progress"

        list_tasks = client.get("/tasks", params={"user_id": "test-user"})
        assert list_tasks.status_code == 200
        assert len(list_tasks.json()["tasks"]) >= 1

        note_payload = {
            "user_id": "test-user",
            "content": "Triangles and circles revision",
            "tags": ["geometry", "revision"],
        }
        save_note = client.post("/notes", json=note_payload)
        assert save_note.status_code == 200

        get_notes = client.get(
            "/notes",
            params={
                "user_id": "test-user",
                "query_text": "Triangles",
                "tags": ["geometry"],
            },
        )
        assert get_notes.status_code == 200
        assert len(get_notes.json()["notes"]) == 1

        perf_payload = {
            "user_id": "test-user",
            "topic": "geometry",
            "accuracy": 0.65,
            "time_spent": 45,
        }
        create_perf = client.post("/performance", json=perf_payload)
        assert create_perf.status_code == 200
        assert "analysis" in create_perf.json()

        get_perf = client.get("/performance", params={"user_id": "test-user"})
        assert get_perf.status_code == 200
        analysis = get_perf.json()["analysis"]
        assert analysis["average_accuracy"] == 0.65
        assert analysis["trend"] in {"improving", "declining", "stable"}


def test_update_nonexistent_task_returns_404(monkeypatch, tmp_path):
    """Ensure update endpoint returns 404 when task_id does not exist."""
    with _load_test_client(monkeypatch, tmp_path) as client:
        response = client.post("/tasks/999999", json={"status": "done"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"
