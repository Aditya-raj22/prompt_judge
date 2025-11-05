-- Sources table: stores metadata about each source
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('youtube', 'official', 'course')),
    credibility_score INTEGER NOT NULL,
    raw_content TEXT,
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'success', 'failed')),
    error_message TEXT,
    scraped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tips table: stores extracted and normalized prompting tips
CREATE TABLE IF NOT EXISTS tips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL,
    original_text TEXT NOT NULL,
    normalized_form TEXT NOT NULL,
    tip_idea TEXT,
    insertion_strategy TEXT,
    insertion_form TEXT,
    category TEXT,
    cluster_id INTEGER,
    is_duplicate BOOLEAN DEFAULT 0,
    duplicate_of INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (duplicate_of) REFERENCES tips(id)
);

-- Embeddings table: stores vector embeddings for semantic search
CREATE TABLE IF NOT EXISTS embeddings (
    tip_id INTEGER PRIMARY KEY,
    vector BLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tip_id) REFERENCES tips(id)
);

-- Clusters table: groups of semantically similar tips
CREATE TABLE IF NOT EXISTS clusters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    description TEXT,
    representative_tip_id INTEGER,
    size INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (representative_tip_id) REFERENCES tips(id)
);

-- API usage tracking for cost monitoring
CREATE TABLE IF NOT EXISTS api_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    cost_usd REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_tips_source ON tips(source_id);
CREATE INDEX IF NOT EXISTS idx_tips_cluster ON tips(cluster_id);
CREATE INDEX IF NOT EXISTS idx_tips_duplicate ON tips(is_duplicate, duplicate_of);

-- PHASE 2: Tip Classifications for Routing
-- Stores domain applicability and feature vectors for each tip
CREATE TABLE IF NOT EXISTS tip_classifications (
    tip_id INTEGER PRIMARY KEY,
    -- Domain applicability (0-1 scores for 14 domains)
    code_generation REAL DEFAULT 0,
    code_debug_fix REAL DEFAULT 0,
    math_quant REAL DEFAULT 0,
    data_analysis REAL DEFAULT 0,
    research_synthesis REAL DEFAULT 0,
    longform_writing REAL DEFAULT 0,
    shortform_copy_ux REAL DEFAULT 0,
    creative_brainstorming REAL DEFAULT 0,
    learning_tutoring REAL DEFAULT 0,
    advice_decision_support REAL DEFAULT 0,
    planning_structuring REAL DEFAULT 0,
    summarization_extraction REAL DEFAULT 0,
    qa_information_retrieval REAL DEFAULT 0,
    technical_documentation REAL DEFAULT 0,
    -- Feature vectors
    reasoning TEXT CHECK(reasoning IN ('low', 'medium', 'high', 'any')),
    creativity TEXT CHECK(creativity IN ('low', 'medium', 'high', 'any')),
    factual_stakes TEXT CHECK(factual_stakes IN ('low', 'medium', 'high', 'any')),
    complexity TEXT CHECK(complexity IN ('short', 'long', 'multi-step', 'any')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tip_id) REFERENCES tips(id)
);

CREATE INDEX IF NOT EXISTS idx_classifications_tip ON tip_classifications(tip_id);
