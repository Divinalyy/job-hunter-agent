-- PostgreSQL Schema (Supabase / Neon) for Job Hunter Agent for Divina Luyeye

CREATE TABLE IF NOT EXISTS candidate_profiles (
    id INTEGER PRIMARY KEY DEFAULT 1,
    filename TEXT NOT NULL,
    cv_text TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT single_profile_row CHECK (id = 1)
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    external_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    company TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    contract_type TEXT NOT NULL DEFAULT '',
    salary TEXT NOT NULL DEFAULT '',
    remote_policy TEXT NOT NULL DEFAULT '',
    language_requirement TEXT NOT NULL DEFAULT 'Français / Anglais B1',
    contact_email TEXT NOT NULL DEFAULT '',
    posted_at TEXT NOT NULL DEFAULT '',
    collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status TEXT NOT NULL DEFAULT 'new'
);

CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs (status);
CREATE INDEX IF NOT EXISTS idx_jobs_collected_at ON jobs (collected_at DESC);

CREATE TABLE IF NOT EXISTS job_evaluations (
    job_id TEXT PRIMARY KEY REFERENCES jobs(job_id) ON DELETE CASCADE,
    score INTEGER NOT NULL CHECK (score >= 1 AND score <= 10),
    summary TEXT NOT NULL DEFAULT '',
    matching_strengths JSONB NOT NULL DEFAULT '[]'::jsonb,
    gaps_or_risks JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommended_contract_fit TEXT NOT NULL DEFAULT '',
    recommended_location_fit TEXT NOT NULL DEFAULT '',
    scored_by TEXT NOT NULL DEFAULT 'gemini-3.8-flash',
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_job_evaluations_score ON job_evaluations (score DESC);

CREATE TABLE IF NOT EXISTS application_drafts (
    job_id TEXT PRIMARY KEY REFERENCES jobs(job_id) ON DELETE CASCADE,
    cover_letter TEXT NOT NULL DEFAULT '',
    email_subject TEXT NOT NULL DEFAULT '',
    cv_update_suggestions JSONB NOT NULL DEFAULT '[]'::jsonb,
    recipient_email TEXT NOT NULL DEFAULT '',
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    approved BOOLEAN NOT NULL DEFAULT FALSE,
    approved_at TIMESTAMPTZ NULL,
    sent_at TIMESTAMPTZ NULL,
    gmail_message_id TEXT NULL
);

CREATE TABLE IF NOT EXISTS source_sync_status (
    source TEXT PRIMARY KEY,
    last_sync_at TIMESTAMPTZ NULL,
    last_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'idle',
    error TEXT NULL
);

CREATE TABLE IF NOT EXISTS run_logs (
    id BIGSERIAL PRIMARY KEY,
    trigger TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    summary JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_run_logs_timestamp ON run_logs (timestamp DESC);
