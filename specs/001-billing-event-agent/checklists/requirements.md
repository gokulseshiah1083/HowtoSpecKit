# Checklist: Requirements Quality

**Purpose**: Unit tests for the English in [spec.md](../spec.md). Run before `/speckit.plan`.

**Created**: 2026-07-25 | **Feature**: `001-billing-event-agent`

> How to use: work down the list against the spec. An unchecked item is a defect in the
> specification, not a note for later. Items marked ⚠️ are the ones that most often pass a casual
> read and fail under scrutiny.

---

## Requirement completeness

- [ ] CHK001 — Every user story has at least one functional requirement implementing it
- [ ] CHK002 — Every functional requirement traces to at least one user story or is explicitly marked cross-cutting
- [ ] CHK003 — ⚠️ Every *refusal* behaviour is stated as a requirement, not left implicit in an acceptance scenario. *(Refusals are the constitution's whole substance; a refusal that appears only in a scenario will not survive into tasks.)*
- [ ] CHK004 — Every entity in Key Entities is referenced by at least one requirement
- [ ] CHK005 — Every noun used in a requirement appears in Key Entities or is a domain term the client would recognise unaided

## Requirement clarity

- [ ] CHK006 — No requirement uses "appropriate", "reasonable", "as needed", "if necessary" or "properly"
- [ ] CHK007 — Every MUST is a single testable assertion, not a compound of several
- [ ] CHK008 — ⚠️ No requirement names a technology, framework, database or vendor product. *(Kill Bill is permitted — it is the client's system of record, not our implementation choice.)*
- [ ] CHK009 — Every quantitative claim states its unit and its measurement point
- [ ] CHK010 — Every requirement is falsifiable — a reader can describe an observation that would prove it unmet

## Coverage of failure and edge behaviour

- [ ] CHK011 — Behaviour is specified for every external dependency being unavailable
- [ ] CHK012 — ⚠️ Behaviour is specified for *partial* success, not only for success and total failure
- [ ] CHK013 — Concurrency behaviour is specified where two users can touch the same object
- [ ] CHK014 — Boundary values are specified — zero, empty, maximum, and the rounding edge
- [ ] CHK015 — Ambiguous-input behaviour is specified and is a refusal, never a best guess
- [ ] CHK016 — ⚠️ Every "the system reports X" requirement states whether X is distinguishable from "the system found nothing"

## Constitutional traceability

- [ ] CHK017 — Principle I (agent proposes, human disposes) traces to at least one requirement **and** one acceptance scenario
- [ ] CHK018 — Principle II (history informs, never populates) traces to a requirement that constrains data flow, not merely presentation
- [ ] CHK019 — Principle III (proof over assertion) traces to a requirement stating the isolation of the expected-amount calculation
- [ ] CHK020 — Principle IV (deterministic where it matters) traces to a requirement naming which computations exclude a model
- [ ] CHK021 — Principle V (read-only insight plane) traces to a requirement about the credential, not only about behaviour
- [ ] CHK022 — Principle VI (evidence bundle) traces to a requirement enumerating the bundle's contents
- [ ] CHK023 — Principle VII (safe by construction) traces to a requirement stating that deletion is not implemented, not that it is prevented

## Success criteria quality

- [ ] CHK024 — Every success criterion is measurable without reading the code
- [ ] CHK025 — No success criterion names a technology
- [ ] CHK026 — ⚠️ Every criterion expressed as a comparison names its baseline and where that baseline comes from
- [ ] CHK027 — Every criterion has an owner who can declare it met
- [ ] CHK028 — Criteria that cannot yet be evaluated are marked as such rather than assumed satisfiable

## Ambiguity register

- [ ] CHK029 — Every `[NEEDS CLARIFICATION]` marker has an ID, an owner and a due date
- [ ] CHK030 — Every clarification item names which requirement it blocks
- [ ] CHK031 — ⚠️ No clarification item has been silently resolved by an assumption elsewhere in the document
- [ ] CHK032 — Assumptions are labelled as decisions taken by default, distinguishable from facts established with the client

## Scope discipline

- [ ] CHK033 — Out-of-scope items are stated explicitly rather than implied by omission
- [ ] CHK034 — No requirement describes a capability the Assumptions section excludes
- [ ] CHK035 — The spec would still be implementable if every P3 story were dropped

---

## Findings log

| Checklist ID | Finding | Action | Owner | Status |
|---|---|---|---|---|
| | | | | |

> Record each failed check here before proceeding to `/speckit.plan`. An empty findings log on a
> first-pass spec usually means the checklist was read rather than applied.
