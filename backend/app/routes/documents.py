from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.schemas.document import (
    BatchUploadResponse,
    DocumentChunkOut,
    DocumentIndexIn,
    DocumentOut,
    DocumentSummaryOut,
    DocumentUpdateIn,
    RelatedDocumentOut,
    UploadResultItem,
)
from app.services.document_chunker import chunk_document_pages
from app.services.document_classifier import suggest_categories_for_document
from app.services.document_ingest import ingest_document_bytes
from app.services.document_parser import DocumentParseError, PageText
from app.services.embedding_service import embed_single_document
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.privacy_service import redact_sensitive_identifiers
from app.services.semantic_search import to_document_summary
from app.services.vector_store import cosine_similarity_scores, delete_document_embeddings, load_entity_matrix
from app.utils.dates import compute_validity_status
from app.utils.security import compute_normalized_text_hash, safe_resolve_under

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _to_document_out(doc: Document) -> DocumentOut:
    validity_status, days_left = compute_validity_status(doc.expiry_date)
    out = DocumentOut.model_validate(doc)
    out.validity_status = validity_status
    out.days_until_expiry = days_left
    return out


@router.post("/upload", response_model=UploadResultItem)
async def upload_document(
    file: UploadFile = File(...),
    display_name: Optional[str] = Form(default=None),
    document_category: Optional[str] = Form(default=None),
    local_only: bool = Form(default=False),
    grant_consent: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        doc, pii_findings, exact_dup = ingest_document_bytes(
            db,
            file.filename or "uploaded_document",
            content,
            display_name=display_name,
            document_category=document_category,
            local_only=local_only,
            grant_consent=grant_consent,
        )
        suggestions = suggest_categories_for_document(db, doc)
        return UploadResultItem(
            filename=file.filename or doc.original_filename,
            status="duplicate_detected" if exact_dup else doc.indexing_status,
            document=_to_document_out(doc),
            duplicate_of_id=exact_dup.id if exact_dup else None,
            duplicate_of_name=exact_dup.display_name if exact_dup else None,
            pii_findings=pii_findings,
            category_suggestions=suggestions,
        )
    except DocumentParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/upload-batch", response_model=BatchUploadResponse)
async def upload_documents_batch(
    files: List[UploadFile] = File(...),
    local_only: bool = Form(default=False),
    grant_consent: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    items: List[UploadResultItem] = []
    succeeded = 0
    failed = 0

    for f in files:
        try:
            content = await f.read()
            doc, pii_findings, exact_dup = ingest_document_bytes(
                db,
                f.filename or "document",
                content,
                local_only=local_only,
                grant_consent=grant_consent,
            )
            suggestions = suggest_categories_for_document(db, doc)
            items.append(
                UploadResultItem(
                    filename=f.filename or doc.original_filename,
                    status="duplicate_detected" if exact_dup else doc.indexing_status,
                    document=_to_document_out(doc),
                    duplicate_of_id=exact_dup.id if exact_dup else None,
                    duplicate_of_name=exact_dup.display_name if exact_dup else None,
                    pii_findings=pii_findings,
                    category_suggestions=suggestions,
                )
            )
            succeeded += 1
        except Exception as exc:
            db.rollback()
            failed += 1
            items.append(
                UploadResultItem(
                    filename=f.filename or "unknown",
                    status="failed",
                    error=str(exc),
                )
            )

    return BatchUploadResponse(
        total=len(files),
        succeeded=succeeded,
        failed=failed,
        items=items,
    )


@router.get("", response_model=List[DocumentSummaryOut])
def list_documents(
    category: Optional[str] = Query(default=None),
    document_type: Optional[str] = Query(default=None),
    file_type: Optional[str] = Query(default=None),
    indexing_status: Optional[str] = Query(default=None),
    favourite_only: bool = Query(default=False),
    q: Optional[str] = Query(default=None),
    date_from: Optional[dt.date] = Query(default=None),
    date_to: Optional[dt.date] = Query(default=None),
    sort_by: str = Query(default="created_desc"),
    db: Session = Depends(get_db),
):
    query = db.query(Document)
    if category:
        query = query.filter(Document.document_category == category)
    if document_type:
        query = query.filter(Document.document_type == document_type)
    if indexing_status:
        query = query.filter(Document.indexing_status == indexing_status)
    if favourite_only:
        query = query.filter(Document.is_favourite.is_(True))
    if date_from:
        query = query.filter(Document.issue_date >= date_from)
    if date_to:
        query = query.filter(Document.issue_date <= date_to)

    docs = query.all()

    if file_type:
        ft = file_type.lower().lstrip(".")
        docs = [d for d in docs if d.original_filename.lower().endswith(f".{ft}") or ft in d.mime_type.lower()]

    if q and q.strip():
        ql = q.strip().lower()
        docs = [
            d
            for d in docs
            if ql in d.display_name.lower()
            or ql in d.original_filename.lower()
            or ql in (d.document_type or "").lower()
            or ql in (d.issuer or "").lower()
            or ql in (d.extracted_text or "").lower()
        ]

    if sort_by == "name_asc":
        docs.sort(key=lambda d: d.display_name.lower())
    elif sort_by == "issue_desc":
        docs.sort(key=lambda d: d.issue_date or dt.date.min, reverse=True)
    elif sort_by == "issue_asc":
        docs.sort(key=lambda d: d.issue_date or dt.date.max)
    elif sort_by == "expiry_asc":
        docs.sort(key=lambda d: d.expiry_date or dt.date.max)
    else:
        docs.sort(key=lambda d: d.created_at, reverse=True)

    return [to_document_summary(d) for d in docs]


@router.get("/{document_id}")
def get_document_detail(document_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
    suggestions = suggest_categories_for_document(db, doc)
    return {
        "document": _to_document_out(doc),
        "chunks": [DocumentChunkOut.model_validate(c) for c in chunks],
        "category_suggestions": suggestions,
    }


@router.patch("/{document_id}", response_model=DocumentOut)
def update_document(
    document_id: str,
    payload: DocumentUpdateIn,
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    settings = get_settings()
    update_data = payload.model_dump(exclude_unset=True)
    text_changed = False

    for field_name, value in update_data.items():
        if field_name == "extracted_text" and value is not None and value != doc.extracted_text:
            text_changed = True
            doc.extracted_text = value
            redacted, _ = redact_sensitive_identifiers(value)
            doc.redacted_preview_text = redacted
            doc.normalized_text_hash = compute_normalized_text_hash(value)
        else:
            setattr(doc, field_name, value)

    if text_changed:
        # Rebuild chunks and mark stale embeddings for reindex
        old_chunk_ids = [c.id for c in doc.chunks]
        delete_document_embeddings(db, doc.id, old_chunk_ids)
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete(synchronize_session=False)
        new_chunks = chunk_document_pages(
            [PageText(page_number=1, text=doc.extracted_text)],
            fallback_text=doc.extracted_text,
            max_chars=settings.chunk_max_chars,
            overlap_chars=settings.chunk_overlap_chars,
        )
        for ch in new_chunks:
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
        if not doc.local_only:
            doc.indexing_status = "awaiting_indexing_consent"
            doc.processing_error = None

    if update_data.get("local_only") is True:
        chunk_ids = [c.id for c in doc.chunks]
        delete_document_embeddings(db, doc.id, chunk_ids)
        doc.indexing_consent = False
        doc.indexing_status = "local_only"

    db.commit()
    db.refresh(doc)
    return _to_document_out(doc)


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    settings = get_settings()
    chunk_ids = [c.id for c in doc.chunks]
    delete_document_embeddings(db, doc.id, chunk_ids)

    try:
        stored_path = safe_resolve_under(settings.documents_dir, doc.stored_filename)
        if stored_path.exists():
            stored_path.unlink()
    except ValueError:
        pass

    db.delete(doc)
    db.commit()
    return {"deleted": True, "document_id": document_id}


@router.get("/{document_id}/preview")
def preview_document_file(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    settings = get_settings()
    file_path = safe_resolve_under(settings.documents_dir, doc.stored_filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")

    return FileResponse(
        path=file_path,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'inline; filename="{doc.original_filename}"'},
    )


@router.get("/{document_id}/download")
def download_document_file(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    settings = get_settings()
    file_path = safe_resolve_under(settings.documents_dir, doc.stored_filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")

    return FileResponse(
        path=file_path,
        media_type=doc.mime_type,
        filename=doc.original_filename,
    )


@router.get("/{document_id}/related", response_model=List[RelatedDocumentOut])
def get_related_documents(
    document_id: str,
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    other_docs = db.query(Document).filter(Document.id != document_id).all()
    if not other_docs:
        return []
    other_map = {d.id: d for d in other_docs}

    client = Param2EmbeddingClient()
    model_id = client.settings.param_model_id or None
    sim_by_id: Dict[str, float] = {}

    target_ids, target_vec = load_entity_matrix(db, "document", entity_ids=[document_id], model_identifier=model_id)
    cand_ids, cand_mat = load_entity_matrix(db, "document", entity_ids=list(other_map.keys()), model_identifier=model_id)
    if target_vec is not None and cand_mat is not None and len(target_ids) == 1:
        scores = cosine_similarity_scores(cand_mat, target_vec[0])
        for cid, sc in zip(cand_ids, scores.tolist()):
            sim_by_id[cid] = float(sc)

    related: List[RelatedDocumentOut] = []
    for other in other_docs:
        signals: List[str] = []
        meta_bonus = 0.0
        if other.document_category == doc.document_category:
            signals.append(f"Same category: {doc.document_category}")
            meta_bonus += 0.12
        if doc.issuer and other.issuer and doc.issuer.lower() == other.issuer.lower():
            signals.append(f"Same issuer: {doc.issuer}")
            meta_bonus += 0.15
        if doc.owner_label and other.owner_label and doc.owner_label.lower() == other.owner_label.lower():
            signals.append(f"Same owner: {doc.owner_label}")
            meta_bonus += 0.08
        if doc.document_type and other.document_type and doc.document_type.split()[0].lower() == other.document_type.split()[0].lower():
            signals.append("Related document family")
            meta_bonus += 0.12

        sem_sim = sim_by_id.get(other.id)
        if sem_sim is not None:
            combined = sem_sim + (0.15 * meta_bonus)
            if sem_sim >= 0.35 or meta_bonus >= 0.20:
                if sem_sim >= 0.50:
                    signals.insert(0, f"Param 2 semantic similarity ({sem_sim:.2f})")
                related.append(
                    RelatedDocumentOut(
                        document=to_document_summary(other),
                        similarity_score=round(float(combined), 4),
                        shared_signals=signals,
                    )
                )
        elif meta_bonus >= 0.20:
            related.append(
                RelatedDocumentOut(
                    document=to_document_summary(other),
                    similarity_score=round(float(meta_bonus), 4),
                    shared_signals=signals,
                )
            )

    related.sort(key=lambda r: r.similarity_score, reverse=True)
    return related[:limit]


@router.post("/{document_id}/index", response_model=DocumentOut)
def index_document(
    document_id: str,
    payload: DocumentIndexIn,
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if payload.local_only:
        doc.local_only = True
        doc.indexing_consent = False
        doc.indexing_status = "local_only"
        db.commit()
        db.refresh(doc)
        return _to_document_out(doc)

    if not payload.consent_granted:
        doc.indexing_consent = False
        doc.indexing_status = "awaiting_indexing_consent"
        db.commit()
        db.refresh(doc)
        return _to_document_out(doc)

    doc.local_only = False
    doc.indexing_consent = True
    db.commit()

    client = Param2EmbeddingClient()
    try:
        embed_single_document(db, client, doc, edited_text=payload.edited_embedding_text)
    except Param2Error as exc:
        doc.indexing_status = "failed"
        doc.processing_error = str(exc)
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    db.refresh(doc)
    return _to_document_out(doc)


@router.post("/{document_id}/reindex", response_model=DocumentOut)
def reindex_document(document_id: str, db: Session = Depends(get_db)):
    return index_document(
        document_id,
        DocumentIndexIn(consent_granted=True, local_only=False),
        db=db,
    )


@router.get("/{document_id}/status")
def get_document_status(document_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {
        "document_id": doc.id,
        "indexing_status": doc.indexing_status,
        "processing_error": doc.processing_error,
        "indexing_consent": doc.indexing_consent,
        "local_only": doc.local_only,
        "chunk_count": len(doc.chunks),
    }
