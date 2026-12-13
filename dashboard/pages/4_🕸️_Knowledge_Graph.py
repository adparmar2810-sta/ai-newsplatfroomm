import matplotlib

matplotlib.use("Agg")  # Streamlit ke liye safe backend
import matplotlib.pyplot as plt
import networkx as nx
import streamlit as st

from dashboard.utils.api_client import get_graph

st.set_page_config(page_title="Knowledge Graph", page_icon="🕸️", layout="wide")
st.title("🕸️ Knowledge Graph")
st.caption("Visualize connections between entities, topics, and articles")

LAYOUTS = ["spring", "circular", "kamada_kawai", "shell"]

for key, default in [
    ("graph_layout", "spring"),
    ("show_labels", True),
    ("node_size", 300),
    ("max_nodes", 150),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    st.header("🔧 Graph Settings")

    st.session_state.graph_layout = st.selectbox(
        "Layout", LAYOUTS, index=LAYOUTS.index(st.session_state.graph_layout)
    )
    st.session_state.show_labels = st.checkbox("Show Labels", value=st.session_state.show_labels)
    st.session_state.node_size = st.slider("Node Size", 100, 800, st.session_state.node_size, 50)
    st.session_state.max_nodes = st.slider(
        "Max nodes to draw", 20, 500, st.session_state.max_nodes, 10,
        help="Zyada nodes hone par graph unreadable aur slow ho jata hai. Top-connected nodes dikhte hain.",
    )

    st.divider()
    if st.button("🔄 Refresh Graph", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ------------------------------------------------------------------
# Load data
# ------------------------------------------------------------------
with st.spinner("Loading knowledge graph..."):
    try:
        graph_data = get_graph()
    except Exception as e:
        st.error("❌ Could not load graph: " + str(e))
        st.stop()

if not graph_data or not graph_data.get("nodes"):
    st.info("📭 No graph data available. Ingest articles first to build the knowledge graph.")
    st.stop()

nodes = graph_data.get("nodes", [])
# NetworkX ke naye versions "links" ki jagah "edges" bhejte hain – dono handle
links = graph_data.get("links") or graph_data.get("edges") or []


def end_id(x):
    if isinstance(x, dict):
        return x.get("id", x.get("name"))
    return x


@st.cache_data(show_spinner=False)
def build_graph(nodes, links):
    G = nx.Graph()
    for n in nodes:
        if isinstance(n, dict):
            nid = n.get("id", n.get("name", n.get("label")))
            ntype = str(n.get("type", n.get("group", "unknown"))).lower()
        else:
            nid, ntype = n, "unknown"
        if nid is None:
            continue
        G.add_node(str(nid), type=ntype)

    for link in links:
        s, t = end_id(link.get("source")), end_id(link.get("target"))
        if s is not None and t is not None:
            G.add_edge(str(s), str(t), weight=link.get("weight", 1))
    return G


G_full = build_graph(nodes, links)

# ------------------------------------------------------------------
# Statistics
# ------------------------------------------------------------------
st.subheader("📊 Graph Statistics")
n_nodes, n_edges = G_full.number_of_nodes(), G_full.number_of_edges()
cols = st.columns(4)
cols[0].metric("Nodes", n_nodes)
cols[1].metric("Edges", n_edges)
cols[2].metric("Density", str(round(nx.density(G_full), 3)) if n_nodes > 1 else "0")
cols[3].metric("Avg Degree", str(round(2 * n_edges / max(n_nodes, 1), 1)))

st.divider()

# ------------------------------------------------------------------
# Entity selector
# ------------------------------------------------------------------
entity_names = sorted(G_full.nodes())
selected_entity = st.selectbox("🔍 Search Entity", ["All"] + entity_names, index=0)


# ------------------------------------------------------------------
# Choose which sub-graph to draw
# ------------------------------------------------------------------
if selected_entity != "All":
    G = nx.ego_graph(G_full, selected_entity, radius=1)
    st.caption("Showing '" + selected_entity + "' and its direct connections.")
else:
    G = G_full
    if G.number_of_nodes() > st.session_state.max_nodes:
        top = sorted(G.degree, key=lambda x: x[1], reverse=True)[: st.session_state.max_nodes]
        G = G.subgraph([n for n, _ in top]).copy()
        st.caption(
            "Showing top " + str(st.session_state.max_nodes) + " most-connected nodes out of "
            + str(G_full.number_of_nodes()) + " (sidebar se limit badha sakte ho)."
        )


def compute_layout(G, name):
    try:
        if name == "circular":
            return nx.circular_layout(G)
        if name == "shell":
            return nx.shell_layout(G)
        if name == "kamada_kawai":
            return nx.kamada_kawai_layout(G)  # needs scipy
    except Exception:
        st.warning("⚠️ '" + name + "' layout failed (scipy missing?). Using spring layout.")
    return nx.spring_layout(G, iterations=50, seed=42)


# ------------------------------------------------------------------
# Draw
# ------------------------------------------------------------------
type_colors = {
    "person": "#FF6B6B",
    "organization": "#4ECDC4",
    "location": "#45B7D1",
    "topic": "#96CEB4",
    "article": "#FFEAA7",
}

if G.number_of_nodes() == 0:
    st.warning("No nodes to draw.")
else:
    pos = compute_layout(G, st.session_state.graph_layout)
    node_colors = [type_colors.get(G.nodes[n].get("type", "unknown"), "#888888") for n in G.nodes()]

    fig, ax = plt.subplots(figsize=(14, 10))
    nx.draw_networkx_nodes(G, pos, node_color=node_colors,
                           node_size=st.session_state.node_size, alpha=0.9, ax=ax)
    nx.draw_networkx_edges(G, pos, alpha=0.3, width=0.5, ax=ax)

    if st.session_state.show_labels:
        nx.draw_networkx_labels(G, pos, font_size=7, font_color="white", ax=ax)

    ax.set_facecolor("#1e1e1e")
    fig.patch.set_facecolor("#1e1e1e")
    ax.axis("off")

    legend_elements = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=10, label=t.title())
        for t, c in type_colors.items()
    ]
    ax.legend(handles=legend_elements, loc="upper right", facecolor="#2d2d2d",
              edgecolor="#444", labelcolor="white")

    st.pyplot(fig)
    plt.close(fig)

# ------------------------------------------------------------------
# Connections list
# ------------------------------------------------------------------
if selected_entity != "All":
    st.subheader("🔗 Connections for '" + selected_entity + "'")
    connected = sorted(G_full.neighbors(selected_entity))

    if connected:
        st.caption("Found **" + str(len(connected)) + "** connections")
        cols = st.columns(3)
        for i, conn in enumerate(connected[:30]):
            cols[i % 3].markdown("• **" + conn + "**")
        if len(connected) > 30:
            st.caption("... and " + str(len(connected) - 30) + " more")
    else:
        st.warning("No connections found for '" + selected_entity + "'")