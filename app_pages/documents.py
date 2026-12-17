from __future__ import annotations

import pandas as pd
import streamlit as st

from app.config import get_settings
from app.database import session_scope
from app.models.document import Document
from app.services.document_classifier import suggest_categories_for_document
from app.services.semantic_search import to_document_summary
from app.services.vector_store import cosine_similarity_scores, delete_document_embeddings, load_entity_matrix
from app.utils.security import safe_resolve_under

st.title("Documents & interactive preview")
st.caption("Browse, filter, inspect original passages, discover related records, and manage local files.")

with session_scope() as db:
    docs = [to_document_summary(d) for d in db.query(Document).order_by(Document.created_at.desc()).all()]
    categories = ["All"] + sorted({d.document_category for d in docs})

col_f1, col_f2, col_f3 = st.columns([2, 1, 1])
text_filter = col_f1.text_input("Filter by name, filename, or text", key="docs_text_filter")
cat_filter = col_f2.selectbox("Category", options=categories, key="docs_cat_filter")
fav_only = col_f3.checkbox("Favourites only", key="docs_fav_only")

filtered = []
for d in docs:
    if cat_filter != "All" and d.document_category != cat_filter:
        continue
    if fav_only and not d.is_favourite:
        continue
    if text_filter.strip():
        ql = text_filter.strip().lower()
        if ql not in f"{d.display_name} {d.original_filename} {d.document_type or ''} {d.text_snippet or ''}".lower():
            continue
    filtered.append(d)

table_rows = [
    {
        "ID": d.id,
        "Display name": d.display_name,
        "Filename": d.original_filename,
        "Category": d.document_category,
        "Type": d.document_type or "—",
        "Issue date": d.issue_date.isoformat() if d.issue_date else "—",
        "Expiry date": d.expiry_date.isoformat() if d.expiry_date else "—",
        "Status": d.indexing_status,
    }
    for d in filtered
]
st.dataframe(
    pd.DataFrame(table_rows),
    width="stretch",
    hide_index=True,
    alt="Filtered list of locally stored personal documents with categories, dates, and indexing statuses",
)

if not filtered:
    st.info("No documents match the current filter.")
    st.stop()

doc_ids = [d.id for d in filtered]
default_id = st.session_state.get("selected_doc_id", doc_ids[0])
if default_id not in doc_ids:
    default_id = doc_ids[0]

selected_id = st.selectbox(
    "Select document to preview & manage",
    options=doc_ids,
    index=doc_ids.index(default_id),
    format_func=lambda did: next((f"{d.display_name} ({d.original_filename})" for d in filtered if d.id == did), did),
    key="doc_preview_selector",
)
st.session_state["selected_doc_id"] = selected_id

settings = get_settings()
with session_scope() as db:
    doc = db.query(Document).filter(Document.id == selected_id).first()
    if not doc:
        st.error("Document not found.")
        st.stop()

    suggestions = suggest_categories_for_document(db, doc)
    left_pane, right_pane = st.columns([3, 2])

    with left_pane:
        with st.container(border=True):
            st.subheader(doc.display_name)
            st.caption(
                f"Filename: `{doc.original_filename}` • Script: {doc.detected_script} • Pages: {doc.page_count}"
            )
            fpath = safe_resolve_under(settings.documents_dir, doc.stored_filename)
            if fpath.exists():
                file_bytes = fpath.read_bytes()
                if doc.mime_type.startswith("image/"):
                    st.image(file_bytes, alt=f"Preview of uploaded image {doc.original_filename}")
                elif doc.mime_type == "application/pdf":
                    try:
                        st.pdf(file_bytes, alt=f"PDF preview of {doc.display_name}")
                    except Exception:
                        pass
                st.download_button(
                    "Download original file",
                    data=file_bytes,
                    file_name=doc.original_filename,
                    mime=doc.mime_type,
                    icon=":material/download:",
                    type="primary",
                )
            st.markdown("**Extracted local text**")
            st.text_area(
                "Extracted text",
                value=doc.extracted_text or "No embedded text available.",
                height=260,
                disabled=True,
                label_visibility="collapsed",
                key=f"ext_view_{doc.id}",
            )

    with right_pane:
        with st.container(border=True):
            st.subheader("Metadata & actions")
            if suggestions:
                st.caption(f"Suggested category: {suggestions[0]['category']}")
            with st.form(f"edit_meta_{doc.id}"):
                new_name = st.text_input("Display name", value=doc.display_name)
                new_cat = st.selectbox(
                    "Category",
                    options=sorted({c for c in categories if c != "All"} | {doc.document_category}),
                    index=sorted({c for c in categories if c != "All"} | {doc.document_category}).index(doc.document_category),
                )
                new_type = st.text_input("Document type", value=doc.document_type or "")
                new_issuer = st.text_input("Issuer", value=doc.issuer or "")
                fav_val = st.checkbox("Favourite", value=doc.is_favourite)
                if st.form_submit_button("Save metadata", icon=":material/save:"):
                    doc.display_name = new_name.strip() or doc.display_name
                    doc.document_category = new_cat
                    doc.document_type = new_type.strip() or None
                    doc.issuer = new_issuer.strip() or None
                    doc.is_favourite = fav_val
                    db.commit()
                    st.success("Metadata updated.")
                    st.rerun()

            confirm_del = st.checkbox("Confirm permanent deletion", key=f"chk_del_{doc.id}")
            if st.button("Delete document", icon=":material/delete:", disabled=not confirm_del, key=f"btn_del_{doc.id}"):
                delete_document_embeddings(db, doc.id, [c.id for c in doc.chunks])
                if fpath.exists():
                    fpath.unlink()
                db.delete(doc)
                db.commit()
                st.success("Document permanently deleted.")
                st.rerun()

        with st.container(border=True):
            st.subheader("Related documents")
            other_docs = db.query(Document).filter(Document.id != doc.id).all()
            other_map = {o.id: o for o in other_docs}
            t_ids, t_vec = load_entity_matrix(db, "document", entity_ids=[doc.id])
            c_ids, c_mat = load_entity_matrix(db, "document", entity_ids=list(other_map.keys()))
            rel_list = []
            if t_vec is not None and c_mat is not None and len(t_ids) == 1:
                sims = cosine_similarity_scores(c_mat, t_vec[0])
                for cid, sc in sorted(zip(c_ids, sims.tolist()), key=lambda x: x[1], reverse=True)[:5]:
                    if sc >= 0.45 and cid in other_map:
                        rel_list.append((other_map[cid], sc))
            if not rel_list:
                for o in other_docs:
                    if o.document_category == doc.document_category:
                        rel_list.append((o, 0.0))
                        if len(rel_list) >= 4:
                            break
            for rel_doc, sc in rel_list:
                lbl = f"{rel_doc.display_name} ({sc:.2f})" if sc > 0 else f"{rel_doc.display_name} (same category)"
                if st.button(lbl, key=f"rel_btn_{doc.id}_{rel_doc.id}", width="stretch"):
                    st.session_state["selected_doc_id"] = rel_doc.id
                    st.rerun()
