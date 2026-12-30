"""Shared connectivity checks with deployment-supplied clients and source adapters."""

import time
from collections.abc import Callable

import httpx

from paperseek_app.settings import SettingsError
from paperseek_core.model_http import keyed_request
from paperseek_core.query_compiler import CHINESE_QUERY_SOURCES
from paperseek_core.decision_client import decision_request
from paperseek_core.retrieval_clients import embedding_request, rerank_request
from paperseek_core.decision_prompt import decision_question, decision_state
from paperseek_core.execution import RequestContext
from paperseek_core.models import PaperRecord
from paperseek_core.ports import SourcePort
from paperseek_core.sources import AsyncHttpTransport
from paperseek_core.sources.contracts import SourceError, SourceSearchRequest
from paperseek_core.sources.proxy import ProxyPolicy, ProxyPoolTransport

PROBE_TIMEOUT = httpx.Timeout(20.0, connect=10.0)


def _probe_code(exc: BaseException) -> str:
    if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
        return "timeout"
    if isinstance(exc, httpx.RequestError):
        return "connection_failed"
    status = getattr(exc, "status", None)
    if isinstance(status, int) and status:
        return f"http_{status}"
    code = getattr(exc, "code", "")
    if code == "web_timeout":
        return "timeout"
    if code == "web_network":
        return "connection_failed"
    if code == "web_auth":
        return "http_401"
    if code == "web_rate":
        return "http_429"
    return "request_failed"


async def list_models(client: httpx.AsyncClient, kind: str, route: dict, key: str) -> list[str]:
    """Read a compatible provider catalog only when the user requests it."""
    provider = route["provider"]
    base = route["base_url"].rstrip("/")
    headers = {}
    path = "/models"
    if provider == "anthropic":
        headers = {"anthropic-version": "2023-06-01"}
        path = "/v1/models"
    elif provider == "openrouter":
        path = {"embedding": "/embeddings/models", "reranker": "/rerank/models",
                "decision": "/models?output_modalities=decisions"}.get(kind, path)
    try:
        response = await keyed_request(client, "GET", base + path, keys=key, scope="catalog:" + base, probe=True,
                                       field="x-api-key" if provider == "anthropic" else "Authorization",
                                       headers=headers, timeout=PROBE_TIMEOUT, follow_redirects=False)
        data = response.raise_for_status().json()
        rows = data.get("data", data.get("models", []))
        names = {row.get("id") or row.get("name") for row in rows}
        return sorted(name for name in names if isinstance(name, str) and name and name.lower() != "auto"
                      and len(name) <= 256)
    except (httpx.HTTPError, ValueError, AttributeError, TypeError):
        raise SettingsError("model_catalog_unavailable", 502) from None


async def probe_connection(
    kind: str, route: dict[str, str], api_key: str, *,
    client_factory: Callable[[list[dict]], httpx.AsyncClient],
) -> dict[str, object]:
    """One small real request; any 2xx answer proves endpoint, model and key.

    A deployment that restricts outbound requests supplies its own client factory.
    """
    if kind == "search":
        from paperseek_core.verification.web import search
        started = time.perf_counter()
        try:
            async with client_factory([route]) as client:
                await search(client, route, api_key, "DOI 10.2307/2393553 journal publication record", probe=True)
        except Exception as exc:
            return {"ok": False, "latency_ms": int((time.perf_counter() - started) * 1000), "code": _probe_code(exc)}
        return {"ok": True, "latency_ms": int((time.perf_counter() - started) * 1000), "code": ""}
    base = route["base_url"].rstrip("/")
    field = "Authorization"
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    prompt = "Reply with OK."
    requests: list[tuple[str, dict]] = []
    if kind == "llm" and route["api_type"] == "anthropic_messages":
        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
        field = "x-api-key"
        requests = [(f"{base}/v1/messages", {"model": route["model"], "max_tokens": 16,
                                            "messages": [{"role": "user", "content": prompt}]})]
    elif kind == "llm" and route["api_type"] == "openai_responses":
        body = {"model": route["model"], "input": prompt, "max_output_tokens": 16}
        requests = [(f"{base}/responses", body), (f"{base}/responses", {"model": route["model"], "input": prompt})]
    elif kind == "llm":
        body = {"model": route["model"], "messages": [{"role": "user", "content": prompt}], "max_tokens": 16}
        requests = [(f"{base}/chat/completions", body),
                    (f"{base}/chat/completions", {key: value for key, value in body.items() if key != "max_tokens"})]
    elif kind in ("embedding", "reranker"):
        model = route["model"].replace(";", ",").split(",")[0].strip()
        args = route["provider"], base, model
        requests = [embedding_request(*args, ["connectivity check"], query=True) if kind == "embedding"
                    else rerank_request(*args, "connectivity check", ["connectivity check"])]
    else:
        if route["provider"] == "google":
            field = "x-goog-api-key"
        url, headers, body = decision_request(
            route["provider"], base, route["model"], decision_state("connectivity check", ""),
            {"probe": decision_question(PaperRecord(uid="probe", title="Connectivity check"))}, "")
        requests = [(url, body)]
    started = time.perf_counter()
    try:
        async with client_factory([route]) as client:
            # Ollama may cold-load the model during a probe, just as on the first search.
            timeout = client.timeout if route.get("provider") == "ollama" else PROBE_TIMEOUT
            for index, (url, body) in enumerate(requests):
                response = await keyed_request(client, "POST", url, keys=api_key, scope=f"{kind}:{base}",
                                               field=field, json=body, headers=headers, timeout=timeout, probe=True)
                if response.status_code not in {400, 422} or index == len(requests) - 1:
                    break
    except Exception as exc:
        return {"ok": False, "latency_ms": int((time.perf_counter() - started) * 1000), "code": _probe_code(exc)}
    latency = int((time.perf_counter() - started) * 1000)
    if 200 <= response.status_code < 300:
        return {"ok": True, "latency_ms": latency, "code": ""}
    return {"ok": False, "latency_ms": latency, "code": f"http_{response.status_code}"}


async def probe_source(
    source_factory: Callable[[AsyncHttpTransport], SourcePort],
    *, proxy: ProxyPolicy | None = None,
) -> dict[str, object]:
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=PROBE_TIMEOUT,
                transport=ProxyPoolTransport(proxy) if proxy and proxy.enabled else None,
                trust_env=not (proxy and proxy.enabled)) as client:
            transport = AsyncHttpTransport(client=client, probe=True, context=RequestContext(
                step_key="settings.source_test", deadline_at=time.monotonic() + 30,
            ))
            source = source_factory(transport)
            name = getattr(source, "name", "")
            query = "机器学习" if name in CHINESE_QUERY_SOURCES else "machine learning"
            if name == "wos":
                # WoS Starter answers HTTP 400 to a query without a field tag.
                query = f"TS=({query})"
            await source.search(SourceSearchRequest(query=query, limit=1))
    except SourceError as exc:
        code = f"http_{exc.status}" if exc.status else (exc.failure_kind.value if exc.failure_kind else "request_failed")
        return {"ok": False, "latency_ms": int((time.perf_counter() - started) * 1000), "code": code}
    except Exception as exc:
        return {"ok": False, "latency_ms": int((time.perf_counter() - started) * 1000), "code": _probe_code(exc)}
    return {"ok": True, "latency_ms": int((time.perf_counter() - started) * 1000), "code": ""}
