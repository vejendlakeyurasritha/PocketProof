from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.document import Document
from app.models.task import UserPreference
from app.schemas.common import UserPreferenceOut, UserPreferenceUpdateIn
from app.services.demo_seeder import seed_demo_documents
from app.services.embedding_service import embed_single_document, ensure_reference_embeddings
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.readiness_engine import build_documents_zip

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_or_create_prefs(db: Session) -> UserPreference:
    prefs = db.query(UserPreference).filter(UserPreference.id == 1).first()
    if not prefs:
        prefs = UserPreference(id=1, language="en", theme="light")
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


@router.get("")
def get_settings_info(db: Session = Depends(get_db)) -> Dict[str, Any]:
    settings = get_settings()
    prefs = _get_or_create_prefs(db)
    client = Param2EmbeddingClient(settings=settings)
    return {
        "preferences": UserPreferenceOut(
            language=prefs.language,
            theme=prefs.theme,
            privacy_settings=prefs.privacy_settings,
        ),
        "storage": {
            "documents_directory": str(settings.documents_dir),
            "database_path": str(settings.database_path),
            "timezone": settings.app_timezone,
        },
        "param2": client.health_check(),
        "usage": client.get_usage_statistics(),
    }


@router.patch("", response_model=UserPreferenceOut)
def update_preferences(payload: UserPreferenceUpdateIn, db: Session = Depends(get_db)):
    prefs = _get_or_create_prefs(db)
    if payload.language is not None:
        prefs.language = payload.language
    if payload.theme is not None:
        prefs.theme = payload.theme
    if payload.privacy_settings is not None:
        merged = dict(prefs.privacy_settings or {})
        merged.update(payload.privacy_settings)
        prefs.privacy_settings = merged
    db.commit()
    db.refresh(prefs)
    return UserPreferenceOut(
        language=prefs.language,
        theme=prefs.theme,
        privacy_settings=prefs.privacy_settings,
    )


@router.post("/reindex-all")
def reindex_all_consented(db: Session = Depends(get_db)) -> Dict[str, Any]:
    client = Param2EmbeddingClient()
    if not client.is_configured() or not client.spec_confirmed:
        raise HTTPException(
            status_code=503,
            detail="Param 2 API credentials or PARAM_API_SPEC.md are not yet configured.",
        )

    try:
        ref_stats = ensure_reference_embeddings(db, client)
        docs = (
            db.query(Document)
            .filter(
                Document.local_only.is_(False),
                (Document.indexing_consent.is_(True)) | (Document.is_demo.is_(True)),
            )
            .all()
        )
        indexed_docs = 0
        new_embeddings = 0
        for doc in docs:
            if doc.is_demo and not doc.indexing_consent:
                doc.indexing_consent = True
            new_embeddings += embed_single_document(db, client, doc)
            indexed_docs += 1
        return {
            "status": "completed",
            "indexed_documents": indexed_docs,
            "new_api_embeddings": new_embeddings,
            "reference_embeddings": ref_stats["embedded_references"],
        }
    except Param2Error as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/export")
def export_all_documents(db: Session = Depends(get_db)):
    doc_ids = [d.id for d in db.query(Document).all()]
    if not doc_ids:
        raise HTTPException(status_code=404, detail="No documents available to export.")
    zip_bytes = build_documents_zip(db, doc_ids)
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="PocketProof_All_Documents.zip"'},
    )


@router.post("/reset-demo")
def reset_demo_data(db: Session = Depends(get_db)) -> Dict[str, Any]:
    client = Param2EmbeddingClient()
    grant_consent = client.is_configured() and client.spec_confirmed
    result = seed_demo_documents(db, grant_consent=grant_consent, reset=True)
    return {"status": "reset_complete", **result}
