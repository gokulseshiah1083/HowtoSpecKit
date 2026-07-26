"""T037 — Principle VII / FR-027: an unevaluable gate is FAILED, never UNKNOWN.

The design decision under test is an absence: GateStatus has no UNKNOWN member.

The reasoning is about human behaviour rather than software. A gate rendered as UNKNOWN reads
differently from one rendered as FAILED — it looks like a gap in our tooling rather than a problem
with the artifact — and a reviewer under time pressure will treat it as waveable. FAILED does not
offer that interpretation.

So when gate evaluation raises, it writes FAILED with the exception detail. The reviewer sees a
refusal and a reason, which is exactly what they need in order to go and fix the credential, or the
connectivity, or whatever actually broke.
"""

from __future__ import annotations

import pytest

from src.models.enums import GateStatus

pytestmark = pytest.mark.negative


def test_gate_status_has_no_unknown_member() -> None:
    members = set(GateStatus)
    assert members == {GateStatus.PASSED, GateStatus.FAILED, GateStatus.NOT_APPLICABLE}, (
        f"GateStatus is {sorted(m.value for m in members)}. If an UNKNOWN or PENDING member has "
        f"been added, FR-027 is repealed: a reviewer will read it as 'our tooling is flaky' rather "
        f"than 'this artifact is not ready', and wave it through."
    )

    for forbidden in ("UNKNOWN", "PENDING", "SKIPPED", "INDETERMINATE", "ERROR"):
        with pytest.raises(ValueError):
            GateStatus(forbidden)


def test_gate_evaluation_returns_failed_when_it_raises() -> None:
    """Behavioural check. Skips until US3 (T078/T079)."""
    try:
        from src.services.artifact.gates import safe_evaluate
    except ImportError:
        pytest.skip("T079 not implemented yet — gates.safe_evaluate does not exist")

    from src.models.enums import GateId

    def exploding_gate(**_: object) -> None:
        raise ConnectionError("billing runtime unreachable")

    result = safe_evaluate(GateId.CREDENTIAL_CONFIGURATION, exploding_gate)

    assert result.status is GateStatus.FAILED, (
        "A gate that raised did not resolve to FAILED. Fail-closed is the whole design: a gate that "
        "could not be evaluated tells you nothing, and nothing must never render as passable."
    )
    assert "unreachable" in result.detail.lower() or "error" in result.detail.lower(), (
        "The failure detail does not carry the underlying cause. The reviewer cannot fix a "
        "credential problem they cannot see."
    )


def test_all_eight_gates_are_represented() -> None:
    """The gate set must match spec.md FR-026. A missing gate is a silently open door."""
    from src.models.enums import GateId

    expected = {
        "XML_SCHEMA_VALIDITY",
        "NO_DESTRUCTIVE_DELETION",
        "CREDENTIAL_CONFIGURATION",
        "NO_SCOPE_LEAKAGE",
        "CUSTOMER_ACCOUNT_MAPPING",
        "PUBLISH_PACKAGE_PREPARED",
        "DUPLICATE_PUBLISH_CHECK",
        "REVIEWER_APPROVAL",
    }
    actual = {g.value for g in GateId}
    assert actual == expected, (
        f"Gate set drifted from FR-026.\n  missing: {sorted(expected - actual)}\n"
        f"  unexpected: {sorted(actual - expected)}"
    )
