-- T021 — indices per data-model.md §Indices.
-- Run after `alembic upgrade head`. Applied automatically by infra/seed/bootstrap.py.

-- Vector similarity. HNSW rather than IVFFlat: the corpus is small (~150 records at POC scale) and
-- IVFFlat needs a populated table before its lists can be built sensibly, which makes bootstrap
-- ordering fragile for no benefit at this size.
CREATE INDEX IF NOT EXISTS ix_evidence_embedding_hnsw
    ON evidence_item USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS ix_template_embedding_hnsw
    ON template USING hnsw (embedding vector_cosine_ops);

-- Structured pre-filter path (research.md R-04). Hybrid retrieval filters before it ranks, so this
-- index is on the hot path, not the vector one.
CREATE INDEX IF NOT EXISTS ix_evidence_session_surface
    ON evidence_item (session_id, surface);

-- Latest artifact version for a session — used on every generate and every publish check.
CREATE INDEX IF NOT EXISTS ix_artifact_session_version
    ON artifact (session_id, version DESC);

-- Latest approval for an artifact — read on every publish attempt (FR-029).
CREATE INDEX IF NOT EXISTS ix_approval_artifact_created
    ON approval_event (artifact_id, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_test_result_artifact_suite
    ON test_result (artifact_id, suite, status);

CREATE INDEX IF NOT EXISTS ix_query_audit_actor_created
    ON query_audit (actor, created_at DESC);

-- Current (non-superseded) proof result for an artifact — what the UI reads (FR-040).
CREATE INDEX IF NOT EXISTS ix_proof_current
    ON proof_result (artifact_id, computed_at DESC)
    WHERE superseded_at IS NULL;
