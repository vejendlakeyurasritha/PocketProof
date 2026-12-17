from __future__ import annotations

import datetime as dt

import httpx
import numpy as np

from app.config import Settings
from app.models.document import Document
from app.services.duplicate_detector import scan_duplicates
from app.services.embedding_service import embed_single_document
from app.services.param2_client import Param2EmbeddingClient


def test_version_grouping_and_cache_invalidation_and_persistence(test_client):
    # Upload two versions of Income Certificate with different dates
    r2023 = test_client.post(
        "/api/documents/upload",
        files={"file": ("Income_2023.txt", b"Annual Income Certificate\nApplicant: Aarav Kulkarni\nIssue Date: 2023-06-15\nExpiry Date: 2024-03-31\nCertified annual family income is INR 3,60,000.", "text/plain")},
    )
    r2026 = test_client.post(
        "/api/documents/upload",
        files={"file": ("Income_2026.txt", b"Annual Income Certificate\nApplicant: Aarav Kulkarni\nIssue Date: 2026-06-20\nExpiry Date: 2027-03-31\nCertified annual family income is INR 4,10,000.", "text/plain")},
    )
    assert r2023.status_code == 200 and r2026.status_code == 200
    id_2023 = r2023.json()["document"]["id"]
    id_2026 = r2026.json()["document"]["id"]

    # Embed both with deterministic unit-test transport (isolated within test only)
    from app import database
    settings = Settings(
        PARAM_API_KEY="unit-test-key",
        PARAM_API_URL="https://api.example.invalid/embed",
        PARAM_MODEL_ID="param2-unit",
    )

    def embed_handler(req: httpx.Request) -> httpx.Response:
        import json
        body = json.loads(req.content)
        vecs = []
        for idx, txt in enumerate(body["input"]):
            # Income certs point in close direction, slightly perturbed by year
            if "2023" in txt:
                vecs.append({"index": idx, "embedding": [0.95, 0.30, 0.05]})
            else:
                vecs.append({"index": idx, "embedding": [0.96, 0.28, 0.05]})
        return httpx.Response(200, json={"data": vecs})

    client = Param2EmbeddingClient(
        settings=settings,
        transport=httpx.MockTransport(embed_handler),
        spec_adapter_confirmed=True,
    )

    with database.session_scope() as db:
        d1 = db.query(Document).filter(Document.id == id_2023).first()
        d2 = db.query(Document).filter(Document.id == id_2026).first()
        d1.indexing_consent = True
        d2.indexing_consent = True
        embed_single_document(db, client, d1)
        embed_single_document(db, client, d2)

        groups = scan_duplicates(db, client=client, semantic_threshold=0.86)
        assert any(g.duplicate_type == "potentially_newer_version" for g in groups)

    # Editing extracted text invalidates stale embedding status
    patch_resp = test_client.patch(
        f"/api/documents/{id_2026}",
        json={"extracted_text": "Updated Annual Income Certificate\nIssue Date: 2026-06-20\nExpiry Date: 2027-03-31\nCertified income INR 4,20,000."},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["indexing_status"] == "awaiting_indexing_consent"

    # Collections & Reminders & ICS export
    col_resp = test_client.post(
        "/api/collections",
        json={"collection_name": "Income History", "document_ids": [id_2023, id_2026]},
    )
    assert col_resp.status_code == 200
    assert col_resp.json()["document_count"] == 2

    rem_resp = test_client.post(
        "/api/reminders",
        json={"document_id": id_2026, "reminder_date": "2027-03-01", "reminder_type": "expiry_30d"},
    )
    assert rem_resp.status_code == 200
    rem_id = rem_resp.json()["id"]
    ics_resp = test_client.get(f"/api/reminders/{rem_id}/ics")
    assert ics_resp.status_code == 200
    assert "BEGIN:VCALENDAR" in ics_resp.text


def test_readiness_mutually_exclusive_and_expired_handling(test_client):
    # Upload one valid Income Cert and one expired Income Cert + one Marksheet
    test_client.post(
        "/api/documents/upload",
        files={"file": ("Old_Income.txt", b"Income Certificate\nIssue Date: 2023-06-01\nExpiry Date: 2024-03-31\nAnnual family income INR 3,50,000.", "text/plain")},
    )
    test_client.post(
        "/api/documents/upload",
        files={"file": ("Sem8_Marksheet.txt", b"Semester VIII Examination Marksheet\nUniversity semester examination results SGPA 9.25.", "text/plain")},
    )

    # Match task in Telugu!
    match_resp = test_client.post("/api/tasks/match", json={"query": "నాకు స్కాలర్‌షిప్ అప్లై చేయాలి"})
    assert match_resp.status_code == 200
    assert len(match_resp.json()) >= 1

    rep = test_client.post("/api/tasks/task-scholarship/readiness", json={"manual_overrides": {}}).json()
    statuses = {item["requirement"]["requirement_name"]: item["status"] for item in rep["items"]}
    assert statuses["Academic Marksheet"] == "found_and_confirmed"
    assert statuses["Income Certificate"] == "expired"
    assert statuses["Bank Account Document"] == "not_found_in_indexed_documents"
