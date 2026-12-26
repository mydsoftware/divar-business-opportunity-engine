-- Phase 1: normalized public ads and immutable content history.
CREATE TABLE IF NOT EXISTS ads (
 id UUID PRIMARY KEY, source VARCHAR(32) NOT NULL, source_record_id VARCHAR(160) NOT NULL,
 source_url TEXT NOT NULL, title VARCHAR(300) NOT NULL, description TEXT,
 category_path JSONB NOT NULL, location JSONB, observed_at TIMESTAMPTZ NOT NULL,
 collected_at TIMESTAMPTZ NOT NULL, content_fingerprint CHAR(64) NOT NULL,
 first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CONSTRAINT uq_ads_source_record UNIQUE(source, source_record_id)
);
CREATE INDEX IF NOT EXISTS ix_ads_observed_at ON ads(observed_at DESC);
CREATE TABLE IF NOT EXISTS ad_versions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 ad_id UUID NOT NULL REFERENCES ads(id) ON DELETE CASCADE,
 version_number INTEGER NOT NULL CHECK(version_number > 0),
 content_fingerprint CHAR(64) NOT NULL, snapshot JSONB NOT NULL,
 observed_at TIMESTAMPTZ NOT NULL, collected_at TIMESTAMPTZ NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CONSTRAINT uq_ad_versions_fingerprint UNIQUE(ad_id, content_fingerprint),
 CONSTRAINT uq_ad_versions_number UNIQUE(ad_id, version_number)
);
CREATE INDEX IF NOT EXISTS ix_ad_versions_ad_created ON ad_versions(ad_id, created_at DESC);
