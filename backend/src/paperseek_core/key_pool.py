from __future__ import annotations

import re
from collections import deque
from collections.abc import Iterator
from functools import lru_cache
from hashlib import sha256
from itertools import count
from threading import Lock

_lock = Lock()


@lru_cache(maxsize=1024)
def _cursor(identity: bytes) -> Iterator[int]:
    # Share a turn number across short-lived clients without caching plaintext keys.
    return count()


def split_api_keys(value: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            item.strip()
            for item in re.split(r"[\s,;]+", str(value or ""))
            if item.strip()
        )
    )


def normalize_api_keys(value: str) -> str:
    return ",".join(split_api_keys(value))


class ApiKeyPool:
    def __init__(self, value: str, *, scope: str = "") -> None:
        self.keys = split_api_keys(value)
        self._local = count()
        self._identity = (sha256("\0".join((scope, *self.keys)).encode()).digest()
                          if scope and len(self.keys) > 1 else None)

    @property
    def available(self) -> bool:
        return bool(self.keys)

    def attempts(self, max_attempts: int = 3) -> tuple[str, ...]:
        if not self.keys:
            return ("",)
        count = min(max(1, int(max_attempts)), len(self.keys))
        with _lock:
            cursor = _cursor(self._identity) if self._identity else self._local
            start = next(cursor) % len(self.keys)
        return tuple(self.keys[(start + offset) % len(self.keys)] for offset in range(count))


def next_api_key(value: str, scope: str) -> str:
    return ApiKeyPool(value, scope=scope).attempts(max_attempts=1)[0]


class RequestKeys:
    """Per-request rotation; transient failures never reject a credential."""

    def __init__(self, keys: tuple[str, ...]) -> None:
        self._keys = deque(keys)
        self.current = ""

    def next_key(self) -> str:
        self.current = self._keys[0]
        self._keys.rotate(-1)
        return self.current

    def reject_current(self) -> bool:
        self._keys.remove(self.current)
        return bool(self._keys)


__all__ = ["ApiKeyPool", "RequestKeys", "next_api_key", "normalize_api_keys", "split_api_keys"]
