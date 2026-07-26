"""T013 — EvidenceItem, and T014 — Template.

`comparison_only` defaults TRUE and is CHECK-constrained TRUE for historical records. There is no
API, no service method and no migration path that sets it FALSE. That is the point: FR-007 says
historical records must be *rendered* with a comparison-only marker, but rendering is presentation.
The constraint makes it a property of the data.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import EvidenceSurface, TemplateSourceType

EMBEDDING_DIM = 1536


class EvidenceItem(Base):
    __tablename__ = "evidence_item"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("session.id", ondelete="CASCADE"), nullable=False
    )

    surface: Mapped[EvidenceSurface] = mapped_column(
        Enum(EvidenceSurface, name="evidence_surface"), nullable=False
    )
    source_ref: Mapped[str] = mapped_column(String(256), nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    similarity: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)

    # FR-008 — the displayed fit percentage for the closest match.
    configuration_fit: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)

    comparison_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Assumptions §historical corpus — synthetic records are labelled as such in the UI.
    # Presenting generated history as real history would be a small lie that compounds.
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        # FR-009 / Principle II — historical evidence is comparison-only, structurally.
        CheckConstraint(
            "surface <> 'HISTORICAL_COMPARISON' OR comparison_only = TRUE",
            name="ck_historical_is_comparison_only",
        ),
    )


class Template(Base):
    """T014 — reference data. The same versioned template that scores against a request is the one
    that renders it, which is what keeps the fit score honest (research.md R-03)."""

    __tablename__ = "template"

    template_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    structure: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    required_fields: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    prefilled_fields: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)

    # Drives base_source_score — a curated seed template outranks a derived candidate.
    source_type: Mapped[TemplateSourceType] = mapped_column(
        Enum(TemplateSourceType, name="template_source_type"), nullable=False
    )

    # Surfaced in the UI as the index timestamp, so a reviewer can see how fresh the corpus is.
    indexed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)
