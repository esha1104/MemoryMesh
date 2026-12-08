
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


@pytest.fixture
def dependency_memories(monkeypatch):
    """Provide a stored dependency for retrieval tests."""

    memories = [
        {
            "memory_id": 10,
            "entity": "Project Atlas",
            "attribute": "Dependency",
            "value": "PostgreSQL",
            "context": None,
            "status": "current",
            "valid_from": "2026-12-08",
            "valid_to": None,
            "recorded_at": "2026-12-08",
            "confidence": 0.75,
            "source": "Project Atlas depends on PostgreSQL.",
            "source_type": "user_statement",
        },
        {
            "memory_id": 11,
            "entity": "PostgreSQL",
            "attribute": "Entity",
            "value": "PostgreSQL",
            "context": None,
            "status": "current",
            "valid_from": "2026-12-08",
            "valid_to": None,
            "recorded_at": "2026-12-08",
            "confidence": 0.75,
            "source": "Entity anchor",
            "source_type": "user_statement",
        },
    ]

    monkeypatch.setattr(
        retrieval,
        "get_all_memories",
        lambda: memories,
    )
    monkeypatch.setattr(
        retrieval,
        "get_memory_relations",
        lambda: [],
    )
    monkeypatch.setattr(
        retrieval,
        "get_decision_history",
        lambda: [],
    )

    return memories


# ==========================================
# EXISTING RETRIEVAL TESTS
# ==========================================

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


# ==========================================
# NEW DEPENDENCY RETRIEVAL TESTS
# ==========================================

def test_retrieves_dependency_using_depend_on_wording(
    dependency_memories
):
    result = retrieval.answer_question(
        "What does Project Atlas depend on?"
    )

    assert "Project Atlas" in result["answer"]
    assert "PostgreSQL" in result["answer"]

    assert any(
        item["entity"] == "Project Atlas"
        and item["attribute"] == "Dependency"
        and item["value"] == "PostgreSQL"
        and item["status"] == "current"
        for item in result["evidence"]
    )


def test_retrieves_dependency_using_dependencies_wording(
    dependency_memories
):
    result = retrieval.answer_question(
        "What dependencies does Project Atlas have?"
    )

    assert "Project Atlas" in result["answer"]
    assert "PostgreSQL" in result["answer"]

    assert any(
        item["attribute"] == "Dependency"
        and item["value"] == "PostgreSQL"
        for item in result["evidence"]
    )


def test_dependency_retrieval_returns_supporting_evidence(
    dependency_memories
):
    result = retrieval.answer_question(
        "Tell me what Project Atlas relies on."
    )

    assert "PostgreSQL" in result["answer"]
    assert len(result["evidence"]) == 1

    evidence = result["evidence"][0]

    assert evidence["memory_id"] == 10
    assert evidence["entity"] == "Project Atlas"
    assert evidence["attribute"] == "Dependency"
    assert evidence["value"] == "PostgreSQL"
    assert evidence["confidence"] == 0.75


def test_missing_dependency_is_not_invented(monkeypatch):
    """Do not return a dependency when no dependency is stored."""

    memories = [
        {
            "memory_id": 20,
            "entity": "Project Nova",
            "attribute": "Technology",
            "value": "Python",
            "context": None,
            "status": "current",
            "valid_from": "2026-12-08",
            "recorded_at": "2026-12-08",
            "confidence": 0.9,
            "source": "test",
            "source_type": "manual",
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
        lambda: [],
    )
    monkeypatch.setattr(
        retrieval,
        "get_decision_history",
        lambda: [],
    )

    result = retrieval.answer_question(
        "What does Project Nova depend on?"
    )

    assert "No stored Dependency information" in result["answer"]
    assert result["evidence"] == []

def test_retrieves_multiple_dependencies(dependency_memories):
    """Retrieve all current dependencies for one entity."""

    dependency_memories.append({
        "memory_id": 12,
        "entity": "Project Atlas",
        "attribute": "Dependency",
        "value": "Redis",
        "context": None,
        "status": "current",
        "valid_from": "2026-12-08",
        "valid_to": None,
        "recorded_at": "2026-12-08",
        "confidence": 0.75,
        "source": "Project Atlas depends on Redis.",
        "source_type": "user_statement",
    })

    result = retrieval.answer_question(
        "What does Project Atlas depend on?"
    )

    assert "PostgreSQL" in result["answer"]
    assert "Redis" in result["answer"]

    dependency_values = {
        item["value"]
        for item in result["evidence"]
        if item["attribute"] == "Dependency"
    }

    assert dependency_values == {"PostgreSQL", "Redis"}
    assert len(result["evidence"]) == 2