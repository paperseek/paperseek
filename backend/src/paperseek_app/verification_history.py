"""Saved verification batches. Only the verifier writes evidence and verdicts."""
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Self
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, PrivateAttr, model_validator
from fastapi.concurrency import run_in_threadpool

from paperseek_core.models import CoreModel
from paperseek_core.verification.engine import VerificationResult, WebSelection
from paperseek_core.verification.imports import MAX_ROWS
from paperseek_core.verification.parse import Reference


class VerificationCreate(CoreModel):
    references: list[Reference] = Field(min_length=1, max_length=MAX_ROWS)
    use_model: bool = False

    @model_validator(mode="after")
    def distinct_rows(self) -> Self:
        if len({ref.row for ref in self.references}) != len(self.references):
            raise ValueError("Each reference needs a distinct row number.")
        return self


class VerificationRename(CoreModel):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S")


class VerificationSummary(CoreModel):
    id: str
    title: str
    created_at: datetime
    paper_count: int
    use_model: bool


class VerificationRow(CoreModel):
    citation: Reference
    result: VerificationResult | None = None


class VerificationProgress(BaseModel):
    running: bool = True
    active: int | None = None
    active_rows: list[int] = Field(default_factory=list)
    use_web: bool = False
    web_current: int = 0
    web_total: int = 0
    error: str = ""
    failed: list[int] = Field(default_factory=list)


class VerificationPlan(CoreModel):
    """Durable route consent and unfinished work, independent of row evidence."""
    selection: WebSelection | None = None
    use_web: bool = False
    pending: list[int] = []

    def completed(self, row: int) -> Self:
        return self.model_copy(update={"pending": [n for n in self.pending if n != row]})


class VerificationDetail(VerificationSummary):
    _plan: VerificationPlan = PrivateAttr(default_factory=VerificationPlan)
    rows: list[VerificationRow]
    progress: VerificationProgress | None = None


class VerificationPage(CoreModel):
    items: list[VerificationSummary]
    total_count: int
    next_offset: int | None


def create_record(store, payload: VerificationCreate) -> VerificationSummary:
    first = payload.references[0]
    title = (first.title.strip() or first.raw.strip() or str(first.row))[:200]
    record = VerificationSummary(id=str(uuid4()), title=title, created_at=datetime.now(UTC),
                                 paper_count=len(payload.references), use_model=payload.use_model)
    store.create(record, payload.references)
    return record


def register_verification_history(app: FastAPI, history: Callable, max_rows: int) -> None:
    path = "/api/v1/verification/history"

    @app.post(path)
    def save_verification(payload: VerificationCreate, store=Depends(history)) -> VerificationSummary:
        if len(payload.references) > max_rows:
            raise HTTPException(422, "invalid_count")
        return create_record(store, payload)

    @app.get(path)
    def list_verifications(query: Annotated[str, Query(max_length=200)] = "",
                           offset: Annotated[int, Query(ge=0)] = 0, store=Depends(history)) -> VerificationPage:
        items, total = store.list(query.strip(), offset, 25)
        end = offset + len(items)
        return VerificationPage(items=items, total_count=total, next_offset=end if end < total else None)

    @app.get(path + "/{identity}")
    def get_verification(identity: UUID, store=Depends(history)) -> VerificationDetail:
        progress = app.state.verification_jobs.progress(str(identity))
        record = store.get(str(identity))
        if record is None:
            raise HTTPException(404)
        if not progress and record._plan.use_web and record._plan.pending:
            progress = VerificationProgress(running=False, use_web=True, web_total=len(record._plan.pending))
        return record.model_copy(update={"progress": progress})

    @app.post(path + "/{identity}/assist", status_code=204)
    def enable_assistance(identity: UUID, store=Depends(history)):
        if not store.enable_assistance(str(identity)):
            raise HTTPException(404)

    @app.patch(path + "/{identity}", status_code=204)
    def rename_verification(identity: UUID, payload: VerificationRename, store=Depends(history)):
        if not store.rename(str(identity), payload.title.strip()):
            raise HTTPException(404)

    @app.delete(path + "/{identity}", status_code=204)
    async def delete_verification(identity: UUID, store=Depends(history)):
        jobs = app.state.verification_jobs
        async with jobs.lifecycle:
            key = str(identity)
            if not await run_in_threadpool(store.get, key):
                raise HTTPException(404)
            await jobs.discard(key)
            if not await run_in_threadpool(store.remove, key):
                raise HTTPException(404)
