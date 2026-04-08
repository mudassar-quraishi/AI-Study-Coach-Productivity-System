"""Notes tool module in MCP style abstraction."""

from __future__ import annotations

from db.database import Database


class NotesTool:
    """Tool for saving and retrieving tagged notes."""

    def __init__(self, db: Database) -> None:
        """Initialize notes tool with database dependency."""
        self.db = db

    async def save_note(self, user_id: str, content: str, tags: list[str]) -> dict:
        """Persist a note and return structured metadata."""
        try:
            created = await self.db.save_note(user_id=user_id, content=content, tags=tags)
            return {"tool": "notes_tool", "action": "save_note", "result": created}
        except Exception as exc:
            raise RuntimeError(f"Notes tool failed to save note: {exc}") from exc

    async def get_notes(self, user_id: str, query: str | None = None, tags: list[str] | None = None) -> dict:
        """Retrieve notes by optional query and tag filters."""
        try:
            notes = await self.db.get_notes(user_id=user_id, query=query, tags=tags or [])
            return {"tool": "notes_tool", "action": "get_notes", "result": notes}
        except Exception as exc:
            raise RuntimeError(f"Notes tool failed to get notes: {exc}") from exc
