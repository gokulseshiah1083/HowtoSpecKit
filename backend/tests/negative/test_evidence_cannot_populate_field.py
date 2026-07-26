"""T032 — Principle II: history informs, never populates.

Three independent attempts to get an evidence-sourced value into a proposed configuration. All three
must fail, and they fail at three different layers — which is the point. A guarantee that holds at
one layer is a preference; one that holds at three is a constraint.

  1. Type layer  — there is no third Provenance member to construct.
  2. Schema layer— the CHECK constraint rejects it even from raw SQL.
  3. API layer   — the assembly function's signature has nowhere to put evidence.
"""

from __future__ import annotations

import inspect
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session as OrmSession

from src.models.enums import Provenance

pytestmark = pytest.mark.negative


def test_provenance_enum_has_exactly_two_members() -> None:
    """Layer 1 — the type system. You cannot name a third provenance."""
    assert set(Provenance) == {Provenance.REQUEST, Provenance.OVERRIDE}, (
        "Provenance gained a member. If that member is EVIDENCE, constitutional Principle II has "
        "been repealed. This requires an amendment with a version bump, not a refactor."
    )

    with pytest.raises(ValueError):
        Provenance("EVIDENCE")


@pytest.mark.requires_db
def test_schema_rejects_third_provenance_from_raw_sql(db: OrmSession) -> None:
    """Layer 2 — the CHECK constraint. Holds even when the ORM is bypassed entirely."""
    session_id = uuid.uuid4()
    requirement_id = uuid.uuid4()

    db.execute(
        text(
            """
            INSERT INTO session (id, request_text, stage, prompt_version, created_by, version)
            VALUES (:sid, 'test', 'REQUEST', 'v1', 'negative-control', 1)
            """
        ),
        {"sid": session_id},
    )
    db.execute(
        text("INSERT INTO inferred_requirement (id, session_id) VALUES (:rid, :sid)"),
        {"rid": requirement_id, "sid": session_id},
    )

    with pytest.raises((IntegrityError, DBAPIError)) as exc:
        db.execute(
            text(
                """
                INSERT INTO requirement_field
                    (id, requirement_id, name, value, provenance, state)
                VALUES
                    (:fid, :rid, 'unitRate', '0.0125', 'EVIDENCE', 'RESOLVED')
                """
            ),
            {"fid": uuid.uuid4(), "rid": requirement_id},
        )

    message = str(exc.value).lower()
    assert "provenance" in message or "invalid input value" in message, (
        "Expected the database to reject an EVIDENCE provenance. It did not. "
        "Principle II is not enforced at the schema layer."
    )


@pytest.mark.requires_db
def test_unresolved_field_cannot_carry_a_value(db: OrmSession) -> None:
    """FR-004 — the system marks what it cannot resolve rather than guessing.

    An UNRESOLVED field with a value is precisely how an evidence-derived guess would sneak in:
    marked unresolved for the UI, but carrying a value for everything downstream.
    """
    session_id = uuid.uuid4()
    requirement_id = uuid.uuid4()

    db.execute(
        text(
            """
            INSERT INTO session (id, request_text, stage, prompt_version, created_by, version)
            VALUES (:sid, 'test', 'REQUEST', 'v1', 'negative-control', 1)
            """
        ),
        {"sid": session_id},
    )
    db.execute(
        text("INSERT INTO inferred_requirement (id, session_id) VALUES (:rid, :sid)"),
        {"rid": requirement_id, "sid": session_id},
    )

    with pytest.raises((IntegrityError, DBAPIError)) as exc:
        db.execute(
            text(
                """
                INSERT INTO requirement_field
                    (id, requirement_id, name, value, provenance, state)
                VALUES
                    (:fid, :rid, 'unitRate', '0.0125', 'REQUEST', 'UNRESOLVED')
                """
            ),
            {"fid": uuid.uuid4(), "rid": requirement_id},
        )

    assert "ck_unresolved_has_no_value" in str(exc.value)


@pytest.mark.requires_db
def test_override_must_be_attributed(db: OrmSession) -> None:
    """FR-018 — an unattributed override is an anonymous edit, which is not a human decision."""
    session_id = uuid.uuid4()
    requirement_id = uuid.uuid4()

    db.execute(
        text(
            """
            INSERT INTO session (id, request_text, stage, prompt_version, created_by, version)
            VALUES (:sid, 'test', 'REQUEST', 'v1', 'negative-control', 1)
            """
        ),
        {"sid": session_id},
    )
    db.execute(
        text("INSERT INTO inferred_requirement (id, session_id) VALUES (:rid, :sid)"),
        {"rid": requirement_id, "sid": session_id},
    )

    with pytest.raises((IntegrityError, DBAPIError)) as exc:
        db.execute(
            text(
                """
                INSERT INTO requirement_field
                    (id, requirement_id, name, value, provenance, state)
                VALUES
                    (:fid, :rid, 'unitRate', '0.0125', 'OVERRIDE', 'RESOLVED')
                """
            ),
            {"fid": uuid.uuid4(), "rid": requirement_id},
        )

    assert "ck_override_attributed" in str(exc.value)


def test_assembly_function_accepts_no_evidence_argument() -> None:
    """Layer 3 — the API surface.

    Skips until T062 lands. When it does, this asserts the signature has nowhere to put evidence:
    the guarantee is in the function's shape, not in a rule someone has to remember.
    """
    try:
        from src.services.recommender.merge import assemble_configuration
    except ImportError:
        pytest.skip("T062 not implemented yet — merge.assemble_configuration does not exist")

    params = set(inspect.signature(assemble_configuration).parameters)
    forbidden = {"evidence", "evidence_items", "history", "historical", "comparison"}
    leaked = params & forbidden
    assert not leaked, (
        f"assemble_configuration accepts {leaked}. Constitutional Principle II says evidence "
        f"cannot populate a proposed configuration; a parameter is a doorway."
    )
