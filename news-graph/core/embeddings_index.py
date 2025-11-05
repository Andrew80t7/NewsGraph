import json, pickle
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

MSG_FILE = "data/messages.json"
EMB_FILE = "data/embs.npy"
META_FILE = "data/meta.pkl"
FAISS_FILE = "data/faiss.index"
MODEL_NAME = "all-mpnet-base-v2"


def load_messages():
    with open(MSG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    msgs = load_messages()
    texts = []
    meta = []
    for m in msgs:
        text = (m.get("text") or "").strip()
        if not text:
            continue
        texts.append(text)
        meta.append(m)
    if not texts:
        print("No texts found")
        return

    model = SentenceTransformer(MODEL_NAME)

    embs = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)
    faiss.normalize_L2(embs)

    np.save(EMB_FILE, embs)
    with open(META_FILE, "wb") as f:
        pickle.dump(meta, f)

    # build index
    d = embs.shape[1]
    idx = faiss.IndexFlatIP(d)
    idx.add(embs)
    faiss.write_index(idx, FAISS_FILE)
    print("Saved:", EMB_FILE, META_FILE, FAISS_FILE)


if __name__ == "__main__":
    main()
