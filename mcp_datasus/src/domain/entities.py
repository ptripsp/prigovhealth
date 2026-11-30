"""Domain entities and response metadata models for the DATASUS MCP server."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SourceMetadata(BaseModel):
    fonte: str
    sistema: str
    origem_leitura: str  # bigquery_curated | demas_http_live | ckan_http_live | ram_cache | fallback_seed_ram
    competencia_referencia: str | None = None
    celulas_suprimidas_lgpd: int = 0
    bigquery_bytes_billed: int = 0
    aviso: str | None = None


class DatasusQueryResult(BaseModel):
    filtros_aplicados: dict[str, Any] = Field(default_factory=dict)
    total_registros: int = 0
    registros: list[dict[str, Any]] = Field(default_factory=list)
    metadados_fonte: SourceMetadata
