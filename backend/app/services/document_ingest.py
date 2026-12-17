from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.services.document_chunker import chunk_document_pages
from app.services.document_classifier import suggest_categories_for_document
from app.services.document_parser import DocumentParseError, parse_document_bytes
from app.services.embedding_service import embed_single_document
from app.services.metadata_extractor import extract_deterministic_metadata
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.privacy_service import redact_sensitive_identifiers
from app.utils.security import (
    compute_normalized_text_hash,
    compute_sha256_bytes,
    generate_stored_filename,
    safe_resolve_under,
    sanitize_filename,
)


def ingest_document_bytes(
    db: Session,
    original_filename: str,
    content: bytes,
    *,
    display_name: Optional[str] = None,
    document_category: Optional[str] = None,
    document_type: Optional[str] = None,
    local_only: bool = False,
    grant_consent: bool = False,
    is_demo: bool = False,
    document_id: Optional[str] = None,
    client: Optional[Param2EmbeddingClient] = None,
) -> Tuple[Document, List[str], Optional[Document]]:
    """
    Execute the full local-first document processing pipeline:
    validate -> hash -> duplicate check -> safe save -> local extraction ->
    deterministic metadata -> sentence chunking -> PII masking -> optional consented Param 2 indexing.

    Returns (created_document, pii_findings, exact_duplicate_of).
    """
    settings = get_settings()
    clean_orig = sanitize_filename(original_filename)
    parsed = parse_document_bytes(
        clean_orig,
        content,
        max_file_size_mb=settings.max_file_size_mb,
        max_pdf_pages=settings.max_pdf_pages,
    )

    file_hash = compute_sha256_bytes(content)
    exact_dup = db.query(Document).filter(Document.file_hash == file_hash).first()

    stored_name = generate_stored_filename(clean_orig)
    target_path = safe_resolve_under(settings.documents_dir, stored_name)
    target_path.write_bytes(content)

    meta = extract_deterministic_metadata(clean_orig, parsed.full_text)
    redacted_text, pii_findings = redact_sensitive_identifiers(parsed.full_text)
    norm_text_hash = compute_normalized_text_hash(parsed.full_text) if parsed.full_text else None

    if parsed.manual_description_required:
        initial_status = "manual_description_required"
    elif local_only:
        initial_status = "local_only"
    elif grant_consent:
        initial_status = "awaiting_indexing_consent"
    else:
        initial_status = "awaiting_indexing_consent"

    doc_kwargs = dict(
        original_filename=clean_orig,
        display_name=display_name or Path(clean_orig).stem.replace("_", " "),
        stored_filename=stored_name,
        file_path=str(target_path),
        file_hash=file_hash,
        normalized_text_hash=norm_text_hash,
        file_size=len(content),
        mime_type=parsed.mime_type,
        page_count=parsed.page_count,
        document_category=document_category or meta.suggested_category or "Other",
        document_type=document_type or meta.document_type,
        extracted_text=parsed.full_text,
        redacted_preview_text=redacted_text,
        detected_script=parsed.detected_script,
        issue_date=meta.issue_date,
        expiry_date=meta.expiry_date,
        issuer=meta.issuer,
        owner_label=meta.owner_label,
        indexing_status=initial_status,
        processing_error=parsed.notice,
        indexing_consent=grant_consent and not local_only,
        local_only=local_only,
        is_demo=is_demo,
    )
    if document_id:
        doc_kwargs["id"] = document_id

    doc = Document(**doc_kwargs)
    db.add(doc)
    db.flush()

    chunks = chunk_document_pages(
        parsed.pages,
        fallback_text=parsed.full_text,
        max_chars=settings.chunk_max_chars,
        overlap_chars=settings.chunk_overlap_chars,
    )
    for ch in chunks:
        db.add(
            DocumentChunk(
                document_id=doc.id,
                chunk_index=ch.chunk_index,
                chunk_text=ch.chunk_text,
                page_number=ch.page_number,
                section_heading=ch.section_heading,
                character_start=ch.character_start,
                character_end=ch.character_end,
                content_hash=ch.content_hash,
            )
        )
    db.commit()
    db.refresh(doc)

    if grant_consent and not local_only and not parsed.manual_description_required:
        param_client = client or Param2EmbeddingClient()
        if param_client.is_configured() and param_client.spec_confirmed:
            try:
                embed_single_document(db, param_client, doc)
                # Refresh category suggestion with Param 2 if category wasn't explicitly set
                if not document_category:
                    suggestions = suggest_categories_for_document(db, doc, client=param_client)
                    if suggestions and suggestions[0].get("category") and not suggestions[0].get("ambiguous"):
                        doc.document_category = suggestions[0]["category"]
                        db.commit()
            except Param2Error as exc:
                doc.indexing_status = "failed"
                doc.processing_error = str(exc)
                db.commit()
        else:
            doc.indexing_status = "awaiting_indexing_consent"
            doc.processing_error = "Saved locally. Param 2 API indexing pending configuration."
            db.commit()

    db.refresh(doc)
    return doc, pii_findings, exact_dup
