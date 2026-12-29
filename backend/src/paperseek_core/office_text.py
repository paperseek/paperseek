"""Short-lived, bounded Office text extraction worker. Input and output stay on pipes."""

from __future__ import annotations

import io
import json
import re
import sys

import docx
from docx.oxml.ns import qn
from openpyxl import load_workbook

from paperseek_core.attachments import (
    MAX_REFERENCE_CHARS, MAX_SPREADSHEET_COLS, MAX_SPREADSHEET_ROWS, MAX_SPREADSHEET_SHEETS,
)


def document_text(data: bytes, max_pages: int) -> tuple[str, list[str]]:
    # Word stores manual and last-rendered breaks, but no reliable pagination for flowing text.
    document = docx.Document(io.BytesIO(data))
    styles = {style.style_id: style for style in document.styles if hasattr(style, "font")}
    hidden_styles = set()
    for name, style in styles.items():
        seen = set()
        while style is not None and style.style_id not in seen:
            seen.add(style.style_id)
            if style.font.hidden:
                hidden_styles.add(name)
                break
            style = style.base_style
    warnings = ["layout_unavailable"]
    blocks = []
    page = 1
    for node in document.element.body.iter():
        if node.tag == qn("w:p"):
            blocks.append("\n")
            if node.xpath("./w:pPr/w:pageBreakBefore[not(@w:val='0' or @w:val='false')]"):
                page += 1
        elif node.tag == qn("w:lastRenderedPageBreak") or (
                node.tag == qn("w:br") and node.get(qn("w:type")) == "page"):
            page += 1
        elif node.tag == qn("w:t") and node.text:
            if page > max_pages:
                warnings.append("pages_truncated")
                break
            run = node.getparent()
            if run.xpath("./w:rPr/w:vanish[not(@w:val='0' or @w:val='false' or @w:val='off')]"):
                continue
            applied = run.xpath("./w:rPr/w:rStyle/@w:val | ancestor::w:p[1]/w:pPr/w:pStyle/@w:val")
            if not hidden_styles.intersection(applied):
                blocks.append(node.text)
        elif node.tag in (qn("w:tab"), qn("w:br")):
            blocks.append(" ")
    return "".join(blocks), warnings


def _blank_format(value, number_format: str) -> bool:
    # Excel custom sections are positive;negative;zero;text. Quoted and escaped
    # semicolons are literals. A missing text section still displays strings.
    if not number_format or ";" not in number_format:
        return False
    sections = re.sub(r'"[^"]*"|\\.', "x", number_format).split(";")
    if len(sections) == 4 and not any(sections):
        return True
    if isinstance(value, str):
        return len(sections) == 4 and not sections[3].strip()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        index = 1 if value < 0 else 2 if value == 0 and len(sections) >= 3 else 0
        return not sections[index].strip()
    return False


def spreadsheet_text(data: bytes) -> tuple[str, list[str]]:
    workbook = load_workbook(io.BytesIO(data), data_only=True, keep_links=False)
    try:
        visible = [sheet for sheet in workbook.worksheets if sheet.sheet_state == "visible"]
        clipped = len(visible) > MAX_SPREADSHEET_SHEETS
        sections = []
        for sheet in visible[:MAX_SPREADSHEET_SHEETS]:
            clipped |= sheet.max_row > MAX_SPREADSHEET_ROWS or sheet.max_column > MAX_SPREADSHEET_COLS
            hidden = set()
            for column in sheet.column_dimensions.values():
                if column.hidden:
                    column.reindex()
                    hidden.update(range(column.min, min(column.max, MAX_SPREADSHEET_COLS) + 1))
            rows = []
            for index, row in enumerate(sheet.iter_rows(max_row=min(sheet.max_row, MAX_SPREADSHEET_ROWS),
                    max_col=min(sheet.max_column, MAX_SPREADSHEET_COLS)), 1):
                if sheet.row_dimensions[index].hidden:
                    continue
                cells = []
                for col, cell in enumerate(row, 1):
                    value = cell.value
                    if col in hidden or value is None or _blank_format(value, cell.number_format):
                        continue
                    text = re.sub(r"\s+", " ", str(value)).strip()
                    if text:
                        clipped |= len(text) > MAX_REFERENCE_CHARS
                        cells.append(text[:MAX_REFERENCE_CHARS])
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                sections.append(f"[{sheet.title}]\n" + "\n".join(rows))
        return "\n\n".join(sections), ["table_truncated"] if clipped else []
    finally:
        workbook.close()


if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    result = spreadsheet_text(raw) if sys.argv[1] == "xlsx" else document_text(raw, int(sys.argv[2]))
    print(json.dumps(result, ensure_ascii=True))
