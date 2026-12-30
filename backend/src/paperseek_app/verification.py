from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack, asynccontextmanager, nullcontext
from contextvars import ContextVar
from hashlib import sha256
from collections.abc import Callable, Awaitable
from typing import Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from paperseek_app.verification_history import (
    VerificationCreate, VerificationProgress, VerificationSummary, VerificationPlan, create_record, register_verification_history,
)
from paperseek_core.models import CoreModel
from paperseek_core.verification.engine import VerificationResult, WebSelection
from paperseek_core.verification.web import PageCache, SearchUnavailable, batch_pages
from paperseek_core.verification.imports import MAX_BYTES, MAX_ROWS, VerificationPreview, preview
from paperseek_core.verification.parse import Reference, Style


class VerificationRequest(CoreModel):
    reference: Reference
    use_model: bool = False
    supplement: bool = False
    record_id: UUID | None = None


class VerificationJob(VerificationCreate):
    record_id: UUID | None = None
    use_web: bool = False
    retry: bool = False
    confirm_web_change: bool = False
    serial: bool = False


def web_selection(mode, connection, route, scope, original=None):
    # Pin the endpoint without persisting URLs, query parameters or credentials.
    selected = WebSelection(mode=mode, connection=connection, provider=route["provider"], model=route["model"],
                            scope=scope, endpoint_hash=sha256(route["base_url"].encode()).hexdigest())
    if original and original != selected:
        raise SearchUnavailable("web_changed")
    return selected


def needs_web(result: VerificationResult) -> bool:
    if result.web or result.verdict in {"parse_failed", "identifier_only"}:
        return False
    best = result.candidates[0] if result.candidates else None
    return result.verdict != "verified" or bool(best and (best.missing or not (best.doi or best.arxiv or best.pmid)))


# Only fixed academic endpoints share a client. Models and arbitrary web URLs stay isolated.
_batch_clients: ContextVar[tuple[AsyncExitStack, dict] | None] = ContextVar("verification_clients", default=None)


@asynccontextmanager
async def verification_client(factory, key=None):
    batch = _batch_clients.get()
    if batch is None:
        async with factory() as client:
            yield client
        return
    stack, clients = batch
    if key not in clients:
        client = factory()
        stack.push_async_callback(client.aclose)
        clients[key] = client
    yield clients[key]


class VerificationJobs:
    """One task per saved batch in the API process. The database owns completed evidence."""

    def __init__(self):
        self.lifecycle = asyncio.Lock()
        self.owners: dict[str, str] = {}
        self.tasks: dict[str, asyncio.Task] = {}
        self.states: dict[str, VerificationProgress] = {}

    def progress(self, identity):
        state = self.states.get(identity)
        return state.model_copy(deep=True) if state else None

    def active(self, owner=""):
        return [key for key, user in self.owners.items() if user == owner and key in self.tasks]

    async def discard(self, identity):
        await self.pause(identity)
        self.states.pop(identity, None)
        self.owners.pop(identity, None)

    async def clear(self, owner=""):
        for key in [key for key, user in self.owners.items() if user == owner]:
            await self.discard(key)

    def start(self, identity, payload, run, owner):
        if identity in self.tasks:
            return
        self.owners[identity] = owner
        state = VerificationProgress(use_web=payload.use_web)
        self.states[identity] = state

        def finished(task):
            self.tasks.pop(identity, None)
            state.running = False
            state.active = None
            state.active_rows.clear()
            state.failed.sort()
            if not task.cancelled() and task.exception():
                state.error = state.error or "failedCheck"
            if task.cancelled() or state.error or state.failed:
                def expire():
                    if self.states.get(identity) is state:
                        self.states.pop(identity)
                        self.owners.pop(identity, None)
                asyncio.get_running_loop().call_later(86400, expire)
            else:
                self.states.pop(identity, None)
                self.owners.pop(identity, None)

        task = asyncio.create_task(run(state))
        self.tasks[identity] = task
        task.add_done_callback(finished)

    async def pause(self, identity):
        task = self.tasks.get(identity)
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def close(self):
        await asyncio.gather(*(self.pause(key) for key in list(self.tasks)))


def register_verification_routes(
    app: FastAPI, context: Callable, check: Callable[[Any, VerificationRequest], Awaitable[VerificationResult]],
    history: Callable, *, max_rows: int = MAX_ROWS, job_store: Callable = nullcontext,
    resolve_web: Callable | None = None, save_result: Callable | None = None,
    fixed_parallel: bool = False,
) -> None:
    jobs = app.state.verification_jobs = VerificationJobs()
    register_verification_history(app, history, max_rows)
    imports = asyncio.Semaphore(2)
    lookups = asyncio.Semaphore(8)

    @app.post("/api/v1/verification/preview", response_model=VerificationPreview, openapi_extra={
        "requestBody": {"required": True, "content": {"application/octet-stream": {
            "schema": {"type": "string", "format": "binary"},
        }}},
    })
    async def preview_references(
        request: Request, format: Literal["txt", "bib", "bibtex", "ris", "csv", "tsv", "xlsx"] = "txt",
        style: Style = "auto", sheet: int = 0, column: int = -1, account=Depends(context),
    ):
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > MAX_BYTES:
                return JSONResponse({"error": {"code": "invalid_size"}}, status_code=413)
            data.extend(chunk)
        async with imports:
            try:
                result = await run_in_threadpool(preview, bytes(data), format, style, sheet, column)
                if len(result.references) > max_rows:
                    raise ValueError("invalid_count")
                return result
            except Exception as exc:
                allowed = {"invalid_size", "formula_cell", "invalid_count", "oversized_table", "oversized_workbook",
                           "external_workbook", "long_field"}
                code = str(exc) if isinstance(exc, ValueError) and str(exc) in allowed else "invalid_references"
                return JSONResponse({"error": {"code": code}}, status_code=422)

    @app.post("/api/v1/verification/check", response_model=VerificationResult)
    async def check_reference(payload: VerificationRequest, account=Depends(context), store=Depends(history)):
        try:
            if not payload.record_id:
                return await checked(payload, account, store)
            identity = str(payload.record_id)
            async with jobs.lifecycle:
                record = await run_in_threadpool(store.get, identity)
                if not record or not await run_in_threadpool(store.matches, identity, payload.reference, payload.use_model):
                    raise HTTPException(404)
                if identity in jobs.tasks:
                    raise HTTPException(409, "verification_busy")
                selection = record._plan.selection
                if payload.supplement and resolve_web:
                    previous = await run_in_threadpool(store.result, identity, payload.reference.row)
                    if not previous:
                        raise HTTPException(409, "saved_result_required")
                    if previous.web:
                        return previous
                    original = selection or previous.web_selection
                    try:
                        selection = await run_in_threadpool(resolve_web, account, original)
                    except SearchUnavailable:
                        if original:
                            raise SearchUnavailable("web_changed") from None
                        raise
                    plan = record._plan.model_copy(update={"selection": selection, "use_web": True,
                        "pending": sorted(set(record._plan.pending) | {payload.reference.row})})
                    await run_in_threadpool(store.prepare, identity, plan)
                task = asyncio.create_task(checked(payload, account, store, selection=selection))
                jobs.tasks[identity] = task
                jobs.owners[identity] = getattr(store, "user_id", "")
            try:
                return await task
            except asyncio.CancelledError:
                raise HTTPException(409, "verification_cancelled") from None
            finally:
                if jobs.tasks.get(identity) is task:
                    jobs.tasks.pop(identity)
                    jobs.owners.pop(identity, None)
        except SearchUnavailable as exc:
            return JSONResponse({"error": {"code": exc.code}}, status_code=409 if exc.code == "web_changed" else 503)

    async def checked(payload, account, store, *, retry=False, selection=None, previous=None):
        async with lookups:
            if payload.record_id is None:
                if payload.supplement:
                    raise HTTPException(422, "saved_result_required")
                return await check(account, payload)
            identity = str(payload.record_id)
            if not await run_in_threadpool(store.matches, identity, payload.reference, payload.use_model):
                raise HTTPException(404)
            if payload.supplement:
                saved = await run_in_threadpool(store.result, identity, payload.reference.row)
                if not saved:
                    raise HTTPException(409, "saved_result_required")
                if saved.web and not (retry and saved.verdict == "inconclusive"):
                    return saved
                if selection:
                    saved = saved.model_copy(update={"web_selection": selection})
                result = await check(account, payload, saved)
            else:
                result = await check(account, payload)
                if previous and previous.web:
                    # A database-only retry has no new search evidence to replace the old one.
                    result = result.model_copy(update={"web": previous.web, "web_selection": previous.web_selection})
            if selection:
                result = result.model_copy(update={"web_selection": selection})
            if save_result:
                result = await run_in_threadpool(save_result, account, store, identity, payload.reference, result)
                if not result:
                    raise HTTPException(404)
            elif not await run_in_threadpool(store.save, identity, payload.reference, result):
                raise HTTPException(404)
            return result

    @app.post("/api/v1/verification/jobs", status_code=202)
    async def start_job(payload: VerificationJob, account=Depends(context), store=Depends(history)) -> VerificationSummary:
        if len(payload.references) > max_rows:
            raise HTTPException(422, "invalid_count")
        async with jobs.lifecycle:
            return await schedule(payload, account, store)

    async def schedule(payload, account, store):
        saved = {}
        edits = []
        plan = VerificationPlan()
        if payload.record_id:
            record = await run_in_threadpool(store.get, str(payload.record_id))
            if not record or record.use_model != payload.use_model or record.paper_count != len(payload.references):
                raise HTTPException(404)
            if record.id in jobs.tasks:
                return record
            plan = record._plan
            for row, ref in zip(record.rows, sorted(payload.references, key=lambda ref: ref.row), strict=True):
                if row.citation.row != ref.row or row.citation.raw != ref.raw:
                    raise HTTPException(409, "citation_changed")
                if row.result:
                    if ref != row.citation:
                        raise HTTPException(409, "citation_changed")
                    saved[ref.row] = row.result
                elif ref != row.citation:
                    edits.append(ref)

        selection = plan.selection
        if payload.use_web and resolve_web:
            # Validate before starting any work, including charging for a managed batch.
            originals = [r.web_selection for r in saved.values() if r.web or r.web_selection]
            if plan.selection:
                originals = [plan.selection]
            original = None if payload.confirm_web_change or not originals else originals[0]
            if originals and not payload.confirm_web_change and (not original or any(s != original for s in originals)):
                return JSONResponse({"error": {"code": "web_changed"}}, status_code=409)
            try:
                selection = await run_in_threadpool(resolve_web, account, original)
            except SearchUnavailable:
                code = "web_changed" if original else "web_unavailable"
                return JSONResponse({"error": {"code": code}}, status_code=409)
        if not payload.record_id:
            record = await run_in_threadpool(create_record, store, payload)

        resume = set(plan.pending) if plan.use_web else set()
        pending = {ref.row for ref in payload.references if ref.row not in saved or (
            payload.retry and saved[ref.row].verdict == "inconclusive") or (
            payload.use_web and (ref.row in resume or needs_web(saved[ref.row])))}
        plan = VerificationPlan(selection=selection, use_web=payload.use_web, pending=sorted(pending))
        if not await run_in_threadpool(store.prepare, record.id, plan, edits):
            raise HTTPException(404)

        async def run(state):
            # Each job runs in a fresh asyncio task. Never share fetched pages with another user or retry.
            batch_pages.set(PageCache())
            async with AsyncExitStack() as stack:
                _batch_clients.set((stack, {}))
                await process_rows(state)

        async def process_rows(state):
            # A request-scoped SQLite store is closed when the response is sent.
            with job_store(store) as worker:
                width = 1 if payload.serial and not fixed_parallel else 4
                groups = {}
                for ref in sorted(payload.references, key=lambda ref: ref.row):
                    key = ref.model_copy(update={"row": 0}).model_dump_json()
                    groups.setdefault(key, []).append(ref)

                # Resume from an existing result, preferring a row with web evidence.
                for group in groups.values():
                    group.sort(key=lambda r: (r.row not in saved, not (r.row in saved and saved[r.row].web)))
                by_row = {r.row: group for group in groups.values() for r in group}

                async def copy_result(ref, result):
                    # Only the original check settles credits. Copies keep their own row numbers.
                    for other in by_row[ref.row]:
                        if other.row == ref.row:
                            continue
                        reference = result.reference.model_copy(update={"row": other.row})
                        copied = result.model_copy(update={"reference": reference})
                        if saved.get(other.row) == copied:
                            continue
                        if not await run_in_threadpool(worker.save, record.id, other, copied):
                            raise HTTPException(404)
                        if other.row in state.failed:
                            state.failed.remove(other.row)

                async def phase(items, process):
                    # A worker takes the next item only after its previous row is saved.
                    queue = iter(items)

                    async def consume():
                        while group := next(queue, None):
                            for ref in group:
                                state.active_rows.append(ref.row)
                                state.active = state.active_rows[0]
                                try:
                                    result = await process(ref)
                                    if result:
                                        await copy_result(ref, result)
                                        break
                                finally:
                                    state.active_rows.remove(ref.row)
                                    state.active = state.active_rows[0] if state.active_rows else None

                    async with asyncio.TaskGroup() as tasks:
                        for _ in range(min(width, len(items))):
                            tasks.create_task(consume())

                targets = []

                async def base(ref):
                    result = saved.get(ref.row)
                    if not result or (payload.retry and result.verdict == "inconclusive" and (not payload.use_web or not result.web)):
                        item = VerificationRequest(record_id=record.id, reference=ref, use_model=payload.use_model)
                        try:
                            result = await checked(item, account, worker, selection=selection, previous=result)
                        except HTTPException:
                            raise
                        except Exception as exc:
                            if getattr(exc, "code", "") == "quota_exhausted":
                                state.error = "quota_exhausted"
                                raise
                            state.failed.append(ref.row)
                            return False  # A duplicate can still succeed after a transient failure.
                    if payload.use_web and (needs_web(result) or (
                            (payload.retry or ref.row in resume) and result.verdict == "inconclusive" and result.web)):
                        targets.append(ref)
                    return result

                await phase(groups.values(), base)
                targets.sort(key=lambda ref: ref.row)
                pending.intersection_update(ref.row for ref in targets)
                state.web_total = len(targets)
                # Each store removes a pending row in the transaction that saves its web evidence.
                await run_in_threadpool(worker.prepare, record.id, plan.model_copy(update={"pending": sorted(pending)}))

                async def web(ref):
                    item = VerificationRequest(record_id=record.id, reference=ref, use_model=payload.use_model, supplement=True)
                    result = None
                    try:
                        result = await checked(item, account, worker, retry=payload.retry or ref.row in resume, selection=selection)
                    except SearchUnavailable as exc:
                        state.error = exc.code
                        if exc.code not in {"web_no_call", "web_timeout", "web_response"}:
                            raise
                    except Exception as exc:
                        state.error = "quota_exhausted" if getattr(exc, "code", "") == "quota_exhausted" else "web_unavailable"
                        raise
                    state.web_current += 1
                    return result

                await phase([[ref] for ref in targets], web)

        jobs.start(record.id, payload, run, getattr(store, "user_id", ""))
        return record

    @app.post("/api/v1/verification/history/{identity}/pause", status_code=204)
    async def pause_job(identity: UUID, store=Depends(history)):
        if not await run_in_threadpool(store.get, str(identity)):
            raise HTTPException(404)
        await jobs.pause(str(identity))
