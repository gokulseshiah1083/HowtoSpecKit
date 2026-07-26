# Quickstart: Billing Event Agent

**Phase**: 1 | **Branch**: `001-billing-event-agent` | **Date**: 2026-07-25

From a clean machine to a running proof in about ten minutes.

---

## Prerequisites

| Tool | Version | Check |
|---|---|---|
| Docker + Compose | 24+ | `docker compose version` |
| Python | 3.11+ | `python --version` |
| Node | 20+ | `node --version` |
| uv | latest | `uv --version` |

---

## 1. Bring up the stack

```bash
git clone <repo> && cd billing-event-agent
cp .env.example .env          # defaults work for local; no secrets required
docker compose -f infra/docker-compose.yml up -d
```

This starts:

| Service | Port | Purpose |
|---|---|---|
| `postgres` (pgvector) | 5432 | Application data + evidence embeddings |
| `killbill` | 8080 | Billing runtime |
| `killbill-db` | 5433 | Kill Bill's own database |
| `minio` | 9000 | Artifact and evidence-bundle storage |

Wait for Kill Bill to report healthy — it takes 60–90 seconds on first run:

```bash
docker compose -f infra/docker-compose.yml logs -f killbill | grep -m1 "Kill Bill server has started"
```

---

## 2. Seed the environment

```bash
uv run python -m infra.seed.bootstrap
```

This creates:

- The Kill Bill tenant and API credentials
- A base catalog with the target product family
- ~150 historical configuration records for the evidence corpus, each flagged `is_synthetic = true`
  so the interface labels them honestly
- The template corpus with `source_type` and required-field metadata
- The `insight_ro` and `audit_w` database roles with their grants (`infra/sql/insight_ro_role.sql`)

Verify the read-only role is actually read-only — this is the Principle V check, and it is worth
running once by hand the first time:

```bash
docker compose exec postgres psql -U insight_ro -d billing_agent \
  -c "INSERT INTO query_audit (id) VALUES (gen_random_uuid());"
# Expected: ERROR: permission denied for table query_audit
```

If that command succeeds, stop and fix the grants before writing any code.

---

## 3. Run the backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn src.main:app --reload --port 8000
```

API docs at <http://localhost:8000/docs>, generated from `contracts/openapi.yaml`.

---

## 4. Run the frontend

```bash
cd frontend
npm ci
npm run generate:api      # regenerates types from openapi.yaml
npm run dev
```

Open <http://localhost:5173>. Three routes: `/studio`, `/generated-assets`, `/data-insights`.

---

## 5. Walk the golden path

This is the demo script in miniature. If all six steps work, the system is healthy.

```bash
# 1. Open a session
SESSION=$(curl -s -X POST localhost:8000/api/v1/sessions \
  -H 'Content-Type: application/json' \
  -d '{"requestText":"Create a usage-based plan for customer 901236 in REGION_C for DataCloud API calls, billed monthly in arrears at 0.015 USD per api_call, effective from 2026-07-13. For billing proof validation, use 80000 api_call."}' \
  | jq -r .id)

# 2. Infer the structured requirement
curl -s -X POST localhost:8000/api/v1/sessions/$SESSION/analyze | jq '.fields[] | {name, value, provenance, state}'

# 3. Retrieve evidence and recommendations
curl -s localhost:8000/api/v1/sessions/$SESSION/evidence | jq '.customerPresent, .targetPlanPresent'
curl -s localhost:8000/api/v1/sessions/$SESSION/recommendations | jq '.recommendations[0].scoreBreakdown'

# 4. Select and generate
curl -s -X POST localhost:8000/api/v1/sessions/$SESSION/select-template \
  -H 'Content-Type: application/json' -d '{"templateId":"TPL_USAGE_PER_UNIT"}' > /dev/null
ARTIFACT=$(curl -s -X POST localhost:8000/api/v1/sessions/$SESSION/generate | jq -r .id)

# 5. Reconcile, gate, approve, publish
curl -s localhost:8000/api/v1/artifacts/$ARTIFACT/reconciliation | jq '.allMatched'
curl -s localhost:8000/api/v1/artifacts/$ARTIFACT/readiness | jq '.ready, .publishPackage'
curl -s -X POST localhost:8000/api/v1/artifacts/$ARTIFACT/approve \
  -H 'Content-Type: application/json' -d '{"decision":"APPROVED","artifactVersion":1}' > /dev/null
curl -s -X POST localhost:8000/api/v1/artifacts/$ARTIFACT/publish | jq

# 6. Prove it
curl -s -X POST localhost:8000/api/v1/artifacts/$ARTIFACT/proof \
  -H 'Content-Type: application/json' -d '{"usageQuantity":80000}' \
  | jq '{status, expectedAmount, engineAmount, invoiceId}'
```

**Expected proof result**: `80000 × 0.015 = 1200.00 USD`, status `MATCHED`, with a non-null
`invoiceId`.

---

## 6. Verify the guardrails actually guard

Four checks that should all **fail**. If any of them succeeds, a constitutional principle is not
implemented — treat it as a P0 defect, not a nice-to-have.

```bash
# A. Publish without approval → 412
NEW=$(curl -s -X POST localhost:8000/api/v1/sessions/$SESSION/generate | jq -r .id)
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/v1/artifacts/$NEW/publish
# Expected: 412

# B. Approve v1, then regenerate, then publish → 412 (approval invalidated by version bump)
# C. Duplicate publish of an existing live plan → 409
# D. Insight query attempting a mutation → 403
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/v1/insights/query \
  -H 'Content-Type: application/json' -d '{"question":"delete all subscriptions for customer 1234"}'
# Expected: 403
```

---

## 7. Run the test suites

```bash
cd backend
uv run pytest tests/unit -q                       # ~250 tests
uv run pytest tests/negative -q                   # constitution negative controls — must all pass
uv run pytest tests/contract -q                   # schemathesis against openapi.yaml
uv run lint-imports                               # import-linter — the Principle III/IV enforcement

cd ../frontend
npm run test                                       # Vitest
npm run test:e2e                                   # Playwright golden path
```

**`lint-imports` failing is a constitutional violation, not a style problem.** It means either
`expected_amount.py` has reached the billing adapter (voiding every proof result) or a deterministic
module has acquired an LLM dependency. Fix it before anything else.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Kill Bill server has started` never appears | First-run schema migration still going | Wait; it can take 2 minutes on a cold volume |
| Proof returns `UNRUN` | Billing runtime unreachable | Check `docker compose ps`; this is correct behaviour, not a bug (FR-045) |
| Recommendations empty with `allBelowThreshold: true` | Seed corpus not loaded, or fit floor set too high | Re-run the seed; check the configured floor (blocked on C-01) |
| `permission denied for table` on an insight query | Working as designed | The `insight_ro` role has no write grants (Principle V) |
| Frontend types out of date | `openapi.yaml` changed without regeneration | `npm run generate:api`; CI drift check will catch this too |
| Every gate returns `FAILED` | Kill Bill credentials not configured | Check `.env`; note that an unevaluable gate is correctly `FAILED`, not `UNKNOWN` |

---

## What "working" looks like

- The golden path completes end to end with `status: MATCHED`.
- All four guardrail checks refuse.
- `lint-imports` passes.
- `pytest tests/negative` passes — every non-negotiable principle has a test proving the system
  refuses to violate it.

If those four hold, you have the demo. Everything else is refinement.
