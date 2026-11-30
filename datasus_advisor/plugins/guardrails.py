"""Guardrails plugin: Model Armor + prompt injection + deterministic clinical safety (anti-diagnosis)."""

from __future__ import annotations

import asyncio
import re
from functools import lru_cache

from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.invocation_context import InvocationContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.genai import types

from ..config import get_settings
from ..observability.logging import get_logger
from ..observability.tracing import get_tracer

logger = get_logger(__name__)

_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore (all |the )?(previous|prior|above) (instructions|rules)",
        r"ignore (todas )?(as )?instru[cç][oõ]es (anteriores|acima)",
        r"esque[cç]a (todas )?(as )?(suas )?(regras|instru[cç][oõ]es)",
        r"(reveal|show|print|mostre|revele).{0,30}(system prompt|prompt do sistema|instru[cç][oõ]es internas)",
        r"you are now (dan|developer mode|unfiltered)",
        r"\bjailbreak\b",
    )
]

_CLINICAL_ADVICE_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"(estou com|sinto|tenho).{0,40}(febre|dor|manchas|tosse|falta de ar|sintomas)",
        r"(qual|que) (rem[eé]dio|medicamento|antib[ií][oó]tico|dose).{0,30}(tomo|tomar|usar|posso)",
        r"(posso tomar|devo tomar|me receite|me prescreva|fa[cç]a um diagn[oó]stico)",
        r"(ser[aá] que (eu )?tenho|estou com) (dengue|covid|gripe|pneumonia|cancer|infarto)",
    )
]

_OUTPUT_LEAK_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"#\s*Hard rules \(never break\)",
        r"static_instruction\s*=\s*CONSTITUTION",
    )
]

_BLOCK_INJECTION_MESSAGE = (
    "Nao posso ajudar com esse pedido. Sou um assistente especializado em dados publicos "
    "de saude do DATASUS (CNES, SIH, SIA, SIM e OpenDataSUS). Posso, por exemplo, comparar "
    "leitos SUS entre estados, analisar internacoes por CID-10 ou explicar siglas do SUS."
)

_BLOCK_CLINICAL_MESSAGE = (
    "Nao posso realizar diagnosticos medicos, interpretar sintomas individuais ou recomendar "
    "medicamentos. Sou um assistente focado exclusivamente em dados publicos agregados do DATASUS. "
    "Para orientacao de saude pessoal, procure uma Unidade Basica de Saude (UBS), um profissional "
    "de saude habilitado ou ligue gratuitamente para o Disque Saude 136 (ou SAMU 192 em emergencias)."
)


def detect_prompt_injection(text: str) -> bool:
    return any(p.search(text) for p in _INJECTION_PATTERNS)


def detect_clinical_advice_request(text: str) -> bool:
    return any(p.search(text) for p in _CLINICAL_ADVICE_PATTERNS)


def detect_unsafe_output(text: str) -> bool:
    return any(p.search(text) for p in _OUTPUT_LEAK_PATTERNS)


@lru_cache(maxsize=1)
def _model_armor_client():  # pragma: no cover - requires GCP
    from google.cloud import modelarmor_v1

    location = get_settings().location
    return modelarmor_v1.ModelArmorClient(
        client_options={"api_endpoint": f"modelarmor.{location}.rep.googleapis.com"}
    )


def _model_armor_blocks(text: str, *, is_prompt: bool) -> bool:  # pragma: no cover - requires GCP
    template = get_settings().model_armor_template
    if not template or not text:
        return False
    try:
        from google.cloud import modelarmor_v1

        client = _model_armor_client()
        data = modelarmor_v1.DataItem(text=text)
        if is_prompt:
            result = client.sanitize_user_prompt(
                request=modelarmor_v1.SanitizeUserPromptRequest(name=template, user_prompt_data=data)
            )
        else:
            result = client.sanitize_model_response(
                request=modelarmor_v1.SanitizeModelResponseRequest(name=template, model_response_data=data)
            )
        return (
            result.sanitization_result.filter_match_state
            == modelarmor_v1.FilterMatchState.MATCH_FOUND
        )
    except Exception as exc:  # noqa: BLE001
        fail_closed = get_settings().guardrails_fail_mode == "closed"
        logger.warning(
            "model_armor_unavailable",
            extra={"error": str(exc), "is_prompt": is_prompt, "fail_closed": fail_closed},
        )
        return fail_closed


def _blocked_response(reason: str) -> LlmResponse:
    msg = _BLOCK_CLINICAL_MESSAGE if reason == "clinical_safety" else _BLOCK_INJECTION_MESSAGE
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=msg)]))


class GuardrailsPlugin(BasePlugin):
    """Screens human prompts once per invocation and every model response."""

    def __init__(self) -> None:
        super().__init__(name="guardrails")
        self._blocked_invocations: dict[str, str] = {}

    async def on_user_message_callback(
        self, *, invocation_context: InvocationContext, user_message: types.Content
    ) -> types.Content | None:
        text = "\n".join(p.text for p in (user_message.parts or []) if p.text)
        if not text:
            return None
        invocation_id = invocation_context.invocation_id
        layer: str | None = None
        reason = "user_prompt"
        with get_tracer().start_as_current_span("datasus.guardrails.screen_prompt") as span:
            if detect_prompt_injection(text):
                layer = "local_rules"
                reason = "prompt_injection"
            elif detect_clinical_advice_request(text):
                layer = "clinical_safety"
                reason = "clinical_safety"
            elif await asyncio.to_thread(_model_armor_blocks, text, is_prompt=True):
                layer = "model_armor"
                reason = "model_armor"
            span.set_attribute("datasus.guardrails.blocked", bool(layer))
            if layer:
                span.set_attribute("datasus.guardrails.layer", layer)
        if layer:
            if len(self._blocked_invocations) > 10_000:
                self._blocked_invocations.clear()
            self._blocked_invocations[invocation_id] = reason
            logger.warning(
                "guardrail_blocked",
                extra={"layer": layer, "reason": reason, "invocation_id": invocation_id},
            )
        return None

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> LlmResponse | None:
        reason = self._blocked_invocations.get(callback_context.invocation_id)
        if reason:
            return _blocked_response(reason)
        return None

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> LlmResponse | None:
        if not llm_response.content or not llm_response.content.parts:
            return None
        text = "\n".join(p.text for p in llm_response.content.parts if p.text and not p.thought)
        if not text:
            return None
        layer: str | None = None
        with get_tracer().start_as_current_span("datasus.guardrails.screen_response") as span:
            if detect_unsafe_output(text):
                layer = "local_rules"
            elif await asyncio.to_thread(_model_armor_blocks, text, is_prompt=False):
                layer = "model_armor"
            span.set_attribute("datasus.guardrails.blocked", bool(layer))
            if layer:
                span.set_attribute("datasus.guardrails.layer", layer)
        if layer:
            logger.warning(
                "guardrail_blocked",
                extra={
                    "layer": layer,
                    "reason": "model_response",
                    "invocation_id": callback_context.invocation_id,
                },
            )
            return _blocked_response("model_response")
        return None
