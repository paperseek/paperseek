"""Local document attachment parsing for search intent-recognition context."""

from __future__ import annotations

import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Iterable
from zipfile import BadZipFile, ZipFile

import docx
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from liteparse import LiteParse
from liteparse.types import ParseError, ParseTimeoutError
from openpyxl import load_workbook
from pydantic import Field

from paperseek_core.models import CoreModel

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_ATTACHMENT_PAGES = 12
MAX_REFERENCE_CHARS = 8_000
PARSE_TIMEOUT_SECONDS = 25.0
MAX_OOXML_ENTRIES = 1024
MAX_OOXML_UNCOMPRESSED_BYTES = 48 * 1024 * 1024
MAX_SPREADSHEET_SHEETS = 5
MAX_SPREADSHEET_ROWS = 400
MAX_SPREADSHEET_COLS = 32

TEXT_EXTENSIONS = frozenset({
    "txt", "md", "markdown", "tex", "bib", "bibtex", "ris", "csv", "tsv",
})
IMAGE_EXTENSIONS = frozenset({
    "png", "jpg", "jpeg", "webp", "tif", "tiff", "bmp",
})
ZIP_OFFICE_EXTENSIONS = frozenset({
    "docx", "xlsx", "pptx", "odt", "odp", "ods",
})
LIBREOFFICE_ONLY_EXTENSIONS = frozenset({
    "doc", "pptx", "ppt", "xls", "odt", "odp", "ods", "rtf",
})
SUPPORTED_EXTENSIONS = (
    frozenset({"pdf", "docx", "xlsx"})
    | TEXT_EXTENSIONS
    | IMAGE_EXTENSIONS
    | LIBREOFFICE_ONLY_EXTENSIONS
)

_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_BIBLIOGRAPHY_HEADING_RE = re.compile(
    r"(?im)^\s*(?:#+\s*)?(?:\d+(?:\.\d+)*\.?\s+)?"
    r"(?:references|bibliography|works\s+cited|literature\s+cited|参考文献|引用文献)\s*$"
)


class AttachmentError(ValueError):
    """Typed validation or extraction error mapped to public API error codes."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class AttachmentPreview(CoreModel):
    filename: str
    format: str
    text: str
    char_count: int = Field(ge=0)
    page_count: int | None = Field(default=None, ge=0)
    total_pages: int | None = Field(default=None, ge=0)
    truncated: bool = False
    warnings: list[str] = Field(default_factory=list)


def sanitize_attachment_filename(filename: str) -> str:
    raw = str(filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = _CONTROL_RE.sub("", raw).strip()
    if not cleaned or cleaned in {".", ".."}:
        return "attachment"
    return cleaned[:200]


def detect_attachment_format(data: bytes, filename: str = "") -> str:
    clean_name = sanitize_attachment_filename(filename)
    ext = Path(clean_name).suffix.lower().lstrip(".")
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if data.startswith(b"BM") and ext == "bmp":
        return "bmp"
    if ext in SUPPORTED_EXTENSIONS:
        return "bib" if ext == "bibtex" else ("md" if ext == "markdown" else ext)
    raise AttachmentError(
        "attachment_unsupported_format",
        "Unsupported attachment format. Upload PDF, DOCX, PPTX, XLSX, TXT, MD, TeX, BibTeX, RIS, or an image.",
    )


def resolve_libreoffice_executable(configured_path: str | None = None) -> Path | None:
    explicit = (
        configured_path
        if configured_path is not None
        else os.environ.get("PAPERSEEK_LIBREOFFICE_PATH", "")
    ).strip()
    candidates: list[Path] = []
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_dir():
            names = ("soffice.exe", "soffice.com", "soffice", "libreoffice")
            candidates.extend(path / name for name in names)
        else:
            candidates.append(path)
    for binary in ("soffice", "libreoffice"):
        found = shutil.which(binary)
        if found:
            candidates.append(Path(found))
    if sys.platform == "win32":
        for env_name in ("PROGRAMFILES", "PROGRAMFILES(X86)"):
            root = os.environ.get(env_name, "").strip()
            if root:
                candidates.append(Path(root) / "LibreOffice" / "program" / "soffice.exe")
    elif sys.platform == "darwin":
        candidates.append(Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"))
    else:
        candidates.extend([
            Path("/usr/bin/soffice"),
            Path("/usr/bin/libreoffice"),
            Path("/usr/local/bin/soffice"),
            Path("/snap/bin/libreoffice"),
        ])
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate.resolve()
        except OSError:
            continue
    return None


def resolve_tessdata_config(configured_path: str | None = None) -> tuple[str | None, str]:
    explicit = (
        configured_path
        if configured_path is not None
        else os.environ.get("PAPERSEEK_TESSDATA_PATH", "")
    ).strip()
    env_prefix = os.environ.get("TESSDATA_PREFIX", "").strip()
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if env_prefix:
        prefix_path = Path(env_prefix).expanduser()
        candidates.extend([prefix_path, prefix_path / "tessdata"])
    candidates.extend([
        Path("/usr/share/tesseract-ocr/5/tessdata"),
        Path("/usr/share/tesseract-ocr/4.00/tessdata"),
        Path("/usr/share/tessdata"),
        Path("/opt/homebrew/share/tessdata"),
        Path("/usr/local/share/tessdata"),
        Path("C:/Program Files/Tesseract-OCR/tessdata"),
    ])
    for directory in candidates:
        try:
            if not directory.is_dir():
                continue
            has_eng = (directory / "eng.traineddata").is_file()
            has_chi = (directory / "chi_sim.traineddata").is_file()
            if has_eng and has_chi:
                return str(directory), "eng+chi_sim"
            if has_eng:
                return str(directory), "eng"
            if has_chi:
                return str(directory), "chi_sim"
        except OSError:
            continue
    return None, "eng"


def sanitize_reference_text(value: str) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
    text = _CONTROL_RE.sub(" ", text)
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.split("\n")]
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def condense_reference_text(
    raw_text: str,
    *,
    fmt: str = "",
    max_chars: int = MAX_REFERENCE_CHARS,
) -> tuple[str, bool]:
    cleaned = sanitize_reference_text(raw_text)
    if not cleaned:
        return "", False
    trimmed_bibliography = False
    if len(cleaned) > max_chars and fmt not in {"bib", "ris", "csv", "tsv", "xlsx"}:
        matches = list(_BIBLIOGRAPHY_HEADING_RE.finditer(cleaned))
        if matches and matches[-1].start() >= max(1200, int(len(cleaned) * 0.45)):
            candidate = cleaned[: matches[-1].start()].rstrip()
            if len(candidate) >= 800:
                cleaned = candidate
                trimmed_bibliography = True
    if len(cleaned) <= max_chars:
        return cleaned, trimmed_bibliography

    marker = "\n\n[...]\n\n"
    budget = max(200, max_chars - len(marker))
    head_budget = int(budget * 0.8)
    tail_budget = budget - head_budget
    head = _trim_boundary(cleaned[:head_budget], from_end=True)
    tail = _trim_boundary(cleaned[-tail_budget:], from_end=False) if tail_budget >= 200 else ""
    combined = f"{head}{marker}{tail}" if tail and tail not in head else head[:max_chars]
    return combined[:max_chars].strip(), True


def _trim_boundary(segment: str, *, from_end: bool) -> str:
    if len(segment) < 120:
        return segment.strip()
    if from_end:
        for sep in ("\n\n", "\n", "。", ". ", "; ", " "):
            idx = segment.rfind(sep)
            if idx >= int(len(segment) * 0.65):
                return segment[: idx + (1 if sep in {"。", ". "} else 0)].strip()
        return segment.strip()
    for sep in ("\n\n", "\n", "。", ". ", "; ", " "):
        idx = segment.find(sep)
        if 0 <= idx <= int(len(segment) * 0.35):
            return segment[idx + len(sep) :].strip()
    return segment.strip()


def _decode_plain_text(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise AttachmentError("attachment_unreadable", "Could not decode text attachment.") from exc
    else:
        if b"\x00" in data:
            raise AttachmentError("attachment_unreadable", "Binary content is not valid plain text.")
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = data.decode("gb18030")
            except UnicodeDecodeError as exc:
                raise AttachmentError("attachment_unreadable", "Could not decode text attachment.") from exc
    if "\x00" in text:
        raise AttachmentError("attachment_unreadable", "Binary content is not valid plain text.")
    return text


def _validate_zip_archive(data: bytes) -> None:
    if data.startswith(b"\xd0\xcf\x11\xe0"):
        raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_OOXML_ENTRIES:
                raise AttachmentError("attachment_oversized_archive", "Document archive contains too many entries.")
            total_size = sum(max(0, item.file_size) for item in entries)
            if total_size > MAX_OOXML_UNCOMPRESSED_BYTES:
                raise AttachmentError("attachment_oversized_archive", "Document archive exceeds uncompressed size limit.")
            names = {item.filename.lower() for item in entries}
            if "encryptioninfo" in names or "encryptedpackage" in names:
                raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
            if any(name.endswith("vbaproject.bin") or "externallinks/" in name for name in names):
                raise AttachmentError("attachment_oversized_archive", "Macros and external workbook links are not allowed.")
    except AttachmentError:
        raise
    except BadZipFile as exc:
        raise AttachmentError("attachment_unreadable", "The Office document archive is corrupted.") from exc


def _iter_docx_blocks(document: DocxDocument) -> Iterable[str]:
    body = document.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            text = DocxParagraph(child, document).text.strip()
            if text:
                yield text
        elif isinstance(child, CT_Tbl):
            table = DocxTable(child, document)
            for row in table.rows:
                cells: list[str] = []
                last_tc = None
                for cell in row.cells:
                    if cell._tc is last_tc:
                        continue
                    last_tc = cell._tc
                    value = re.sub(r"\s+", " ", cell.text).strip()
                    if value:
                        cells.append(value)
                if cells:
                    yield " | ".join(cells)


def _extract_docx_fallback(data: bytes) -> str:
    _validate_zip_archive(data)
    try:
        document = docx.Document(io.BytesIO(data))
        return "\n\n".join(_iter_docx_blocks(document))
    except AttachmentError:
        raise
    except Exception as exc:
        raise AttachmentError("attachment_unreadable", "Could not read DOCX content.") from exc


def _extract_xlsx_fallback(data: bytes) -> str:
    _validate_zip_archive(data)
    workbook = None
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
        sections: list[str] = []
        for sheet_name in workbook.sheetnames[:MAX_SPREADSHEET_SHEETS]:
            sheet = workbook[sheet_name]
            rows: list[str] = []
            for row_idx, values in enumerate(sheet.iter_rows(values_only=True), 1):
                if row_idx > MAX_SPREADSHEET_ROWS:
                    break
                cells = [
                    re.sub(r"\s+", " ", str(cell)).strip()[:300]
                    for cell in values[:MAX_SPREADSHEET_COLS]
                    if cell is not None and str(cell).strip()
                ]
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                sections.append(f"[{sheet_name}]\n" + "\n".join(rows))
        return "\n\n".join(sections)
    except AttachmentError:
        raise
    except Exception as exc:
        raise AttachmentError("attachment_unreadable", "Could not read spreadsheet content.") from exc
    finally:
        if workbook is not None:
            workbook.close()


def _convert_office_with_libreoffice(
    data: bytes,
    ext: str,
    soffice: Path,
    *,
    timeout: float = PARSE_TIMEOUT_SECONDS,
) -> bytes:
    with tempfile.TemporaryDirectory(prefix="paperseek-office-") as temp_dir:
        root = Path(temp_dir)
        source = root / f"attachment.{ext}"
        outdir = root / "out"
        profile = root / "profile"
        outdir.mkdir(mode=0o700, exist_ok=True)
        profile.mkdir(mode=0o700, exist_ok=True)
        source.write_bytes(data)
        cmd = [
            str(soffice),
            f"-env:UserInstallation={profile.as_uri()}",
            "--headless",
            "--nologo",
            "--nodefault",
            "--nofirststartwizard",
            "--nolockcheck",
            "--convert-to",
            "pdf",
            "--outdir",
            str(outdir),
            str(source),
        ]
        try:
            completed = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AttachmentError("attachment_timeout", "Office document conversion timed out.") from exc
        except OSError as exc:
            raise AttachmentError("attachment_office_converter_missing", "LibreOffice could not be started.") from exc
        pdfs = sorted(outdir.glob("*.pdf"))
        if completed.returncode != 0 or not pdfs:
            stderr = completed.stderr.decode("utf-8", errors="ignore").lower()
            if "password" in stderr or "encrypted" in stderr:
                raise AttachmentError("attachment_encrypted", "Password-protected documents cannot be parsed.")
            raise AttachmentError("attachment_unreadable", "LibreOffice could not convert the document.")
        return pdfs[0].read_bytes()


def _parse_with_liteparse(
    data: bytes,
    ext: str,
    *,
    max_pages: int = MAX_ATTACHMENT_PAGES,
    timeout: float = PARSE_TIMEOUT_SECONDS,
    tessdata_path: str | None = None,
) -> tuple[str, int, int, list[str]]:
    resolved_tessdata, ocr_lang = resolve_tessdata_config(tessdata_path)
    kwargs: dict[str, object] = {
        "ocr_enabled": True,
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
    if result.page_errors:
        warnings.append("partial_page_errors")
    text = result.text or "\n\n".join(page.text for page in result.pages if page.text)
    if not sanitize_reference_text(text) and resolved_tessdata is None and (ext in IMAGE_EXTENSIONS or parsed_pages > 0):
        raise AttachmentError(
            "attachment_ocr_unavailable",
            "No extractable text was found. Scanned pages and images require Tesseract OCR language data (tessdata).",
        )
    return text, parsed_pages, total_pages, warnings


def parse_search_attachment(
    data: bytes,
    *,
    filename: str = "",
    max_bytes: int = MAX_ATTACHMENT_BYTES,
    max_pages: int = MAX_ATTACHMENT_PAGES,
    max_chars: int = MAX_REFERENCE_CHARS,
    timeout: float = PARSE_TIMEOUT_SECONDS,
    libreoffice_path: str | None = None,
    tessdata_path: str | None = None,
) -> AttachmentPreview:
    if not data:
        raise AttachmentError("attachment_empty", "The uploaded attachment is empty.")
    if len(data) > max_bytes:
        raise AttachmentError("attachment_too_large", "The uploaded attachment exceeds the 10 MB limit.")

    clean_name = sanitize_attachment_filename(filename)
    fmt = detect_attachment_format(data, clean_name)
    warnings: list[str] = []
    page_count: int | None = None
    total_pages: int | None = None

    if fmt in TEXT_EXTENSIONS:
        raw_text = _decode_plain_text(data)
    elif fmt == "pdf" or fmt in IMAGE_EXTENSIONS:
        raw_text, page_count, total_pages, parse_warnings = _parse_with_liteparse(
            data,
            fmt,
            max_pages=max_pages,
            timeout=timeout,
            tessdata_path=tessdata_path,
        )
        warnings.extend(parse_warnings)
    else:
        if fmt in ZIP_OFFICE_EXTENSIONS:
            _validate_zip_archive(data)
        elif fmt in {"doc", "ppt", "xls"} and b"EncryptedPackage" in data[:8192]:
            raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
        soffice = resolve_libreoffice_executable(libreoffice_path)
        if soffice is not None:
            try:
                pdf_bytes = _convert_office_with_libreoffice(data, fmt, soffice, timeout=timeout)
                raw_text, page_count, total_pages, parse_warnings = _parse_with_liteparse(
                    pdf_bytes,
                    "pdf",
                    max_pages=max_pages,
                    timeout=timeout,
                    tessdata_path=tessdata_path,
                )
                warnings.extend(parse_warnings)
            except AttachmentError as exc:
                if fmt == "docx" and exc.code not in {"attachment_encrypted", "attachment_oversized_archive"}:
                    raw_text = _extract_docx_fallback(data)
                elif fmt == "xlsx" and exc.code not in {"attachment_encrypted", "attachment_oversized_archive"}:
                    raw_text = _extract_xlsx_fallback(data)
                else:
                    raise
        elif fmt == "docx":
            raw_text = _extract_docx_fallback(data)
        elif fmt == "xlsx":
            raw_text = _extract_xlsx_fallback(data)
        else:
            raise AttachmentError(
                "attachment_office_converter_missing",
                "LibreOffice is required to parse this Office format. Install LibreOffice or upload PDF/DOCX.",
            )

    condensed, text_truncated = condense_reference_text(raw_text, fmt=fmt, max_chars=max_chars)
    if not condensed:
        raise AttachmentError("attachment_empty", "No readable text could be extracted from the attachment.")
    truncated = bool(text_truncated or (total_pages is not None and page_count is not None and total_pages > page_count))
    return AttachmentPreview(
        filename=clean_name,
        format=fmt,
        text=condensed,
        char_count=len(condensed),
        page_count=page_count,
        total_pages=total_pages,
        truncated=truncated,
        warnings=list(dict.fromkeys(warnings)),
    )


__all__ = [
    "AttachmentError",
    "AttachmentPreview",
    "MAX_ATTACHMENT_BYTES",
    "MAX_ATTACHMENT_PAGES",
    "MAX_REFERENCE_CHARS",
    "PARSE_TIMEOUT_SECONDS",
    "condense_reference_text",
    "detect_attachment_format",
    "parse_search_attachment",
    "resolve_libreoffice_executable",
    "resolve_tessdata_config",
    "sanitize_attachment_filename",
    "sanitize_reference_text",
]
