"""Configuration for the DATASUS MCP server."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "mcp-datasus"
    environment: str = "development"
    log_level: str = "INFO"
    port: int = 8080

    # BigQuery curated layer (FinOps protected)
    google_cloud_project: str | None = None
    datasus_bq_dataset: str = "datasus_curated"
    bq_max_bytes_billed: int = 250 * 1024 * 1024  # 250 MB hard cap per query
    bq_timeout_seconds: float = 20.0

    # Official Ministry of Health REST APIs
    demas_base_url: str = "https://apidadosabertos.saude.gov.br"
    ckan_base_url: str = "https://opendatasus.saude.gov.br/api/3/action"
    http_timeout_seconds: float = 12.0

    # Cache & privacy
    cache_ttl_seconds: int = 3600
    small_cell_threshold: int = 5  # LGPD anti-reidentification suppression (0 < n < 5)
    enable_cloud_trace: bool = False


settings = Settings()
