-- T020 (part 2) — post-migration grants.
--
-- Run AFTER `alembic upgrade head`, as the database owner:
--     psql -U bea_owner -d billing_agent -f infra/sql/02_grants.sql
--
-- Split from 01_roles.sql because these grants name tables that do not exist until migrations have
-- run. The bootstrap script (infra/seed/bootstrap.py) applies this automatically.

-- ─────────────────────────────────────────────────────────────────────────────
-- app_rw: UPDATE on exactly one table
--
-- `session` is mutable because the pipeline advances through stages and the optimistic-concurrency
-- version increments. Nothing else is. This is the mechanism behind:
--
--   Principle VI — Artifact immutability (FR-023)
--   Principle I  — ApprovalEvent append-only (FR-034)
--   Principle III— ProofResult persisted, superseded rather than rewritten (FR-040)
--
-- If a future migration adds a table that genuinely needs UPDATE, add it here explicitly and say
-- why in docs/decision-log.md. A blanket GRANT UPDATE ON ALL TABLES silently repeals three
-- constitutional principles at once.
-- ─────────────────────────────────────────────────────────────────────────────

GRANT UPDATE ON TABLE session TO app_rw;

-- Reset-to-requested (FR-019) deletes override rows rather than writing compensating ones,
-- and draft regeneration replaces resolved_fields, so these two need DELETE/UPDATE.
GRANT UPDATE, DELETE ON TABLE draft_configuration TO app_rw;
GRANT DELETE ON TABLE override TO app_rw;

-- Proof refresh marks the prior row superseded (FR-040) — a targeted UPDATE of one column.
GRANT UPDATE (superseded_at) ON TABLE proof_result TO app_rw;

-- Recommendations are recomputed per session; gate results are re-evaluated per attempt.
GRANT DELETE ON TABLE template_recommendation TO app_rw;
GRANT DELETE ON TABLE score_breakdown TO app_rw;
GRANT DELETE ON TABLE gate_result TO app_rw;
GRANT DELETE ON TABLE reconciliation_row TO app_rw;
GRANT DELETE, UPDATE ON TABLE publish_package TO app_rw;
GRANT DELETE ON TABLE evidence_item TO app_rw;
GRANT DELETE ON TABLE test_result TO app_rw;

-- Template corpus is reference data, maintained by the seeder.
GRANT UPDATE, DELETE ON TABLE template TO app_rw;

-- ─────────────────────────────────────────────────────────────────────────────
-- audit_w: one grant, one table (FR-051)
-- ─────────────────────────────────────────────────────────────────────────────

GRANT INSERT ON TABLE query_audit TO audit_w;

-- ─────────────────────────────────────────────────────────────────────────────
-- insight_ro: nothing here. Curated views only — see 03_insight_views.sql.
-- ─────────────────────────────────────────────────────────────────────────────

-- Sanity assertions. These are cheap and they catch a mis-ordered bootstrap immediately.
DO $$
BEGIN
    IF has_table_privilege('app_rw', 'artifact', 'UPDATE') THEN
        RAISE EXCEPTION 'CONSTITUTIONAL VIOLATION: app_rw has UPDATE on artifact (Principle VI)';
    END IF;
    IF has_table_privilege('app_rw', 'approval_event', 'UPDATE')
       OR has_table_privilege('app_rw', 'approval_event', 'DELETE') THEN
        RAISE EXCEPTION 'CONSTITUTIONAL VIOLATION: approval_event is not append-only (Principle I)';
    END IF;
    IF has_table_privilege('insight_ro', 'query_audit', 'INSERT') THEN
        RAISE EXCEPTION 'CONSTITUTIONAL VIOLATION: insight_ro can write (Principle V)';
    END IF;
END
$$;
