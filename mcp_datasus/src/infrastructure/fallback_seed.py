"""Validated static snapshot used only when BigQuery and upstream Ministry of Health APIs are unreachable.

Every response served from here is tagged with ``origem_leitura = "fallback_seed_ram"``
so the agent discloses the fallback origin transparently.
"""

from __future__ import annotations

from typing import Any

FALLBACK_CNES: list[dict[str, Any]] = [
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 182,
        "leitos_existentes": 34820,
        "leitos_sus": 21450,
        "leitos_uti_sus": 2910,
        "competencia": "2026-06",
    },
    {
        "uf": "SP",
        "municipio": "Campinas",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 24,
        "leitos_existentes": 3180,
        "leitos_sus": 1920,
        "leitos_uti_sus": 265,
        "competencia": "2026-06",
    },
    {
        "uf": "CE",
        "municipio": "Fortaleza",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 41,
        "leitos_existentes": 7450,
        "leitos_sus": 5320,
        "leitos_uti_sus": 710,
        "competencia": "2026-06",
    },
    {
        "uf": "PE",
        "municipio": "Recife",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 38,
        "leitos_existentes": 6980,
        "leitos_sus": 4890,
        "leitos_uti_sus": 640,
        "competencia": "2026-06",
    },
    {
        "uf": "RJ",
        "municipio": "Rio de Janeiro",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 96,
        "leitos_existentes": 17240,
        "leitos_sus": 11380,
        "leitos_uti_sus": 1520,
        "competencia": "2026-06",
    },
    {
        "uf": "MG",
        "municipio": "Belo Horizonte",
        "tipo_unidade": "HOSPITAL GERAL",
        "total_estabelecimentos": 52,
        "leitos_existentes": 8640,
        "leitos_sus": 5910,
        "leitos_uti_sus": 820,
        "competencia": "2026-06",
    },
]

FALLBACK_SIH: list[dict[str, Any]] = [
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "capitulo_cid10": "I",
        "descricao_cid10": "Doencas do aparelho circulatorio",
        "total_internacoes": 14820,
        "obitos_hospitalares": 1120,
        "media_permanencia_dias": 6.4,
        "valor_medio_aih_brl": 2840.5,
        "competencia": "2026-06",
    },
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "capitulo_cid10": "J",
        "descricao_cid10": "Doencas do aparelho respiratorio",
        "total_internacoes": 12450,
        "obitos_hospitalares": 890,
        "media_permanencia_dias": 5.8,
        "valor_medio_aih_brl": 1950.2,
        "competencia": "2026-06",
    },
    {
        "uf": "CE",
        "municipio": "Fortaleza",
        "capitulo_cid10": "I",
        "descricao_cid10": "Doencas do aparelho circulatorio",
        "total_internacoes": 3910,
        "obitos_hospitalares": 295,
        "media_permanencia_dias": 6.1,
        "valor_medio_aih_brl": 2410.0,
        "competencia": "2026-06",
    },
    {
        "uf": "PE",
        "municipio": "Recife",
        "capitulo_cid10": "J",
        "descricao_cid10": "Doencas do aparelho respiratorio",
        "total_internacoes": 3640,
        "obitos_hospitalares": 268,
        "media_permanencia_dias": 5.6,
        "valor_medio_aih_brl": 1820.4,
        "competencia": "2026-06",
    },
]

FALLBACK_SIA: list[dict[str, Any]] = [
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "grupo_procedimento": "02",
        "descricao_grupo": "Procedimentos com finalidade diagnostica",
        "quantidade_aprovada": 4820150,
        "valor_aprovado_brl": 68420500.0,
        "competencia": "2026-06",
    },
    {
        "uf": "CE",
        "municipio": "Fortaleza",
        "grupo_procedimento": "03",
        "descricao_grupo": "Procedimentos clinicos",
        "quantidade_aprovada": 1540200,
        "valor_aprovado_brl": 24180300.0,
        "competencia": "2026-06",
    },
    {
        "uf": "PE",
        "municipio": "Recife",
        "grupo_procedimento": "03",
        "descricao_grupo": "Procedimentos clinicos",
        "quantidade_aprovada": 1412800,
        "valor_aprovado_brl": 22015900.0,
        "competencia": "2026-06",
    },
]

FALLBACK_SIM: list[dict[str, Any]] = [
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "capitulo_cid10": "I",
        "descricao_cid10": "Doencas do aparelho circulatorio",
        "sexo": "TODOS",
        "total_obitos": 22410,
        "ano": 2025,
    },
    {
        "uf": "CE",
        "municipio": "Fortaleza",
        "capitulo_cid10": "I",
        "descricao_cid10": "Doencas do aparelho circulatorio",
        "sexo": "TODOS",
        "total_obitos": 4820,
        "ano": 2025,
    },
    {
        "uf": "PE",
        "municipio": "Recife",
        "capitulo_cid10": "C",
        "descricao_cid10": "Neoplasias (tumores)",
        "sexo": "TODOS",
        "total_obitos": 3510,
        "ano": 2025,
    },
]

FALLBACK_VIGILANCIA: list[dict[str, Any]] = [
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "agravo": "dengue",
        "casos_notificados": 84210,
        "cobertura_vacinal_pct": None,
        "ano": 2026,
    },
    {
        "uf": "SP",
        "municipio": "Sao Paulo",
        "agravo": "vacinacao",
        "casos_notificados": None,
        "cobertura_vacinal_pct": 86.4,
        "ano": 2026,
    },
    {
        "uf": "CE",
        "municipio": "Fortaleza",
        "agravo": "vacinacao",
        "casos_notificados": None,
        "cobertura_vacinal_pct": 89.1,
        "ano": 2026,
    },
    {
        "uf": "PE",
        "municipio": "Recife",
        "agravo": "vacinacao",
        "casos_notificados": None,
        "cobertura_vacinal_pct": 84.7,
        "ano": 2026,
    },
    {
        "uf": "MG",
        "municipio": "Belo Horizonte",
        "agravo": "srag",
        "casos_notificados": 4120,
        "cobertura_vacinal_pct": None,
        "ano": 2026,
    },
]

FALLBACK_CKAN_PACKAGES: list[dict[str, Any]] = [
    {
        "id": "bd-srag-2021-a-2026",
        "title": "SRAG - Banco de Dados de Sindrome Respiratoria Aguda Grave",
        "organization": "OpenDataSUS / SVSA",
        "url": "https://opendatasus.saude.gov.br/dataset/srag-2021-a-2024",
        "formats": ["CSV", "PARQUET"],
    },
    {
        "id": "cnes-estabelecimentos",
        "title": "CNES - Cadastro Nacional de Estabelecimentos de Saude",
        "organization": "DEMAS / Ministerio da Saude",
        "url": "https://apidadosabertos.saude.gov.br/cnes/estabelecimentos",
        "formats": ["JSON", "CSV"],
    },
    {
        "id": "sim-mortalidade",
        "title": "SIM - Sistema de Informacao sobre Mortalidade",
        "organization": "OpenDataSUS / SVSA",
        "url": "https://opendatasus.saude.gov.br/dataset/sim",
        "formats": ["CSV"],
    },
    {
        "id": "pni-vacinacao",
        "title": "PNI - Campanha Nacional de Vacinacao (Doses Aplicadas)",
        "organization": "OpenDataSUS / DPNI",
        "url": "https://opendatasus.saude.gov.br/dataset/covid-19-vacinacao",
        "formats": ["CSV"],
    },
]
