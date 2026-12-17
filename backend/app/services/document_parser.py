from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import fitz  # PyMuPDF
from docx import Document as DocxDocument

from app.utils.security import ALLOWED_EXTENSIONS


class DocumentParseError(Exception):
    """Raised when an uploaded file fails validation or cannot be safely parsed."""


@dataclass
class PageText:
    page_number: int
    text: str


@dataclass
class ParsedDocument:
    mime_type: str
    page_count: int
    pages: List[PageText]
    full_text: str
    detected_script: str
    manual_description_required: bool
    notice: Optional[str] = None


def detect_script(text: str) -> str:
    """Detect primary script among Latin, Telugu, Devanagari, or Mixed."""
    if not text:
        return "Unknown"
    telugu_count = len(re.findall(r"[\u0C00-\u0C7F]", text))
    devanagari_count = len(re.findall(r"[\u0900-\u097F]", text))
    latin_count = len(re.findall(r"[A-Za-z]", text))

    present = [
        name
        for name, cnt in (
            ("Telugu", telugu_count),
            ("Devanagari", devanagari_count),
            ("Latin", latin_count),
        )
        if cnt > 5
    ]
    if len(present) > 1:
        return "Mixed (" + "/".join(present) + ")"
    if telugu_count > max(devanagari_count, latin_count):
        return "Telugu"
    if devanagari_count > max(telugu_count, latin_count):
        return "Devanagari"
    if latin_count > 0:
        return "Latin"
    return "Unknown"


def clean_extracted_text(text: str) -> str:
    """Normalize line endings and excessive whitespace without destroying paragraph breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def validate_file_signature(ext: str, content: bytes) -> str:
    """Validate file extension and actual binary header signature, returning canonical MIME type."""
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentParseError(f"Unsupported file extension: {ext}")

    if ext == ".pdf":
        if not content.startswith(b"%PDF"):
            raise DocumentParseError("Invalid PDF file signature.")
        return "application/pdf"

    if ext == ".docx":
        if not content.startswith(b"PK\x03\x04"):
            raise DocumentParseError("Invalid DOCX archive signature.")
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    if ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise DocumentParseError("Invalid PNG image signature.")
        return "image/png"

    if ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            raise DocumentParseError("Invalid JPEG image signature.")
        return "image/jpeg"

    if ext == ".webp":
        if len(content) < 12 or content[:4] != b"RIFF" or content[8:12] != b"WEBP":
            raise DocumentParseError("Invalid WebP image signature.")
        return "image/webp"

    if ext in {".txt", ".csv"}:
        # Reject binary blobs disguised as text
        if b"\x00" in content[:4096]:
            raise DocumentParseError("Binary content is not allowed in text/CSV files.")
        try:
            content.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                content.decode("latin-1")
            except UnicodeDecodeError as exc:
                raise DocumentParseError("Text file encoding could not be decoded.") from exc
        return "text/csv" if ext == ".csv" else "text/plain"

    raise DocumentParseError(f"Unsupported extension: {ext}")


def parse_document_bytes(
    filename: str,
    content: bytes,
    max_file_size_mb: int = 25,
    max_pdf_pages: int = 120,
) -> ParsedDocument:
    """Validate and locally extract text from PDF, DOCX, TXT, CSV, or accept image attachment."""
    if not content:
        raise DocumentParseError("Uploaded file is empty.")

    max_bytes = max_file_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise DocumentParseError(f"File exceeds {max_file_size_mb} MB limit.")

    ext = Path(filename or "").suffix.lower()
    mime_type = validate_file_signature(ext, content)

    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        return ParsedDocument(
            mime_type=mime_type,
            page_count=1,
            pages=[],
            full_text="",
            detected_script="Unknown",
            manual_description_required=True,
            notice="Image attachment saved locally. Enter a searchable title and description (no OCR is used).",
        )

    if ext == ".pdf":
        return _parse_pdf(content, mime_type, max_pdf_pages)
    if ext == ".docx":
        return _parse_docx(content, mime_type)
    if ext == ".csv":
        return _parse_csv(content, mime_type)
    return _parse_txt(content, mime_type)


def _parse_pdf(content: bytes, mime_type: str, max_pdf_pages: int) -> ParsedDocument:
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentParseError(f"Could not open PDF document: {exc}") from exc

    try:
        page_count = len(doc)
        if page_count == 0:
            raise DocumentParseError("PDF contains zero pages.")
        if page_count > max_pdf_pages:
            raise DocumentParseError(f"PDF exceeds maximum limit of {max_pdf_pages} pages.")

        pages: List[PageText] = []
        for idx in range(page_count):
            raw_text = doc.load_page(idx).get_text("text") or ""
            cleaned = clean_extracted_text(raw_text)
            pages.append(PageText(page_number=idx + 1, text=cleaned))

        full_text = clean_extracted_text("\n\n".join(p.text for p in pages if p.text))
        readable_chars = len(re.findall(r"[A-Za-z0-9\u0900-\u097F\u0C00-\u0C7F]", full_text))

        if readable_chars < 20:
            return ParsedDocument(
                mime_type=mime_type,
                page_count=page_count,
                pages=pages,
                full_text=full_text,
                detected_script="Unknown",
                manual_description_required=True,
                notice="Scanned or image-only PDF detected (no readable embedded text). Please add a manual title, description, and category.",
            )

        return ParsedDocument(
            mime_type=mime_type,
            page_count=page_count,
            pages=pages,
            full_text=full_text,
            detected_script=detect_script(full_text),
            manual_description_required=False,
        )
    finally:
        doc.close()


def _parse_docx(content: bytes, mime_type: str) -> ParsedDocument:
    try:
        docx = DocxDocument(io.BytesIO(content))
    except Exception as exc:
        raise DocumentParseError(f"Could not parse DOCX file: {exc}") from exc

    parts: List[str] = []
    for para in docx.paragraphs:
        t = para.text.strip()
        if t:
            parts.append(t)

    for table in docx.tables:
        for row in table.rows:
            row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_vals:
                parts.append(" | ".join(row_vals))

    full_text = clean_extracted_text("\n".join(parts))
    if not full_text:
        return ParsedDocument(
            mime_type=mime_type,
            page_count=1,
            pages=[],
            full_text="",
            detected_script="Unknown",
            manual_description_required=True,
            notice="DOCX contains no readable text. Enter a manual description to make it searchable.",
        )

    return ParsedDocument(
        mime_type=mime_type,
        page_count=1,
        pages=[PageText(page_number=1, text=full_text)],
        full_text=full_text,
        detected_script=detect_script(full_text),
        manual_description_required=False,
    )


def _decode_text(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def _parse_txt(content: bytes, mime_type: str) -> ParsedDocument:
    full_text = clean_extracted_text(_decode_text(content))
    return ParsedDocument(
        mime_type=mime_type,
        page_count=1,
        pages=[PageText(page_number=1, text=full_text)],
        full_text=full_text,
        detected_script=detect_script(full_text),
        manual_description_required=(len(full_text) < 10),
    )


def _parse_csv(content: bytes, mime_type: str) -> ParsedDocument:
    raw = _decode_text(content)
    reader = csv.reader(io.StringIO(raw))
    lines = [" | ".join(cell.strip() for cell in row if cell.strip()) for row in reader]
    full_text = clean_extracted_text("\n".join(line for line in lines if line))
    return ParsedDocument(
        mime_type=mime_type,
        page_count=1,
        pages=[PageText(page_number=1, text=full_text)],
        full_text=full_text,
        detected_script=detect_script(full_text),
        manual_description_required=(len(full_text) < 10),
    )
