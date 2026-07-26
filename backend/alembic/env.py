"""Alembic environment.

Reads the URL from Settings rather than alembic.ini so there is exactly one place a connection
string lives. Migrations run as the database OWNER, not as app_rw — app_rw deliberately has no
CREATE grant (infra/sql/01_roles.sql), and a migration that could run as app_rw would mean the
application could reshape its own constraints at runtime.
"""

from __future__ import annotations

import os
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models import Base  # noqa: E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Owner URL — migrations create objects; app_rw cannot.
OWNER_URL = os.environ.get(
    "ALEMBIC_DATABASE_URL",
    "postgresql+psycopg://bea_owner:bea_local_dev@localhost:5432/billing_agent",
)
config.set_main_option("sqlalchemy.url", OWNER_URL)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=OWNER_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
