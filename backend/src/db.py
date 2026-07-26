"""Database engines and session factories.

Three engines, deliberately, mirroring the three roles in infra/sql/01_roles.sql:

    engine        — app_rw. The pipeline.
    insight_engine— insight_ro. SELECT on curated views only; cannot write anything.
    audit_engine  — audit_w. INSERT on query_audit only.

Keeping them as separate engines rather than one engine with SET ROLE matters: a connection pool
that can switch roles can be switched back, and the guarantee then depends on nobody forgetting to
switch. Separate credentials cannot be forgotten into.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from src.config import get_settings

_settings = get_settings()

engine = create_engine(_settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, class_=OrmSession, expire_on_commit=False)

# Principle V — read-only. If this connection can write, the guarantee is gone.
insight_engine = create_engine(_settings.insight_ro_database_url, pool_pre_ping=True)
InsightSessionLocal = sessionmaker(bind=insight_engine, class_=OrmSession, expire_on_commit=False)

# Writes the audit row before results are serialised (FR-051).
audit_engine = create_engine(_settings.audit_w_database_url, pool_pre_ping=True)
AuditSessionLocal = sessionmaker(bind=audit_engine, class_=OrmSession, expire_on_commit=False)
