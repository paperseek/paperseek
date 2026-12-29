"""Process-wide source pacing and credential-scoped cooldowns, including retries.

Runs may execute on separate threads with their own event loops, so the shared
state is guarded by a thread lock and every wait happens on the caller's loop.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import hashlib
import threading
import time
from urllib.parse import parse_qsl, urlsplit
from typing import Any

import httpx

from paperseek_core.http_retry import MAX_RETRY_WAIT, retry_delay
from paperseek_core.sources.contracts import SourceError


@dataclass
class _Window:
    next_at: float = 0.0
    doi_next_at: float = 0.0
    active: int = 0
    failures: int = 0
    cooldowns: dict[str, float] = field(default_factory=dict)


_lock = threading.Lock()
_windows: dict[tuple[str, str, bytes], _Window] = {}
PACED_SOURCES = frozenset({'arxiv', 'pubmed', 'semanticscholar', 'openalex', 'crossref', 'wos', 'googlescholar', 'paperhub',
                           'wanfang', 'nssd', 'yiigle', 'openreview', 'showjcr', 'unpaywall', 'datacite'})
# arXiv also requires a single connection; another request waits for the current one in short steps.
_BUSY_POLL = 0.05


def _interval(source: str, credential: str) -> float:
    # NSSD, Yiigle and OpenReview publish no limits; a gentle pace keeps their public search pages usable.
    return {'arxiv': 3.1, 'semanticscholar': 1.2, 'pubmed': 0.11 if credential else 0.34,
            'nssd': 0.5, 'yiigle': 0.5, 'openreview': 1.0, 'datacite': 0.65}.get(source, 0.0)


def rate_limit_backoff(source: str) -> float:
    """Base wait after a 429: at least two pacing intervals, never under two seconds."""
    return max(2.0, 2 * _interval(source, ''))


class SourceRateLimit:
    def __init__(self, source: str, url: str, params: Mapping[str, Any] | None,
                 headers: Mapping[str, str], interval: float | None = None) -> None:
        self.source = source
        parts = urlsplit(url)
        parameters = dict(parse_qsl(parts.query)) | dict(params or {})
        lower_headers = {key.lower(): value for key, value in headers.items()}
        credential = str(parameters.get('api_key') or parameters.get('apikey') or
                         lower_headers.get('x-api-key') or lower_headers.get('x-apikey') or
                         lower_headers.get('x-ca-appkey') or lower_headers.get('authorization') or '')
        self.capacity = {"arxiv": 1, "nssd": 2, "datacite": 2}.get(source, 0)
        self.interval = max(0, _interval(source, credential) if interval is None else interval)
        self.scope = ('bulk' if source == 'semanticscholar' and parts.path.endswith('/bulk') else
                      'semantic' if source == 'openalex' and 'search.semantic' in parameters else 'standard')
        if source == "crossref":
            # One capacity and cooldown per pool, but separate clocks for works and works/{doi}.
            polite = "@" in str(parameters.get("mailto", "")) or "mailto:" in lower_headers.get("user-agent", "")
            credential = "polite" if polite else "public"
            self.capacity = 3 if polite else 1
            single = "/works/" in parts.path and not parts.path.endswith("/works/")
            self.scope = "doi" if single else "query"
            rate = (10 if single else 3) if polite else (5 if single else 1)
            self.interval = max(self.interval, 1 / rate)
        # Neither the registry nor diagnostics retain plaintext credentials.
        key = (source, parts.netloc, hashlib.sha256(credential.encode()).digest())
        with _lock:
            if len(_windows) >= 1024:
                now = time.monotonic()
                for old_key, old in list(_windows.items()):
                    if not old.active and max(old.next_at, old.doi_next_at) <= now and all(t <= now for t in old.cooldowns.values()):
                        del _windows[old_key]
            self.window = _windows.setdefault(key, _Window())
        self.cooldown_scope = "standard" if source == "crossref" else self.scope

    def _reserve(self, attempt: int, now: float) -> float | None:
        """Reserve only at send time. Recheck shared cooldowns after every wait."""
        window = self.window
        with _lock:
            cooldown = window.cooldowns.get(self.cooldown_scope, 0)
            if attempt == 1 and cooldown > now and (self.source not in {"nssd", "crossref", "datacite"}
                                                    or cooldown - now > MAX_RETRY_WAIT):
                raise SourceError(self.source, 'Source is cooling down after a rate limit.', status=429,
                    retry_details={'source_cooldown': True, 'retry_after_seconds': round(cooldown - now, 3)})
            if self.capacity and window.active >= self.capacity:
                return None
            ready = max(window.doi_next_at if self.scope == "doi" else window.next_at, cooldown)
            if ready > now:
                return ready - now
            window.active += 1
            if self.scope == "doi":
                window.doi_next_at = now + self.interval
            else:
                window.next_at = now + self.interval
            return 0

    @asynccontextmanager
    async def sending(self, attempt: int, wait: Callable[[float], Awaitable[None]]) -> AsyncIterator[None]:
        earliest = 0.0
        while True:
            now = max(time.monotonic(), earliest)
            delay = self._reserve(attempt, now)
            if delay == 0:
                break
            if delay is None:
                await wait(_BUSY_POLL)
            else:
                earliest = now + delay
                await wait(delay)
            await asyncio.sleep(0)
        try:
            yield
        except httpx.TimeoutException:
            self._transient_failure(None)
            raise
        finally:
            with _lock:
                self.window.active -= 1
                if self.source == "arxiv":
                    self.window.next_at = max(self.window.next_at, time.monotonic() + self.interval)

    def _transient_failure(self, response: httpx.Response | None) -> None:
        if self.source not in {"nssd", "datacite"}:
            return
        with _lock:
            self.window.failures = min(4, self.window.failures + 1)
            delay = retry_delay(response, self.window.failures)
            self.window.cooldowns[self.cooldown_scope] = max(
                self.window.cooldowns.get(self.cooldown_scope, 0), time.monotonic() + delay)

    def observe(self, response: httpx.Response, attempt: int) -> None:
        if response.status_code == 429:
            until = time.monotonic() + retry_delay(response, attempt, base=rate_limit_backoff(self.source))
            with _lock:
                self.window.cooldowns[self.cooldown_scope] = max(until, self.window.cooldowns.get(self.cooldown_scope, 0))
        elif response.status_code == 503:
            self._transient_failure(response)
        elif response.status_code < 500:
            with _lock:
                self.window.failures = 0


def reset_source_rate_limits() -> None:
    """Forget all pacing and cooldowns; for tests that need a fresh process state."""
    with _lock:
        _windows.clear()


def source_rate_limit(source: str, url: str, params: Mapping[str, Any] | None,
                      headers: Mapping[str, str], interval: float | None = None) -> SourceRateLimit | None:
    return SourceRateLimit(source, url, params, headers, interval) if source in PACED_SOURCES else None
