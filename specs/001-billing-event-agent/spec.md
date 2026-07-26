# Feature Specification: Billing Event Agent

**Feature Branch**: `001-billing-event-agent`

**Created**: 2026-07-25

**Status**: Draft

**Input**: User description: "Build a Billing Event Agent for a Kill Bill based core billing platform. A business analyst writes a billing request in plain English — customer, region, product, rate, cadence, effective date and a usage volume to prove it against. The system infers a structured requirement from it, retrieves comparable historical configurations and catalog schema evidence, recommends ranked configuration templates with a transparent fit score, and lets a billing configuration reviewer apply overrides. It then generates a review-ready catalog artifact, reconciles the source request against the generated artifact and the billing payload field by field, evaluates a publish-readiness checklist, and — only after an explicit human approval — publishes the configuration. It then proves the configuration by creating a subscription, recording usage, running a dry-run invoice and comparing the engine amount to an independently computed expected amount, and runs functional and regression test packs against the published artifact. Separately, a finance analyst can ask natural-language questions of live billing data on a governed read-only surface with a query audit attached to every answer."

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Turn a plain-English billing request into an evidenced recommendation (Priority: P1)

A business analyst opens the Billing Event Studio and types the commercial intent as a sentence:
which customer, which region, which product, the rate, the cadence, when it takes effect, and the
usage volume it should be proven against. The system extracts a structured requirement from that
sentence, shows it back as labelled fields the analyst can verify, retrieves comparable historical
configurations and the relevant catalog schema obligations, and presents ranked candidate templates
with a fit score that can be broken down into its contributing terms.

**Why this priority**: This is the smallest slice that delivers standalone value. Even if nothing
downstream existed, a reviewer who receives a structured requirement plus ranked evidence is already
better off than one who receives a paragraph of prose. It is also the slice that proves the riskiest
assumption — that intent can be extracted reliably enough to be worth reviewing.

**Independent Test**: Submit a natural-language billing request and verify that the system returns a
structured requirement with every field attributed to the request, at least one ranked template with
a decomposable fit score, and evidence drawn from all four evidence surfaces — without any downstream
generation, publishing or proving capability being present.

**Acceptance Scenarios**:

1. **Given** a well-formed request naming customer, region, product, rate, cadence, effective date
   and proof volume, **When** the analyst runs Analyze Request, **Then** the system displays a
   structured requirement containing customer, region, product, request type, billing mode, billing
   period, usage unit, charge model and currency, each tagged with provenance `REQUEST`.
2. **Given** an inferred requirement, **When** evidence retrieval completes, **Then** the system
   displays four evidence surfaces — current billing runtime context, historical comparison
   evidence, catalog and billing schema evidence, and implementation context — and every historical
   record carries a visible comparison-only marker.
3. **Given** retrieved evidence, **When** recommendations are produced, **Then** at least one
   template is returned with a fit score, a matched-fields list, and an expandable decomposition
   showing each contributing term and its individual contribution.
4. **Given** a requested value that differs from the closest historical evidence, **When**
   recommendations are displayed, **Then** the difference appears as a review-required delta and the
   proposed configuration still carries the requested value, not the historical one.
5. **Given** a request that omits a required field, **When** the analyst runs Analyze Request,
   **Then** the system marks that field as unresolved and does not substitute a value from evidence.

---

### User Story 2 — Review, override and generate a review-ready artifact (Priority: P1)

A billing configuration reviewer reads the recommendation and its review-required deltas, then
adjusts what needs adjusting: the unit rate, the currency, the effective date, the billing period,
the charge model, the billing mode, the usage unit, and whether the configuration is reusable for the
region. They can leave a review note. The system regenerates the proposed configuration from their
overrides and shows the exact catalog artifact they are about to approve, alongside a validation plan
and the test cases that will be run against it.

**Why this priority**: Also P1, because without it the recommendation is advice nobody can act on.
Together US1 and US2 form the minimum viable product: intent in, reviewed artifact out. This story
is where the constitution's second principle becomes visible — the reviewer, not the evidence, is
the source of any value that differs from the request.

**Independent Test**: Starting from a recommendation, change the unit rate in the review form,
regenerate, and verify the catalog artifact reflects the new rate, the changed field is attributed to
`OVERRIDE` with the reviewer's identity, and the original requested value remains visible for
comparison.

**Acceptance Scenarios**:

1. **Given** a selected template, **When** the reviewer opens Configuration Review, **Then** every
   field is pre-filled from the request and each is individually editable.
2. **Given** the reviewer changes the unit rate, **When** they regenerate, **Then** the generated
   catalog artifact contains the new rate, the field's provenance changes to `OVERRIDE`, and the
   change is attributed to the reviewer.
3. **Given** any set of overrides, **When** the reviewer requests a preview, **Then** the system
   displays the raw catalog artifact fragment that would be published, not a summary of it.
4. **Given** a reviewer wants to discard their changes, **When** they reset to requested values,
   **Then** every field returns to its `REQUEST` provenance value and no override attribution
   remains.
5. **Given** a generated artifact, **When** the reviewer inspects it, **Then** a validation plan and
   the test cases that will run against it are visible before any publish action is offered.
6. **Given** an artifact has been generated, **When** the reviewer changes a field and regenerates,
   **Then** a new artifact identifier is created and the previous artifact remains retrievable
   unchanged.

---

### User Story 3 — Reconcile, gate and publish with explicit approval (Priority: P2)

Before anything is published, the reviewer sees a field-by-field comparison of the source request
against the generated artifact against the billing payload, a summary of what the publish would do
to the existing catalog, and a checklist of readiness gates. Only when every gate is green can the
reviewer record an approval, and only after that approval can the publish proceed.

**Why this priority**: P2 because US1 and US2 already deliver a demonstrable outcome, but this is the
story that makes the system trustworthy enough to run against a real billing runtime. It is the
story a client's risk function will interrogate hardest.

**Independent Test**: Take a generated artifact, verify every reconciliation row returns a match,
verify all gates report green, record an approval, publish, and confirm the configuration is
retrievable from the billing runtime. Then take a deliberately non-compliant artifact and confirm
publish is refused.

**Acceptance Scenarios**:

1. **Given** a generated artifact, **When** the reviewer opens reconciliation, **Then** every
   commercial-identity, catalog-identity, pricing and proof field is shown across three columns —
   source request, generated artifact, billing payload — each with a match status.
2. **Given** any reconciliation row reports a mismatch, **When** the reviewer attempts to publish,
   **Then** publish is refused and the mismatched field is named in the refusal.
3. **Given** an artifact, **When** readiness gates are evaluated, **Then** the system reports a
   status for schema validity, absence of destructive deletion, credential configuration, absence of
   scope leakage, customer-to-account mapping, package preparation, duplicate publish check and
   reviewer approval.
4. **Given** any gate reports a failure or cannot be evaluated, **When** the reviewer attempts to
   publish, **Then** publish is refused. An unevaluable gate is treated as a failure, never as a
   pass.
5. **Given** all gates are green but no approval has been recorded, **When** publish is attempted,
   **Then** publish is refused.
6. **Given** an approval recorded against artifact version A, **When** publish is attempted for
   artifact version B, **Then** publish is refused.
7. **Given** a publish package, **When** it is prepared, **Then** its impact is displayed as counts
   of added, updated, deleted and retained catalog entries before approval is sought, and the deleted
   count is always zero.
8. **Given** the target plan already exists and is active, **When** publish is attempted, **Then**
   the operation is refused or classified as an existing-target retention, and no second version of
   the live plan is created.
9. **Given** a successful publish, **When** the catalog is queried, **Then** the target plan is
   visible in the active catalog and the approval event, approver identity and timestamp are
   retrievable.

---

### User Story 4 — Prove the configuration against a real invoice (Priority: P2)

Once published, the system creates a subscription on the target plan, records the agreed proof usage
quantity, runs a dry-run invoice, and compares the engine's amount against an amount computed
independently from the reviewed configuration. It then runs the functional scenario pack and the
static regression suite against the published artifact, with per-test rerun and explanation.

**Why this priority**: P2 alongside US3, and the single most differentiating capability in the
product. Anyone can generate catalog XML; very few can show an engine-produced invoice matching an
independently computed expectation. Without it the system is a drafting tool.

**Independent Test**: Against a published configuration, run the proof harness with a known usage
quantity and verify the persisted result shows the expected amount, the engine amount, a match
status, and the subscription and invoice identifiers. Then deliberately publish a configuration with
a wrong rate and verify the proof reports a mismatch with an explanation rather than passing.

**Acceptance Scenarios**:

1. **Given** a published configuration and a proof usage quantity, **When** the proof harness runs,
   **Then** the system creates a subscription, records usage, generates a dry-run invoice, and
   persists the comparison with subscription identifier, invoice identifier, invoice number and
   invoice date.
2. **Given** a proof run, **When** the expected amount is computed, **Then** it is produced by a code
   path that has no access to the engine result.
3. **Given** the engine amount differs from the expected amount, **When** the proof completes,
   **Then** the result is reported as a mismatch with an explanation, and it is not retried,
   suppressed, or recomputed until it agrees.
4. **Given** a persisted proof result, **When** the reviewer views it, **Then** the persisted values
   are displayed, and a refresh action — if taken — visibly rewrites the persisted result rather than
   silently displaying a different one.
5. **Given** a published artifact, **When** the functional scenario pack runs, **Then** each scenario
   reports a status with its stage, purpose, source value, target value and origin, and any scenario
   requiring an explicit proof run is identified as such.
6. **Given** a published artifact, **When** the static regression suite runs, **Then** results are
   grouped by case group and each check reports its expected and actual outcome.
7. **Given** any completed test, **When** the reviewer requests it, **Then** the test can be rerun
   individually and its result explained without rerunning the whole pack.
8. **Given** a completed session, **When** the reviewer requests the artifacts, **Then** the catalog
   artifact and configuration payload are downloadable, and prior publish attempts are visible in
   diagnostics.

---

### User Story 5 — Ask billing questions on a governed read-only surface (Priority: P3)

A finance or revenue analyst asks a question about live billing data in plain English — a customer's
subscriptions, an invoice, recorded usage, an active plan, proof evidence — and receives an answer
summary with a result grid, drawn only from curated read-only datasets, with a query audit attached.

**Why this priority**: P3 because the four preceding stories deliver the core value proposition
without it. It is nonetheless the story that widens the audience for the product from a handful of
billing configurers to the whole finance function, and it is cheap to build once the data layer
exists.

**Independent Test**: Ask for a known customer's subscriptions in natural language, verify the
returned grid matches the underlying data, verify a query audit row exists for the question, and
verify that a question phrased as an instruction to change data returns a refusal rather than a
mutation.

**Acceptance Scenarios**:

1. **Given** a natural-language question about a customer's subscriptions, **When** it is submitted,
   **Then** the system returns an answer summary and a result grid drawn from curated read-only
   billing datasets.
2. **Given** any insight query, **When** results are returned, **Then** a query audit record exists
   containing the actor, the original question, the resolved query, the datasets touched, the row
   count and a timestamp — and that record was written before the results were returned.
3. **Given** a question that would require writing, deleting or altering data, **When** it is
   submitted, **Then** the system refuses and no write is attempted.
4. **Given** a question referencing a field outside the allow-list, **When** it is submitted, **Then**
   the query is rejected before execution.
5. **Given** the insight surface is active, **When** its database credential is inspected, **Then**
   it holds no write, DDL or administrative grants.

---

### Edge Cases

- **Ambiguous customer reference**: the request names a customer that resolves to more than one
  billing account. The system must refuse to proceed rather than pick one.
- **Unresolvable customer**: the request names a customer absent from the billing runtime. Evidence
  retrieval must report the absence explicitly rather than returning an empty result that reads as
  "nothing to worry about".
- **Conflicting request**: the request states a charge model incompatible with the stated usage unit.
  The conflict must surface as an unresolved requirement, not be resolved by preference order.
- **No template above threshold**: no candidate template scores above the acceptable fit floor. The
  system must say so rather than presenting the least-bad option as a recommendation.
- **Evidence contradicts itself**: two historical records for the same customer and product disagree
  on rate. Both must be shown; neither may be selected automatically.
- **Model unavailable**: the inference or retrieval model times out. The session must fail gracefully
  at the analyze step, and no downstream stage may proceed on partial extraction.
- **Billing runtime unreachable during proof**: the proof must report as unrun, never as passed, and
  the publish must remain valid but unproven with that state clearly displayed.
- **Concurrent reviewers**: two reviewers open the same session and both apply overrides. The second
  write must be detected and surfaced, not silently applied last-write-wins.
- **Approval then artifact change**: a reviewer approves, then changes a field and regenerates. The
  prior approval must be invalidated automatically.
- **Zero usage proof**: proof quantity is zero. The expected amount must be computed and compared
  rather than the proof being skipped as trivial.
- **Rounding boundary**: unit rate and quantity produce an amount at a currency rounding boundary.
  Expected and engine amounts must agree on the rounding rule, and the rule must be stated.
- **Insight query returning no rows**: an empty result must be distinguishable from a failed query,
  and both must still write an audit record.

---

## Requirements *(mandatory)*

### Functional Requirements

**Request capture and inference**

- **FR-001**: System MUST accept a free-text billing request and open a session against it.
- **FR-002**: System MUST extract a structured requirement containing customer, region, product,
  request type, billing mode, billing period, usage unit, charge model, currency, unit rate,
  effective date and proof quantity.
- **FR-003**: System MUST tag every extracted field with a provenance value of `REQUEST` or
  `OVERRIDE`, and MUST reject any field carrying neither.
- **FR-004**: System MUST mark fields it cannot resolve as unresolved rather than supplying a value
  from any other source.
- **FR-005**: System MUST display the structured requirement to the user before any downstream stage
  is offered.

**Evidence retrieval**

- **FR-006**: System MUST retrieve and present four evidence surfaces: current billing runtime
  context, historical comparison evidence, catalog and billing schema evidence, and implementation
  context.
- **FR-007**: System MUST render every historical record with an explicit comparison-only marker.
- **FR-008**: System MUST report a configuration-fit measure for the closest historical match.
- **FR-009**: System MUST NOT permit any evidence value to populate a field of the proposed
  configuration.
- **FR-010**: System MUST report explicitly when a customer or target plan is absent from the billing
  runtime, rather than returning an empty result.

**Recommendation and scoring**

- **FR-011**: System MUST return candidate templates ranked by a fit score.
- **FR-012**: System MUST compute fit scores deterministically, without a model call in the scoring
  path.
- **FR-013**: System MUST expose, on request, the decomposition of any fit score into its named
  contributing terms and each term's individual contribution.
- **FR-014**: System MUST list, for each candidate, the fields that matched and the deltas that
  require review.
- **FR-015**: System MUST raise a review-required delta wherever a requested value differs from the
  closest historical evidence, and MUST NOT reconcile the difference automatically.
- **FR-016**: System MUST state when no candidate reaches the acceptable fit threshold rather than
  presenting the highest-scoring candidate as a recommendation.

**Review and generation**

- **FR-017**: Users MUST be able to override unit rate, currency, effective date, billing period,
  charge model, billing mode, usage unit and regional reuse, and to attach a review note.
- **FR-018**: System MUST attribute every override to the reviewer who made it, with a timestamp.
- **FR-019**: Users MUST be able to reset all fields to their requested values, clearing override
  attribution.
- **FR-020**: System MUST generate a catalog artifact and a configuration payload from the reviewed
  configuration.
- **FR-021**: System MUST validate every generated catalog artifact against the target catalog schema
  before offering it for review.
- **FR-022**: System MUST display the raw generated artifact fragment, not a summary of it.
- **FR-023**: System MUST treat artifacts as immutable — regeneration creates a new artifact
  identifier and leaves the previous artifact retrievable and unchanged.
- **FR-024**: System MUST produce a validation plan and test case list alongside each generated
  artifact.

**Reconciliation, gating and publishing**

- **FR-025**: System MUST reconcile source request, generated artifact and billing payload field by
  field, reporting a match status per field.
- **FR-026**: System MUST evaluate publish-readiness gates covering schema validity, absence of
  destructive deletion, credential configuration, absence of scope leakage, customer-to-account
  mapping, publish package preparation, duplicate publish check and reviewer approval.
- **FR-027**: System MUST treat a gate that cannot be evaluated as failed.
- **FR-028**: System MUST refuse publish unless every applicable gate passes.
- **FR-029**: System MUST refuse publish unless an approval event exists whose artifact version
  matches the artifact being published.
- **FR-030**: System MUST invalidate an existing approval when the artifact it refers to is
  superseded.
- **FR-031**: System MUST compute and display publish package impact as added, updated, deleted and
  retained counts before seeking approval.
- **FR-032**: System MUST NOT offer any operation that deletes an existing catalog entry.
- **FR-033**: System MUST refuse a duplicate publish, or classify it as an existing-target retention,
  and MUST NOT create a second version of a live plan.
- **FR-034**: System MUST record approval events append-only, with approver identity, decision, note
  and timestamp.
- **FR-035**: System MUST NOT expose any control that approves without an explicit human action, in
  any environment.

**Proof and testing**

- **FR-036**: System MUST create a subscription on the published plan, record the proof usage
  quantity, and generate a dry-run invoice.
- **FR-037**: System MUST compute an expected amount from the reviewed configuration using a code
  path with no access to the engine result.
- **FR-038**: System MUST compare expected against engine amount and persist the outcome with
  subscription identifier, invoice identifier, invoice number and invoice date.
- **FR-039**: System MUST report a mismatch as a legitimate outcome with an explanation, and MUST NOT
  retry until agreement.
- **FR-040**: System MUST display the persisted proof result, and any refresh MUST visibly rewrite
  that persisted result.
- **FR-041**: System MUST run a functional scenario pack against the published artifact, reporting
  per scenario the stage, purpose, source value, target value, status and origin.
- **FR-042**: System MUST identify which scenarios require an explicit proof run.
- **FR-043**: System MUST run a static regression suite grouped by case group, reporting expected and
  actual outcome per check.
- **FR-044**: Users MUST be able to rerun and to request an explanation for any individual test.
- **FR-045**: System MUST report the proof as unrun, never as passed, when the billing runtime is
  unreachable.
- **FR-046**: Users MUST be able to download the generated catalog artifact and configuration
  payload.
- **FR-047**: System MUST record prior publish attempts and expose them in diagnostics.

**Insight surface**

- **FR-048**: Users MUST be able to submit natural-language questions about customers, subscriptions,
  invoices, usage, plans and proof evidence.
- **FR-049**: System MUST execute insight queries only against curated read-only datasets using a
  credential with no write, DDL or administrative grants.
- **FR-050**: System MUST validate generated queries against a field and dataset allow-list before
  execution, rejecting anything outside it.
- **FR-051**: System MUST write a query audit record — actor, question, resolved query, datasets, row
  count, timestamp — before returning results.
- **FR-052**: System MUST refuse any request that would write, delete or alter data.
- **FR-053**: System MUST distinguish an empty result from a failed query, and MUST write an audit
  record for both.

**Traceability**

- **FR-054**: System MUST persist each session as one retrievable evidence bundle containing the
  request, inferred requirement with provenance, retrieved evidence, score decomposition, overrides
  with attribution, artifacts, gate results, proof outcome, test results and approver identity.
- **FR-055**: System MUST make visible to the reviewer every factor that influences a recommendation.
- **FR-056**: System MUST record the prompt version used on every session.
- **FR-057**: System MUST detect concurrent modification of a session and surface the conflict rather
  than applying last-write-wins.

### Key Entities

- **Session**: One end-to-end run from request to published outcome. Holds the original request text,
  current pipeline stage, initiator and timestamps. Parent of everything else.
- **InferredRequirement**: The structured interpretation of the request. Every field carries a value,
  a provenance tag and a resolved/unresolved state.
- **EvidenceItem**: A single retrieved fact. Belongs to one of four surfaces, carries a source
  reference, a similarity measure and an immutable comparison-only flag.
- **Template**: A versioned candidate configuration shape with required fields, pre-filled fields and
  a structural description.
- **ScoreBreakdown**: The named contributing terms behind one template's fit score, plus the final
  capped result. Rendered verbatim to the reviewer.
- **DraftConfiguration**: The reviewed configuration — resolved fields, the override set with
  attribution, and the review note.
- **Artifact**: An immutable generated output — catalog artifact, configuration payload, target plan
  and usage identifiers, validation plan.
- **GateResult**: One publish-readiness gate's outcome — identifier, status, detail, evaluation time.
- **PublishPackage**: The prepared change set with its added, updated, deleted and retained counts.
- **ApprovalEvent**: An append-only record of a human decision against a specific artifact version.
- **ProofResult**: The persisted comparison of expected amount against engine amount, with
  subscription and invoice identifiers.
- **TestResult**: One functional scenario or regression check outcome, with stage, purpose, source and
  target values, status and origin.
- **QueryAudit**: One insight query's record — actor, question, resolved query, datasets, row count,
  timestamp.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can take a natural-language billing request through to a published, proven
  configuration in a single uninterrupted session without engineering intervention.
- **SC-002**: 100% of fields in a proposed configuration carry a `REQUEST` or `OVERRIDE` provenance
  tag; no field is sourced from historical evidence.
- **SC-003**: 100% of reconciled fields report a match before any publish is permitted.
- **SC-004**: For a published configuration and an agreed proof volume, the engine invoice amount
  equals the independently computed expected amount.
- **SC-005**: A deliberately non-compliant artifact is refused at the publish-readiness gate in 100%
  of attempts, across every gate tested individually.
- **SC-006**: Zero existing catalog entries are deleted across all POC runs, and a duplicate publish
  is refused in 100% of attempts.
- **SC-007**: The agreed functional scenario pack and static regression suite complete against every
  published artifact with no scenario blocked.
- **SC-008**: 100% of insight queries produce a query audit record, and no insight query results in a
  data modification.
- **SC-009**: Median elapsed time from request submission to published configuration is materially
  below the client's measured baseline for the same change type. *(Baseline captured in Sprint 0 —
  see Assumptions.)*
- **SC-010**: For any recommended value, a reviewer can reach its supporting evidence and score
  decomposition within two interactions.
- **SC-011**: 100% of sessions produce a retrievable evidence bundle containing all elements listed
  in FR-054.
- **SC-012**: Analyze Request completes within 6 seconds at the 95th percentile; evidence retrieval
  within 3 seconds; artifact generation within 5 seconds; a proof run within 45 seconds.
- **SC-013**: The system supports 10 concurrent reviewers without functional degradation.

---

## Clarifications

> Ten items require the client billing SME before `/speckit.plan`. Resolve these in the Sprint 0
> working session. Each is marked in place as `[NEEDS CLARIFICATION]` where it affects a requirement.

| # | Question | Affects | Owner | Due |
|---|---|---|---|---|
| C-01 | What is the acceptable fit-score floor below which no template is recommended? | FR-016 | Billing SME | Sprint 0 |
| C-02 | Which currencies and rounding rules apply, and is the rounding half-up or banker's? | FR-037, edge case | Finance | Sprint 0 |
| C-03 | Which request types beyond per-unit and tiered usage add-on must the POC cover, if any? | Scope | Product owner | Sprint 0 |
| C-04 | Is the reviewer role distinct from the approver role, or may one person do both? | FR-029, FR-034 | Client governance | Sprint 0 |
| C-05 | What is the retention period for evidence bundles and query audits? | FR-054, FR-051 | Compliance | Sprint 0 |
| C-06 | Which billing data fields are permitted on the insight allow-list? | FR-050 | Data governance | Sprint 0 |
| C-07 | Which exact Kill Bill version and catalog schema version is the target? | FR-021 | Client platform | Sprint 0 |
| C-08 | Is the historical corpus real client data, anonymised data, or synthetic? | FR-006 | Client platform | Sprint 0 |
| C-09 | What is the current elapsed time and touch count for one representative billing change? | SC-009 | Billing ops | Sprint 0 |
| C-10 | On concurrent modification, does the second reviewer's write block, merge, or fork the session? | FR-057 | Client governance | Sprint 0 |

---

## Assumptions

- The POC runs against a non-production Kill Bill instance. If client access is delayed, an
  HCL-hosted containerised instance is used, seeded with representative data.
- The historical evidence corpus is seeded, not ingested live from the client's system of record.
  Where synthetic records are used they are labelled synthetic in the interface.
- Scope is one product family, two request types, two to three regions and two currencies. Broader
  catalog coverage is deferred.
- Authentication is a simple role gate distinguishing reviewer and approver. Enterprise SSO,
  fine-grained entitlements and delegation chains are out of scope.
- Proof is performed against dry-run invoicing. Payment capture, settlement and ledger posting are
  out of scope.
- The English language is the only supported input language for requests and insight questions.
- Observability and audit export are demonstration-grade. Certified retention and legal hold are out
  of scope.
- The cycle-time baseline referenced in SC-009 does not exist yet and will be measured in Sprint 0.
  Until then SC-009 is unverifiable and must not be quoted as an achieved result.
- A named client billing SME is available at approximately 20% for the duration. Acceptance of
  pricing semantics depends on that availability; the system cannot self-certify them.

---

## Review & Acceptance Checklist

- [ ] Every user story is independently testable and delivers standalone value
- [ ] Every functional requirement is unambiguous and verifiable
- [ ] No functional requirement names a specific technology
- [ ] Every success criterion is measurable and technology-agnostic
- [ ] Every `[NEEDS CLARIFICATION]` item has a named owner and a due date
- [ ] Edge cases cover failure, ambiguity, concurrency and boundary conditions
- [ ] Key entities cover every noun referenced in the requirements
- [ ] Assumptions state what was decided by default rather than specified
- [ ] Each non-negotiable constitutional principle traces to at least one requirement
