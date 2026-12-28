"""One native parse per process. Only a bounded excerpt crosses back to the API."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

from liteparse import LiteParse
from liteparse.types import ParseError, ParseTimeoutError

from paperseek_core.attachments import (
    AttachmentError, IMAGE_EXTENSIONS, MAX_ATTACHMENT_PAGES, PARSE_TIMEOUT_SECONDS,
    condense_reference_text, resolve_tessdata_config, sanitize_reference_text,
)


def _parse_with_liteparse(
    data: bytes,
    ext: str,
    *,
    max_pages: int = MAX_ATTACHMENT_PAGES,
    timeout: float = PARSE_TIMEOUT_SECONDS,
    tessdata_path: str | None = None,
) -> tuple[str, int, int, list[str]]:
    resolved_tessdata, ocr_lang = resolve_tessdata_config(tessdata_path)
    if not resolved_tessdata and ext in IMAGE_EXTENSIONS:
        raise AttachmentError("attachment_ocr_unavailable", "Image recognition needs local OCR language data.")
    kwargs: dict[str, object] = {
        "ocr_enabled": resolved_tessdata is not None,
        "ocr_backend": "tesseract",
        "ocr_language": ocr_lang,
        "ocr_failure_fatal": False,
        "continue_on_page_error": True,
        "max_pages": max_pages,
        "output_format": "text",
        "extract_images": False,
        "extract_screenshots": False,
        "keep_headers_footers": False,
        "quiet": True,
        "num_workers": 1,
        "pool_size": 1,
        "parse_timeout": timeout,
    }
    if resolved_tessdata:
        kwargs["tessdata_path"] = resolved_tessdata

    try:
        with LiteParse(**kwargs) as parser:
            if ext == "pdf":
                result = parser.parse(data)
            else:
                with tempfile.TemporaryDirectory(prefix="paperseek-parse-") as temp_dir:
                    staged = Path(temp_dir) / f"attachment.{ext}"
                    staged.write_bytes(data)
                    result = parser.parse(staged)
    except ParseTimeoutError as exc:
        raise AttachmentError("attachment_timeout", "Document parsing timed out.") from exc
    except ParseError as exc:
        detail = str(exc).lower()
        if "password" in detail or "encrypted" in detail:
            raise AttachmentError("attachment_encrypted", "Password-protected documents cannot be parsed.") from exc
        raise AttachmentError("attachment_unreadable", "Document could not be parsed.") from exc

    warnings: list[str] = []
    total_pages = max(int(result.total_pages or 0), len(result.pages))
    parsed_pages = len(result.pages)
    if total_pages > parsed_pages > 0:
        warnings.append("pages_truncated")
    if not resolved_tessdata and any(not (page.text or "").strip() for page in result.pages):
        warnings.append("ocr_unavailable")
    if result.page_errors:
        warnings.append("partial_page_errors")
    text = result.text or "\n\n".join(page.text for page in result.pages if page.text)
    if not sanitize_reference_text(text) and resolved_tessdata is None and (ext in IMAGE_EXTENSIONS or parsed_pages > 0):
        raise AttachmentError(
            "attachment_ocr_unavailable",
            "No extractable text was found. Scanned pages and images require Tesseract OCR language data (tessdata).",
        )
    return text, parsed_pages, total_pages, warnings


def main():
    ext, pages, timeout, tessdata, chars = sys.argv[1:]
    try:
        text, count, total, warnings = _parse_with_liteparse(
            sys.stdin.buffer.read(), ext, max_pages=int(pages), timeout=float(timeout), tessdata_path=tessdata or None,
        )
        excerpt, truncated = condense_reference_text(text, fmt=ext, max_chars=int(chars))
        output = [excerpt, count, total, warnings, truncated]
    except AttachmentError as exc:
        output = {"code": exc.code, "message": exc.message}
    print(json.dumps(output, ensure_ascii=True))


if __name__ == "__main__":
    main()
