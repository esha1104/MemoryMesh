
import pytest

from core.memory_extractor import extract_memory
from core.conflict_detector import detect_conflict


def make_existing(value, context, status="current"):
    return {
        "entity": "Riya",
        "attribute": "Technology",
        "value": value,
        "context": context,
        "status": status
    }


@pytest.fixture
def extracted_memories():
    statements = [
        "Riya uses Python for her college project.",
        "Riya uses Java for her internship.",
        "Riya uses Python for her internship."
    ]

    memories = []

    for statement in statements:
        memory = extract_memory(statement)

        assert memory is not None
        assert memory["context"] is not None

        memories.append(memory)

    return memories


def test_context_extraction(extracted_memories):
    assert len(extracted_memories) == 3

    assert extracted_memories[0]["context"] == "college project"
    assert extracted_memories[1]["context"] == "internship"
    assert extracted_memories[2]["context"] == "internship"


def test_new_memory_detection(extracted_memories):
    result = detect_conflict(extracted_memories[0], [])

    assert result["type"] == "NEW"


def test_different_contexts_coexist(extracted_memories):
    existing = make_existing("Python", "college project")

    result = detect_conflict(
        extracted_memories[1],
        [existing]
    )

    assert result["type"] == "COEXIST"


def test_same_context_different_values_contradict(extracted_memories):
    existing = make_existing("Java", "internship")

    result = detect_conflict(
        extracted_memories[2],
        [existing]
    )

    assert result["type"] == "CONTRADICTION"


def test_exact_duplicate_detection(extracted_memories):
    existing = make_existing("Python", "college project")

    result = detect_conflict(
        extracted_memories[0],
        [existing]
    )

    assert result["type"] == "DUPLICATE"
