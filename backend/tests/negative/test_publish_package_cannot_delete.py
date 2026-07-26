"""T036 — Principle VII: safe by construction.

Two claims, tested separately because they fail differently.

  1. A publish package with a non-zero deleted count cannot be persisted. The CHECK constraint
     means this is not "guarded against" — it has no representation in the database.

  2. The billing adapter exposes no delete verb. Principle VII says deletion is *not implemented*
     rather than *prevented*, and the difference matters: a prevented operation still exists
     somewhere and can be reached by a caller who knows how.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session as OrmSession

pytestmark = pytest.mark.negative


@pytest.mark.requires_db
def test_publish_package_with_deletions_cannot_be_persisted(db: OrmSession) -> None:
    session_id = uuid.uuid4()
    draft_id = uuid.uuid4()
    artifact_id = uuid.uuid4()

    db.execute(
        text(
            """
            INSERT INTO session (id, request_text, stage, prompt_version, created_by, version)
            VALUES (:sid, 'test', 'GENERATE', 'v1', 'negative-control', 1)
            """
        ),
        {"sid": session_id},
    )
    db.execute(
        text(
            """
            INSERT INTO template (template_id, version, type, structure, required_fields,
                                  prefilled_fields, source_type)
            VALUES ('TPL_NEG', 1, 'test', '{}'::jsonb, ARRAY[]::text[], ARRAY[]::text[],
                    'SEED_TEMPLATE')
            ON CONFLICT (template_id) DO NOTHING
            """
        )
    )
    db.execute(
        text(
            """
            INSERT INTO draft_configuration (id, session_id, template_id, resolved_fields)
            VALUES (:did, :sid, 'TPL_NEG', '{}'::jsonb)
            """
        ),
        {"did": draft_id, "sid": session_id},
    )
    db.execute(
        text(
            """
            INSERT INTO artifact (id, session_id, draft_id, version, catalog_xml, config_json,
                                  target_plan, target_usage, validation_plan, xsd_valid)
            VALUES (:aid, :sid, :did, 1, '<catalog/>', '{}'::jsonb, 'p', 'u', '{}'::jsonb, TRUE)
            """
        ),
        {"aid": artifact_id, "sid": session_id, "did": draft_id},
    )

    with pytest.raises((IntegrityError, DBAPIError)) as exc:
        db.execute(
            text(
                """
                INSERT INTO publish_package
                    (id, artifact_id, added_count, updated_count, deleted_count,
                     retained_count, current_catalog_state)
                VALUES (:pid, :aid, 0, 1, 1, 3, 'existing target retained')
                """
            ),
            {"pid": uuid.uuid4(), "aid": artifact_id},
        )

    assert "ck_no_destructive_deletion" in str(exc.value), (
        "A publish package claiming a deletion was accepted. Constitutional Principle VII requires "
        "that such a package have no representation in the database at all."
    )


def test_billing_adapter_exposes_no_delete_verb() -> None:
    """Not implemented, rather than prevented.

    Skips until T075. When the adapter lands, any method whose name suggests removal fails this —
    including a well-meaning `deactivate_plan` that a future developer adds because it "isn't
    really a delete".
    """
    try:
        from src.services import billing_adapter
    except ImportError:
        pytest.skip("T075 not implemented yet — billing_adapter does not exist")

    forbidden_fragments = ("delete", "remove", "drop", "purge", "destroy", "deactivate")
    offenders = [
        name
        for name in dir(billing_adapter)
        if not name.startswith("_") and any(f in name.lower() for f in forbidden_fragments)
    ]

    assert not offenders, (
        f"billing_adapter exposes {offenders}. Constitutional Principle VII: catalog deletion is "
        f"not implemented. If one of these is genuinely non-destructive, rename it so that it does "
        f"not read as a removal — and say why in docs/decision-log.md."
    )
