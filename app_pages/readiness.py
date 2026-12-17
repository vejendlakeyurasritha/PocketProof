from __future__ import annotations

import streamlit as st

from app.database import session_scope
from app.models.document import Document
from app.models.task import Task
from app.services.readiness_engine import build_documents_zip, evaluate_task_readiness, match_task_from_query
from app.services.semantic_search import to_document_summary

st.title("Purpose-based document readiness")
st.caption("Describe a task in English, Telugu, or Hindi, or choose a checklist to verify readiness and export a ZIP bundle.")

st.session_state.setdefault("readiness_task_id", "task-scholarship")
st.session_state.setdefault("readiness_overrides", {})

with st.form("task_match_form", border=True):
    col_g, col_b = st.columns([4, 1], vertical_alignment="bottom")
    goal_text = col_g.text_input(
        "What task are you preparing for?",
        placeholder="e.g. I want to apply for a scholarship / నాకు స్కాలర్‌షిప్ అప్లై చేయాలి",
        key="goal_query_input",
    )
    match_clicked = col_b.form_submit_button("Match task", icon=":material/auto_awesome:", type="primary", width="stretch")

if match_clicked and goal_text.strip():
    with session_scope() as db:
        candidates = match_task_from_query(db, goal_text.strip())
        if candidates:
            st.session_state["readiness_task_id"] = candidates[0].task.id
            st.session_state["readiness_overrides"] = {}

with session_scope() as db:
    tasks = [
        {"id": t.id, "task_name": t.task_name}
        for t in db.query(Task).order_by(Task.is_custom.asc(), Task.task_name.asc()).all()
    ]
    all_docs = [to_document_summary(d) for d in db.query(Document).order_by(Document.display_name.asc()).all()]

task_ids = [t["id"] for t in tasks]
selected_task_id = st.selectbox(
    "Select task checklist",
    options=task_ids,
    index=task_ids.index(st.session_state["readiness_task_id"]) if st.session_state["readiness_task_id"] in task_ids else 0,
    format_func=lambda tid: next((t["task_name"] for t in tasks if t["id"] == tid), tid),
    key="readiness_task_select",
)
if selected_task_id != st.session_state["readiness_task_id"]:
    st.session_state["readiness_task_id"] = selected_task_id
    st.session_state["readiness_overrides"] = {}

with session_scope() as db:
    task_obj = db.query(Task).filter(Task.id == selected_task_id).first()
    if not task_obj:
        st.error("Task checklist not found.")
        st.stop()
    report = evaluate_task_readiness(db, task_obj, manual_overrides=st.session_state["readiness_overrides"])

    with st.container(border=True):
        m1, m2, m3 = st.columns(3)
        m1.metric("Readiness", f"{report.readiness_percentage}%", border=True, height="stretch")
        m2.metric(
            "Mandatory confirmed",
            f"{report.confirmed_required_count} / {report.total_required_count}",
            border=True,
            height="stretch",
        )
        m3.metric(
            "Matching mode",
            "Param 2 Semantic" if report.matching_mode == "param2_semantic" else "Deterministic",
            border=True,
            height="stretch",
        )
        st.progress(min(1.0, report.readiness_percentage / 100.0))
        st.caption(f"Checklist source: {report.task.source_reference} (v{report.task.checklist_version})")

        if report.confirmed_document_ids:
            zip_bytes = build_documents_zip(db, report.confirmed_document_ids)
            st.download_button(
                f"Download confirmed bundle ZIP ({len(report.confirmed_document_ids)} docs)",
                data=zip_bytes,
                file_name=f"{report.task.task_name.replace(' ', '_')}_Bundle.zip",
                mime="application/zip",
                icon=":material/folder_zip:",
                type="primary",
            )

doc_choices = [""] + [d.id for d in all_docs]
doc_labels = {d.id: f"{d.display_name} ({d.original_filename})" for d in all_docs}
doc_labels[""] = "-- Auto / Unassigned --"

for item in report.items:
    req = item.requirement
    with st.container(border=True):
        left, right = st.columns([3, 2], vertical_alignment="center")
        status_label = item.status.replace("_", " ").title()
        left.markdown(f"**{req.requirement_name}** ({req.required_or_optional}) — `{status_label}`")
        left.caption(f"{req.requirement_description} | Evidence: {item.evidence}")

        current_val = st.session_state["readiness_overrides"].get(req.id)
        if current_val is None and item.matched_document is not None:
            current_val = item.matched_document.id
        if current_val not in doc_choices:
            current_val = ""

        chosen = right.selectbox(
            f"Document for {req.requirement_name}",
            options=doc_choices,
            index=doc_choices.index(current_val),
            format_func=lambda did: doc_labels.get(did, did),
            key=f"ovr_{selected_task_id}_{req.id}",
        )
        if chosen != (item.matched_document.id if item.matched_document else ""):
            if chosen:
                st.session_state["readiness_overrides"][req.id] = chosen
            elif req.id in st.session_state["readiness_overrides"]:
                del st.session_state["readiness_overrides"][req.id]
