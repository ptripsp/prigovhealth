"""OpenTelemetry Cloud Trace configuration for the MCP server."""

from __future__ import annotations

import logging
import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = logging.getLogger(__name__)


def configure_tracing() -> None:
    """Configures Cloud Trace export when running on Cloud Run or when explicitly enabled."""
    on_cloud_run = bool(os.getenv("K_SERVICE"))
    enabled = os.getenv("ENABLE_CLOUD_TRACE", "").lower() == "true" or on_cloud_run
    if not enabled:
        return
    try:
        from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter

        provider = TracerProvider(resource=Resource.create({"service.name": "mcp-datasus"}))
        provider.add_span_processor(BatchSpanProcessor(CloudTraceSpanExporter()))
        trace.set_tracer_provider(provider)
    except Exception as exc:  # noqa: BLE001
        logger.warning("cloud_trace_init_skipped", extra={"error": str(exc)})
