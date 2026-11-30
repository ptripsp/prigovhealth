"""Structured exception handlers for the FastAPI wrapper."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class DatasusQueryError(Exception):
    """Raised when a DATASUS upstream source fails."""


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DatasusQueryError)
    async def _handle_datasus_error(_request: Request, exc: DatasusQueryError) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"status": "error", "error_type": "DatasusQueryError", "detail": str(exc)},
        )
