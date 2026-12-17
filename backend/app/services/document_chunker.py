from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

from app.services.document_parser import PageText
from app.utils.security import compute_sha256_text


@dataclass
class ChunkSpec:
    chunk_index: int
    chunk_text: str
    page_number: int
    section_heading: Optional[str]
    character_start: int
    character_end: int
    content_hash: str


def _looks_like_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 95:
        return False
    if s.endswith((".", "!", "?", "।")):
        return False
    words = s.split()
    if 1 <= len(words) <= 10 and (s.isupper() or s.istitle() or s.endswith(":")):
        return True
    return False


def _split_sentences(text: str) -> List[str]:
    """Split text on sentence boundaries without breaking abbreviations unnecessarily."""
    parts = re.split(r"(?<=[.!?।])\s+|\n{2,}", text.strip())
    return [p.strip() for p in parts if p and p.strip()]


def build_document_representation(
    display_name: str,
    document_type: Optional[str],
    document_category: str,
    issuer: Optional[str],
    issue_date_str: Optional[str],
    headings: List[str],
    redacted_text: str,
    max_chars: int = 1200,
) -> str:
    """Construct concise document-level semantic representation from metadata, headings, and lead text."""
    header_parts = [f"Title: {display_name}"]
    if document_type:
        header_parts.append(f"Document Type: {document_type}")
    if document_category:
        header_parts.append(f"Category: {document_category}")
    if issuer:
        header_parts.append(f"Issuer: {issuer}")
    if issue_date_str:
        header_parts.append(f"Issue Date: {issue_date_str}")
    if headings:
        header_parts.append("Headings: " + "; ".join(headings[:6]))

    header = " | ".join(header_parts)
    snippet = (redacted_text or "").strip()
    remaining = max(200, max_chars - len(header) - 2)
    if len(snippet) > remaining:
        snippet = snippet[:remaining].rsplit(" ", 1)[0]
    if snippet:
        return f"{header}\n{snippet}"
    return header


def chunk_document_pages(
    pages: List[PageText],
    fallback_text: str = "",
    max_chars: int = 900,
    overlap_chars: int = 150,
) -> List[ChunkSpec]:
    """
    Create sentence-aware chunks across pages, preserving page number, section heading,
    character offsets, and content hash. Short documents stay a single chunk.
    """
    if not pages and fallback_text.strip():
        pages = [PageText(page_number=1, text=fallback_text.strip())]

    if not pages:
        return []

    combined_len = sum(len(p.text) for p in pages)
    if combined_len <= max_chars and fallback_text.strip():
        first_heading = None
        for line in fallback_text.splitlines():
            if _looks_like_heading(line):
                first_heading = line.strip().rstrip(":")
                break
        txt = fallback_text.strip()
        return [
            ChunkSpec(
                chunk_index=0,
                chunk_text=txt,
                page_number=pages[0].page_number if pages else 1,
                section_heading=first_heading,
                character_start=0,
                character_end=len(txt),
                content_hash=compute_sha256_text(txt),
            )
        ]

    chunks: List[ChunkSpec] = []
    global_offset = 0
    current_heading: Optional[str] = None

    for page in pages:
        page_text = (page.text or "").strip()
        if not page_text:
            continue

        # Detect headings per paragraph/line
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", page_text) if p.strip()]
        units: List[str] = []
        for para in paragraphs:
            lines = [ln.strip() for ln in para.splitlines() if ln.strip()]
            if lines and _looks_like_heading(lines[0]):
                current_heading = lines[0].rstrip(":")
            if len(para) <= max_chars:
                units.append(para)
            else:
                units.extend(_split_sentences(para))

        buffer = ""
        chunk_start = global_offset

        for unit in units:
            if not buffer:
                buffer = unit
                continue
            if len(buffer) + 1 + len(unit) <= max_chars:
                buffer = f"{buffer}\n{unit}"
            else:
                chunk_end = chunk_start + len(buffer)
                chunks.append(
                    ChunkSpec(
                        chunk_index=len(chunks),
                        chunk_text=buffer,
                        page_number=page.page_number,
                        section_heading=current_heading,
                        character_start=chunk_start,
                        character_end=chunk_end,
                        content_hash=compute_sha256_text(buffer),
                    )
                )
                overlap = buffer[-overlap_chars:] if overlap_chars > 0 and len(buffer) > overlap_chars else ""
                if overlap:
                    # Trim overlap to clean word boundary
                    space_idx = overlap.find(" ")
                    if space_idx != -1:
                        overlap = overlap[space_idx + 1 :]
                chunk_start = max(global_offset, chunk_end - len(overlap))
                buffer = f"{overlap}\n{unit}".strip() if overlap else unit

        if buffer:
            chunk_end = chunk_start + len(buffer)
            chunks.append(
                ChunkSpec(
                    chunk_index=len(chunks),
                    chunk_text=buffer,
                    page_number=page.page_number,
                    section_heading=current_heading,
                    character_start=chunk_start,
                    character_end=chunk_end,
                    content_hash=compute_sha256_text(buffer),
                )
            )

        global_offset += len(page_text) + 2

    return chunks
