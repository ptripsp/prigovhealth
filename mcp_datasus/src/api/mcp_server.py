"""MCPServer (StreamableHTTP /mcp) exposing governed DATASUS public health tools."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from src.application.datasus_service import datasus_service
from src.core.observability import ObservabilityMiddleware
from src.domain.glossary import get_glossary_content
from src.infrastructure.fallback_seed import FALLBACK_CKAN_PACKAGES

mcp = MCPServer(
    name="mcp-datasus",
    instructions=(
        "Servidor MCP especialista em dados publicos de saude do DATASUS / Ministerio da Saude: "
        "Rede Assistencial (CNES), Internacoes Hospitalares (SIH/SUS), Producao Ambulatorial (SIA/SUS), "
        "Mortalidade agregada (SIM), Vigilancia Epidemiologica / Vacinacao (SINAN / OpenDataSUS / PNI) "
        "e Glossario Metodologico do SUS. Todos os retornos agregados aplicam supressao LGPD (n < 5)."
    ),
    middleware=[ObservabilityMiddleware()],
)


@mcp.tool(
    name="consultar_rede_cnes",
    description=(
        "Consulta a capacidade instalada da rede assistencial no CNES (Cadastro Nacional de "
        "Estabelecimentos de Saude): total de estabelecimentos, leitos existentes, leitos SUS e "
        "leitos de UTI SUS, filtraveis por UF (ex: SP, CE, RJ, BR), municipio, tipo de unidade e competencia (YYYY-MM)."
    ),
)
async def consultar_rede_cnes(
    uf: str | None = None,
    municipio: str | None = None,
    tipo_unidade: str | None = None,
    competencia: str | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    return await datasus_service.consultar_rede_cnes(
        uf=uf,
        municipio=municipio,
        tipo_unidade=tipo_unidade,
        competencia=competencia,
        limite=limite,
    )


@mcp.tool(
    name="consultar_internacoes_sih",
    description=(
        "Consulta internacoes hospitalares financiadas pelo SUS (SIH/AIH): volume de internacoes, "
        "obitos hospitalares (com supressao LGPD n < 5), tempo medio de permanencia e valor medio "
        "da AIH em BRL, filtraveis por UF, municipio, capitulo CID-10 (ex: I, J, C) e competencia."
    ),
)
async def consultar_internacoes_sih(
    uf: str | None = None,
    municipio: str | None = None,
    capitulo_cid10: str | None = None,
    competencia: str | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    return await datasus_service.consultar_internacoes_sih(
        uf=uf,
        municipio=municipio,
        capitulo_cid10=capitulo_cid10,
        competencia=competencia,
        limite=limite,
    )


@mcp.tool(
    name="consultar_producao_ambulatorial_sia",
    description=(
        "Consulta a producao ambulatorial do SUS (SIA/SUS): quantidade aprovada e valor aprovado "
        "em BRL por grupo de procedimento SIGTAP, UF, municipio e competencia (YYYY-MM)."
    ),
)
async def consultar_producao_ambulatorial_sia(
    uf: str | None = None,
    municipio: str | None = None,
    grupo_procedimento: str | None = None,
    competencia: str | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    return await datasus_service.consultar_producao_ambulatorial_sia(
        uf=uf,
        municipio=municipio,
        grupo_procedimento=grupo_procedimento,
        competencia=competencia,
        limite=limite,
    )


@mcp.tool(
    name="consultar_mortalidade_sim",
    description=(
        "Consulta estatisticas agregadas de mortalidade do SIM por UF, municipio, capitulo CID-10 "
        "e ano. Celulas com 1 a 4 obitos sao automaticamente suprimidas ('<5') por protecao LGPD."
    ),
)
async def consultar_mortalidade_sim(
    uf: str | None = None,
    municipio: str | None = None,
    capitulo_cid10: str | None = None,
    ano: int | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    return await datasus_service.consultar_mortalidade_sim(
        uf=uf,
        municipio=municipio,
        capitulo_cid10=capitulo_cid10,
        ano=ano,
        limite=limite,
    )


@mcp.tool(
    name="consultar_vigilancia_epidemiologica",
    description=(
        "Consulta indicadores agregados de vigilancia epidemiologica e imunizacao (OpenDataSUS / SINAN / PNI): "
        "agravos suportados 'dengue', 'srag' e 'vacinacao', filtraveis por UF, municipio e ano."
    ),
)
async def consultar_vigilancia_epidemiologica(
    agravo: str = "dengue",
    uf: str | None = None,
    municipio: str | None = None,
    ano: int | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    return await datasus_service.consultar_vigilancia_epidemiologica(
        agravo=agravo,
        uf=uf,
        municipio=municipio,
        ano=ano,
        limite=limite,
    )


@mcp.tool(
    name="comparar_regioes_saude",
    description=(
        "Compara duas ou mais UFs lado a lado cruzando automaticamente os 4 pilares do DATASUS "
        "(CNES leitos SUS, SIH internacoes, SIM mortalidade e PNI vacinacao)."
    ),
)
async def comparar_regioes_saude(
    ufs: list[str] | None = None,
    municipio: str | None = None,
) -> dict[str, Any]:
    return await datasus_service.comparar_regioes_saude(ufs=ufs, municipio=municipio)


@mcp.tool(
    name="buscar_datasets_opendatasus",
    description=(
        "Busca conjuntos de dados abertos, organizacoes responsaveis e URLs oficiais no catalogo "
        "CKAN do Portal OpenDataSUS (opendatasus.saude.gov.br)."
    ),
)
async def buscar_datasets_opendatasus(
    termo_busca: str = "srag vacinacao cnes",
    limite: int = 10,
) -> dict[str, Any]:
    return await datasus_service.buscar_datasets_opendatasus(
        termo_busca=termo_busca,
        limite=limite,
    )


@mcp.tool(
    name="consultar_glossario_sus",
    description=(
        "Consulta definicoes oficiais e metodologia dos sistemas e siglas do SUS/DATASUS: "
        "CNES, SIH, SIA, SIM, SINAN, PNI, CID-10 e regra de supressao LGPD (n < 5). "
        "Topicos aceitos: 'geral', 'cnes', 'sih', 'sia', 'sim', 'vigilancia', 'cid10', 'lgpd_supressao'."
    ),
)
async def consultar_glossario_sus(topico: str | None = "geral") -> dict[str, Any]:
    return await datasus_service.consultar_glossario_sus(topico=topico)


@mcp.resource(
    "datasus://glossario/sus",
    name="Glossario Metodologico SUS / DATASUS",
    description="Dicionario de sistemas, siglas e regras de privacidade do DATASUS.",
    mime_type="application/json",
)
def resource_glossario_sus() -> str:
    return json.dumps(get_glossary_content("geral"), ensure_ascii=False, indent=2)


@mcp.resource(
    "datasus://catalogo/opendatasus",
    name="Catalogo de Datasets Abertos OpenDataSUS",
    description="URLs oficiais dos principais conjuntos de dados abertos de saude publica.",
    mime_type="application/json",
)
def resource_catalogo_opendatasus() -> str:
    return json.dumps(FALLBACK_CKAN_PACKAGES, ensure_ascii=False, indent=2)
