"""T033 — Principle III: proof over assertion.

This is the most important test in the repository, and the one most likely to be broken by an
innocent refactor.

The proof is only meaningful if the expected amount and the engine amount are produced
independently. Both sides need to round to currency precision, so the natural instinct is to share a
rounding helper. Sharing it means a rounding bug cancels out on both sides — the comparison passes,
the proof reports MATCHED, and the invoice is wrong. Nobody would ever see it.

So: `expected_amount` may not import the billing adapter, directly or transitively, and there is no
shared arithmetic between them. Two checks, one static and one structural, because the static check
alone would miss a runtime import.
"""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.negative

BACKEND = Path(__file__).resolve().parents[2]
EXPECTED_AMOUNT = BACKEND / "src" / "services" / "artifact" / "expected_amount.py"


def test_import_linter_contracts_pass() -> None:
    """The CI enforcement itself. If this fails, so does the deployment gate."""
    try:
        result = subprocess.run(
            ["lint-imports"], cwd=BACKEND, capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        pytest.skip(
            "lint-imports not on PATH — install the dev group with `uv sync --group dev`. "
            "CI runs it as a separate step, so this skip does not weaken the gate."
        )

    if result.returncode != 0 and "does not exist" in (result.stdout + result.stderr):
        pytest.skip("A contracted module does not exist yet — the contract has nothing to check")

    assert result.returncode == 0, (
        "import-linter contracts failed. This is a constitutional violation, not a style problem.\n"
        "Either expected_amount has reached the billing adapter (voiding every proof result), or a "
        "deterministic module has acquired an LLM dependency.\n\n"
        f"{result.stdout}\n{result.stderr}"
    )


def test_expected_amount_does_not_import_the_adapter() -> None:
    """Static AST check — catches the import even if import-linter is misconfigured."""
    if not EXPECTED_AMOUNT.exists():
        pytest.skip("T093 not implemented yet — expected_amount.py does not exist")

    tree = ast.parse(EXPECTED_AMOUNT.read_text(encoding="utf-8"))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)

    forbidden = [
        m
        for m in imported
        if "billing_adapter" in m or m in {"httpx", "requests", "killbill_client"}
    ]
    assert not forbidden, (
        f"expected_amount.py imports {forbidden}. The expected amount must be computed with no "
        f"access to the engine result — otherwise the comparison compares a number to itself and "
        f"the proof proves nothing."
    )


def test_expected_amount_shares_no_rounding_helper_with_the_adapter() -> None:
    """The subtle one.

    A shared rounding utility is the single most plausible way to void Principle III without anyone
    intending to. It looks like sensible DRY. It makes a rounding bug cancel out on both sides of
    the comparison.
    """
    if not EXPECTED_AMOUNT.exists():
        pytest.skip("T093 not implemented yet")

    adapter_dir = BACKEND / "src" / "services" / "billing_adapter"
    if not adapter_dir.exists():
        pytest.skip("T075 not implemented yet")

    source = EXPECTED_AMOUNT.read_text(encoding="utf-8")
    tree = ast.parse(source)

    shared_modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if "round" in node.module.lower() or "money" in node.module.lower():
                shared_modules.append(node.module)

    for module in shared_modules:
        rel = module.replace(".", "/") + ".py"
        candidate = BACKEND / rel
        if candidate.exists():
            adapter_sources = "\n".join(
                p.read_text(encoding="utf-8") for p in adapter_dir.glob("*.py")
            )
            assert module not in adapter_sources, (
                f"Both expected_amount.py and the billing adapter import {module}. If that module "
                f"performs rounding, a bug in it cancels out across the comparison and the proof "
                f"passes when it should fail. Each side must implement its own rounding; the "
                f"boundary test asserts they agree."
            )
