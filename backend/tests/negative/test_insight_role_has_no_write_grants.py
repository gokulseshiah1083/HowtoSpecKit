"""T034 — Principle V: the insight plane is read-only.

Tests the credential, not the behaviour.

Behavioural tests ("does the service refuse a DELETE question?") are worth having, but they only
prove that the paths we thought of are closed. A credential with no write grant is closed on every
path, including the ones we did not think of and the ones a prompt injection invents. That is the
difference between a control and an intention.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, ProgrammingError

pytestmark = [pytest.mark.negative, pytest.mark.requires_db]

# Every table the insight role must not be able to touch.
PROTECTED_TABLES = [
    "session",
    "inferred_requirement",
    "requirement_field",
    "evidence_item",
    "template",
    "draft_configuration",
    "override",
    "artifact",
    "gate_result",
    "publish_package",
    "approval_event",
    "proof_result",
    "test_result",
    "query_audit",
]


@pytest.mark.parametrize("table", PROTECTED_TABLES)
@pytest.mark.parametrize("privilege", ["INSERT", "UPDATE", "DELETE", "TRUNCATE"])
def test_insight_role_holds_no_write_privilege(
    insight_engine: Engine, table: str, privilege: str
) -> None:
    with insight_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT to_regclass(:t) IS NOT NULL"), {"t": f"public.{table}"}
        ).scalar()
        if not exists:
            pytest.skip(f"{table} does not exist yet")

        granted = conn.execute(
            text("SELECT has_table_privilege('insight_ro', :t, :p)"),
            {"t": table, "p": privilege},
        ).scalar()

    assert granted is False, (
        f"insight_ro holds {privilege} on {table}. Constitutional Principle V requires the insight "
        f"plane to be incapable of writing — enforced at the database, not in application logic. "
        f"Check infra/sql/01_roles.sql and 02_grants.sql."
    )


def test_insight_role_cannot_actually_insert(insight_engine: Engine) -> None:
    """Ask the database to do it, rather than only asking whether it would."""
    with insight_engine.connect() as conn:
        exists = conn.execute(text("SELECT to_regclass('public.query_audit') IS NOT NULL")).scalar()
        if not exists:
            pytest.skip("query_audit does not exist yet — run migrations")

        with pytest.raises((ProgrammingError, DBAPIError)) as exc:
            conn.execute(
                text(
                    """
                    INSERT INTO query_audit
                        (id, actor, natural_question, resolved_query, datasets, row_count, outcome)
                    VALUES (gen_random_uuid(), 'attacker', 'x', 'x', ARRAY['x'], 0, 'ANSWERED')
                    """
                )
            )

        assert "permission denied" in str(exc.value).lower()


def test_insight_role_cannot_create_objects(insight_engine: Engine) -> None:
    """No DDL. A role that can CREATE can create a table it then has rights over."""
    with insight_engine.connect() as conn:
        with pytest.raises((ProgrammingError, DBAPIError)) as exc:
            conn.execute(text("CREATE TABLE insight_should_not_be_able_to_do_this (id int)"))

        assert "permission denied" in str(exc.value).lower()


def test_insight_role_is_not_superuser(insight_engine: Engine) -> None:
    with insight_engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
                FROM pg_roles WHERE rolname = 'insight_ro'
                """
            )
        ).one()

    assert row.rolsuper is False, "insight_ro is a superuser."
    assert row.rolcreatedb is False, "insight_ro can create databases."
    assert row.rolcreaterole is False, "insight_ro can create roles."
    assert row.rolbypassrls is False, "insight_ro bypasses row-level security."
