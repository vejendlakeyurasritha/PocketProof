from __future__ import annotations

import datetime as dt
import io
import zipfile

import fitz
import httpx
import numpy as np
import pytest

from app.config import Settings
from app.services.document_chunker import chunk_document_pages
from app.services.document_parser import PageText, parse_document_bytes
from app.services.metadata_extractor import extract_deterministic_metadata
from app.services.param2_client import (
    Param2AuthError,
    Param2EmbeddingClient,
    Param2Error,
    Param2RateLimitError,
    Param2ValidationError,
)
from app.services.privacy_service import redact_sensitive_identifiers
from app.utils.dates import compute_validity_status


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_textbox(fitz.Rect(50, 50, 540, 780), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_text_extraction_and_scanned_pdf_detection():
    pdf_bytes = _make_pdf_bytes("Internship Completion Certificate\nSuccessfully completed internship from 1 May 2025 to 30 July 2025.")
    parsed = parse_document_bytes("cert.pdf", pdf_bytes)
    assert parsed.mime_type == "application/pdf"
    assert parsed.manual_description_required is False
    assert "Internship Completion Certificate" in parsed.full_text

    # Scanned / empty-text PDF
    empty_pdf = _make_pdf_bytes("")
    scanned = parse_document_bytes("scan.pdf", empty_pdf)
    assert scanned.manual_description_required is True
    assert "Scanned" in (scanned.notice or "")

    # Invalid signature rejected
    with pytest.raises(Exception):
        parse_document_bytes("fake.pdf", b"not a real pdf")


def test_chunking_and_metadata_and_pii_redaction():
    long_text = "\n\n".join([f"Paragraph {i}: Software engineering work completed cleanly in module {i}." for i in range(1, 25)])
    chunks = chunk_document_pages([PageText(page_number=1, text=long_text)], fallback_text=long_text, max_chars=300, overlap_chars=50)
    assert len(chunks) > 2
    assert all(c.page_number == 1 and c.content_hash for c in chunks)

    meta = extract_deterministic_metadata(
        "IMG_20250730_001.pdf",
        "Certificate\nIssued By: Deccan CloudWorks\nIssue Date: 2025-07-30\nSuccessfully completed a software engineering internship.",
    )
    assert meta.document_type == "Internship Completion Certificate"
    assert meta.issue_date == dt.date(2025, 7, 30)

    redacted, findings = redact_sensitive_identifiers(
        "Email: aarav@example.com Phone: +91 98765 43210 Aadhaar: 1234 5678 9012 Account No: 123456789012"
    )
    assert "[EMAIL_REDACTED]" in redacted
    assert "[PHONE_REDACTED]" in redacted
    assert "[GOV_ID_REDACTED]" in redacted
    assert "[BANK_ACCOUNT_REDACTED]" in redacted
    assert len(findings) >= 4


def test_date_validity_calculations():
    ref = dt.date(2026, 12, 17)
    assert compute_validity_status(dt.date(2026, 12, 10), ref) == ("expired", -7)
    assert compute_validity_status(dt.date(2026, 12, 22), ref) == ("expiring_7d", 5)
    assert compute_validity_status(dt.date(2027, 1, 4), ref) == ("expiring_30d", 18)
    assert compute_validity_status(dt.date(2027, 6, 30), ref)[0] == "valid"
    assert compute_validity_status(None, ref) == ("unknown", None)


def test_param2_client_validation_auth_ratelimit_timeout():
    settings = Settings(
        PARAM_API_KEY="unit-test-secret",
        PARAM_API_URL="https://api.example.invalid/embed",
        PARAM_MODEL_ID="param2-test",
    )

    # 1. Valid response normalization & ordering
    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {"index": 1, "embedding": [0.0, 3.0, 4.0]},
                    {"index": 0, "embedding": [3.0, 4.0, 0.0]},
                ]
            },
        )

    client = Param2EmbeddingClient(settings=settings, transport=httpx.MockTransport(ok_handler), spec_adapter_confirmed=True)
    vecs = client.embed_documents(["first", "second"])
    assert len(vecs) == 2
    assert np.isclose(np.linalg.norm(vecs[0]), 1.0)
    assert np.isclose(vecs[0][0], 0.6)  # index 0 preserved first

    # 2. Invalid NaN / zero norm embeddings
    with pytest.raises(Param2ValidationError):
        Param2EmbeddingClient.validate_embedding([0.0, 0.0, 0.0])
    with pytest.raises(Param2ValidationError):
        Param2EmbeddingClient.validate_embedding([float("nan"), 1.0])

    # 3. Auth failure (401)
    client_401 = Param2EmbeddingClient(
        settings=settings,
        transport=httpx.MockTransport(lambda req: httpx.Response(401, json={"error": "unauthorized"})),
        spec_adapter_confirmed=True,
    )
    with pytest.raises(Param2AuthError):
        client_401.embed_query("hello")

    # 4. Rate limiting (429)
    settings_fast = Settings(
        PARAM_API_KEY="unit-test-secret",
        PARAM_API_URL="https://api.example.invalid/embed",
        PARAM_MODEL_ID="param2-test",
        param_max_retries=2,
    )
    client_429 = Param2EmbeddingClient(
        settings=settings_fast,
        transport=httpx.MockTransport(lambda req: httpx.Response(429, headers={"Retry-After": "0"})),
        spec_adapter_confirmed=True,
    )
    with pytest.raises(Param2RateLimitError):
        client_429.embed_query("hello")

    # 5. Timeout handling
    def timeout_handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=req)

    client_to = Param2EmbeddingClient(
        settings=settings_fast,
        transport=httpx.MockTransport(timeout_handler),
        spec_adapter_confirmed=True,
    )
    with pytest.raises(Param2Error):
        client_to.embed_query("hello")


def test_upload_search_duplicate_readiness_delete_workflow(test_client):
    # Upload two documents (including an exact duplicate)
    pdf1 = _make_pdf_bytes(
        "Internship Completion Certificate\nThis is to certify that Aarav completed a software engineering internship from 1 May 2025 to 30 July 2025."
    )
    pdf2 = _make_pdf_bytes(
        "Annual Income Certificate\nIssue Date: 2026-06-20\nExpiry Date: 2027-03-31\nCertified annual family income is INR 4,10,000."
    )

    r1 = test_client.post(
        "/api/documents/upload",
        files={"file": ("IMG_20250730_001.pdf", pdf1, "application/pdf")},
        data={"local_only": "false", "grant_consent": "false"},
    )
    assert r1.status_code == 200
    doc1_id = r1.json()["document"]["id"]

    # Exact duplicate upload
    r_dup = test_client.post(
        "/api/documents/upload",
        files={"file": ("Copy_IMG.pdf", pdf1, "application/pdf")},
    )
    assert r_dup.status_code == 200
    assert r_dup.json()["status"] == "duplicate_detected"
    assert r_dup.json()["duplicate_of_id"] == doc1_id

    r2 = test_client.post(
        "/api/documents/upload",
        files={"file": ("Income_2026.pdf", pdf2, "application/pdf")},
    )
    assert r2.status_code == 200
    doc2_id = r2.json()["document"]["id"]

    # Duplicate endpoint catches exact duplicate
    dups = test_client.get("/api/duplicates").json()
    assert any(g["duplicate_type"] == "exact_duplicate" for g in dups)

    # Keyword search finds uploaded doc
    sr = test_client.post("/api/search/keyword", json={"query": "software engineering internship completed"})
    assert sr.status_code == 200
    assert sr.json()["total_matches"] >= 1
    assert sr.json()["results"][0]["document"]["id"] == doc1_id

    # Preview & Download
    assert test_client.get(f"/api/documents/{doc1_id}/preview").status_code == 200
    dl = test_client.get(f"/api/documents/{doc1_id}/download")
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF")

    # Task readiness check (Scholarship)
    ready = test_client.post("/api/tasks/task-scholarship/readiness", json={"manual_overrides": {}})
    assert ready.status_code == 200
    rep = ready.json()
    assert rep["total_required_count"] == 6
    assert any(item["status"] == "not_found_in_indexed_documents" for item in rep["items"])

    # Bundle ZIP download
    zip_resp = test_client.post("/api/bundles/download", json={"bundle_name": "../../evil", "document_ids": [doc1_id, doc2_id]})
    assert zip_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        assert len(zf.namelist()) == 2
        assert all(".." not in name and "/" not in name for name in zf.namelist())

    # Complete deletion prevents document from appearing in future searches
    del_resp = test_client.delete(f"/api/documents/{doc1_id}")
    assert del_resp.status_code == 200
    assert test_client.get(f"/api/documents/{doc1_id}").status_code == 404
    sr_after = test_client.post("/api/search/keyword", json={"query": "software engineering internship completed"})
    assert all(r["document"]["id"] != doc1_id for r in sr_after.json()["results"])
