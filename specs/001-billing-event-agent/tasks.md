---
description: "Task list for Billing Event Agent implementation"
---

# Tasks: Billing Event Agent

**Input**: Design documents from `/specs/001-billing-event-agent/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/](./contracts/)

**Tests**: Tests ARE included. The constitution makes negative-control tests mandatory for every
non-negotiable principle — a principle without an enforcing test is treated as unimplemented.

**Organization**: Grouped by user story so each can be implemented, tested and demonstrated
independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel — different files, no dependencies
- **[Story]**: `US1`–`US5`, mapping to the spec's user stories
- Exact file paths are given in every task

## Path Conventions

Web application layout per plan.md: `backend/src/`, `frontend/src/`, `packages/`, `infra/`, `tests/`

> ✅ **R-01 decided 2026-07-25 — Python 3.11 + FastAPI.** Backend tasks are unblocked.
> The `services/billing_adapter/` boundary is load-bearing for that decision: it is what keeps a
> later Java rewrite scoped to one directory. Treat any import that crosses it as a defect.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Repository, tooling and the containerised environment

- [ ] **T001** Create monorepo structure per plan.md — `backend/`, `frontend/`, `packages/`, `infra/`, `tests/`, `docs/`
- [ ] **T002** [P] Initialise backend project with `uv`, pin Python 3.11, add FastAPI, Pydantic v2, SQLAlchemy 2.x, lxml, httpx in `backend/pyproject.toml`
- [ ] **T003** [P] Initialise frontend with Vite + React 18 + TypeScript in `frontend/package.json`; add TanStack Query and `openapi-typescript`
- [ ] **T004** [P] Configure linting and formatting — ruff + mypy (backend), ESLint + Prettier (frontend)
- [ ] **T005** Write `infra/docker-compose.yml` bringing up postgres+pgvector, Kill Bill with a **pinned image tag** (never `latest`), killbill-db and MinIO
- [ ] **T006** [P] Create `docs/decision-log.md` and seed it with R-01 through R-11 from research.md

**Checkpoint**: `docker compose up` brings the stack healthy; both projects build.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Everything every user story depends on. **No story work may begin until this phase is
complete.**

### Contract and type generation

- [ ] **T007** Move `contracts/openapi.yaml` to `packages/contracts/openapi.yaml` as the single source of truth
- [ ] **T008** [P] Add `npm run generate:api` in `frontend/` producing `frontend/src/api/types.ts` from the OpenAPI document
- [ ] **T009** [P] Add a CI drift check that fails the build when generated types differ from a fresh generation

### Data layer

- [ ] **T010** Configure Alembic in `backend/alembic/`; enable the `vector` extension in the initial migration
- [ ] **T011** [P] Implement `Session` model in `backend/src/models/session.py` with the `version` column for optimistic concurrency
- [ ] **T012** [P] Implement `InferredRequirement` and `RequirementField` in `backend/src/models/requirement.py` — **including the three CHECK constraints from data-model.md §2** (provenance two-valued; override requires attribution; unresolved implies null value)
- [ ] **T013** [P] Implement `EvidenceItem` in `backend/src/models/evidence.py` with the `comparison_only` CHECK constraint and the `vector(1536)` column
- [ ] **T014** [P] Implement `Template` in `backend/src/models/template.py`
- [ ] **T015** [P] Implement `DraftConfiguration` and `Override` in `backend/src/models/configuration.py`
- [ ] **T016** [P] Implement `Artifact` in `backend/src/models/artifact.py` with `UNIQUE (session_id, version)` and **no UPDATE grant for `app_rw`**
- [ ] **T017** [P] Implement `GateResult`, `PublishPackage` (with `CHECK (deleted_count = 0)`) and `ApprovalEvent` (append-only) in `backend/src/models/gate.py` and `approval.py`
- [ ] **T018** [P] Implement `ProofResult` in `backend/src/models/proof.py` with both CHECK constraints from data-model.md §12
- [ ] **T019** [P] Implement `TestResult` and `QueryAudit` in `backend/src/models/test_result.py` and `query_audit.py`
- [ ] **T020** Write `infra/sql/insight_ro_role.sql` creating `app_rw`, `insight_ro` and `audit_w` with exactly the grants in data-model.md
- [ ] **T021** Create HNSW and btree indices per data-model.md §Indices

### Cross-cutting infrastructure

- [ ] **T022** Implement the pipeline state machine in `backend/src/services/orchestrator/state_machine.py` — forward-only transitions with one permitted reset to `GENERATE`
- [ ] **T023** Implement optimistic concurrency in `backend/src/services/orchestrator/session_service.py`; a stale `If-Match` returns 409 and never merges *(FR-057; behaviour blocked on C-10)*
- [ ] **T024** Configure structured logging and RFC-7807 problem responses with a populated `refusedBecause` array in `backend/src/api/errors.py`
- [ ] **T025** Add `import-linter` contracts to `backend/pyproject.toml` per research.md R-02 and contracts/killbill-adapter.md, and wire `lint-imports` into CI

### Seeding

- [ ] **T026** [P] Write `infra/seed/catalog.py` creating the Kill Bill tenant, credentials and base catalog
- [ ] **T027** [P] Write `infra/seed/historical_corpus.py` generating ~150 records, every one flagged `is_synthetic = true`
- [ ] **T028** [P] Write `infra/seed/templates.py` loading the template corpus with `source_type` and required-field metadata
- [ ] **T029** Write `infra/seed/bootstrap.py` orchestrating T026–T028

### Negative controls — constitution enforcement ⚠️

> These are written **now**, not at the end. They will fail until the capability they constrain
> exists; that is correct and expected. They must never be deleted to make a build green.

- [ ] **T030** [P] `tests/negative/test_publish_without_approval_refused.py` — Principle I
- [ ] **T031** [P] `tests/negative/test_approval_invalidated_by_regeneration.py` — Principle I / FR-030
- [ ] **T032** [P] `tests/negative/test_evidence_cannot_populate_field.py` — Principle II
- [ ] **T033** [P] `tests/negative/test_expected_amount_isolated_from_engine.py` — Principle III (asserts the import contract)
- [ ] **T034** [P] `tests/negative/test_insight_role_has_no_write_grants.py` — Principle V
- [ ] **T035** [P] `tests/negative/test_artifact_is_immutable.py` — Principle VI
- [ ] **T036** [P] `tests/negative/test_publish_package_cannot_delete.py` — Principle VII
- [ ] **T037** [P] `tests/negative/test_unevaluable_gate_fails_closed.py` — Principle VII / FR-027

**Checkpoint**: migrations apply, roles enforce, `lint-imports` passes, all negative controls run
(and fail meaningfully). User story work can now begin in parallel.

---

## Phase 3: User Story 1 — Request to evidenced recommendation (Priority: P1) 🎯 MVP

**Goal**: A plain-English request becomes a structured requirement plus ranked, evidenced,
decomposable recommendations.

**Independent Test**: Submit a request; verify a structured requirement with `REQUEST` provenance on
every field, four populated evidence surfaces, and at least one recommendation whose score
decomposition reconciles to its headline — with no generation, publish or proof capability present.

### Tests for User Story 1 ⚠️

> Write these first. Ensure they fail before implementing.

- [ ] **T038** [P] [US1] Contract tests for `createSession`, `analyzeRequest`, `getEvidence`, `getRecommendations`, `selectTemplate` in `backend/tests/contract/test_sessions_contract.py`
- [ ] **T039** [P] [US1] Integration test for the full US1 journey in `backend/tests/integration/test_us1_request_to_recommendation.py`
- [ ] **T040** [P] [US1] Unit tests for every scoring term and the cap in `backend/tests/unit/test_scoring.py`, asserting the breakdown reconciles to `final_fit_capped`
- [ ] **T041** [P] [US1] Build the 50-request extraction eval set in `backend/tests/eval/extraction_set.jsonl` and a runner that fails CI on accuracy regression *(research.md R-08)*

### Implementation for User Story 1

- [ ] **T042** [US1] Implement `createSession` (`POST /sessions`) and `getSession` (`GET /sessions/{id}`) in `backend/src/api/sessions.py` (FR-001)
- [ ] **T043** [US1] Write prompt v1 in `backend/src/prompts/v1/infer_requirement.md`; record `prompt_version` on the session (FR-056)
- [ ] **T044** [US1] Implement structured-output inference in `backend/src/services/recommender/inference.py` — constrained to the Pydantic model, per-field confidence, explicit `UNRESOLVED`, never a substituted value (FR-002, FR-004; research.md R-08)
- [ ] **T045** [US1] Implement `POST /sessions/{id}/analyze` returning fields tagged `REQUEST` (FR-003, FR-005)
- [ ] **T046** [P] [US1] Implement embedding generation and hybrid retrieval — vector similarity plus structured pre-filter on customer, region, product, charge model — in `backend/src/services/recommender/retrieval.py` (research.md R-04)
- [ ] **T047** [US1] Implement runtime-context retrieval via the billing adapter, returning **explicit** `customerPresent` / `targetPlanPresent` signals rather than empty lists (FR-010)
- [ ] **T048** [US1] Implement catalog-schema and implementation-context surfaces in `retrieval.py` (FR-006)
- [ ] **T049** [US1] Implement `GET /sessions/{id}/evidence`; enforce `comparison_only` on every historical item (FR-007, FR-009)
- [ ] **T050** [US1] Implement deterministic scoring in `backend/src/services/recommender/scoring.py` — base + four boosts, capped, **no LLM import** (FR-011, FR-012; research.md R-05)
- [ ] **T051** [US1] Implement matched-fields and review-required-delta computation in `scoring.py` (FR-014, FR-015)
- [ ] **T052** [US1] Implement the configurable fit floor and `allBelowThreshold` response (FR-016) *(threshold value blocked on C-01 — ship as config, not a constant)*
- [ ] **T053** [US1] Implement `GET /sessions/{id}/recommendations` and `POST /sessions/{id}/select-template` (FR-013)
- [ ] **T054** [P] [US1] Build `frontend/src/pages/Studio.tsx` with the request input and Analyze Request action
- [ ] **T055** [P] [US1] Build `frontend/src/components/RequirementChips.tsx` showing each field with its provenance and resolved state
- [ ] **T056** [P] [US1] Build `frontend/src/components/EvidencePanel.tsx` — four surfaces, comparison-only badge on every historical record, synthetic label where applicable
- [ ] **T057** [P] [US1] Build `frontend/src/components/ScoreBreakdown.tsx` — collapsed headline, expandable to the arithmetic (FR-013, SC-010)

**Checkpoint**: US1 is fully functional and demonstrable on its own. Run T039 and the eval set.

---

## Phase 4: User Story 2 — Review, override and generate (Priority: P1)

**Goal**: A reviewer's overrides — not the evidence — produce a review-ready, schema-valid artifact.

**Independent Test**: Change the unit rate, regenerate, and verify the catalog artifact carries the
new rate, the field flips to `OVERRIDE` with attribution, the original requested value is still
visible, and a new artifact version is created leaving the prior one intact.

### Tests for User Story 2 ⚠️

- [ ] **T058** [P] [US2] Contract tests for `applyOverrides`, `resetToRequested`, `generateArtifacts` in `backend/tests/contract/test_configuration_contract.py`
- [ ] **T059** [P] [US2] Integration test in `backend/tests/integration/test_us2_review_and_generate.py`
- [ ] **T060** [P] [US2] Unit tests for override merge and reset in `backend/tests/unit/test_merge.py` — assert no override attribution survives a reset (FR-019)
- [ ] **T061** [P] [US2] Unit tests for artifact immutability in `backend/tests/unit/test_artifact_versioning.py` (FR-023)

### Implementation for User Story 2

- [ ] **T062** [US2] Implement `assemble_configuration(requirement, overrides)` in `backend/src/services/recommender/merge.py` — **signature accepts no evidence argument** (Principle II)
- [ ] **T063** [US2] Implement `PATCH /sessions/{id}/configuration` with `If-Match`, flipping changed fields to `OVERRIDE` with author and timestamp (FR-017, FR-018)
- [ ] **T064** [US2] Implement `POST /sessions/{id}/configuration/reset` deleting override rows (FR-019)
- [ ] **T065** [US2] Implement Jinja2 catalog generation over `packages/catalog-templates/` in `backend/src/services/artifact/generator.py` (FR-020; research.md R-03)
- [ ] **T066** [US2] Implement XSD validation in `backend/src/services/artifact/xsd_validator.py` against the version-pinned schema (FR-021) *(schema version blocked on C-07)*
- [ ] **T067** [US2] Implement `POST /sessions/{id}/generate` — new artifact version each time, 422 when XSD-invalid, prior versions untouched (FR-022, FR-023)
- [ ] **T068** [US2] Generate the validation plan and test-case list alongside the artifact (FR-024)
- [ ] **T069** [P] [US2] Build `frontend/src/components/ConfigurationReview.tsx` — all eight override fields plus review note, with reset
- [ ] **T070** [P] [US2] Build `frontend/src/components/ArtifactPreview.tsx` showing the **raw** catalog fragment, not a summary (FR-022)

**Checkpoint**: US1 and US2 both work independently. This is the MVP — request in, reviewed artifact
out.

---

## Phase 5: User Story 3 — Reconcile, gate and publish (Priority: P2)

**Goal**: Nothing reaches the billing runtime without a green checklist and a matching human
approval.

**Independent Test**: Publish a compliant artifact successfully; then verify refusal for each of —
a mismatched reconciliation row, each gate individually failed, a missing approval, an approval bound
to a superseded version, and a duplicate publish.

### Tests for User Story 3 ⚠️

- [ ] **T071** [P] [US3] Contract tests for `getReconciliation`, `evaluateReadiness`, `recordApproval`, `publishArtifact` in `backend/tests/contract/test_publish_contract.py`
- [ ] **T072** [P] [US3] Integration test in `backend/tests/integration/test_us3_gate_and_publish.py`
- [ ] **T073** [P] [US3] Unit tests for each gate predicate in `backend/tests/unit/test_gates.py`, **including the exception path asserting `FAILED`** (FR-027)
- [ ] **T074** [P] [US3] Unit tests for reconciliation across all four categories in `backend/tests/unit/test_reconciliation.py`

### Implementation for User Story 3

- [ ] **T075** [US3] Implement the billing adapter interface and Kill Bill client in `backend/src/services/billing_adapter/catalog.py` — **no delete verb** (contracts/killbill-adapter.md; FR-032)
- [ ] **T076** [US3] Implement three-way reconciliation in `backend/src/services/artifact/reconciliation.py` across commercial identity, catalog identity, pricing and proof scenario (FR-025)
- [ ] **T077** [US3] Implement `GET /artifacts/{id}/reconciliation` with an `allMatched` roll-up
- [ ] **T078** [US3] Implement all eight gate predicates in `backend/src/services/artifact/gates.py` as **pure functions of their arguments** — the orchestrator supplies runtime state, gates never fetch it (FR-026)
- [ ] **T079** [US3] Implement fail-closed exception handling in gate evaluation — catch returns `FAILED`, and no `UNKNOWN` status exists (FR-027)
- [ ] **T080** [US3] Implement publish-package preparation with impact counts in `backend/src/services/artifact/publish_package.py` (FR-031)
- [ ] **T081** [US3] Implement `GET /artifacts/{id}/readiness` returning gates, `ready` and the package
- [ ] **T082** [US3] Implement `POST /artifacts/{id}/approve` — append-only, bound to `artifactVersion` (FR-034)
- [ ] **T083** [US3] Implement `POST /artifacts/{id}/publish` refusing on any failed gate, missing approval, or version mismatch (FR-028, FR-029, FR-030)
- [ ] **T084** [US3] Implement duplicate detection — refuse or classify as existing-target retention, never create a second live version (FR-033)
- [ ] **T085** [US3] Audit the codebase for any implicit-approval path and confirm none exists in any environment file (FR-035)
- [ ] **T086** [P] [US3] Build `frontend/src/pages/GeneratedAssets.tsx`
- [ ] **T087** [P] [US3] Build `frontend/src/components/ReconciliationTable.tsx` — three columns and a status per row
- [ ] **T088** [P] [US3] Build `frontend/src/components/GateChecklist.tsx` with the package impact panel; publish disabled until every gate is green

**Checkpoint**: US1–US3 independently functional. All Phase 2 negative controls for Principles I and
VII should now pass.

---

## Phase 6: User Story 4 — Prove against a real invoice (Priority: P2)

**Goal**: The invoice amount is demonstrated, not asserted.

**Independent Test**: Run the proof with a known quantity and verify the persisted result carries
expected, engine, match status and identifiers. Then publish a deliberately wrong rate and verify a
`MISMATCH` with an explanation rather than a pass.

### Tests for User Story 4 ⚠️

- [ ] **T089** [P] [US4] Contract tests for `runProof`, `runFunctionalTests`, `runRegressionSuite`, `downloadArtifact` in `backend/tests/contract/test_proof_contract.py`
- [ ] **T090** [P] [US4] Integration test in `backend/tests/integration/test_us4_proof.py`, **including a deliberate mismatch case**
- [ ] **T091** [P] [US4] Boundary test for currency rounding in `backend/tests/unit/test_expected_amount_rounding.py` *(rounding rule blocked on C-02)*
- [ ] **T092** [P] [US4] Zero-usage proof test in `backend/tests/unit/test_expected_amount_zero.py` — computed and compared, never skipped as trivial

### Implementation for User Story 4

- [ ] **T093** [US4] Implement `expected_amount.py` in `backend/src/services/artifact/` computing from the `DraftConfiguration` alone, **importing nothing from `billing_adapter`** (FR-037; research.md R-06). Implement its own rounding — do not share a utility with the adapter.
- [ ] **T094** [P] [US4] Implement subscription creation in `backend/src/services/billing_adapter/subscription.py`
- [ ] **T095** [P] [US4] Implement usage recording in `backend/src/services/billing_adapter/usage.py`
- [ ] **T096** [P] [US4] Implement dry-run invoicing in `backend/src/services/billing_adapter/invoice.py`
- [ ] **T097** [US4] Implement the proof orchestration and comparison in `backend/src/services/orchestrator/proof_service.py` — receives two numbers, persists the result, **never retries on mismatch** (FR-036, FR-038, FR-039)
- [ ] **T098** [US4] Implement `UNRUN` on runtime unavailability — never `MATCHED` (FR-045)
- [ ] **T099** [US4] Implement `POST /artifacts/{id}/proof` with the refresh semantics that visibly supersede the prior persisted result (FR-040)
- [ ] **T100** [US4] Implement the ~22 functional scenarios in `tests/functional/` covering catalog lifecycle, account and subscription setup, usage calculation, invoice and proof matching, and guardrail negative controls (FR-041, FR-042)
- [ ] **T101** [US4] Implement the ~129 static regression checks in `tests/regression/` grouped by case group (FR-043)
- [ ] **T102** [US4] Implement `POST /artifacts/{id}/tests/functional` and `/tests/regression` with individual rerun and explain (FR-044)
- [ ] **T103** [US4] Implement `GET /artifacts/{id}/download` for catalog XML and config JSON (FR-046)
- [ ] **T104** [US4] Record prior publish attempts and expose them in diagnostics (FR-047)
- [ ] **T105** [P] [US4] Build `frontend/src/components/ProofPanel.tsx` showing the **persisted** result with an explicit refresh action
- [ ] **T106** [P] [US4] Build `frontend/src/components/TestResultList.tsx` with per-test rerun and explain

**Checkpoint**: US1–US4 independently functional. The demo's centrepiece — proof-matched — now works.

---

## Phase 7: User Story 5 — Governed read-only insights (Priority: P3)

**Goal**: Finance answers its own questions without any path to change data.

**Independent Test**: Ask for a known customer's subscriptions and verify the grid, the audit row and
the refusal of any mutation-shaped question.

### Tests for User Story 5 ⚠️

- [ ] **T107** [P] [US5] Contract test for `queryInsights` in `backend/tests/contract/test_insights_contract.py`
- [ ] **T108** [P] [US5] Integration test in `backend/tests/integration/test_us5_insights.py` covering answered, empty, allow-list rejection and mutation rejection
- [ ] **T109** [P] [US5] Test asserting the audit row is written **before** results are serialised, by asserting an audit row exists after an induced serialisation failure (FR-051)

### Implementation for User Story 5

- [ ] **T110** [US5] Create curated read-only views in `infra/sql/insight_views.sql` for customers, subscriptions, invoices, usage, plans and proof evidence
- [ ] **T111** [US5] Implement the field and dataset allow-list in `backend/src/services/insight/allowlist.py` (FR-050) *(field list blocked on C-06)*
- [ ] **T112** [US5] Implement the semantic layer and query generation in `backend/src/services/insight/semantic_layer.py`, validated against the allow-list before execution
- [ ] **T113** [US5] Implement mutation detection and refusal (FR-052)
- [ ] **T114** [US5] Implement the audit writer in `backend/src/services/insight/audit.py` using the `audit_w` connection, writing before serialisation, distinguishing `ANSWERED` / `EMPTY` / `REJECTED_*` / `FAILED` (FR-051, FR-053)
- [ ] **T115** [US5] Implement `POST /insights/query` executing on the `insight_ro` connection (FR-048, FR-049)
- [ ] **T116** [P] [US5] Build `frontend/src/pages/DataInsights.tsx` with the question input, answer summary and result grid
- [ ] **T117** [P] [US5] Build `frontend/src/components/QueryAuditDrawer.tsx`

**Checkpoint**: all five user stories independently functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] **T118** Implement `exportEvidenceBundle` (`GET /sessions/{id}/evidence-bundle`) assembling from persisted rows only — nothing recomputed (FR-054)
- [ ] **T119** Audit every recommendation input for reviewer visibility — anything influencing a recommendation but not shown is a defect (FR-055)
- [ ] **T120** [P] Write the Playwright golden-path e2e spec in `tests/e2e/golden-path.spec.ts` mirroring quickstart.md §5
- [ ] **T121** [P] Write Playwright variants for the four guardrail refusals in `tests/e2e/guardrails.spec.ts` mirroring quickstart.md §6
- [ ] **T122** [P] Complete `docs/evidence-contract.md` and `docs/gate-specification.md`
- [ ] **T123** Performance pass against the SC-012 targets — analyze < 6 s p95, retrieval < 3 s, generation < 5 s, proof < 45 s
- [ ] **T124** Load test 10 concurrent reviewers (SC-013)
- [ ] **T125** [P] Security pass — dependency scan, secret scan, verify `insight_ro` grants in the deployed environment
- [ ] **T126** Run the full quickstart.md validation on a clean machine
- [ ] **T127** Rehearse the twelve-minute demo end to end; record the run

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — **BLOCKS all user stories**
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; consumes US1's requirement and template selection
- **US3 (Phase 5)**: depends on Foundational; consumes US2's artifact
- **US4 (Phase 6)**: depends on Foundational; consumes US3's published plan
- **US5 (Phase 7)**: depends on Foundational **only** — genuinely parallel to US1–US4
- **Polish (Phase 8)**: depends on all desired stories

### A note on story independence

US2–US4 consume the prior story's output, which looks like a dependency chain. It is not, for
implementation purposes: each can be built and tested against a fixture standing in for its
predecessor. `backend/tests/fixtures/` provides a canned requirement, a canned artifact and a canned
published plan precisely so that three developers can work Phases 4, 5 and 6 concurrently. The
sequencing constraint is on the **demo**, not on the build.

### Within each story

Tests → models → services → endpoints → UI. Negative controls are written in Phase 2 alongside the
principle they constrain, not retrofitted.

### Parallel opportunities

- T002–T004, T006 in Setup
- T011–T019 (all models), T026–T028 (all seeds), T030–T037 (all negative controls) in Foundational
- Within each story, all `[P]` test tasks, then all `[P]` frontend component tasks
- Phases 3, 4, 5, 6 and 7 across five developers once Phase 2 completes

---

## Parallel Example: User Story 1

```bash
# All US1 tests together:
Task: "Contract tests for session endpoints in backend/tests/contract/test_sessions_contract.py"
Task: "Integration test for US1 journey in backend/tests/integration/test_us1_request_to_recommendation.py"
Task: "Unit tests for scoring terms in backend/tests/unit/test_scoring.py"
Task: "Extraction eval set in backend/tests/eval/extraction_set.jsonl"

# All US1 frontend components together:
Task: "Build RequirementChips.tsx"
Task: "Build EvidencePanel.tsx"
Task: "Build ScoreBreakdown.tsx"
```

---

## Implementation Strategy

### MVP first

1. Phase 1 — Setup
2. Phase 2 — Foundational *(critical; blocks everything)*
3. Phase 3 — US1 → **STOP and validate** against US1's Independent Test
4. Phase 4 — US2 → **STOP and validate**
5. At this point you can demo: request in, reviewed artifact out.

### Incremental delivery mapped to sprints

| Sprint | Phases | Demo at sprint end |
|---|---|---|
| Sprint 0 | Decide R-01, resolve C-01…C-10 | The seeded sandbox and agreed pricing shape |
| Sprint 1 | Phases 1, 2, 3 | A sentence becomes a scored, evidence-backed recommendation |
| Sprint 2 | Phase 4 | A reviewer changes a rate and the XML follows |
| Sprint 3 | Phases 5, 6 | Published and proven against a real invoice |
| Sprint 4 | Phases 7, 8 | Full story plus finance asking its own question |

### Parallel team strategy

Once Phase 2 completes: Backend-1 takes US1 and US2, Backend-2 takes US3 and US4, Frontend takes all
UI tasks across stories, AI engineer owns T043–T046 and T041, QA owns T100–T101 and the e2e specs.

---

## Traceability

| Story | Requirements | Success criteria | Tasks |
|---|---|---|---|
| US1 | FR-001…FR-016 | SC-002, SC-010, SC-012 | T038–T057 |
| US2 | FR-017…FR-024 | SC-002 | T058–T070 |
| US3 | FR-025…FR-035 | SC-003, SC-005, SC-006 | T071–T088 |
| US4 | FR-036…FR-047 | SC-004, SC-007 | T089–T106 |
| US5 | FR-048…FR-053 | SC-008 | T107–T117 |
| Cross-cutting | FR-054…FR-057 | SC-001, SC-009, SC-011, SC-013 | T022–T024, T118–T127 |

---

## Notes

- `[P]` means different files and no dependencies — safe to parallelise
- `[US#]` maps every task to a user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at every checkpoint and validate the story independently
- **Never delete a negative-control test to make a build green.** If T030–T037 fail, the constitution
  is not implemented; that is the finding, not the obstacle.
