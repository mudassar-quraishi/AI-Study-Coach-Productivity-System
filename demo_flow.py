"""Run a full working flow demonstration against the local API server."""

from __future__ import annotations

import json
import os

import requests


def run_demo() -> None:
    """Execute a complete workflow and print structured responses."""
    base_url = os.getenv("DEMO_BASE_URL", "http://127.0.0.1:8000")

    query_payload = {
        "user_id": "demo-user",
        "user_query": "I want to improve math in 30 days",
        "note": "Focus on algebra fundamentals and equation solving.",
        "note_tags": ["math", "algebra", "plan"],
    }

    perf_payload = {
        "user_id": "demo-user",
        "topic": "math",
        "accuracy": 0.62,
        "time_spent": 90,
    }

    query_response = requests.post(f"{base_url}/query", json=query_payload, timeout=30)
    query_response.raise_for_status()

    perf_response = requests.post(f"{base_url}/performance", json=perf_payload, timeout=30)
    perf_response.raise_for_status()

    notes_response = requests.get(
        f"{base_url}/notes",
        params={"user_id": "demo-user", "query_text": "algebra", "tags": ["math"]},
        timeout=30,
    )
    notes_response.raise_for_status()

    tasks_response = requests.get(f"{base_url}/tasks", params={"user_id": "demo-user"}, timeout=30)
    tasks_response.raise_for_status()

    output = {
        "query_result": query_response.json(),
        "performance_result": perf_response.json(),
        "notes_result": notes_response.json(),
        "tasks_result": tasks_response.json(),
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    run_demo()
