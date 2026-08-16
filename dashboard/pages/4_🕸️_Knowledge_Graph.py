import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
from dashboard.utils.api_client import get_graph

st.set_page_config(page_title="Knowledge Graph", page_icon="🕸️", layout="wide")
st.title("🕸️ Knowledge Graph")
st.caption("Visualize connections between entities, topics, and articles")

for key, default in [
    ("graph_layout", "spring"),
    ("show_labels", True),
    ("node_size", 300),
]:
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("🔧 Graph Settings")

    st.session_state.graph_layout = st.selectbox(
        "Layout",
        ["spring", "circular", "kamada_kawai", "shell"],
        index=["spring", "circular", "kamada_kawai", "shell"].index(st.session_state.graph_layout)
    )

    st.session_state.show_labels = st.checkbox("Show Labels", value=st.session_state.show_labels)
    st.session_state.node_size = st.slider("Node Size", 100, 800, st.session_state.node_size, 50)

    st.divider()
    if st.button("🔄 Refresh Graph", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

with st.spinner("Loading knowledge graph..."):
    graph_data = get_graph()

if not graph_data or not graph_data.get("nodes"):
    st.info("📭 No graph data available. Ingest articles first to build the knowledge graph.")
    st.stop()

nodes = graph_data.get("nodes", [])
links = graph_data.get("links", [])

st.subheader("📊 Graph Statistics")
cols = st.columns(4)
cols[0].metric("Nodes", len(nodes))
cols[1].metric("Edges", len(links))
cols[2].metric("Density", str(round(len(links) / max(len(nodes) * (len(nodes) - 1) / 2, 1), 3)))
cols[3].metric("Avg Degree", str(round(2 * len(links) / max(len(nodes), 1), 1)))

st.divider()

entity_names = [n.get("id", n.get("name", "Unknown")) for n in nodes]
col1, col2 = st.columns([2, 1])
with col1:
    selected_entity = st.selectbox("🔍 Search Entity", ["All"] + sorted(entity_names), index=0)
with col2:
    if st.button("🔎 Find Connections", use_container_width=True):
        st.session_state.show_entity = selected_entity

if st.button("🌐 Load Full Graph", use_container_width=True, type="primary"):
    with st.spinner("Rendering graph..."):
        G = nx.Graph()

        for node in nodes:
            node_id = node.get("id", node.get("name", "unknown"))
            node_type = node.get("type", "unknown")
            G.add_node(node_id, type=node_type)

        for link in links:
            source = link.get("source")
            target = link.get("target")
            if source and target:
                G.add_edge(source, target, weight=link.get("weight", 1))

        layout_func = {
            "spring": nx.spring_layout,
            "circular": nx.circular_layout,
            "kamada_kawai": nx.kamada_kawai_layout,
            "shell": nx.shell_layout,
        }.get(st.session_state.graph_layout, nx.spring_layout)

        pos = layout_func(G, k=2, iterations=50)

        type_colors = {
            "person": "#FF6B6B",
            "organization": "#4ECDC4",
            "location": "#45B7D1",
            "topic": "#96CEB4",
            "article": "#FFEAA7",
        }
        node_colors = [type_colors.get(G.nodes[n].get("type", "unknown"), "#888") for n in G.nodes()]

        fig, ax = plt.subplots(figsize=(16, 12))
        nx.draw_networkx_nodes(G, pos, node_color=node_colors,
                               node_size=st.session_state.node_size, alpha=0.9, ax=ax)
        nx.draw_networkx_edges(G, pos, alpha=0.3, width=0.5, ax=ax)

        if st.session_state.show_labels:
            nx.draw_networkx_labels(G, pos, font_size=7, font_color="white", ax=ax)

        ax.set_facecolor("#1e1e1e")
        fig.patch.set_facecolor("#1e1e1e")
        ax.axis("off")

        legend_elements = [plt.Line2D([0], [0], marker='o', color='w', markerfacecolor=c,
                                       markersize=10, label=t.title())
                          for t, c in type_colors.items()]
        ax.legend(handles=legend_elements, loc='upper right', facecolor='#2d2d2d',
                  edgecolor='#444', labelcolor='white')

        st.pyplot(fig)

if selected_entity != "All":
    st.subheader("🔗 Connections for '" + selected_entity + "'")

    connected = []
    for link in links:
        if link.get("source") == selected_entity:
            connected.append(link.get("target"))
        elif link.get("target") == selected_entity:
            connected.append(link.get("source"))

    if connected:
        st.caption("Found **" + str(len(connected)) + "** connections")
        cols = st.columns(min(len(connected), 6))
        for i, conn in enumerate(connected[:12]):
            cols[i % 6].markdown("• **" + conn + "**")
        if len(connected) > 12:
            st.caption("... and " + str(len(connected) - 12) + " more")
    else:
        st.warning("No connections found for '" + selected_entity + "'")