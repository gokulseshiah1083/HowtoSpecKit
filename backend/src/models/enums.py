"""Domain enumerations.

Two of these encode constitutional principles directly, and their *absence of values* matters as
much as the values present:

    Provenance  — has exactly two members. There is no EVIDENCE member, so historical data has no
                  representable way to become a proposed configuration value (Principle II).

    GateStatus  — has no UNKNOWN member. An unevaluable gate must resolve to FAILED; an UNKNOWN
                  that rendered differently would invite someone to treat it as passable
                  (Principle VII, FR-027).

If you find yourself wanting to add a member to either, you are about to weaken a principle. Raise
it as a constitutional amendment with a version bump, not as a refactor.
"""

from __future__ import annotations

from enum import StrEnum


class Provenance(StrEnum):
    """Where a field's value came from. Exhaustively two-valued — see module docstring."""

    REQUEST = "REQUEST"
    OVERRIDE = "OVERRIDE"


class FieldState(StrEnum):
    RESOLVED = "RESOLVED"
    UNRESOLVED = "UNRESOLVED"


class FieldName(StrEnum):
    CUSTOMER = "customer"
    REGION = "region"
    PRODUCT = "product"
    REQUEST_TYPE = "requestType"
    BILLING_MODE = "billingMode"
    BILLING_PERIOD = "billingPeriod"
    USAGE_UNIT = "usageUnit"
    CHARGE_MODEL = "chargeModel"
    CURRENCY = "currency"
    UNIT_RATE = "unitRate"
    EFFECTIVE_DATE = "effectiveDate"
    PROOF_QUANTITY = "proofQuantity"


class SessionStage(StrEnum):
    REQUEST = "REQUEST"
    DISCOVER = "DISCOVER"
    RECOMMEND = "RECOMMEND"
    GENERATE = "GENERATE"
    VALIDATE = "VALIDATE"
    REVIEW = "REVIEW"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"


class EvidenceSurface(StrEnum):
    RUNTIME_CONTEXT = "RUNTIME_CONTEXT"
    HISTORICAL_COMPARISON = "HISTORICAL_COMPARISON"
    CATALOG_SCHEMA = "CATALOG_SCHEMA"
    IMPLEMENTATION_CONTEXT = "IMPLEMENTATION_CONTEXT"


class TemplateSourceType(StrEnum):
    SEED_TEMPLATE = "SEED_TEMPLATE"
    DERIVED = "DERIVED"


class ReconciliationCategory(StrEnum):
    COMMERCIAL_IDENTITY = "COMMERCIAL_IDENTITY"
    CATALOG_IDENTITY = "CATALOG_IDENTITY"
    PRICING = "PRICING"
    PROOF_SCENARIO = "PROOF_SCENARIO"


class MatchStatus(StrEnum):
    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class GateId(StrEnum):
    XML_SCHEMA_VALIDITY = "XML_SCHEMA_VALIDITY"
    NO_DESTRUCTIVE_DELETION = "NO_DESTRUCTIVE_DELETION"
    CREDENTIAL_CONFIGURATION = "CREDENTIAL_CONFIGURATION"
    NO_SCOPE_LEAKAGE = "NO_SCOPE_LEAKAGE"
    CUSTOMER_ACCOUNT_MAPPING = "CUSTOMER_ACCOUNT_MAPPING"
    PUBLISH_PACKAGE_PREPARED = "PUBLISH_PACKAGE_PREPARED"
    DUPLICATE_PUBLISH_CHECK = "DUPLICATE_PUBLISH_CHECK"
    REVIEWER_APPROVAL = "REVIEWER_APPROVAL"


class GateStatus(StrEnum):
    """No UNKNOWN member — see module docstring."""

    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class ApprovalDecision(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    REVOKED = "REVOKED"


class ProofStatus(StrEnum):
    MATCHED = "MATCHED"
    MISMATCH = "MISMATCH"
    UNRUN = "UNRUN"


class TestSuite(StrEnum):
    FUNCTIONAL_REVIEWER = "FUNCTIONAL_REVIEWER"
    FUNCTIONAL_EXTENDED = "FUNCTIONAL_EXTENDED"
    STATIC_REGRESSION = "STATIC_REGRESSION"


class TestStatus(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    NOT_RUN = "NOT_RUN"


class TestOrigin(StrEnum):
    CURRENT_RUN = "CURRENT_RUN"
    REPLAYED = "REPLAYED"


class QueryOutcome(StrEnum):
    ANSWERED = "ANSWERED"
    EMPTY = "EMPTY"
    REJECTED_ALLOWLIST = "REJECTED_ALLOWLIST"
    REJECTED_MUTATION = "REJECTED_MUTATION"
    FAILED = "FAILED"
