from __future__ import annotations

import pandas as pd
import streamlit as st

from app.database import session_scope
from app.models.document import Document
from app.models.reminder import Reminder
from app.services.duplicate_detector import scan_duplicates
from app.services.expiry_engine import generate_reminder_ics, get_document_health_summary
from app.services.vector_store import delete_document_embeddings
from app.utils.security import safe_resolve_under
from app.config import get_settings

st.title("Document health & duplicate review")
st.caption("Deterministic expiry tracking in Asia/Kolkata and 3-tier duplicate/version inspection (no auto-deletion).")

tab_health, tab_dups = st.tabs(["Expiry & reminders", "Duplicates & versions"], on_change="rerun")

if tab_health.open:
    with tab_health:
        with session_scope() as db:
            summary = get_document_health_summary(db)
            reminders = db.query(Reminder).order_by(Reminder.reminder_date.asc()).all()
            docs_map = {d.id: d for d in db.query(Document).all()}
            reminder_rows = []
            for r in reminders:
                doc = docs_map.get(r.document_id)
                if doc:
                    reminder_rows.append({
                        "id": r.id,
                        "doc_name": doc.display_name,
                        "reminder_date": r.reminder_date,
                        "reminder_type": r.reminder_type,
                        "notes": r.notes,
                        "ics_data": generate_reminder_ics(r, doc),
                    })

        cnt = summary["counts"]
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Valid", cnt["valid"], border=True, height="stretch")
        c2.metric("Expiring <=7d", cnt["expiring_7d"], border=True, height="stretch")
        c3.metric("Expiring <=30d", cnt["expiring_30d"], border=True, height="stretch")
        c4.metric("Expired", cnt["expired"], border=True, height="stretch")
        c5.metric("Unknown validity", cnt["unknown"], border=True, height="stretch")

        urgent = summary["buckets"]["expiring_7d"] + summary["buckets"]["expiring_30d"] + summary["buckets"]["expired"]
        if urgent:
            df_urgent = pd.DataFrame([
                {
                    "Document": d["display_name"],
                    "Filename": d["original_filename"],
                    "Expiry date": d["expiry_date"],
                    "Days left": d["days_until_expiry"],
                    "Status": d["validity_status"],
                }
                for d in urgent
            ])
            st.dataframe(
                df_urgent,
                width="stretch",
                hide_index=True,
                alt="Documents that are expired or expiring within 30 days",
            )

        st.subheader("Reminders & ICS calendar export")
        for r in reminder_rows:
            with st.container(border=True):
                col_l, col_r = st.columns([3, 1], vertical_alignment="center")
                col_l.markdown(f"**{r['doc_name']}** — Reminder: `{r['reminder_date']}` ({r['reminder_type']})")
                if r["notes"]:
                    col_l.caption(r["notes"])
                col_r.download_button(
                    "Export .ICS",
                    data=r["ics_data"],
                    file_name=f"pocketproof_reminder_{r['id'][:8]}.ics",
                    mime="text/calendar",
                    icon=":material/calendar_month:",
                    key=f"ics_{r['id']}",
                )

if tab_dups.open:
    with tab_dups:
        settings = get_settings()
        with session_scope() as db:
            groups = scan_duplicates(db)

        st.caption(f"Detected {len(groups)} duplicate or version groups.")
        for g in groups:
            with st.container(border=True):
                st.markdown(f"**{g.label}** (`{g.duplicate_type}`)")
                st.caption(g.reason)
                for item in g.items:
                    d = item.document
                    c_info, c_act = st.columns([4, 1], vertical_alignment="center")
                    c_info.write(
                        f"- **{d.display_name}** (`{d.original_filename}`) | Issue: {d.issue_date or 'N/A'} | "
                        f"Owner: {d.owner_label or 'Unset'} | Similarity: {item.similarity_score:.2f} — {item.comparison_notes}"
                    )
                    if c_act.button("Delete copy", icon=":material/delete:", key=f"dup_del_{g.group_id}_{d.id}"):
                        with session_scope() as db_del:
                            target = db_del.query(Document).filter(Document.id == d.id).first()
                            if target:
                                delete_document_embeddings(db_del, target.id, [c.id for c in target.chunks])
                                fpath = safe_resolve_under(settings.documents_dir, target.stored_filename)
                                if fpath.exists():
                                    fpath.unlink()
                                db_del.delete(target)
                                db_del.commit()
                        st.success(f"Deleted {d.original_filename}")
                        st.rerun()
