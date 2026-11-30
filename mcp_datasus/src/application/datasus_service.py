"""DATASUS domain service: hybrid BigQuery curated + DEMAS/CKAN HTTP + RAM cache + fallback seed.

Every aggregate query enforces LGPD small-cell suppression (0 < n < 5) and reports
``metadados_fonte.origem_leitura`` for end-to-end observability.
"""

from __future__ import annotations

import logging
from typing import Any

from src.config import settings
from src.domain.entities import DatasusQueryResult, SourceMetadata
from src.domain.glossary import get_glossary_content
from src.domain.normalizer import (
    apply_small_cell_suppression,
    normalize_agravo,
    normalize_cid10_chapter,
    normalize_uf,
)
from src.infrastructure.bigquery_client import BigQueryCuratedClient
from src.infrastructure.fallback_seed import (
    FALLBACK_CKAN_PACKAGES,
    FALLBACK_CNES,
    FALLBACK_SIA,
    FALLBACK_SIH,
    FALLBACK_SIM,
    FALLBACK_VIGILANCIA,
)
from src.infrastructure.http_clients import search_ckan_opendatasus
from src.infrastructure.memory_cache import MemoryCache

logger = logging.getLogger(__name__)


def _filter_seed(
    rows: list[dict[str, Any]],
    *,
    uf: str | None = None,
    municipio: str | None = None,
    extra: dict[str, Any] | None = None,
    limite: int = 25,
) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for row in rows:
        if uf and uf != "BR" and str(row.get("uf", "")).upper() != uf:
            continue
        if municipio and municipio.lower() not in str(row.get("municipio", "")).lower():
            continue
        ok = True
        for k, v in (extra or {}).items():
            if v is None:
                continue
            if str(row.get(k, "")).lower() != str(v).lower():
                ok = False
                break
        if ok:
            matched.append(dict(row))
        if len(matched) >= limite:
            break
    return matched


class DatasusService:
    def __init__(self) -> None:
        self._cache = MemoryCache(default_ttl=settings.cache_ttl_seconds)
        self._bq = BigQueryCuratedClient()

    async def _query_with_fallback(
        self,
        *,
        cache_key: str,
        bq_table: str,
        sistema: str,
        fonte: str,
        seed_rows: list[dict[str, Any]],
        count_fields: tuple[str, ...],
        uf: str | None = None,
        municipio: str | None = None,
        extra_filters: dict[str, Any] | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        cached = self._cache.get(cache_key)
        if cached is not None:
            result = dict(cached)
            meta = dict(result["metadados_fonte"])
            meta["origem_leitura"] = "ram_cache"
            result["metadados_fonte"] = meta
            return result

        bytes_billed = 0
        origem = "bigquery_curated"
        aviso: str | None = None

        try:
            rows, bytes_billed = await self._bq.query_curated(
                bq_table,
                uf=uf,
                municipio=municipio,
                extra_filters=extra_filters,
                limite=limite,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "bigquery_curated_fallback",
                extra={"table": bq_table, "error": str(exc)},
            )
            rows = _filter_seed(
                seed_rows, uf=uf, municipio=municipio, extra=extra_filters, limite=limite
            )
            origem = "fallback_seed_ram"
            aviso = (
                "Camada BigQuery curada indisponivel neste ambiente; exibindo snapshot "
                "validado de demonstracao (origem_leitura='fallback_seed_ram')."
            )

        sanitized_rows, suppressed = apply_small_cell_suppression(
            rows, count_fields=count_fields, threshold=settings.small_cell_threshold
        )
        payload = DatasusQueryResult(
            filtros_aplicados={
                "uf": uf or "BR",
                "municipio": municipio,
                **(extra_filters or {}),
                "limite": limite,
            },
            total_registros=len(sanitized_rows),
            registros=sanitized_rows,
            metadados_fonte=SourceMetadata(
                fonte=fonte,
                sistema=sistema,
                origem_leitura=origem,
                celulas_suprimidas_lgpd=suppressed,
                bigquery_bytes_billed=bytes_billed,
                aviso=aviso,
            ),
        ).model_dump()

        if origem != "fallback_seed_ram":
            self._cache.set(cache_key, payload)
        return payload

    async def consultar_rede_cnes(
        self,
        uf: str | None = None,
        municipio: str | None = None,
        tipo_unidade: str | None = None,
        competencia: str | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        uf_norm = normalize_uf(uf)
        extra = {"tipo_unidade": tipo_unidade, "competencia": competencia}
        return await self._query_with_fallback(
            cache_key=f"cnes:{uf_norm}:{municipio}:{tipo_unidade}:{competencia}:{limite}",
            bq_table="cnes_rede_mensal",
            sistema="CNES",
            fonte="DATASUS / CNES (Camada Curada)",
            seed_rows=FALLBACK_CNES,
            count_fields=("total_estabelecimentos", "leitos_existentes", "leitos_sus", "leitos_uti_sus"),
            uf=uf_norm,
            municipio=municipio,
            extra_filters={k: v for k, v in extra.items() if v is not None},
            limite=limite,
        )

    async def consultar_internacoes_sih(
        self,
        uf: str | None = None,
        municipio: str | None = None,
        capitulo_cid10: str | None = None,
        competencia: str | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        uf_norm = normalize_uf(uf)
        cid_norm = normalize_cid10_chapter(capitulo_cid10)
        extra = {"capitulo_cid10": cid_norm, "competencia": competencia}
        return await self._query_with_fallback(
            cache_key=f"sih:{uf_norm}:{municipio}:{cid_norm}:{competencia}:{limite}",
            bq_table="sih_internacoes_mensal",
            sistema="SIH/SUS",
            fonte="DATASUS / SIH-SUS (Camada Curada)",
            seed_rows=FALLBACK_SIH,
            count_fields=("total_internacoes", "obitos_hospitalares"),
            uf=uf_norm,
            municipio=municipio,
            extra_filters={k: v for k, v in extra.items() if v is not None},
            limite=limite,
        )

    async def consultar_producao_ambulatorial_sia(
        self,
        uf: str | None = None,
        municipio: str | None = None,
        grupo_procedimento: str | None = None,
        competencia: str | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        uf_norm = normalize_uf(uf)
        extra = {"grupo_procedimento": grupo_procedimento, "competencia": competencia}
        return await self._query_with_fallback(
            cache_key=f"sia:{uf_norm}:{municipio}:{grupo_procedimento}:{competencia}:{limite}",
            bq_table="sia_producao_mensal",
            sistema="SIA/SUS",
            fonte="DATASUS / SIA-SUS (Camada Curada)",
            seed_rows=FALLBACK_SIA,
            count_fields=("quantidade_aprovada",),
            uf=uf_norm,
            municipio=municipio,
            extra_filters={k: v for k, v in extra.items() if v is not None},
            limite=limite,
        )

    async def consultar_mortalidade_sim(
        self,
        uf: str | None = None,
        municipio: str | None = None,
        capitulo_cid10: str | None = None,
        ano: int | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        uf_norm = normalize_uf(uf)
        cid_norm = normalize_cid10_chapter(capitulo_cid10)
        extra = {"capitulo_cid10": cid_norm, "ano": ano}
        return await self._query_with_fallback(
            cache_key=f"sim:{uf_norm}:{municipio}:{cid_norm}:{ano}:{limite}",
            bq_table="sim_mortalidade_mensal",
            sistema="SIM",
            fonte="DATASUS / SIM (Camada Curada)",
            seed_rows=FALLBACK_SIM,
            count_fields=("total_obitos",),
            uf=uf_norm,
            municipio=municipio,
            extra_filters={k: v for k, v in extra.items() if v is not None},
            limite=limite,
        )

    async def consultar_vigilancia_epidemiologica(
        self,
        agravo: str = "dengue",
        uf: str | None = None,
        municipio: str | None = None,
        ano: int | None = None,
        limite: int = 25,
    ) -> dict[str, Any]:
        uf_norm = normalize_uf(uf)
        agravo_norm = normalize_agravo(agravo)
        extra = {"agravo": agravo_norm, "ano": ano}
        return await self._query_with_fallback(
            cache_key=f"vig:{agravo_norm}:{uf_norm}:{municipio}:{ano}:{limite}",
            bq_table="vigilancia_indicadores",
            sistema="SINAN / OpenDataSUS / PNI",
            fonte="Ministerio da Saude / OpenDataSUS",
            seed_rows=FALLBACK_VIGILANCIA,
            count_fields=("casos_notificados",),
            uf=uf_norm,
            municipio=municipio,
            extra_filters={k: v for k, v in extra.items() if v is not None},
            limite=limite,
        )

    async def comparar_regioes_saude(
        self,
        ufs: list[str] | None = None,
        municipio: str | None = None,
    ) -> dict[str, Any]:
        target_ufs = [normalize_uf(u) for u in (ufs or ["SP", "CE", "PE"])]
        comparativo: list[dict[str, Any]] = []
        origins: set[str] = set()
        suppressed_total = 0

        for uf_code in target_ufs:
            cnes = await self.consultar_rede_cnes(uf=uf_code, municipio=municipio, limite=5)
            sih = await self.consultar_internacoes_sih(uf=uf_code, municipio=municipio, limite=5)
            sim = await self.consultar_mortalidade_sim(uf=uf_code, municipio=municipio, limite=5)
            vac = await self.consultar_vigilancia_epidemiologica(
                agravo="vacinacao", uf=uf_code, municipio=municipio, limite=5
            )
            for block in (cnes, sih, sim, vac):
                origins.add(block["metadados_fonte"]["origem_leitura"])
                suppressed_total += block["metadados_fonte"]["celulas_suprimidas_lgpd"]

            comparativo.append(
                {
                    "uf": uf_code,
                    "cnes_registros": cnes["registros"],
                    "sih_registros": sih["registros"],
                    "sim_registros": sim["registros"],
                    "vacinacao_registros": vac["registros"],
                }
            )

        origem = "fallback_seed_ram" if "fallback_seed_ram" in origins else next(iter(origins), "bigquery_curated")
        return DatasusQueryResult(
            filtros_aplicados={"ufs": target_ufs, "municipio": municipio},
            total_registros=len(comparativo),
            registros=comparativo,
            metadados_fonte=SourceMetadata(
                fonte="DATASUS Consolidado (CNES + SIH + SIM + Vigilancia)",
                sistema="DATASUS Multi-Pilar",
                origem_leitura=origem,
                celulas_suprimidas_lgpd=suppressed_total,
            ),
        ).model_dump()

    async def buscar_datasets_opendatasus(
        self, termo_busca: str = "srag vacinacao cnes", limite: int = 10
    ) -> dict[str, Any]:
        try:
            items = await search_ckan_opendatasus(termo_busca=termo_busca, limite=limite)
            origem = "ckan_http_live"
            aviso = None
        except Exception as exc:  # noqa: BLE001
            logger.warning("ckan_opendatasus_fallback", extra={"error": str(exc)})
            term = termo_busca.lower()
            items = [
                pkg
                for pkg in FALLBACK_CKAN_PACKAGES
                if any(tok in (pkg["title"] + " " + pkg["id"]).lower() for tok in term.split())
            ] or FALLBACK_CKAN_PACKAGES[:limite]
            origem = "fallback_seed_ram"
            aviso = "Catalogo CKAN OpenDataSUS indisponivel; retornando catalogo de referencia."

        return DatasusQueryResult(
            filtros_aplicados={"termo_busca": termo_busca, "limite": limite},
            total_registros=len(items),
            registros=items,
            metadados_fonte=SourceMetadata(
                fonte="Portal OpenDataSUS (CKAN)",
                sistema="OpenDataSUS",
                origem_leitura=origem,
                aviso=aviso,
            ),
        ).model_dump()

    async def consultar_glossario_sus(self, topico: str | None = "geral") -> dict[str, Any]:
        content = get_glossary_content(topico)
        return {
            "filtros_aplicados": {"topico": topico or "geral"},
            "total_registros": len(content["itens"]),
            "registros": list(content["itens"].values()),
            "metadados_fonte": SourceMetadata(
                fonte="Glossario Metodologico SUS / DATASUS",
                sistema="Glossario SUS",
                origem_leitura="local_glossary",
            ).model_dump(),
        }


datasus_service = DatasusService()
