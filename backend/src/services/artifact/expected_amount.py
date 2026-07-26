"""T093 — expected amount. STUB: implemented in US4.

Created in Phase 2 deliberately, empty. The import-linter contract
`P-III: expected amount must never reach the billing engine` names this module, and a contract
whose source module does not exist is a contract that silently does not run. Creating the file now
means the guard is live from the first commit rather than from the commit that happens to add it.

Implementation rules for whoever picks up T093 — these are not style preferences:

  * Compute from the reviewed DraftConfiguration ONLY. No invoice object, no engine response, no
    billing adapter reference, not even for a sanity check.
  * Implement rounding here, locally. Do NOT import a shared rounding helper that the adapter also
    uses. A shared helper means a rounding bug cancels out across the comparison — the proof
    reports MATCHED and the invoice is wrong, permanently and invisibly.
  * The comparison itself lives elsewhere (orchestrator/proof_service.py) and receives two numbers.
    This module never sees the other one.

Rounding rule is BLOCKED ON C-02 — read it from Settings.currency_rounding, never hard-code it.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def compute_expected_amount(draft_configuration: Any) -> Decimal:
    """Compute the expected invoice amount from the reviewed configuration alone.

    Args:
        draft_configuration: the reviewed DraftConfiguration. Deliberately the ONLY argument —
            there is nowhere to pass an engine result even by accident.
    """
    raise NotImplementedError("T093 — implemented in User Story 4")
