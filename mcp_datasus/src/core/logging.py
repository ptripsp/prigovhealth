"""Structured JSON logging with PII scrubbing (including CPF and CNS) and Cloud Trace correlation."""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from typing import Any

from opentelemetry import trace

_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF_REDACTED]"),
    # Cartao Nacional de Saude (CNS): 15-digit Brazilian public health card
    (re.compile(r"\b[12789]\d{2}\s?\d{4}\s?\d{4}\s?\d{4}\b"), "[CNS_REDACTED]"),
    (re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"), "[CNPJ_REDACTED]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL_REDACTED]"),
    (re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b"), "[PHONE_REDACTED]"),
]


def scrub_pii(value: Any) -> Any:
    """Recursively scrubs Brazilian PII/PHI identifiers (CPF, CNS, CNPJ, email, phone)."""
    if isinstance(value, str):
        text = value
        for pattern, replacement in _PII_PATTERNS:
            text = pattern.sub(replacement, text)
        return text
    if isinstance(value, dict):
        return {k: scrub_pii(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub_pii(v) for v in value]
    return value


class PiiRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = scrub_pii(record.msg)
        if record.args:
            record.args = tuple(scrub_pii(a) for a in record.args) if isinstance(record.args, tuple) else scrub_pii(record.args)
        for key, val in list(record.__dict__.items()):
            if key not in logging.LogRecord("", 0, "", 0, "", (), None).__dict__:
                setattr(record, key, scrub_pii(val))
        return True


class CloudJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "sourceLocation": {
                "file": record.pathname,
                "line": record.lineno,
                "function": record.funcName,
            },
        }
        span = trace.get_current_span()
        ctx = span.get_span_context() if span else None
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        if ctx and ctx.is_valid:
            trace_hex = format(ctx.trace_id, "032x")
            payload["logging.googleapis.com/spanId"] = format(ctx.span_id, "016x")
            payload["logging.googleapis.com/trace"] = (
                f"projects/{project}/traces/{trace_hex}" if project else trace_hex
            )
        standard = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__)
        for key, val in record.__dict__.items():
            if key not in standard and key not in ("message", "asctime"):
                payload[key] = val
        return json.dumps(payload, default=str, ensure_ascii=False)


def setup_logging(level: str = "INFO", *, use_stderr: bool = False) -> None:
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stderr if use_stderr else sys.stdout)
    handler.setFormatter(CloudJsonFormatter())
    handler.addFilter(PiiRedactionFilter())
    root.addHandler(handler)
