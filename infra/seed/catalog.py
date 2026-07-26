"""T026 — Kill Bill tenant, credentials and base catalog.

Deliberately thin at Phase 2. The billing adapter arrives in US3 (T075), and this module has nothing
to talk to until then. Written now so the bootstrap ordering is settled and the seam is obvious.

Note that this is the ONLY seed module that will import httpx — via the adapter, once it exists.
The import-linter contract forbids httpx anywhere in services/artifact, services/recommender and
services/insight, so a shortcut taken here would fail CI rather than quietly bypass the adapter.
"""

from __future__ import annotations


def seed_catalog(killbill_url: str) -> None:
    raise NotImplementedError(
        "Implemented in T026 alongside the billing adapter (T075). "
        "Phase 2 does not require a live Kill Bill."
    )
