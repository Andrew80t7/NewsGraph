CREATE EXTENSION IF NOT EXISTS pgcrypto; -- for gen_random_uuid if needed

CREATE TABLE IF NOT EXISTS news_sources (
  id TEXT PRIMARY KEY,            -- newsapi id or synthetic domain
  name TEXT,
  url TEXT,
  category TEXT,
  language TEXT,
  country TEXT,
  reliability_score DOUBLE PRECISION,
  political_lean TEXT,
  auto_created BOOLEAN DEFAULT FALSE,
  raw JSONB,
  last_seen TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS news_articles (
  url TEXT PRIMARY KEY,
  url_hash TEXT UNIQUE,
  title TEXT,
  description TEXT,
  content TEXT,
  published_at TIMESTAMPTZ,
  source_id TEXT REFERENCES news_sources(id),
  source_name TEXT,
  language TEXT,
  raw JSONB,
  ingest_time TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_articles_published_at ON news_articles(published_at);
CREATE INDEX IF NOT EXISTS idx_articles_source_id ON news_articles(source_id);
CREATE INDEX IF NOT EXISTS idx_articles_urlhash ON news_articles(url_hash);
