from __future__ import annotations

import datetime as dt
from pathlib import Path

import streamlit as st

from st_helpers import UI_TEXT, get_index_counts
from app.config import get_settings
from app.database import session_scope
from app.models.document import Document
from app.schemas.search import SearchFilters
from app.services.duplicate_detector import scan_duplicates
from app.services.semantic_search import search_documents
from app.utils.dates import compute_validity_status, today_kolkata
from app.utils.security import safe_resolve_under

lang = st.session_state.get("ui_lang", "en")
copy = UI_TEXT.get(lang, UI_TEXT["en"])

st.title(copy["hero_title"])
st.caption(copy["hero_sub"])

# KPI Row
counts = get_index_counts()
with session_scope() as db:
    all_docs = db.query(Document).all()
    today = today_kolkata()
    expiring_soon = sum(
        1 for d in all_docs if compute_validity_status(d.expiry_date, today)[0] in ("expiring_7d", "expiring_30d")
    )
    dup_groups = len(scan_duplicates(db))

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total documents", counts["total_docs"], border=True, height="stretch")
c2.metric("Indexed (Param 2)", counts["indexed_docs"], border=True, height="stretch")
c3.metric("Expiring soon", expiring_soon, border=True, height="stretch")
c4.metric("Duplicate groups", dup_groups, border=True, height="stretch")

st.space("small")

# Search Form
with st.form("semantic_search_form", border=True):
    col_q, col_mode = st.columns([4, 1], vertical_alignment="bottom")
    query_input = col_q.text_input(
        "Natural language query",
        value=st.session_state.get("search_query", ""),
        placeholder=copy["search_placeholder"],
        key="search_query_box",
    )
    mode_choice = col_mode.selectbox(
        "Retrieval mode",
        options=["auto", "semantic", "keyword"],
        format_func=lambda m: {"auto": "Auto (Param 2)", "semantic": "Param 2 Semantic", "keyword": "Keyword / BM25"}[m],
        key="search_mode_box",
    )

    col_cat, col_year, col_btn = st.columns([2, 1, 1], vertical_alignment="bottom")
    with session_scope() as db:
        cat_options = ["All"] + sorted({d.document_category for d in db.query(Document).all()})
    selected_cat = col_cat.selectbox("Category filter", options=cat_options, key="search_cat_box")
    year_input = col_year.text_input("Issue year (optional)", placeholder="e.g. 2025", key="search_year_box")
    submitted = col_btn.form_submit_button(
        copy["search_btn"],
        icon=":material/search:",
        type="primary",
        width="stretch",
    )

if submitted:
    st.session_state["search_query"] = query_input.strip()

# Multilingual sample queries
st.caption(copy["samples"])
samples = [
    ("Telugu (Demo A)", "గత సంవత్సరం నేను ఇంటర్న్‌షిప్ పూర్తి చేసిన సర్టిఫికెట్ ఎక్కడ ఉంది?"),
    ("English (Internship)", "Show me the document proving that I completed my internship last summer."),
    ("Hindi (Internship)", "मुझे अपना इंटर्नशिप पूरा करने का प्रमाण पत्र दिखाओ।"),
    ("Telugu (Laptop Bill)", "నా ల్యాప్‌టాప్ కొన్న బిల్లు చూపించు."),
    ("Hindi (Income)", "मेरा आय प्रमाण पत्र दिखाओ।"),
    ("English (No Match)", "Find my international scuba diving license from Maldives."),
]
with st.container(horizontal=True):
    for idx, (label, sample_q) in enumerate(samples):
        if st.button(label, key=f"sample_q_{idx}", width="content"):
            st.session_state["search_query"] = sample_q
            st.rerun()

active_query = st.session_state.get("search_query", "").strip()
if active_query:
    filters = SearchFilters(
        category=None if selected_cat == "All" else selected_cat,
        year=int(year_input.strip()) if year_input.strip().isdigit() else None,
    )
    with session_scope() as db:
        try:
            resp = search_documents(db, active_query, mode=mode_choice, top_k=10, filters=filters)
        except Exception as exc:
            st.error(f"Search failed: {exc}")
            resp = None

    if resp is not None:
        mode_badge = "BharatGen Param 2 Semantic" if resp.param2_used else "Keyword / BM25 Fallback"
        st.subheader(f"Results for: {resp.query}")
        st.caption(f"Mode: {mode_badge} • Matches: {resp.total_matches} • Latency: {resp.latency_ms} ms")

        if resp.message:
            st.info(resp.message, icon=":material/info:")

        if resp.date_chips:
            st.caption("Detected timeframe options: " + " | ".join(c.label for c in resp.date_chips))

        if not resp.results:
            st.warning("No matching documents passed the relevance threshold.")
        else:
            settings = get_settings()
            for rank, item in enumerate(resp.results, start=1):
                doc = item.document
                with st.container(border=True):
                    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
                    top_l.markdown(f"**#{rank} — {doc.display_name}**")
                    top_l.caption(
                        f"File: `{doc.original_filename}` • Category: {doc.document_category} • "
                        f"Type: {doc.document_type or 'General'} • Issued: {doc.issue_date or 'Not set'}"
                    )
                    score_txt = (
                        f"Similarity: {item.semantic_score:.3f}"
                        if item.semantic_score is not None
                        else f"Score: {item.score:.3f}"
                    )
                    top_r.metric("Relevance", score_txt)

                    for p in item.matching_passages[:1]:
                        st.markdown(f"> **Page {p.page_number}:** {p.text}")

                    st.caption(f"Evidence: {item.explanation}")

                    with st.container(horizontal=True):
                        if st.button("Open preview", icon=":material/visibility:", key=f"prev_{doc.id}_{rank}"):
                            st.session_state["selected_doc_id"] = doc.id
                            st.switch_page("app_pages/documents.py")
                        with session_scope() as db_dl:
                            db_doc = db_dl.query(Document).filter(Document.id == doc.id).first()
                            if db_doc:
                                fpath = safe_resolve_under(settings.documents_dir, db_doc.stored_filename)
                                if fpath.exists():
                                    st.download_button(
                                        "Download file",
                                        data=fpath.read_bytes(),
                                        file_name=db_doc.original_filename,
                                        mime=db_doc.mime_type,
                                        icon=":material/download:",
                                        key=f"dl_{doc.id}_{rank}",
                                    )
