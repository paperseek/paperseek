from __future__ import annotations

import asyncio
from collections.abc import Callable, Awaitable
from typing import Any, Literal

from fastapi import Depends, FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from paperseek_core.models import CoreModel
from paperseek_core.verification.engine import VerificationResult
from paperseek_core.verification.imports import MAX_BYTES, VerificationPreview, preview
from paperseek_core.verification.parse import Reference, Style


class VerificationRequest(CoreModel):
    reference: Reference
    use_model: bool = False


def register_verification_routes(
    app: FastAPI, context: Callable, check: Callable[[Any, VerificationRequest], Awaitable[VerificationResult]],
) -> None:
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
        async with imports:
            data = bytearray()
            async for chunk in request.stream():
                if len(data) + len(chunk) > MAX_BYTES:
                    return JSONResponse({"error": {"code": "invalid_size"}}, status_code=413)
                data.extend(chunk)
            try:
                return await run_in_threadpool(preview, bytes(data), format, style, sheet, column)
            except Exception as exc:
                allowed = {"invalid_size", "formula_cell", "invalid_count", "oversized_table", "oversized_workbook",
                           "external_workbook", "long_field", "too_many_columns"}
                code = str(exc) if isinstance(exc, ValueError) and str(exc) in allowed else "invalid_references"
                return JSONResponse({"error": {"code": code}}, status_code=422)

    @app.post("/api/v1/verification/check", response_model=VerificationResult)
    async def check_reference(payload: VerificationRequest, account=Depends(context)):
        async with lookups:
            return await check(account, payload)
