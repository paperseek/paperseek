import asyncio
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch

import httpx

from paperseek_app.settings import key_hint
from paperseek_app.settings_probes import list_models, probe_connection
from paperseek_core.decision_client import SystemOneAdapter
from paperseek_core.key_pool import ApiKeyPool, KeyHealth, key_id, next_api_key, normalize_api_keys
from paperseek_core.model_http import keyed_request
from paperseek_core.sources.contracts import SourceSearchRequest
from paperseek_core.sources.openalex import OpenAlexSource
from paperseek_core.sources.http import AsyncHttpTransport
from paperseek_core.sources.pubmed import PubMedSource
from paperseek_core.sources.semantic_scholar import SemanticScholarSource
from paperseek_core.sources.wanfang import WanfangSource
from paperseek_core.sources.wos import WosSource
from paperseek_core.verification.web import search


class RotationTests(unittest.IsolatedAsyncioTestCase):
    async def test_401_quarantines_across_clients_and_rechecks_explicitly(self):
        state = KeyHealth()
        sent = []
        route = dict(provider="tavily", model="search", base_url="https://api.tavily.com")
        valid = False

        def respond(request):
            key = request.headers["authorization"].split()[1]
            sent.append(key)
            return httpx.Response(401 if key == "bad" and not valid else 200, json={"results": []})

        async def run(keys, **kwargs):
            async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as session:
                session.key_health = state
                return await search(session, route, keys, "example", **kwargs)

        await run("bad,left,right")
        self.assertEqual(sent, ["bad", "left"])
        await asyncio.gather(*(run("right,bad,left") for _ in range(10)))
        self.assertCountEqual(sent[2:], ["right", "left"] * 5)
        from paperseek_core.verification.web import SearchUnavailable
        with self.assertRaisesRegex(SearchUnavailable, "web_auth"):
            await run("bad")
        self.assertEqual(len(sent), 12)
        valid = True
        await run("bad", probe=True)
        await run("bad")
        self.assertEqual(sent[-2:], ["bad", "bad"])

    async def test_permission_denial_does_not_reject_credentials(self):
        for code, expected in (("invalid_api_key", 2), ("permission_denied", 1), ("model_not_found", 1)):
            state, calls = KeyHealth(), []
            def handle(req):
                calls.append(req.headers["authorization"])
                return httpx.Response(403, json={"error": {"code": code}}) if len(calls) == 1 else httpx.Response(200)
            async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
                await keyed_request(client, "GET", "https://example.org", keys="first,second", scope=code, health=state)
            self.assertEqual(len(calls), expected)
            self.assertEqual(state.status(key_id(code, "first"))[0], 403 if expected == 2 else 0)
            self.assertEqual(state.status(key_id("another", "first")), (0, 0))

    def test_google_permission_denial_needs_an_explicit_key_reason(self):
        from paperseek_core.http_retry import invalid_credential
        for reason in ("API_KEY_INVALID", "SERVICE_DISABLED"):
            body = {"error": {"code": 403, "details": [{"reason": reason}]}}
            self.assertEqual(invalid_credential(httpx.Response(403, json=body)), reason == "API_KEY_INVALID")

    async def test_rate_limit_moves_to_spare_without_sleep_and_expires(self):
        state, calls = KeyHealth(), []
        def handle(req):
            calls.append(req.headers["authorization"])
            return httpx.Response(429 if len(calls) == 1 else 200, headers={"Retry-After": "90"})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            with patch("paperseek_core.key_pool.time.time", return_value=100):
                r = await keyed_request(client, "GET", "https://example.org", keys="hot,cool", scope="rate", health=state)
                self.assertTrue(r.is_success)
                r = await keyed_request(client, "GET", "https://example.org", keys="hot", scope="rate", health=state)
                self.assertEqual(r.status_code, 429)
            with patch("paperseek_core.key_pool.time.time", return_value=191):
                await keyed_request(client, "GET", "https://example.org", keys="hot", scope="rate", health=state)
        self.assertEqual(calls, ["Bearer hot", "Bearer cool", "Bearer hot"])

    async def test_source_uses_the_replacement_for_both_pacing_and_wire_request(self):
        seen = []
        def handle(req):
            seen.append(req.url.params["api_key"])
            return httpx.Response(401 if len(seen) == 1 else 200, json={"results": [], "meta": {"count": 0}})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            state = KeyHealth()
            transport = AsyncHttpTransport(client=client, key_health=state)
            src = OpenAlexSource(transport=transport, api_key="old,new")
            for _ in range(3):
                await src.search(SourceSearchRequest(query="example"))
        self.assertEqual(seen, ["old", "new", "new", "new"])
        self.assertIsNone(ApiKeyPool("old", scope="openalex").request(state).next_key())
        self.assertNotIn("new", str(src.last_response_info))

    def test_normalization_and_concurrent_clients(self):
        keys = "one, two;one\r\nthree"
        self.assertEqual(normalize_api_keys(keys), "one,two,three")
        self.assertEqual(key_hint("long-enough,abc"), "")
        self.assertEqual(next_api_key("", "optional"), "")
        with ThreadPoolExecutor(max_workers=8) as threads:
            selected = list(threads.map(lambda _: next_api_key(keys, "shared"), range(300)))
        self.assertCountEqual(selected, ["one", "two", "three"] * 100)
        self.assertEqual(next_api_key(keys, "shared"), "one")
        self.assertEqual(next_api_key(keys, "another"), "one")
        self.assertEqual(next_api_key("one,new", "shared"), "one")
        self.assertEqual(next_api_key("one,two,three", "shared"), "two")

    async def test_source_and_decision_requests_receive_one_key(self):
        class Capture:
            async def request(self, *args, **kwargs):
                self.requested = kwargs
                raise StopAsyncIteration

        client = Capture()
        transport = AsyncHttpTransport(client=client, sleep=lambda _: asyncio.sleep(0))
        for adapter, field in [(OpenAlexSource, "api_key"), (PubMedSource, "api_key"),
                               (SemanticScholarSource, "x-api-key"), (WosSource, "X-ApiKey"),
                               (WanfangSource, "X-Ca-AppKey"), (SystemOneAdapter, "Authorization")]:
            for key in ("first", "second", "first"):
                with self.subTest(provider=adapter.__name__, key=key), self.assertRaises(StopAsyncIteration):
                    if adapter is SystemOneAdapter:
                        await adapter(transport, provider="typesafe", base_url="https://example.org",
                                      model="jev", api_key="first,second").score({}, {})
                    else:
                        await adapter(transport=transport, api_key="first,second").search(
                            SourceSearchRequest(query="test"))
                request = client.requested
                if field == "api_key":
                    self.assertEqual(request["params"][field], key)
                else:
                    self.assertEqual(request["headers"][field], ("Bearer " if field == "Authorization" else "") + key)

    async def test_catalog_probe_and_web_requests(self):
        observed = []

        def respond(request):
            observed.append(request.headers["Authorization"])
            return httpx.Response(200, json={"data": [{"id": "test"}], "results": []})

        def client(*_):
            return httpx.AsyncClient(transport=httpx.MockTransport(respond))

        keys = "key-1;key-2"
        route = dict(provider="openai", base_url="https://example.org", model="test", api_type="openai_chat")
        async with client() as session:
            for _ in range(2):
                await list_models(session, "llm", route, keys)
            for _ in range(2):
                await probe_connection("llm", route, keys, client_factory=client)
            tavily = dict(provider="tavily", base_url="https://api.tavily.com", model="search")
            await search(session, tavily, keys, "test", domains=())
            await asyncio.gather(*(search(session, tavily, keys, "test") for _ in range(4)))
        self.assertEqual(observed, ["Bearer key-1", "Bearer key-2"] * 4)
