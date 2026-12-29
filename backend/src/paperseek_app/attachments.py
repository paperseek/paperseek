"""Shared HTTP route for previewing and extracting search reference attachments."""

from __future__ import annotations

import asyncio
from uuid import uuid4
from collections.abc import Callable
from typing import Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from paperseek_app.api_schemas import ErrorOutput, ErrorResponse
from paperseek_core.attachments import (
    MAX_ATTACHMENT_BYTES,
    AttachmentError,
    AttachmentPreview,
    parse_search_attachment,
)


def _noop_context() -> None:
    return None


def register_run_attachment_route(
    app: FastAPI,
    *,
    context: Callable[..., Any] = _noop_context,
    max_bytes: int = MAX_ATTACHMENT_BYTES,
) -> None:
    parses = asyncio.Semaphore(2)

    def failure(code: str, message: str, status: int = 422):
        error = ErrorOutput(code=code, message=message, request_id=str(uuid4()))
        return JSONResponse(ErrorResponse(error=error).model_dump(), status_code=status)

    @app.post(
        "/api/v1/runs/attachment",
        response_model=AttachmentPreview,
        responses={408: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
                   422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/octet-stream": {
                        "schema": {"type": "string", "format": "binary"},
                    },
                },
            },
        },
    )
    async def preview_run_attachment(
        request: Request,
        filename: str = Query(default="", max_length=255),
        _account: Any = Depends(context),
    ):
        if parses.locked():
            return failure("attachment_busy", "Attachment processing is busy. Please retry shortly.", 429)
        async with parses:
            data = bytearray()
            try:
                async with asyncio.timeout(60):
                    async for chunk in request.stream():
                        if len(data) + len(chunk) > max_bytes:
                            return failure("attachment_too_large", "Attachment exceeds the 10 MB limit.", 413)
                        data.extend(chunk)
            except TimeoutError:
                return failure("attachment_timeout", "Attachment upload timed out.", 408)
            if await request.is_disconnected():
                return failure("attachment_cancelled", "Attachment upload cancelled.", 499)
            try:
                return await run_in_threadpool(parse_search_attachment, bytes(data), filename=filename, max_bytes=max_bytes)
            except AttachmentError as exc:
                return failure(exc.code, exc.message, 413 if exc.code == "attachment_too_large" else 422)
            except Exception:
                return failure("attachment_unreadable", "Attachment could not be parsed.")


__all__ = ["register_run_attachment_route"]
