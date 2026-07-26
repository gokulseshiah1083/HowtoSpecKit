"""T017b — ApprovalEvent.

The audit spine of the whole system, and the enforcement point for Principle I.

Append-only: no UPDATE or DELETE grant for `app_rw`. A revocation is a new row with decision
REVOKED, never a mutation of the original. The history of who decided what, and when they changed
their mind, is not an implementation detail — it is the artefact a client's risk function will ask
for first.

Approval binds to `artifact_version`. Publish compares the two and refuses on mismatch. That single
comparison is what makes FR-030 (approval invalidated by regeneration) work with no invalidation
step at all: regenerate, the version increments, the old approval no longer matches, publish
refuses. Nothing to remember to call, nothing to get wrong.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import ApprovalDecision


class ApprovalEvent(Base):
    __tablename__ = "approval_event"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Compared at publish time (FR-029). A mismatch is a hard refusal.
    artifact_version: Mapped[int] = mapped_column(Integer, nullable=False)

    approver: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[ApprovalDecision] = mapped_column(
        Enum(ApprovalDecision, name="approval_decision"), nullable=False
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
