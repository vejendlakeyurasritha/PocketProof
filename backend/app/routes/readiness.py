from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.checklist import ChecklistRequirement
from app.models.document import Document
from app.models.reminder import Reminder
from app.models.task import Task
from app.schemas.common import (
    BundleDownloadRequest,
    ReadinessReportOut,
    ReadinessRequest,
    ReminderCreateIn,
    ReminderOut,
    TaskCreateIn,
    TaskMatchCandidate,
    TaskMatchRequest,
    TaskOut,
)
from app.services.expiry_engine import generate_reminder_ics
from app.services.readiness_engine import build_documents_zip, evaluate_task_readiness, match_task_from_query
from app.utils.security import validate_archive_entry_name

router = APIRouter(prefix="/api", tags=["readiness_and_reminders"])


@router.get("/tasks", response_model=List[TaskOut])
def list_tasks(db: Session = Depends(get_db)):
    return db.query(Task).order_by(Task.is_custom.asc(), Task.task_name.asc()).all()


@router.post("/tasks", response_model=TaskOut)
def create_custom_task(payload: TaskCreateIn, db: Session = Depends(get_db)):
    existing = db.query(Task).filter(Task.task_name == payload.task_name.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="A task checklist with this name already exists.")

    task = Task(
        task_name=payload.task_name.strip(),
        task_description=payload.task_description.strip(),
        translated_labels={"en": payload.task_name.strip()},
        source_reference=payload.source_reference.strip(),
        checklist_version=payload.checklist_version.strip(),
        is_custom=True,
    )
    db.add(task)
    db.flush()

    for req in payload.requirements:
        db.add(
            ChecklistRequirement(
                task_id=task.id,
                requirement_name=req.requirement_name.strip(),
                requirement_description=req.requirement_description.strip(),
                accepted_document_types=req.accepted_document_types,
                required_or_optional=req.required_or_optional,
                validity_requirement=req.validity_requirement,
                source_reference=req.source_reference,
            )
        )
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/match", response_model=List[TaskMatchCandidate])
def match_tasks(payload: TaskMatchRequest, db: Session = Depends(get_db)):
    return match_task_from_query(db, payload.query)


@router.post("/tasks/{task_id}/readiness", response_model=ReadinessReportOut)
def task_readiness(
    task_id: str,
    payload: ReadinessRequest = ReadinessRequest(),
    db: Session = Depends(get_db),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task checklist not found.")
    return evaluate_task_readiness(db, task, manual_overrides=payload.manual_overrides)


@router.post("/bundles/download")
def download_bundle(payload: BundleDownloadRequest, db: Session = Depends(get_db)):
    try:
        zip_bytes = build_documents_zip(db, payload.document_ids)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    safe_zip_name = validate_archive_entry_name(f"{payload.bundle_name}.zip")
    if not safe_zip_name.lower().endswith(".zip"):
        safe_zip_name += ".zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{safe_zip_name}"'},
    )


@router.get("/reminders", response_model=List[ReminderOut])
def list_reminders(db: Session = Depends(get_db)):
    reminders = db.query(Reminder).order_by(Reminder.reminder_date.asc()).all()
    docs = {d.id: d.display_name for d in db.query(Document).all()}
    out: List[ReminderOut] = []
    for r in reminders:
        item = ReminderOut.model_validate(r)
        item.document_name = docs.get(r.document_id)
        out.append(item)
    return out


@router.post("/reminders", response_model=ReminderOut)
def create_reminder(payload: ReminderCreateIn, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == payload.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    rem = Reminder(
        document_id=doc.id,
        reminder_date=payload.reminder_date,
        reminder_type=payload.reminder_type,
        status="pending",
        notes=payload.notes,
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    out = ReminderOut.model_validate(rem)
    out.document_name = doc.display_name
    return out


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: str, db: Session = Depends(get_db)) -> Dict[str, bool]:
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    db.delete(rem)
    db.commit()
    return {"deleted": True}


@router.get("/reminders/{reminder_id}/ics")
def export_reminder_ics(reminder_id: str, db: Session = Depends(get_db)):
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    doc = db.query(Document).filter(Document.id == rem.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    ics_text = generate_reminder_ics(rem, doc)
    return Response(
        content=ics_text,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="pocketproof_reminder_{rem.id[:8]}.ics"'},
    )
