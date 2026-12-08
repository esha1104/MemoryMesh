
import database.db as db


def test_database_operations(tmp_path, monkeypatch):

    # Use a separate temporary database.
    temp_path = str(tmp_path / "test_memorymesh.db")
    monkeypatch.setattr(db, "DB_PATH", temp_path)

    # 1. Initialize database.
    db.initialize_database()

    # 2. Insert first memory.
    memory1 = db.add_memory(
        entity="Server A",
        attribute="Python version",
        value="3.10",
        valid_from="2026-01-01",
        confidence=0.95,
        source="User statement",
        source_type="conversation"
    )

    assert memory1 is not None

    # 3. Insert second memory.
    memory2 = db.add_memory(
        entity="Server A",
        attribute="Python version",
        value="3.12",
        valid_from="2026-02-01",
        confidence=0.98,
        source="User statement",
        source_type="conversation"
    )

    assert memory2 is not None
    assert memory1 != memory2

    # 4. Retrieve all memories.
    memories = db.get_all_memories()

    assert len(memories) == 2

    stored_values = {memory["value"] for memory in memories}

    assert stored_values == {"3.10", "3.12"}

    # 5. Find related memories.
    related = db.find_related_memories(
        "Server A",
        "Python version"
    )

    assert len(related) == 2

    # 6. Update first memory status.
    db.update_memory_status(memory1, "historical")

    updated_memories = db.get_all_memories()

    first_memory = next(
        memory for memory in updated_memories
        if memory["memory_id"] == memory1
    )

    assert first_memory["status"] == "historical"

    # 7. Create a relationship.
    relation = db.add_memory_relation(
        source_memory_id=memory2,
        target_memory_id=memory1,
        relation_type="supersedes",
        description="Python version upgraded from 3.10 to 3.12"
    )

    assert relation is not None

    # 8. Log a decision.
    decision = db.log_decision(
        memory_id=memory2,
        decision="replace",
        reason="A newer verified Python version was provided.",
        confidence=0.98
    )

    assert decision is not None

    # 9. Verify decision history.
    history = db.get_decision_history()

    assert len(history) >= 1

    assert any(
        item["memory_id"] == memory2
        and item["decision"] == "replace"
        for item in history
    )
