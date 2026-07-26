"""T029 — bootstrap orchestration.

    python -m infra.seed.bootstrap

Order matters and is not arbitrary:

  1. migrations       — creates the tables
  2. 02_grants.sql    — grants reference tables, so it cannot run before migrations
  3. 03_indices.sql   — same
  4. templates        — reference data the recommender needs
  5. historical corpus— evidence, embedded
  6. Kill Bill catalog— the runtime's own base state

02_grants.sql ends with assertions that raise if app_rw can UPDATE artifact, if approval_event is
not append-only, or if insight_ro can write. Those assertions failing here, at bootstrap, is
deliberately loud — it is the cheapest possible moment to discover that a constitutional guarantee
is not in place.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "infra" / "sql"
BACKEND = ROOT / "backend"

OWNER_URL = os.environ.get(
    "ALEMBIC_DATABASE_URL",
    "postgresql+psycopg://bea_owner:bea_local_dev@localhost:5432/billing_agent",
)


def _run_sql(path: Path) -> None:
    print(f"  → {path.name}")
    engine = create_engine(OWNER_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(text(path.read_text(encoding="utf-8")))


def migrate() -> None:
    print("[1/6] alembic upgrade head")
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND,
        check=True,
        env={**os.environ, "ALEMBIC_DATABASE_URL": OWNER_URL},
    )


def grants() -> None:
    print("[2/6] grants — includes constitutional assertions")
    _run_sql(SQL_DIR / "02_grants.sql")


def indices() -> None:
    print("[3/6] indices")
    _run_sql(SQL_DIR / "03_indices.sql")


def insight_views() -> None:
    print("[4/6] curated read-only views")
    path = SQL_DIR / "04_insight_views.sql"
    if path.exists():
        _run_sql(path)
    else:
        print("  → skipped (US5 not yet implemented — T110)")


def templates() -> None:
    print("[5/6] template corpus")
    from infra.seed.templates import seed_templates

    seed_templates(OWNER_URL)


def historical_corpus() -> None:
    print("[6/6] historical corpus")
    from infra.seed.historical_corpus import seed_history

    seed_history(OWNER_URL)


def main() -> None:
    migrate()
    grants()
    indices()
    insight_views()
    templates()
    historical_corpus()
    print("\n✅ bootstrap complete")
    print("   Verify the read-only guarantee by hand once, the first time:")
    print("     docker compose exec postgres psql -U insight_ro -d billing_agent \\")
    print('       -c "INSERT INTO query_audit (id) VALUES (gen_random_uuid());"')
    print("   Expected: ERROR: permission denied for table query_audit")


if __name__ == "__main__":
    main()
