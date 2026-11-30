"""PII-redacting Memory Bank wrapper and async MemoryPlugin (non-blocking consolidation)."""

from __future__ import annotations

import asyncio
import copy
from typing import Any

from google.adk.agents.invocation_context import InvocationContext
from google.adk.plugins.base_plugin import BasePlugin

from .observability.logging import get_logger
from .observability.tracing import get_tracer
from .pii import redact_text

logger = get_logger("datasus_advisor.memory")


def _redact_session_copy(session: Any) -> Any:
    """Returns a deep copy of a session with all text parts scrubbed of PII/CNS."""
    cloned = copy.deepcopy(session)
    for event in getattr(cloned, "events", None) or []:
        content = getattr(event, "content", None)
        for part in getattr(content, "parts", None) or []:
            if getattr(part, "text", None):
                part.text = redact_text(part.text)
    return cloned


class RedactingMemoryService:
    """Wraps any ADK BaseMemoryService and redacts PII/CNS before persisting memories."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner

    async def add_session_to_memory(self, session: Any) -> Any:
        sanitized = _redact_session_copy(session)
        return await self._inner.add_session_to_memory(sanitized)

    async def search_memory(self, *, app_name: str, user_id: str, query: str) -> Any:
        return await self._inner.search_memory(
            app_name=app_name, user_id=user_id, query=redact_text(query)
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class MemoryPlugin(BasePlugin):
    """Triggers asynchronous Memory Bank consolidation at the end of every invocation."""

    def __init__(self) -> None:
        super().__init__(name="memory_bank")
        self._tasks: set[asyncio.Task[Any]] = set()

    async def after_run_callback(self, *, invocation_context: InvocationContext):
        memory_service = getattr(invocation_context, "memory_service", None)
        session = getattr(invocation_context, "session", None)
        if not memory_service or not session:
            return None

        async def _consolidate() -> None:
            with get_tracer().start_as_current_span("datasus.memory.consolidate"):
                try:
                    await memory_service.add_session_to_memory(session)
                except Exception as exc:  # noqa: BLE001
                    logger.error(
                        "memory_generation_failed",
                        extra={
                            "event": "memory_generation_failed",
                            "error_type": type(exc).__name__,
                            "error": str(exc),
                            "invocation_id": invocation_context.invocation_id,
                        },
                    )

        task = asyncio.create_task(_consolidate())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return None
