"""Connection to the private DATASUS Cloud Run MCP server via ADK ``McpToolset`` (OIDC auth)."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import threading
import time
from urllib.parse import urlparse

from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

from ..config import get_settings, is_managed_runtime
from ..secrets import SecretNotFoundError, get_secret

logger = logging.getLogger(__name__)

DATASUS_DATA_TOOLS: list[str] = [
    "consultar_rede_cnes",
    "consultar_internacoes_sih",
    "consultar_producao_ambulatorial_sia",
    "consultar_mortalidade_sim",
    "consultar_vigilancia_epidemiologica",
    "comparar_regioes_saude",
]
DATASUS_REFERENCE_TOOLS: list[str] = [
    "consultar_glossario_sus",
    "buscar_datasets_opendatasus",
]
ALL_DATASUS_TOOLS: list[str] = DATASUS_DATA_TOOLS + DATASUS_REFERENCE_TOOLS
_OFFLINE_PLACEHOLDER_URL = "https://mcp-datasus.placeholder.invalid/mcp"
_TOKEN_TTL_SECONDS = 45 * 60


class _IdTokenProvider:
    """Thread-safe cached provider of Google-signed OIDC ID tokens for Cloud Run."""

    def __init__(self, audience: str) -> None:
        self._audience = audience
        self._token: str | None = None
        self._expires_at = 0.0
        self._lock = threading.Lock()

    def _fetch(self) -> str:
        if os.getenv("MCP_ID_TOKEN") and not is_managed_runtime():
            return os.environ["MCP_ID_TOKEN"]
        try:
            import google.auth.transport.requests
            import google.oauth2.id_token

            request = google.auth.transport.requests.Request()
            return google.oauth2.id_token.fetch_id_token(request, self._audience)
        except Exception as exc:  # noqa: BLE001
            logger.info("id_token_metadata_unavailable", extra={"error": str(exc)})
        try:
            return self._fetch_via_iam_credentials()
        except Exception as exc:  # noqa: BLE001
            if is_managed_runtime():
                raise RuntimeError(
                    f"Workload identity could not mint an ID token for mcp-datasus ({exc})."
                ) from exc
            logger.info("id_token_workload_identity_unavailable", extra={"error": str(exc)})
        gcloud = shutil.which("gcloud")
        if gcloud:
            out = subprocess.run(
                [gcloud, "auth", "print-identity-token"],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
            return out.stdout.strip()
        raise RuntimeError(
            "Could not obtain an ID token for mcp-datasus. Run 'gcloud auth login' locally "
            "or deploy with a service account holding roles/run.invoker."
        )

    def _fetch_via_iam_credentials(self) -> str:
        import google.auth
        import google.auth.transport.requests
        from google.auth import impersonated_credentials

        scopes = ["https://www.googleapis.com/auth/cloud-platform"]
        request = google.auth.transport.requests.Request()
        source, _ = google.auth.default(scopes=scopes)
        source.refresh(request)
        email = getattr(source, "service_account_email", None)
        if not email or "@" not in email or email == "default":
            raise RuntimeError("ADC is not a service account; cannot call generateIdToken.")
        target = impersonated_credentials.Credentials(
            source_credentials=source, target_principal=email, target_scopes=scopes
        )
        id_creds = impersonated_credentials.IDTokenCredentials(
            target, target_audience=self._audience, include_email=True
        )
        id_creds.refresh(request)
        return id_creds.token

    def get(self) -> str:
        with self._lock:
            if not self._token or time.time() >= self._expires_at:
                self._token = self._fetch()
                self._expires_at = time.time() + _TOKEN_TTL_SECONDS
            return self._token


def _resolve_mcp_url() -> str:
    try:
        url = get_secret(get_settings().mcp_url_secret_id, env_override="DATASUS_MCP_URL")
    except SecretNotFoundError:
        if is_managed_runtime():
            raise
        logger.warning("mcp_url_unresolved_offline_placeholder")
        return _OFFLINE_PLACEHOLDER_URL
    return url if url.rstrip("/").endswith("/mcp") else url.rstrip("/") + "/mcp"


def build_datasus_toolset(tool_filter: list[str] | None = None) -> McpToolset:
    """Builds a least-privilege ``McpToolset`` targeting the private ``mcp-datasus`` service."""
    url = _resolve_mcp_url()
    parsed = urlparse(url)
    audience = f"{parsed.scheme}://{parsed.netloc}"
    token_provider = _IdTokenProvider(audience)

    def _auth_headers(_ctx: ReadonlyContext) -> dict[str, str]:
        return {"Authorization": f"Bearer {token_provider.get()}"}

    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=url,
            timeout=get_settings().mcp_timeout_seconds,
        ),
        tool_filter=tool_filter or ALL_DATASUS_TOOLS,
        header_provider=_auth_headers,
        tool_list_cache_ttl_seconds=600,
    )
