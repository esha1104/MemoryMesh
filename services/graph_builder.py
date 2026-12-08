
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

def shorten_text(value, max_length=22):
    """Shorten long graph labels without changing stored data."""

    value = str(value or "Unknown")

    if len(value) <= max_length:
        return value

    return value[:max_length - 3] + "..."


def get_node_label(data):
    """Create a compact label for a memory node."""

    entity = shorten_text(data.get("entity", "Unknown"))
    value = shorten_text(data.get("value", "Unknown"))

    return f"{entity}<br>{value}"


# ==========================================
# BUILD MEMORY GRAPH
# ==========================================

def build_memory_graph(memories, relations):
    """
    Build a directed multigraph from memories and relationships.

    MultiDiGraph supports multiple relationships
    between the same pair of memory nodes.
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
    """
    Create an interactive and readable Plotly
    visualization of the MemoryMesh memory graph.
    """

    graph = build_memory_graph(memories, relations)

    figure = go.Figure()

    node_count = graph.number_of_nodes()
    edge_count = graph.number_of_edges()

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
    # CALCULATE NODE POSITIONS
    # ======================================

    layout_k = 2.0 / math.sqrt(max(node_count, 1))

    positions = nx.spring_layout(
        graph,
        seed=42,
        k=layout_k,
        iterations=150,
        scale=2
    )

    # Dynamic height for larger graphs.
    graph_height = min(
        1200,
        max(650, 500 + node_count * 25)
    )

    # ======================================
    # DRAW RELATIONSHIP EDGES
    # ======================================

    edge_annotations = []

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

        description = data.get("description") or ""

        # Draw relationship line.
        figure.add_trace(
            go.Scatter(
                x=[x0, x1],
                y=[y0, y1],
                mode="lines",
                line=dict(
                    width=2,
                    color=edge_color
                ),
                hoverinfo="text",
                text=[
                    f"<b>{relation_type}</b><br>"
                    f"{description}<br>"
                    f"Source: {source}<br>"
                    f"Target: {target}"
                ] * 2,
                showlegend=False
            )
        )

        # Add directional arrow without a text label.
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
                arrowsize=1.2,
                arrowwidth=1.5,
                arrowcolor=edge_color,
                text=""
            )
        )

        # Place relationship label near the midpoint.
        midpoint_x = (x0 + x1) / 2
        midpoint_y = (y0 + y1) / 2

        dx = x1 - x0
        dy = y1 - y0

        distance = math.sqrt(dx * dx + dy * dy)

        if distance > 0:
            offset_x = -dy / distance * 0.045
            offset_y = dx / distance * 0.045
        else:
            offset_x = 0
            offset_y = 0

        edge_annotations.append(
            dict(
                x=midpoint_x + offset_x,
                y=midpoint_y + offset_y,
                xref="x",
                yref="y",
                text=relation_type,
                showarrow=False,
                font=dict(
                    size=9,
                    color=edge_color
                ),
                bgcolor="rgba(15,20,35,0.85)",
                borderpad=3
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

        node_x.append(x)
        node_y.append(y)

        # Compact visible label.
        node_text.append(get_node_label(data))

        node_colors.append(
            STATUS_COLORS.get(status, "#3498DB")
        )

        # Detailed information on hover.
        node_hover.append(
            f"<b>{entity}</b><br>"
            f"Attribute: {attribute}<br>"
            f"Value: {value}<br>"
            f"Status: {status}<br>"
            f"Context: {context}<br>"
            f"Confidence: {confidence}<br>"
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
                size=10,
                color="#FFFFFF"
            ),
            hovertext=node_hover,
            hoverinfo="text",
            marker=dict(
                size=25,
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
    # GRAPH LAYOUT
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
            b=60,
            l=50,
            r=50,
            t=80
        ),
        annotations=edge_annotations,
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
