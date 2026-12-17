from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    chunk_index: int
    chunk_text: str
    page_number: int
    section_heading: Optional[str] = None
    character_start: int
    character_end: int


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    display_name: str
    stored_filename: str
    file_hash: str
    file_size: int
    mime_type: str
    page_count: int
    document_category: str
    document_type: Optional[str] = None
    extracted_text: str = ""
    redacted_preview_text: str = ""
    detected_script: str = "Latin"
    issue_date: Optional[dt.date] = None
    expiry_date: Optional[dt.date] = None
    issuer: Optional[str] = None
    owner_label: Optional[str] = None
    indexing_status: str
    processing_error: Optional[str] = None
    indexing_consent: bool
    local_only: bool
    created_at: dt.datetime
    updated_at: dt.datetime
    is_favourite: bool
    is_demo: bool
    validity_status: Optional[str] = None
    days_until_expiry: Optional[int] = None


class DocumentSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    display_name: str
    file_size: int
    mime_type: str
    page_count: int
    document_category: str
    document_type: Optional[str] = None
    detected_script: str
    issue_date: Optional[dt.date] = None
    expiry_date: Optional[dt.date] = None
    issuer: Optional[str] = None
    owner_label: Optional[str] = None
    indexing_status: str
    processing_error: Optional[str] = None
    local_only: bool
    created_at: dt.datetime
    updated_at: dt.datetime
    is_favourite: bool
    is_demo: bool
    validity_status: Optional[str] = None
    days_until_expiry: Optional[int] = None
    text_snippet: Optional[str] = None


class DocumentUpdateIn(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    document_category: Optional[str] = Field(default=None, max_length=100)
    document_type: Optional[str] = Field(default=None, max_length=120)
    issue_date: Optional[dt.date] = None
    expiry_date: Optional[dt.date] = None
    issuer: Optional[str] = Field(default=None, max_length=255)
    owner_label: Optional[str] = Field(default=None, max_length=255)
    extracted_text: Optional[str] = None
    redacted_preview_text: Optional[str] = None
    is_favourite: Optional[bool] = None
    local_only: Optional[bool] = None


class DocumentIndexIn(BaseModel):
    consent_granted: bool = True
    edited_embedding_text: Optional[str] = None
    local_only: bool = False


class UploadResultItem(BaseModel):
    filename: str
    status: str
    document: Optional[DocumentOut] = None
    duplicate_of_id: Optional[str] = None
    duplicate_of_name: Optional[str] = None
    pii_findings: List[str] = Field(default_factory=list)
    category_suggestions: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None


class BatchUploadResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    items: List[UploadResultItem]


class RelatedDocumentOut(BaseModel):
    document: DocumentSummaryOut
    similarity_score: float
    shared_signals: List[str] = Field(default_factory=list)
