
import math

import networkx as nx
import plotly.graph_objects as go


# ==========================================
# GRAPH CONFIGURATION
# ==========================================

STATUS_COLORS = {
    "current": "#2ECC71",
    "historical": "#95A5A6",
    "disputed": "#E74C3C",
    "rejected": "#7F8C8D",
}

RELATION_COLORS = {
    "supersedes": "#3498DB",
    "contradicts": "#E74C3C",
    "depends_on": "#9B59B6",
    "related_to": "#F39C12",
    "modifies": "#1ABC9C",
}


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def shorten_text(value, max_length=24):
    """Shorten labels for display without changing stored data."""

    value = str(value or "Unknown")

    if len(value) <= max_length:
        return value

    return value[:max_length - 3] + "..."


def get_node_label(data):
    """Generate readable labels for different memory types."""

    entity = shorten_text(data.get("entity", "Unknown"))
    value = shorten_text(data.get("value", "Unknown"))
    attribute = str(data.get("attribute", "")).lower()

    # Entity anchor nodes should not repeat the same value.
    if attribute == "entity" and entity.lower() == value.lower():
        return entity

    # Dependency nodes should clearly show the dependency.
    if attribute == "dependency":
        return f"{entity}<br>→ {value}"

    return f"{entity}<br>{value}"


def calculate_positions(graph):
    """Calculate well-spaced, deterministic graph positions."""

    node_count = graph.number_of_nodes()

    if node_count == 0:
        return {}

    layout_k = 3.0 / math.sqrt(max(node_count, 1))

    positions = nx.spring_layout(
        graph,
        seed=42,
        k=layout_k,
        iterations=300,
        scale=3.5,
        weight=None
    )

    return positions


# ==========================================
# BUILD MEMORY GRAPH
# ==========================================

def build_memory_graph(memories, relations):
    """
    Build a directed multigraph from memories and relationships.
    """

    graph = nx.MultiDiGraph()

    for memory in memories:
        memory_id = memory.get("memory_id")

        if memory_id is None:
            continue

        graph.add_node(memory_id, **memory)

    for index, relation in enumerate(relations):
        source = relation.get("source_memory_id")
        target = relation.get("target_memory_id")

        if source is None or target is None:
            continue

        if source not in graph or target not in graph:
            continue

        relation_key = relation.get(
            "relation_id",
            f"relation_{index}"
        )

        graph.add_edge(
            source,
            target,
            key=relation_key,
            **relation
        )

    return graph


# ==========================================
# CREATE PLOTLY GRAPH
# ==========================================

def create_memory_graph_figure(memories, relations):
    """Create an interactive MemoryMesh relationship graph."""

    graph = build_memory_graph(memories, relations)

    figure = go.Figure()

    node_count = graph.number_of_nodes()

    # ======================================
    # EMPTY GRAPH
    # ======================================

    if node_count == 0:
        figure.add_annotation(
            text="No memories available to visualize.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=16)
        )

        figure.update_layout(
            title="MemoryMesh Relationship Graph",
            template="plotly_dark",
            height=600
        )

        return figure

    # ======================================
    # NODE POSITIONS
    # ======================================

    positions = calculate_positions(graph)

    graph_height = min(
        1400,
        max(750, 650 + node_count * 28)
    )

    edge_annotations = []

    # ======================================
    # DRAW RELATIONSHIP EDGES
    # ======================================

    for source, target, key, data in graph.edges(
        keys=True,
        data=True
    ):
        x0, y0 = positions[source]
        x1, y1 = positions[target]

        relation_type = data.get(
            "relation_type",
            "related_to"
        )

        edge_color = RELATION_COLORS.get(
            relation_type,
            "#BDC3C7"
        )

        description = data.get("description") or "No description"

        # Draw edge with hover information.
        figure.add_trace(
            go.Scatter(
                x=[x0, x1],
                y=[y0, y1],
                mode="lines",
                line=dict(
                    width=2,
                    color=edge_color
                ),
                text=[
                    (
                        f"<b>{relation_type}</b><br>"
                        f"{description}<br>"
                        f"Source memory: {source}<br>"
                        f"Target memory: {target}"
                    )
                ] * 2,
                hoverinfo="text",
                showlegend=False
            )
        )

        # Add directional arrow.
        edge_annotations.append(
            dict(
                x=x1,
                y=y1,
                ax=x0,
                ay=y0,
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                showarrow=True,
                arrowhead=3,
                arrowsize=1.1,
                arrowwidth=1.5,
                arrowcolor=edge_color,
                text=""
            )
        )

    # ======================================
    # DRAW MEMORY NODES
    # ======================================

    node_x = []
    node_y = []
    node_text = []
    node_hover = []
    node_colors = []

    for node_id, data in graph.nodes(data=True):
        x, y = positions[node_id]

        entity = data.get("entity", "Unknown")
        attribute = data.get("attribute", "Unknown")
        value = data.get("value", "Unknown")
        status = data.get("status", "unknown")
        context = data.get("context") or "Not specified"
        confidence = data.get("confidence", "Not specified")
        source = data.get("source") or "Not specified"
        source_type = data.get("source_type") or "Not specified"

        node_x.append(x)
        node_y.append(y)

        node_text.append(get_node_label(data))

        node_colors.append(
            STATUS_COLORS.get(status, "#3498DB")
        )

        node_hover.append(
            f"<b>{entity}</b><br>"
            f"Attribute: {attribute}<br>"
            f"Value: {value}<br>"
            f"Status: {status}<br>"
            f"Context: {context}<br>"
            f"Confidence: {confidence}<br>"
            f"Source: {source}<br>"
            f"Source type: {source_type}<br>"
            f"Memory ID: {node_id}"
        )

    figure.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_text,
            textposition="top center",
            textfont=dict(
                size=11,
                color="#FFFFFF"
            ),
            hovertext=node_hover,
            hoverinfo="text",
            marker=dict(
                size=27,
                color=node_colors,
                line=dict(
                    width=2,
                    color="#FFFFFF"
                )
            ),
            showlegend=False
        )
    )

    # ======================================
    # STATUS LEGEND
    # ======================================

    for status, color in STATUS_COLORS.items():
        figure.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker=dict(
                    size=10,
                    color=color
                ),
                name=f"{status.title()} memory",
                hoverinfo="skip",
                showlegend=True
            )
        )

    # ======================================
    # RELATIONSHIP LEGEND
    # ======================================

    for relation_type, color in RELATION_COLORS.items():
        figure.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="lines",
                line=dict(
                    width=3,
                    color=color
                ),
                name=relation_type.replace("_", " ").title(),
                hoverinfo="skip",
                showlegend=True
            )
        )

    # ======================================
    # FINAL LAYOUT
    # ======================================

    figure.update_layout(
        title={
            "text": "MemoryMesh Relationship Graph",
            "x": 0.5,
            "xanchor": "center"
        },
        template="plotly_dark",
        height=graph_height,
        hovermode="closest",
        margin=dict(
            b=80,
            l=60,
            r=60,
            t=100
        ),
        annotations=edge_annotations,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.12,
            xanchor="center",
            x=0.5,
            font=dict(size=10)
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            showline=False,
            scaleanchor="y"
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            showline=False
        ),
        plot_bgcolor="#0B1020",
        paper_bgcolor="#0B1020"
    )

    return figure
