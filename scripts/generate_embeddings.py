from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.database import init_db, session_scope
from app.models.document import Document
from app.services.embedding_service import embed_single_document, ensure_reference_embeddings
from app.services.param2_client import Param2EmbeddingClient, Param2Error


def main() -> None:
    init_db()
    client = Param2EmbeddingClient()
    health = client.health_check()
    if health["status"] != "ready":
        print("Param 2 not ready:", health["message"])
        sys.exit(1)

    with session_scope() as db:
        ref_res = ensure_reference_embeddings(db, client)
        docs = db.query(Document).filter(Document.local_only.is_(False)).all()
        embedded = 0
        for doc in docs:
            doc.indexing_consent = True
            embed_single_document(db, client, doc)
            embedded += 1
    print(f"Indexed {embedded} documents and {ref_res['embedded_references']} reference descriptions.")
    print("Usage stats:", client.get_usage_statistics())


if __name__ == "__main__":
    main()
