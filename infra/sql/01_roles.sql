-- T020 — database roles.
--
-- This file is the enforcement of constitutional Principle V. Application logic can be bypassed by
-- one missed code path; a role with no write grant cannot write no matter what reaches it. Even a
-- fully compromised prompt executing arbitrary SQL through `insight_ro` has nothing to write with.
--
-- Three roles, deliberately:
--
--   app_rw     — the pipeline. Can INSERT everywhere, but can only UPDATE `session`. That single
--                restriction is what makes Artifact, ApprovalEvent, GateResult and ProofResult
--                immutable/append-only in practice rather than by convention.
--
--   insight_ro — the conversational surface. SELECT on curated views only. No table grants, no DDL,
--                no administrative privileges. It cannot even see the base tables.
--
--   audit_w    — INSERT on query_audit only. Exists so the audit row can be written BEFORE results
--                are serialised while the query connection stays incapable of writing.
--
-- Run as the database owner. Executed automatically by docker-entrypoint-initdb.d on first boot.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ─────────────────────────────────────────────────────────────────────────────
-- Roles
-- ─────────────────────────────────────────────────────────────────────────────

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_rw') THEN
        CREATE ROLE app_rw LOGIN PASSWORD 'app_rw_local_dev';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'insight_ro') THEN
        CREATE ROLE insight_ro LOGIN PASSWORD 'insight_ro_local_dev';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'audit_w') THEN
        CREATE ROLE audit_w LOGIN PASSWORD 'audit_w_local_dev';
    END IF;
END
$$;

-- Nobody gets anything by default.
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA public TO app_rw, insight_ro, audit_w;

-- Schema objects are created by migrations running as the owner, not by these roles.
-- No CREATE grant is issued to any of them.

-- ─────────────────────────────────────────────────────────────────────────────
-- app_rw — the pipeline
-- ─────────────────────────────────────────────────────────────────────────────

GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO app_rw;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_rw;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT ON TABLES TO app_rw;

-- UPDATE is granted on exactly one table. Everything else is insert-only by construction.
-- Applied after migrations by 02_grants.sql, since the tables do not exist yet at init time.

-- ─────────────────────────────────────────────────────────────────────────────
-- insight_ro — read-only conversational surface (Principle V)
-- ─────────────────────────────────────────────────────────────────────────────

-- No table grants at all. Views are granted individually in 03_insight_views.sql.
-- Explicitly deny anything that might otherwise leak through.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM insight_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM insight_ro;

-- ─────────────────────────────────────────────────────────────────────────────
-- audit_w — audit writer
-- ─────────────────────────────────────────────────────────────────────────────

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM audit_w;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM audit_w;
-- The single INSERT grant on query_audit is issued in 02_grants.sql after migrations.
