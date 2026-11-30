"""Tool guard plugin: Pydantic validation, argument normalization, and guided error recovery."""

from __future__ import annotations

from typing import Any

from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext
from pydantic import ValidationError

from ..observability.logging import get_logger
from ..schemas import MCP_ARG_SCHEMAS, McpToolOutput

logger = get_logger(__name__)


def _validation_hint(tool_name: str, exc: ValidationError) -> dict[str, Any]:
    problems = [
        f"{'.'.join(str(p) for p in err['loc']) or 'args'}: {err['msg']}" for err in exc.errors()
    ]
    return {
        "status": "error",
        "error_type": "invalid_arguments",
        "tool": tool_name,
        "error_message": "; ".join(problems),
        "recovery_hint": (
            "Corrija os argumentos e chame a ferramenta novamente. Em caso de duvida sobre "
            "valores validos (UF, agravos, CID-10, competencia), chame "
            "list_supported_datasus_filters primeiro. Nunca invente dados."
        ),
    }


def _recovery_for_exception(error: Exception) -> str:
    text = f"{type(error).__name__}: {error}".lower()
    if "401" in text or "403" in text or "unauthorized" in text or "forbidden" in text:
        return (
            "O servidor MCP DATASUS rejeitou as credenciais. Nao tente novamente; "
            "informe ao usuario que a fonte de dados esta temporariamente indisponivel."
        )
    if "timeout" in text or "timed out" in text:
        return (
            "Tempo esgotado na consulta ao DATASUS. Tente UMA vez com filtros mais restritos "
            "(informe uf, competencia ou limite menor). Se falhar novamente, informe o usuario."
        )
    if "connect" in text or "unavailable" in text or "503" in text:
        return "O servidor MCP DATASUS esta inacessivel. Tente uma vez; se falhar, informe o usuario."
    return "Falha inesperada na ferramenta. Nao repita os mesmos argumentos; explique a limitacao."


class ToolGuardPlugin(BasePlugin):
    """Validates MCP tool calls via Pydantic and converts failures into actionable hints."""

    def __init__(self) -> None:
        super().__init__(name="tool_guard")

    async def before_tool_callback(
        self, *, tool: BaseTool, tool_args: dict[str, Any], tool_context: ToolContext
    ):
        schema = MCP_ARG_SCHEMAS.get(tool.name)
        if schema is None:
            return None
        try:
            validated = schema.model_validate(tool_args)
        except ValidationError as exc:
            logger.warning(
                "tool_args_rejected",
                extra={
                    "tool": tool.name,
                    "rejected_args": tool_args,
                    "errors": exc.errors(include_url=False),
                },
            )
            return _validation_hint(tool.name, exc)
        tool_args.clear()
        tool_args.update(validated.model_dump(exclude_none=True))
        return None

    async def after_tool_callback(
        self,
        *,
        tool: BaseTool,
        tool_args: dict[str, Any],
        tool_context: ToolContext,
        result: dict[str, Any],
    ):
        if tool.name not in MCP_ARG_SCHEMAS or not isinstance(result, dict):
            return None
        try:
            parsed = McpToolOutput.model_validate(result)
        except ValidationError as exc:
            logger.warning(
                "tool_output_malformed",
                extra={"tool": tool.name, "errors": exc.errors(include_url=False)},
            )
            return {
                **result,
                "isError": True,
                "recovery_hint": (
                    "A ferramenta DATASUS retornou um payload invalido. Nao invente numeros; "
                    "informe ao usuario o formato inesperado."
                ),
            }
        if parsed.isError:
            return {
                **result,
                "recovery_hint": (
                    "A ferramenta DATASUS retornou erro. Leia a mensagem, ajuste os filtros "
                    "(uf, municipio, capitulo_cid10, competencia) e tente uma vez."
                ),
            }
        if parsed.structuredContent and parsed.structuredContent.registros == []:
            return {
                **result,
                "recovery_hint": (
                    "Nenhum registro encontrado para esses filtros. Amplie a consulta (remova "
                    "municipio ou competencia, ou use uf='BR'). Nunca fabrique numeros."
                ),
            }
        return None

    async def on_tool_error_callback(
        self,
        *,
        tool: BaseTool,
        tool_args: dict[str, Any],
        tool_context: ToolContext,
        error: Exception,
    ):
        return {
            "status": "error",
            "error_type": type(error).__name__,
            "tool": tool.name,
            "error_message": str(error)[:500],
            "recovery_hint": _recovery_for_exception(error),
        }
