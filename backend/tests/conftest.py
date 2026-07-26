"""Shared fixtures.

`db` uses a real PostgreSQL rather than SQLite on purpose. Most of this schema's constitutional
guarantees are CHECK constraints, partial indices, ARRAY and JSONB columns, pgvector types and role
GRANTs — none of which SQLite has. A test suite that passed on SQLite would prove almost nothing
about the properties we actually care about.

Tests needing a database are marked `requires_db` and skip cleanly when one is not available, so the
suite still runs on a laptop with no Docker.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

OWNER_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://bea_owner:bea_local_dev@localhost:5432/billing_agent",
)
APP_URL = os.environ.get(
    "TEST_APP_DATABASE_URL",
    "postgresql+psycopg://app_rw:app_rw_local_dev@localhost:5432/billing_agent",
)
INSIGHT_URL = os.environ.get(
    "TEST_INSIGHT_DATABASE_URL",
    "postgresql+psycopg://insight_ro:insight_ro_local_dev@localhost:5432/billing_agent",
)


def _reachable(url: str) -> bool:
    try:
        eng = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def owner_engine() -> Iterator[Engine]:
    if not _reachable(OWNER_URL):
        pytest.skip("PostgreSQL not reachable — start it with infra/docker-compose.yml")
    engine = create_engine(OWNER_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def app_engine() -> Iterator[Engine]:
    """Connects as app_rw — the role the application actually runs under.

    Using this rather than the owner is what makes the immutability tests meaningful: the owner can
    UPDATE anything, so an immutability test run as owner proves nothing at all.
    """
    if not _reachable(APP_URL):
        pytest.skip("app_rw role not reachable — run infra/seed/bootstrap.py")
    engine = create_engine(APP_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def insight_engine() -> Iterator[Engine]:
    if not _reachable(INSIGHT_URL):
        pytest.skip("insight_ro role not reachable — run infra/seed/bootstrap.py")
    engine = create_engine(INSIGHT_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture
def db(app_engine: Engine) -> Iterator[OrmSession]:
    """A transactional session as app_rw, rolled back after every test."""
    factory = sessionmaker(bind=app_engine, class_=OrmSession, expire_on_commit=False)
    conn = app_engine.connect()
    trans = conn.begin()
    session = factory(bind=conn)
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        conn.close()
