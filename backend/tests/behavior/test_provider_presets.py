import json
import unittest

import httpx

from paperseek_app.configuration import DECISION_ROUTE_DEFAULTS
from paperseek_app.execution import CancellationScope
from paperseek_app.settings import _provider_table, normalize_route, requires_key
from paperseek_app.settings_probes import list_models
from paperseek_core.decision_client import SystemOneAdapter
from paperseek_core.decision_prompt import decision_question
from paperseek_core.models import PaperRecord
from paperseek_core.retrieval_clients import ExternalEmbeddingAdapter, rerank_request
from paperseek_core.sources.http import AsyncHttpTransport


class PresetsTest(unittest.IsolatedAsyncioTestCase):
    def test_new_defaults_are_ordered_and_local_keys_optional(self):
        for kind, count, first in (("llm", 16, "openai"), ("embedding", 12, "openai"),
                                   ("reranker", 8, "siliconflow"), ("decision", 9, "openrouter"),
                                   ("search", 9, "tavily")):
            providers = list(_provider_table(kind))
            self.assertEqual((len(providers), providers[0], providers[-1]), (count, first, "custom"))
            for name in providers[:-1]:
                base = "https://search.example" if name == "searxng" else ""
                route = normalize_route(kind, name, "", base, "")
                self.assertTrue(route["model"])
                self.assertEqual(requires_key(kind, name), name not in {"ollama", "searxng"})

    async def test_decision_adapters_restore_bibliographic_identifiers(self):
        key = "doi:10.1234/some.paper"
        for provider, (model, base) in DECISION_ROUTE_DEFAULTS.items():
            def handle(request):
                body = json.loads(request.content)
                dedicated = provider in {"google", "openrouter", "openai"}
                self.assertTrue(request.url.path.endswith("/decisions" if dedicated else "/systemone"))
                self.assertEqual("input" in body, provider in {"openai", "google"})
                if provider == "google":
                    self.assertEqual(request.headers["x-goog-api-key"], "test")
                if provider == "ollama":
                    self.assertNotIn("authorization", request.headers)
                answer = {"type": "score", "score": 2.1, "confidence": 0.8}
                if provider == "openai":
                    item = body["questions"][0]
                    self.assertEqual(len(item["levels"]), 4)
                    answers = [dict(answer, name=item["name"])]
                else:
                    answers = {next(iter(body["questions"])): answer}
                return httpx.Response(200, json={"answers": answers})
            async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
                adapter = SystemOneAdapter(AsyncHttpTransport(client=client), provider=provider, model=model or "test",
                                           base_url=base or "https://other.example", api_key="" if provider == "ollama" else "test")
                result = await adapter.score({"question": "test"}, {key: decision_question(PaperRecord(uid="test", title="test"))})
                self.assertEqual(result.scores[key].score, 2.1)

    async def test_embeddings_use_query_and_document_modes(self):
        for provider, modes in (("nvidia", ["query", "passage"]), ("jina", ["retrieval.query", "retrieval.passage"]),
                                ("cohere", ["search_query", "search_document"]), ("voyage", ["query", "document"]),
                                ("ollama", [None])):
            seen = []
            def handle(request):
                body = json.loads(request.content)
                seen.append(body.get("input_type", body.get("task")))
                if provider == "cohere":
                    self.assertEqual(request.url.path, "/v2/embed")
                    return httpx.Response(200, json={"embeddings": {"float": [[1.0]]}})
                if provider == "ollama":
                    self.assertNotIn("authorization", request.headers)
                return httpx.Response(200, json={"data": [{"index": i, "embedding": [1.0]}
                                                           for i in range(len(body["input"]))]})
            async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
                route = normalize_route("embedding", provider, "", "", "")
                route.pop("api_type")
                adapter = ExternalEmbeddingAdapter(client, CancellationScope(), **route,
                                                   api_key="" if provider == "ollama" else "test")
                await adapter.embedding_scores("test", [PaperRecord(uid="test", title="test")])
                self.assertEqual(seen, modes)

    async def test_model_catalog_and_rerank_shapes(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={
                "data": [{"id": "auto"}, {"id": "b"}, {"id": "a"}]}))) as client:
            route = normalize_route("llm", "openai", "", "", "")
            self.assertEqual(await list_models(client, "llm", route, "key"), ["a", "b"])
        self.assertIn("top_k", rerank_request("voyage", "base", "id", "q", ["a"])[1])
        self.assertEqual(rerank_request("dashscope", "base", "id", "q", ["a"])[0], "base/reranks")
