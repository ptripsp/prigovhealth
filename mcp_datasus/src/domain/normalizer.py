"""Canonical normalizers (UF, CID-10, agravos) and LGPD small-cell suppression (n < 5)."""

from __future__ import annotations

import unicodedata
from typing import Any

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

VALID_AGRAVOS: dict[str, str] = {
    "dengue": "dengue",
    "arboviroses": "dengue",
    "srag": "srag",
    "sindrome respiratoria": "srag",
    "covid": "srag",
    "vacinacao": "vacinacao",
    "imunizacao": "vacinacao",
    "pni": "vacinacao",
}

CID10_CHAPTERS: dict[str, str] = {
    "A": "Doencas infecciosas e parasitarias",
    "B": "Doencas infecciosas e parasitarias",
    "C": "Neoplasias (tumores)",
    "I": "Doencas do aparelho circulatorio",
    "J": "Doencas do aparelho respiratorio",
    "K": "Doencas do aparelho digestivo",
    "O": "Gravidez, parto e puerperio",
    "V": "Causas externas de morbidade e mortalidade",
}


def _strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    ).strip().lower()


def normalize_uf(uf: str | None) -> str | None:
    if not uf:
        return None
    cleaned = _strip_accents(uf)
    upper = cleaned.upper()
    if upper in VALID_UFS:
        return upper
    if cleaned in _UF_ALIASES:
        return _UF_ALIASES[cleaned]
    raise ValueError(
        f"UF invalida '{uf}'. Use a sigla de 2 letras (ex: SP, RJ, CE, MG) ou 'BR'."
    )


def normalize_agravo(agravo: str | None) -> str:
    if not agravo:
        return "dengue"
    cleaned = _strip_accents(agravo)
    for alias, canonical in VALID_AGRAVOS.items():
        if alias in cleaned:
            return canonical
    raise ValueError(
        f"Agravo invalido '{agravo}'. Valores suportados: 'dengue', 'srag', 'vacinacao'."
    )


def normalize_cid10_chapter(cid: str | None) -> str | None:
    if not cid:
        return None
    letter = cid.strip().upper()[0]
    if not letter.isalpha():
        raise ValueError(f"Capitulo CID-10 invalido '{cid}'. Informe a letra/codigo (ex: I, J, C, A).")
    return letter


def apply_small_cell_suppression(
    rows: list[dict[str, Any]],
    count_fields: tuple[str, ...],
    threshold: int = 5,
) -> tuple[list[dict[str, Any]], int]:
    """Suppresses aggregate counts 0 < n < threshold to prevent indirect re-identification (LGPD).

    Returns a tuple of (sanitized_rows, suppressed_cell_count).
    """
    suppressed_total = 0
    sanitized: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        row_suppressed = False
        for field in count_fields:
            val = item.get(field)
            if isinstance(val, (int, float)) and 0 < val < threshold:
                item[field] = f"<{threshold}"
                row_suppressed = True
                suppressed_total += 1
        if row_suppressed:
            item["suprimido_lgpd"] = True
        sanitized.append(item)
    return sanitized, suppressed_total
