"""PII / PHI redaction (Cloud DLP with regex fallback), including CNS (Cartao Nacional de Saude)."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from .config import get_settings

_REGEX_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF_REDACTED]"),
    # Cartao Nacional de Saude (CNS): 15-digit Brazilian SUS card starting with 1, 2, 7, 8, or 9
    (re.compile(r"\b[12789]\d{2}\s?\d{4}\s?\d{4}\s?\d{4}\b"), "[CNS_REDACTED]"),
    (re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"), "[CNPJ_REDACTED]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL_REDACTED]"),
    (re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b"), "[PHONE_REDACTED]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[CARD_REDACTED]"),
]


def redact_text_regex(text: str) -> str:
    """Fast local regex redaction for Brazilian PII and health card numbers (CNS)."""
    result = text
    for pattern, replacement in _REGEX_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


@lru_cache(maxsize=1)
def _dlp_client():  # pragma: no cover - requires GCP
    from google.cloud import dlp_v2

    return dlp_v2.DlpServiceClient()


def redact_text_dlp(text: str) -> str:  # pragma: no cover - requires GCP
    """Redacts PII via Cloud DLP (CPF, CNPJ, email, phone, card, names) + local CNS regex."""
    settings = get_settings()
    if not text or not settings.project_id:
        return redact_text_regex(text)
    # Apply deterministic CNS regex first since DLP built-in infoTypes do not cover Brazilian CNS.
    pre_scrubbed = _REGEX_PATTERNS[1][0].sub("[CNS_REDACTED]", text)
    try:
        from google.cloud import dlp_v2

        client = _dlp_client()
        parent = f"projects/{settings.project_id}/locations/global"
        inspect_config = {
            "info_types": [
                {"name": "BRAZIL_CPF_NUMBER"},
                {"name": "EMAIL_ADDRESS"},
                {"name": "PHONE_NUMBER"},
                {"name": "CREDIT_CARD_NUMBER"},
                {"name": "PERSON_NAME"},
            ]
        }
        deidentify_config = {
            "info_type_transformations": {
                "transformations": [
                    {"primitive_transformation": {"replace_with_info_type_config": {}}}
                ]
            }
        }
        response = client.deidentify_content(
            request=dlp_v2.DeidentifyContentRequest(
                parent=parent,
                inspect_config=inspect_config,
                deidentify_config=deidentify_config,
                item={"value": pre_scrubbed},
            )
        )
        return redact_text_regex(response.item.value)
    except Exception:  # noqa: BLE001
        return redact_text_regex(pre_scrubbed)


def redact_text(text: str) -> str:
    if not text:
        return text
    if get_settings().pii_redaction_mode == "dlp":
        return redact_text_dlp(text)
    return redact_text_regex(text)


def redact_obj(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {k: redact_obj(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_obj(v) for v in value]
    return value
