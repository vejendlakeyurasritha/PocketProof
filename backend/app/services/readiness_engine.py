from __future__ import annotations

import datetime as dt
import io
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document
from app.models.task import Task
from app.schemas.common import (
    ChecklistRequirementOut,
    ReadinessReportOut,
    ReadinessRequirementResult,
    TaskMatchCandidate,
    TaskOut,
)
from app.services.embedding_service import ensure_reference_embeddings, get_or_embed_query
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.semantic_search import _tokenize, to_document_summary
from app.services.vector_store import cosine_similarity_scores, load_entity_matrix
from app.utils.dates import compute_validity_status, today_kolkata
from app.utils.security import safe_resolve_under, validate_archive_entry_name


def match_task_from_query(
    db: Session,
    query: str,
    client: Optional[Param2EmbeddingClient] = None,
) -> List[TaskMatchCandidate]:
    """Stage 1: Match a user's natural-language goal against stored task checklists."""
    tasks: List[Task] = db.query(Task).all()
    if not tasks:
        return []
    task_map = {t.id: t for t in tasks}

    param_client = client or Param2EmbeddingClient()
    if param_client.is_configured() and param_client.spec_confirmed:
        try:
            model_id = param_client.settings.param_model_id or None
            ensure_reference_embeddings(db, param_client)
            task_ids, task_mat = load_entity_matrix(db, "task", model_identifier=model_id)
            if task_mat is not None:
                q_vec = get_or_embed_query(db, param_client, query)
                sims = cosine_similarity_scores(task_mat, q_vec)
                ranked = sorted(zip(task_ids, sims.tolist()), key=lambda x: x[1], reverse=True)
                candidates = [
                    TaskMatchCandidate(
                        task=TaskOut.model_validate(task_map[tid]),
                        similarity_score=round(float(sc), 4),
                        match_method="param2_embedding",
                    )
                    for tid, sc in ranked[:5]
                    if tid in task_map
                ]
                if candidates:
                    return candidates
        except Param2Error:
            pass

    # Deterministic keyword fallback
    q_tokens = set(_tokenize(query))
    scored: List[Tuple[float, Task]] = []
    for t in tasks:
        t_tokens = set(_tokenize(f"{t.task_name} {t.task_description} {' '.join((t.translated_labels or {}).values())}"))
        overlap = len(q_tokens & t_tokens)
        score = overlap / max(1, len(q_tokens))
        scored.append((score, t))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        TaskMatchCandidate(
            task=TaskOut.model_validate(t),
            similarity_score=round(float(sc), 4),
            match_method="keyword_fallback",
        )
        for sc, t in scored[:5]
    ]


def _check_validity_rule(doc: Document, rule: str) -> Tuple[bool, str]:
    status, _days = compute_validity_status(doc.expiry_date)
    if status == "expired":
        return False, f"Document expired on {doc.expiry_date}"
    if rule == "within_1_year":
        if doc.issue_date is None:
            return False, "Issue date missing; manual review required for 1-year recency rule."
        age_days = (today_kolkata() - doc.issue_date).days
        if age_days > 365:
            return False, f"Issued on {doc.issue_date} (> 1 year ago)."
    if rule == "must_not_be_expired" and doc.expiry_date is not None and status == "expired":
        return False, f"Expired on {doc.expiry_date}"
    return True, "Validity requirements satisfied."


def evaluate_task_readiness(
    db: Session,
    task: Task,
    manual_overrides: Optional[Dict[str, Optional[str]]] = None,
    client: Optional[Param2EmbeddingClient] = None,
) -> ReadinessReportOut:
    """
    Stage 2: Match each requirement against stored documents using Param 2 embeddings
    (or deterministic keyword/type matching when unconfigured), enforcing mutual exclusion.
    """
    overrides = manual_overrides or {}
    docs: List[Document] = db.query(Document).all()
    doc_map = {d.id: d for d in docs}

    param_client = client or Param2EmbeddingClient()
    use_param2 = False
    req_sim_lookup: Dict[str, Dict[str, float]] = {}

    if param_client.is_configured() and param_client.spec_confirmed and docs:
        try:
            model_id = param_client.settings.param_model_id or None
            ensure_reference_embeddings(db, param_client)
            doc_ids, doc_mat = load_entity_matrix(db, "document", model_identifier=model_id)
            req_ids = [r.id for r in task.requirements]
            loaded_req_ids, req_mat = load_entity_matrix(db, "requirement", entity_ids=req_ids, model_identifier=model_id)
            if doc_mat is not None and req_mat is not None:
                use_param2 = True
                sim_mat = req_mat @ doc_mat.T
                for r_idx, rid in enumerate(loaded_req_ids):
                    req_sim_lookup[rid] = {
                        did: float(sim_mat[r_idx, d_idx]) for d_idx, did in enumerate(doc_ids)
                    }
        except Param2Error:
            use_param2 = False

    used_doc_ids: Set[str] = set()
    # Reserve manually confirmed documents first
    for req in task.requirements:
        override_doc_id = overrides.get(req.id)
        if override_doc_id and override_doc_id in doc_map:
            used_doc_ids.add(override_doc_id)

    results: List[ReadinessRequirementResult] = []
    confirmed_required = 0
    total_required = 0
    confirmed_doc_ids: List[str] = []

    for req in task.requirements:
        is_optional = req.required_or_optional == "optional"
        if not is_optional:
            total_required += 1

        req_out = ChecklistRequirementOut.model_validate(req)
        accepted_lower = {t.lower() for t in (req.accepted_document_types or [])}

        # Score every candidate document
        scored_candidates: List[Tuple[float, Document, str]] = []
        for doc in docs:
            type_match = bool(doc.document_type and doc.document_type.lower() in accepted_lower)
            if use_param2 and req.id in req_sim_lookup and doc.id in req_sim_lookup[req.id]:
                base_sim = req_sim_lookup[req.id][doc.id]
                score = base_sim + (0.15 if type_match else 0.0)
                method_note = f"Param 2 similarity {base_sim:.3f}"
            else:
                req_tokens = set(_tokenize(f"{req.requirement_name} {req.requirement_description} {' '.join(req.accepted_document_types or [])}"))
                doc_tokens = set(_tokenize(f"{doc.display_name} {doc.document_type or ''} {doc.extracted_text[:400]}"))
                overlap = len(req_tokens & doc_tokens) / max(1, len(req_tokens))
                score = overlap + (0.35 if type_match else 0.0)
                method_note = "Keyword + document type match"
            if score >= 0.25 or type_match:
                scored_candidates.append((score, doc, method_note))

        scored_candidates.sort(key=lambda x: x[0], reverse=True)
        candidate_summaries = [to_document_summary(d) for _, d, _ in scored_candidates[:4]]

        override_doc_id = overrides.get(req.id)
        chosen_doc: Optional[Document] = None
        chosen_score: Optional[float] = None
        chosen_note = ""

        if override_doc_id is not None:
            if override_doc_id in doc_map:
                chosen_doc = doc_map[override_doc_id]
                chosen_score = 1.0
                chosen_note = "Manually confirmed by user."
        else:
            for sc, d, note in scored_candidates:
                if d.id not in used_doc_ids:
                    chosen_doc = d
                    chosen_score = sc
                    chosen_note = note
                    used_doc_ids.add(d.id)
                    break

        if chosen_doc is None:
            status = "optional" if is_optional else "not_found_in_indexed_documents"
            results.append(
                ReadinessRequirementResult(
                    requirement=req_out,
                    status=status,
                    matched_document=None,
                    candidate_documents=candidate_summaries,
                    similarity_score=None,
                    evidence="Not found in indexed documents." if not is_optional else "Optional document not found in indexed collection.",
                )
            )
            continue

        valid_ok, validity_msg = _check_validity_rule(chosen_doc, req.validity_requirement)
        if not valid_ok:
            status = "expired" if "expired" in validity_msg.lower() else "manual_review_required"
        elif (chosen_score is not None and chosen_score >= 0.42) or override_doc_id:
            status = "found_and_confirmed"
            if not is_optional:
                confirmed_required += 1
            confirmed_doc_ids.append(chosen_doc.id)
        else:
            status = "possible_match"

        results.append(
            ReadinessRequirementResult(
                requirement=req_out,
                status=status,
                matched_document=to_document_summary(chosen_doc),
                candidate_documents=candidate_summaries,
                similarity_score=round(float(chosen_score), 4) if chosen_score is not None else None,
                evidence=f"{chosen_note} — {validity_msg}",
            )
        )

    readiness_pct = round((confirmed_required / total_required) * 100.0, 1) if total_required > 0 else 100.0

    return ReadinessReportOut(
        task=TaskOut.model_validate(task),
        matching_mode="param2_semantic" if use_param2 else "deterministic_fallback",
        confirmed_required_count=confirmed_required,
        total_required_count=total_required,
        readiness_percentage=readiness_pct,
        items=results,
        confirmed_document_ids=confirmed_doc_ids,
    )


def build_documents_zip(db: Session, document_ids: List[str]) -> bytes:
    """Create a path-safe ZIP archive containing selected stored documents."""
    settings = get_settings()
    docs = db.query(Document).filter(Document.id.in_(document_ids)).all()
    if not docs:
        raise ValueError("No matching documents found for bundle download.")

    buffer = io.BytesIO()
    used_names: Set[str] = set()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for doc in docs:
            safe_path = safe_resolve_under(settings.documents_dir, doc.stored_filename)
            if not safe_path.exists():
                continue
            entry_name = validate_archive_entry_name(doc.original_filename)
            if entry_name in used_names:
                stem = Path(entry_name).stem
                suffix = Path(entry_name).suffix
                entry_name = f"{stem}_{doc.id[:6]}{suffix}"
            used_names.add(entry_name)
            zf.write(safe_path, arcname=entry_name)

    return buffer.getvalue()
