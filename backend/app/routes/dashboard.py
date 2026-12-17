from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.collection import Collection
from app.models.document import Document, DocumentCategory
from app.services.duplicate_detector import scan_duplicates
from app.services.expiry_engine import get_document_health_summary
from app.services.param2_client import Param2EmbeddingClient
from app.services.semantic_search import to_document_summary
from app.utils.dates import compute_validity_status, today_kolkata

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    settings = get_settings()
    client = Param2EmbeddingClient(settings=settings)
    doc_count = db.query(Document).count()
    return {
        "status": "ok",
        "app_name": "PocketProof",
        "timezone": settings.app_timezone,
        "database_connected": True,
        "document_count": doc_count,
        "param2": client.health_check(),
    }


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)) -> Dict[str, Any]:
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    today = today_kolkata()

    indexed_count = sum(1 for d in docs if d.indexing_status == "indexed")
    expiring_soon = 0
    expired_count = 0
    for d in docs:
        status, _ = compute_validity_status(d.expiry_date, reference_date=today)
        if status in ("expiring_7d", "expiring_30d"):
            expiring_soon += 1
        elif status == "expired":
            expired_count += 1

    duplicates = scan_duplicates(db)
    categories = db.query(DocumentCategory).all()
    cat_counts: Dict[str, int] = {}
    for d in docs:
        cat_counts[d.document_category] = cat_counts.get(d.document_category, 0) + 1

    return {
        "stats": {
            "total_documents": len(docs),
            "indexed_documents": indexed_count,
            "expiring_soon": expiring_soon,
            "expired_documents": expired_count,
            "potential_duplicates": len(duplicates),
            "collections_count": db.query(Collection).count(),
        },
        "recent_documents": [to_document_summary(d) for d in docs[:6]],
        "categories": [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "translated_labels": c.translated_labels,
                "icon": c.icon,
                "document_count": cat_counts.get(c.name, 0),
            }
            for c in categories
        ],
        "param2": Param2EmbeddingClient().health_check(),
    }


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    categories = db.query(DocumentCategory).all()
    docs = db.query(Document).all()
    counts: Dict[str, int] = {}
    for d in docs:
        counts[d.document_category] = counts.get(d.document_category, 0) + 1

    return [
        {
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "translated_labels": c.translated_labels,
            "icon": c.icon,
            "document_count": counts.get(c.name, 0),
        }
        for c in categories
    ]


@router.get("/document-health")
def document_health(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return get_document_health_summary(db)
