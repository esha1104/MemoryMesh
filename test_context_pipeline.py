
import database.db as db

from core.memory_extractor import extract_memory
from core.memory_manager import process_memory


def test_end_to_end_context_pipeline(tmp_path, monkeypatch):

    # Use an isolated temporary database for this test.
    temp_path = str(tmp_path / "memorymesh_test.db")

    monkeypatch.setattr(db, "DB_PATH", temp_path)

    db.initialize_database()

    statements = [
        "Riya uses Python for her college project.",
        "Riya uses Java for her internship.",
        "Riya uses Python for her internship."
    ]

    expected_decisions = [
        "NEW",
        "COEXIST",
        "CONTRADICTION"
    ]

    # Step 1: Test extraction and memory processing.
    for statement, expected in zip(
        statements,
        expected_decisions
    ):

        memory = extract_memory(statement)

        assert memory is not None, (
            f"Extraction failed: {statement}"
        )

        assert memory["context"] is not None

        result = process_memory(memory)

        assert result["decision"] == expected, (
            f"Expected {expected}, got {result['decision']}"
        )

    # Step 2: Verify database storage.
    stored_memories = db.get_all_memories()

    assert len(stored_memories) == 3

    expected_statuses = {
        ("Python", "college project"): "current",
        ("Java", "internship"): "current",
        ("Python", "internship"): "disputed"
    }

    actual_statuses = {}

    for memory in stored_memories:

        key = (memory["value"], memory["context"])

        assert key in expected_statuses, (
            f"Unexpected memory found: {key}"
        )

        actual_statuses[key] = memory["status"]

    assert actual_statuses == expected_statuses
