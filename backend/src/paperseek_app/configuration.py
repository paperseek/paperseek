from __future__ import annotations

from typing import Literal, Protocol

from pydantic import ConfigDict
from typing_extensions import TypedDict


class ModelRouteSnapshot(TypedDict, total=False):
    provider: str
    api_type: str
    base_url: str
    model: str


PreRankingMode = Literal["local_fusion", "embedding_rerank", "decision"]


class RetrievalSnapshot(TypedDict, total=False):
    mode: PreRankingMode
    embedding: ModelRouteSnapshot
    reranker: ModelRouteSnapshot
    decision: ModelRouteSnapshot


class SourceContactsSnapshot(TypedDict, total=False):
    openalex_email: str
    crossref_email: str
    pubmed_email: str
    pubmed_tool: str


class RunConfigurationSnapshot(TypedDict, total=False):
    """Recorded fields stay optional so old history never gains invented defaults.

    Extensions preserve migration and Hosted metadata without weakening validation
    of the shared fields used by the execution and generated frontend contracts.
    """

    __pydantic_config__ = ConfigDict(extra="allow", strict=True)
    question: str
    reference_context: str
    reference_filename: str
    reference_truncated: bool
    reference_page_count: int
    reference_total_pages: int
    reference_warnings: list[str]
    source: str
    search_budget: str
    field_ids: list[str]
    field_hint: str
    citation_enabled: bool
    wos_db: str
    source_contacts: SourceContactsSnapshot
    llm: ModelRouteSnapshot
    retrieval: RetrievalSnapshot
    service_mode: str
    connection_id: str
    llm_model_pool: list[str]


LLM_ROUTE_DEFAULTS: dict[str, tuple[str, str, str]] = {
    "openai": ("openai_responses", "https://api.openai.com/v1", "gpt-6-luna"),
    "deepseek": ("openai_chat", "https://api.deepseek.com", "deepseek-flash"),
    "anthropic": ("anthropic_messages", "https://api.anthropic.com", "claude-haiku-5-5"),
    "google": ("openai_chat", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-3.8-flash"),
    "openrouter": ("openai_chat", "https://openrouter.ai/api/v1", "openai/gpt-6-luna"),
    "dashscope": ("openai_chat", "https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen3.8-flash"),
    "zhipu": ("openai_chat", "https://open.bigmodel.cn/api/paas/v4", "glm-5.3-flash"),
    "moonshot": ("openai_chat", "https://api.moonshot.cn/v1", "kimi-k2.6"),
    "siliconflow": ("openai_chat", "https://api.siliconflow.cn/v1", "deepseek-ai/DeepSeek-V4.1-Flash"),
    "modelscope": ("openai_chat", "https://api-inference.modelscope.cn/v1", "Qwen/Qwen3-235B-A22B-Instruct-2507"),
    "nvidia": ("openai_chat", "https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-lightning-30b-a3b"),
    "volcengine": ("openai_chat", "https://ark.cn-beijing.volces.com/api/v3", "doubao-seed-2-0-mini-260428"),
    "hunyuan": ("openai_chat", "https://tokenhub.tencentmaas.com/v1", "hunyuan-turbos-latest"),
    "qianfan": ("openai_chat", "https://qianfan.baidubce.com/v2", "ernie-5.0"),
    "ollama": ("openai_chat", "http://127.0.0.1:11434/v1", "qwen3:8b"),
    "custom": ("openai_chat", "", ""),
}
EMBEDDING_ROUTE_DEFAULTS: dict[str, tuple[str, str]] = {
    "local": ("", ""),
    "openai": ("text-embedding-3-small", "https://api.openai.com/v1"),
    "siliconflow": ("BAAI/bge-m3", "https://api.siliconflow.cn/v1"),
    "dashscope": ("text-embedding-v4", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
    "openrouter": ("openai/text-embedding-3-small", "https://openrouter.ai/api/v1"),
    "jina": ("jina-embeddings-v3", "https://api.jina.ai/v1"),
    "voyage": ("voyage-4-lite", "https://api.voyageai.com/v1"),
    "cohere": ("embed-v4.0", "https://api.cohere.com/v2"),
    "zhipu": ("embedding-3", "https://open.bigmodel.cn/api/paas/v4"),
    "modelscope": ("Qwen/Qwen3-Embedding-8B", "https://api-inference.modelscope.cn/v1"),
    "nvidia": ("nvidia/nemotron-3.5-embed-1b", "https://integrate.api.nvidia.com/v1"),
    "ollama": ("qwen3-embedding:0.6b", "http://127.0.0.1:11434/v1"),
    "custom": ("", ""),
}


RERANKER_ROUTE_DEFAULTS: dict[str, tuple[str, str]] = {
    "": ("", ""),
    "siliconflow": ("BAAI/bge-reranker-v2-m3", "https://api.siliconflow.cn/v1"),
    "cohere": ("rerank-v5.0-fast", "https://api.cohere.com/v2"),
    "jina": ("jina-reranker-v3.5", "https://api.jina.ai/v1"),
    "openrouter": ("cohere/rerank-5-fast", "https://openrouter.ai/api/v1"),
    "dashscope": ("qwen3-rerank", "https://dashscope.aliyuncs.com/compatible-api/v1"),
    "voyage": ("rerank-3-lite", "https://api.voyageai.com/v1"),
    "nvidia": ("nvidia/nemotron-3.5-rerank-8b", "https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking"),
    "custom": ("", ""),
}


LLM_PROVIDERS = frozenset(LLM_ROUTE_DEFAULTS)

LEGACY_LLM_ROUTE_DEFAULTS: dict[str, tuple[str, str, str]] = {
    "cstcloud": ("openai_chat", "https://uni-api.cstcloud.cn/v1", "deepseek-v4-flash"),
}
LEGACY_EMBEDDING_ROUTE_DEFAULTS: dict[str, tuple[str, str]] = {
    "cstcloud": ("qwen3-embedding:8b,bge-large-zh:latest", "https://uni-api.cstcloud.cn/v1"),
    "volcengine": ("", "https://ark.cn-beijing.volces.com/api/v3"),
}
LEGACY_RERANKER_ROUTE_DEFAULTS: dict[str, tuple[str, str]] = {
    "cstcloud": ("qwen3-reranker:8b", "https://uni-api.cstcloud.cn/v1"),
}
LLM_PROVIDERS = LLM_PROVIDERS | frozenset(LEGACY_LLM_ROUTE_DEFAULTS)

INTERNATIONAL_LLM_BASE_URLS: dict[str, str] = {
    "dashscope": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    "zhipu": "https://api.z.ai/api/paas/v4",
    "moonshot": "https://api.moonshot.ai/v1",
    "siliconflow": "https://api.siliconflow.com/v1",
    "volcengine": "https://ark.ap-southeast.bytepluses.com/api/v3",
}

DECISION_ROUTE_DEFAULTS: dict[str, tuple[str, str]] = {
    "openrouter": ("typesafe/jev-1.16", "https://openrouter.ai/api/v1"),
    "typesafe": ("jev-1.16.0", "https://api.typesafe.ai/v1"),
    "siliconflow": ("SemIf", "https://api.siliconflow.cn/v1"),
    "dashscope": ("decision-model", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
    "openai": ("gpt-6-luna", "https://api.openai.com/v1"),
    "google": ("gemini-decision-2", "https://generativelanguage.googleapis.com/v1beta"),
    "nvidia": ("nvidia/nemotron-3.5-decision-8b", "https://integrate.api.nvidia.com/v1"),
    "ollama": ("nimble", "http://127.0.0.1:11434/v1"),
    "custom": ("", ""),
}
DECISION_MODEL_OPTIONS = {
    "typesafe": ("jev-1.16.0", "jev-latest", "jev-1.13.0"),
    "siliconflow": ("SemIf", "Kev-4B", "diffusiongemma"),
}


class SubmissionDefaults(Protocol):
    """Non-secret defaults supplied by Community and Hosted deployments."""

    @property
    def llm_api_type(self) -> str: ...
    llm_base_url: str
    llm_model: str
    wos_db: str


def resolve_llm_route(defaults: SubmissionDefaults, requested: dict | None = None) -> dict[str, str]:
    requested = requested or {}
    provider = str(requested.get("provider") or "").strip().lower()
    requested_api_type = str(requested.get("api_type") or "").strip().lower()
    requested_base_url = str(requested.get("base_url") or "").strip().rstrip("/")
    requested_model = str(requested.get("model") or "").strip()
    if provider:
        default_api_type, default_base_url, default_model = (LEGACY_LLM_ROUTE_DEFAULTS | LLM_ROUTE_DEFAULTS).get(
            provider,
            (defaults.llm_api_type, defaults.llm_base_url, defaults.llm_model),
        )
        return {
            "provider": provider,
            "api_type": requested_api_type or default_api_type,
            "base_url": requested_base_url or default_base_url,
            "model": requested_model or default_model,
        }
    api_type = requested_api_type or defaults.llm_api_type
    base_url = requested_base_url or defaults.llm_base_url.rstrip("/")
    model = requested_model or defaults.llm_model
    inferred_provider = "custom"
    for name, provider_defaults in LLM_ROUTE_DEFAULTS.items():
        if provider_defaults[:2] == (api_type, base_url):
            inferred_provider = name
            break
    if inferred_provider == "custom":
        for name, intl_base_url in INTERNATIONAL_LLM_BASE_URLS.items():
            if (LLM_ROUTE_DEFAULTS[name][0], intl_base_url) == (api_type, base_url):
                inferred_provider = name
                break
    return {
        "provider": inferred_provider,
        "api_type": api_type,
        "base_url": base_url,
        "model": model,
    }


def normalize_wos_db(value: object, default: object = "WOS") -> str:
    selected = str(value or "").strip()
    if selected:
        return selected
    return str(default or "WOS").strip() or "WOS"
