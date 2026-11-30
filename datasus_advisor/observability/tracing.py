"""OpenTelemetry tracing helper (privacy-by-design: never captures message content in spans)."""

from __future__ import annotations

import os

from opentelemetry import trace


def configure_tracing() -> None:
    """Enables Cloud Trace exporter locally when ENABLE_CLOUD_TRACE=true."""
    os.environ.setdefault("ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS", "false")
    os.environ.setdefault("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", "NO_CONTENT")
    if os.getenv("ENABLE_CLOUD_TRACE", "").lower() != "true":
        return
    try:
        from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(resource=Resource.create({"service.name": "datasus-advisor"}))
        provider.add_span_processor(BatchSpanProcessor(CloudTraceSpanExporter()))
        trace.set_tracer_provider(provider)
    except Exception:  # noqa: BLE001
        pass


def get_tracer(name: str = "datasus_advisor") -> trace.Tracer:
    return trace.get_tracer(name)
