-- ImmoScope BW Database Schema (PostgreSQL 16 + pgvector)
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Municipality Statistics (daten.bw / StatLA BW merged by 8-digit AGS)
CREATE TABLE IF NOT EXISTS municipalities (
    ags VARCHAR(8) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    district VARCHAR(120) NOT NULL,
    region VARCHAR(120) NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    population INTEGER NOT NULL,
    pop_growth_5y_pct DOUBLE PRECISION NOT NULL,
    share_under_25_pct DOUBLE PRECISION NOT NULL,
    share_25_64_pct DOUBLE PRECISION NOT NULL,
    share_65_plus_pct DOUBLE PRECISION NOT NULL,
    avg_apartment_sqm DOUBLE PRECISION NOT NULL,
    total_dwellings INTEGER NOT NULL,
    living_space_per_capita_sqm DOUBLE PRECISION NOT NULL,
    rent_index_eur_sqm DOUBLE PRECISION NOT NULL,
    bodenrichtwert_eur_sqm DOUBLE PRECISION NOT NULL,
    mietpreisbremse_active BOOLEAN NOT NULL DEFAULT FALSE,
    data_year INTEGER NOT NULL,
    source_dataset_id VARCHAR(160) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_municipalities_name_lower ON municipalities (LOWER(name));

-- 2. Mobility, Rail, EV Charging & Traffic Nodes (MobiData BW / NVBW)
CREATE TABLE IF NOT EXISTS mobility_nodes (
    node_id VARCHAR(32) PRIMARY KEY,
    station_name VARCHAR(160) NOT NULL,
    ags VARCHAR(8) REFERENCES municipalities(ags) ON DELETE CASCADE,
    municipality_name VARCHAR(120) NOT NULL,
    node_category VARCHAR(100) NOT NULL,
    rail_types TEXT NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    daily_rail_departures INTEGER NOT NULL,
    oepnv_gueteklasse VARCHAR(4) NOT NULL,
    ev_charging_points_1km INTEGER NOT NULL,
    avg_daily_traffic_kfz INTEGER NOT NULL,
    barrier_free BOOLEAN NOT NULL DEFAULT TRUE,
    source_dataset_id VARCHAR(160) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_mobility_ags ON mobility_nodes (ags);

-- 3. RAG Knowledge Chunks (3+ unstructured datasets with hybrid pgvector + German FTS)
CREATE TABLE IF NOT EXISTS rag_chunks (
    chunk_id SERIAL PRIMARY KEY,
    dataset_key VARCHAR(80) NOT NULL,
    doc_title VARCHAR(200) NOT NULL,
    section_title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    source_citation VARCHAR(255) NOT NULL,
    embedding vector(768),
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('german'::regconfig, coalesce(doc_title, '') || ' ' || coalesce(section_title, '') || ' ' || coalesce(content, ''))) STORED
);

CREATE INDEX IF NOT EXISTS idx_rag_tsv ON rag_chunks USING GIN (tsv);

-- 4. Saved Investor Exposés / Briefings (MCP Write Tool #1)
CREATE TABLE IF NOT EXISTS saved_briefings (
    briefing_id SERIAL PRIMARY KEY,
    ags VARCHAR(32),
    location_query VARCHAR(255) NOT NULL,
    investor_persona VARCHAR(64) NOT NULL,
    overall_score INTEGER NOT NULL,
    recommendation_tier VARCHAR(64) NOT NULL,
    report_markdown TEXT NOT NULL,
    cited_sources JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Investor Portfolio Watchlists (MCP Write Tool #2)
CREATE TABLE IF NOT EXISTS investor_watchlists (
    watchlist_id SERIAL PRIMARY KEY,
    watchlist_name VARCHAR(160) UNIQUE NOT NULL,
    investor_persona VARCHAR(64) NOT NULL,
    ags_list JSONB NOT NULL DEFAULT '[]'::jsonb,
    ranking_summary TEXT NOT NULL,
    notes TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Live CKAN Portal Sync Metadata (n8n Workflow #2)
CREATE TABLE IF NOT EXISTS ckan_catalog_sync (
    package_id VARCHAR(160) PRIMARY KEY,
    portal VARCHAR(64) NOT NULL,
    title TEXT NOT NULL,
    search_topic VARCHAR(80) NOT NULL,
    license_title VARCHAR(120),
    formats VARCHAR(120),
    resource_url TEXT,
    synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Systematic Evaluation Runs (n8n Workflow #3)
CREATE TABLE IF NOT EXISTS evaluation_runs (
    eval_id SERIAL PRIMARY KEY,
    run_label VARCHAR(120) NOT NULL,
    test_case_id VARCHAR(20) NOT NULL,
    category VARCHAR(64) NOT NULL,
    passed BOOLEAN NOT NULL,
    citation_present BOOLEAN NOT NULL,
    numeric_grounded BOOLEAN NOT NULL,
    boundary_handled BOOLEAN NOT NULL,
    sections_complete BOOLEAN NOT NULL,
    latency_ms INTEGER NOT NULL,
    notes TEXT,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
