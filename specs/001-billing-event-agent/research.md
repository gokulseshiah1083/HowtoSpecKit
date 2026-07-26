# Research: Billing Event Agent

**Phase**: 0 | **Branch**: `001-billing-event-agent` | **Date**: 2026-07-25

This document records the technical decisions behind [plan.md](./plan.md). Each entry states what was
chosen, what was rejected, and why. R-01 was the one decision reserved for the client's platform
team; it was closed on 2026-07-25 in favour of Option A.

---

## R-01 — Backend language and framework ✅ DECIDED

**Status**: **DECIDED — Option A, Python 3.11 + FastAPI.** Recorded 2026-07-25 by Gokul Seshiah
(HCL solution architect). Backend tasks are unblocked.

### Option A — Python 3.11 + FastAPI

**For**

- The retrieval and scoring layer is the most uncertain part of the build. Python's ecosystem for
  embeddings, vector search and structured LLM output is materially more mature, and `pgvector`
  integration through SQLAlchemy is a solved problem.
- Pydantic v2 gives runtime validation of the structured requirement for free, which is exactly where
  provenance tagging (Principle II) needs to be enforced. A field carrying an invalid provenance
  becomes a validation error rather than a code review finding.
- FastAPI generates the OpenAPI document from the route signatures, so contract drift between server
  and specification is structurally difficult.
- Fastest path to a working proof harness, which is the demo's centrepiece.

**Against**

- Introduces a second language into a client estate that is likely Java-centric. If the POC converts
  to production, either the team learns Python or the service is rewritten.
- The team maintaining Kill Bill itself is a Java team. Debugging an integration issue across a
  language boundary is slower.

### Option B — Java 21 + Spring Boot 3

**For**

- Kill Bill is itself a Java application. The official client library is Java, catalog model classes
  can be reused directly rather than re-derived, and XSD validation uses the same JAXB path the
  engine uses — which meaningfully reduces the risk of a dialect mismatch (see risk register).
- Almost certainly matches the client's enterprise standard, their CI, their observability stack and
  their security review process. A POC that already fits the target runtime converts more easily.
- One language across the whole estate; the engineers who would own this in production can read it
  from day one.

**Against**

- The retrieval, embedding and structured-output layer is more work. Options exist (LangChain4j,
  Spring AI) but are younger and thinner than the Python equivalents.
- Longer feedback loop during the sprint where scoring is being tuned, which is precisely where fast
  iteration matters most.

### Recommendation

**Option A for the POC, with the adapter boundary drawn so that Option B remains a viable production
rewrite.** The POC's purpose is to prove that the governance chain works end to end, and Option A
reaches that proof faster. `services/billing_adapter/` is deliberately the only module that speaks
Kill Bill, so a later port to Java replaces one directory rather than the whole service.

**If the client's platform team states that a non-Java service will not be accepted into their
estate even for a POC, take Option B and add one week to Sprint 1** for the retrieval and scoring
layer. Do not attempt to hedge by building both.

**Decision recorded**: **Option A — Python 3.11 + FastAPI**, taken 2026-07-25.

The adapter boundary in `services/billing_adapter/` is a hard requirement of this decision, not a
stylistic preference. It is what keeps Option B available as a production rewrite that replaces one
directory rather than the whole service. If that boundary erodes, the decision becomes irreversible
without anyone having chosen to make it irreversible.

---

## R-02 — Enforcing the deterministic boundary (Principle IV)

**Decision**: Use `import-linter` in CI with an explicit forbidden-import contract.

```toml
[[tool.importlinter.contracts]]
name = "Artifact and billing layers must not import an LLM client"
type = "forbidden"
source_modules = [
  "src.services.artifact",
  "src.services.billing_adapter",
  "src.services.insight.allowlist",
]
forbidden_modules = ["anthropic", "openai", "src.services.recommender.inference"]

[[tool.importlinter.contracts]]
name = "Expected amount must not reach the engine"
type = "forbidden"
source_modules = ["src.services.artifact.expected_amount"]
forbidden_modules = ["src.services.billing_adapter"]
```

**Rejected — code review discipline alone**: Principle III and IV are the two claims the client will
test hardest. "We review for it" is not an answer that survives an audit; a CI contract is. The
second contract in particular is what makes the proof meaningful — without it, a well-meaning
refactor that shares a rounding helper between the expected amount and the engine response would
silently void the entire proof and nobody would notice.

**Rejected — separate repositories per service**: achieves the same isolation but at a cost in
contract churn that a 4-sprint POC cannot absorb.

---

## R-03 — Catalog artifact generation strategy

**Decision**: Deterministic templating (Jinja2) over versioned catalog templates in
`packages/catalog-templates/`, followed by XSD validation with `lxml` against the target catalog
schema. The model never emits catalog XML.

**Rejected — LLM generates the catalog XML directly**: superficially attractive and demos well
until it doesn't. Catalog XML is a schema-constrained artifact where a plausible-but-wrong element
is worse than a failure, because it validates and then misprices. Templating plus XSD gives a binary
outcome. This is the practical expression of Principle IV.

**Rejected — programmatic XML construction without templates**: workable, but templates double as
the recommendation corpus. The same versioned template that scores against a request is the one that
renders it, which keeps the fit score honest — the score describes the thing that will actually be
generated.

---

## R-04 — Evidence retrieval

**Decision**: PostgreSQL 16 with `pgvector`, HNSW index, hybrid retrieval combining vector similarity
with structured filters on customer, region, product and charge model.

**Rejected — pure vector search**: billing configurations are highly structured. A vector-only
search happily returns a semantically similar configuration for the wrong region, which is exactly
the failure mode that Principle II exists to prevent. Structured pre-filtering makes the retrieved
set defensible.

**Rejected — dedicated vector database**: a second datastore for ~150 seeded records is
infrastructure the POC does not need, and it fragments the evidence bundle across two systems, which
works against Principle VI.

---

## R-05 — Fit scoring model

**Decision**: Additive, capped, deterministic. A base score derived from the template source type,
plus named boosts for product match, charge-model match, required-field completeness and absence of
conflicts, capped at a maximum.

**Rejected — model-assigned relevance score**: unexplainable and unstable. The reviewer's first
question about any score is "why", and a number produced by a model can only be answered with a
narrative. An additive score answers with arithmetic, which is what FR-013 requires.

**Rejected — learned ranking**: there is no labelled training data at POC scale, and a learned
ranker would be indistinguishable from a random one for the first several hundred sessions.

**Note**: the acceptable fit floor (below which nothing is recommended) is **blocked on C-01**.
Implement the threshold as configuration, not a constant.

---

## R-06 — Proof harness isolation

**Decision**: `expected_amount.py` computes from the `DraftConfiguration` alone. It receives no
engine response, no invoice object and no billing adapter reference. The comparison happens in a
third module that receives two numbers.

**Rejected — compute expected amount from the generated artifact**: closer to the engine's input, and
therefore a weaker proof. Computing from the reviewed configuration proves the whole chain including
generation; computing from the artifact proves only the engine.

**Rejected — shared rounding utility**: the temptation will be strong, because both sides need to
round to currency precision. Sharing it means a rounding bug cancels out and the proof passes when it
should fail. Each side implements its own; the boundary test asserts they agree at the boundary,
which is the correct place to detect a divergence.

---

## R-07 — Insight plane containment

**Decision**: A separate PostgreSQL role `insight_ro` with `SELECT` granted only on curated views —
no table grants, no DDL, no `pg_read_server_files`. The `QueryAudit` row is written by a *different*
connection with write access, inside the request handler, **before** the result set is serialised.

**Rejected — application-level read-only enforcement**: one missed code path and the guarantee is
gone. Database-level enforcement means that even a fully compromised prompt cannot write, because the
credential has nothing to write with. This is the difference between a control and an intention.

**Rejected — writing the audit after returning results**: an answer that reaches a user without an
audit row is unfalsifiable afterwards. Writing first means a crash produces an audit with no answer,
which is the safe direction to fail.

---

## R-08 — Structured output from the inference step

**Decision**: Constrained structured output into a Pydantic model, with per-field confidence, and an
explicit `UNRESOLVED` state. No free-text parsing anywhere downstream.

**Rejected — parse a natural-language response**: brittle, and it makes FR-004 (mark unresolved
rather than guess) unenforceable, because a parser cannot distinguish "the model was confident" from
"the model produced something plausible".

**Note**: the eval set of 50 representative requests with expected structured outputs runs in CI and
blocks merge on extraction-accuracy regression. Build it in Sprint 1, not later — it is the only
thing standing between prompt tuning and silent quality decay.

---

## R-09 — Frontend state and generated types

**Decision**: React 18 + Vite + TanStack Query. API types generated from `openapi.yaml` via
`openapi-typescript`, checked into `packages/contracts/` and regenerated in CI with a drift check.

**Rejected — hand-written API types**: they drift within days, and the drift shows up as a runtime
error in a demo. A CI drift check makes the contract the single source of truth in practice, not just
in principle.

**Rejected — heavier state management (Redux/Zustand)**: the application is almost entirely
server-state. TanStack Query covers it, and adding a client-state library would be complexity the
Constitution's governance section requires us to justify — and we cannot.

---

## R-10 — Test strategy layering

**Decision**: Five layers with distinct purposes.

| Layer | Purpose | Volume | Runs |
|---|---|---|---|
| Unit | Scoring terms, override merge, template rendering, gate predicates, expected-amount calculation | ~250 | Every commit |
| Negative control | One per NON-NEGOTIABLE principle; attempts a violation and asserts refusal | 7+ | Every commit |
| Contract | OpenAPI conformance via schemathesis | All endpoints | Every commit |
| Functional (BILL-nnn) | Catalog lifecycle, account/subscription setup, usage calculation, invoice and proof matching, guardrails | ~22 | Every artifact, pre-publish |
| Static regression (REG-ST-nnn) | Catalog policy alignment, schema compliance, product category matching, multi-currency mapping, price decimal precision, tiered thresholds, billing-mode validation | ~129 | Every artifact generation |
| End-to-end | Golden demo path plus variants | 1 + 3 | Nightly and pre-demo |

**Rationale for the negative-control layer as a first-class citizen**: the constitution's
non-negotiable principles are all statements about what the system *refuses* to do. Ordinary tests
prove capability; only a negative control proves refusal. A principle without one is unimplemented,
which is why the Quality Gates table says exactly that.

---

## R-11 — Local environment

**Decision**: Docker Compose bringing up PostgreSQL 16 with pgvector, MinIO, Kill Bill with its own
database, and the application services. Seed scripts populate the catalog, the historical corpus and
the template corpus.

**Rejected — shared development sandbox only**: makes the inner loop dependent on network and on
other developers' state, and it makes the "sandbox access delayed" risk fatal rather than
inconvenient. A containerised Kill Bill is the mitigation named in the risk register; it needs to
exist from day one, not be built in a panic in week five.

---

## Open Items Summary

> R-01 is closed. The remaining items are client-side clarifications.

| ID | Item | Blocks | Owner | Due |
|---|---|---|---|---|
| C-01 | Acceptable fit-score floor | R-05 threshold config | Billing SME | Sprint 0 |
| C-02 | Currency rounding rule | R-06 boundary test | Finance | Sprint 0 |
| C-06 | Insight field allow-list | R-07 allow-list content | Data governance | Sprint 0 |
| C-07 | Kill Bill and catalog schema version | R-03 XSD target | Client platform | Sprint 0 |
