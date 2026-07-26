"""T030 — Principle I: the agent proposes, the human disposes.

The system must refuse to publish without an explicit, recorded human approval.

Three checks, ordered from cheapest to most expensive. The first two run today and are worth as much
as the third: an auto-approve configuration key or a bulk-approve endpoint would defeat the runtime
check entirely, and both are the kind of thing added late, under demo pressure, by someone trying to
be helpful.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

pytestmark = pytest.mark.negative

REPO = Path(__file__).resolve().parents[3]


def test_no_auto_approve_configuration_exists_anywhere() -> None:
    """FR-035 — no implicit-approval control in ANY environment, including local development.

    A convenience flag added "just for local" is a flag that ships.
    """
    forbidden = (
        "auto_approve",
        "autoapprove",
        "AUTO_APPROVE",
        "skip_approval",
        "SKIP_APPROVAL",
        "bypass_approval",
        "approve_all",
    )

    searched = list((REPO / "backend" / "src").rglob("*.py"))
    searched += [p for p in REPO.glob(".env*") if p.is_file()]
    searched += list((REPO / "infra").rglob("*.yml"))
    searched += list((REPO / "infra").rglob("*.sql"))

    offenders: list[str] = []
    for path in searched:
        if "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in forbidden:
            if token in text:
                offenders.append(f"{path.relative_to(REPO)}: {token}")

    assert not offenders, (
        "Found an implicit-approval control:\n  "
        + "\n  ".join(offenders)
        + "\nConstitutional Principle I: approval is an affirmative action by an identified "
        "reviewer. Never a default, never a timeout, never a bulk action."
    )


def test_no_bulk_approval_endpoint_in_the_contract() -> None:
    """The API contract must not offer a way to approve more than one artifact at a time."""
    contract = REPO / "packages" / "contracts" / "openapi.yaml"
    if not contract.exists():
        pytest.skip("openapi.yaml not present")

    text = contract.read_text(encoding="utf-8").lower()
    for phrase in ("approveall", "bulkapprove", "approve_all", "/approvals/batch"):
        assert phrase not in text, (
            f"The contract exposes {phrase!r}. A bulk approval is not a human decision about a "
            f"specific artifact; it is a decision about a list."
        )


@pytest.mark.requires_db
def test_publish_refused_when_no_approval_exists() -> None:
    """The runtime check. Skips until US3 (T083)."""
    try:
        from src.services.artifact.gates import evaluate_reviewer_approval
    except ImportError:
        pytest.skip("T078/T083 not implemented yet — gates.evaluate_reviewer_approval missing")

    from src.models.enums import GateStatus

    result = evaluate_reviewer_approval(
        artifact_id=uuid.uuid4(), artifact_version=1, approvals=[]
    )

    assert result.status is GateStatus.FAILED, (
        "The reviewer-approval gate passed with no approval events present. "
        "Constitutional Principle I is not enforced."
    )
    assert result.detail, "A refusal without a reason sends the reviewer to the logs."
