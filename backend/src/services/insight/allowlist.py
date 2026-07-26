"""T111 — insight field and dataset allow-list. STUB: implemented in US5.

Created empty in Phase 2 so the import-linter contract naming this module is live from the first
commit. A contract whose source module does not exist does not run, and a guard that does not run is
indistinguishable from no guard.

Implementation notes for T111:
  * Allow-list, never deny-list. A deny-list is wrong the moment someone adds a column.
  * Validate BEFORE execution, not after (FR-050).
  * This module must stay free of LLM imports — it is the thing that constrains the model's output,
    so it cannot itself be model-driven.

Allow-list contents are BLOCKED ON C-06 (data governance).
"""

from __future__ import annotations

# Populated in T111 from the C-06 answer. Empty is the safe default: nothing is permitted until
# someone with the authority to permit it says so.
ALLOWED_DATASETS: frozenset[str] = frozenset()
ALLOWED_FIELDS: dict[str, frozenset[str]] = {}


def validate_query(resolved_query: str, datasets: list[str], fields: list[str]) -> None:
    """Raise AllowlistRefusal unless every dataset and field is permitted."""
    raise NotImplementedError("T111 — implemented in User Story 5")
