# Data Model: Billing Event Agent

**Phase**: 1 | **Branch**: `001-billing-event-agent` | **Date**: 2026-07-25

Thirteen entities. The model is shaped by the constitution rather than by convenience — provenance is
a column constraint, artifacts have no update path, and approvals are append-only.

---

## Entity relationship overview

```text
Session ─┬─ InferredRequirement ─── RequirementField (provenance-tagged)
         ├─ EvidenceItem [4 surfaces]
         ├─ TemplateRecommendation ─── ScoreBreakdown
         ├─ DraftConfiguration ─── Override
         └─ Artifact (immutable) ─┬─ ReconciliationRow
                                  ├─ GateResult
                                  ├─ PublishPackage
                                  ├─ ApprovalEvent (append-only)
                                  ├─ ProofResult
                                  └─ TestResult

QueryAudit (standalone — insight plane)
Template (reference data)
```

---

## 1. Session

The container for one end-to-end run.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `request_text` | TEXT NOT NULL | The original natural-language request, never modified |
| `stage` | ENUM NOT NULL | `REQUEST` · `DISCOVER` · `RECOMMEND` · `GENERATE` · `VALIDATE` · `REVIEW` · `PUBLISHED` · `FAILED` |
| `prompt_version` | VARCHAR NOT NULL | Recorded per FR-056 |
| `created_by` | VARCHAR NOT NULL | |
| `version` | INT NOT NULL | Optimistic concurrency — FR-057 |
| `created_at` / `updated_at` | TIMESTAMPTZ | |

**Rules**: stage transitions are forward-only except an explicit reset to `GENERATE`. A write with a
stale `version` raises a conflict rather than overwriting (FR-057; behaviour on conflict blocked on
C-10).

---

## 2. InferredRequirement & RequirementField

Split into two tables specifically so provenance can be a column constraint rather than a convention.

**InferredRequirement**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `session_id` | UUID FK → Session | |
| `confidence_overall` | NUMERIC(4,3) | |
| `created_at` | TIMESTAMPTZ | |

**RequirementField**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `requirement_id` | UUID FK | |
| `name` | ENUM NOT NULL | `customer` · `region` · `product` · `request_type` · `billing_mode` · `billing_period` · `usage_unit` · `charge_model` · `currency` · `unit_rate` · `effective_date` · `proof_quantity` |
| `value` | TEXT NULL | NULL when `state = UNRESOLVED` |
| `provenance` | ENUM NOT NULL | **`REQUEST` or `OVERRIDE` only** |
| `state` | ENUM NOT NULL | `RESOLVED` · `UNRESOLVED` |
| `confidence` | NUMERIC(4,3) NULL | |
| `attributed_to` | VARCHAR NULL | Required when `provenance = OVERRIDE` |
| `attributed_at` | TIMESTAMPTZ NULL | Required when `provenance = OVERRIDE` |

**Constraints — this is where Principle II lives**

```sql
-- Provenance is exhaustively two-valued. There is no EVIDENCE provenance to write.
CHECK (provenance IN ('REQUEST', 'OVERRIDE'))

-- An override must name its author.
CHECK (provenance <> 'OVERRIDE' OR (attributed_to IS NOT NULL AND attributed_at IS NOT NULL))

-- An unresolved field carries no value. It is never quietly filled.
CHECK (state <> 'UNRESOLVED' OR value IS NULL)

UNIQUE (requirement_id, name)
```

Satisfies FR-003, FR-004, FR-018.

---

## 3. EvidenceItem

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `session_id` | UUID FK | |
| `surface` | ENUM NOT NULL | `RUNTIME_CONTEXT` · `HISTORICAL_COMPARISON` · `CATALOG_SCHEMA` · `IMPLEMENTATION_CONTEXT` |
| `source_ref` | VARCHAR NOT NULL | |
| `payload` | JSONB NOT NULL | |
| `similarity` | NUMERIC(5,4) NULL | Present for `HISTORICAL_COMPARISON` |
| `configuration_fit` | NUMERIC(5,2) NULL | The displayed fit percentage — FR-008 |
| `comparison_only` | BOOLEAN NOT NULL DEFAULT TRUE | |
| `is_synthetic` | BOOLEAN NOT NULL DEFAULT FALSE | Labelled in the UI per Assumptions |
| `embedding` | VECTOR(1536) NULL | pgvector, HNSW index |

**Constraint**

```sql
-- Historical evidence is comparison-only. There is no path to set this false.
CHECK (surface <> 'HISTORICAL_COMPARISON' OR comparison_only = TRUE)
```

Satisfies FR-006, FR-007, FR-009.

---

## 4. Template *(reference data)*

| Field | Type | Notes |
|---|---|---|
| `template_id` | VARCHAR PK | e.g. a per-unit usage add-on template identifier |
| `version` | INT NOT NULL | |
| `type` | VARCHAR NOT NULL | |
| `structure` | JSONB NOT NULL | |
| `required_fields` | TEXT[] NOT NULL | |
| `prefilled_fields` | TEXT[] NOT NULL | |
| `source_type` | ENUM NOT NULL | `SEED_TEMPLATE` · `DERIVED` — drives the base score |
| `indexed_at` | TIMESTAMPTZ NOT NULL | Shown in the UI as the index timestamp |
| `embedding` | VECTOR(1536) | |

---

## 5. TemplateRecommendation & ScoreBreakdown

**TemplateRecommendation**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `session_id` | UUID FK | |
| `template_id` | VARCHAR FK | |
| `rank` | INT NOT NULL | |
| `matched_fields` | TEXT[] NOT NULL | FR-014 |
| `review_required_deltas` | JSONB NOT NULL | FR-015 — each entry names the field, requested value and evidence value |
| `supporting_evidence_count` | INT NOT NULL | |
| `below_threshold` | BOOLEAN NOT NULL | TRUE when no candidate clears the floor — FR-016 |

**ScoreBreakdown** — one row per recommendation, rendered verbatim to the reviewer (FR-013)

| Field | Type |
|---|---|
| `recommendation_id` | UUID PK FK |
| `base_source_score` | NUMERIC(5,2) |
| `product_match_boost` | NUMERIC(5,2) |
| `charge_model_match_boost` | NUMERIC(5,2) |
| `required_fields_complete_boost` | NUMERIC(5,2) |
| `no_conflicts_boost` | NUMERIC(5,2) |
| `final_fit_capped` | NUMERIC(5,2) |

**Rule**: `final_fit_capped = LEAST(cap, sum of terms)`. Asserted in a unit test — a breakdown whose
terms do not reconcile to the headline is a defect, not a rounding artefact.

---

## 6. DraftConfiguration & Override

**DraftConfiguration**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `session_id` | UUID FK | |
| `template_id` | VARCHAR FK | |
| `resolved_fields` | JSONB NOT NULL | Assembled from requirement + overrides **only** |
| `review_note` | TEXT NULL | |
| `created_at` | TIMESTAMPTZ | |

**Override** — additive and individually attributed

| Field | Type |
|---|---|
| `id` | UUID PK |
| `draft_id` | UUID FK |
| `field_name` | ENUM (same set as RequirementField.name) |
| `previous_value` | TEXT |
| `new_value` | TEXT |
| `author` | VARCHAR NOT NULL |
| `created_at` | TIMESTAMPTZ NOT NULL |

**Rule**: reset-to-requested (FR-019) deletes the override rows and rebuilds `resolved_fields` from
the requirement. It does not write a compensating override, so no override attribution survives a
reset.

---

## 7. Artifact *(immutable)*

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `session_id` | UUID FK | |
| `draft_id` | UUID FK | |
| `version` | INT NOT NULL | Increments per regeneration |
| `catalog_xml` | TEXT NOT NULL | |
| `config_json` | JSONB NOT NULL | |
| `target_plan` | VARCHAR NOT NULL | |
| `target_usage` | VARCHAR NOT NULL | |
| `validation_plan` | JSONB NOT NULL | FR-024 |
| `xsd_valid` | BOOLEAN NOT NULL | FR-021 |
| `created_at` | TIMESTAMPTZ NOT NULL | |

**Rules — Principle VI**

- No `UPDATE` grant on this table for the application role. Regeneration inserts a new row with an
  incremented `version` (FR-023).
- `UNIQUE (session_id, version)`.
- An artifact with `xsd_valid = FALSE` is never offered to a reviewer.

---

## 8. ReconciliationRow

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `artifact_id` | UUID FK | |
| `category` | ENUM NOT NULL | `COMMERCIAL_IDENTITY` · `CATALOG_IDENTITY` · `PRICING` · `PROOF_SCENARIO` |
| `field` | VARCHAR NOT NULL | |
| `source_request_value` | TEXT NULL | |
| `generated_artifact_value` | TEXT NULL | |
| `billing_payload_value` | TEXT NULL | |
| `status` | ENUM NOT NULL | `MATCH` · `MISMATCH` · `NOT_APPLICABLE` |

Satisfies FR-025. Publish is refused while any row is `MISMATCH` (FR-028).

---

## 9. GateResult

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `artifact_id` | UUID FK | |
| `gate_id` | ENUM NOT NULL | `XML_SCHEMA_VALIDITY` · `NO_DESTRUCTIVE_DELETION` · `CREDENTIAL_CONFIGURATION` · `NO_SCOPE_LEAKAGE` · `CUSTOMER_ACCOUNT_MAPPING` · `PUBLISH_PACKAGE_PREPARED` · `DUPLICATE_PUBLISH_CHECK` · `REVIEWER_APPROVAL` |
| `status` | ENUM NOT NULL | `PASSED` · `FAILED` · `NOT_APPLICABLE` |
| `detail` | TEXT NOT NULL | Human-readable, always populated |
| `evaluated_at` | TIMESTAMPTZ NOT NULL | |

**Rule — Principle VII**: gate evaluation catching an exception writes `FAILED`. There is no
`UNKNOWN` status, because an unknown gate that renders differently from a failed one invites someone
to treat it as passable (FR-027).

---

## 10. PublishPackage

| Field | Type |
|---|---|
| `id` | UUID PK |
| `artifact_id` | UUID FK |
| `added_count` / `updated_count` / `deleted_count` / `retained_count` | INT NOT NULL |
| `current_catalog_state` | VARCHAR NOT NULL |
| `prepared_at` | TIMESTAMPTZ NOT NULL |

**Constraint — Principle VII**

```sql
CHECK (deleted_count = 0)
```

Satisfies FR-031, FR-032. The constraint means a package that would delete cannot even be persisted.

---

## 11. ApprovalEvent *(append-only)*

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `artifact_id` | UUID FK | |
| `artifact_version` | INT NOT NULL | Compared at publish — FR-029 |
| `approver` | VARCHAR NOT NULL | |
| `decision` | ENUM NOT NULL | `APPROVED` · `REJECTED` · `REVOKED` |
| `note` | TEXT NULL | |
| `created_at` | TIMESTAMPTZ NOT NULL | |

**Rules — Principle I**

- No `UPDATE` or `DELETE` grant. A revocation is a new row with `decision = REVOKED` (FR-034).
- Publish reads the latest event for the artifact and refuses unless it is `APPROVED` **and**
  `artifact_version` equals the version being published. Regeneration therefore invalidates a prior
  approval automatically without any explicit invalidation step (FR-030).

---

## 12. ProofResult

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `artifact_id` | UUID FK | |
| `usage_quantity` | NUMERIC(18,4) NOT NULL | |
| `usage_unit` | VARCHAR NOT NULL | |
| `billing_period` | VARCHAR NOT NULL | |
| `expected_amount` | NUMERIC(18,4) NOT NULL | Computed with no engine access — FR-037 |
| `engine_amount` | NUMERIC(18,4) NULL | NULL when status is `UNRUN` |
| `currency` | CHAR(3) NOT NULL | |
| `status` | ENUM NOT NULL | `MATCHED` · `MISMATCH` · `UNRUN` |
| `explanation` | TEXT NULL | Required when `MISMATCH` — FR-039 |
| `subscription_id` | VARCHAR NULL | |
| `invoice_id` / `invoice_number` / `invoice_date` | VARCHAR / INT / DATE NULL | |
| `computed_at` | TIMESTAMPTZ NOT NULL | |

**Constraints**

```sql
CHECK (status <> 'MISMATCH' OR explanation IS NOT NULL)
CHECK (status <> 'UNRUN'    OR engine_amount IS NULL)
```

**Rule — Principle III**: the UI reads this row. A refresh writes a new row and marks the prior one
superseded; it never recomputes on read (FR-040). Billing runtime unreachable ⇒ `UNRUN`, never
`MATCHED` (FR-045).

---

## 13. TestResult

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `artifact_id` | UUID FK | |
| `test_id` | VARCHAR NOT NULL | `BILL-nnn` or `REG-ST-nnn` |
| `suite` | ENUM NOT NULL | `FUNCTIONAL_REVIEWER` · `FUNCTIONAL_EXTENDED` · `STATIC_REGRESSION` |
| `stage` | VARCHAR NOT NULL | e.g. catalog lifecycle, subscription setup |
| `case_group` | VARCHAR NULL | Regression grouping |
| `purpose` | TEXT NOT NULL | |
| `source_value` / `target_value` | TEXT NULL | |
| `status` | ENUM NOT NULL | `PASSED` · `FAILED` · `BLOCKED` · `NOT_RUN` |
| `requires_explicit_proof_run` | BOOLEAN NOT NULL | FR-042 |
| `origin` | ENUM NOT NULL | `CURRENT_RUN` · `REPLAYED` |
| `explanation` | TEXT NULL | Populated on demand — FR-044 |

---

## 14. QueryAudit *(insight plane)*

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `actor` | VARCHAR NOT NULL | |
| `natural_question` | TEXT NOT NULL | |
| `resolved_query` | TEXT NOT NULL | |
| `datasets` | TEXT[] NOT NULL | |
| `row_count` | INT NOT NULL | 0 is a legitimate value — FR-053 |
| `outcome` | ENUM NOT NULL | `ANSWERED` · `EMPTY` · `REJECTED_ALLOWLIST` · `REJECTED_MUTATION` · `FAILED` |
| `created_at` | TIMESTAMPTZ NOT NULL | |

**Rules — Principle V**

- Written by the write-capable connection **before** results are serialised (FR-051).
- `outcome` distinguishes empty from failed from rejected, so an audit trail can answer "did anyone
  ever try to mutate through this surface" (FR-052, FR-053).

---

## Database roles

| Role | Grants | Used by |
|---|---|---|
| `app_rw` | `SELECT/INSERT` on all tables; `UPDATE` on `Session` only; **no `UPDATE`/`DELETE` on `Artifact`, `ApprovalEvent`, `GateResult`, `ProofResult`** | Orchestrator, recommender, artifact, billing adapter |
| `insight_ro` | `SELECT` on curated views only. No table grants, no DDL, no administrative privileges | Insight service query execution |
| `audit_w` | `INSERT` on `QueryAudit` only | Insight service audit writer |

The split between `insight_ro` and `audit_w` is what allows the audit to be written before results
are returned while the query itself remains incapable of writing anything (R-07).

---

## Indices

```sql
CREATE INDEX ON evidence_item USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON evidence_item (session_id, surface);
CREATE INDEX ON template USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON artifact (session_id, version DESC);
CREATE INDEX ON approval_event (artifact_id, created_at DESC);
CREATE INDEX ON test_result (artifact_id, suite, status);
CREATE INDEX ON query_audit (actor, created_at DESC);
```
