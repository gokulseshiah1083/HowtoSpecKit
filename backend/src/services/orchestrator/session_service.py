"""T023 — session lifecycle and optimistic concurrency.

FR-057 says concurrent modification must be *surfaced*, not merged. What happens next — block,
merge or fork — is blocked on C-10, so this module raises `ConcurrencyConflict` and stops. The
resolution policy will slot in behind that exception without changing any caller.

Resisting the temptation to pick a default here is deliberate. Last-write-wins is the natural thing
to reach for, and it is the one behaviour that would silently discard a reviewer's override — the
exact failure Principle I exists to prevent.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as OrmSession

from src.api.errors import ConcurrencyConflict
from src.config import get_settings
from src.models.enums import SessionStage
from src.models.session import Session

from .state_machine import assert_transition


def create_session(db: OrmSession, request_text: str, created_by: str) -> Session:
    """Open a session at stage REQUEST (FR-001)."""
    session = Session(
        request_text=request_text,
        stage=SessionStage.REQUEST,
        prompt_version=get_settings().prompt_version,  # FR-056
        created_by=created_by,
        version=1,
    )
    db.add(session)
    db.flush()
    return session


def get_session(db: OrmSession, session_id: uuid.UUID) -> Session | None:
    return db.get(Session, session_id)


def advance(db: OrmSession, session: Session, to_stage: SessionStage) -> Session:
    """Move the session forward. Raises IllegalTransition if the edge is not in the graph."""
    assert_transition(session.stage, to_stage)
    session.stage = to_stage
    db.flush()
    return session


def check_version(session: Session, if_match: str | int) -> None:
    """Optimistic concurrency guard (FR-057).

    Call this before any mutating write that carries an If-Match header. A mismatch raises rather
    than merging — the second reviewer is told their view is stale, and nothing is discarded on
    their behalf.
    """
    try:
        expected = int(if_match)
    except (TypeError, ValueError) as exc:
        raise ConcurrencyConflict(
            "If-Match header is not a valid session version.",
            reasons=[f"Received: {if_match!r}"],
        ) from exc

    if expected != session.version:
        raise ConcurrencyConflict(
            "This session was modified by someone else while you were working on it.",
            reasons=[
                f"Your view is at version {expected}; the session is now at version {session.version}.",
                "Reload the session to see the current configuration before re-applying your change.",
                # C-10 will decide whether we then block, merge or fork. Until it is answered,
                # refusing is the only option that cannot lose a reviewer's decision.
            ],
        )
