from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import DuplicateGroupOut
from app.services.duplicate_detector import scan_duplicates

router = APIRouter(prefix="/api/duplicates", tags=["duplicates"])


@router.get("", response_model=List[DuplicateGroupOut])
def get_duplicates(db: Session = Depends(get_db)):
    return scan_duplicates(db)


@router.post("/scan", response_model=List[DuplicateGroupOut])
def run_duplicate_scan(db: Session = Depends(get_db)):
    return scan_duplicates(db)
