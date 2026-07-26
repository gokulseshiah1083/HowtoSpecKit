"""T016 — Artifact, and ReconciliationRow.

Artifacts are immutable (Principle VI, FR-023). Regeneration inserts a new row with an incremented
version; the previous row stays retrievable and unchanged. The ORM does not enforce that — the
absence of an UPDATE grant for `app_rw` in `infra/sql/roles.sql` does.

Immutability is what makes approval binding meaningful. If an artifact could be edited in place, an
approval recorded against it would silently come to mean something else, and Principle I would be
decorative.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import MatchStatus, ReconciliationCategory


class Artifact(Base):
    __tablename__ = "artifact"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("session.id", ondelete="CASCADE"), nullable=False
    )
    draft_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("draft_configuration.id"), nullable=False
    )

    # Increments per regeneration. Approval binds to this value (FR-029, FR-030).
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    catalog_xml: Mapped[str] = mapped_column(Text, nullable=False)
    config_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    target_plan: Mapped[str] = mapped_column(String(256), nullable=False)
    target_usage: Mapped[str] = mapped_column(String(256), nullable=False)

    validation_plan: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)

    # FR-021 — an artifact with xsd_valid FALSE is never offered to a reviewer.
    xsd_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("session_id", "version", name="uq_artifact_session_version"),
    )


class ReconciliationRow(Base):
    """FR-025 — three-way comparison. Publish is refused while any row is MISMATCH."""

    __tablename__ = "reconciliation_row"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[ReconciliationCategory] = mapped_column(
        Enum(ReconciliationCategory, name="reconciliation_category"), nullable=False
    )
    field: Mapped[str] = mapped_column(String(128), nullable=False)

    source_request_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_artifact_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    billing_payload_value: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus, name="match_status"), nullable=False
    )
