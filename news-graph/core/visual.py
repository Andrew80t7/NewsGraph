# visual_plotly.py
import pickle, networkx as nx
import plotly.graph_objects as go
from pathlib import Path

GPATH = Path("data/graph.gpickle")
OUT_HTML = Path("data/graph_plotly.html")

with open(GPATH, "rb") as f:
    G = pickle.load(f)

WEIGHT_THRESH = 0.78
edges_keep = [(u,v) for u,v,d in G.edges(data=True) if d.get("weight",0) >= WEIGHT_THRESH]
G = G.edge_subgraph(edges_keep).copy()

MAX_NODES = 1000
if G.number_of_nodes() > MAX_NODES:
    top = sorted(G.nodes(), key=lambda n: G.degree(n), reverse=True)[:MAX_NODES]
    G = G.subgraph(top).copy()

pos = nx.spring_layout(G, seed=42, k=0.5)


edge_x, edge_y = [], []
for u,v in G.edges():
    x0,y0 = pos[u]; x1,y1 = pos[v]
    edge_x += [x0, x1, None]; edge_y += [y0, y1, None]
edge_trace = go.Scatter(
    x=edge_x, y=edge_y,
    line=dict(width=0.5, color='#888'),
    hoverinfo='none',
    mode='lines'
)

# nodes
node_x, node_y, node_text, node_size = [], [], [], []
for n, d in G.nodes(data=True):
    x,y = pos[n]
    node_x.append(x); node_y.append(y)
    txt = f"ID: {d.get('id','')}<br>Date: {d.get('date','')}<br>Cluster: {d.get('cluster','')}<br>{d.get('text_snippet','')}"
    node_text.append(txt)
    node_size.append(6 + G.degree(n) * 2)

node_trace = go.Scatter(
    x=node_x, y=node_y,
    mode='markers',
    hoverinfo='text',
    text=node_text,
    marker=dict(
        showscale=False,
        size=node_size,
        line_width=0.5
    )
)

fig = go.Figure(data=[edge_trace, node_trace],
                layout=go.Layout(
                    title=f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges (filtered)",
                    showlegend=False,
                    hovermode='closest',
                    margin=dict(b=20,l=5,r=5,t=40)
                ))


fig.write_html(str(OUT_HTML), include_plotlyjs='cdn')
print("Saved interactive plotly HTML to", OUT_HTML)
