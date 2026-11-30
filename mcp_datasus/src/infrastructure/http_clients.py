"""Async HTTP clients for official Ministry of Health APIs (DEMAS and CKAN OpenDataSUS)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from src.config import settings

logger = logging.getLogger(__name__)


async def fetch_demas_estabelecimentos(
    *, uf: str | None = None, limite: int = 20
) -> list[dict[str, Any]]:
    """Fetches health facilities from DEMAS Open Data API (apidadosabertos.saude.gov.br)."""
    params: dict[str, Any] = {"limit": max(1, min(limite, 50)), "offset": 0}
    if uf and uf != "BR":
        params["sigla_uf"] = uf
    url = f"{settings.demas_base_url.rstrip('/')}/cnes/estabelecimentos"
    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("estabelecimentos") or payload.get("results") or []


async def search_ckan_opendatasus(termo_busca: str, limite: int = 10) -> list[dict[str, Any]]:
    """Searches official datasets in the OpenDataSUS CKAN catalog."""
    url = f"{settings.ckan_base_url.rstrip('/')}/package_search"
    params = {"q": termo_busca, "rows": max(1, min(limite, 25))}
    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        results = (data.get("result") or {}).get("results") or []
        return [
            {
                "id": item.get("name") or item.get("id"),
                "title": item.get("title"),
                "organization": (item.get("organization") or {}).get("title") or "OpenDataSUS",
                "url": f"https://opendatasus.saude.gov.br/dataset/{item.get('name', '')}",
                "formats": sorted(
                    {r.get("format", "").upper() for r in item.get("resources") or [] if r.get("format")}
                ),
            }
            for item in results
        ]
