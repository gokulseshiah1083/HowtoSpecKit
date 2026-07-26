"""T024 — RFC 7807 problem responses and structured logging.

`refusedBecause` is not decoration. Most of what this system does that matters is *refuse* things,
and a refusal that says only "412 Precondition Failed" sends the reviewer to a log file. Reviewers
do not read log files. Every refusal names its reasons, in the response, in language a billing
reviewer can act on.

Note the exception hierarchy: `Refusal` is distinct from `ServiceError`. A refusal is the system
working correctly — a failed gate, a missing approval, a duplicate publish. A service error is the
system not working. Conflating them produces dashboards where the constitution firing looks like an
outage.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from pythonjsonlogger import jsonlogger

# ─────────────────────────────────────────────────────────────────────────────
# Exceptions
# ─────────────────────────────────────────────────────────────────────────────


class Refusal(Exception):
    """The system declined to act, correctly.

    This is a feature firing, not a fault. Gate failures, missing approvals, duplicate publishes and
    allow-list rejections all land here.
    """

    status_code = 412
    title = "Refused"

    def __init__(self, detail: str, reasons: list[str] | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.reasons = reasons or []


class GateRefusal(Refusal):
    status_code = 412
    title = "Publish refused — readiness gate not satisfied"


class ApprovalRefusal(Refusal):
    status_code = 412
    title = "Publish refused — no matching approval"


class DuplicatePublishRefusal(Refusal):
    status_code = 409
    title = "Publish refused — target already exists"


class ConcurrencyConflict(Refusal):
    status_code = 409
    title = "Session modified concurrently"


class AllowlistRefusal(Refusal):
    status_code = 403
    title = "Query refused — outside the permitted dataset"


class MutationRefusal(Refusal):
    status_code = 403
    title = "Query refused — would modify data"


class ServiceError(Exception):
    """The system failed to work. Distinct from Refusal on purpose."""

    status_code = 500
    title = "Internal error"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class InferenceUnavailable(ServiceError):
    status_code = 424
    title = "Inference model unavailable"


class SchemaValidationFailed(ServiceError):
    status_code = 422
    title = "Generated artifact failed schema validation"


# ─────────────────────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────────────────────


def _problem(status: int, title: str, detail: str, reasons: list[str]) -> JSONResponse:
    body: dict[str, Any] = {"title": title, "status": status, "detail": detail}
    if reasons:
        body["refusedBecause"] = reasons
    return JSONResponse(status_code=status, content=body, media_type="application/problem+json")


async def refusal_handler(_: Request, exc: Refusal) -> JSONResponse:
    # Logged at INFO, not ERROR. A refusal is the constitution working.
    logging.getLogger("bea.refusal").info(
        "refused", extra={"title": exc.title, "reasons": exc.reasons, "detail": exc.detail}
    )
    return _problem(exc.status_code, exc.title, exc.detail, exc.reasons)


async def service_error_handler(_: Request, exc: ServiceError) -> JSONResponse:
    logging.getLogger("bea.error").error("service_error", extra={"detail": exc.detail})
    return _problem(exc.status_code, exc.title, exc.detail, [])


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


def register_error_handlers(app: Any) -> None:
    app.add_exception_handler(Refusal, refusal_handler)
    app.add_exception_handler(ServiceError, service_error_handler)
