"""SQLAlchemy models for the Billing Event Agent.

Importing this package registers every table on `Base.metadata`, which Alembic autogenerate and the
test fixtures both rely on. If you add a model file, add it here — a model that is never imported is
invisible to migrations and fails later with a confusing error.
"""

from .approval import ApprovalEvent
from .artifact import Artifact, ReconciliationRow
from .base import Base
from .configuration import (
    DraftConfiguration,
    Override,
    ScoreBreakdown,
    TemplateRecommendation,
)
from .evidence import EvidenceItem, Template
from .gate import GateResult, PublishPackage
from .proof import ProofResult
from .requirement import InferredRequirement, RequirementField
from .session import Session
from .test_result import QueryAudit, TestResult

__all__ = [
    "ApprovalEvent",
    "Artifact",
    "Base",
    "DraftConfiguration",
    "EvidenceItem",
    "GateResult",
    "InferredRequirement",
    "Override",
    "ProofResult",
    "PublishPackage",
    "QueryAudit",
    "ReconciliationRow",
    "RequirementField",
    "ScoreBreakdown",
    "Session",
    "Template",
    "TemplateRecommendation",
    "TestResult",
]
