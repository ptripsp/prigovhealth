"""Parameterized BigQuery client for the ``datasus_curated`` dataset with FinOps guardrails.

Never accepts free-form SQL from LLMs: all queries are fixed parameterized templates
protected by ``maximum_bytes_billed``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.config import settings

logger = logging.getLogger(__name__)


class BigQueryCuratedClient:
    """Queries pre-aggregated monthly DATASUS tables in BigQuery."""

    def __init__(self) -> None:
        self._client: Any | None = None

    def _get_client(self) -> Any:
        if not settings.google_cloud_project:
            raise RuntimeError("GOOGLE_CLOUD_PROJECT is not configured for BigQuery.")
        if self._client is None:
            from google.cloud import bigquery

            self._client = bigquery.Client(project=settings.google_cloud_project)
        return self._client

    def _run_sync(self, sql: str, params: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        from google.cloud import bigquery

        client = self._get_client()
        bq_params = []
        for name, value in params.items():
            if value is None:
                continue
            if isinstance(value, int):
                bq_params.append(bigquery.ScalarQueryParameter(name, "INT64", value))
            else:
                bq_params.append(bigquery.ScalarQueryParameter(name, "STRING", str(value)))

        job_config = bigquery.QueryJobConfig(
            query_parameters=bq_params,
            maximum_bytes_billed=settings.bq_max_bytes_billed,
            use_query_cache=True,
        )
        job = client.query(sql, job_config=job_config)
        rows = [dict(row.items()) for row in job.result(timeout=settings.bq_timeout_seconds)]
        bytes_billed = int(job.total_bytes_billed or 0)
        return rows, bytes_billed

    async def query_curated(
        self,
        table: str,
        *,
        uf: str | None = None,
        municipio: str | None = None,
        extra_filters: dict[str, Any] | None = None,
        limite: int = 25,
    ) -> tuple[list[dict[str, Any]], int]:
        allowed_tables = {
            "cnes_rede_mensal",
            "sih_internacoes_mensal",
            "sia_producao_mensal",
            "sim_mortalidade_mensal",
            "vigilancia_indicadores",
        }
        if table not in allowed_tables:
            raise ValueError(f"Unsupported curated table: {table}")

        dataset_fqn = f"`{settings.google_cloud_project}.{settings.datasus_bq_dataset}.{table}`"
        clauses = ["1=1"]
        params: dict[str, Any] = {"limite": max(1, min(limite, 100))}

        if uf and uf != "BR":
            clauses.append("uf = @uf")
            params["uf"] = uf
        if municipio:
            clauses.append("LOWER(CAST(id_municipio_ibge AS STRING)) = LOWER(@municipio)")
            params["municipio"] = municipio
        for col, val in (extra_filters or {}).items():
            if val is not None and col.isidentifier():
                clauses.append(f"{col} = @{col}")
                params[col] = val

        sql = f"SELECT * FROM {dataset_fqn} WHERE {' AND '.join(clauses)} LIMIT @limite"
        return await asyncio.to_thread(self._run_sync, sql, params)
