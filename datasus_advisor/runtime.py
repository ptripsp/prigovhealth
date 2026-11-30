"""Session and Memory Bank builders for Agent Runtime (Vertex AI) and local SQLite."""

from __future__ import annotations

import os

from .config import get_settings, is_managed_runtime
from .memory import RedactingMemoryService


def build_session_service():
    settings = get_settings()
    engine_id = os.getenv("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    if is_managed_runtime() and settings.project_id and engine_id:
        from google.adk.sessions import VertexAiSessionService

        return VertexAiSessionService(
            project=settings.project_id,
            location=settings.location,
            agent_engine_id=engine_id,
        )
    from google.adk.sessions import DatabaseSessionService

    os.makedirs(".adk", exist_ok=True)
    return DatabaseSessionService(db_url="sqlite+aiosqlite:///.adk/sessions.db")


def build_memory_service():
    settings = get_settings()
    engine_id = os.getenv("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    if is_managed_runtime() and settings.project_id and engine_id:
        from google.adk.memory import VertexAiMemoryBankService

        inner = VertexAiMemoryBankService(
            project=settings.project_id,
            location=settings.location,
            agent_engine_id=engine_id,
        )
    else:
        from google.adk.memory import InMemoryMemoryService

        inner = InMemoryMemoryService()
    return RedactingMemoryService(inner)
