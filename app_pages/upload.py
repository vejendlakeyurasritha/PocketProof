from __future__ import annotations

import streamlit as st

from app.database import session_scope
from app.models.document import Document
from app.services.document_ingest import ingest_document_bytes
from app.services.document_parser import DocumentParseError
from app.services.embedding_service import embed_single_document
from app.services.param2_client import Param2EmbeddingClient, Param2Error

st.title("Upload & privacy-first indexing")
st.caption(
    "Files stay stored locally. Sensitive identifiers (emails, phones, Aadhaar/PAN patterns, bank accounts) "
    "are masked before optional Param 2 embedding."
)

with st.container(border=True):
    local_only = st.checkbox(
        "Local-only storage (keep file searchable by keyword only, do not send text to Param 2)",
        value=False,
        key="up_local_only",
    )
    uploaded_files = st.file_uploader(
        "Upload PDF, DOCX, TXT, CSV, or image files",
        type=["pdf", "docx", "txt", "csv", "png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key="up_files",
    )

    if uploaded_files and st.button("Process uploaded files", icon=":material/upload_file:", type="primary"):
        results = []
        for uf in uploaded_files:
            raw = uf.read()
            with session_scope() as db:
                try:
                    doc, pii, exact_dup = ingest_document_bytes(
                        db,
                        uf.name,
                        raw,
                        local_only=local_only,
                        grant_consent=False,
                    )
                    results.append({
                        "id": doc.id,
                        "name": doc.original_filename,
                        "status": "duplicate_detected" if exact_dup else doc.indexing_status,
                        "pii": pii,
                        "dup_name": exact_dup.display_name if exact_dup else None,
                    })
                except DocumentParseError as exc:
                    results.append({"id": None, "name": uf.name, "status": "failed", "error": str(exc)})
        st.session_state["last_upload_batch"] = results

batch = st.session_state.get("last_upload_batch", [])
for idx, item in enumerate(batch):
    with st.container(border=True):
        st.markdown(f"**{item['name']}** — Status: `{item['status']}`")
        if item.get("error"):
            st.error(item["error"])
            continue
        if item.get("dup_name"):
            st.warning(f"Exact SHA-256 duplicate of: {item['dup_name']}")
        if item.get("pii"):
            st.info("Privacy masking applied: " + ", ".join(item["pii"]))

        doc_id = item["id"]
        with session_scope() as db:
            doc = db.query(Document).filter(Document.id == doc_id).first()
            if doc:
                edited_text = st.text_area(
                    "Review or edit redacted text before Param 2 indexing",
                    value=doc.redacted_preview_text or doc.extracted_text,
                    height=140,
                    key=f"edit_redacted_{doc.id}_{idx}",
                )
                if not doc.local_only:
                    if st.button(
                        "Consent & generate Param 2 embedding",
                        icon=":material/bolt:",
                        key=f"consent_idx_{doc.id}_{idx}",
                    ):
                        try:
                            doc.indexing_consent = True
                            embed_single_document(db, Param2EmbeddingClient(), doc, edited_text=edited_text)
                            st.success("Indexed with Param 2 Embedding.")
                        except Param2Error as exc:
                            st.error(str(exc))
