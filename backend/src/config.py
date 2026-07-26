"""Application configuration.

Two values here are deliberately configuration rather than constants, because they are client
decisions we do not get to make (see docs/decision-log.md):

    FIT_SCORE_FLOOR   — blocked on C-01. Hard-coding a threshold would quietly commit the client to
                        a recommendation policy nobody agreed to.
    CURRENCY_ROUNDING — blocked on C-02. Half-up versus banker's changes invoice amounts at the
                        boundary, and a wrong default here produces a proof mismatch that looks
                        like a bug in the engine.

Both ship with a documented default so implementation can proceed. Neither is correct until the
client says so.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # ── Databases ────────────────────────────────────────────────────────────
    database_url: str = Field(alias="DATABASE_URL")
    insight_ro_database_url: str = Field(alias="INSIGHT_RO_DATABASE_URL")
    audit_w_database_url: str = Field(alias="AUDIT_W_DATABASE_URL")

    # ── Kill Bill ────────────────────────────────────────────────────────────
    killbill_url: str = Field(default="http://localhost:8080", alias="KILLBILL_URL")
    killbill_api_key: str = Field(default="bea-poc", alias="KILLBILL_API_KEY")
    killbill_api_secret: str = Field(default="bea-poc-secret", alias="KILLBILL_API_SECRET")
    killbill_admin_user: str = Field(default="admin", alias="KILLBILL_ADMIN_USER")
    killbill_admin_password: str = Field(default="password", alias="KILLBILL_ADMIN_PASSWORD")

    # ── Object storage ───────────────────────────────────────────────────────
    s3_endpoint: str = Field(default="http://localhost:9000", alias="S3_ENDPOINT")
    s3_bucket: str = Field(default="bea-artifacts", alias="S3_BUCKET")

    # ── Scoring — BLOCKED ON C-01 ────────────────────────────────────────────
    fit_score_floor: float = Field(default=60.0, alias="FIT_SCORE_FLOOR")
    fit_score_cap: float = Field(default=95.0, alias="FIT_SCORE_CAP")

    # ── Currency — BLOCKED ON C-02 ───────────────────────────────────────────
    currency_rounding: str = Field(default="ROUND_HALF_UP", alias="CURRENCY_ROUNDING")

    # ── Inference ────────────────────────────────────────────────────────────
    prompt_version: str = Field(default="v1", alias="PROMPT_VERSION")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
