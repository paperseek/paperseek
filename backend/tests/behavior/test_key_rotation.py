import asyncio
from concurrent.futures import ThreadPoolExecutor
import unittest

import httpx

from paperseek_app.settings import key_hint
from paperseek_app.settings_probes import list_models, probe_connection
from paperseek_core.decision_client import SystemOneAdapter
from paperseek_core.key_pool import next_api_key, normalize_api_keys
from paperseek_core.sources.contracts import SourceSearchRequest
from paperseek_core.sources.openalex import OpenAlexSource
from paperseek_core.sources.pubmed import PubMedSource
from paperseek_core.sources.semantic_scholar import SemanticScholarSource
from paperseek_core.sources.wanfang import WanfangSource
from paperseek_core.sources.wos import WosSource
from paperseek_core.verification.web import search


class RotationTests(unittest.IsolatedAsyncioTestCase):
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

        transport = Capture()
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
                request = transport.requested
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
