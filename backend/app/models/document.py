from __future__ import annotations

import datetime as dt
import uuid
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    normalized_text_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    document_category: Mapped[str] = mapped_column(String(100), nullable=False, default="Other", index=True)
    document_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    redacted_preview_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    detected_script: Mapped[str] = mapped_column(String(64), nullable=False, default="Latin")

    issue_date: Mapped[Optional[dt.date]] = mapped_column(Date, nullable=True, index=True)
    expiry_date: Mapped[Optional[dt.date]] = mapped_column(Date, nullable=True, index=True)
    issuer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    owner_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    indexing_status: Mapped[str] = mapped_column(String(64), nullable=False, default="awaiting_indexing_consent", index=True)
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    indexing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    local_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)
    is_favourite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan", passive_deletes=True)
    reminders = relationship("Reminder", back_populates="document", cascade="all, delete-orphan", passive_deletes=True)
    collection_links = relationship("CollectionDocument", back_populates="document", cascade="all, delete-orphan", passive_deletes=True)


class DocumentCategory(Base):
    __tablename__ = "document_categories"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    translated_labels: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    example_phrases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    icon: Mapped[str] = mapped_column(String(64), nullable=False, default="Folder")
