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

    def test_retired_presets_remain_usable_for_saved_connections_and_runs(self):
        from paperseek_app.settings import replace_connection_defaults
        from paperseek_app.submission import RunSubmission, prepare_run_submission
        from paperseek_community.diagnostics import run_configuration_diagnostics
        from paperseek_community.settings import CommunityDeploymentSettings

        settings = CommunityDeploymentSettings.from_environment()
        for kind, provider, expected_base in (
            ("llm", "cstcloud", "https://uni-api.cstcloud.cn/v1"),
            ("embedding", "cstcloud", "https://uni-api.cstcloud.cn/v1"),
            ("reranker", "cstcloud", "https://uni-api.cstcloud.cn/v1"),
            ("embedding", "volcengine", "https://ark.cn-beijing.volces.com/api/v3"),
        ):
            self.assertNotIn(provider, _provider_table(kind))
            route = normalize_route(kind, provider, "", "", "custom-model")
            self.assertEqual((route["provider"], route["base_url"]), (provider, expected_base))

        submission = RunSubmission(
            question="citation verification",
            source="arxiv",
            llm={"provider": "cstcloud", "api_type": "openai_chat", "base_url": "https://uni-api.cstcloud.cn/v1", "model": "deepseek-v4-flash"},
            retrieval={
                "mode": "embedding_rerank",
                "embedding": {"provider": "volcengine", "base_url": "https://ark.cn-beijing.volces.com/api/v3", "model": "doubao-embedding"},
                "reranker": {"provider": "cstcloud", "base_url": "https://uni-api.cstcloud.cn/v1", "model": "qwen3-reranker:8b"},
            },
            credentials={"llm": {"api_key": "k1"}, "embedding": {"api_key": "k2"}, "reranker": {"api_key": "k3"}},
        )
        prepared = prepare_run_submission(submission, settings)
        self.assertEqual(prepared.config_snapshot["llm"]["provider"], "cstcloud")
        self.assertEqual(prepared.config_snapshot["retrieval"]["embedding"]["provider"], "volcengine")
        self.assertEqual(prepared.config_snapshot["retrieval"]["reranker"]["provider"], "cstcloud")
        diag = run_configuration_diagnostics(submission.model_dump(), settings)
        self.assertTrue(diag["ok"], diag)

        # Deleting a native LLM connection reused only for web search clears or switches search without 409/422.
        rows = [
            {"id": "c-openai", "kind": "llm", "provider": "openai", "base_url": "https://api.openai.com/v1"},
            {"id": "c-anth", "kind": "llm", "provider": "anthropic", "base_url": "https://api.anthropic.com"},
            {"id": "c-tavily", "kind": "search", "provider": "tavily", "base_url": "https://api.tavily.com"},
        ]
        stored = {"search_llm": "c-anth", "review_llm": "c-anth", "verification_llm": "c-anth", "search": "c-openai"}
        active = dict(stored)
        self.assertTrue(replace_connection_defaults(stored, active, rows, rows[0], ""))
        self.assertNotIn("search", stored)
        stored["search"] = "c-openai"
        self.assertTrue(replace_connection_defaults(stored, active, rows, rows[0], "c-tavily"))
        self.assertEqual(stored["search"], "c-tavily")

    def test_dual_site_key_reuse_is_isolated_by_regional_endpoint(self):
        from paperseek_app.configuration import resolve_llm_route
        from paperseek_app.settings import KEY_LINK, SettingsError, resolve_connection_key
        from paperseek_community.settings import CommunityDeploymentSettings

        defaults = CommunityDeploymentSettings.from_environment()
        for expected, url in (
            ("moonshot", "https://api.moonshot.ai/v1"),
            ("dashscope", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"),
            ("zhipu", "https://api.z.ai/api/paas/v4"),
            ("siliconflow", "https://api.siliconflow.com/v1"),
            ("volcengine", "https://ark.ap-southeast.bytepluses.com/api/v3"),
        ):
            self.assertEqual(resolve_llm_route(defaults, {"api_type": "openai_chat", "base_url": url})["provider"], expected)

        saved = {
            "dash-cn": ({"kind": "llm", "provider": "dashscope", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1"}, "sk-cn"),
            "dash-intl": ({"kind": "llm", "provider": "dashscope", "base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"}, "sk-intl"),
            "sf-intl": ({"kind": "llm", "provider": "siliconflow", "base_url": "https://api.siliconflow.com/v1"}, "sk-sf-intl"),
        }
        # Same international site reuses across LLM -> Reranker (even with compatible-api/v1) and Embedding.
        self.assertEqual(
            resolve_connection_key(
                "reranker",
                {"provider": "dashscope", "base_url": "https://dashscope-intl.aliyuncs.com/compatible-api/v1"},
                KEY_LINK + "dash-intl",
                saved.__getitem__,
            ),
            "sk-intl",
        )
        self.assertEqual(
            resolve_connection_key(
                "embedding",
                {"provider": "siliconflow", "base_url": "https://api.siliconflow.com/v1"},
                KEY_LINK + "sf-intl",
                saved.__getitem__,
            ),
            "sk-sf-intl",
        )
        # Cross-site (China <-> International) reuse is strictly rejected.
        for target_url, source_id in (
            ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "dash-cn"),
            ("https://dashscope.aliyuncs.com/compatible-api/v1", "dash-intl"),
            ("https://api.siliconflow.cn/v1", "sf-intl"),
        ):
            with self.assertRaises(SettingsError):
                resolve_connection_key(
                    "reranker" if "compatible-api" in target_url else "embedding",
                    {"provider": "dashscope" if "dashscope" in target_url else "siliconflow", "base_url": target_url},
                    KEY_LINK + source_id,
                    saved.__getitem__,
                )
