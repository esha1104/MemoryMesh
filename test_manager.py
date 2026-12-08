
import pytest

import database.db as db
from core.memory_manager import process_memory


@pytest.fixture
def isolated_database(monkeypatch, tmp_path):
    """Give every test its own temporary SQLite database."""

    test_db_path = tmp_path / "test_memorymesh.db"

    monkeypatch.setattr(db, "DB_PATH", test_db_path)

    db.initialize_database()

    return db


def create_memory(
    entity,
    value,
    context=None,
    intent="statement"
):
    """Create a standard incoming memory for testing."""

    return {
        "entity": entity,
        "attribute": "Python version",
        "value": value,
        "context": context,
        "intent": intent,
        "source_text": f"{entity} uses {value}.",
        "source_type": "user_statement"
    }


def seed_current_memory(database, entity, value, context=None):
    """Insert an existing current memory into the test database."""

    return database.add_memory(
        entity=entity,
        attribute="Python version",
        value=value,
        context=context,
        valid_from="2026-01-01",
        confidence=0.9,
        source="Initial test memory",
        source_type="user_statement",
        status="current"
    )


def test_explicit_update_archives_old_memory(isolated_database):

    database = isolated_database

    old_memory_id = seed_current_memory(
        database,
        entity="Server A",
        value="Python 3.12"
    )

    incoming_memory = create_memory(
        entity="Server A",
        value="Python 3.14",
        intent="update"
    )

    result = process_memory(incoming_memory)

    assert result["decision"] == "UPDATE"
    assert result["memory_id"] is not None

    records = database.find_related_memories(
        "Server A",
        "Python version"
    )

    old_memory = next(
        item for item in records
        if item["memory_id"] == old_memory_id
    )

    new_memory = next(
        item for item in records
        if item["memory_id"] == result["memory_id"]
    )

    # The previous memory must become historical.
    assert old_memory["status"] == "historical"
    assert old_memory["valid_to"] is not None

    # The new memory must become current.
    assert new_memory["value"] == "Python 3.14"
    assert new_memory["status"] == "current"

    # Verify the supersedes relationship.
    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["relation_type"] == "supersedes"
        and relation["target_memory_id"] == old_memory_id
        for relation in relations
    )

    # Verify the decision was logged.
    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "replace"
        for decision in decisions
    )


def test_genuine_contradiction_is_marked_disputed(
    isolated_database
):

    database = isolated_database

    old_memory_id = seed_current_memory(
        database,
        entity="Server A",
        value="Python 3.14"
    )

    incoming_memory = create_memory(
        entity="Server A",
        value="Python 3.11"
    )

    result = process_memory(incoming_memory)

    assert result["decision"] == "CONTRADICTION"
    assert result["memory_id"] is not None

    records = database.find_related_memories(
        "Server A",
        "Python version"
    )

    old_memory = next(
        item for item in records
        if item["memory_id"] == old_memory_id
    )

    disputed_memory = next(
        item for item in records
        if item["memory_id"] == result["memory_id"]
    )

    # The previously accepted memory remains current.
    assert old_memory["status"] == "current"

    # The conflicting value must be flagged for review.
    assert disputed_memory["value"] == "Python 3.11"
    assert disputed_memory["status"] == "disputed"

    # Verify the contradiction relationship.
    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["relation_type"] == "contradicts"
        and relation["target_memory_id"] == old_memory_id
        for relation in relations
    )

    # Verify the review decision was logged.
    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "flag_for_review"
        for decision in decisions
    )


def test_new_entity_memory_is_stored(isolated_database):

    database = isolated_database

    incoming_memory = create_memory(
        entity="Server Z",
        value="Python 3.12"
    )

    result = process_memory(incoming_memory)

    assert result["decision"] == "NEW"
    assert result["memory_id"] is not None

    records = database.find_related_memories(
        "Server Z",
        "Python version"
    )

    assert len(records) == 1

    stored_memory = records[0]

    assert stored_memory["entity"] == "Server Z"
    assert stored_memory["value"] == "Python 3.12"
    assert stored_memory["status"] == "current"

    # Verify the new-memory decision was logged.
    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "store"
        for decision in decisions
    )
