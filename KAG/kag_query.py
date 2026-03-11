#!/usr/bin/env python3
import os, json, argparse, pickle
import numpy as np
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
EMB_FILE = CURRENT_DIR / "kag_embs.npy"
META_FILE = CURRENT_DIR / "kag_meta.json" # Сюда мы скопировали .pkl

def load_meta(path):
    """Умная загрузка: пробуем JSON, если не выходит — Pickle"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        with open(path, "rb") as f:
            return pickle.load(f)

def query_system(q, topk=5):
    if not EMB_FILE.exists() or not META_FILE.exists():
        print(f"❌ Ошибка: Файлы не найдены в {CURRENT_DIR}")
        return []

    embs = np.load(EMB_FILE)
    meta = load_meta(META_FILE)
    
    print(f"🔍 Загружено векторов: {len(embs)}, метаданных: {len(meta)}")

    # Генерация случайного вектора запроса (пока что заглушка)
    qemb = np.random.randn(embs.shape[1]).astype("float32")
    qemb /= (np.linalg.norm(qemb) + 1e-12)

    # Поиск (косинусное сходство)
    sims = (embs @ qemb).flatten()
    idxs = np.argsort(-sims)[:topk]
    
    return [{"score": float(sims[i]), "meta": meta[i]} for i in idxs]

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("query", nargs="+")
    args = p.parse_args()
    q = " ".join(args.query)

    print(f"--- Выполнение запроса: '{q}' ---")
    results = query_system(q)

    if not results:
        print("Ничего не найдено.")
    else:
        for r in results:
            # Пытаемся достать текст или заголовок из разных форматов метаданных
            m = r['meta']
            title = m.get('title') or m.get('text_snippet') or m.get('text', 'Без названия')
            source = m.get('source', m.get('channel', 'Неизвестно'))
            
            print(f"⭐ [Score: {r['score']:.4f}] {title[:100]}...")
            print(f"   Источник: {source}")
            print("-" * 20)