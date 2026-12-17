from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.models.document import Document
from app.schemas.common import DuplicateGroupItem, DuplicateGroupOut
from app.services.param2_client import Param2EmbeddingClient
from app.services.semantic_search import to_document_summary
from app.services.vector_store import load_entity_matrix


def scan_duplicates(
    db: Session,
    client: Optional[Param2EmbeddingClient] = None,
    semantic_threshold: float = 0.86,
) -> List[DuplicateGroupOut]:
    """
    Detect three duplicate/version types without ever auto-deleting:
    1. Exact file duplicates (SHA-256 file_hash).
    2. Equivalent text duplicates (normalized_text_hash).
    3. Semantically related document versions (Param 2 embeddings + metadata comparison).
    """
    docs: List[Document] = db.query(Document).order_by(Document.created_at.asc()).all()
    doc_map = {d.id: d for d in docs}
    groups: List[DuplicateGroupOut] = []
    seen_pairs: Set[Tuple[str, str]] = set()

    # TYPE 1: Exact file hash duplicates
    by_file_hash: Dict[str, List[Document]] = defaultdict(list)
    for d in docs:
        by_file_hash[d.file_hash].append(d)

    for fhash, items in by_file_hash.items():
        if len(items) < 2:
            continue
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = sorted([items[i].id, items[j].id])
                seen_pairs.add((a, b))
        groups.append(
            DuplicateGroupOut(
                group_id=f"exact-{fhash[:12]}",
                duplicate_type="exact_duplicate",
                label="Exact File Duplicate",
                reason="Identical SHA-256 file hash.",
                items=[
                    DuplicateGroupItem(
                        document=to_document_summary(d),
                        similarity_score=1.0,
                        comparison_notes=f"Exact byte match ({d.file_size} bytes)",
                    )
                    for d in items
                ],
            )
        )

    # TYPE 2: Equivalent normalized text duplicates (different filenames/formats, identical content)
    by_text_hash: Dict[str, List[Document]] = defaultdict(list)
    for d in docs:
        if d.normalized_text_hash and len((d.extracted_text or "").strip()) >= 25:
            by_text_hash[d.normalized_text_hash].append(d)

    for thash, items in by_text_hash.items():
        if len(items) < 2:
            continue
        # Skip if all pairs were already caught as exact file duplicates
        all_seen = True
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = sorted([items[i].id, items[j].id])
                if (a, b) not in seen_pairs:
                    all_seen = False
                    seen_pairs.add((a, b))
        if all_seen:
            continue
        groups.append(
            DuplicateGroupOut(
                group_id=f"text-{thash[:12]}",
                duplicate_type="equivalent_text_duplicate",
                label="Equivalent Text Duplicate",
                reason="Identical normalized text content across different filenames or file formats.",
                items=[
                    DuplicateGroupItem(
                        document=to_document_summary(d),
                        similarity_score=0.99,
                        comparison_notes=f"Normalized text matches ({d.original_filename})",
                    )
                    for d in items
                ],
            )
        )

    # TYPE 3: Semantically related document versions (Param 2 embeddings + metadata comparison)
    param_client = client or Param2EmbeddingClient()
    model_id = param_client.settings.param_model_id or None
    doc_ids, matrix = load_entity_matrix(db, "document", model_identifier=model_id)
    if matrix is not None and len(doc_ids) >= 2:
        sim_matrix = (matrix @ matrix.T).astype(np.float32)
        visited: Set[str] = set()

        for idx_i, id_i in enumerate(doc_ids):
            if id_i in visited:
                continue
            d_i = doc_map.get(id_i)
            if not d_i:
                continue
            cluster: List[Tuple[Document, float]] = [(d_i, 1.0)]

            for idx_j in range(idx_i + 1, len(doc_ids)):
                id_j = doc_ids[idx_j]
                pair = tuple(sorted((id_i, id_j)))
                if pair in seen_pairs:
                    continue
                sim = float(sim_matrix[idx_i, idx_j])
                if sim < semantic_threshold:
                    continue
                d_j = doc_map.get(id_j)
                if not d_j:
                    continue
                # Ensure same document category or type when grouping versions
                same_type = bool(
                    d_i.document_type and d_j.document_type and d_i.document_type.lower() == d_j.document_type.lower()
                )
                same_cat = d_i.document_category == d_j.document_category
                if same_type or (same_cat and sim >= 0.90):
                    cluster.append((d_j, sim))
                    seen_pairs.add(pair)

            if len(cluster) >= 2:
                for d_item, _ in cluster:
                    visited.add(d_item.id)
                cluster.sort(key=lambda x: (x[0].issue_date or x[0].created_at.date()))

                owners = {d.owner_label.lower() for d, _ in cluster if d.owner_label}
                dates = {d.issue_date for d, _ in cluster if d.issue_date}

                if len(owners) > 1:
                    dup_type = "manual_review_required"
                    label = "Similar Template — Different Owners (Review)"
                    reason = "Documents share high semantic similarity but belong to different people; do not auto-merge."
                elif len(dates) > 1:
                    dup_type = "potentially_newer_version"
                    label = "Related Document Versions (Different Dates)"
                    reason = "Semantically related documents of the same type issued on different dates."
                else:
                    dup_type = "related_version"
                    label = "Probable Duplicate / Related Version"
                    reason = "High Param 2 semantic similarity with matching document category/type."

                latest_date = max((d.issue_date for d, _ in cluster if d.issue_date), default=None)
                groups.append(
                    DuplicateGroupOut(
                        group_id=f"sem-{uuid.uuid4().hex[:10]}",
                        duplicate_type=dup_type,
                        label=label,
                        reason=reason,
                        items=[
                            DuplicateGroupItem(
                                document=to_document_summary(d),
                                similarity_score=round(sim, 4),
                                comparison_notes=(
                                    "Potentially newer version"
                                    if (latest_date and d.issue_date == latest_date and len(dates) > 1)
                                    else f"Type: {d.document_type or d.document_category} | Issue: {d.issue_date or 'Unknown'} | Owner: {d.owner_label or 'Unset'}"
                                ),
                            )
                            for d, sim in cluster
                        ],
                    )
                )

    return groups
