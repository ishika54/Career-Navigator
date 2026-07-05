-- ============================================================
-- Career Navigator — SQLite Schema
-- ============================================================
-- Designed to support all future modules:
--   Job Search, Resume Tailoring, Interview Prep, Application Tracking
-- All JSON array fields are stored as TEXT and serialized/deserialized
-- in the Python layer (db_manager.py).
-- ============================================================

-- User profile (single row per installation)
CREATE TABLE IF NOT EXISTS user_profile (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT,
    email            TEXT,
    skills           TEXT,             -- JSON array: ["Python", "NGS", ...]
    experience_years INTEGER,
    target_roles     TEXT,             -- JSON array: ["Bioinformatics Analyst", ...]
    target_locations TEXT,             -- JSON array: ["Bangalore", "Remote"]
    resume_path      TEXT,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Jobs — the core table, foundation for every other module
CREATE TABLE IF NOT EXISTS jobs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Core identity (title + company + URL)
    title            TEXT NOT NULL,
    company          TEXT NOT NULL,
    url              TEXT UNIQUE NOT NULL,   -- Primary deduplication key

    -- Location and work modality
    location         TEXT,
    work_mode        TEXT,                   -- 'remote', 'onsite', 'hybrid'
    employment_type  TEXT,                   -- 'full-time', 'contract', 'internship', ...

    -- Job content — stored in full for Resume Tailor and Interview Prep
    description      TEXT,
    responsibilities TEXT,
    requirements     TEXT,

    -- Compensation and skills
    salary_range     TEXT,
    skills_required  TEXT,                   -- JSON array: ["Python", "R", ...]

    -- Source metadata
    source           TEXT,                   -- 'remotive', 'remoteok', 'greenhouse', ...
    company_website  TEXT,
    posted_date      TEXT,                   -- ISO date: 'YYYY-MM-DD'

    -- Relevance (computed by Python, not user-modified)
    relevance_score  REAL DEFAULT 0.0,       -- 0–100

    -- User-controlled tracking (never overwritten by search engine)
    status           TEXT DEFAULT 'new',     -- 'new', 'saved', 'applied', 'interview', 'rejected', 'offer'
    notes            TEXT,

    -- Temporal tracking
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen        TIMESTAMP,              -- Refreshed every time job appears in a search
    last_updated     TIMESTAMP              -- Refreshed when content fields change
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_jobs_status      ON jobs (status);
CREATE INDEX IF NOT EXISTS idx_jobs_relevance   ON jobs (relevance_score DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_source      ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_last_seen   ON jobs (last_seen DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_created     ON jobs (created_at DESC);

-- Resume analyses — linked to specific jobs; supports Resume Tailor module
CREATE TABLE IF NOT EXISTS resume_analyses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id       INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    ats_score    REAL,
    keyword_gaps TEXT,     -- JSON array
    strengths    TEXT,     -- JSON array
    suggestions  TEXT,     -- JSON array
    analyzed_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Application tracking — linked to specific jobs; supports Application Tracker module
CREATE TABLE IF NOT EXISTS applications (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id         INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    status         TEXT,   -- 'applied', 'phone_screen', 'interview', 'offer', 'rejected'
    applied_date   TEXT,
    follow_up_date TEXT,
    notes          TEXT,
    cover_letter   TEXT,
    updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
