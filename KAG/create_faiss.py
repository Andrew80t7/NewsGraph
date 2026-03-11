#!/usr/bin/env python3
import numpy as np, os
from pathlib import Path
EMB_FILE=Path("KAG/kag_embs.npy")
FAISS_FILE=Path("KAG/kag.faiss")
try:
    import faiss
except Exception as e:
    print("faiss not available:", e); raise SystemExit(1)
embs = np.load(EMB_FILE)
import faiss
faiss.normalize_L2(embs)
d = embs.shape[1]
idx = faiss.IndexFlatIP(d)
idx.add(embs)
faiss.write_index(idx, str(FAISS_FILE))
print("FAISS index written:", FAISS_FILE)
