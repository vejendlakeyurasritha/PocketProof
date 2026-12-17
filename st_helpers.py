from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
BACKEND_DIR = PROJECT_ROOT / "backend"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

for path_str in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(PROJECT_ROOT)):
    if path_str not in sys.path:
        sys.path.insert(0, path_str)


def sync_secrets_to_env() -> None:
    """Bridge Streamlit Cloud st.secrets into os.environ safely without logging values."""
    keys = (
        "PARAM_API_KEY",
        "PARAM_API_URL",
        "PARAM_MODEL_ID",
        "APP_ENV",
        "APP_TIMEZONE",
    )
    try:
        secrets = st.secrets
        for k in keys:
            if k in secrets and secrets[k] and not os.environ.get(k):
                os.environ[k] = str(secrets[k])
    except Exception:
        # Local runs without .streamlit/secrets.toml use .env via app.config
        pass


sync_secrets_to_env()

from app.config import get_settings  # noqa: E402
from app.database import init_db, session_scope  # noqa: E402
from app.models.document import Document  # noqa: E402
from app.models.embedding import Embedding  # noqa: E402
from app.services.demo_seeder import seed_demo_documents, seed_reference_data  # noqa: E402
from app.services.embedding_service import embed_single_document, ensure_reference_embeddings  # noqa: E402
from app.services.param2_client import Param2EmbeddingClient, Param2Error  # noqa: E402

UI_TEXT: Dict[str, Dict[str, str]] = {
    "en": {
        "tagline": "Remember the meaning. Find the document.",
        "hero_title": "What document are you looking for?",
        "hero_sub": "Describe what you remember, in English, Telugu, or Hindi.",
        "search_placeholder": "e.g. Show me the document proving I completed my internship last summer...",
        "search_btn": "Search meaning",
        "samples": "Try multilingual sample queries",
    },
    "te": {
        "tagline": "అర్థాన్ని గుర్తుంచుకోండి. పత్రాన్ని కనుగొనండి.",
        "hero_title": "మీరు ఏ పత్రం కోసం వెతుకుతున్నారు?",
        "hero_sub": "మీకు గుర్తున్న విషయాన్ని తెలుగు, ఇంగ్లీష్ లేదా హిందీలో వివరించండి.",
        "search_placeholder": "ఉదా: గత సంవత్సరం నేను ఇంటర్న్‌షిప్ పూర్తి చేసిన సర్టిఫికెట్ ఎక్కడ ఉంది?",
        "search_btn": "అర్థంతో వెతకండి",
        "samples": "వివిధ భాషల్లో నమూనా ప్రశ్నలు",
    },
    "hi": {
        "tagline": "अर्थ याद रखें। दस्तावेज़ खोजें।",
        "hero_title": "आप कौन सा दस्तावेज़ ढूंढ रहे हैं?",
        "hero_sub": "जो आपको याद है, हिंदी, अंग्रेज़ी या तेलुगु में लिखें।",
        "search_placeholder": "उदा: मुझे अपना इंटर्नशिप पूरा करने का प्रमाण पत्र दिखाओ।",
        "search_btn": "अर्थ से खोजें",
        "samples": "विभिन्न भाषाओं में नमूना खोज",
    },
}


@st.cache_resource
def bootstrap_storage() -> Dict[str, object]:
    """Initialize SQLite schema and ensure 100 synthetic demo documents exist."""
    settings = get_settings()
    settings.ensure_directories()
    init_db()

    with session_scope() as db:
        seed_reference_data(db)
        doc_count = db.query(Document).count()
        if doc_count == 0:
            manifest = settings.synthetic_docs_dir / "manifest.json"
            if not manifest.exists():
                from generate_demo_documents import generate_all

                generate_all()
            seed_demo_documents(db, grant_consent=False, reset=False)

    return {"initialized": True}


def get_index_counts() -> Dict[str, int]:
    with session_scope() as db:
        total_docs = db.query(Document).count()
        indexed_docs = db.query(Document).filter(Document.indexing_status == "indexed").count()
        emb_rows = db.query(Embedding).count()
    return {"total_docs": total_docs, "indexed_docs": indexed_docs, "embeddings": emb_rows}


def index_demo_documents_live() -> Dict[str, int]:
    """Generate Param 2 embeddings for all non-local documents (used on Streamlit Cloud first boot or user click)."""
    client = Param2EmbeddingClient()
    if not client.is_configured() or not client.spec_confirmed:
        raise Param2Error("Param 2 credentials or PARAM_API_SPEC.md are not configured.")

    with session_scope() as db:
        ref_res = ensure_reference_embeddings(db, client)
        docs = (
            db.query(Document)
            .filter(
                Document.local_only.is_(False),
                (Document.indexing_consent.is_(True)) | (Document.is_demo.is_(True)),
            )
            .all()
        )
        new_vecs = 0
        for doc in docs:
            if doc.is_demo and not doc.indexing_consent:
                doc.indexing_consent = True
            new_vecs += embed_single_document(db, client, doc)
    return {"indexed_docs": len(docs), "new_vectors": new_vecs, "ref_vectors": ref_res["embedded_references"]}
