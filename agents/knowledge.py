"""Knowledge agent module."""

from __future__ import annotations

from db.database import Database


class KnowledgeAgent:
    """Stores and retrieves tagged notes as the system memory layer."""

    def __init__(self, db: Database) -> None:
        """Initialize knowledge agent with database access."""
        self.db = db

    async def store_note(self, user_id: str, note: str, tags: list[str]) -> dict:
        """Store a note with tags and return persisted record."""
        try:
            return await self.db.save_note(user_id=user_id, content=note, tags=tags)
        except Exception as exc:
            raise RuntimeError(f"Knowledge agent failed to store note: {exc}") from exc

    async def retrieve_notes(self, user_id: str, query: str | None = None, tags: list[str] | None = None) -> list[dict]:
        """Retrieve notes by semantic query string and optional tag filters."""
        try:
            return await self.db.get_notes(user_id=user_id, query=query, tags=tags or [])
        except Exception as exc:
            raise RuntimeError(f"Knowledge agent failed to retrieve notes: {exc}") from exc
