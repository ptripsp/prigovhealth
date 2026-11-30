"""Offline tests for DatasusService fallback, glossary, and cross-pillar comparison."""

import pytest

from src.application.datasus_service import DatasusService
from src.core.logging import scrub_pii


@pytest.mark.asyncio
async def test_cnes_fallback_seed_reports_origin():
    svc = DatasusService()
    res = await svc.consultar_rede_cnes(uf="SP", municipio="Campinas")
    assert res["total_registros"] == 1
    assert res["registros"][0]["leitos_uti_sus"] == 265
    assert res["metadados_fonte"]["origem_leitura"] == "fallback_seed_ram"


@pytest.mark.asyncio
async def test_comparar_regioes_saude_crosses_pillars():
    svc = DatasusService()
    res = await svc.comparar_regioes_saude(ufs=["CE", "PE"])
    assert res["total_registros"] == 2
    assert {r["uf"] for r in res["registros"]} == {"CE", "PE"}


@pytest.mark.asyncio
async def test_glossario_returns_lgpd_rule():
    svc = DatasusService()
    res = await svc.consultar_glossario_sus(topico="lgpd_supressao")
    assert res["total_registros"] == 1
    assert res["registros"][0]["sigla"] == "Supressao n < 5"


def test_pii_scrubber_redacts_cpf_and_cns():
    raw = "Paciente CPF 123.456.789-01 e CNS 700012345678901 email teste@exemplo.gov.br"
    cleaned = scrub_pii(raw)
    assert "123.456.789-01" not in cleaned
    assert "700012345678901" not in cleaned
    assert "teste@exemplo.gov.br" not in cleaned
    assert "[CPF_REDACTED]" in cleaned
    assert "[CNS_REDACTED]" in cleaned
    assert "[EMAIL_REDACTED]" in cleaned
