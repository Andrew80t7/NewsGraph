#!/usr/bin/env python3
import os
import sys
import time
import json
import hashlib
import logging
from typing import Optional
import requests
from datetime import datetime, timedelta, timezone
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

USE_DB = os.environ.get("USE_DB", "false").lower() in ("1", "true", "yes")
if USE_DB:
    import psycopg2
    from psycopg2.extras import execute_values

BASE = "https://newsapi.org/v2"
HEADERS = {"Authorization": '91f60bb3a1d642f8b9b31e2292733292'}

OUT_DIR = Path("data/raw/news")
OUT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def url_hash(u: str) -> str:
    return hashlib.sha256(u.encode("utf-8")).hexdigest()

def safe_request(url, params=None, max_retries=6):
    backoff = 1.0
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            elif resp.status_code in (429, 503):
                logging.warning("Rate limited or service unavailable: %s %s", resp.status_code, resp.text[:200])
                time.sleep(backoff)
                backoff *= 2
                continue
            else:
                logging.error("HTTP %s: %s", resp.status_code, resp.text[:400])
                resp.raise_for_status()
        except requests.RequestException as e:
            logging.exception("Request failed, retrying: %s", e)
            time.sleep(backoff)
            backoff *= 2
    raise RuntimeError("Max retries exceeded for request")

def sync_sources():
    url = f"{BASE}/sources"
    logging.info("Fetching sources...")
    data = safe_request(url)
    sources = data.get("sources", [])
    
    # ИЗМЕНЕНИЕ: Новый путь
    out_file = OUT_DIR / "sources.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(sources, f, ensure_ascii=False, indent=2)
    
    logging.info("Saved %d sources to %s", len(sources), out_file)
    
    if USE_DB:
        conn = psycopg2.connect(os.environ["DATABASE_URL"])
        with conn:
            with conn.cursor() as cur:
                rows = []
                for s in sources:
                    rows.append((s.get("id"), s.get("name"), s.get("description"), s.get("url"),
                                 s.get("category"), s.get("language"), s.get("country")))
                execute_values(cur,
                               """INSERT INTO news_sources(id,name,description,url,category,language,country)
                                  VALUES %s
                                  ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name, description=EXCLUDED.description, url=EXCLUDED.url,
                                  category=EXCLUDED.category, language=EXCLUDED.language, country=EXCLUDED.country""",
                               rows)
        conn.close()

def fetch_everything(q: Optional[str] = None, domains: Optional[str] = None,
                     from_dt: Optional[datetime] = None, to_dt: Optional[datetime] = None,
                     language: Optional[str] = None, page_limit: int = 10):
    page = 1
    page_size = 100
    params = {"pageSize": page_size, "page": page}
    if q:
        params["q"] = q
    if domains:
        params["domains"] = domains
    if language:
        params["language"] = language
    if from_dt:
        params["from"] = from_dt.isoformat()
    if to_dt:
        params["to"] = to_dt.isoformat()

    total_fetched = 0
    while True:
        params["page"] = page
        time.sleep(1.05)
        url = f"{BASE}/everything"
        data = safe_request(url, params=params)
        articles = data.get("articles", [])
        if not articles:
            logging.info("No articles on page %d", page)
            break

        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        fn = OUT_DIR / f"articles_{q or 'all'}_{timestamp}_p{page}.jsonl"
        
        with open(fn, "a", encoding="utf-8") as f:
            for a in articles:
                a["_url_hash"] = url_hash(a.get("url") or "")
                a["_source_type"] = "newsapi"  
                f.write(json.dumps(a, ensure_ascii=False) + "\n")
        
        total_fetched += len(articles)
        logging.info("Fetched page %d: %d articles (total %d)", page, len(articles), total_fetched)

        if USE_DB:
            conn = psycopg2.connect(os.environ["DATABASE_URL"])
            with conn:
                with conn.cursor() as cur:
                    rows = []
                    for a in articles:
                        rows.append((
                            a.get("url"),
                            a.get("title"),
                            a.get("description"),
                            a.get("content"),
                            a.get("publishedAt"),
                            a.get("source", {}).get("id"),
                            a.get("source", {}).get("name"),
                            a.get("_url_hash")
                        ))
                    execute_values(cur,
                                   """INSERT INTO news_articles(url, title, description, content, published_at, source_id, source_name, url_hash)
                                      VALUES %s ON CONFLICT (url) DO NOTHING""", rows)
            conn.close()

        total_results = data.get("totalResults")
        if page >= page_limit:
            logging.info("Reached page_limit %d", page_limit)
            break
        if len(articles) < page_size:
            logging.info("Last page reached (fewer articles).")
            break
        page += 1
    
    logging.info("Finished fetch for q=%r, total %d", q, total_fetched)
    return total_fetched

if __name__ == "__main__":
    import yaml
    config_path = project_root / "config" / "newsapi.yaml"
    
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    else:
        config = {
            "queries": ["новости", "технологии", "политика"],
            "days_back": 7,
            "page_limit": 5
        }
    
    # Синхронизируем источники
    sync_sources()
    
    # Собираем по каждому запросу
    from_dt = datetime.now(timezone.utc) - timedelta(days=config.get("days_back", 7))
    total = 0
    
    for query in config.get("queries", ["новости"]):
        fetched = fetch_everything(
            q=query,
            from_dt=from_dt,
            page_limit=config.get("page_limit", 5)
        )
        total += fetched
        logging.info("Fetched %d articles for query: %s", fetched, query)
    
    logging.info("Done, total fetched: %d", total)