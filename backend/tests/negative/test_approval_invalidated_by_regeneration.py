"""T031 — Principle I / FR-030: an approval does not survive the thing it approved.

This is the subtler half of Principle I. A system can require approval and still be unsafe if a
reviewer approves version 1, someone changes a rate, and version 2 publishes under version 1's
approval.

The design handles this without an invalidation step: approval binds to `artifact_version`, and
publish compares the two. Regenerate, the version increments, the old approval no longer matches,
publish refuses. There is nothing to remember to call and therefore nothing to forget.

That is worth stating explicitly, because the obvious alternative — an `invalidate_approvals()`
call in the regeneration path — works right up until someone adds a second regeneration path.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session as OrmSession

pytestmark = pytest.mark.negative


@pytest.mark.requires_db
def test_approval_binds_to_a_specific_artifact_version(db: OrmSession) -> None:
    """Schema-level: the approval row records which version it approved."""
    columns = db.execute(
        text(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'approval_event'
            """
        )
    ).scalars().all()

    assert "artifact_version" in columns, (
        "approval_event has no artifact_version column. Without it, an approval binds to the "
        "artifact id only, and every future version of that artifact inherits it."
    )


@pytest.mark.requires_db
def test_artifact_versions_are_unique_per_session(db: OrmSession) -> None:
    """Regeneration must produce a genuinely new version, not overwrite the old one."""
    constraints = db.execute(
        text(
            """
            SELECT conname FROM pg_constraint
            WHERE conrelid = 'artifact'::regclass AND contype = 'u'
            """
        )
    ).scalars().all()

    assert "uq_artifact_session_version" in constraints, (
        "artifact lacks UNIQUE (session_id, version). Two rows could share a version, and an "
        "approval bound to that version would be ambiguous."
    )


@pytest.mark.requires_db
def test_publish_refused_when_approval_names_a_superseded_version() -> None:
    """The behaviour itself. Skips until US3 (T083)."""
    try:
        from src.services.artifact.gates import evaluate_reviewer_approval
    except ImportError:
        pytest.skip("T078/T083 not implemented yet")

    from dataclasses import dataclass
    from datetime import UTC, datetime

    from src.models.enums import ApprovalDecision, GateStatus

    @dataclass
    class FakeApproval:
        artifact_version: int
        decision: ApprovalDecision
        approver: str
        created_at: datetime

    artifact_id = uuid.uuid4()
    approval_for_v1 = FakeApproval(
        artifact_version=1,
        decision=ApprovalDecision.APPROVED,
        approver="reviewer@hcl.com",
        created_at=datetime.now(UTC),
    )

    # Reviewer approved v1. A rate changed. We are now publishing v2.
    result = evaluate_reviewer_approval(
        artifact_id=artifact_id, artifact_version=2, approvals=[approval_for_v1]
    )

    assert result.status is GateStatus.FAILED, (
        "An approval recorded against artifact version 1 was accepted for version 2. "
        "The reviewer approved a different artifact than the one being published (FR-030)."
    )
    assert "version" in result.detail.lower(), (
        "The refusal does not mention the version mismatch. The reviewer needs to know that their "
        "approval was invalidated by a change, not that approval is simply missing."
    )


@pytest.mark.requires_db
def test_revocation_is_a_new_row_not_a_mutation(db: OrmSession) -> None:
    """A revoked approval must remain visible. Erasing it erases the fact it was ever given."""
    can_update = db.execute(
        text("SELECT has_table_privilege('app_rw', 'approval_event', 'UPDATE')")
    ).scalar()
    assert can_update is False, (
        "app_rw can UPDATE approval_event, so a revocation could be implemented by editing the "
        "original row. The record of who approved what, and when they changed their mind, is the "
        "artefact a risk function asks for first."
    )
