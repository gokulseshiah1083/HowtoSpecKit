# Decision Log

Every architectural choice with its alternative and the reason for rejection. Per the constitution's
governance section: *undocumented decisions are treated as accidents and may be reversed without
discussion.*

| ID | Date | Decision | Alternative rejected | Owner | Status |
|---|---|---|---|---|---|
| R-01 | 2026-07-25 | Python 3.11 + FastAPI for the backend | Java 21 + Spring Boot 3 — better Kill Bill affinity, but a materially slower retrieval/scoring layer and +1 week to Sprint 1 | Gokul Seshiah | ✅ Closed |
| R-02 | 2026-07-25 | `import-linter` contracts in CI enforce Principles III and IV | Code-review discipline — does not survive an audit and cannot catch a shared rounding helper | Gokul Seshiah | ✅ Closed |
| R-03 | 2026-07-25 | Jinja2 templating + XSD validation for catalog generation | LLM emits catalog XML directly — a plausible-but-wrong element validates and then misprices | Gokul Seshiah | ✅ Closed |
| R-04 | 2026-07-25 | Postgres + pgvector, hybrid retrieval with structured pre-filter | Pure vector search — returns the right shape for the wrong region; dedicated vector DB — fragments the evidence bundle | Gokul Seshiah | ✅ Closed |
| R-05 | 2026-07-25 | Additive, capped, deterministic fit scoring | Model-assigned relevance — unexplainable; learned ranking — no labelled data at POC scale | Gokul Seshiah | ✅ Closed |
| R-06 | 2026-07-25 | Expected amount computed from `DraftConfiguration` with no engine access, and its own rounding | Compute from the generated artifact — weaker proof; share a rounding utility — a bug cancels out and the proof passes when it should fail | Gokul Seshiah | ✅ Closed |
| R-07 | 2026-07-25 | Database-level read-only enforcement via `insight_ro`; audit written before serialisation | Application-level enforcement — one missed code path and the guarantee is gone | Gokul Seshiah | ✅ Closed |
| R-08 | 2026-07-25 | Constrained structured output with explicit `UNRESOLVED`; 50-request eval set in CI | Parse a natural-language response — makes FR-004 unenforceable | Gokul Seshiah | ✅ Closed |
| R-09 | 2026-07-25 | React + TanStack Query; API types generated from OpenAPI with a CI drift check | Hand-written types — drift within days; heavier state library — unjustifiable complexity | Gokul Seshiah | ✅ Closed |
| R-10 | 2026-07-25 | Six test layers, with negative controls as a first-class layer | Conventional pyramid only — proves capability but never proves refusal | Gokul Seshiah | ✅ Closed |
| R-11 | 2026-07-25 | Docker Compose with pinned image tags for the whole stack | Shared sandbox only — makes the "sandbox delayed" risk fatal rather than inconvenient | Gokul Seshiah | ✅ Closed |

---

## Open — client decisions

These block specific tasks. Each is configuration, not a constant, so implementation can proceed and
the value can be set later without a code change.

| ID | Question | Blocks | Owner | Due |
|---|---|---|---|---|
| C-01 | Acceptable fit-score floor | T052 — `FIT_SCORE_FLOOR` in `.env` | Billing SME | Sprint 0 |
| C-02 | Currency rounding rule (half-up vs banker's) | T091 — `CURRENCY_ROUNDING` in `.env` | Finance | Sprint 0 |
| C-03 | Request types beyond per-unit and tiered | Scope of `packages/catalog-templates/` | Product owner | Sprint 0 |
| C-04 | Reviewer and approver: distinct roles or one person? | T082 role gate | Client governance | Sprint 0 |
| C-05 | Retention period for evidence bundles and query audits | T118 | Compliance | Sprint 0 |
| C-06 | Insight field allow-list contents | T111 | Data governance | Sprint 0 |
| C-07 | Kill Bill and catalog schema version | T066 XSD target; compose image tag | Client platform | Sprint 0 |
| C-08 | Historical corpus: real, anonymised or synthetic | T027 | Client platform | Sprint 0 |
| C-09 | Current elapsed time for one representative change | SC-009 baseline | Billing ops | Sprint 0 |
| C-10 | Concurrent modification: block, merge or fork | T023 | Client governance | Sprint 0 |

---

## How to add an entry

Append a row. State the alternative you rejected and why — an entry without a rejected alternative is
a note, not a decision. If you later reverse a decision, add a new row rather than editing the old
one; the history of what we believed and when is the point.
