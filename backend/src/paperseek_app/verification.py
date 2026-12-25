from __future__ import annotations

import asyncio
from collections.abc import Callable, Awaitable
from typing import Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from paperseek_app.verification_history import register_verification_history
from paperseek_core.models import CoreModel
from paperseek_core.verification.engine import VerificationResult
from paperseek_core.verification.web import SearchUnavailable
from paperseek_core.verification.imports import MAX_BYTES, MAX_ROWS, VerificationPreview, preview
from paperseek_core.verification.parse import Reference, Style


class VerificationRequest(CoreModel):
    reference: Reference
    use_model: bool = False
    supplement: bool = False
    record_id: UUID | None = None


def register_verification_routes(
    app: FastAPI, context: Callable, check: Callable[[Any, VerificationRequest], Awaitable[VerificationResult]],
    history: Callable, *, max_rows: int = MAX_ROWS,
) -> None:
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
                if saved.web:
                    return saved
                try:
                    result = await check(account, payload, saved)
                except SearchUnavailable:
                    return JSONResponse({"error": {"code": "web_unavailable"}}, status_code=503)
            else:
                result = await check(account, payload)
            if not await run_in_threadpool(store.save, identity, payload.reference, result):
                raise HTTPException(404)
            return result
