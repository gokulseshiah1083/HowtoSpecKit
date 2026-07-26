"""T022 — the pipeline state machine.

Six stages, forward-only, with exactly one permitted backward move: VALIDATE/REVIEW → GENERATE, so a
reviewer can change an override and regenerate.

That single exception is why approval binds to `artifact_version` rather than to the artifact id.
Going back to GENERATE produces a new artifact version, which strands any prior approval — and
stranding it is the desired behaviour (FR-030), achieved without an invalidation step anyone has to
remember to call.

Transitions are data, not `if` chains, so the legal graph can be asserted in a test and read by a
reviewer without tracing control flow.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.models.enums import SessionStage

# Forward edges of the pipeline.
_FORWARD: dict[SessionStage, set[SessionStage]] = {
    SessionStage.REQUEST: {SessionStage.DISCOVER},
    SessionStage.DISCOVER: {SessionStage.RECOMMEND},
    SessionStage.RECOMMEND: {SessionStage.GENERATE},
    SessionStage.GENERATE: {SessionStage.VALIDATE},
    SessionStage.VALIDATE: {SessionStage.REVIEW},
    SessionStage.REVIEW: {SessionStage.PUBLISHED},
    SessionStage.PUBLISHED: set(),
    SessionStage.FAILED: set(),
}

# The one sanctioned backward move: return to generation to apply a different override.
_RESET_SOURCES: set[SessionStage] = {SessionStage.VALIDATE, SessionStage.REVIEW}
_RESET_TARGET = SessionStage.GENERATE

# Any stage may fail. A failure is terminal for the session; the evidence bundle survives it.
_TERMINAL_FAILURE = SessionStage.FAILED


class IllegalTransition(Exception):
    """Raised when a caller attempts a transition that is not in the legal graph."""

    def __init__(self, current: SessionStage, requested: SessionStage) -> None:
        super().__init__(
            f"Illegal pipeline transition {current.value} -> {requested.value}. "
            f"Legal from {current.value}: {sorted(s.value for s in legal_next(current))}"
        )
        self.current = current
        self.requested = requested


def legal_next(current: SessionStage) -> set[SessionStage]:
    """Every stage reachable from `current`, including reset and failure."""
    allowed = set(_FORWARD[current])
    if current in _RESET_SOURCES:
        allowed.add(_RESET_TARGET)
    if current not in (SessionStage.PUBLISHED, SessionStage.FAILED):
        allowed.add(_TERMINAL_FAILURE)
    return allowed


def can_transition(current: SessionStage, requested: SessionStage) -> bool:
    return requested in legal_next(current)


def assert_transition(current: SessionStage, requested: SessionStage) -> None:
    """Raise unless the transition is legal. Call this before writing the new stage."""
    if not can_transition(current, requested):
        raise IllegalTransition(current, requested)


@dataclass(frozen=True)
class StageDescriptor:
    stage: SessionStage
    ordinal: int
    label: str
    is_human_gate: bool


# Ordinals and labels match spec.md and the workflow diagram, so a stage shown in the UI and a stage
# named in the spec are unambiguously the same thing.
STAGES: tuple[StageDescriptor, ...] = (
    StageDescriptor(SessionStage.REQUEST, 1, "Capture requirement", False),
    StageDescriptor(SessionStage.DISCOVER, 2, "Find similar patterns", False),
    StageDescriptor(SessionStage.RECOMMEND, 3, "Select best template", False),
    StageDescriptor(SessionStage.GENERATE, 4, "Preview artifacts", True),
    StageDescriptor(SessionStage.VALIDATE, 5, "Test & verify", False),
    StageDescriptor(SessionStage.REVIEW, 6, "Approve & publish", True),
)

HUMAN_GATES: frozenset[SessionStage] = frozenset(s.stage for s in STAGES if s.is_human_gate)
