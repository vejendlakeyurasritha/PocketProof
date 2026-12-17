from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentCategory
from app.models.task import Task
from app.services.document_chunker import build_document_representation
from app.services.param2_client import Param2EmbeddingClient
from app.services.vector_store import (
    cache_query_embedding,
    find_cached_embedding,
    get_cached_query_embedding,
    upsert_embedding,
)
from app.utils.security import compute_sha256_text


def get_or_embed_query(
    db: Session,
    client: Param2EmbeddingClient,
    query_text: str,
) -> np.ndarray:
    """Return cached Param 2 query vector or call Param 2 API and persist to SQLite cache."""
    model_id = client.settings.param_model_id or "param2"
    cached = get_cached_query_embedding(db, query_text, model_id)
    if cached is not None:
        client.stats.cache_hits += 1
        return cached
    vec = client.embed_query(query_text)
    cache_query_embedding(db, query_text, model_id, vec)
    return vec


def embed_single_document(
    db: Session,
    client: Param2EmbeddingClient,
    doc: Document,
    edited_text: Optional[str] = None,
) -> int:
    """
    Generate and store document-level and chunk-level Param 2 embeddings for a consented document.
    Returns number of new API embeddings generated (excluding cache hits).
    """
    model_id = client.settings.param_model_id or "param2"

    if doc.local_only:
        doc.indexing_status = "local_only"
        db.commit()
        return 0

    if not doc.indexing_consent:
        doc.indexing_status = "awaiting_indexing_consent"
        db.commit()
        return 0

    if edited_text is not None:
        doc.redacted_preview_text = edited_text

    preview_text = (doc.redacted_preview_text or doc.extracted_text or "").strip()
    headings = [c.section_heading for c in doc.chunks if c.section_heading]
    doc_repr = build_document_representation(
        display_name=doc.display_name,
        document_type=doc.document_type,
        document_category=doc.document_category,
        issuer=doc.issuer,
        issue_date_str=doc.issue_date.isoformat() if doc.issue_date else None,
        headings=headings,
        redacted_text=preview_text,
    )
    doc_hash = compute_sha256_text(f"doc::{doc_repr}")

    doc.indexing_status = "generating_embeddings"
    doc.processing_error = None
    db.flush()

    texts_to_embed: List[Tuple[str, str, str, str]] = []  # (entity_type, entity_id, text, content_hash)
    cached_hits = 0

    cached_doc_vec = find_cached_embedding(db, doc_hash, model_id)
    if cached_doc_vec is not None:
        upsert_embedding(db, "document", doc.id, model_id, cached_doc_vec, doc_hash)
        cached_hits += 1
    else:
        texts_to_embed.append(("document", doc.id, doc_repr, doc_hash))

    chunks: List[DocumentChunk] = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )

    for chunk in chunks:
        chunk_input = chunk.chunk_text.strip()
        if not chunk_input:
            continue
        # Enrich chunk context minimally with doc title/type so short chunks retain identity
        enriched_chunk = (
            f"{doc.display_name} | {doc.document_type or doc.document_category}\n{chunk_input}"
        )
        chash = compute_sha256_text(f"chunk::{enriched_chunk}")
        cached_cvec = find_cached_embedding(db, chash, model_id)
        if cached_cvec is not None:
            upsert_embedding(db, "chunk", chunk.id, model_id, cached_cvec, chash)
            cached_hits += 1
        else:
            texts_to_embed.append(("chunk", chunk.id, enriched_chunk, chash))

    client.stats.cache_hits += cached_hits

    new_calls = 0
    if texts_to_embed:
        vectors = client.embed_documents([item[2] for item in texts_to_embed])
        for (etype, eid, _txt, chash), vec in zip(texts_to_embed, vectors):
            upsert_embedding(db, etype, eid, model_id, vec, chash)
        new_calls = len(vectors)

    doc.indexing_status = "indexed"
    doc.processing_error = None
    db.commit()
    return new_calls


def ensure_reference_embeddings(db: Session, client: Param2EmbeddingClient) -> Dict[str, int]:
    """Embed category descriptions, task descriptions, and checklist requirements if uncached."""
    model_id = client.settings.param_model_id or "param2"
    pending: List[Tuple[str, str, str, str]] = []

    for cat in db.query(DocumentCategory).all():
        examples = "; ".join(cat.example_phrases[:6]) if cat.example_phrases else ""
        txt = f"{cat.name}: {cat.description}. Examples: {examples}"
        chash = compute_sha256_text(f"cat::{txt}")
        if find_cached_embedding(db, chash, model_id) is None:
            pending.append(("category", cat.id, txt, chash))

    for task in db.query(Task).all():
        txt = f"{task.task_name}: {task.task_description}"
        chash = compute_sha256_text(f"task::{txt}")
        if find_cached_embedding(db, chash, model_id) is None:
            pending.append(("task", task.id, txt, chash))
        for req in task.requirements:
            accepted = ", ".join(req.accepted_document_types or [])
            rtxt = f"{req.requirement_name}: {req.requirement_description}. Accepted types: {accepted}"
            rhash = compute_sha256_text(f"req::{rtxt}")
            if find_cached_embedding(db, rhash, model_id) is None:
                pending.append(("requirement", req.id, rtxt, rhash))

    if pending:
        vectors = client.embed_documents([p[2] for p in pending])
        for (etype, eid, _txt, chash), vec in zip(pending, vectors):
            upsert_embedding(db, etype, eid, model_id, vec, chash)
        db.commit()

    return {"embedded_references": len(pending)}
