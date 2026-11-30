"""Simple thread-safe TTL in-memory cache shared across requests in the Cloud Run worker."""

from __future__ import annotations

import threading
import time
from typing import Any


class MemoryCache:
    def __init__(self, default_ttl: int = 3600) -> None:
        self._default_ttl = default_ttl
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if time.time() >= expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        with self._lock:
            if len(self._store) > 2000:
                self._store.clear()
            self._store[key] = (time.time() + (ttl or self._default_ttl), value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
