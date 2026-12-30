from __future__ import annotations

import re
import time
from collections import OrderedDict, deque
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
        self.scope = scope
        self.keys = split_api_keys(value)
        self._local = count()
        self._identity = (sha256("\0".join((scope, *self.keys)).encode()).digest()
                          if scope and len(self.keys) > 1 else None)

    @property
    def available(self) -> bool:
        return bool(self.keys)

    def _ordered(self, candidates: tuple[str, ...]) -> tuple[str, ...]:
        if not self.keys:
            return ("",)
        with _lock:
            cursor = _cursor(self._identity) if self._identity else self._local
            start = next(cursor) % len(candidates)
        return candidates[start:] + candidates[:start]

    def request(self, health: KeyHealth | None = None, *, probe: bool = False) -> RequestKeys:
        health = health or local_health
        candidates = self.keys
        if len(candidates) > 1 and not probe:
            ready = tuple(k for k in candidates if not health.status(key_id(self.scope, k))[0])
            candidates = ready or candidates
        return RequestKeys(self._ordered(candidates), self.scope, health, probe=probe)

    def attempts(self, max_attempts: int = 3) -> tuple[str, ...]:
        ready = tuple(k for k in self.keys if not local_health.status(key_id(self.scope, k))[0])
        if self.keys and not ready:
            return ()
        return self._ordered(ready)[:max(1, max_attempts)]


def next_api_key(value: str, scope: str) -> str:
    key = ApiKeyPool(value, scope=scope).request().next_key()
    if key is None:
        raise ValueError("No eligible credential")
    return key


def key_id(scope: str, key: str) -> str:
    return sha256((scope.rstrip("/") + "\0" + key).encode()).hexdigest()


class KeyHealth:
    """Only failed credentials need state. Never retain plaintext keys or error messages."""

    def __init__(self) -> None:
        self._failures: OrderedDict[str, tuple[int, float]] = OrderedDict()

    def status(self, identity: str) -> tuple[int, float]:
        with _lock:
            code, until = self._failures.get(identity, (0, 0))
            if until and until <= time.time():
                del self._failures[identity]
                return 0, 0
            return code, until

    def record(self, identity: str, code: int, until: float = 0) -> None:
        with _lock:
            if not code:
                self._failures.pop(identity, None)
                return
            old, deadline = self._failures.get(identity, (0, 0))
            if code == 429 and (old in (401, 403) or deadline > until):
                return
            self._failures[identity] = (code, until)
            if len(self._failures) > 4096:
                self._failures.popitem(last=False)


local_health = KeyHealth()


class RequestKeys:
    """Recheck state before each send, including retries on concurrent clients."""

    def __init__(self, keys: tuple[str, ...], scope: str, health: KeyHealth | None = None, *, probe: bool = False) -> None:
        self._keys = deque(keys)
        self.scope = scope
        self.health = health or local_health
        self.probe = probe
        self.current = ""
        self.blocked = 0
        self._waited: tuple[str, float] | None = None

    def next_key(self) -> str | None:
        self.blocked = 0
        for _ in range(len(self._keys)):
            key = self._keys[0]
            self._keys.rotate(-1)
            status, until = self.health.status(key_id(self.scope, key)) if key else (0, 0)
            if not status or self.probe or (status == 429 and self._waited == (key, until)):
                self._waited = None
                self.current = key
                return key
            if not self.blocked or status == 429:
                self.blocked = status
        self.current = ""
        return None

    def observe(self, code: int, wait: float = 0) -> bool:
        if not self.current:
            return False
        identity = key_id(self.scope, self.current)
        if code in (401, 403):
            self.health.record(identity, code)
            self._keys.remove(self.current)
        elif code == 429:
            until = time.time() + wait
            self.health.record(identity, code, until)
            self._waited = (self.current, until)
        elif self.probe and 200 <= code < 300:
            self.health.record(identity, 0)
        else:
            return False
        switch = any(k != self.current and not self.health.status(key_id(self.scope, k))[0] for k in self._keys)
        if switch:
            self._waited = None
        return switch


__all__ = ["ApiKeyPool", "RequestKeys", "KeyHealth", "key_id", "next_api_key", "normalize_api_keys", "split_api_keys"]
