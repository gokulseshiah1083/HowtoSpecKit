"""T028 — template corpus.

Two templates only, matching the POC scope: per-unit usage add-on and tiered usage add-on
(C-03 governs whether more are needed). Both carry `required_fields`, which drives the
`required_fields_complete_boost` term in scoring — the same versioned template that scores against a
request is the one that renders it (research.md R-03).
"""

from __future__ import annotations

import json

from sqlalchemy import create_engine, text

TEMPLATES = [
    {
        "template_id": "TPL_DATACLOUD_API_USAGE_PER_UNIT",
        "version": 1,
        "type": "Usage Per Unit Add On",
        "source_type": "SEED_TEMPLATE",
        "required_fields": [
            "customer", "region", "product", "billingPeriod", "billingMode",
            "currency", "usageUnit", "chargeModel", "unitRate",
        ],
        "prefilled_fields": [
            "product", "region", "customer", "billingPeriod", "billingMode",
            "currency", "usageUnit", "chargeModel", "unitRate",
        ],
        "structure": {
            "planShape": "EVERGREEN",
            "usageType": "CONSUMABLE",
            "tierBlocks": 1,
            "description": "Matches the requested usage-per-unit add-on structure.",
        },
    },
    {
        "template_id": "TPL_DATACLOUD_API_TIERED_USAGE",
        "version": 1,
        "type": "Tiered Usage Add On",
        "source_type": "SEED_TEMPLATE",
        "required_fields": [
            "customer", "region", "product", "billingPeriod", "billingMode",
            "currency", "usageUnit", "chargeModel", "tiers",
        ],
        "prefilled_fields": [
            "product", "region", "customer", "billingPeriod", "billingMode",
            "currency", "usageUnit",
        ],
        "structure": {
            "planShape": "EVERGREEN",
            "usageType": "CONSUMABLE",
            "tierBlocks": "many",
            "description": "Alternative structure — requires reviewer adaptation of tier pricing.",
        },
    },
]


def seed_templates(url: str) -> None:
    engine = create_engine(url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        for t in TEMPLATES:
            conn.execute(
                text(
                    """
                    INSERT INTO template
                        (template_id, version, type, structure, required_fields,
                         prefilled_fields, source_type)
                    VALUES
                        (:tid, :ver, :typ, CAST(:structure AS jsonb), :req, :pre,
                         CAST(:src AS template_source_type))
                    ON CONFLICT (template_id) DO UPDATE SET
                        version = EXCLUDED.version,
                        structure = EXCLUDED.structure,
                        required_fields = EXCLUDED.required_fields,
                        prefilled_fields = EXCLUDED.prefilled_fields,
                        indexed_at = now()
                    """
                ),
                {
                    "tid": t["template_id"],
                    "ver": t["version"],
                    "typ": t["type"],
                    "structure": json.dumps(t["structure"]),
                    "req": t["required_fields"],
                    "pre": t["prefilled_fields"],
                    "src": t["source_type"],
                },
            )
    print(f"  → {len(TEMPLATES)} templates")
