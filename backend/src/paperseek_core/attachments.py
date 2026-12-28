"""Local document attachment parsing for search intent-recognition context."""

from __future__ import annotations

import io
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from time import monotonic
import json
from zipfile import BadZipFile, ZipFile

from liteparse import LiteParse
from liteparse.types import ParseError, ParseTimeoutError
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
    suffix = Path(cleaned).suffix
    if len(cleaned) > 200 and suffix[1:].lower() in SUPPORTED_EXTENSIONS:
        return cleaned[:200 - len(suffix)] + suffix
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
            if (any(item.flag_bits & 1 for item in entries) or "encryptioninfo" in names or "encryptedpackage" in names):
                raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
            manifest = next((item for item in entries if item.filename.lower() == "meta-inf/manifest.xml"), None)
            if manifest and b"encryption-data" in archive.read(manifest).replace(b"\x00", b"").lower():
                raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
            if any(name.endswith("vbaproject.bin") or "externallinks/" in name
                   or name.lstrip("./").startswith(("basic/", "scripts/")) for name in names):
                raise AttachmentError("attachment_oversized_archive", "Macros and external workbook links are not allowed.")
    except AttachmentError:
        raise
    except BadZipFile as exc:
        raise AttachmentError("attachment_unreadable", "The Office document archive is corrupted.") from exc


def _office_text(data: bytes, fmt: str, max_pages: int, timeout: float) -> tuple[str, list[str]]:
    """Give structured readers the same hard process deadline as the converters."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "paperseek_core.office_text", fmt, str(max_pages)],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, check=True,
        )
        text, warnings = json.loads(result.stdout)
        return text, warnings
    except subprocess.TimeoutExpired as exc:
        raise AttachmentError("attachment_timeout", "Document parsing timed out.") from exc
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise AttachmentError("attachment_unreadable", "Could not read the Office document.") from exc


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


def _is_encrypted_legacy_office(data: bytes) -> bool:
    """Detect OOXML EncryptedPackage and native Office 97-2003 OLE2 stream encryption flags."""
    if any(marker in data for marker in (
        b"EncryptedPackage", "EncryptedPackage".encode("utf-16-le"),
        b"CryptSession10Container", "CryptSession10Container".encode("utf-16-le"),
    )):
        return True
    if len(data) < 512 or data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return False
    try:
        sector_shift, mini_shift = struct.unpack_from("<HH", data, 30)
        if sector_shift not in (9, 12) or mini_shift != 6:
            return False
        sector_size = 1 << sector_shift
        first_dir_sid, _, mini_cutoff, first_minifat_sid, num_minifat = struct.unpack_from("<5I", data, 48)
        first_difat_sid, num_difat = struct.unpack_from("<II", data, 68)
        max_sid = (len(data) - 512) // sector_size
        if max_sid <= 0:
            return False

        def read_sector(sid: int) -> bytes:
            if sid < 0 or sid >= max_sid:
                return b""
            offset = 512 + sid * sector_size
            return data[offset:offset + sector_size]

        difat = [sid for sid in struct.unpack_from("<109I", data, 76) if sid < max_sid]
        difat_sid = first_difat_sid
        for _ in range(min(num_difat, 64)):
            sec = read_sector(difat_sid)
            if len(sec) < sector_size:
                break
            entries = struct.unpack_from(f"<{sector_size // 4}I", sec)
            difat.extend(s for s in entries[:-1] if s < max_sid)
            difat_sid = entries[-1]

        fat: list[int] = []
        for fat_sid in difat[:256]:
            sec = read_sector(fat_sid)
            if len(sec) == sector_size:
                fat.extend(struct.unpack_from(f"<{sector_size // 4}I", sec))

        def read_chain(start_sid: int, limit_bytes: int) -> bytes:
            out = bytearray()
            sid = start_sid
            seen: set[int] = set()
            while 0 <= sid < max_sid and sid not in seen and len(out) < limit_bytes:
                seen.add(sid)
                out.extend(read_sector(sid))
                sid = fat[sid] if sid < len(fat) else 0xFFFFFFFE
            return bytes(out[:limit_bytes])

        dir_bytes = read_chain(first_dir_sid, 64 * 1024)
        if len(dir_bytes) < 128:
            return False
        root_start_sid = struct.unpack_from("<I", dir_bytes, 116)[0]
        minifat_bytes = read_chain(first_minifat_sid, min(num_minifat, 64) * sector_size) if num_minifat else b""
        minifat = list(struct.unpack_from(f"<{len(minifat_bytes) // 4}I", minifat_bytes)) if len(minifat_bytes) >= 4 else []
        ministream = read_chain(root_start_sid, 256 * 1024) if minifat else b""

        def read_stream_head(start_sid: int, size: int, limit: int = 4096) -> bytes:
            target = min(size, limit)
            if target <= 0:
                return b""
            if size >= mini_cutoff or not minifat:
                return read_chain(start_sid, target)
            out = bytearray()
            msid = start_sid
            seen: set[int] = set()
            max_msid = len(ministream) // 64
            while 0 <= msid < max_msid and msid not in seen and len(out) < target:
                seen.add(msid)
                out.extend(ministream[msid * 64:(msid + 1) * 64])
                msid = minifat[msid] if msid < len(minifat) else 0xFFFFFFFE
            return bytes(out[:target])

        for offset in range(128, len(dir_bytes) - 127, 128):
            entry = dir_bytes[offset:offset + 128]
            name_len, obj_type = struct.unpack_from("<HB", entry, 64)
            if obj_type != 2 or not (2 <= name_len <= 64):
                continue
            name = entry[:name_len - 2].decode("utf-16-le", errors="ignore")
            start_sid, size_low = struct.unpack_from("<II", entry, 116)
            if name in {"EncryptedPackage", "CryptSession10Container"}:
                return True
            if name == "WordDocument":
                head = read_stream_head(start_sid, size_low, 32)
                if len(head) >= 12:
                    w_ident, _, _, _, _, flags = struct.unpack_from("<6H", head, 0)
                    if w_ident in (0xA5EC, 0xA5DC) and (flags & 0x0100):
                        return True
            elif name in {"Workbook", "Book"}:
                head = read_stream_head(start_sid, size_low, 4096)
                if len(head) >= 8 and struct.unpack_from("<H", head, 0)[0] in (0x0809, 0x0409, 0x0209, 0x0009):
                    pos = 0
                    while pos + 4 <= len(head):
                        rec_id, rec_len = struct.unpack_from("<HH", head, pos)
                        if rec_id == 0x002F:
                            return True
                        if rec_id in (0x000A, 0x0085):
                            break
                        pos += 4 + rec_len
            elif name == "Current User":
                head = read_stream_head(start_sid, size_low, 32)
                if len(head) >= 16:
                    _, rec_type, _ = struct.unpack_from("<HHI", head, 0)
                    _, token = struct.unpack_from("<II", head, 8)
                    if rec_type == 0x0FF6 and token == 0xF3D1C4DF:
                        return True
    except Exception:
        return False
    return False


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
        elif fmt in {"doc", "ppt", "xls"} and _is_encrypted_legacy_office(data):
            raise AttachmentError("attachment_encrypted", "Password-protected Office files cannot be parsed.")
        deadline = monotonic() + timeout

        def remaining():
            seconds = deadline - monotonic()
            if seconds <= 0:
                raise AttachmentError("attachment_timeout", "Document parsing timed out.")
            return seconds

        # Spreadsheet print layout clips populated cells. Read their logical values instead.
        soffice = None if fmt == "xlsx" else resolve_libreoffice_executable(libreoffice_path)
        if soffice is None and fmt not in {"docx", "xlsx"}:
            raise AttachmentError(
                "attachment_office_converter_missing",
                "LibreOffice is required to parse this Office format. Install LibreOffice or upload PDF/DOCX.",
            )
        if soffice is not None:
            try:
                reserve = min(3.0, timeout / 4) if fmt == "docx" else 0.0
                pdf_bytes = _convert_office_with_libreoffice(data, fmt, soffice, timeout=max(.01, remaining() - reserve))
                raw_text, page_count, total_pages, parse_warnings = _parse_with_liteparse(
                    pdf_bytes, "pdf", max_pages=max_pages, timeout=remaining(), tessdata_path=tessdata_path,
                )
            except AttachmentError as exc:
                if fmt != "docx" or exc.code in {"attachment_encrypted", "attachment_oversized_archive"}:
                    raise
                raw_text, parse_warnings = _office_text(data, fmt, max_pages, remaining())
        else:
            raw_text, parse_warnings = _office_text(data, fmt, max_pages, remaining())
        warnings.extend(parse_warnings)

    condensed, text_truncated = condense_reference_text(raw_text, fmt=fmt, max_chars=max_chars)
    if not condensed:
        raise AttachmentError("attachment_empty", "No readable text could be extracted from the attachment.")
    truncated = text_truncated or bool({"pages_truncated", "table_truncated", "partial_page_errors", "ocr_unavailable"} & set(warnings))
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
