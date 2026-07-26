# Contract: Kill Bill Billing Runtime Adapter

**Phase**: 1 | **Branch**: `001-billing-event-agent` | **Date**: 2026-07-25

`services/billing_adapter/` is the **only** module permitted to speak to the billing runtime. Every
other module reaches the engine through this interface. Two reasons: it makes the language decision
in [R-01](../research.md#r-01--backend-language-and-framework-️-open) reversible by replacing one
directory, and it makes Principle III enforceable — `expected_amount.py` cannot import this package,
and CI proves it.

---

## Interface

```python
# services/billing_adapter/__init__.py

class BillingRuntimeAdapter(Protocol):

    # ---- catalog -------------------------------------------------------
    def get_catalog(self) -> CatalogSnapshot: ...
    def find_plan(self, plan_name: str) -> PlanRef | None: ...
    def publish_catalog(self, catalog_xml: str) -> PublishOutcome: ...
    # NOTE: there is deliberately NO delete_plan / delete_catalog method.
    #       Principle VII — not "guarded", not implemented.

    # ---- accounts & subscriptions --------------------------------------
    def resolve_account(self, customer_reference: str) -> AccountRef | ManyMatches | NotFound: ...
    def create_subscription(self, account_id: str, plan_name: str) -> SubscriptionRef: ...

    # ---- usage & invoicing ---------------------------------------------
    def record_usage(self, subscription_id: str, unit: str,
                     quantity: Decimal, recorded_on: date) -> None: ...
    def dry_run_invoice(self, account_id: str, target_date: date) -> InvoiceRef: ...
```

### Return type notes

- `resolve_account` returns a **three-way** result, not `Optional`. `ManyMatches` and `NotFound` are
  distinct because the edge cases treat them differently: many matches must refuse to proceed
  (ambiguous customer), while not-found must be reported explicitly rather than as an empty result
  (FR-010). Collapsing both into `None` would make FR-010 unimplementable.
- `publish_catalog` returns a `PublishOutcome` carrying the package impact counts, so the gate can
  assert `deleted == 0` from the engine's own view rather than from our intention.
- `dry_run_invoice` returns the invoice reference and amount. It does **not** compute or return an
  expected amount — that is `expected_amount.py`'s job and the two must never meet.

---

## Forbidden imports (enforced in CI)

```toml
[[tool.importlinter.contracts]]
name = "Expected amount must never reach the engine"
type = "forbidden"
source_modules = ["src.services.artifact.expected_amount"]
forbidden_modules = ["src.services.billing_adapter"]

[[tool.importlinter.contracts]]
name = "Only the adapter may speak to the billing runtime"
type = "forbidden"
source_modules = [
  "src.services.artifact",
  "src.services.recommender",
  "src.services.insight",
]
forbidden_modules = ["killbill_client", "httpx"]
```

The second contract has an exception: `src.services.artifact.gates` needs runtime state to evaluate
`CREDENTIAL_CONFIGURATION` and `DUPLICATE_PUBLISH_CHECK`. It receives that state as an argument from
the orchestrator — it does not fetch it. This keeps gate evaluation a pure function of its inputs,
which is what makes gates unit-testable without a running engine.

---

## Failure semantics

| Condition | Adapter behaviour | Downstream effect |
|---|---|---|
| Runtime unreachable during proof | Raises `BillingRuntimeUnavailable` | `ProofResult.status = UNRUN`, never `MATCHED` (FR-045) |
| Runtime unreachable during gate evaluation | Raises | Gate returns `FAILED`, never `PASSED` (FR-027) |
| Catalog rejected on publish | Returns `PublishOutcome(accepted=False, reason=...)` | Publish reported as refused with the engine's reason surfaced verbatim |
| Plan already exists and is active | `find_plan` returns a `PlanRef` | `DUPLICATE_PUBLISH_CHECK` classifies as existing-target retention or refuses (FR-033) |
| Account reference matches >1 account | Returns `ManyMatches` | `CUSTOMER_ACCOUNT_MAPPING` gate fails; session cannot proceed |

**Rule**: the adapter never retries a proof automatically. A transient failure surfaces as `UNRUN`
and the reviewer decides whether to rerun. Silent retry is how a genuine mismatch gets mistaken for
a flaky network.

---

## Version pinning

**Blocked on C-07.** The target Kill Bill version and catalog schema version must be confirmed by the
client platform team before Sprint 3. Until then:

- The XSD used by `xsd_validator.py` is loaded from `packages/catalog-templates/schema/` and is
  version-pinned in configuration, not hard-coded.
- `infra/docker-compose.yml` pins an explicit Kill Bill image tag. Do not use `latest` — a silent
  engine upgrade mid-sprint would invalidate every prior proof result without any visible signal.

---

## Test doubles

| Double | Used by | Behaviour |
|---|---|---|
| `FakeBillingRuntime` | Unit tests | In-memory catalog, deterministic invoice arithmetic, no network |
| `RecordingAdapter` | Integration tests | Wraps the real adapter, records every call for assertion |
| Real adapter + containerised Kill Bill | Functional and e2e tests | The only configuration in which a proof result is meaningful |

**A proof run against `FakeBillingRuntime` must be labelled as such in the result and must never be
presented as a proof.** The fake computes the amount with the same arithmetic we would use for the
expectation, so a match proves nothing. This is the single easiest way to accidentally void
Principle III, and it is worth a comment in the code where the fake is constructed.
