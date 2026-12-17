from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.document import DocumentSummaryOut


class ChecklistRequirementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    requirement_name: str
    requirement_description: str
    accepted_document_types: List[str]
    required_or_optional: str
    validity_requirement: str
    source_reference: str


class ChecklistRequirementIn(BaseModel):
    requirement_name: str = Field(..., min_length=1, max_length=200)
    requirement_description: str = Field(..., min_length=1)
    accepted_document_types: List[str] = Field(default_factory=list)
    required_or_optional: str = Field(default="required", pattern="^(required|optional)$")
    validity_requirement: str = Field(default="any")
    source_reference: str = Field(default="User Custom Checklist")


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_name: str
    task_description: str
    translated_labels: Dict[str, str] = Field(default_factory=dict)
    source_reference: str
    checklist_version: str
    is_custom: bool
    requirements: List[ChecklistRequirementOut] = Field(default_factory=list)


class TaskCreateIn(BaseModel):
    task_name: str = Field(..., min_length=2, max_length=200)
    task_description: str = Field(..., min_length=4)
    source_reference: str = Field(default="User Custom Checklist")
    checklist_version: str = Field(default="1.0.0")
    requirements: List[ChecklistRequirementIn] = Field(..., min_length=1)


class TaskMatchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)


class TaskMatchCandidate(BaseModel):
    task: TaskOut
    similarity_score: float
    match_method: str


class ReadinessRequirementResult(BaseModel):
    requirement: ChecklistRequirementOut
    status: str  # found_and_confirmed | possible_match | expired | not_found_in_indexed_documents | manual_review_required | optional
    matched_document: Optional[DocumentSummaryOut] = None
    candidate_documents: List[DocumentSummaryOut] = Field(default_factory=list)
    similarity_score: Optional[float] = None
    evidence: str


class ReadinessRequest(BaseModel):
    manual_overrides: Dict[str, Optional[str]] = Field(default_factory=dict)


class ReadinessReportOut(BaseModel):
    task: TaskOut
    matching_mode: str
    confirmed_required_count: int
    total_required_count: int
    readiness_percentage: float
    items: List[ReadinessRequirementResult]
    confirmed_document_ids: List[str]


class BundleDownloadRequest(BaseModel):
    bundle_name: str = Field(default="PocketProof_Bundle", max_length=100)
    document_ids: List[str] = Field(..., min_length=1)


class DuplicateGroupItem(BaseModel):
    document: DocumentSummaryOut
    similarity_score: float
    comparison_notes: str


class DuplicateGroupOut(BaseModel):
    group_id: str
    duplicate_type: str  # exact_duplicate | equivalent_text_duplicate | related_version | potentially_newer_version | manual_review_required
    label: str
    reason: str
    items: List[DuplicateGroupItem]


class CollectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    collection_name: str
    description: Optional[str] = None
    created_at: dt.datetime
    document_ids: List[str] = Field(default_factory=list)
    document_count: int = 0


class CollectionCreateIn(BaseModel):
    collection_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    document_ids: List[str] = Field(default_factory=list)


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    document_name: Optional[str] = None
    reminder_date: dt.date
    reminder_type: str
    status: str
    notes: Optional[str] = None
    created_at: dt.datetime


class ReminderCreateIn(BaseModel):
    document_id: str
    reminder_date: dt.date
    reminder_type: str = Field(default="custom")
    notes: Optional[str] = None


class UserPreferenceOut(BaseModel):
    language: str
    theme: str
    privacy_settings: Dict[str, Any]


class UserPreferenceUpdateIn(BaseModel):
    language: Optional[str] = Field(default=None, pattern="^(en|te|hi)$")
    theme: Optional[str] = Field(default=None, pattern="^(light)$")
    privacy_settings: Optional[Dict[str, Any]] = None
