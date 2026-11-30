"""Cloud Logging JSON formatter with PII/CNS redaction and Cloud Trace correlation."""

from __future__ import annotations

import json
import logging
import os
import sys
from typing import Any

from opentelemetry import trace

from ..config import get_settings
from ..pii import redact_obj


class _PiiScrubFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_obj(record.msg)
        standard = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__)
        for key, val in list(record.__dict__.items()):
            if key not in standard:
                setattr(record, key, redact_obj(val))
        return True


class _CloudJsonFormatter(logging.Formatter):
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


def configure_logging() -> None:
    root = logging.getLogger("datasus_advisor")
    if root.handlers:
        return
    level = getattr(logging, get_settings().log_level.upper(), logging.INFO)
    root.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_CloudJsonFormatter())
    handler.addFilter(_PiiScrubFilter())
    root.addHandler(handler)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
