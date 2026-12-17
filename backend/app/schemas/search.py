from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.document import DocumentSummaryOut


class SearchFilters(BaseModel):
    category: Optional[str] = None
    document_type: Optional[str] = None
    file_type: Optional[str] = None
    date_from: Optional[dt.date] = None
    date_to: Optional[dt.date] = None
    year: Optional[int] = None
    indexing_status: Optional[str] = None


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=10, ge=1, le=50)
    filters: Optional[SearchFilters] = None
    sort_by: str = Field(default="relevance")


class MatchingPassage(BaseModel):
    chunk_id: Optional[str] = None
    text: str
    page_number: int = 1
    section_heading: Optional[str] = None
    similarity_score: float = 0.0
    matched_terms: List[str] = Field(default_factory=list)


class SearchResultItem(BaseModel):
    document: DocumentSummaryOut
    score: float
    semantic_score: Optional[float] = None
    document_similarity: Optional[float] = None
    chunk_similarity: Optional[float] = None
    keyword_score: float = 0.0
    metadata_boost: float = 0.0
    matching_passages: List[MatchingPassage] = Field(default_factory=list)
    explanation: str


class DateFilterChip(BaseModel):
    label: str
    year: Optional[int] = None
    date_from: Optional[dt.date] = None
    date_to: Optional[dt.date] = None


class SearchResponse(BaseModel):
    query: str
    search_mode: str
    param2_used: bool
    detected_filters: Dict[str, Any] = Field(default_factory=dict)
    date_chips: List[DateFilterChip] = Field(default_factory=list)
    total_matches: int
    latency_ms: float
    ambiguous: bool = False
    message: Optional[str] = None
    results: List[SearchResultItem] = Field(default_factory=list)
