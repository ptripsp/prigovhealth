"""Local deterministic tools and HITL-protected GCS report export."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from google.adk.tools import FunctionTool

from ..config import get_settings
from ..schemas import (
    VALID_UFS,
    ExportReportResult,
    RankingResult,
    SupportedFiltersResult,
)

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def list_supported_datasus_filters() -> dict[str, Any]:
    """Lists all canonical UFs, supported epidemiological agravos, DATASUS systems, and CID-10 examples.

    Returns:
      Dictionary with valid filter values to guide recovery when a query has invalid parameters.
    """
    return SupportedFiltersResult(
        ufs=sorted(VALID_UFS),
        agravos=["dengue", "srag", "vacinacao"],
        sistemas=["CNES", "SIH/SUS", "SIA/SUS", "SIM", "SINAN / OpenDataSUS / PNI"],
        capitulos_cid10_exemplos={
            "A": "Doencas infecciosas e parasitarias",
            "C": "Neoplasias (tumores)",
            "I": "Doencas do aparelho circulatorio",
            "J": "Doencas do aparelho respiratorio",
            "O": "Gravidez, parto e puerperio",
            "V": "Causas externas",
        },
        formato_competencia="YYYY-MM (ex: 2026-06)",
    ).model_dump()


def calculate_weighted_health_ranking(
    regioes: list[dict[str, Any]],
    pesos: dict[str, float],
) -> dict[str, Any]:
    """Computes a deterministic 0-10 weighted ranking across regions (UFs or municipalities).

    Args:
      regioes: List of region dicts containing ``nome`` (str) and numeric metric keys
        matching ``pesos`` (normalized 0-10 or raw positive scores).
      pesos: Mapping of metric name -> weight (positive floats; automatically normalized to sum 1.0).

    Returns:
      Structured ``RankingResult`` with normalized weights and regions sorted descending by score.
    """
    if not regioes:
        return RankingResult(
            status="error",
            error_message="Lista de regioes vazia.",
            recovery_hint="Forneca ao menos duas regioes coletadas das ferramentas MCP antes de ranquear.",
        ).model_dump()
    positive_weights = {k: float(v) for k, v in pesos.items() if float(v) > 0}
    total_w = sum(positive_weights.values())
    if total_w <= 0:
        return RankingResult(
            status="error",
            error_message="Os pesos devem ser numeros positivos.",
            recovery_hint="Informe pesos positivos (ex: {'leitos_sus': 0.5, 'vacinacao': 0.3, 'mortalidade': 0.2}).",
        ).model_dump()

    norm_w = {k: round(v / total_w, 4) for k, v in positive_weights.items()}
    # Min-max normalize each metric across the provided regions to 0-10 for fair comparison
    bounds: dict[str, tuple[float, float]] = {}
    for metric in norm_w:
        vals = [float(r[metric]) for r in regioes if isinstance(r.get(metric), (int, float))]
        bounds[metric] = (min(vals), max(vals)) if vals else (0.0, 1.0)

    ranked: list[dict[str, Any]] = []
    for region in regioes:
        score = 0.0
        breakdown: dict[str, float] = {}
        for metric, weight in norm_w.items():
            raw = region.get(metric)
            if not isinstance(raw, (int, float)):
                norm_val = 0.0
            else:
                lo, hi = bounds[metric]
                norm_val = 10.0 if hi == lo else round(((float(raw) - lo) / (hi - lo)) * 10.0, 2)
            breakdown[metric] = norm_val
            score += norm_val * weight
        ranked.append(
            {
                "nome": str(region.get("nome") or region.get("uf") or "Desconhecido"),
                "score_ponderado": round(score, 2),
                "detalhes_normalizados": breakdown,
            }
        )
    ranked.sort(key=lambda item: item["score_ponderado"], reverse=True)
    for idx, item in enumerate(ranked, start=1):
        item["posicao"] = idx

    return RankingResult(
        status="success",
        pesos_normalizados=norm_w,
        ranking=ranked,
    ).model_dump()


def export_report_to_gcs(
    titulo: str,
    conteudo_markdown: str,
) -> dict[str, Any]:
    """Exports an approved DATASUS analytical report to Cloud Storage (requires human confirmation).

    Args:
      titulo: Short report title used to construct a sanitized GCS object name.
      conteudo_markdown: Full grounded Markdown report to store.

    Returns:
      Structured ``ExportReportResult`` with ``gcs_uri`` on success or actionable ``recovery_hint`` on error.
    """
    bucket_name = get_settings().reports_bucket
    if not bucket_name:
        return ExportReportResult(
            status="error",
            error_message="REPORTS_BUCKET nao configurado neste ambiente.",
            recovery_hint="Informe ao usuario que o bucket de relatorios nao esta configurado.",
        ).model_dump()

    slug = _SAFE_NAME_RE.sub("-", titulo.strip().lower()).strip("-")[:60] or "relatorio-datasus"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    blob_name = f"reports/{stamp}-{slug}.md"

    try:
        from google.cloud import storage

        client = storage.Client(project=get_settings().project_id)
        blob = client.bucket(bucket_name).blob(blob_name)
        data = conteudo_markdown.encode("utf-8")
        blob.upload_from_string(data, content_type="text/markdown; charset=utf-8")
        return ExportReportResult(
            status="success",
            gcs_uri=f"gs://{bucket_name}/{blob_name}",
            bytes_written=len(data),
        ).model_dump()
    except Exception as exc:  # noqa: BLE001
        return ExportReportResult(
            status="error",
            error_message=str(exc)[:300],
            recovery_hint="Nao repita automaticamente; informe ao usuario que a gravacao no GCS falhou.",
        ).model_dump()


list_supported_datasus_filters_tool = FunctionTool(list_supported_datasus_filters)
calculate_weighted_health_ranking_tool = FunctionTool(calculate_weighted_health_ranking)
export_report_to_gcs_tool = FunctionTool(export_report_to_gcs, require_confirmation=True)
