
import pytest

from core.memory_extractor import extract_memory
from core.memory_matcher import find_matching_memories
from core.conflict_detector import detect_conflict
from core.temporal_reasoner import (
    analyze_temporal_validity,
    compare_temporal_validity
)


TEST_CASES = [
    "Server A uses Python 3.10.",
    "Server A has migrated to Python 3.13.",
    "Server A uses Python 3.11.",
    "Server C uses Python 3.12."
]


@pytest.mark.parametrize("sentence", TEST_CASES)
def test_memory_extraction(sentence):
    memory = extract_memory(sentence)

    assert memory is not None
    assert isinstance(memory, dict)


def test_conflict_detection_with_no_existing_memories():
    memory = extract_memory("Server A uses Python 3.10.")

    assert memory is not None

    result = detect_conflict(memory, [])

    assert isinstance(result, dict)
    assert "type" in result
    assert "reason" in result
    assert "matched_memory" in result


def test_memory_matching_returns_list():
    memory = extract_memory("Server A uses Python 3.10.")

    assert memory is not None

    existing_memories = find_matching_memories(memory)

    assert isinstance(existing_memories, list)


def test_temporal_analysis_returns_result():
    memory = extract_memory("Server A uses Python 3.10.")

    assert memory is not None

    result = analyze_temporal_validity(memory)

    assert result is not None


def test_temporal_comparison_returns_result():
    first_memory = extract_memory("Server A uses Python 3.10.")
    second_memory = extract_memory(
        "Server A has migrated to Python 3.13."
    )

    assert first_memory is not None
    assert second_memory is not None

    result = compare_temporal_validity(
        first_memory,
        second_memory
    )

    assert result is not None
