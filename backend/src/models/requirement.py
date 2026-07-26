"""T012 — InferredRequirement and RequirementField.

This is where constitutional Principle II lives.

The requirement is split into a parent row and one row per field specifically so that provenance can
be a CHECK constraint rather than a convention. Three constraints do the work:

  ck_provenance_two_valued    — there is no third provenance to write, so evidence has no
                                representable path into a proposed configuration
  ck_override_attributed      — an override must name its author and when
  ck_unresolved_has_no_value  — an unresolved field carries no value; it is never quietly filled

The enum in Python already forbids a third value. The CHECK is not redundant: it also holds against
raw SQL, against a migration written by hand, and against a future ORM change. A principle enforced
in one layer is a preference; enforced in two, it is a constraint.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import FieldName, FieldState, Provenance


class InferredRequirement(Base):
    __tablename__ = "inferred_requirement"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("session.id", ondelete="CASCADE"), nullable=False, index=True
    )
    confidence_overall: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    fields: Mapped[list[RequirementField]] = relationship(
        back_populates="requirement", cascade="all, delete-orphan"
    )


class RequirementField(Base):
    __tablename__ = "requirement_field"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inferred_requirement.id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[FieldName] = mapped_column(Enum(FieldName, name="field_name"), nullable=False)

    # NULL exactly when state is UNRESOLVED — see ck_unresolved_has_no_value.
    value: Mapped[str | None] = mapped_column(Text, nullable=True)

    provenance: Mapped[Provenance] = mapped_column(
        Enum(Provenance, name="provenance"), nullable=False
    )
    state: Mapped[FieldState] = mapped_column(Enum(FieldState, name="field_state"), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)

    attributed_to: Mapped[str | None] = mapped_column(String(128), nullable=True)
    attributed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    requirement: Mapped[InferredRequirement] = relationship(back_populates="fields")

    __table_args__ = (
        UniqueConstraint("requirement_id", "name", name="uq_requirement_field_name"),
        # Principle II. Belt and braces with the Python enum, deliberately.
        CheckConstraint(
            "provenance IN ('REQUEST', 'OVERRIDE')",
            name="ck_provenance_two_valued",
        ),
        # FR-018 — an override that cannot be attributed is not an override, it is an anonymous edit.
        CheckConstraint(
            "provenance <> 'OVERRIDE' OR (attributed_to IS NOT NULL AND attributed_at IS NOT NULL)",
            name="ck_override_attributed",
        ),
        # FR-004 — the system marks what it cannot resolve; it does not guess.
        CheckConstraint(
            "state <> 'UNRESOLVED' OR value IS NULL",
            name="ck_unresolved_has_no_value",
        ),
    )
