"""Connectivity checks preserve the deployment's transport and error boundary."""

import unittest

import httpx

from paperseek_app.settings_probes import probe_connection, probe_source
from paperseek_core.sources.contracts import SourceError
from paperseek_core.sources.wos import WosSource


class SettingsProbesTest(unittest.IsolatedAsyncioTestCase):
    async def test_model_probe_uses_the_supplied_egress_client(self):
        route = {"base_url": "https://model.example/v1", "model": "test", "api_type": "openai_chat"}
        seen = []

        def client_factory(routes):
            self.assertEqual(routes, [route])

            def handle(request):
                seen.append(str(request.url))
                self.assertEqual(request.headers["Authorization"], "Bearer fixture-secret")
                self.assertEqual(request.extensions["timeout"]["read"], 20)
                return httpx.Response(401)

            return httpx.AsyncClient(transport=httpx.MockTransport(handle))

        result = await probe_connection("llm", route, "fixture-secret", client_factory=client_factory)
        self.assertEqual(seen, ["https://model.example/v1/chat/completions"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "http_401")
        self.assertNotIn("fixture-secret", str(result))

    async def test_only_the_trustedrouter_probe_sends_the_app_name(self):
        for base_url, title in (("https://api.trustedrouter.com/v1", "PaperSeek"),
                                ("https://openrouter.ai/api/v1", None)):
            for kind, path in (("llm", "/chat/completions"), ("embedding", "/embeddings"), ("reranker", "/rerank")):
                with self.subTest(base_url=base_url, kind=kind):
                    seen = []

                    def handle(request):
                        seen.append((str(request.url), request.headers.get("X-Title")))
                        return httpx.Response(200)

                    route = {"provider": "", "base_url": base_url, "api_type": "openai_chat", "model": "test"}
                    result = await probe_connection(kind, route, "fixture-secret", client_factory=lambda _routes:
                                                    httpx.AsyncClient(transport=httpx.MockTransport(handle)))
                    self.assertTrue(result["ok"])
                    self.assertEqual(seen, [(base_url + path, title)])

    async def test_ollama_probe_uses_the_model_client_timeout_including_on_retry(self):
        route = {"provider": "ollama", "base_url": "http://ollama.local:11434/v1",
                 "api_type": "openai_responses", "model": "gpt-oss:120b"}
        timeout = httpx.Timeout(connect=10, read=180, write=30, pool=10)
        observed = []

        def handle(request):
            observed.append(request.extensions["timeout"])
            self.assertNotIn("authorization", request.headers)
            return httpx.Response(422 if len(observed) == 1 else 200)

        result = await probe_connection("llm", route, "", client_factory=lambda _routes:
                                        httpx.AsyncClient(transport=httpx.MockTransport(handle), timeout=timeout))
        self.assertTrue(result["ok"])
        self.assertEqual(observed, [timeout.as_dict(), timeout.as_dict()])

    async def test_source_probe_uses_the_supplied_adapter(self):
        requests = []

        class Source:
            async def search(self, request):
                requests.append(request)

        result = await probe_source(lambda _transport: Source())
        self.assertTrue(result["ok"])
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].limit, 1)
        self.assertEqual(requests[0].query, "machine learning")

    async def test_wos_probe_sends_a_field_tagged_query(self):
        params = []

        class Transport:
            async def request(self, _source, _method, _url, **kwargs):
                params.append(kwargs["params"])
                return httpx.Response(200, json={"metadata": {}, "hits": []}), {}

        result = await probe_source(lambda _transport: WosSource(transport=Transport(), api_key="fixture-wos-key"))
        self.assertTrue(result["ok"])
        self.assertEqual(params[0]["q"], "TS=(machine learning)")

    async def test_source_probe_reports_failure_without_the_sensitive_message(self):
        class Source:
            async def search(self, _request):
                raise SourceError("fixture", "source unavailable with private key", status=401)

        result = await probe_source(lambda _transport: Source())
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "http_401")
        self.assertNotIn("private key", str(result))
