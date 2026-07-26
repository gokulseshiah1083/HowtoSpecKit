"""T019 — TestResult and QueryAudit.

QueryAudit is written by the `audit_w` connection *before* insight results are serialised
(Principle V, FR-051). The split between `insight_ro` (which can read but not write) and `audit_w`
(which can write only this table) is what makes that possible: the query itself remains incapable of
writing anything, while the audit still lands first.

Writing first means a crash produces an audit with no answer. That is the safe direction to fail —
an answer that reached a user with no audit row is unfalsifiable afterwards.

`outcome` distinguishes ANSWERED / EMPTY / REJECTED_ALLOWLIST / REJECTED_MUTATION / FAILED so the
audit trail can answer "did anyone ever try to mutate through this surface" (FR-052, FR-053). An
empty result and a failed query look identical to a user and must not look identical to an auditor.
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
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import QueryOutcome, TestOrigin, TestStatus, TestSuite


class TestResult(Base):
    __tablename__ = "test_result"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False, index=True
    )

    test_id: Mapped[str] = mapped_column(String(32), nullable=False)  # BILL-nnn / REG-ST-nnn
    suite: Mapped[TestSuite] = mapped_column(Enum(TestSuite, name="test_suite"), nullable=False)
    stage: Mapped[str] = mapped_column(String(128), nullable=False)
    case_group: Mapped[str | None] = mapped_column(String(128), nullable=True)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)

    source_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_value: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[TestStatus] = mapped_column(Enum(TestStatus, name="test_status"), nullable=False)

    # FR-042 — some scenarios are only meaningful after an explicit proof run.
    requires_explicit_proof_run: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    # Distinguishes a result produced now from one replayed out of history.
    origin: Mapped[TestOrigin] = mapped_column(Enum(TestOrigin, name="test_origin"), nullable=False)

    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class QueryAudit(Base):
    __tablename__ = "query_audit"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    actor: Mapped[str] = mapped_column(String(128), nullable=False)
    natural_question: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_query: Mapped[str] = mapped_column(Text, nullable=False)
    datasets: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)

    # Zero is a legitimate value — FR-053. Do not conflate with a failure.
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    outcome: Mapped[QueryOutcome] = mapped_column(
        Enum(QueryOutcome, name="query_outcome"), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
