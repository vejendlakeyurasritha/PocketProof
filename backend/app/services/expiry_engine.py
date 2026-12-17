from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.reminder import Reminder
from app.services.duplicate_detector import scan_duplicates
from app.services.semantic_search import to_document_summary
from app.utils.dates import compute_validity_status, today_kolkata


def get_document_health_summary(db: Session) -> Dict[str, Any]:
    """Compute deterministic document validity, expiry buckets, and review counts in Asia/Kolkata."""
    docs: List[Document] = db.query(Document).all()
    today = today_kolkata()

    buckets: Dict[str, List[Dict[str, Any]]] = {
        "valid": [],
        "expiring_7d": [],
        "expiring_30d": [],
        "expired": [],
        "unknown": [],
        "requires_review": [],
    }

    for doc in docs:
        status, days_left = compute_validity_status(doc.expiry_date, reference_date=today)
        summary = to_document_summary(doc).model_dump()
        buckets[status].append(summary)

        if doc.indexing_status in ("manual_description_required", "awaiting_indexing_consent", "failed"):
            buckets["requires_review"].append(summary)

    duplicates = scan_duplicates(db)
    reminders = (
        db.query(Reminder)
        .order_by(Reminder.reminder_date.asc())
        .all()
    )

    return {
        "timezone": "Asia/Kolkata",
        "reference_date": today.isoformat(),
        "counts": {
            "total": len(docs),
            "valid": len(buckets["valid"]),
            "expiring_7d": len(buckets["expiring_7d"]),
            "expiring_30d": len(buckets["expiring_30d"]),
            "expired": len(buckets["expired"]),
            "unknown": len(buckets["unknown"]),
            "requires_review": len(buckets["requires_review"]),
            "potential_duplicate_groups": len(duplicates),
        },
        "buckets": buckets,
        "upcoming_reminders": [
            {
                "id": r.id,
                "document_id": r.document_id,
                "reminder_date": r.reminder_date.isoformat(),
                "reminder_type": r.reminder_type,
                "status": r.status,
                "notes": r.notes,
            }
            for r in reminders
        ],
    }


def generate_reminder_ics(reminder: Reminder, doc: Document) -> str:
    """Generate a valid RFC 5545 .ics calendar file for a document reminder."""
    dt_str = reminder.reminder_date.strftime("%Y%m%d")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = f"PocketProof Reminder: {doc.display_name} ({reminder.reminder_type})"
    desc = reminder.notes or f"Document validity check for {doc.display_name}. Expiry: {doc.expiry_date or 'Not set'}"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//PocketProof//Document Health//EN",
        "BEGIN:VEVENT",
        f"UID:{reminder.id}@pocketproof.local",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{dt_str}",
        f"SUMMARY:{summary}",
        f"DESCRIPTION:{desc}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"
