from __future__ import annotations

import csv
import io
import re
from itertools import chain, islice
from typing import Iterable
from zipfile import ZipFile

from bibtexparser import parse_string
from bibtexparser.middlewares import LatexDecodingMiddleware, NormalizeFieldKeys, RemoveEnclosingMiddleware
from bibtexparser.model import Entry, String
from openpyxl import load_workbook

from paperseek_core.models import CoreModel
from .parse import ARXIV, MAX_RAW, Reference, Style, clean, doi_value, ids, parse_line, year_of

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 500
MAX_COLUMNS = 64
ALIASES = {
    "citation": "citation reference references raw text 引文 参考文献 文献 引用 完整引文",
    "title": "title article_title 题名 标题 篇名 文献题名",
    "authors": "authors author 姓名 作者", "year": "year date 年 年份 出版年",
    "venue": "venue journal booktitle source 刊名 期刊 来源 会议",
    "doi": "doi", "pmid": "pmid", "arxiv": "arxiv arxiv_id eprint",
    "volume": "volume vol 卷", "issue": "issue number 期", "pages": "pages page 页码",
    "isbn": "isbn", "edition": "edition 版次", "publisher": "publisher 出版社 出版者",
    "kind": "type kind 类型", "url": "url link 链接",
}
HEADERS = {alias: key for key, names in ALIASES.items() for alias in names.split()}


class VerificationPreview(CoreModel):
    references: list[Reference]
    sheets: list[str]
    columns: list[str]


def structured(fields: dict[str, str], raw: str, row: int, style: Style) -> Reference:
    citation = fields.get("citation", "")
    base = parse_line(citation, row, style) if citation else Reference(row=row, raw=raw, style="structured")
    data = base.model_dump()
    for name in ("title", "authors", "venue", "kind", "volume", "issue", "pages", "key"):
        if fields.get(name):
            data[name] = fields[name]
    if (not data["kind"] and fields.get("isbn")) or base.model_copy(update=data).is_book:
        for name in ("publisher", "edition", "isbn"):
            if fields.get(name):
                data[name] = fields[name]
    if fields.get("year"):
        data["year"] = year_of(fields["year"])
    identifiers = ids(fields.get("url", ""))
    if fields.get("doi"):
        identifiers["doi"] = doi_value(fields["doi"]) or fields["doi"]
    if fields.get("arxiv"):
        token = fields["arxiv"]
        if ARXIV.fullmatch(token) or "arxiv" in token.lower():
            identifiers["arxiv"] = ids(token)["arxiv"] or token
    if fields.get("pmid"):
        identifiers["pmid"] = ids(fields["pmid"])["pmid"] or fields["pmid"]
    data.update({key: value for key, value in identifiers.items() if value})
    if not citation or fields.get("title"):
        data.update(style="structured", uncertain=False)
    return Reference.model_validate(data)


def _bibtex(text: str) -> Iterable[Reference]:
    blocks = list(re.finditer(r"(?im)^[ \t]*@([a-z]+)\s*[{(]", text))
    if not blocks:
        raise ValueError("invalid_bibtex")
    if len(blocks) > MAX_ROWS + 200:
        raise ValueError("invalid_count")
    macros: dict[str, str] = {}

    stack = [NormalizeFieldKeys(), RemoveEnclosingMiddleware(), LatexDecodingMiddleware()]

    line = 1
    previous = 0
    for index, start in enumerate(blocks):
        line += text.count("\n", previous, start.start())
        previous = start.start()
        raw = text[previous:blocks[index + 1].start() if index + 1 < len(blocks) else None].strip()
        if len(raw) > MAX_RAW:
            raise ValueError("long_field")
        kind = start[1].lower()
        if kind in ("preamble", "comment"):
            continue
        library = parse_string(raw, parse_stack=stack)
        if not library.blocks:
            raise ValueError("invalid_bibtex")
        for block in library.blocks:
            if isinstance(block, String):
                macros[block.key.lower()] = str(block.value)
                continue
            if not isinstance(block, Entry):
                if block.raw.lstrip().startswith("@"):
                    yield Reference(row=line, raw=block.raw, style="structured")
                continue
            enclosing = block.parser_metadata.get("removed_enclosing", {})
            values = {}
            for field in block.fields:
                token = str(field.value)
                if enclosing.get(field.key) == "no-enclosing":
                    token = macros.get(token.lower(), token)
                values[field.key] = clean(token)
            values["key"] = block.key
            values["kind"] = block.entry_type
            # A final "and others" is how BibTeX writes et al.
            authors = re.sub(r"\s+and\s+others$", " et al", values.get("author", ""), flags=re.I)
            values["authors"] = re.sub(r"\s+and\s+", "; ", authors, flags=re.I)
            values["year"] = values.get("year") or values.get("date", "")
            values["venue"] = values.get("journal") or values.get("journaltitle") or values.get("booktitle", "")
            values["issue"] = values.get("number", "")
            values["arxiv"] = values.get("eprint", "")
            yield structured(values, block.raw, line + block.start_line, "structured")


def _ris(text: str) -> Iterable[Reference]:
    mapping = {"TI": "title", "T1": "title", "AU": "authors", "A1": "authors", "PY": "year", "Y1": "year",
               "JO": "venue", "JF": "venue", "T2": "venue", "DO": "doi", "UR": "url", "VL": "volume",
               "IS": "issue", "SP": "pages", "TY": "kind", "SN": "isbn", "ET": "edition", "PB": "publisher"}
    fields: dict[str, str] = {}
    lines: list[str] = []
    start = 1
    for row, line in enumerate(text.splitlines(), 1):
        match = re.match(r"^([A-Z0-9]{2})\s+-\s*(.*)", line)
        if not match:
            continue
        tag, value = match.groups()
        if tag == "TY":
            if lines:
                raise ValueError("missing_ris_end")
            start = row
        lines.append(line)
        if tag == "ER":
            yield structured(fields, "\n".join(lines), start, "structured")
            lines, fields = [], {}
        elif tag == "EP":
            if value and fields.get("pages") and "-" not in fields["pages"]:
                fields["pages"] += "-" + value
        elif tag in mapping:
            key = mapping[tag]
            fields[key] = fields[key] + "; " + value if key == "authors" and key in fields else value
    if lines:
        raise ValueError("missing_ris_end")


def _table(rows: Iterable, style: Style, column: int, columns: list[str], *, csv_input: bool = False) -> Iterable[Reference]:
    records = iter(rows)
    first = next(records, ())
    if len(first) > MAX_COLUMNS:
        raise ValueError("oversized_table")
    headers = [HEADERS.get(clean(str(value)).lower().replace(" ", "_"), "") for value in first]
    has_header = any(key in {"citation", "title", "doi", "arxiv", "pmid", "url"} for key in headers)
    columns.extend(str(value or "")[:80] if has_header else str(index + 1) for index, value in enumerate(first))
    if not has_header:
        records = chain([first], records)
    for row, values in enumerate(records, 2 if has_header else 1):
        if row > 10000 or len(values) > MAX_COLUMNS:
            raise ValueError("oversized_table")
        cells = [str(value).strip() if value is not None else "" for value in values]
        if not any(cells):
            continue
        if column >= 0 or not has_header:
            selected = max(0, column)
            if csv_input and column < 0 and not has_header and len(cells) > 1:
                raw = ",".join(values).strip()
            else:
                raw = cells[selected] if selected < len(cells) else ""
            if raw:
                yield parse_line(raw, row, style)
            else:
                yield Reference(raw=" | ".join(cells), row=row, style="structured")
        else:
            fields = {key: value for key, value in zip(headers, cells, strict=False) if key and value}
            yield structured(fields, " | ".join(fields.values()) or " | ".join(cells), row, style)


def _xlsx(data: bytes, sheet: int, column: int, style: Style, sheets: list[str], columns: list[str]):
    with ZipFile(io.BytesIO(data)) as archive:
        files = archive.infolist()
        if len(files) > 512 or sum(item.file_size for item in files) > 24 * 1024 * 1024:
            raise ValueError("oversized_workbook")
        # Excel also stores printer settings and embedded objects as .bin files.
        if any(item.filename.lower().endswith("vbaproject.bin") or "externalLinks/" in item.filename for item in files):
            raise ValueError("external_workbook")
    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=False, keep_links=False)
    try:
        sheets.extend(workbook.sheetnames)
        if not 0 <= sheet < len(sheets):
            raise ValueError("missing_sheet")
        page = workbook[sheets[sheet]]
        if (page.max_column or 0) > MAX_COLUMNS or (page.max_row or 0) > 10000:
            raise ValueError("oversized_table")

        def values():
            for cells in page.iter_rows():
                if any(cell.data_type == "f" for cell in cells):
                    raise ValueError("formula_cell")
                yield [cell.value for cell in cells]
        yield from _table(values(), style, column, columns)
    finally:
        workbook.close()


def preview(data: bytes, format: str, style: Style = "auto", sheet: int = 0, column: int = -1) -> VerificationPreview:
    if len(data) > MAX_BYTES or not data or not -1 <= column < MAX_COLUMNS:
        raise ValueError("invalid_size")
    sheets: list[str] = []
    columns: list[str] = []
    rows: Iterable[Reference]
    if format == "xlsx":
        rows = _xlsx(data, sheet, column, style, sheets, columns)
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("gb18030")
        if "\x00" in text or text.count("\n") > 50000:
            raise ValueError("invalid_text")
        if format in {"bib", "bibtex"} or (format == "txt" and re.match(r"\s*@\w+\s*[{(]", text)):
            rows = _bibtex(text)
        elif format == "ris":
            rows = _ris(text)
        elif format in {"csv", "tsv"}:
            delimiter = "\t" if format == "tsv" else ","
            records = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
            rows = _table(records, style, column, columns, csv_input=format == "csv")
        elif format == "txt":
            rows = (parse_line(line, index, style) for index, line in enumerate(text.splitlines(), 1) if line.strip())
        else:
            raise ValueError("invalid_format")
    references = list(islice(rows, MAX_ROWS + 1))
    if not references or len(references) > MAX_ROWS:
        raise ValueError("invalid_count")
    return VerificationPreview(references=references, sheets=sheets, columns=columns)
