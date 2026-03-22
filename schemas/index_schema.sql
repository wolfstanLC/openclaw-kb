-- OpenClawKB Database Schema
-- SQLite-based Knowledge Graph and Three-Tier Index

-- ============================================================
-- FILE INDEX (Tier 1: File-level metadata)
-- ============================================================

CREATE TABLE IF NOT EXISTS file_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT UNIQUE NOT NULL,
    type TEXT,
    size INTEGER,
    mtime REAL,
    indexed_at REAL DEFAULT (strftime('%s', 'now'))
);

-- ============================================================
-- BLOCK INDEX (Tier 2: Document blocks - paragraphs, headings)
-- ============================================================

CREATE TABLE IF NOT EXISTS block_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER,
    block_type TEXT,
    content TEXT,
    line_start INTEGER,
    line_end INTEGER,
    FOREIGN KEY (file_id) REFERENCES file_index(id)
);

-- ============================================================
-- LINE INDEX (Tier 3: Individual lines with keywords)
-- ============================================================

CREATE TABLE IF NOT EXISTS line_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER,
    line_number INTEGER,
    content TEXT,
    keywords TEXT,
    FOREIGN KEY (file_id) REFERENCES file_index(id)
);

-- ============================================================
-- FTS5 VIRTUAL TABLE (Full-text search)
-- ============================================================

CREATE VIRTUAL TABLE IF NOT EXISTS block_index_fts USING fts5(
    content,
    content=block_index,
    content_rowid=id
);

-- ============================================================
-- FTS5 TRIGGERS (Keep FTS in sync)
-- ============================================================

CREATE TRIGGER IF NOT EXISTS block_index_ai AFTER INSERT ON block_index BEGIN
    INSERT INTO block_index_fts(rowid, content) VALUES (new.id, new.content);
END;

CREATE TRIGGER IF NOT EXISTS block_index_ad AFTER DELETE ON block_index BEGIN
    INSERT INTO block_index_fts(block_index_fts, rowid, content) VALUES('delete', old.id, old.content);
END;

CREATE TRIGGER IF NOT EXISTS block_index_au AFTER UPDATE ON block_index BEGIN
    INSERT INTO block_index_fts(block_index_fts, rowid, content) VALUES('delete', old.id, old.content);
    INSERT INTO block_index_fts(rowid, content) VALUES (new.id, new.content);
END;

-- ============================================================
-- KEYWORD INVERTED INDEX
-- ============================================================

CREATE TABLE IF NOT EXISTS keyword_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword TEXT UNIQUE,
    doc_count INTEGER DEFAULT 0
);

-- ============================================================
-- KNOWLEDGE GRAPH NODES
-- ============================================================

CREATE TABLE IF NOT EXISTS kg_nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_type TEXT,
    name TEXT,
    properties TEXT,
    created_at REAL DEFAULT (strftime('%s', 'now'))
);

-- Valid node types
-- Task: User task or goal
-- Intent: User intent
-- File: Referenced file
-- Person: Person mentioned
-- TimeContext: Time reference
-- Entity: General entity
-- Conversation: Chat session

-- ============================================================
-- KNOWLEDGE GRAPH EDGES
-- ============================================================

CREATE TABLE IF NOT EXISTS kg_edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_node INTEGER,
    to_node INTEGER,
    edge_type TEXT,
    properties TEXT,
    FOREIGN KEY (from_node) REFERENCES kg_nodes(id),
    FOREIGN KEY (to_node) REFERENCES kg_nodes(id)
);

-- Valid edge types
-- TRIGGERED: Intent triggers task
-- PRODUCED: Task produces file
-- SENT_TO: Task sent to person
-- MENTIONED: Conversation mentions entity
-- OCCURRED_ON: Task occurred at time
-- DEPENDS_ON: Task depends on task
-- CONTEXT_FOR: Entity provides context

-- ============================================================
-- INTENT HISTORY
-- ============================================================

CREATE TABLE IF NOT EXISTS intent_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT,
    intent TEXT,
    confidence REAL,
    params TEXT,
    created_at REAL DEFAULT (strftime('%s', 'now'))
);

-- ============================================================
-- INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_block_file ON block_index(file_id);
CREATE INDEX IF NOT EXISTS idx_line_file ON line_index(file_id);
CREATE INDEX IF NOT EXISTS idx_kg_type ON kg_nodes(node_type);
CREATE INDEX IF NOT EXISTS idx_kg_from ON kg_edges(from_node);
CREATE INDEX IF NOT EXISTS idx_kg_to ON kg_edges(to_node);
CREATE INDEX IF NOT EXISTS idx_kg_edge_type ON kg_edges(edge_type);
CREATE INDEX IF NOT EXISTS idx_intent_created ON intent_history(created_at);
