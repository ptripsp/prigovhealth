"""Runtime configuration, model routing (Flash vs. Pro), and retry policies."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

from google.adk.models.google_llm import Gemini
from google.genai import types


def is_managed_runtime() -> bool:
    """True when running inside Agent Runtime (Vertex AI Agent Engine) or Cloud Run."""
    return bool(
        os.getenv("K_SERVICE")
        or os.getenv("VERTEX_AI_AGENT_ENGINE")
        or os.getenv("GOOGLE_CLOUD_AGENT_ENGINE_ID")
    )


@dataclass(frozen=True)
class ModelRouting:
    router: str = os.getenv("MODEL_ROUTER", "gemini-2.5-flash")
    collector: str = os.getenv("MODEL_COLLECTOR", "gemini-2.5-flash")
    analyst: str = os.getenv("MODEL_ANALYST", "gemini-2.5-pro")
    critic: str = os.getenv("MODEL_CRITIC", "gemini-2.5-flash")
    summarizer: str = os.getenv("MODEL_SUMMARIZER", "gemini-2.5-flash")


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "datasus_advisor")
    project_id: str | None = os.getenv("GOOGLE_CLOUD_PROJECT")
    location: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    mcp_url_secret_id: str = os.getenv("MCP_URL_SECRET_ID", "datasus-mcp-url")
    mcp_timeout_seconds: float = float(os.getenv("MCP_TIMEOUT_SECONDS", "30"))
    reports_bucket: str | None = os.getenv("REPORTS_BUCKET")
    model_armor_template: str | None = os.getenv("MODEL_ARMOR_TEMPLATE")
    guardrails_fail_mode: str = os.getenv("GUARDRAILS_FAIL_MODE", "open").lower()
    vertex_search_datastore: str | None = (
        os.getenv("AGENT_SEARCH_DATASTORE") or os.getenv("VERTEX_SEARCH_DATASTORE")
    )
    pii_redaction_mode: str = os.getenv(
        "PII_REDACTION_MODE", "dlp" if is_managed_runtime() else "regex"
    ).lower()
    compaction_interval: int = int(os.getenv("COMPACTION_INTERVAL", "6"))
    compaction_overlap: int = int(os.getenv("COMPACTION_OVERLAP", "1"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    models: ModelRouting = field(default_factory=ModelRouting)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def build_model(model_name: str) -> Gemini:
    """Builds an ADK Gemini model with exponential backoff retry options."""
    return Gemini(
        model=model_name,
        retry_options=types.HttpRetryOptions(
            attempts=4,
            initial_delay=1.0,
            max_delay=16.0,
            exp_base=2.0,
            http_status_codes=[429, 500, 502, 503, 504],
        ),
    )
