from __future__ import annotations

import datetime as dt
import uuid
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    translated_labels: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False, default="Fictional Demonstration Checklist")
    checklist_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    requirements = relationship(
        "ChecklistRequirement",
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    theme: Mapped[str] = mapped_column(String(32), nullable=False, default="light")
    privacy_settings: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=lambda: {
            "auto_redact_pii": True,
            "require_indexing_consent": True,
            "local_only_default": False,
        },
    )
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    dataset_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    query_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    language_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    failure_examples: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_api")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
