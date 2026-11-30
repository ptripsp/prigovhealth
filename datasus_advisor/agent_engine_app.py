"""Agent Runtime entrypoint on Gemini Enterprise Agent Platform (source-based deployment).

Telemetry is controlled through ``GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true`` with
``ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS=false`` and
``OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=NO_CONTENT`` to keep prompts and
sensitive health text out of Cloud Trace.
"""

from vertexai.agent_engines import AdkApp

from .agent import app
from .runtime import build_memory_service, build_session_service

agent_engine = AdkApp(
    app=app,
    session_service_builder=build_session_service,
    memory_service_builder=build_memory_service,
)
