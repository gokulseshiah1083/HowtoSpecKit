# Billing Event Agent — Spec-Driven Development Runbook

This folder contains a complete, pre-filled GitHub **Spec Kit** artifact set for the Billing Event
Agent POC. You can either (a) drop these files into a freshly initialised Spec Kit project and run
`/speckit.implement` immediately, or (b) regenerate each artifact yourself with the `/speckit.*`
commands and use these as the reference answer.

> **Reference**: <https://github.com/github/spec-kit>

---

## What is in here

```text
speckit/
├── README.md                                  ← this file (the runbook)
├── .specify/
│   ├── memory/
│   │   └── constitution.md                    ← /speckit.constitution output
│   └── templates/                             ← (populated by `specify init`)
└── specs/
    └── 001-billing-event-agent/
        ├── spec.md                            ← /speckit.specify output
        ├── plan.md                            ← /speckit.plan output
        ├── research.md                        ← /speckit.plan Phase 0 output
        ├── data-model.md                      ← /speckit.plan Phase 1 output
        ├── quickstart.md                      ← /speckit.plan Phase 1 output
        ├── tasks.md                           ← /speckit.tasks output
        ├── contracts/
        │   ├── openapi.yaml                   ← /speckit.plan Phase 1 output
        │   └── killbill-adapter.md            ← /speckit.plan Phase 1 output
        └── checklists/
            └── requirements.md                ← /speckit.checklist output
```

---

## Step 0 — Prerequisites

| Requirement | Check |
|---|---|
| Python 3.11+ | `python --version` |
| Git | `git --version` |
| uv | `uv --version` — install from <https://docs.astral.sh/uv/> |
| Docker (for the Kill Bill sandbox) | `docker --version` |
| An agent: Claude Code and/or GitHub Copilot in VS Code | — |

---

## Step 1 — Install the Specify CLI

```bash
# Replace vX.Y.Z with the latest tag from https://github.com/github/spec-kit/releases
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@vX.Y.Z

# Verify
specify --help
specify self check
```

---

## Step 2 — Initialise the project for **both** agents

You chose to drive design in Claude Code while the HCL delivery team works in Copilot. Spec Kit
supports this: initialise once, then add the second integration. Both write into the same
`.specify/` tree, so the artifacts stay single-sourced — only the command shims differ.

```bash
mkdir billing-event-agent && cd billing-event-agent
git init

# Primary integration — Claude Code (writes .claude/commands/speckit.*.md)
specify init . --integration claude

# Secondary integration — GitHub Copilot (writes .github/prompts/speckit.*.prompt.md)
specify init . --force --integration copilot
```

After this you should see:

```text
.
├── .claude/commands/        ← /speckit.* available in Claude Code
├── .github/prompts/         ← /speckit.* available in Copilot Chat
└── .specify/
    ├── memory/
    ├── scripts/bash/
    └── templates/
```

**Confirm it worked**: open Claude Code in the folder and type `/` — you should see
`/speckit.constitution`, `/speckit.specify`, `/speckit.plan`, `/speckit.tasks`, `/speckit.implement`.
In VS Code, open Copilot Chat and type `/speckit` to see the same set.

> **Team note**: commit `.specify/`, `.claude/` and `.github/` to the repo. Every developer then
> gets the identical command set and the identical constitution, which is the whole point of SDD.

---

## Step 3 — `/speckit.constitution`

Run this **first**. It writes `.specify/memory/constitution.md`, which every later command reads as
a hard gate.

```text
/speckit.constitution Create principles for an AI-assisted billing configuration platform that
publishes pricing artifacts into a live Kill Bill runtime. The agent proposes but never approves.
Historical evidence informs recommendations but must never populate the proposed configuration.
Correctness must be proven against the billing engine with a real invoice, never asserted by the
model. The insight surface is strictly read-only and audited. Every run must produce a retrievable
evidence bundle. Include governance for how these principles gate planning and implementation.
```

**Pre-filled answer**: [`.specify/memory/constitution.md`](.specify/memory/constitution.md)

**What to check before moving on**

- Each principle is testable — a reviewer can point at code or a test that enforces it.
- The non-negotiable principles are explicitly marked as such.
- The governance section says what happens when a principle is violated.

---

## Step 4 — `/speckit.specify`

Describe **what** and **why**. Do not mention FastAPI, React, Postgres or any other technology here —
Spec Kit deliberately defers the stack to `/speckit.plan`.

```text
/speckit.specify Build a Billing Event Agent for a Kill Bill based core billing platform. A business
analyst writes a billing request in plain English — customer, region, product, rate, cadence,
effective date and a usage volume to prove it against. The system infers a structured requirement
from it, retrieves comparable historical configurations and catalog schema evidence, recommends
ranked configuration templates with a transparent fit score, and lets a billing configuration
reviewer apply overrides. It then generates a review-ready catalog artifact, reconciles the source
request against the generated artifact and the billing payload field by field, evaluates a
publish-readiness checklist, and — only after an explicit human approval — publishes the
configuration. It then proves the configuration by creating a subscription, recording usage, running
a dry-run invoice and comparing the engine amount to an independently computed expected amount, and
runs functional and regression test packs against the published artifact. Separately, a finance
analyst can ask natural-language questions of live billing data on a governed read-only surface with
a query audit attached to every answer.
```

**Pre-filled answer**: [`specs/001-billing-event-agent/spec.md`](specs/001-billing-event-agent/spec.md)

This creates branch `001-billing-event-agent` and the spec file. Five user stories, prioritised
P1–P3, each independently testable.

---

## Step 5 — `/speckit.clarify` *(do not skip)*

The spec deliberately leaves ten items marked `[NEEDS CLARIFICATION]`. Running clarify before plan
is the single highest-leverage step in the whole workflow — every ambiguity resolved here is rework
you do not pay for in `/speckit.implement`.

```text
/speckit.clarify
```

Then validate the checklist:

```text
Read the review and acceptance checklist, and check off each item in the checklist if the feature
spec meets the criteria. Leave it empty if it does not.
```

**The ten open questions are listed in the spec's Clarifications section.** Take them to the client
billing SME in the Sprint 0 working session — that is exactly what Sprint 0 is for.

---

## Step 6 — `/speckit.plan`

Now, and only now, name the stack.

```text
/speckit.plan The system is a web application. Frontend is React with TypeScript and Vite, three
routes matching the three surfaces. Backend services are Python 3.11 with FastAPI, contract-first
from a single OpenAPI document with generated types on both sides. Persistence is PostgreSQL 16 with
pgvector for evidence retrieval, and object storage for generated artifacts. The billing runtime is
Kill Bill, reached over its REST API through an isolated adapter. Catalog XML is produced by a
templating layer and validated against the Kill Bill catalog XSD. Template fit scoring, gate
evaluation, reconciliation and expected-amount calculation are all deterministic code, not model
calls. Testing is pytest for backend, Vitest for frontend, Playwright for end-to-end. Everything runs
locally with Docker Compose.
```

**Pre-filled answers**:

- [`plan.md`](specs/001-billing-event-agent/plan.md) — technical context, constitution gates, structure
- [`research.md`](specs/001-billing-event-agent/research.md) — **contains one open decision: FastAPI vs Spring Boot.** Resolve it before Sprint 1.
- [`data-model.md`](specs/001-billing-event-agent/data-model.md) — 13 entities
- [`contracts/openapi.yaml`](specs/001-billing-event-agent/contracts/openapi.yaml) — 19 endpoints
- [`contracts/killbill-adapter.md`](specs/001-billing-event-agent/contracts/killbill-adapter.md) — the adapter boundary
- [`quickstart.md`](specs/001-billing-event-agent/quickstart.md) — get it running in 10 minutes

**Then audit the plan** — this prompt is worth running verbatim:

```text
Audit the implementation plan and the implementation detail files. Read through them looking for
whether there is an obvious sequence of tasks a developer could follow. Check the plan against
.specify/memory/constitution.md and flag any principle that the plan does not visibly enforce. Also
flag anything over-engineered for a proof of concept.
```

---

## Step 7 — `/speckit.tasks`

```text
/speckit.tasks
```

**Pre-filled answer**: [`tasks.md`](specs/001-billing-event-agent/tasks.md) — 127 tasks across Setup,
Foundational and five user-story phases, with `[P]` parallel markers and `[US#]` traceability tags.

---

## Step 8 — `/speckit.analyze` *(recommended)*

Cross-artifact consistency check. Run it after tasks, before implement.

```text
/speckit.analyze
```

It verifies every functional requirement has at least one task, every user story has a checkpoint,
and no task references a file the plan never introduces.

---

## Step 9 — `/speckit.taskstoissues` *(optional, but do it)*

Converts `tasks.md` into GitHub issues so the HCL delivery team can work the board.

```bash
gh auth login      # required first
```

```text
/speckit.taskstoissues
```

Suggested labels to apply afterwards, matching the sprint plan:

| Label | Tasks |
|---|---|
| `phase:setup` | T001–T006 |
| `phase:foundational` | T007–T037 |
| `story:us1-request-to-recommendation` | T038–T057 |
| `story:us2-review-and-generate` | T058–T070 |
| `story:us3-reconcile-gate-publish` | T071–T088 |
| `story:us4-prove-and-test` | T089–T106 |
| `story:us5-data-insights` | T107–T117 |
| `phase:polish` | T118–T127 |

---

## Step 10 — `/speckit.implement`

```text
/speckit.implement
```

**Do not run this against all five stories at once.** The whole point of the user-story slicing is
incremental delivery. Run it story by story:

```text
/speckit.implement Implement Phase 1 (Setup) and Phase 2 (Foundational) only. Stop at the
Foundational checkpoint so I can validate before any user story begins.
```

Then, per story:

```text
/speckit.implement Implement Phase 3 (User Story 1) only. Stop at the US1 checkpoint.
```

After each checkpoint, validate against the story's **Independent Test** in `spec.md`, then commit.

---

## Step 11 — `/speckit.converge`

At the end of each sprint, run convergence to find drift between what the spec says and what the
code actually does. It appends the gap as new tasks rather than silently rewriting the spec.

```text
/speckit.converge
```

---

## Mapping to the 8-week POC plan

| Sprint | Spec Kit activity | Exit condition |
|---|---|---|
| **Sprint 0** (3 days) | Steps 1–5: install, init, constitution, specify, **clarify** | All ten `[NEEDS CLARIFICATION]` items resolved with the client SME; constitution ratified |
| **Sprint 1** (wk 1–2) | Steps 6–8, then implement Setup + Foundational + **US1** | US1 checkpoint green: a sentence becomes a scored, evidence-backed recommendation |
| **Sprint 2** (wk 3–4) | Implement **US2** | US2 checkpoint green: a reviewer override changes the generated artifact |
| **Sprint 3** (wk 5–6) | Implement **US3** and **US4** | US3/US4 checkpoints green: published and proven against a real invoice |
| **Sprint 4** (wk 7–8) | Implement **US5** + Polish, then `/speckit.converge` | All checkpoints green; acceptance demo runs end to end |

---

## Five ways this goes wrong (and how to avoid them)

1. **Skipping `/speckit.clarify`.** The single most common failure. Ten ambiguities that cost five
   minutes each in Sprint 0 cost days in Sprint 3.
2. **Naming the tech stack in `/speckit.specify`.** It contaminates the spec with implementation and
   makes the requirements untestable at the business level. Keep the stack in `/speckit.plan`.
3. **Running `/speckit.implement` for all stories at once.** You lose the checkpoints, which are the
   only mechanism that keeps each story independently demonstrable.
4. **Letting the agent quietly amend the constitution.** Constitution changes are a governance event
   with a version bump, not a refactor. Review any diff to `.specify/memory/constitution.md` as
   carefully as you would a contract change.
5. **Treating the first spec as final.** It is a draft. The clarify → audit → analyze loop exists
   because the first pass is always incomplete.
