from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.search import SearchRequest, SearchResponse
from app.services.param2_client import Param2Error
from app.services.semantic_search import search_documents

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def unified_search(payload: SearchRequest, db: Session = Depends(get_db)):
    return search_documents(
        db,
        query=payload.query,
        mode="auto",
        top_k=payload.top_k,
        filters=payload.filters,
        sort_by=payload.sort_by,
    )


@router.post("/semantic", response_model=SearchResponse)
def semantic_search_endpoint(payload: SearchRequest, db: Session = Depends(get_db)):
    try:
        return search_documents(
            db,
            query=payload.query,
            mode="semantic",
            top_k=payload.top_k,
            filters=payload.filters,
            sort_by=payload.sort_by,
        )
    except Param2Error as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/keyword", response_model=SearchResponse)
def keyword_search_endpoint(payload: SearchRequest, db: Session = Depends(get_db)):
    return search_documents(
        db,
        query=payload.query,
        mode="keyword",
        top_k=payload.top_k,
        filters=payload.filters,
        sort_by=payload.sort_by,
    )
