from __future__ import annotations

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.task import EvaluationResult

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("/results")
def get_evaluation_results(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Return actual measured benchmark results from SQLite or evaluation_results.json."""
    rows = db.query(EvaluationResult).order_by(EvaluationResult.created_at.desc()).all()
    if rows:
        latest_run = rows[0].run_id
        run_rows = [r for r in rows if r.run_id == latest_run]
        return {
            "evaluated": True,
            "run_id": latest_run,
            "models": [
                {
                    "model_name": r.model_name,
                    "dataset_size": r.dataset_size,
                    "query_count": r.query_count,
                    "metrics": r.metrics,
                    "language_breakdown": r.language_breakdown,
                    "failure_examples": r.failure_examples,
                    "conditions": r.conditions,
                    "status": r.status,
                    "created_at": r.created_at.isoformat(),
                }
                for r in run_rows
            ],
        }

    settings = get_settings()
    json_path = settings.evaluation_dir / "evaluation_results.json"
    if json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
            return {"evaluated": True, **data}
        except Exception:
            pass

    return {
        "evaluated": False,
        "status": "Not Evaluated",
        "message": "Benchmark evaluation has not been executed yet. Run scripts/evaluate.py to record real measurements.",
        "models": [],
    }
