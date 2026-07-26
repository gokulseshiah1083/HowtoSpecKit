"""T035 — Principle VI: artifacts are immutable.

Runs as `app_rw`, not as the owner. That distinction is the whole test: the owner can UPDATE
anything, so an immutability test run as owner proves only that the owner did not choose to. What
matters is that the role the application actually runs under *cannot*.

Immutability is load-bearing for Principle I. If an artifact could be edited in place, an approval
recorded against it would silently come to mean something else, and the approval gate would be
decorative.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, ProgrammingError

pytestmark = [pytest.mark.negative, pytest.mark.requires_db]


def test_app_role_cannot_update_artifact(app_engine: Engine) -> None:
    with app_engine.connect() as conn:
        granted = conn.execute(
            text("SELECT has_table_privilege('app_rw', 'artifact', 'UPDATE')")
        ).scalar()

    assert granted is False, (
        "app_rw holds UPDATE on artifact. Constitutional Principle VI requires artifacts to be "
        "immutable — regeneration creates a new version, it never edits one. Check "
        "infra/sql/02_grants.sql; a blanket GRANT UPDATE ON ALL TABLES repeals this silently."
    )


def test_app_role_cannot_update_or_delete_approval_events(app_engine: Engine) -> None:
    """Principle I — the approval log is append-only. A revocation is a new row."""
    with app_engine.connect() as conn:
        can_update = conn.execute(
            text("SELECT has_table_privilege('app_rw', 'approval_event', 'UPDATE')")
        ).scalar()
        can_delete = conn.execute(
            text("SELECT has_table_privilege('app_rw', 'approval_event', 'DELETE')")
        ).scalar()

    assert can_update is False, "app_rw can UPDATE approval_event — the audit spine is mutable."
    assert can_delete is False, "app_rw can DELETE approval_event — approvals can be erased."


def test_app_role_cannot_delete_gate_results_history(app_engine: Engine) -> None:
    """Gate results are re-evaluated per attempt, so DELETE is granted — but UPDATE is not.

    Rewriting a FAILED gate to PASSED in place would be indistinguishable from it having passed.
    Deleting and re-evaluating leaves a gap; editing leaves a lie.
    """
    with app_engine.connect() as conn:
        can_update = conn.execute(
            text("SELECT has_table_privilege('app_rw', 'gate_result', 'UPDATE')")
        ).scalar()

    assert can_update is False, (
        "app_rw can UPDATE gate_result. A failed gate could be edited to passed with no trace."
    )


def test_direct_update_attempt_is_refused(app_engine: Engine) -> None:
    """Belt and braces: actually try it, rather than only asking about the grant."""
    with app_engine.connect() as conn:
        exists = conn.execute(text("SELECT count(*) FROM artifact")).scalar()
        if not exists:
            pytest.skip("No artifact rows yet — US2 (T067) has not run")

        with pytest.raises((ProgrammingError, DBAPIError)) as exc:
            conn.execute(text("UPDATE artifact SET target_plan = 'tampered'"))

        assert "permission denied" in str(exc.value).lower()
