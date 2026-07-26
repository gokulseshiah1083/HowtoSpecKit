"""T044 — requirement inference. STUB: implemented in US1.

This is the ONLY module in the codebase permitted to import an LLM client. The import-linter
contract `P-IV: deterministic layers must not import an LLM client` names it as a forbidden import
for services/artifact, services/billing_adapter and services/insight.allowlist — so the boundary is
enforced from this file outward.

Implementation rules for T044:
  * Constrained structured output into a Pydantic model. Never parse free text (research.md R-08).
  * Every extracted field is tagged Provenance.REQUEST. There is no third provenance to reach for.
  * A field the model cannot resolve is returned UNRESOLVED with a null value (FR-004). Do not fall
    back to evidence, a default, or the most common historical value — that is precisely the
    behaviour constitutional Principle II forbids.
  * Record Settings.prompt_version on the session (FR-056), so a quality regression is traceable to
    a prompt change rather than argued about.
"""

from __future__ import annotations

from typing import Any


def infer_requirement(request_text: str, prompt_version: str) -> Any:
    """Extract a structured requirement from natural language."""
    raise NotImplementedError("T044 — implemented in User Story 1")
