from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.models.embedding import Embedding
from app.utils.security import compute_sha256_text


def vector_to_bytes(vec: np.ndarray) -> bytes:
    arr = np.asarray(vec, dtype=np.float32)
    return arr.tobytes()


def bytes_to_vector(blob: bytes, dimension: int) -> np.ndarray:
    arr = np.frombuffer(blob, dtype=np.float32)
    if arr.size != dimension:
        raise ValueError(f"Stored vector dimension mismatch: {arr.size} != {dimension}")
    norm = float(np.linalg.norm(arr))
    if norm > 1e-12 and abs(norm - 1.0) > 1e-3:
        arr = arr / norm
    return arr


def upsert_embedding(
    db: Session,
    entity_type: str,
    entity_id: str,
    model_identifier: str,
    vector: np.ndarray,
    content_hash: str,
) -> Embedding:
    """Persist or update a normalized embedding vector in SQLite."""
    arr = np.asarray(vector, dtype=np.float32)
    existing = (
        db.query(Embedding)
        .filter(
            Embedding.entity_type == entity_type,
            Embedding.entity_id == entity_id,
            Embedding.model_identifier == model_identifier,
        )
        .first()
    )
    if existing:
        existing.embedding_dimension = int(arr.size)
        existing.embedding_vector = vector_to_bytes(arr)
        existing.content_hash = content_hash
        return existing

    record = Embedding(
        entity_type=entity_type,
        entity_id=entity_id,
        model_identifier=model_identifier,
        embedding_dimension=int(arr.size),
        embedding_vector=vector_to_bytes(arr),
        content_hash=content_hash,
    )
    db.add(record)
    return record


def find_cached_embedding(
    db: Session,
    content_hash: str,
    model_identifier: str,
) -> Optional[np.ndarray]:
    """Retrieve a cached vector by content_hash and model_identifier."""
    row = (
        db.query(Embedding)
        .filter(
            Embedding.content_hash == content_hash,
            Embedding.model_identifier == model_identifier,
        )
        .first()
    )
    if not row:
        return None
    return bytes_to_vector(row.embedding_vector, row.embedding_dimension)


def delete_document_embeddings(db: Session, document_id: str, chunk_ids: List[str]) -> None:
    """Delete all document-level and chunk-level embeddings for a deleted document."""
    db.query(Embedding).filter(
        Embedding.entity_type == "document",
        Embedding.entity_id == document_id,
    ).delete(synchronize_session=False)
    if chunk_ids:
        db.query(Embedding).filter(
            Embedding.entity_type == "chunk",
            Embedding.entity_id.in_(chunk_ids),
        ).delete(synchronize_session=False)


def load_entity_matrix(
    db: Session,
    entity_type: str,
    entity_ids: Optional[List[str]] = None,
    model_identifier: Optional[str] = None,
) -> Tuple[List[str], Optional[np.ndarray]]:
    """Load normalized embedding matrix (N x D) for vectorized cosine similarity."""
    query = db.query(Embedding).filter(Embedding.entity_type == entity_type)
    if entity_ids is not None:
        if not entity_ids:
            return [], None
        query = query.filter(Embedding.entity_id.in_(entity_ids))
    if model_identifier:
        query = query.filter(Embedding.model_identifier == model_identifier)

    rows = query.all()
    if not rows:
        return [], None

    ids: List[str] = []
    vectors: List[np.ndarray] = []
    dim: Optional[int] = None
    for row in rows:
        if dim is None:
            dim = row.embedding_dimension
        if row.embedding_dimension != dim:
            continue
        ids.append(row.entity_id)
        vectors.append(bytes_to_vector(row.embedding_vector, row.embedding_dimension))

    if not vectors:
        return [], None
    return ids, np.vstack(vectors).astype(np.float32)


def cosine_similarity_scores(matrix: np.ndarray, query_vec: np.ndarray) -> np.ndarray:
    """Compute cosine similarity between L2-normalized matrix (N, D) and query vector (D,)."""
    q = np.asarray(query_vec, dtype=np.float32)
    q_norm = float(np.linalg.norm(q))
    if q_norm > 1e-12:
        q = q / q_norm
    return matrix @ q


def get_cached_query_embedding(db: Session, query_text: str, model_identifier: str) -> Optional[np.ndarray]:
    qhash = compute_sha256_text(f"query::{query_text.strip()}")
    return find_cached_embedding(db, qhash, model_identifier)


def cache_query_embedding(db: Session, query_text: str, model_identifier: str, vector: np.ndarray) -> None:
    qhash = compute_sha256_text(f"query::{query_text.strip()}")
    upsert_embedding(
        db,
        entity_type="query_cache",
        entity_id=qhash[:64],
        model_identifier=model_identifier,
        vector=vector,
        content_hash=qhash,
    )
    db.commit()
