from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.collection import Collection, CollectionDocument
from app.models.document import Document
from app.schemas.common import CollectionCreateIn, CollectionOut

router = APIRouter(prefix="/api/collections", tags=["collections"])


def _to_collection_out(col: Collection) -> CollectionOut:
    doc_ids = [link.document_id for link in col.document_links]
    return CollectionOut(
        id=col.id,
        collection_name=col.collection_name,
        description=col.description,
        created_at=col.created_at,
        document_ids=doc_ids,
        document_count=len(doc_ids),
    )


@router.get("", response_model=List[CollectionOut])
def list_collections(db: Session = Depends(get_db)):
    cols = db.query(Collection).order_by(Collection.created_at.desc()).all()
    return [_to_collection_out(c) for c in cols]


@router.post("", response_model=CollectionOut)
def create_collection(payload: CollectionCreateIn, db: Session = Depends(get_db)):
    existing = db.query(Collection).filter(Collection.collection_name == payload.collection_name.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Collection name already exists.")

    col = Collection(
        collection_name=payload.collection_name.strip(),
        description=payload.description,
    )
    db.add(col)
    db.flush()

    if payload.document_ids:
        valid_ids = {d.id for d in db.query(Document).filter(Document.id.in_(payload.document_ids)).all()}
        for did in valid_ids:
            db.add(CollectionDocument(collection_id=col.id, document_id=did))

    db.commit()
    db.refresh(col)
    return _to_collection_out(col)


@router.delete("/{collection_id}")
def delete_collection(collection_id: str, db: Session = Depends(get_db)) -> Dict[str, bool]:
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found.")
    db.delete(col)
    db.commit()
    return {"deleted": True}


@router.post("/{collection_id}/documents/{document_id}", response_model=CollectionOut)
def add_document_to_collection(collection_id: str, document_id: str, db: Session = Depends(get_db)):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found.")
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    exists = (
        db.query(CollectionDocument)
        .filter(
            CollectionDocument.collection_id == collection_id,
            CollectionDocument.document_id == document_id,
        )
        .first()
    )
    if not exists:
        db.add(CollectionDocument(collection_id=collection_id, document_id=document_id))
        db.commit()
        db.refresh(col)
    return _to_collection_out(col)


@router.delete("/{collection_id}/documents/{document_id}", response_model=CollectionOut)
def remove_document_from_collection(collection_id: str, document_id: str, db: Session = Depends(get_db)):
    col = db.query(Collection).filter(Collection.id == collection_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found.")
    db.query(CollectionDocument).filter(
        CollectionDocument.collection_id == collection_id,
        CollectionDocument.document_id == document_id,
    ).delete(synchronize_session=False)
    db.commit()
    db.refresh(col)
    return _to_collection_out(col)
