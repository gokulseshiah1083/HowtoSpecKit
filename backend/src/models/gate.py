"""T017a — GateResult and PublishPackage.

Two constitutional mechanisms here:

  GateStatus has no UNKNOWN member (see enums.py). Gate evaluation that raises writes FAILED.
  Fail-closed is the whole design: a gate that cannot be evaluated tells you nothing, and
  "nothing" must never be rendered as something a reviewer can wave through.

  PublishPackage carries CHECK (deleted_count = 0). Principle VII says deletion is "not
  implemented" rather than "prevented" — the constraint means a package that would delete cannot
  even be persisted, let alone approved. There is nothing to bypass.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import GateId, GateStatus


class GateResult(Base):
    __tablename__ = "gate_result"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False, index=True
    )
    gate_id: Mapped[GateId] = mapped_column(Enum(GateId, name="gate_id"), nullable=False)
    status: Mapped[GateStatus] = mapped_column(Enum(GateStatus, name="gate_status"), nullable=False)

    # Always populated, always human-readable. A gate that fails without saying why sends the
    # reviewer to the logs, and reviewers do not read logs.
    detail: Mapped[str] = mapped_column(Text, nullable=False)

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PublishPackage(Base):
    __tablename__ = "publish_package"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False
    )

    added_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deleted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    retained_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    current_catalog_state: Mapped[str] = mapped_column(String(128), nullable=False)
    prepared_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("artifact_id", name="uq_publish_package_artifact"),
        # FR-032 / Principle VII. Not a guard — an impossibility.
        CheckConstraint("deleted_count = 0", name="ck_no_destructive_deletion"),
    )
