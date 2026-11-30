"""Server-side MCP observability middleware (intent vs. outcome + W3C traceparent)."""

from __future__ import annotations

import logging
import time
from typing import Any

from opentelemetry import trace

logger = logging.getLogger("mcp_datasus.audit")


class ObservabilityMiddleware:
    """Logs structured mcp_tool_intent / mcp_tool_outcome pairs for every MCP tool call."""

    async def __call__(self, context: Any, call_next: Any) -> Any:
        method = getattr(context, "method", None)
        if method != "tools/call":
            return await call_next(context)

        params = getattr(context, "params", None)
        tool_name = getattr(params, "name", "unknown")
        started = time.perf_counter()
        span = trace.get_current_span()
        span.set_attribute("datasus.mcp.tool", tool_name)

        logger.info(
            "mcp_tool_intent",
            extra={"event": "mcp_tool_intent", "tool": tool_name},
        )
        try:
            result = await call_next(context)
        except Exception as exc:
            latency_ms = round((time.perf_counter() - started) * 1000, 1)
            logger.error(
                "mcp_tool_outcome",
                extra={
                    "event": "mcp_tool_outcome",
                    "tool": tool_name,
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "latency_ms": latency_ms,
                },
            )
            raise

        latency_ms = round((time.perf_counter() - started) * 1000, 1)
        structured = getattr(result, "structuredContent", None)
        if not isinstance(structured, dict) and isinstance(result, dict):
            structured = result
        meta = (structured or {}).get("metadados_fonte") if isinstance(structured, dict) else {}
        registros = (structured or {}).get("registros") if isinstance(structured, dict) else None
        data_origin = meta.get("origem_leitura") if isinstance(meta, dict) else None
        suppressed = meta.get("celulas_suprimidas_lgpd", 0) if isinstance(meta, dict) else 0
        bytes_billed = meta.get("bigquery_bytes_billed", 0) if isinstance(meta, dict) else 0

        span.set_attribute("datasus.mcp.data_origin", str(data_origin or "unknown"))
        span.set_attribute("datasus.mcp.latency_ms", latency_ms)
        logger.info(
            "mcp_tool_outcome",
            extra={
                "event": "mcp_tool_outcome",
                "tool": tool_name,
                "status": "success",
                "latency_ms": latency_ms,
                "records_returned": len(registros) if isinstance(registros, list) else None,
                "data_origin": data_origin,
                "small_cell_suppressions": suppressed,
                "bigquery_bytes_billed": bytes_billed,
            },
        )
        return result
