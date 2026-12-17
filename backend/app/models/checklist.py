from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ChecklistRequirement(Base):
    __tablename__ = "checklist_requirements"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_name: Mapped[str] = mapped_column(String(200), nullable=False)
    requirement_description: Mapped[str] = mapped_column(Text, nullable=False)
    accepted_document_types: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    required_or_optional: Mapped[str] = mapped_column(String(16), nullable=False, default="required")
    validity_requirement: Mapped[str] = mapped_column(String(64), nullable=False, default="any")
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False, default="Fictional Demonstration Checklist")

    task = relationship("Task", back_populates="requirements")
