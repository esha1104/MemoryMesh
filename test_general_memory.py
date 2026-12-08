
import database.db as db

from core.memory_extractor import extract_memory
from core.memory_manager import process_memory


def test_general_memory_update_pipeline(tmp_path, monkeypatch):

    # 1. Create an isolated temporary database.
    temp_path = str(tmp_path / "general_memory_test.db")
    monkeypatch.setattr(db, "DB_PATH", temp_path)

    db.initialize_database()

    # 2. Add the original and updated memories.
    statements = [
        "Project Atlas uses PostgreSQL.",
        "Project Atlas migrated to MongoDB."
    ]

    for statement in statements:

        memory = extract_memory(statement)

        assert memory is not None, (
            f"Memory extraction failed for: {statement}"
        )

        result = process_memory(memory)

        assert isinstance(result, dict)
        assert "decision" in result

    # 3. Retrieve all stored memories.
    memories = db.get_all_memories()

    assert len(memories) == 2

    # 4. Find the PostgreSQL and MongoDB records.
    postgres = next(
        (memory for memory in memories
         if memory["value"] == "PostgreSQL"),
        None
    )

    mongo = next(
        (memory for memory in memories
         if memory["value"] == "MongoDB"),
        None
    )

    assert postgres is not None, "PostgreSQL memory was not stored."
    assert mongo is not None, "MongoDB memory was not stored."

    # 5. Verify historical and current statuses.
    assert postgres["status"] == "historical"
    assert mongo["status"] == "current"

    # 6. Verify both memories belong to the same entity.
    assert postgres["entity"] == "Project Atlas"
    assert mongo["entity"] == "Project Atlas"
