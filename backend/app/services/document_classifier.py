from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.document import Document, DocumentCategory
from app.services.embedding_service import ensure_reference_embeddings
from app.services.metadata_extractor import extract_deterministic_metadata
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.vector_store import cosine_similarity_scores, load_entity_matrix


def suggest_categories_for_document(
    db: Session,
    doc: Document,
    client: Optional[Param2EmbeddingClient] = None,
) -> List[Dict[str, Any]]:
    """
    Suggest document categories using Param 2 embedding similarity against predefined
    category descriptions + examples, falling back to deterministic metadata rules if unindexed.
    """
    categories = db.query(DocumentCategory).all()
    cat_by_id = {c.id: c for c in categories}

    param_client = client or Param2EmbeddingClient()
    if param_client.is_configured() and param_client.spec_confirmed:
        try:
            model_id = param_client.settings.param_model_id or None
            ensure_reference_embeddings(db, param_client)
            doc_ids, doc_mat = load_entity_matrix(db, "document", entity_ids=[doc.id], model_identifier=model_id)
            cat_ids, cat_mat = load_entity_matrix(db, "category", model_identifier=model_id)
            if doc_mat is not None and cat_mat is not None and len(doc_ids) == 1:
                sims = cosine_similarity_scores(cat_mat, doc_mat[0])
                ranked = sorted(zip(cat_ids, sims.tolist()), key=lambda x: x[1], reverse=True)
                suggestions: List[Dict[str, Any]] = []
                top_score = ranked[0][1] if ranked else 0.0
                for cid, score in ranked[:3]:
                    cat = cat_by_id.get(cid)
                    if not cat:
                        continue
                    suggestions.append(
                        {
                            "category": cat.name,
                            "similarity": round(float(score), 4),
                            "method": "param2_embedding",
                            "ambiguous": bool(len(ranked) > 1 and (top_score - ranked[1][1]) < 0.03),
                        }
                    )
                if suggestions:
                    return suggestions
        except Param2Error:
            pass

    meta = extract_deterministic_metadata(doc.original_filename, doc.extracted_text)
    return [
        {
            "category": meta.suggested_category,
            "similarity": None,
            "method": "deterministic_rules",
            "ambiguous": meta.suggested_category == "Other",
        }
    ]
