"""Shared JSON model transport; wire formats stay in their protocol adapters."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from paperseek_core.http_retry import TRANSIENT_STATUSES, cancellable_request, request_with_retries
from paperseek_core.execution import NEVER_CANCELLED
from paperseek_core.key_pool import ApiKeyPool, KeyHealth, RequestKeys
from paperseek_core.ports import CancellationToken


def bearer_headers(api_key: str) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


async def keyed_request(client: httpx.AsyncClient, method: str, url: str, *, keys: str, scope: str,
                        field: str = "Authorization", headers: dict[str, str] | None = None,
                        probe: bool = False, health: KeyHealth | None = None, **kwargs: Any) -> httpx.Response:
    pool = ApiKeyPool(keys, scope=scope)
    rotation = pool.request(health, probe=probe)

    async def send(_attempt: int) -> httpx.Response:
        auth = dict(headers or {})
        if key := rotation.current:
            auth[field] = f"Bearer {key}" if field == "Authorization" else key
        return await client.request(method, url, headers=auth, **kwargs)

    # A manual connectivity check only tries each configured key once.
    attempts = min(3, max(1, len(pool.keys))) if probe else 3
    response, _ = await request_with_retries(send, cancellation=NEVER_CANCELLED, rotation=rotation, attempts=attempts,
                                             retry_statuses=TRANSIENT_STATUSES - {429})
    return response


async def post_model_json(
    client: httpx.AsyncClient,
    cancellation: CancellationToken,
    url: str,
    body: dict,
    rotation: RequestKeys,
    headers: Callable[[str], dict[str, str]] = bearer_headers,
) -> tuple[httpx.Response, str]:
    async def send(_attempt: int) -> httpx.Response:
        request_headers = headers(rotation.current)
        return await cancellable_request(
            lambda: client.post(url, json=body, headers=request_headers),
            cancellation,
        )

    if (owns := getattr(client, "owns_keys", None)) and owns(url):
        return await send(1), ""
    response, _ = await request_with_retries(
        send,
        cancellation=cancellation,
        rotation=rotation,
    )
    return response, rotation.current
