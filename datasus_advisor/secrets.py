"""Secret Manager client with strict managed-runtime hardening (no dev env overrides in prod)."""

from __future__ import annotations

import os
from functools import lru_cache

from .config import get_settings, is_managed_runtime


class SecretNotFoundError(RuntimeError):
    """Raised when a required secret cannot be resolved."""


@lru_cache(maxsize=16)
def get_secret(secret_id: str, *, env_override: str | None = None) -> str:
    """Reads a secret from Secret Manager; env overrides are allowed only off managed runtimes."""
    if env_override and not is_managed_runtime():
        val = os.getenv(env_override)
        if val:
            return val.strip()

    project_id = get_settings().project_id
    if not project_id:
        raise SecretNotFoundError(f"Cannot resolve secret '{secret_id}': GOOGLE_CLOUD_PROJECT unset.")

    try:
        from google.cloud import secretmanager

        client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
        response = client.access_secret_version(request={"name": name})
        return response.payload.data.decode("utf-8").strip()
    except Exception as exc:  # noqa: BLE001
        raise SecretNotFoundError(f"Failed to read secret '{secret_id}': {exc}") from exc
