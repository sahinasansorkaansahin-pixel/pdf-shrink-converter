import io
import os
import csv
import functions_framework
import pdfplumber
from docx import Document
from openpyxl import Workbook

MAX_PDF_BYTES = int(os.environ.get("MAX_PDF_BYTES", str(25 * 1024 * 1024)))  # 25 MB guard for Spark free tier


def _extract(request):
    """Returns (pages_text, tables) or raises ValueError."""
    data = request.get_data()
    if not data:
        raise ValueError("missing_pdf")
    if len(data) > MAX_PDF_BYTES:
        raise ValueError("pdf_too_large")
    pages_text = []
    tables = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            pages_text.append(page.extract_text() or "")
            tbls = page.extract_tables()
            if not tbls:
                tbls = page.extract_tables({
                    "vertical_strategy": "text",
                    "horizontal_strategy": "text",
                    "snap_tolerance": 4,
                    "intersection_tolerance": 8,
                })
            for tbl in tbls or []:
                tables.append(tbl)
    return pages_text, tables


def _text_fallback_table(pages_text):
    rows = []
    for t in pages_text:
        for line in t.split("\n"):
            line = line.strip()
            if line:
                rows.append([line])
    return [rows] if rows else []


def _csv_bytes(tables):
    out = io.StringIO()
    w = csv.writer(out)
    for ti, tbl in enumerate(tables):
        if ti > 0:
            w.writerow([])
        for row in tbl:
            w.writerow([(c or "").replace("\n", " ").strip() for c in row])
    return out.getvalue().encode("utf-8-sig")


def _txt_bytes(pages_text):
    parts = []
    for i, t in enumerate(pages_text, 1):
        parts.append(f"----- Page {i} -----\n{t}")
    return ("\n\n".join(parts)).encode("utf-8")


def _docx_bytes(pages_text, tables):
    doc = Document()
    doc.add_heading("PDF Extract", 0)
    ti = iter(tables)
    for i, t in enumerate(pages_text, 1):
        doc.add_heading(f"Page {i}", level=1)
        if t.strip():
            for para in t.split("\n"):
                doc.add_paragraph(para)
    return _save_docx(doc)


def _docx_with_tables(pages_text, tables):
    doc = Document()
    doc.add_heading("PDF Extract", 0)
    for i, t in enumerate(pages_text, 1):
        doc.add_heading(f"Page {i}", level=1)
        if t.strip():
            for para in t.split("\n"):
                doc.add_paragraph(para)
    for tbl in tables:
        if not tbl:
            continue
        rows = max(len(r) for r in tbl)
        t = doc.add_table(rows=len(tbl), cols=rows)
        for r, row in enumerate(tbl):
            for c, cell in enumerate(row or []):
                t.rows[r].cells[c].text = (cell or "").replace("\n", " ").strip()
    return _save_docx(doc)


def _save_docx(doc):
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _xlsx_bytes(tables):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tables"
    r = 1
    for ti, tbl in enumerate(tables):
        if ti > 0:
            r += 1
        for row in tbl:
            for c, cell in enumerate(row or []):
                ws.cell(row=r, column=c + 1, value=(cell or "").replace("\n", " ").strip())
            r += 1
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@functions_framework.http
def convert(request):
    fmt = (request.args.get("format") or "txt").lower()
    try:
        pages_text, tables = _extract(request)
    except ValueError as e:
        return (str(e), 400)
    except Exception as e:
        return (f"parse_error: {e}", 422)

    try:
        if fmt == "txt":
            body, ctype, ext = _txt_bytes(pages_text), "text/plain; charset=utf-8", "txt"
        elif fmt == "csv":
            body, ctype, ext = _csv_bytes(tables or _text_fallback_table(pages_text)), "text/csv; charset=utf-8", "csv"
        elif fmt == "docx":
            body, ctype, ext = _docx_with_tables(pages_text, tables), \
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"
        elif fmt == "xlsx":
            body, ctype, ext = _xlsx_bytes(tables or _text_fallback_table(pages_text)), \
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
        else:
            return ("unsupported_format", 400)
    except Exception as e:
        return (f"convert_error: {e}", 500)

    headers = {
        "Content-Type": ctype,
        "Content-Disposition": f'attachment; filename="converted.{ext}"',
        "Access-Control-Allow-Origin": "*",
    }
    return (body, 200, headers)
