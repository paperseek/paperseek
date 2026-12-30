from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
import asyncio
from contextlib import nullcontext
import logging
import re
import time
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from paperseek_core import __version__
from paperseek_core.execution import RequestContext
from paperseek_core.key_pool import ApiKeyPool
from paperseek_core.http_retry import TRANSIENT_STATUSES, cancellable_request, failure_details, request_with_retries
from paperseek_core.sources.contracts import SourceError, SourceFailureKind
from paperseek_core.sources.rate_limit import rate_limit_backoff, source_rate_limit


def rate_metadata(headers: httpx.Headers) -> dict[str, str]:
    """Only log known pool names and numeric limits, never arbitrary upstream values."""
    data = {}
    pool = headers.get("x-api-pool", "")
    if re.fullmatch(r"(public|polite|plus)(-array|-single)?", pool):
        data["api_pool"] = pool
    for header, field in (("x-rate-limit-limit", "rate_limit"), ("x-rate-limit-interval", "rate_interval"),
                          ("x-concurrency-limit", "concurrency_limit"), ("retry-after", "retry_after")):
        value = headers.get(header, "")
        if re.fullmatch(r"[0-9]{1,9}(?:ms|s)?", value):
            data[field] = value
    return data


def contact_email(value: str) -> str:
    email = value.strip()
    return email if email.isascii() and re.fullmatch(r"[^\s@()]+@[^\s@()]+", email) else ""


def user_agent(email: str = "") -> str:
    contact = contact_email(email)
    return f"paperseek/{__version__}" + (f" (mailto:{contact})" if contact else "")


def _redacted_url(url: str) -> str:
    parts = urlsplit(str(url))
    sensitive = {"api_key", "apikey", "key", "token", "x-api-key", "email", "mailto"}
    query = [
        (key, "***" if key.lower() in sensitive else value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


class AsyncHttpTransport:
    """Small injectable async HTTP boundary shared by concrete source adapters."""

    def __init__(
        self,
        *,
        client: Any | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        context: RequestContext | None = None,
        key_health=None,
        probe: bool = False,
    ) -> None:
        self.key_health = key_health
        self.probe = probe
        self._owned_client = client is None
        self._client = client
        self._sleep = sleep
        self._context = context or RequestContext(step_key="source.request")

    async def aclose(self) -> None:
        if self._owned_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def request(
        self,
        source: str,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | Callable[[int], Mapping[str, str]] | None = None,
        timeout: float | httpx.Timeout = 45,
        query: str = "",
        attempts: int = 3,
        retry_statuses: frozenset[int] = TRANSIENT_STATUSES,
        retry_transport: bool = True,
        api_key: str = "",
        key_field: str = "api_key",
        key_scope: str = "",
        min_interval: float | None = None,
        response_status: Callable[[httpx.Response], int | None] | None = None,
        context: RequestContext | None = None,
    ) -> tuple[httpx.Response, dict[str, Any]]:
        request_context = context or self._context
        started = time.perf_counter()
        if self._client is None:
            self._client = httpx.AsyncClient()
        client = self._client
        managed = getattr(client, "owns_keys", None) and client.owns_keys(url)
        rotation = None
        if api_key and not managed:
            rotation = ApiKeyPool(api_key, scope=key_scope or source).request(self.key_health, probe=self.probe)
        attempted = 0
        response_headers_received = False

        async def send(attempt: int) -> httpx.Response:
            nonlocal attempted, response_headers_received
            attempted = attempt
            response_headers_received = False

            async def trace(name: str, _info: dict[str, Any]) -> None:
                nonlocal response_headers_received
                if name.endswith("receive_response_headers.complete"):
                    response_headers_received = True

            kwargs = {
                "params": dict(params) if params is not None else None,
                "json": json,
                **({"data": dict(data)} if data is not None else {}),
                "headers": dict((headers(attempt) if callable(headers) else headers) or {}),
                "timeout": timeout,
            }
            if rotation and rotation.current:
                key = rotation.current
                if key_field == "api_key":
                    kwargs["params"] = {**(kwargs["params"] or {}), "api_key": key}
                else:
                    kwargs["headers"][key_field] = "Bearer " + key if key_field == "Authorization" else key
            if isinstance(client, httpx.AsyncClient):
                kwargs["extensions"] = {"trace": trace, "paperseek_source": source, "paperseek_attempt": attempt}
            try:
                remaining = self._remaining(request_context)
                deadline_scope = (
                    asyncio.timeout(remaining)
                    if remaining is not None
                    else nullcontext()
                )
                async with deadline_scope:
                    limiter = source_rate_limit(source, url, kwargs["params"], kwargs['headers'], min_interval)

                    async def paced_request():
                        if limiter is None:
                            return await client.request(method, url, **kwargs)
                        queued = time.perf_counter()
                        async with limiter.sending(attempt, lambda delay: self._wait_with_context(
                            delay, request_context, source, query, attempted,
                        )):
                            start = time.perf_counter()
                            queue_ms = round((start - queued) * 1000, 3)
                            if "extensions" in kwargs:
                                kwargs["extensions"]["paperseek_queue_ms"] = queue_ms
                            log = logging.getLogger(__name__)
                            try:
                                result = await client.request(method, url, **kwargs)
                            except (httpx.RequestError, asyncio.CancelledError) as exc:
                                reason = "cancelled" if isinstance(exc, asyncio.CancelledError) else self._failure_kind(
                                    exc, response_headers_received).value
                                log.info("source=%s attempt=%d queue_ms=%s latency_ms=%.1f failure=%s",
                                         source, attempt, queue_ms, (time.perf_counter() - start) * 1000, reason)
                                raise
                            log.info("source=%s attempt=%d queue_ms=%s latency_ms=%.1f status=%d limits=%s",
                                     source, attempt, queue_ms, (time.perf_counter() - start) * 1000,
                                     result.status_code, rate_metadata(result.headers))
                            status = response_status(result) if response_status is not None else None
                            if status is not None and status != result.status_code:
                                # The body is already decoded, so drop the encoding headers that describe the wire form.
                                headers = [(name, value) for name, value in result.headers.multi_items()
                                           if name.lower() not in {'content-encoding', 'content-length', 'transfer-encoding'}]
                                result = httpx.Response(status, headers=headers, content=result.content,
                                    request=result.request, extensions={**result.extensions, 'paperseek_upstream_status': result.status_code})
                            limiter.observe(result, attempt)
                            return result

                    response = await cancellable_request(
                        paced_request, request_context.cancellation,
                    )
            except TimeoutError as exc:
                raise self._deadline_error(source, query, attempted) from exc
            return response

        try:
            response, attempted = await request_with_retries(
                send, cancellation=request_context.cancellation, attempts=1 if managed else attempts,
                retry_statuses=retry_statuses, retry_transport=retry_transport,
                rotation=rotation,
                sleep=lambda delay: self._wait_with_context(delay, request_context, source, query, attempted),
                rate_limit_delay=rate_limit_backoff(source),
            )
        except httpx.RequestError as exc:
            raise SourceError(
                source, f"Source request failed after {attempted} attempt(s).", query=query,
                failure_kind=self._failure_kind(exc, response_headers_received), retry_details=failure_details(exc),
            ) from exc
        return response, {
            "method": method.upper(), "url": _redacted_url(str(response.request.url) if response.request else url),
            "status": response.status_code, "elapsed_ms": int((time.perf_counter() - started) * 1000),
            "attempts": attempted,
        }

    @staticmethod
    def _remaining(context: RequestContext) -> float | None:
        if context.deadline_at is None:
            return None
        remaining = context.deadline_at - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("request step deadline exceeded")
        return remaining

    async def _wait_with_context(
        self,
        seconds: float,
        context: RequestContext,
        source: str,
        query: str,
        attempted: int,
    ) -> None:
        context.cancellation.raise_if_cancelled()
        try:
            remaining = self._remaining(context)
            deadline_scope = asyncio.timeout(remaining) if remaining is not None else nullcontext()
            async with deadline_scope:
                await self._sleep(seconds)
        except TimeoutError as exc:
            raise self._deadline_error(source, query, attempted) from exc
        context.cancellation.raise_if_cancelled()

    @staticmethod
    def _deadline_error(source: str, query: str, attempted: int) -> SourceError:
        return SourceError(
            source,
            f"Source request step deadline exceeded after {attempted} attempt(s).",
            query=query,
            failure_kind=SourceFailureKind.STEP_DEADLINE,
        )

    @staticmethod
    def _failure_kind(
        exc: httpx.RequestError,
        response_headers_received: bool,
    ) -> SourceFailureKind:
        if isinstance(exc, httpx.ConnectTimeout):
            return SourceFailureKind.CONNECT_TIMEOUT
        if isinstance(exc, httpx.WriteTimeout):
            return SourceFailureKind.SEND_TIMEOUT
        if isinstance(exc, httpx.ReadTimeout):
            return (
                SourceFailureKind.READ_IDLE_TIMEOUT
                if response_headers_received
                else SourceFailureKind.FIRST_BYTE_TIMEOUT
            )
        if isinstance(exc, httpx.ConnectError):
            return SourceFailureKind.CONNECT_ERROR
        return SourceFailureKind.TRANSPORT_ERROR
