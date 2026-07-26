"""Declarative base and shared column types.

Design note: several tables in this schema are deliberately append-only or immutable
(`Artifact`, `ApprovalEvent`, `GateResult`, `ProofResult`). That is enforced by GRANTs in
`infra/sql/roles.sql`, not by ORM convention — a convention can be forgotten by the next
developer, a missing UPDATE grant cannot.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for every model."""


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid4)


def created_at_col() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
