
-- ==========================================
-- MEMORYMESH DATABASE SCHEMA
-- ==========================================

PRAGMA foreign_keys = ON;

-- 1. Main memories table
CREATE TABLE IF NOT EXISTS memories (
    memory_id TEXT PRIMARY KEY,

    entity TEXT NOT NULL,
    attribute TEXT NOT NULL,
    value TEXT NOT NULL,

    context TEXT,

    valid_from TEXT,
    valid_to TEXT,

    recorded_at TEXT NOT NULL,

    confidence REAL DEFAULT 0.8
        CHECK(confidence >= 0 AND confidence <= 1),

    source TEXT,
    source_type TEXT,

    status TEXT NOT NULL DEFAULT 'current'
        CHECK(status IN (
            'current',
            'historical',
            'disputed',
            'rejected'
        )),

    notes TEXT
);

-- 2. Relationships between memories
CREATE TABLE IF NOT EXISTS memory_relations (
    relation_id TEXT PRIMARY KEY,

    source_memory_id TEXT NOT NULL,
    target_memory_id TEXT NOT NULL,

    relation_type TEXT NOT NULL
        CHECK(relation_type IN (
            'supersedes',
            'contradicts',
            'depends_on',
            'related_to',
            'modifies'
        )),

    description TEXT,

    created_at TEXT NOT NULL,

    FOREIGN KEY(source_memory_id)
        REFERENCES memories(memory_id),

    FOREIGN KEY(target_memory_id)
        REFERENCES memories(memory_id),

    CHECK(source_memory_id != target_memory_id),

    UNIQUE(source_memory_id, target_memory_id, relation_type)
);

-- 3. Decision history
CREATE TABLE IF NOT EXISTS decision_logs (
    decision_id TEXT PRIMARY KEY,

    memory_id TEXT,

    decision TEXT NOT NULL
        CHECK(decision IN (
            'replace',
            'modify',
            'coexist',
            'reject',
            'store',
            'flag_for_review'
        )),

    reason TEXT NOT NULL,

    confidence REAL DEFAULT 0.8
        CHECK(confidence >= 0 AND confidence <= 1),

    timestamp TEXT NOT NULL,

    FOREIGN KEY(memory_id)
        REFERENCES memories(memory_id)
);

-- 4. Indexes for faster memory searches
CREATE INDEX IF NOT EXISTS idx_entity
ON memories(entity);

CREATE INDEX IF NOT EXISTS idx_attribute
ON memories(attribute);

CREATE INDEX IF NOT EXISTS idx_status
ON memories(status);

CREATE INDEX IF NOT EXISTS idx_recorded_at
ON memories(recorded_at);

CREATE INDEX IF NOT EXISTS idx_memory_relation_source
ON memory_relations(source_memory_id);

CREATE INDEX IF NOT EXISTS idx_memory_relation_target
ON memory_relations(target_memory_id);
