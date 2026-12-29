"""Shared saved-connection contracts and validation, independent of storage."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Literal
from urllib.parse import SplitResult, urlsplit

from pydantic import BaseModel, ConfigDict, Field

from paperseek_core.key_pool import normalize_api_keys, split_api_keys
from paperseek_core.verification.web import SEARCH_PROTOCOLS, SEARCH_ROUTES
from paperseek_app.configuration import (
    DECISION_ROUTE_DEFAULTS,
    EMBEDDING_ROUTE_DEFAULTS,
    LEGACY_EMBEDDING_ROUTE_DEFAULTS,
    LEGACY_LLM_ROUTE_DEFAULTS,
    LEGACY_RERANKER_ROUTE_DEFAULTS,
    LLM_ROUTE_DEFAULTS,
    RERANKER_ROUTE_DEFAULTS,
)

ConnectionKind = Literal["llm", "embedding", "reranker", "decision", "search"]
PreRankingMode = Literal["local_fusion", "embedding_rerank", "decision"]
ProxyScope = Literal["models", "ip_limited_sources", "other_sources"]
PROXY_SCOPE_DEFAULT: tuple[ProxyScope, ...] = ("models", "ip_limited_sources", "other_sources")
LLM_API_TYPES = ("openai_chat", "openai_responses", "anthropic_messages")
SOURCE_OPTIONS = {
    "openalex": ("openalex_email",),
    "crossref": ("crossref_email",),
    "pubmed": ("pubmed_tool", "pubmed_email"),
    "wos": ("wos_db",),
}


class SettingsError(ValueError):
    def __init__(self, code: str, status: int = 422) -> None:
        super().__init__(code)
        self.code = code
        self.status = status


class ConnectionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    kind: ConnectionKind
    provider: str = Field(min_length=1, max_length=64)
    api_type: str = Field(default="", max_length=64)
    base_url: str = Field(default="", max_length=2048)
    model: str = Field(default="", max_length=256)
    key_source: str = Field(default="", max_length=64)
    # None keeps the stored key only for the same provider and base URL. An empty string clears it.
    api_key: str | None = Field(default=None, max_length=4096, repr=False)


class ConnectionTestInput(ConnectionInput):
    id: str = Field(default="", max_length=64)


class DefaultsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search_llm: str | None = Field(default=None, max_length=64)
    verification_llm: str | None = Field(default=None, max_length=64)
    search: str | None = Field(default=None, max_length=64)
    web_mode: Literal["manual", "automatic"] | None = None
    web_scope: Literal["academic", "all"] | None = None
    review_llm: str | None = Field(default=None, max_length=64)
    pre_ranking: PreRankingMode | None = None
    embedding: str | None = Field(default=None, max_length=64)
    reranker: str | None = Field(default=None, max_length=64)
    decision: str | None = Field(default=None, max_length=64)
    source: str | None = Field(default=None, max_length=64)
    # Contact address sent to Unpaywall with each open-access lookup; empty turns the lookup off.
    unpaywall_email: str | None = Field(default=None, max_length=320, pattern=r"^$|^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SourceSettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    api_key: str | None = Field(default=None, max_length=4096, repr=False)
    options: dict[str, str] | None = None


class ProxySettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    # One proxy URL per line. None keeps the saved addresses; an empty string removes them.
    urls: str | None = Field(default=None, max_length=8192, repr=False)
    scope: list[ProxyScope] = Field(default_factory=lambda: list(PROXY_SCOPE_DEFAULT), max_length=3)


class TestOutput(BaseModel):
    status: Literal["untested", "ok", "failed"]
    latency_ms: int | None = None
    code: str = ""
    tested_at: str | None = None


class ProbeOutput(BaseModel):
    ok: bool
    latency_ms: int | None = None
    code: str = ""


class ConnectionOutput(BaseModel):
    id: str
    kind: ConnectionKind
    provider: str
    api_type: str
    base_url: str
    model: str
    has_key: bool
    key_source: str = ""
    # The key's last four characters, so a saved key can be recognised without revealing it.
    key_hint: str = ""
    requires_key: bool
    test: TestOutput
    created_at: str
    updated_at: str


class SourceSettingOutput(BaseModel):
    id: str
    has_key: bool
    key_origin: Literal["", "settings", "environment"]
    key_hint: str = ""
    usable: bool
    options: dict[str, str]
    test: TestOutput


class DefaultsOutput(BaseModel):
    search_llm: str
    review_llm: str
    verification_llm: str = ""
    search: str = ""
    web_mode: Literal["manual", "automatic"] = "manual"
    web_scope: Literal["academic", "all"] = "academic"
    pre_ranking: PreRankingMode
    embedding: str
    reranker: str
    decision: str
    source: str
    # None where the deployment sets the address itself and offers no setting.
    unpaywall_email: str | None = None


class ProxySettingsOutput(BaseModel):
    origin: Literal["", "settings", "environment"]
    # host:port of each saved proxy; user names and passwords are never returned.
    hosts: list[str]
    scope: list[ProxyScope]


class WorkspaceSettingsOutput(BaseModel):
    connections: list[ConnectionOutput]
    sources: list[SourceSettingOutput]
    defaults: DefaultsOutput
    proxy: ProxySettingsOutput | None = None


class SecretsClearOutput(BaseModel):
    connections: int
    source_keys: int
    proxies: int = 0



def can_reuse_search(row: Mapping) -> bool:
    """Only the original provider's native endpoint can use an LLM connection for web search."""
    if row["kind"] != "llm" or row["provider"] not in ("openai", "deepseek"):
        return False
    base = SEARCH_ROUTES[row["provider"]][1]
    return row["base_url"] == base or (row["provider"] == "deepseek" and row["base_url"] == base + "/v1")


def search_default(rows: Sequence, selected: str) -> str:
    dedicated = [str(row["id"]) for row in rows if row["kind"] == "search"]
    reusable = [str(row["id"]) for row in rows if can_reuse_search(row)]
    if selected in dedicated or selected in reusable:
        return selected
    if dedicated:
        return dedicated[0]
    return reusable[0] if len(reusable) == 1 else ""


def _legacy_provider_table(kind: str) -> Mapping[str, tuple[str, ...]]:
    tables: dict[str, Mapping[str, tuple[str, ...]]] = {
        "llm": LEGACY_LLM_ROUTE_DEFAULTS,
        "embedding": LEGACY_EMBEDDING_ROUTE_DEFAULTS,
        "reranker": LEGACY_RERANKER_ROUTE_DEFAULTS,
    }
    return tables.get(kind, {})


DEFAULT_KINDS: dict[str, ConnectionKind] = {
    "search_llm": "llm",
    "review_llm": "llm",
    "verification_llm": "llm",
    "search": "search",
    "embedding": "embedding",
    "reranker": "reranker",
    "decision": "decision",
}


def replace_connection_defaults(
    stored: dict[str, str],
    active: Mapping[str, str],
    rows: Sequence[Mapping],
    deleted: Mapping,
    replacement: str = "",
) -> bool:
    """Update stored defaults when deleting a connection; require a replacement only for same-kind roles."""
    connection_id = str(deleted["id"])
    kind = str(deleted["kind"])
    roles = [name for name, role_kind in DEFAULT_KINDS.items() if role_kind == kind and active.get(name) == connection_id]
    reused_search = kind == "llm" and active.get("search") == connection_id
    if not roles and not reused_search:
        return False
    candidates = {str(item["id"]): item for item in rows if str(item["id"]) != connection_id}
    if roles:
        others = {cid: item for cid, item in candidates.items() if item["kind"] == kind}
        valid = (
            {cid: item for cid, item in candidates.items() if item["kind"] == "search" or can_reuse_search(item)}
            if kind == "search" else others
        )
        if replacement:
            if replacement not in valid:
                raise SettingsError("connection_replacement_invalid")
        elif others:
            raise SettingsError("connection_in_use", 409)
        for name in roles:
            stored[name] = replacement
        if reused_search:
            chosen = others.get(replacement)
            if chosen and can_reuse_search(chosen):
                stored["search"] = replacement
            else:
                stored.pop("search", None)
        return True
    if replacement:
        chosen = candidates.get(replacement)
        if not chosen or not (chosen["kind"] == "search" or can_reuse_search(chosen)):
            raise SettingsError("connection_replacement_invalid")
        stored["search"] = replacement
    else:
        stored.pop("search", None)
    return True


def _provider_table(kind: str) -> Mapping[str, tuple[str, ...]]:
    tables: dict[str, Mapping[str, tuple[str, ...]]] = {
        "llm": LLM_ROUTE_DEFAULTS,
        "embedding": {key: value for key, value in EMBEDDING_ROUTE_DEFAULTS.items() if key != "local"},
        "reranker": {key: value for key, value in RERANKER_ROUTE_DEFAULTS.items() if key},
        "decision": DECISION_ROUTE_DEFAULTS,
        "search": SEARCH_ROUTES,
    }
    return tables[kind]


def parse_model_base_url(value: str) -> SplitResult | None:
    """Model addresses are stored in public run snapshots. Keep credentials out of them."""
    try:
        url = urlsplit(value)
        # urlsplit defers port validation until the port is read.
        if (url.scheme in {"http", "https"} and url.hostname and url.port != 0
                and url.username is None and not url.query and not url.fragment):
            return url
    except ValueError:
        pass
    return None


def normalize_route(kind: str, provider: str, api_type: str, base_url: str, model: str) -> dict[str, str]:
    """Fill provider presets and reject endpoints a run would refuse."""
    provider = provider.strip().lower()
    table = {**_legacy_provider_table(kind), **_provider_table(kind)}
    if provider not in table:
        raise SettingsError("connection_provider_unsupported")
    if kind == "llm":
        default_api_type, default_base_url, default_model = table[provider]
        api_type = api_type.strip().lower() or default_api_type
        if api_type not in LLM_API_TYPES:
            raise SettingsError("connection_api_type_unsupported")
    else:
        default_model, default_base_url = table[provider]
        api_type = ""
    route = {
        "provider": provider,
        "api_type": api_type,
        "base_url": (base_url.strip() or default_base_url).rstrip("/"),
        "model": model.strip() or default_model,
    }
    if parse_model_base_url(route["base_url"]) is None:
        raise SettingsError("connection_base_url_invalid")
    if kind == "search" and provider == "custom" and route["model"] not in SEARCH_PROTOCOLS:
        raise SettingsError("connection_api_type_unsupported")
    if kind == "search" and provider not in {"openai", "zhipu", "custom"}:
        route["model"] = "search"
    if not route["model"]:
        raise SettingsError("connection_model_required")
    return route


def key_hint(key: str) -> str:
    """Last four characters of a key long enough not to reveal it."""
    keys = split_api_keys(key)
    return keys[-1][-4:] if keys and len(keys[-1]) >= 8 else ""


def requires_key(kind: str, provider: str, model: str = "") -> bool:
    return provider != "ollama" and not (
        kind == "search" and (provider == "searxng" or (provider == "custom" and model == "searxng"))
    )

# An encrypted link takes the place of an API key. NUL cannot occur in an HTTP credential.
KEY_LINK = "\x00connection:"


def key_source(value: str) -> str:
    return value[len(KEY_LINK):] if value.startswith(KEY_LINK) else ""


def connection_value(request: ConnectionInput, retained: str = "") -> str:
    if request.key_source:
        if request.api_key or "\x00" in request.key_source:
            raise SettingsError("connection_key_required")
        return KEY_LINK + request.key_source
    if request.api_key is None:
        return retained
    if "\x00" in request.api_key:
        raise SettingsError("connection_key_required")
    return normalize_api_keys(request.api_key)


DUAL_SITE_ENDPOINTS: dict[str, dict[str, dict[str, str]]] = {
    "moonshot": {
        "cn": {"llm": "https://api.moonshot.cn/v1"},
        "intl": {"llm": "https://api.moonshot.ai/v1"},
    },
    "dashscope": {
        "cn": {
            "llm": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "embedding": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "reranker": "https://dashscope.aliyuncs.com/compatible-api/v1",
            "decision": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        },
        "intl": {
            "llm": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            "embedding": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            "reranker": "https://dashscope-intl.aliyuncs.com/compatible-api/v1",
            "decision": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        },
    },
    "zhipu": {
        "cn": {
            "llm": "https://open.bigmodel.cn/api/paas/v4",
            "embedding": "https://open.bigmodel.cn/api/paas/v4",
            "search": "https://open.bigmodel.cn/api/paas/v4",
        },
        "intl": {
            "llm": "https://api.z.ai/api/paas/v4",
            "embedding": "https://api.z.ai/api/paas/v4",
        },
    },
    "siliconflow": {
        "cn": {
            "llm": "https://api.siliconflow.cn/v1",
            "embedding": "https://api.siliconflow.cn/v1",
            "reranker": "https://api.siliconflow.cn/v1",
            "decision": "https://api.siliconflow.cn/v1",
        },
        "intl": {
            "llm": "https://api.siliconflow.com/v1",
            "embedding": "https://api.siliconflow.com/v1",
            "reranker": "https://api.siliconflow.com/v1",
        },
    },
    "volcengine": {
        "cn": {
            "llm": "https://ark.cn-beijing.volces.com/api/v3",
            "embedding": "https://ark.cn-beijing.volces.com/api/v3",
        },
        "intl": {
            "llm": "https://ark.ap-southeast.bytepluses.com/api/v3",
        },
    },
}


def official_endpoint_site(provider: str, role: str, base_url: str) -> str:
    """Identify the official regional site of an endpoint, or empty string for custom endpoints."""
    if provider in {"custom", "ollama", "searxng"}:
        return ""
    sites = DUAL_SITE_ENDPOINTS.get(provider)
    if sites:
        for site, by_role in sites.items():
            if by_role.get(role) == base_url:
                return site
        return ""
    defaults = {**_legacy_provider_table(role), **_provider_table(role)}.get(provider)
    if not defaults:
        return ""
    base = defaults[1]
    if base_url == base or (provider == "deepseek" and base_url == base + "/v1"):
        return "default"
    return ""


def resolve_connection_key(kind: str, route: Mapping, value: str,
                           lookup: Callable[[str], tuple[Mapping, str]]) -> str:
    """Resolve one hop in the same workspace. Validate both endpoints again on every use."""
    source = key_source(value)
    if not source:
        return value
    saved, secret = lookup(source)
    provider = str(route["provider"])
    route_site = official_endpoint_site(provider, kind, str(route["base_url"]))
    saved_site = (
        official_endpoint_site(provider, str(saved["kind"]), str(saved["base_url"]))
        if saved["provider"] == provider else ""
    )
    if not secret or key_source(secret) or not route_site or route_site != saved_site:
        raise SettingsError("connection_key_required")
    return secret
