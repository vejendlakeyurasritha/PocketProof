from __future__ import annotations

import datetime as dt
import re
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.schemas.document import DocumentSummaryOut
from app.schemas.search import (
    DateFilterChip,
    MatchingPassage,
    SearchFilters,
    SearchResponse,
    SearchResultItem,
)
from app.services.embedding_service import get_or_embed_query
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.vector_store import cosine_similarity_scores, load_entity_matrix
from app.utils.dates import compute_validity_status, today_kolkata

DOC_TYPE_INTENT_HINTS: List[Tuple[str, List[str]]] = [
    ("Internship Completion Certificate", ["internship completion", "completed internship", "completed my internship", "ఇంటర్న్‌షిప్ పూర్తి", "इंटर्नशिप पूरा", "इंटर्नशिप पूर्ण"]),
    ("Internship Offer Letter", ["offer letter", "internship offer", "offered internship"]),
    ("Internship Project Report", ["project report", "internship report"]),
    ("Course Completion Certificate", ["course completion", "online course", "completed my course", "python course"]),
    ("Academic Marksheet", ["marksheet", "semester", "marks", "మార్కుల జాబితా", "मार्कशीट"]),
    ("Income Certificate", ["income certificate", "annual income", "ఆదాయ ధృవపత్రం", "आय प्रमाण पत्र"]),
    ("Purchase Invoice", ["receipt", "laptop", "bill", "invoice", "కొన్న బిల్లు", "रसीद", "खरीद"]),
    ("Hospital / Medical Bill", ["hospital", "medical bill", "ఆసుపత్రి బిల్లు", "अस्पताल"]),
    ("Experience Certificate", ["experience certificate", "previous employment", "relieving"]),
]


def to_document_summary(doc: Document) -> DocumentSummaryOut:
    validity_status, days_until = compute_validity_status(doc.expiry_date)
    snippet = (doc.extracted_text or "").strip().replace("\n", " ")
    if len(snippet) > 180:
        snippet = snippet[:177].rstrip() + "..."
    return DocumentSummaryOut(
        id=doc.id,
        original_filename=doc.original_filename,
        display_name=doc.display_name,
        file_size=doc.file_size,
        mime_type=doc.mime_type,
        page_count=doc.page_count,
        document_category=doc.document_category,
        document_type=doc.document_type,
        detected_script=doc.detected_script,
        issue_date=doc.issue_date,
        expiry_date=doc.expiry_date,
        issuer=doc.issuer,
        owner_label=doc.owner_label,
        indexing_status=doc.indexing_status,
        processing_error=doc.processing_error,
        local_only=doc.local_only,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        is_favourite=doc.is_favourite,
        is_demo=doc.is_demo,
        validity_status=validity_status,
        days_until_expiry=days_until,
        text_snippet=snippet or None,
    )


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9\u0900-\u097F\u0C00-\u0C7F]+", (text or "").lower())


def parse_query_constraints(query: str) -> Tuple[Dict[str, Any], List[DateFilterChip]]:
    """Deterministically detect explicit years, ambiguous relative dates, and document-type hints."""
    detected: Dict[str, Any] = {}
    chips: List[DateFilterChip] = []
    q_lower = query.lower()
    today = today_kolkata()

    year_match = re.search(r"\b(20\d{2})\b", query)
    if year_match:
        yr = int(year_match.group(1))
        detected["year"] = yr
        chips.append(
            DateFilterChip(
                label=f"Issued in {yr}",
                year=yr,
                date_from=dt.date(yr, 1, 1),
                date_to=dt.date(yr, 12, 31),
            )
        )
    elif any(phrase in q_lower for phrase in ("last year", "గత సంవత్సరం", "पिछले साल", "गत वर्ष")):
        prev_year = today.year - 1
        detected["ambiguous_relative_date"] = "last_year"
        chips.append(
            DateFilterChip(
                label=f"Last year ({prev_year})",
                year=prev_year,
                date_from=dt.date(prev_year, 1, 1),
                date_to=dt.date(prev_year, 12, 31),
            )
        )
        chips.append(
            DateFilterChip(
                label=f"This year ({today.year})",
                year=today.year,
                date_from=dt.date(today.year, 1, 1),
                date_to=dt.date(today.year, 12, 31),
            )
        )
    elif any(phrase in q_lower for phrase in ("last summer", "గత వేసవి", "पिछली गर्मियों")):
        prev_year = today.year - 1
        detected["ambiguous_relative_date"] = "last_summer"
        chips.append(
            DateFilterChip(
                label=f"Summer {prev_year} (Apr–Jul {prev_year})",
                year=prev_year,
                date_from=dt.date(prev_year, 4, 1),
                date_to=dt.date(prev_year, 7, 31),
            )
        )
        chips.append(
            DateFilterChip(
                label=f"Summer {today.year} (Apr–Jul {today.year})",
                year=today.year,
                date_from=dt.date(today.year, 4, 1),
                date_to=dt.date(today.year, 7, 31),
            )
        )

    for doc_type, hints in DOC_TYPE_INTENT_HINTS:
        if any(h in q_lower for h in hints):
            detected["hinted_document_type"] = doc_type
            break

    return detected, chips


def _apply_filters(docs: List[Document], filters: Optional[SearchFilters]) -> List[Document]:
    if not filters:
        return docs
    filtered: List[Document] = []
    for doc in docs:
        if filters.category and doc.document_category.lower() != filters.category.lower():
            continue
        if filters.document_type and (doc.document_type or "").lower() != filters.document_type.lower():
            continue
        if filters.file_type:
            ft = filters.file_type.lower().lstrip(".")
            if not doc.original_filename.lower().endswith(f".{ft}") and ft not in doc.mime_type.lower():
                continue
        if filters.indexing_status and doc.indexing_status != filters.indexing_status:
            continue
        if filters.year is not None:
            if doc.issue_date is None or doc.issue_date.year != filters.year:
                continue
        if filters.date_from is not None:
            if doc.issue_date is None or doc.issue_date < filters.date_from:
                continue
        if filters.date_to is not None:
            if doc.issue_date is None or doc.issue_date > filters.date_to:
                continue
        filtered.append(doc)
    return filtered


def _compute_keyword_scores(query: str, docs: List[Document]) -> Dict[str, float]:
    if not docs:
        return {}
    q_tokens = _tokenize(query)
    if not q_tokens:
        return {d.id: 0.0 for d in docs}
    q_set = set(q_tokens)

    corpus = [
        _tokenize(f"{d.display_name} {d.document_type or ''} {d.document_category} {d.issuer or ''} {d.extracted_text}")
        for d in docs
    ]
    bm25 = BM25Okapi(corpus)
    raw_scores = bm25.get_scores(q_tokens)
    positive_bm25 = [max(0.0, float(s)) for s in raw_scores]
    max_score = max(positive_bm25) if positive_bm25 and max(positive_bm25) > 0 else 1.0

    scores: Dict[str, float] = {}
    for doc, doc_tokens, bm in zip(docs, corpus, positive_bm25):
        overlap = len(q_set & set(doc_tokens)) / max(1, len(q_set))
        bm_norm = bm / max_score
        # Require at least some real token overlap; blend BM25 with overlap so small corpora with duplicates still score > 0
        if overlap == 0.0 and bm_norm == 0.0:
            scores[doc.id] = 0.0
        else:
            scores[doc.id] = round(0.65 * bm_norm + 0.35 * overlap, 4)
    return scores


def _extract_best_passages(
    query: str,
    doc: Document,
    chunks: List[DocumentChunk],
    chunk_scores: Dict[str, float],
    limit: int = 2,
) -> List[MatchingPassage]:
    q_tokens = set(_tokenize(query))
    passages: List[MatchingPassage] = []

    if chunks:
        scored_chunks = []
        for c in chunks:
            sim = chunk_scores.get(c.id, 0.0)
            c_tokens = _tokenize(c.chunk_text)
            matched = sorted({t for t in c_tokens if t in q_tokens})
            scored_chunks.append((sim + 0.05 * len(matched), sim, c, matched))
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        for _rank, sim, c, matched in scored_chunks[:limit]:
            snippet = c.chunk_text.strip()
            if len(snippet) > 320:
                snippet = snippet[:317].rstrip() + "..."
            passages.append(
                MatchingPassage(
                    chunk_id=c.id,
                    text=snippet,
                    page_number=c.page_number,
                    section_heading=c.section_heading,
                    similarity_score=round(float(sim), 4),
                    matched_terms=matched[:8],
                )
            )
    elif doc.extracted_text:
        snippet = doc.extracted_text.strip()
        if len(snippet) > 320:
            snippet = snippet[:317].rstrip() + "..."
        d_tokens = _tokenize(snippet)
        matched = sorted({t for t in d_tokens if t in q_tokens})
        passages.append(
            MatchingPassage(
                chunk_id=None,
                text=snippet,
                page_number=1,
                section_heading=None,
                similarity_score=0.0,
                matched_terms=matched[:8],
            )
        )
    return passages


def search_documents(
    db: Session,
    query: str,
    mode: str = "auto",  # auto | semantic | keyword
    top_k: int = 10,
    filters: Optional[SearchFilters] = None,
    sort_by: str = "relevance",
    client: Optional[Param2EmbeddingClient] = None,
    semantic_threshold: float = 0.58,
) -> SearchResponse:
    """
    Multilingual document retrieval pipeline:
    - Uses BharatGen Param 2 Embedding for semantic retrieval when configured and mode != keyword.
    - Uses deterministic BM25 / exact keyword matching as explicit keyword mode or fallback when API is unconfigured.
    - Respects explicit metadata filters and never uses upload date as issue date.
    """
    start = time.perf_counter()
    normalized_query = query.strip()
    detected_constraints, date_chips = parse_query_constraints(normalized_query)

    all_docs: List[Document] = db.query(Document).all()
    candidate_docs = _apply_filters(all_docs, filters)
    if not candidate_docs:
        return SearchResponse(
            query=normalized_query,
            search_mode="keyword" if mode == "keyword" else "semantic",
            param2_used=False,
            detected_filters=detected_constraints,
            date_chips=date_chips,
            total_matches=0,
            latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
            message="No documents match the selected filters.",
            results=[],
        )

    doc_map = {d.id: d for d in candidate_docs}
    candidate_ids = list(doc_map.keys())
    chunks_by_doc: Dict[str, List[DocumentChunk]] = defaultdict(list)
    for ch in db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(candidate_ids)).all():
        chunks_by_doc[ch.document_id].append(ch)

    kw_scores = _compute_keyword_scores(normalized_query, candidate_docs)

    param_client = client or Param2EmbeddingClient()
    use_semantic = mode != "keyword" and param_client.is_configured() and param_client.spec_confirmed

    doc_sim_map: Dict[str, float] = {}
    chunk_sim_map: Dict[str, float] = {}
    max_chunk_sim_by_doc: Dict[str, float] = {}
    param2_used = False
    actual_mode = "keyword"
    notice_message: Optional[str] = None

    if use_semantic:
        try:
            model_id = param_client.settings.param_model_id or None
            doc_ids, doc_matrix = load_entity_matrix(db, "document", entity_ids=candidate_ids, model_identifier=model_id)
            all_chunk_ids = [c.id for doc_id in candidate_ids for c in chunks_by_doc[doc_id]]
            chunk_ids, chunk_matrix = load_entity_matrix(db, "chunk", entity_ids=all_chunk_ids, model_identifier=model_id)

            if doc_matrix is not None or chunk_matrix is not None:
                q_vec = get_or_embed_query(db, param_client, normalized_query)
                param2_used = True
                actual_mode = "semantic"

                if doc_matrix is not None:
                    scores = cosine_similarity_scores(doc_matrix, q_vec)
                    for eid, sc in zip(doc_ids, scores):
                        doc_sim_map[eid] = float(sc)

                if chunk_matrix is not None:
                    cscores = cosine_similarity_scores(chunk_matrix, q_vec)
                    chunk_to_doc = {c.id: c.document_id for doc_id in candidate_ids for c in chunks_by_doc[doc_id]}
                    for cid, sc in zip(chunk_ids, cscores):
                        fsc = float(sc)
                        chunk_sim_map[cid] = fsc
                        did = chunk_to_doc.get(cid)
                        if did:
                            max_chunk_sim_by_doc[did] = max(max_chunk_sim_by_doc.get(did, -1.0), fsc)
            else:
                notice_message = "Documents are not yet indexed with Param 2 embeddings. Showing keyword search results."
        except Param2Error as exc:
            if mode == "semantic":
                raise
            notice_message = f"Param 2 semantic search unavailable ({exc}). Showing keyword search results."
    elif mode != "keyword":
        notice_message = "Param 2 API is awaiting configuration. Showing transparent keyword search results."

    results: List[SearchResultItem] = []
    hinted_type = detected_constraints.get("hinted_document_type")
    explicit_year = detected_constraints.get("year")
    q_low_full = normalized_query.lower()

    # Determine primary workspace owner dynamically from non-empty owner_label frequency (never hardcoded)
    owner_counts: Dict[str, int] = defaultdict(int)
    for d in all_docs:
        if d.owner_label and d.owner_label.strip():
            owner_counts[d.owner_label.strip().lower()] += 1
    primary_owner = max(owner_counts, key=owner_counts.get) if owner_counts else None
    explicit_owner_mentioned = any(own in q_low_full for own in owner_counts)
    first_person_query = any(
        tok in q_low_full
        for tok in ("my ", " i ", "నేను", "నా ", "मेरा", "मेरी", "अपनी", "अपना", "मैंने", "mera ", "naa ")
    )

    for doc in candidate_docs:
        kw = kw_scores.get(doc.id, 0.0)
        d_sim = doc_sim_map.get(doc.id)
        c_sim = max_chunk_sim_by_doc.get(doc.id)

        metadata_boost = 0.0
        if hinted_type and doc.document_type and doc.document_type.lower() == hinted_type.lower():
            metadata_boost += 0.05
        if explicit_year and doc.issue_date and doc.issue_date.year == explicit_year:
            metadata_boost += 0.04
        if doc.owner_label:
            own_low = doc.owner_label.strip().lower()
            if own_low in q_low_full:
                metadata_boost += 0.08
            elif first_person_query and not explicit_owner_mentioned and primary_owner and own_low == primary_owner:
                metadata_boost += 0.035

        if param2_used and (d_sim is not None or c_sim is not None):
            base_doc = d_sim if d_sim is not None else 0.0
            base_chunk = c_sim if c_sim is not None else base_doc
            semantic_score = 0.45 * base_doc + 0.55 * base_chunk
            if semantic_score < semantic_threshold:
                continue
            final_score = semantic_score + (0.03 * kw) + metadata_boost
            explanation_parts = [f"Param 2 semantic similarity ({semantic_score:.3f})"]
            if kw > 0.1:
                explanation_parts.append("keyword match")
            if metadata_boost > 0:
                explanation_parts.append("metadata alignment")
            explanation = " + ".join(explanation_parts)
        else:
            q_low = normalized_query.lower()
            hay = f"{doc.original_filename} {doc.display_name} {doc.extracted_text}".lower()
            if q_low in hay:
                kw = max(kw, 0.55)
            elif kw < 0.25:
                continue
            semantic_score = None
            final_score = kw + metadata_boost
            explanation = f"Keyword / BM25 match ({kw:.3f})"

        passages = _extract_best_passages(
            normalized_query,
            doc,
            chunks_by_doc[doc.id],
            chunk_sim_map,
        )
        results.append(
            SearchResultItem(
                document=to_document_summary(doc),
                score=round(float(final_score), 4),
                semantic_score=round(float(semantic_score), 4) if semantic_score is not None else None,
                document_similarity=round(float(d_sim), 4) if d_sim is not None else None,
                chunk_similarity=round(float(c_sim), 4) if c_sim is not None else None,
                keyword_score=round(float(kw), 4),
                metadata_boost=round(float(metadata_boost), 4),
                matching_passages=passages,
                explanation=explanation,
            )
        )

    if sort_by == "date_desc":
        results.sort(key=lambda r: (r.document.issue_date or dt.date.min, r.score), reverse=True)
    elif sort_by == "date_asc":
        results.sort(key=lambda r: (r.document.issue_date or dt.date.max, -r.score))
    else:
        results.sort(key=lambda r: r.score, reverse=True)

    results = results[:top_k]
    ambiguous = False
    if len(results) >= 2 and abs(results[0].score - results[1].score) < 0.025:
        ambiguous = True

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return SearchResponse(
        query=normalized_query,
        search_mode=actual_mode,
        param2_used=param2_used,
        detected_filters=detected_constraints,
        date_chips=date_chips,
        total_matches=len(results),
        latency_ms=latency_ms,
        ambiguous=ambiguous,
        message=notice_message if results else (notice_message or "No matching documents found above relevance threshold."),
        results=results,
    )
