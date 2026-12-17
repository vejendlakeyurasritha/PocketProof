from __future__ import annotations

import streamlit as st

from st_helpers import bootstrap_storage, get_index_counts, index_demo_documents_live
from app.services.param2_client import Param2EmbeddingClient, Param2Error

st.set_page_config(
    page_title="PocketProof — Multilingual Document Intelligence",
    page_icon=":material/verified_user:",
    layout="wide",
)

bootstrap_storage()

st.session_state.setdefault("ui_lang", "en")
st.session_state.setdefault("search_query", "")
st.session_state.setdefault("selected_doc_id", "DOC001")

# Sidebar controls (language + Param 2 status + cloud indexing helper)
with st.sidebar:
    st.markdown("### PocketProof")
    st.caption("Remember the meaning. Find the document.")

    lang_choice = st.segmented_control(
        "Interface language",
        options=["en", "te", "hi"],
        format_func=lambda x: {"en": "EN", "te": "తెలుగు", "hi": "हिन्दी"}[x],
        default=st.session_state["ui_lang"],
        key="lang_selector",
    )
    if lang_choice:
        st.session_state["ui_lang"] = lang_choice

    st.divider()
    client = Param2EmbeddingClient()
    health = client.health_check()
    counts = get_index_counts()

    if health["status"] == "ready":
        st.success(
            f"Param 2 API: Connected ({counts['indexed_docs']}/{counts['total_docs']} indexed)",
            icon=":material/check_circle:",
            title="BharatGen Param 2",
        )
        if counts["indexed_docs"] < counts["total_docs"]:
            if st.button(
                "Index demo docs with Param 2",
                icon=":material/bolt:",
                type="primary",
                width="stretch",
                key="sidebar_index_demo",
            ):
                with st.spinner("Generating BharatGen Param 2 embeddings..."):
                    try:
                        res = index_demo_documents_live()
                        st.success(
                            f"Indexed {res['indexed_docs']} docs ({res['new_vectors']} new vectors)."
                        )
                        st.rerun()
                    except Param2Error as exc:
                        st.error(str(exc))
    else:
        st.warning(
            "Param 2 API awaiting key in Secrets/.env. Keyword/BM25 fallback active.",
            icon=":material/warning:",
            title="Param 2 Status",
        )

pages = [
    st.Page("app_pages/home_search.py", title="Semantic search", icon=":material/search:", default=True),
    st.Page("app_pages/documents.py", title="Documents & preview", icon=":material/description:"),
    st.Page("app_pages/upload.py", title="Upload & privacy", icon=":material/upload_file:"),
    st.Page("app_pages/readiness.py", title="Task readiness", icon=":material/fact_check:"),
    st.Page("app_pages/health_duplicates.py", title="Health & duplicates", icon=":material/health_and_safety:"),
    st.Page("app_pages/evaluation_settings.py", title="Evaluation & settings", icon=":material/analytics:"),
]

nav = st.navigation(pages)
nav.run()
