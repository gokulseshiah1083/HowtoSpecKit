"""T027 — historical comparison corpus.

Every generated record carries `is_synthetic = TRUE`, and the interface labels it as such.

That flag is not bookkeeping. A reviewer who believes they are looking at their own organisation's
pricing history will weight it very differently from a reviewer who knows it was generated to
populate a demo. Presenting synthetic history as real would be a small lie that compounds into a
recommendation someone trusts for the wrong reason.

C-08 decides whether the client supplies real, anonymised or synthetic data. Until it is answered,
synthetic-and-labelled is the only honest option.
"""

from __future__ import annotations

import json
import random
import uuid

from sqlalchemy import create_engine, text

REGIONS = ["REGION_A", "REGION_B", "REGION_C"]
CURRENCIES = {"REGION_A": "GBP", "REGION_B": "EUR", "REGION_C": "USD"}
PRODUCTS = ["DataCloud API", "DataCloud Storage", "DataCloud Streaming"]
UNITS = ["api_call", "gb_stored", "stream_minute"]
RECORD_COUNT = 150


def seed_history(url: str, seed: int = 20260725) -> None:
    rng = random.Random(seed)  # deterministic — a demo that differs per run is a demo you cannot rehearse
    engine = create_engine(url, isolation_level="AUTOCOMMIT")

    rows = []
    for i in range(RECORD_COUNT):
        region = rng.choice(REGIONS)
        product = rng.choice(PRODUCTS)
        unit = UNITS[PRODUCTS.index(product)]
        customer = 901000 + rng.randint(0, 400)
        rate = round(rng.choice([0.010, 0.0125, 0.015, 0.018, 0.020]), 4)
        plan = f"{product.lower().replace(' ', '-')}-{region.lower().replace('_', '-')}-cust{customer}-{unit}-usage"
        rows.append(
            {
                "id": str(uuid.uuid4()),
                "source_ref": f"EVT_{i:06d}_{plan}",
                "payload": json.dumps(
                    {
                        "planName": plan,
                        "product": product,
                        "region": region,
                        "customer": str(customer),
                        "usageUnit": unit,
                        "chargeModel": "Usage Per Unit",
                        "billingPeriod": "MONTHLY",
                        "billingMode": "IN_ARREAR",
                        "currency": CURRENCIES[region],
                        "historicalRatePerUnit": rate,
                        "status": "ACTIVE",
                    }
                ),
            }
        )

    with engine.connect() as conn:
        # Corpus rows are session-independent reference evidence; they are attached to a session at
        # retrieval time. Stored with a nil session id so the FK holds without inventing a session.
        conn.execute(text("DELETE FROM evidence_item WHERE is_synthetic = TRUE"))
        conn.execute(
            text(
                """
                INSERT INTO session (id, request_text, stage, prompt_version, created_by, version)
                VALUES ('00000000-0000-0000-0000-000000000000', '<seed corpus>', 'REQUEST',
                        'seed', 'seeder', 1)
                ON CONFLICT (id) DO NOTHING
                """
            )
        )
        for r in rows:
            conn.execute(
                text(
                    """
                    INSERT INTO evidence_item
                        (id, session_id, surface, source_ref, payload,
                         comparison_only, is_synthetic)
                    VALUES
                        (CAST(:id AS uuid),
                         '00000000-0000-0000-0000-000000000000',
                         CAST('HISTORICAL_COMPARISON' AS evidence_surface),
                         :source_ref, CAST(:payload AS jsonb), TRUE, TRUE)
                    """
                ),
                r,
            )
    print(f"  → {len(rows)} historical records (all flagged synthetic)")
