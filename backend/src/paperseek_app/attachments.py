"""Shared HTTP route for previewing and extracting search reference attachments."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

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

    @app.post(
        "/api/v1/runs/attachment",
        response_model=AttachmentPreview,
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
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > max_bytes:
                return JSONResponse(
                    {"error": {"code": "attachment_too_large", "message": "Attachment exceeds the 10 MB limit."}},
                    status_code=413,
                )
            data.extend(chunk)
        async with parses:
            try:
                return await run_in_threadpool(
                    parse_search_attachment,
                    bytes(data),
                    filename=filename,
                    max_bytes=max_bytes,
                )
            except AttachmentError as exc:
                status = 413 if exc.code == "attachment_too_large" else 422
                return JSONResponse(
                    {"error": {"code": exc.code, "message": exc.message}},
                    status_code=status,
                )
            except Exception:
                return JSONResponse(
                    {"error": {"code": "attachment_unreadable", "message": "Attachment could not be parsed."}},
                    status_code=422,
                )


__all__ = ["register_run_attachment_route"]
