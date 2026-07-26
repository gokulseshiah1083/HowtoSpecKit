"""T011 — Session.

The container for one end-to-end run. `version` carries optimistic concurrency (FR-057): a write
with a stale value raises a conflict rather than merging. What happens *after* the conflict is
surfaced is blocked on C-10 — block, merge or fork is a client governance decision, not ours.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import SessionStage


class Session(Base):
    __tablename__ = "session"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # Never modified after creation. The original words matter for the evidence bundle.
    request_text: Mapped[str] = mapped_column(Text, nullable=False)

    stage: Mapped[SessionStage] = mapped_column(
        Enum(SessionStage, name="session_stage"),
        nullable=False,
        default=SessionStage.REQUEST,
    )

    # FR-056 — recorded per session so a quality regression can be traced to a prompt change.
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)

    created_by: Mapped[str] = mapped_column(String(128), nullable=False)

    # FR-057 — optimistic concurrency. Incremented on every mutating write.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __mapper_args__ = {"version_id_col": version}
