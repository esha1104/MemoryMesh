
from services.graph_builder import (
    build_memory_graph,
    create_memory_graph_figure,
)


def sample_memories():
    return [
        {
            "memory_id": "m1",
            "entity": "Server A",
            "attribute": "Python version",
            "value": "3.14",
            "status": "current",
            "context": "Production",
            "confidence": 0.9,
        },
        {
            "memory_id": "m2",
            "entity": "Server A",
            "attribute": "Python version",
            "value": "3.12",
            "status": "historical",
            "context": "Production",
            "confidence": 0.8,
        },
        {
            "memory_id": "m3",
            "entity": "Server Z",
            "attribute": "Python version",
            "value": "3.12",
            "status": "current",
            "context": "Development",
            "confidence": 0.95,
        },
    ]


def sample_relations():
    return [
        {
            "relation_id": "r1",
            "source_memory_id": "m1",
            "target_memory_id": "m2",
            "relation_type": "supersedes",
            "description": "Version upgraded from 3.12 to 3.14",
        }
    ]


def test_graph_contains_all_memory_nodes():
    graph = build_memory_graph(sample_memories(), sample_relations())

    assert graph.number_of_nodes() == 3
    assert "m1" in graph
    assert "m2" in graph
    assert "m3" in graph


def test_graph_contains_relationship_edges():
    graph = build_memory_graph(sample_memories(), sample_relations())

    assert graph.number_of_edges() == 1
    assert graph.has_edge("m1", "m2")


def test_standalone_memory_is_preserved():
    graph = build_memory_graph(sample_memories(), sample_relations())

    assert "m3" in graph
    assert graph.degree("m3") == 0


def test_relationship_type_is_preserved():
    graph = build_memory_graph(sample_memories(), sample_relations())

    edge_data = list(graph.edges(data=True))[0][2]

    assert edge_data["relation_type"] == "supersedes"


def test_empty_graph_returns_figure():
    figure = create_memory_graph_figure([], [])

    assert figure is not None
    assert len(figure.layout.annotations) > 0


def test_graph_figure_is_created():
    figure = create_memory_graph_figure(
        sample_memories(),
        sample_relations(),
    )

    assert figure is not None
    assert len(figure.data) > 0
