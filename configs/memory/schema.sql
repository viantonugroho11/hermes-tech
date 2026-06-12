-- Hermes semantic memory schema (PGVector)
-- Applied automatically on first postgres-memory container start.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS memory_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_path TEXT NOT NULL,
    chunk_index INT NOT NULL DEFAULT 0,
    doc_type TEXT NOT NULL CHECK (doc_type IN ('adr', 'standard', 'convention', 'episode', 'doc', 'skill')),
    team_id TEXT,
    repo_id TEXT,
    profile_scope TEXT[] DEFAULT '{}',
    title TEXT,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    search_vector tsvector,
    embedding vector(1536),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_path, chunk_index, content_hash)
);

CREATE INDEX IF NOT EXISTS idx_memory_documents_doc_type ON memory_documents (doc_type);
CREATE INDEX IF NOT EXISTS idx_memory_documents_team_id ON memory_documents (team_id);
CREATE INDEX IF NOT EXISTS idx_memory_documents_repo_id ON memory_documents (repo_id);
CREATE INDEX IF NOT EXISTS idx_memory_documents_metadata ON memory_documents USING gin (metadata);
CREATE INDEX IF NOT EXISTS idx_memory_documents_search ON memory_documents USING gin (search_vector);
CREATE INDEX IF NOT EXISTS idx_memory_documents_embedding
    ON memory_documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE OR REPLACE FUNCTION memory_documents_search_vector_update() RETURNS trigger AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', coalesce(NEW.title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(NEW.content, '')), 'B');
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_memory_documents_search_vector ON memory_documents;
CREATE TRIGGER trg_memory_documents_search_vector
    BEFORE INSERT OR UPDATE OF title, content ON memory_documents
    FOR EACH ROW EXECUTE FUNCTION memory_documents_search_vector_update();

-- Hybrid search: vector similarity + full-text rank (called from scripts/search_memory.py)
CREATE OR REPLACE FUNCTION search_memory_hybrid(
    query_text TEXT,
    query_embedding vector(1536),
    match_count INT DEFAULT 5,
    filter_team_id TEXT DEFAULT NULL,
    filter_doc_type TEXT DEFAULT NULL
)
RETURNS TABLE (
    id UUID,
    source_path TEXT,
    doc_type TEXT,
    title TEXT,
    content TEXT,
    metadata JSONB,
    vector_score FLOAT,
    text_score FLOAT,
    combined_score FLOAT
) AS $$
BEGIN
    RETURN QUERY
    WITH vector_hits AS (
        SELECT
            d.id,
            d.source_path,
            d.doc_type,
            d.title,
            d.content,
            d.metadata,
            1 - (d.embedding <=> query_embedding) AS v_score
        FROM memory_documents d
        WHERE d.embedding IS NOT NULL
          AND (filter_team_id IS NULL OR d.team_id = filter_team_id)
          AND (filter_doc_type IS NULL OR d.doc_type = filter_doc_type)
        ORDER BY d.embedding <=> query_embedding
        LIMIT match_count * 4
    ),
    text_hits AS (
        SELECT
            d.id,
            ts_rank_cd(d.search_vector, plainto_tsquery('english', query_text)) AS t_score
        FROM memory_documents d
        WHERE d.search_vector @@ plainto_tsquery('english', query_text)
          AND (filter_team_id IS NULL OR d.team_id = filter_team_id)
          AND (filter_doc_type IS NULL OR d.doc_type = filter_doc_type)
    )
    SELECT
        v.id,
        v.source_path,
        v.doc_type,
        v.title,
        v.content,
        v.metadata,
        v.v_score::FLOAT,
        coalesce(t.t_score, 0)::FLOAT,
        (0.7 * v.v_score + 0.3 * coalesce(t.t_score, 0))::FLOAT
    FROM vector_hits v
    LEFT JOIN text_hits t ON t.id = v.id
    ORDER BY combined_score DESC
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql STABLE;
