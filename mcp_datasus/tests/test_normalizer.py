"""Unit tests for UF/CID-10/agravo normalizers and LGPD small-cell suppression."""

import pytest

from src.domain.normalizer import (
    apply_small_cell_suppression,
    normalize_agravo,
    normalize_cid10_chapter,
    normalize_uf,
)


def test_normalize_uf_accepts_codes_and_names():
    assert normalize_uf("sp") == "SP"
    assert normalize_uf("São Paulo") == "SP"
    assert normalize_uf("Ceará") == "CE"
    assert normalize_uf("brasil") == "BR"
    assert normalize_uf(None) is None


def test_normalize_uf_rejects_unknown():
    with pytest.raises(ValueError):
        normalize_uf("Xablau")


def test_normalize_agravo_and_cid10():
    assert normalize_agravo("Dengue") == "dengue"
    assert normalize_agravo("PNI") == "vacinacao"
    assert normalize_agravo("SRAG") == "srag"
    assert normalize_cid10_chapter("i21") == "I"
    with pytest.raises(ValueError):
        normalize_agravo("desconhecido")


def test_small_cell_suppression_masks_counts_below_threshold():
    rows = [
        {"municipio": "Pequeno", "total_obitos": 3, "outra_col": 10},
        {"municipio": "Zero", "total_obitos": 0, "outra_col": 0},
        {"municipio": "Grande", "total_obitos": 120, "outra_col": 50},
    ]
    sanitized, suppressed = apply_small_cell_suppression(rows, ("total_obitos",), threshold=5)
    assert suppressed == 1
    assert sanitized[0]["total_obitos"] == "<5"
    assert sanitized[0]["suprimido_lgpd"] is True
    assert sanitized[1]["total_obitos"] == 0
    assert "suprimido_lgpd" not in sanitized[1]
    assert sanitized[2]["total_obitos"] == 120
