from __future__ import annotations

from contextlib import closing, nullcontext
from pathlib import Path

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool

from paperseek_app.settings import requires_key, SettingsError
from paperseek_app.verification import VerificationRequest, register_verification_routes, verification_client, web_selection
from paperseek_community.composition import build_source, deployment_source_key
from paperseek_community.model_transport import create_http_client, is_loopback_model
from paperseek_community.persistence.sqlite_verification import SQLiteVerificationStore
from paperseek_community.settings import CommunityDeploymentSettings
from paperseek_community.workspace_settings import WorkspaceSettingsStore
from paperseek_core.execution import NEVER_CANCELLED
from paperseek_core.llm import HttpLLMAdapter
from paperseek_core.sources import AsyncHttpTransport
from paperseek_core.verification.engine import VerificationResult, title_sources, verify
from paperseek_core.verification.lookup import create_lookup
from paperseek_core.verification.web import SearchUnavailable, supplement


def register_community_verification(app: FastAPI, settings: CommunityDeploymentSettings,
                                    workspace: WorkspaceSettingsStore, database: Path) -> None:
    def history():
        store = SQLiteVerificationStore(database)
        try:
            yield store
        finally:
            store.close()

    def search_route(original):
        defaults = workspace.defaults(settings)
        connection = original.connection if original else defaults["search"]
        scope = original.scope if original else defaults["web_scope"]
        if not connection:
            raise SearchUnavailable()
        try:
            route, key = workspace.connection_secret(connection, "search")
        except SettingsError:
            raise SearchUnavailable() from None
        return web_selection("community", connection, route, scope, original), route, key

    def configuration(payload: VerificationRequest, original=None):
        route, model_key = {}, ""
        defaults = workspace.defaults(settings)
        if payload.supplement:
            selected, route, model_key = search_route(original)
            defaults["web_scope"] = selected.scope
        elif payload.use_model:
            connection = defaults["verification_llm"]
            if connection:
                route, model_key = workspace.connection_secret(connection, "llm")
            elif settings.llm_api_key or is_loopback_model(settings.llm_base_url):
                route = {"base_url": settings.llm_base_url, "api_type": settings.llm_api_type,
                         "model": settings.llm_model, "provider": "deployment" if settings.llm_api_key else "ollama"}
                model_key = settings.llm_api_key
        names = {"crossref", "pubmed", *title_sources(payload.reference)}
        if route:
            names.update({"wanfang", "openalex", "semanticscholar"})
        sources = {name: workspace.source_secret(name) for name in names if name not in {"nssd", "arxiv", "datacite"}}
        return workspace.proxy_policy(settings), sources, route, model_key, defaults["web_scope"]

    async def check(_: WorkspaceSettingsStore, payload: VerificationRequest, previous=None) -> VerificationResult:
        proxy, sources, route, model_key, scope = await run_in_threadpool(
            configuration, payload, previous.web_selection if previous else None)
        model_route, key = route, model_key
        if previous:
            model_route, key = {}, ""
            if payload.use_model:
                _, _, model_route, key, _ = await run_in_threadpool(
                    configuration, payload.model_copy(update={"supplement": False}))
        async with (
            verification_client(lambda: create_http_client([], proxy), proxy) as scholarly,
            create_http_client([route, model_route], proxy) if route or model_route else nullcontext() as client,
        ):
            transport = AsyncHttpTransport(client=scholarly)

            def source(name: str):
                key, contacts = sources.get(name, ("", {}))
                if name in {"wanfang", "semanticscholar"} and not (key or deployment_source_key(name, settings)):
                    return None
                return build_source(name, transport, key, wos_db="", contacts=contacts, settings=settings)

            llm = HttpLLMAdapter(
                client=client, cancellation=NEVER_CANCELLED, api_type=model_route["api_type"],
                base_url=model_route["base_url"], model=model_route["model"], api_key=key,
                require_api_key=requires_key("llm", model_route["provider"]),
            ) if model_route else None
            if previous:
                return await supplement(previous, client, route, model_key, create_lookup(source),
                                        restricted=scope == "academic", use_model=payload.use_model, llm=llm,
                                        doi_client=scholarly, contact_email=settings.contact_email)
            return await verify(payload.reference, create_lookup(source), use_model=payload.use_model, llm=llm,
                                doi_client=scholarly, publisher_client=client)

    register_verification_routes(app, lambda: workspace, check, history,
                                 resolve_web=lambda _, original: search_route(original)[0],
                                 job_store=lambda _: closing(SQLiteVerificationStore(database)))
