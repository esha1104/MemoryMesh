
import pytest

import services.retrieval as retrieval


@pytest.fixture
def sample_memories(monkeypatch):
    """Provide isolated sample records for retrieval tests."""

    memories = [
        {
            "memory_id": 1,
            "entity": "Server A",
            "attribute": "Python version",
            "value": "3.10",
            "context": None,
            "status": "historical",
            "valid_from": "2025-01-01",
            "recorded_at": "2025-01-01",
            "confidence": 0.9,
            "source": "test",
            "source_type": "manual",
        },
        {
            "memory_id": 2,
            "entity": "Server A",
            "attribute": "Python version",
            "value": "3.12",
            "context": None,
            "status": "current",
            "valid_from": "2025-06-01",
            "recorded_at": "2025-06-01",
            "confidence": 0.9,
            "source": "test",
            "source_type": "manual",
        },
        {
            "memory_id": 3,
            "entity": "Server A",
            "attribute": "Python version",
            "value": "3.11",
            "context": None,
            "status": "disputed",
            "valid_from": "2025-07-01",
            "recorded_at": "2025-07-01",
            "confidence": 0.8,
            "source": "test",
            "source_type": "manual",
        },
    ]

    relations = [
        {
            "relation_id": 1,
            "source_memory_id": 2,
            "target_memory_id": 1,
            "relation_type": "supersedes",
            "description": "Server A was upgraded to Python 3.12.",
        }
    ]

    decisions = [
        {
            "decision_id": 1,
            "memory_id": 2,
            "decision": "replace",
            "reason": "The server was migrated to Python 3.12.",
            "confidence": 0.9,
        }
    ]

    monkeypatch.setattr(
        retrieval,
        "get_all_memories",
        lambda: memories,
    )
    monkeypatch.setattr(
        retrieval,
        "get_memory_relations",
        lambda: relations,
    )
    monkeypatch.setattr(
        retrieval,
        "get_decision_history",
        lambda: decisions,
    )

    return memories


def test_retrieves_current_python_version(sample_memories):
    result = retrieval.answer_question(
        "What Python version does Server A currently use?"
    )

    assert "3.12" in result["answer"]
    assert any(
        item["value"] == "3.12" and item["status"] == "current"
        for item in result["evidence"]
    )


def test_retrieves_historical_python_version(sample_memories):
    result = retrieval.answer_question(
        "What Python version did Server A use previously?"
    )

    assert "3.10" in result["answer"]
    assert any(
        item["value"] == "3.10" and item["status"] == "historical"
        for item in result["evidence"]
    )


def test_identifies_disputed_memories(sample_memories):
    result = retrieval.answer_question(
        "Are there any disputed memories about Server A?"
    )

    assert "disputed" in result["answer"].lower()
    assert any(
        item["value"] == "3.11" and item["status"] == "disputed"
        for item in result["evidence"]
    )


def test_explains_why_python_version_was_replaced(sample_memories):
    result = retrieval.answer_question(
        "Why was the Python version of Server A replaced?"
    )

    assert "3.10" in result["answer"]
    assert "3.12" in result["answer"]
    assert "migrated to Python 3.12" in result["answer"]

    assert len(result["evidence"]) > 0
    assert len(result["decision_evidence"]) > 0
