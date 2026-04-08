AI Study Coach + Productivity OS

Overview
This project is a production-style multi-agent AI backend system using FastAPI, async Python, SQLite, and an MCP-style tool abstraction.

Implemented Agents
1. Orchestrator Agent
2. Planner Agent
3. Scheduler Agent
4. Knowledge Agent
5. Performance Agent
6. Execution Agent

Project Structure
project/
  agents/
    orchestrator.py
    planner.py
    scheduler.py
    knowledge.py
    performance.py
    execution.py
    llm_client.py
  tools/
    calendar_tool.py
    task_tool.py
    notes_tool.py
    mcp.py
  db/
    models.py
    database.py
  api/
    routes.py
  main.py

Run Instructions
1. Open terminal in project directory.
2. Create virtual environment:
   python -m venv .venv
3. Activate virtual environment:
   .venv\Scripts\activate
4. Install dependencies:
   pip install -r requirements.txt
5. Install test dependencies (for local validation):
  pip install -r requirements-dev.txt
6. Copy environment template:
   copy .env.example .env
7. Optional: set OPENAI_API_KEY in .env for model-backed planning.
8. Start API server:
   uvicorn main:app --reload

API Endpoints
- POST /query
- POST /tasks
- GET /tasks
- POST /notes
- GET /notes
- POST /performance
- GET /performance
- POST /tasks/{task_id}

Example API Request
POST /query
{
  "user_id": "u-123",
  "user_query": "I want to improve math in 30 days",
  "note": "Need to revise algebra and calculus basics",
  "note_tags": ["math", "revision"]
}

Example Response (shape)
{
  "intent": "study_planning",
  "tasks": [
    {"task": "Baseline assessment for math", "priority": "high", "days": 5}
  ],
  "schedule": [
    {
      "task": "Baseline assessment for math",
      "priority": "high",
      "scheduled_at": "2026-04-07T10:30:00Z",
      "deadline": "2026-04-12T10:30:00Z"
    }
  ],
  "actions": [
    {"tool": "task_tool", "action": "create_task", "result": {"id": 1}},
    {"tool": "calendar_tool", "action": "create_event", "result": {"id": 1}}
  ],
  "notes": {
    "stored": {
      "id": 1,
      "content": "Need to revise algebra and calculus basics",
      "tags": ["math", "revision"]
    }
  },
  "performance": {
    "weak_areas": [],
    "suggestions": ["Add performance entries to enable adaptive coaching."],
    "trend": "stable",
    "average_accuracy": 0.0
  }
}

Full Working Flow Demonstration
1. Start server:
   uvicorn main:app --reload
2. Run demo script in another terminal:
   python demo_flow.py
3. The script performs:
   - POST /query for full multi-agent workflow
   - POST /performance to add metric
   - GET /notes and GET /tasks to verify persistence
4. Script prints complete JSON output.

Testing
1. Install development dependencies:
  pip install -r requirements-dev.txt
2. Run tests:
  pytest -q
3. The suite validates:
  - End-to-end orchestrator pipeline via POST /query
  - Task creation and update API behavior
  - Notes storage and filtered retrieval
  - Performance storage and trend analysis output

Production Deployment (Docker)
1. Build image:
  docker build -t ai-study-coach:latest .
2. Run container directly:
  docker run --rm -p 8000:8000 -e DATABASE_URL=/data/project_data.db -v ai-study-coach-data:/data ai-study-coach:latest
3. Or start with compose:
  docker compose up --build -d
4. Stop compose deployment:
  docker compose down
