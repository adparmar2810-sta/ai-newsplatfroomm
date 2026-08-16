import spacy
import networkx as nx
import json
import os
from sqlalchemy.orm import Session
from app.models import Article

nlp = spacy.load("en_core_web_sm")

GRAPH_FILE = "data/knowledge_graph.json"

# Entity types we care about for news
RELEVANT_LABELS = {"PERSON", "ORG", "GPE", "NORP", "EVENT", "LOC"}


def extract_entities(text: str):
    doc = nlp(text)
    entities = []
    for ent in doc.ents:
        if ent.label_ in RELEVANT_LABELS:
            entities.append((ent.text.strip(), ent.label_))
    return entities


def build_graph_from_articles(db: Session, limit: int = 200):
    """Extract entities from articles and build a co-occurrence graph."""
    articles = db.query(Article).order_by(Article.id.desc()).limit(limit).all()
    G = nx.Graph()

    for article in articles:
        text = f"{article.title}. {article.summary or ''}"
        entities = extract_entities(text)
        unique_entities = list(set([e[0] for e in entities]))

        # Add nodes
        for ent_text, ent_label in entities:
            if not G.has_node(ent_text):
                G.add_node(ent_text, label=ent_label, count=0)
            G.nodes[ent_text]["count"] += 1

        # Add edges between entities that co-occur in the same article
        for i in range(len(unique_entities)):
            for j in range(i + 1, len(unique_entities)):
                a, b = unique_entities[i], unique_entities[j]
                if G.has_edge(a, b):
                    G[a][b]["weight"] += 1
                else:
                    G.add_edge(a, b, weight=1, articles=[])
                G[a][b]["articles"].append(article.id)

    os.makedirs("data", exist_ok=True)
    data = nx.node_link_data(G)
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
    }


def get_graph():
    if not os.path.exists(GRAPH_FILE):
        return {"nodes": [], "links": []}
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_entity_connections(entity_name: str):
    """Get all entities connected to a given entity, and which articles link them."""
    if not os.path.exists(GRAPH_FILE):
        return {"entity": entity_name, "connections": []}

    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    G = nx.node_link_graph(data)
    if entity_name not in G:
        return {"entity": entity_name, "connections": []}

    connections = []
    for neighbor in G.neighbors(entity_name):
        edge_data = G[entity_name][neighbor]
        connections.append({
            "entity": neighbor,
            "label": G.nodes[neighbor].get("label"),
            "weight": edge_data.get("weight"),
            "articles": edge_data.get("articles"),
        })

    connections.sort(key=lambda x: x["weight"], reverse=True)
    return {"entity": entity_name, "connections": connections}