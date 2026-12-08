
import database.db as db

from core.memory_extractor import extract_memory
from core.memory_matcher import (
    find_matching_memories,
    classify_memory
)


TEST_INPUTS = [
    "Server A uses Python 3.10.",
    "Server A has migrated to Python 3.12.",
    "Server B uses Python 3.11."
]


def test_memory_matching_and_classification(tmp_path, monkeypatch):

    # 1. Use an isolated database.
    temp_path = str(tmp_path / "intelligence_test.db")
    monkeypatch.setattr(db, "DB_PATH", temp_path)

    db.initialize_database()

    # 2. Test extraction, matching and classification.
    for sentence in TEST_INPUTS:

        # Extract memory.
        memory = extract_memory(sentence)

        assert memory is not None, (
            f"Extraction failed for: {sentence}"
        )

        assert isinstance(memory, dict)

        # Find matching memories.
        existing = find_matching_memories(memory)

        assert isinstance(existing, list)

        # Classify incoming memory.
        result = classify_memory(memory, existing)

        assert isinstance(result, dict)

        assert "type" in result
        assert "message" in result

        assert isinstance(result["type"], str)
        assert result["type"].strip() != ""

        assert isinstance(result["message"], str)
        assert result["message"].strip() != ""
