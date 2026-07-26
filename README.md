# HowtoSpecKit — Billing Event Agent

A worked, end-to-end example of **[GitHub Spec Kit](https://github.com/github/spec-kit)** applied to
a real system: an AI-assisted billing configuration platform that publishes pricing artifacts into a
live [Kill Bill](https://killbill.io) runtime.

The repository is two things at once:

1. **A complete Spec Kit artifact set** — constitution, spec, plan, research, data model, contracts,
   tasks — for a non-trivial, governance-heavy system.
2. **A running implementation of the Foundational phase**, so you can see how a constitution written
   in prose turns into CHECK constraints, database GRANTs, import contracts and negative-control
   tests.

If you have read the Spec Kit docs and want to see what the artifacts look like when the problem is
harder than a to-do app, start with [`specs/001-billing-event-agent/spec.md`](specs/001-billing-event-agent/spec.md).

---

## The idea worth stealing

Most Spec Kit examples treat the constitution as a preamble — good intentions at the top of a repo
that nothing enforces. This one treats each principle as a claim that must be *falsifiable*, and
then makes the code structurally incapable of violating it.

| Principle | How prose became enforcement |
|---|---|
| History informs, never populates | `Provenance` is a two-member enum with a matching `CHECK`. There is no `EVIDENCE` value to write, in Python or in SQL. |
| Proof over assertion | `expected_amount.py` cannot import the billing adapter — an `import-linter` contract fails CI if it ever does. |
| Safe by construction | `PublishPackage` carries `CHECK (deleted_count = 0)`. A destructive package has no representation in the database. |
| Agent proposes, human disposes | Approval binds to `artifact_version`. Regenerate, the version increments, the old approval stops matching, publish refuses. No invalidation step to forget. |
| Read-only insight plane | A separate Postgres role with no write, DDL or admin grants. Enforced at the database, not in application logic. |
| Artifacts are immutable | `app_rw` has no `UPDATE` grant on `artifact`. The owner does; the application does not. |
| Unevaluable gate fails closed | `GateStatus` has no `UNKNOWN` member — an unevaluable gate resolves to `FAILED`, because `UNKNOWN` reads as waveable to a reviewer under time pressure. |

The eight tests in [`backend/tests/negative/`](backend/tests/negative/) each attempt one violation
and assert refusal. The constitution states the rule directly: *a principle with no enforcing test
is treated as unimplemented.*

---

## Repository layout

```text
.specify/memory/constitution.md          # /speckit.constitution — seven principles, three non-negotiable
specs/001-billing-event-agent/
├── spec.md                              # /speckit.specify — 5 user stories, 57 FRs, 13 SCs
├── plan.md                              # /speckit.plan — constitution gate check, structure
├── research.md                          # Phase 0 — 11 decisions with rejected alternatives
├── data-model.md                        # Phase 1 — 13 entities, constraints spelled out
├── quickstart.md                        # Phase 1 — clean machine to running proof in 10 minutes
├── tasks.md                             # /speckit.tasks — 127 tasks by user story
├── contracts/openapi.yaml               # 19 endpoints, contract-first
├── contracts/killbill-adapter.md        # the adapter boundary and why it exists
└── checklists/requirements.md           # /speckit.checklist — unit tests for the English

backend/                                 # Python 3.11 + FastAPI  (R-01)
├── src/models/                          # 13 SQLAlchemy models — the constitution as constraints
├── src/services/                        # orchestrator · recommender · artifact · billing_adapter · insight
└── tests/negative/                      # eight constitutional negative controls
frontend/                                # React + TypeScript + Vite
infra/                                   # docker-compose, SQL roles/grants/indices, seeds
packages/contracts/openapi.yaml          # single source of truth for both sides' types
docs/spec-kit-runbook.md                 # the 11-step guide this repo was built from
docs/decision-log.md                     # every decision with its rejected alternative
```

---

## Status

| Phase | Tasks | State |
|---|---|---|
| Phase 1 — Setup | T001–T006 | ✅ Complete |
| Phase 2 — Foundational | T007–T037 | ✅ Complete |
| Phase 3 — US1 Request → recommendation | T038–T057 | ⬜ Not started |
| Phase 4 — US2 Review → artifact | T058–T070 | ⬜ Not started |
| Phase 5 — US3 Reconcile, gate, publish | T071–T088 | ⬜ Not started |
| Phase 6 — US4 Prove against a real invoice | T089–T106 | ⬜ Not started |
| Phase 7 — US5 Governed insights | T107–T117 | ⬜ Not started |
| Phase 8 — Polish | T118–T127 | ⬜ Not started |

**The negative-control tests currently skip or fail, and that is correct.** They were written in
Phase 2, before the capabilities they constrain exist. A test asserting that publish refuses without
an approval cannot pass until there is a publish endpoint to refuse. See
[`backend/tests/negative/README.md`](backend/tests/negative/README.md) for the expected progression.

---

## Getting started

```bash
git clone https://github.com/gokulseshiah1083/HowtoSpecKit.git
cd HowtoSpecKit
cp .env.example .env

docker compose -f infra/docker-compose.yml up -d
cd backend && uv sync --group dev
uv run python -m infra.seed.bootstrap        # migrations, grants, indices, seed corpus
```

Then verify the guarantees hold before writing a line of feature code:

```bash
uv run lint-imports          # Principles III and IV
uv run pytest tests/negative -v
```

The one check worth doing by hand, once:

```bash
docker compose exec postgres psql -U insight_ro -d billing_agent \
  -c "INSERT INTO query_audit (id) VALUES (gen_random_uuid());"
# Expected: ERROR: permission denied for table query_audit
```

If that command succeeds, stop. The read-only guarantee is not in place, and no amount of
application logic restores it.

---

## Continuing the build

Read [`docs/spec-kit-runbook.md`](docs/spec-kit-runbook.md), then work one user story at a time:

```text
/speckit.implement Implement Phase 3 (User Story 1) only. Stop at the US1 checkpoint.
```

Validate against that story's **Independent Test** in `spec.md`, commit, and only then move on. The
checkpoints are the mechanism that keeps each story independently demonstrable; running
`/speckit.implement` across all five at once discards them.

---

## Ten open questions

`specs/001-billing-event-agent/spec.md` carries ten `[NEEDS CLARIFICATION]` items (C-01 to C-10),
each with a named owner. Every one is shipped as *configuration* rather than a constant, so
implementation proceeds and the value lands later without a code change — but none of them is
correct until the domain owner answers.

Skipping `/speckit.clarify` is the most common way this method fails. Ten questions costing five
minutes each up front cost days in the sprint where the billing runtime is involved.

---

## License

Reference implementation for HCL Core Billing Platform POC work.
