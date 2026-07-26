"""T015 — DraftConfiguration, Override, TemplateRecommendation, ScoreBreakdown.

`resolved_fields` is assembled from the requirement and the overrides only. The assembly function
(`services/recommender/merge.py`) takes no evidence argument, and the import-linter contract does
not let it acquire one indirectly.

Reset-to-requested (FR-019) *deletes* the override rows rather than writing compensating ones. That
matters: a compensating override would leave an author attributed to a value the reviewer explicitly
withdrew, which is a small piece of history that reads as a decision when it was a retraction.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import FieldName


class DraftConfiguration(Base):
    __tablename__ = "draft_configuration"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("session.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_id: Mapped[str] = mapped_column(ForeignKey("template.template_id"), nullable=False)

    # Assembled from requirement + overrides ONLY. Never from evidence.
    resolved_fields: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    overrides: Mapped[list[Override]] = relationship(
        back_populates="draft", cascade="all, delete-orphan"
    )


class Override(Base):
    __tablename__ = "override"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    draft_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("draft_configuration.id", ondelete="CASCADE"), nullable=False
    )
    field_name: Mapped[FieldName] = mapped_column(
        Enum(FieldName, name="field_name", create_type=False), nullable=False
    )
    previous_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    draft: Mapped[DraftConfiguration] = relationship(back_populates="overrides")


class TemplateRecommendation(Base):
    __tablename__ = "template_recommendation"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("session.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_id: Mapped[str] = mapped_column(ForeignKey("template.template_id"), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)

    matched_fields: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)

    # FR-015 — each entry names the field, the requested value and the evidence value.
    # These never auto-resolve; the reviewer decides.
    review_required_deltas: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)

    supporting_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # FR-016 — true when no candidate clears the configured floor (C-01).
    below_threshold: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    breakdown: Mapped[ScoreBreakdown] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan", uselist=False
    )


class ScoreBreakdown(Base):
    """FR-013 — rendered verbatim to the reviewer.

    Invariant asserted in tests/unit/test_scoring.py:
        final_fit_capped == min(cap, sum of the five terms)

    A breakdown whose terms do not reconcile to the headline is a defect, not a rounding artefact.
    The reviewer's first question about any score is "why", and the answer must be arithmetic.
    """

    __tablename__ = "score_breakdown"

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("template_recommendation.id", ondelete="CASCADE"), primary_key=True
    )
    base_source_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    product_match_boost: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    charge_model_match_boost: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    required_fields_complete_boost: Mapped[float] = mapped_column(
        Numeric(5, 2), nullable=False, default=0
    )
    no_conflicts_boost: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    final_fit_capped: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)

    recommendation: Mapped[TemplateRecommendation] = relationship(back_populates="breakdown")
