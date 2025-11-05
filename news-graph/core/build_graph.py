# build_graph.py
import faiss
import pickle
import numpy as np
import networkx as nx
from datetime import datetime
from sklearn.cluster import DBSCAN
import hdbscan

EMB_FILE = "data/embs.npy"
META_FILE = "data/meta.pkl"
FAISS_FILE = "data/faiss.index"
OUT_GRAPH = "data/graph.gpickle"

SIM_THRESH = 0.78


def load():
    embs = np.load(EMB_FILE)
    with open(META_FILE, "rb") as f:
        meta = pickle.load(f)
    idx = faiss.read_index(FAISS_FILE)
    return embs, meta, idx


def save_graph(G, filename):
    """Универсальное сохранение графа"""
    try:
        # Пробуем стандартный метод
        nx.write_gpickle(G, filename)
        print(f"Graph saved using nx.write_gpickle")
    except AttributeError:
        # Альтернативный метод
        with open(filename, 'wb') as f:
            pickle.dump(G, f, pickle.HIGHEST_PROTOCOL)
        print(f"Graph saved using pickle.dump")


def build_graph():
    embs, meta, idx = load()
    n = embs.shape[0]
    G = nx.DiGraph()

    # add nodes
    for i, m in enumerate(meta):
        G.add_node(i, **{
            "id": m["id"],
            "channel": m["channel"],
            "channel_id": m["channel_id"],
            "date": m["date"],
            "text_snippet": (m["text"][:200] + "...") if len(m["text"]) > 200 else m["text"],
            "full_text": m["text"]  # сохраняем полный текст
        })

    # find edges
    k = 10
    D, I = idx.search(embs, k + 1)

    for i in range(n):
        for j_idx, score in zip(I[i], D[i]):
            if j_idx == -1 or j_idx == i:
                continue
            sim = float(score)
            if sim < SIM_THRESH:
                continue

            try:
                t_i = datetime.fromisoformat(meta[i]["date"].replace('Z', '+00:00'))
                t_j = datetime.fromisoformat(meta[j_idx]["date"].replace('Z', '+00:00'))
            except Exception:
                t_i = t_j = None

            if t_i and t_j:
                if t_i <= t_j:
                    src, dst = i, j_idx
                else:
                    src, dst = j_idx, i
            else:
                src, dst = i, j_idx

            if G.has_edge(src, dst):
                G[src][dst]["weight"] = max(G[src][dst]["weight"], sim)
                G[src][dst]["count"] += 1
            else:
                G.add_edge(src, dst, weight=sim, count=1)

    # Clustering
    try:
        clusterer = hdbscan.HDBSCAN(min_cluster_size=3, metric='euclidean')
        clusters = clusterer.fit_predict(embs)
    except Exception as e:
        print(f"HDBSCAN failed: {e}, falling back to DBSCAN")
        clusters = DBSCAN(eps=0.3, min_samples=3, metric='cosine').fit_predict(embs)

    for i, c in enumerate(clusters):
        G.nodes[i]["cluster"] = int(c)

    cluster_sources = {}
    for i in range(n):
        c = G.nodes[i]["cluster"]
        if c == -1:
            continue
        dt = G.nodes[i].get("date")
        try:
            t = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except Exception:
            t = None
        if c not in cluster_sources or (t and cluster_sources[c][0] and t < cluster_sources[c][0]):
            cluster_sources[c] = (t, i)

    for c, (t, idxnode) in cluster_sources.items():
        if idxnode is not None:
            G.nodes[idxnode]["is_cluster_source"] = True

    # save graph
    save_graph(G, OUT_GRAPH)

    print(f"Graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print(f"Clusters found: {len(set(clusters)) - (1 if -1 in clusters else 0)}")

    return G


if __name__ == "__main__":
    G = build_graph()