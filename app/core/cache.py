import time
from typing import Any


class SimpleTTLCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        item = self._store.get(key)
        if item is None:
            return None
        expires_at, value = item
        if time.monotonic() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        expires_at = time.monotonic() + ttl_seconds
        self._store[key] = (expires_at, value)

    def delete(self, key: str) -> None:
        if key in self._store:
            del self._store[key]

    def delete_prefix(self, prefix: str) -> None:
        keys_to_delete = [key for key in self._store if key.startswith(prefix)]
        for key in keys_to_delete:
            del self._store[key]

    def clear(self) -> None:
        self._store.clear()


def make_cache_key(prefix: str, **parts: Any) -> str:
    items = []
    for key in sorted(parts.keys()):
        items.append(f"{key}={parts[key]}")
    return f"{prefix}:{'&'.join(items)}"


cache = SimpleTTLCache()
