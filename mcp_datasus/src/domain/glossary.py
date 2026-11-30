"""Official SUS / DATASUS glossary and methodology reference."""

from __future__ import annotations

from typing import Any

GLOSSARY: dict[str, dict[str, Any]] = {
    "cnes": {
        "sigla": "CNES",
        "nome": "Cadastro Nacional de Estabelecimentos de Saude",
        "descricao": (
            "Base oficial do Ministerio da Saude que registra todos os estabelecimentos de saude "
            "publicos e privados do Brasil, incluindo capacidade instalada de leitos SUS e nao-SUS, "
            "equipamentos de alta complexidade e profissionais vinculados."
        ),
        "periodicidade": "Mensal",
        "fonte": "DATASUS / DEMAS (apidadosabertos.saude.gov.br)",
    },
    "sih": {
        "sigla": "SIH/SUS",
        "nome": "Sistema de Informacoes Hospitalares do SUS",
        "descricao": (
            "Registra todas as internacoes financiadas pelo SUS por meio da AIH (Autorizacao de "
            "Internacao Hospitalar), incluindo diagnostico principal (CID-10), tempo de permanencia, "
            "valor pago e desfecho (alta ou obito hospitalar)."
        ),
        "periodicidade": "Mensal",
        "fonte": "DATASUS / SIH-SUS",
    },
    "sia": {
        "sigla": "SIA/SUS",
        "nome": "Sistema de Informacoes Ambulatoriais do SUS",
        "descricao": (
            "Consolida a producao ambulatorial (consultas, exames, terapias e procedimentos de media "
            "e alta complexidade) codificados na tabela SIGTAP."
        ),
        "periodicidade": "Mensal",
        "fonte": "DATASUS / SIA-SUS",
    },
    "sim": {
        "sigla": "SIM",
        "nome": "Sistema de Informacoes sobre Mortalidade",
        "descricao": (
            "Coleta dados das Declaracoes de Obito (DO) em todo o territorio nacional, permitindo "
            "analises agregadas por causa basica (CID-10), faixa etaria, sexo e municipio de residencia."
        ),
        "periodicidade": "Consolidacao anual com preliminares mensais",
        "fonte": "SVSA / Ministerio da Saude",
    },
    "vigilancia": {
        "sigla": "SINAN / OpenDataSUS / PNI",
        "nome": "Vigilancia Epidemiologica e Imunizacao",
        "descricao": (
            "Integra notificacoes de agravos de notificacao compulsoria (como dengue e SRAG) e "
            "cobertura vacinal do Programa Nacional de Imunizacoes (PNI) publicados no OpenDataSUS."
        ),
        "periodicidade": "Semanal / Mensal",
        "fonte": "OpenDataSUS (opendatasus.saude.gov.br)",
    },
    "cid10": {
        "sigla": "CID-10",
        "nome": "Classificacao Estatistica Internacional de Doencas (10a Revisao)",
        "descricao": (
            "Padrao internacional adotado pelo SUS para codificar diagnosticos de internacao (SIH) "
            "e causas basicas de obito (SIM). Exemplos: Capitulo I (circulatorio), J (respiratorio), C (neoplasias)."
        ),
        "periodicidade": "Padrao OMS / MS",
        "fonte": "OMS / DATASUS",
    },
    "lgpd_supressao": {
        "sigla": "Supressao n < 5",
        "nome": "Regra de Protecao contra Reidentificacao Indireta (LGPD)",
        "descricao": (
            "Celulas estatisticas agregadas com contagem entre 1 e 4 registros em recortes finos "
            "(municipio pequeno, CID-10 raro, faixa etaria) sao suprimidas como '<5' para preservar "
            "a privacidade conforme a LGPD (Art. 5o II e Art. 11)."
        ),
        "periodicidade": "Regra continua",
        "fonte": "Politica de Privacidade do Servidor MCP DATASUS",
    },
}


def get_glossary_content(topico: str | None = "geral") -> dict[str, Any]:
    key = (topico or "geral").strip().lower()
    if key in ("geral", "all", "todos"):
        return {"topico": "geral", "itens": GLOSSARY}
    if key in GLOSSARY:
        return {"topico": key, "itens": {key: GLOSSARY[key]}}
    matches = {
        k: v
        for k, v in GLOSSARY.items()
        if key in k or key in v["nome"].lower() or key in v["descricao"].lower()
    }
    return {"topico": key, "itens": matches or GLOSSARY}
