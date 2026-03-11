#!/usr/bin/env python3
import os
import sys
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.append(str(root))

from news_graph.core.embeddings_index import main as run_embeddings
from news_graph.core.build_graph import build_graph

def prepare_messages():
    """Конвертирует сырые .jsonl файлы в один messages.json для core"""
    raw_dir = root / "data/raw/news"
    core_data_dir = root / "news-graph" / "core" / "data"
    core_data_dir.mkdir(parents=True, exist_ok=True)
    
    messages = []
    print(f"Reading news from {raw_dir}...")
    
    for file in raw_dir.glob("*.jsonl"):
        with open(file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    art = json.loads(line)
                    # Приводим к формату, который ожидает твой core
                    messages.append({
                        "id": art.get("_url_hash"),
                        "text": (art.get("title", "") + " " + art.get("content", "")).strip(),
                        "channel": (art.get("source") or {}).get("name"),
                        "channel_id": (art.get("source") or {}).get("id"),
                        "date": art.get("publishedAt") or art.get("published_at")
                    })
    
    output_path = core_data_dir / "messages.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"Prepared {len(messages)} messages in {output_path}")

if __name__ == "__main__":
    # 1. Готовим данные
    prepare_messages()
    
    # 2. Переходим в папку ядра, так как пути там относительные (data/...)
    os.chdir(root / "news-graph" / "core")
    
    print("--- Starting Embeddings Generation ---")
    run_embeddings()
    
    print("--- Building Graph ---")
    build_graph()
    
    print("Done! Graph and Index are ready in news-graph/core/data/")