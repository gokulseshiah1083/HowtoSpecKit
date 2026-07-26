"""T018 — ProofResult.

Principle III made persistent.

Two CHECK constraints carry the weight:

  ck_mismatch_has_explanation — a MISMATCH without an explanation is an unresolved question
                                dressed as a result. Requiring the explanation at the database
                                level means nobody can persist a bare failure and move on.

  ck_unrun_has_no_engine_amount — UNRUN means the engine was never reached. An engine amount on an
                                  UNRUN row would be a value from somewhere else, which is exactly
                                  the confusion the proof exists to eliminate.

`superseded_at` is how refresh works (FR-040). The UI reads the newest non-superseded row. A refresh
writes a new row and marks the old one superseded — it never recomputes on read. A screen that
silently shows a fresher number than the one that was recorded is a screen you cannot cite in an
audit.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import ProofStatus


class ProofResult(Base):
    __tablename__ = "proof_result"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False, index=True
    )

    usage_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    usage_unit: Mapped[str] = mapped_column(String(64), nullable=False)
    billing_period: Mapped[str] = mapped_column(String(32), nullable=False)

    # Computed by services/artifact/expected_amount.py, which cannot import billing_adapter.
    # Enforced by the import-linter contract, not by convention.
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)

    # NULL when status is UNRUN.
    engine_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)

    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[ProofStatus] = mapped_column(Enum(ProofStatus, name="proof_status"), nullable=False)

    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    subscription_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    invoice_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    invoice_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # FR-040 — refresh supersedes visibly rather than recomputing invisibly.
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        # FR-039 — a mismatch must explain itself.
        CheckConstraint(
            "status <> 'MISMATCH' OR explanation IS NOT NULL",
            name="ck_mismatch_has_explanation",
        ),
        # FR-045 — UNRUN never carries an engine amount.
        CheckConstraint(
            "status <> 'UNRUN' OR engine_amount IS NULL",
            name="ck_unrun_has_no_engine_amount",
        ),
    )
