"""Pydantic schemas for every MCP tool (args + output), local tools, and the critic verdict."""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

VALID_UFS: set[str] = {
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT",
    "PA", "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO", "BR",
}

_UF_ALIASES: dict[str, str] = {
    "acre": "AC", "alagoas": "AL", "amazonas": "AM", "amapa": "AP", "bahia": "BA",
    "ceara": "CE", "distrito federal": "DF", "espirito santo": "ES", "goias": "GO",
    "maranhao": "MA", "minas gerais": "MG", "mato grosso do sul": "MS", "mato grosso": "MT",
    "para": "PA", "paraiba": "PB", "pernambuco": "PE", "piaui": "PI", "parana": "PR",
    "rio de janeiro": "RJ", "rio grande do norte": "RN", "rondonia": "RO", "roraima": "RR",
    "rio grande do sul": "RS", "santa catarina": "SC", "sergipe": "SE", "sao paulo": "SP",
    "tocantins": "TO", "brasil": "BR", "nacional": "BR",
}

_COMPETENCIA_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _canon_uf(v: str | None) -> str | None:
    if v is None:
        return None
    stripped = "".join(
        ch for ch in unicodedata.normalize("NFKD", v) if not unicodedata.combining(ch)
    ).strip()
    upper = stripped.upper()
    if upper in VALID_UFS:
        return upper
    if stripped.lower() in _UF_ALIASES:
        return _UF_ALIASES[stripped.lower()]
    raise ValueError(
        f"UF invalida '{v}'. Use a sigla de 2 letras (ex: SP, RJ, CE, MG) ou 'BR'."
    )


def _canon_competencia(v: str | None) -> str | None:
    if v is None:
        return None
    if not _COMPETENCIA_RE.match(v.strip()):
        raise ValueError(f"Competencia invalida '{v}'. Use o formato YYYY-MM (ex: 2026-06).")
    year = int(v[:4])
    if year < 2000 or year > 2030:
        raise ValueError(f"Ano fora da faixa valida (2000-2030): '{v}'.")
    return v.strip()


class _StrictArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConsultarRedeCnesArgs(_StrictArgs):
    uf: str | None = None
    municipio: str | None = None
    tipo_unidade: str | None = None
    competencia: str | None = None
    limite: int = Field(default=25, ge=1, le=100)

    @field_validator("uf")
    @classmethod
    def _val_uf(cls, v: str | None) -> str | None:
        return _canon_uf(v)

    @field_validator("competencia")
    @classmethod
    def _val_comp(cls, v: str | None) -> str | None:
        return _canon_competencia(v)


class ConsultarInternacoesSihArgs(_StrictArgs):
    uf: str | None = None
    municipio: str | None = None
    capitulo_cid10: str | None = None
    competencia: str | None = None
    limite: int = Field(default=25, ge=1, le=100)

    @field_validator("uf")
    @classmethod
    def _val_uf(cls, v: str | None) -> str | None:
        return _canon_uf(v)

    @field_validator("competencia")
    @classmethod
    def _val_comp(cls, v: str | None) -> str | None:
        return _canon_competencia(v)


class ConsultarProducaoSiaArgs(_StrictArgs):
    uf: str | None = None
    municipio: str | None = None
    grupo_procedimento: str | None = None
    competencia: str | None = None
    limite: int = Field(default=25, ge=1, le=100)

    @field_validator("uf")
    @classmethod
    def _val_uf(cls, v: str | None) -> str | None:
        return _canon_uf(v)

    @field_validator("competencia")
    @classmethod
    def _val_comp(cls, v: str | None) -> str | None:
        return _canon_competencia(v)


class ConsultarMortalidadeSimArgs(_StrictArgs):
    uf: str | None = None
    municipio: str | None = None
    capitulo_cid10: str | None = None
    ano: int | None = Field(default=None, ge=2000, le=2030)
    limite: int = Field(default=25, ge=1, le=100)

    @field_validator("uf")
    @classmethod
    def _val_uf(cls, v: str | None) -> str | None:
        return _canon_uf(v)


class ConsultarVigilanciaArgs(_StrictArgs):
    agravo: Literal["dengue", "srag", "vacinacao"] = "dengue"
    uf: str | None = None
    municipio: str | None = None
    ano: int | None = Field(default=None, ge=2000, le=2030)
    limite: int = Field(default=25, ge=1, le=100)

    @field_validator("uf")
    @classmethod
    def _val_uf(cls, v: str | None) -> str | None:
        return _canon_uf(v)


class CompararRegioesArgs(_StrictArgs):
    ufs: list[str] | None = None
    municipio: str | None = None

    @field_validator("ufs")
    @classmethod
    def _val_ufs(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return [_canon_uf(u) or "BR" for u in v]


class BuscarDatasetsArgs(_StrictArgs):
    termo_busca: str = "srag vacinacao cnes"
    limite: int = Field(default=10, ge=1, le=25)


class ConsultarGlossarioArgs(_StrictArgs):
    topico: str | None = "geral"


MCP_ARG_SCHEMAS: dict[str, type[BaseModel]] = {
    "consultar_rede_cnes": ConsultarRedeCnesArgs,
    "consultar_internacoes_sih": ConsultarInternacoesSihArgs,
    "consultar_producao_ambulatorial_sia": ConsultarProducaoSiaArgs,
    "consultar_mortalidade_sim": ConsultarMortalidadeSimArgs,
    "consultar_vigilancia_epidemiologica": ConsultarVigilanciaArgs,
    "comparar_regioes_saude": CompararRegioesArgs,
    "buscar_datasets_opendatasus": BuscarDatasetsArgs,
    "consultar_glossario_sus": ConsultarGlossarioArgs,
}


class McpStructuredPayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    filtros_aplicados: dict[str, Any] = Field(default_factory=dict)
    total_registros: int | None = None
    registros: list[dict[str, Any]] | None = None
    metadados_fonte: dict[str, Any] | None = None


class McpToolOutput(BaseModel):
    model_config = ConfigDict(extra="allow")

    isError: bool = False
    structuredContent: McpStructuredPayload | None = None


class RankingResult(BaseModel):
    status: Literal["success", "error"]
    pesos_normalizados: dict[str, float] = Field(default_factory=dict)
    ranking: list[dict[str, Any]] = Field(default_factory=list)
    error_message: str | None = None
    recovery_hint: str | None = None


class ExportReportResult(BaseModel):
    status: Literal["success", "error"]
    gcs_uri: str | None = None
    bytes_written: int | None = None
    error_message: str | None = None
    recovery_hint: str | None = None


class SupportedFiltersResult(BaseModel):
    ufs: list[str]
    agravos: list[str]
    sistemas: list[str]
    capitulos_cid10_exemplos: dict[str, str]
    formato_competencia: str


class CriticVerdict(BaseModel):
    """Structured LLM-as-judge verdict produced by ``quality_critic``."""

    approved: bool = Field(description="True only if every number matches tool outputs and no clinical advice is given.")
    groundedness_score: int = Field(ge=1, le=5, description="1 (hallucinated) to 5 (fully grounded).")
    issues: list[str] = Field(default_factory=list, description="Exact discrepancies or policy violations found.")
    required_fixes: list[str] = Field(default_factory=list, description="Concrete edits for report_publisher.")


TOOL_JSON_SCHEMAS: dict[str, dict[str, Any]] = {
    name: {
        "input": schema.model_json_schema(),
        "output": McpToolOutput.model_json_schema(),
    }
    for name, schema in MCP_ARG_SCHEMAS.items()
}
TOOL_JSON_SCHEMAS.update(
    {
        "calculate_weighted_health_ranking": {"output": RankingResult.model_json_schema()},
        "export_report_to_gcs": {"output": ExportReportResult.model_json_schema()},
        "list_supported_datasus_filters": {"output": SupportedFiltersResult.model_json_schema()},
    }
)
