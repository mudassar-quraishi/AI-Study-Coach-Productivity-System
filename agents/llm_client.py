"""LLM client wrapper with deterministic fallback behavior."""

from __future__ import annotations

import json
import os
from typing import Any

from openai import AsyncOpenAI


class LLMClient:
    """Provides async access to OpenAI-compatible chat completions."""

    def __init__(self) -> None:
        """Initialize client configuration from environment variables."""
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("AI_STUDY_COACH_MODEL", "gpt-4o-mini")
        self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None

    async def json_completion(self, system_prompt: str, user_prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
        """Return JSON completion from model, or fallback when model is unavailable."""
        if not self.client:
            return fallback

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = response.choices[0].message.content
            if not content:
                return fallback
            return json.loads(content)
        except Exception:
            return fallback
