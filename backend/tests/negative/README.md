# Negative controls

Eight tests, one per constitutional principle (Principle I has two, because it has two distinct
failure modes). Each one **attempts a violation and asserts refusal**.

## Why these are a separate layer

Ordinary tests prove capability: given input, the system produces output. Every non-negotiable
principle in `.specify/memory/constitution.md` is a statement about what the system *refuses* to do,
and refusal cannot be proven by a test that exercises the happy path. A system with no publish
endpoint at all would pass every ordinary test about approval and still be useless.

The constitution's Quality Gates table states it directly: *a principle with no enforcing test is
treated as unimplemented*. These are those tests.

## They will fail right now, and that is correct

They were written in Phase 2, before the capabilities they constrain exist. A test asserting that
publish refuses without an approval cannot pass until there is a publish endpoint to refuse.

Expected progression:

| Phase | Expected state |
|---|---|
| Phase 2 (now) | All fail or skip with a clear "not yet implemented" reason |
| After US3 (T071–T088) | `test_publish_without_approval_refused`, `test_approval_invalidated_by_regeneration`, `test_publish_package_cannot_delete`, `test_unevaluable_gate_fails_closed` pass |
| After US4 (T089–T106) | `test_expected_amount_isolated_from_engine` passes |
| After US5 (T107–T117) | `test_insight_role_has_no_write_grants` passes |
| Foundational only | `test_evidence_cannot_populate_field` and `test_artifact_is_immutable` pass — both are enforced at the schema and grant level, so they work as soon as migrations run |

## The rule

**Never delete or weaken one of these to make a build green.** If a negative control fails after the
capability it constrains has shipped, a constitutional principle is not implemented. That is the
finding, not the obstacle. Fix the system.

Run them alone:

```bash
uv run pytest tests/negative -v
```
