# Implementation Plan: Billing Event Agent

**Branch**: `001-billing-event-agent` | **Date**: 2026-07-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-billing-event-agent/spec.md`

---

## Summary

Turn a plain-English billing request into a governed, published and proven Kill Bill pricing
configuration. A web application presents three surfaces over a single six-stage pipeline —
request → discover → recommend → generate → validate → review — with two mandatory human gates.
A language model handles extraction, retrieval and summarisation only; scoring, schema validation,
reconciliation, gate evaluation and expected-amount calculation are deterministic code. Correctness
is established by an engine-produced dry-run invoice compared against an independently computed
expected amount.

The architecture's organising idea is a **hard boundary between the probabilistic and the
deterministic**. Everything that can be wrong-but-plausible sits upstream of the reviewer;
everything downstream of the reviewer is code that either passes or refuses.

---

## Technical Context

**Language/Version**: Python 3.11 (backend), TypeScript 5.4 (frontend) — R-01 decided 2026-07-25

**Primary Dependencies**: FastAPI, Pydantic v2, SQLAlchemy 2.x, lxml (catalog XSD validation),
httpx (Kill Bill client), React 18, Vite 5, TanStack Query, openapi-typescript

**Storage**: PostgreSQL 16 with pgvector for evidence embeddings; local object storage (MinIO in
Docker Compose) for generated artifacts and evidence bundles

**Testing**: pytest + pytest-asyncio (backend), Vitest + Testing Library (frontend), Playwright
(end-to-end), schemathesis (OpenAPI contract conformance)

**Target Platform**: Linux containers via Docker Compose for local and demo; single-node deployment

**Project Type**: Web application (React frontend + Python service backend + external billing runtime)

**Performance Goals**: Analyze Request < 6 s p95; evidence retrieval < 3 s p95; artifact generation
< 5 s p95; proof run < 45 s; 10 concurrent reviewers

**Constraints**: No model call on the publish path. Insight plane holds no write grants. Catalog
deletion is not implemented. Expected-amount calculation shares no code path with the engine result.

**Scale/Scope**: 1 product family, 2 request types, 2–3 regions, 2 currencies, ~13 entities,
19 endpoints, 3 UI routes, ~150 seeded historical records

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | Status | How the plan enforces it |
|---|---|---|---|
| I | Agent proposes, human disposes | ✅ PASS | `POST /artifacts/{id}/publish` reads `ApprovalEvent` and compares `artifactVersion`; no auto-approve config key exists in any environment file. Negative-control test `test_publish_without_approval_refused`. |
| II | History informs, never populates | ✅ PASS | `assemble_configuration(requirement, overrides)` — signature accepts no evidence argument. `Provenance` is a two-value enum; a third value is a type error. Negative-control test `test_evidence_cannot_populate_field`. |
| III | Proof over assertion | ✅ PASS | `expected_amount.py` imports nothing from `billing_adapter`; enforced by an import-linter contract in CI. Proof result persisted, not recomputed on read. |
| IV | Deterministic where it matters | ✅ PASS | Scoring, validation, reconciliation, gates and amount calculation live in `services/artifact/` and `services/recommender/scoring.py` with no LLM client import. Enforced by the same import-linter contract. |
| V | Read-only insight plane | ✅ PASS | Separate `insight_ro` Postgres role with `SELECT`-only grants on curated views; `QueryAudit` written inside the same transaction before results are serialised. |
| VI | Every run is an evidence bundle | ✅ PASS | `GET /sessions/{id}/evidence-bundle` assembles from persisted rows only. Artifacts immutable — `Artifact` table has no `UPDATE` path. |
| VII | Safe by construction | ✅ PASS | No delete verb on the catalog adapter. `PublishPackage.deleted` is asserted zero in a gate. Gate evaluation returns `FAILED` on exception, never `PASSED`. |

**Result**: PASS — no violations. Complexity Tracking table below is intentionally empty.

**Re-check after Phase 1**: PASS. The data model introduced provenance as a column-level constraint
rather than application logic, which strengthens Principle II beyond the original design.

---

## Project Structure

### Documentation (this feature)

```text
specs/001-billing-event-agent/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 output — one decision still open
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── openapi.yaml     # Phase 1 output — 19 endpoints
│   └── killbill-adapter.md  # Phase 1 output — adapter boundary
├── checklists/
│   └── requirements.md  # /speckit.checklist output
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── models/                  # SQLAlchemy models — one file per entity
│   │   ├── session.py
│   │   ├── requirement.py
│   │   ├── evidence.py
│   │   ├── template.py
│   │   ├── configuration.py
│   │   ├── artifact.py
│   │   ├── gate.py
│   │   ├── approval.py
│   │   ├── proof.py
│   │   ├── test_result.py
│   │   └── query_audit.py
│   ├── services/
│   │   ├── orchestrator/        # pipeline state machine, session lifecycle
│   │   │   ├── state_machine.py
│   │   │   └── session_service.py
│   │   ├── recommender/         # inference, retrieval, scoring, override merge
│   │   │   ├── inference.py     # ← the only module allowed an LLM client
│   │   │   ├── retrieval.py
│   │   │   ├── scoring.py       # ← deterministic, no LLM import
│   │   │   └── merge.py
│   │   ├── artifact/            # generation, validation, reconciliation, gates
│   │   │   ├── generator.py
│   │   │   ├── xsd_validator.py
│   │   │   ├── reconciliation.py
│   │   │   ├── gates.py
│   │   │   └── expected_amount.py  # ← imports nothing from billing_adapter
│   │   ├── billing_adapter/     # Kill Bill REST client
│   │   │   ├── catalog.py
│   │   │   ├── subscription.py
│   │   │   ├── usage.py
│   │   │   └── invoice.py
│   │   └── insight/             # curated read-only query layer
│   │       ├── semantic_layer.py
│   │       ├── allowlist.py
│   │       └── audit.py
│   ├── api/                     # FastAPI routers, one per resource
│   │   ├── sessions.py
│   │   ├── artifacts.py
│   │   └── insights.py
│   ├── prompts/                 # versioned prompt artifacts, reviewed as code
│   │   └── v1/
│   └── config.py
└── tests/
    ├── contract/                # schemathesis against openapi.yaml
    ├── integration/             # per user story
    ├── negative/                # constitution negative controls
    └── unit/

frontend/
├── src/
│   ├── pages/
│   │   ├── Studio.tsx           # US1 + US2
│   │   ├── GeneratedAssets.tsx  # US3 + US4
│   │   └── DataInsights.tsx     # US5
│   ├── components/
│   │   ├── RequirementChips.tsx
│   │   ├── EvidencePanel.tsx
│   │   ├── ScoreBreakdown.tsx
│   │   ├── ConfigurationReview.tsx
│   │   ├── ArtifactPreview.tsx
│   │   ├── ReconciliationTable.tsx
│   │   ├── GateChecklist.tsx
│   │   ├── ProofPanel.tsx
│   │   ├── TestResultList.tsx
│   │   └── QueryAuditDrawer.tsx
│   ├── api/                     # generated from openapi.yaml — never hand-written
│   └── App.tsx
└── tests/

packages/
├── contracts/                   # openapi.yaml + generated types, single source of truth
└── catalog-templates/           # versioned catalog templates + required-field metadata

tests/
├── functional/                  # BILL-nnn scenario definitions
├── regression/                  # REG-ST-nnn static checks by case group
└── e2e/                         # Playwright, incl. the golden demo path

infra/
├── docker-compose.yml           # Postgres + pgvector, MinIO, Kill Bill, services
├── seed/                        # historical corpus + template corpus seeds
└── sql/
    └── insight_ro_role.sql      # read-only role and grants — Principle V

docs/
├── decision-log.md
├── evidence-contract.md
└── gate-specification.md
```

**Structure Decision**: Web application layout (frontend + backend) inside a single monorepo. The
monorepo is deliberate: during a fast-moving POC, the contract between artifact generation and gate
evaluation changes weekly, and splitting them across repositories makes that contract expensive to
keep honest. `packages/contracts/` holds the single OpenAPI document from which both sides generate
types — hand-written DTOs are rejected in review.

The `services/` subdivision mirrors the constitution rather than the pipeline. `recommender/` is the
only place a model call is permitted, and `inference.py` is the only file within it that may import
an LLM client. `artifact/` and `billing_adapter/` are model-free by construction, which makes
Principle IV enforceable by a CI import contract rather than by discipline.

---

## Phase Outputs

| Phase | Output | Status |
|---|---|---|
| 0 — Research | [research.md](./research.md) | Complete, **one decision open (R-01)** |
| 1 — Data model | [data-model.md](./data-model.md) | Complete |
| 1 — Contracts | [contracts/openapi.yaml](./contracts/openapi.yaml), [contracts/killbill-adapter.md](./contracts/killbill-adapter.md) | Complete |
| 1 — Quickstart | [quickstart.md](./quickstart.md) | Complete |
| 2 — Tasks | [tasks.md](./tasks.md) | Generated by `/speckit.tasks` |

---

## Requirement → Component Traceability

| Requirement range | Primary component | Story |
|---|---|---|
| FR-001 – FR-005 | `services/recommender/inference.py`, `api/sessions.py` | US1 |
| FR-006 – FR-010 | `services/recommender/retrieval.py` | US1 |
| FR-011 – FR-016 | `services/recommender/scoring.py` | US1 |
| FR-017 – FR-024 | `services/recommender/merge.py`, `services/artifact/generator.py`, `xsd_validator.py` | US2 |
| FR-025 – FR-035 | `services/artifact/reconciliation.py`, `gates.py`, `services/billing_adapter/catalog.py` | US3 |
| FR-036 – FR-047 | `services/artifact/expected_amount.py`, `services/billing_adapter/*`, `tests/functional`, `tests/regression` | US4 |
| FR-048 – FR-053 | `services/insight/*`, `infra/sql/insight_ro_role.sql` | US5 |
| FR-054 – FR-057 | `services/orchestrator/session_service.py` | Cross-cutting |

---

## Risks Carried Into Implementation

| Risk | Surfaces in | Mitigation in the plan |
|---|---|---|
| Kill Bill catalog dialect differs from assumption | US3, US4 | Adapter isolated behind an interface; XSD validation against the client's exact schema from the first sprint that touches it. Blocked on C-07. |
| Seeded history too thin for meaningful retrieval | US1 | Synthetic corpus generator in `infra/seed/`, output labelled synthetic in the UI. |
| Extraction accuracy drifts as prompts change | US1 | 50-request eval set runs in CI and blocks merge on regression; prompt version recorded per session. |
| Rounding disagreement between expected and engine amount | US4 | Rounding rule stated explicitly in `expected_amount.py` and asserted in a boundary test. Blocked on C-02. |
| Concurrent reviewers | Cross-cutting | Optimistic concurrency on `Session.version`; conflict surfaced, never merged silently. Blocked on C-10. |

---

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified.

*No violations. This table is intentionally empty.*
