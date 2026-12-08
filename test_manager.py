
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


def create_dependency(
    entity,
    target_entity,
    context=None
):
    """Create an incoming dependency record."""

    return {
        "record_type": "dependency",
        "entity": entity,
        "target_entity": target_entity,
        "context": context,
        "source_text": (
            f"{entity} depends on {target_entity}."
        ),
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


# ==========================================
# EXISTING MEMORY TESTS
# ==========================================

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

    assert old_memory["status"] == "historical"
    assert old_memory["valid_to"] is not None

    assert new_memory["value"] == "Python 3.14"
    assert new_memory["status"] == "current"

    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["relation_type"] == "supersedes"
        and relation["target_memory_id"] == old_memory_id
        for relation in relations
    )

    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "replace"
        for decision in decisions
    )


def test_explicit_modify_preserves_old_memory_as_history(
    isolated_database
):

    database = isolated_database

    old_memory_id = seed_current_memory(
        database,
        entity="Server A",
        value="Python 3.12",
        context="Production"
    )

    incoming_memory = create_memory(
        entity="Server A",
        value="Python 3.13",
        context="Production",
        intent="modify"
    )

    result = process_memory(incoming_memory)

    assert result["decision"] == "MODIFY"
    assert result["memory_id"] is not None
    assert result["previous_memory_id"] == old_memory_id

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

    assert old_memory["value"] == "Python 3.12"
    assert old_memory["status"] == "historical"
    assert old_memory["valid_to"] is not None

    assert new_memory["value"] == "Python 3.13"
    assert new_memory["status"] == "current"

    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["relation_type"] == "modifies"
        and relation["target_memory_id"] == old_memory_id
        for relation in relations
    )

    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "modify"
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

    assert old_memory["status"] == "current"

    assert disputed_memory["value"] == "Python 3.11"
    assert disputed_memory["status"] == "disputed"

    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["relation_type"] == "contradicts"
        and relation["target_memory_id"] == old_memory_id
        for relation in relations
    )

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

    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == result["memory_id"]
        and decision["decision"] == "store"
        for decision in decisions
    )


# ==========================================
# NEW DEPENDENCY TESTS
# ==========================================

def test_dependency_connects_to_existing_target(
    isolated_database
):

    database = isolated_database

    target_id = database.add_memory(
        entity="PostgreSQL",
        attribute="Technology",
        value="PostgreSQL",
        confidence=0.9,
        source="Initial test memory",
        source_type="user_statement",
        status="current"
    )

    incoming = create_dependency(
        entity="Project Atlas",
        target_entity="PostgreSQL"
    )

    result = process_memory(incoming)

    assert result["decision"] == "DEPENDENCY"
    assert result["relationship"] == "depends_on"
    assert result["entity"] == "Project Atlas"
    assert result["target_entity"] == "PostgreSQL"

    dependency_id = result["memory_id"]

    dependency_records = database.find_related_memories(
        "Project Atlas",
        "Dependency"
    )

    assert len(dependency_records) == 1
    assert dependency_records[0]["value"] == "PostgreSQL"

    relations = database.get_memory_relations(dependency_id)

    assert any(
        relation["source_memory_id"] == dependency_id
        and relation["target_memory_id"] == target_id
        and relation["relation_type"] == "depends_on"
        for relation in relations
    )


def test_missing_dependency_target_creates_entity_anchor(
    isolated_database
):

    database = isolated_database

    incoming = create_dependency(
        entity="Payment Service",
        target_entity="Authentication Service"
    )

    result = process_memory(incoming)

    assert result["decision"] == "DEPENDENCY"

    target_id = result["target_memory_id"]

    all_memories = database.get_all_memories()

    target_memory = next(
        item for item in all_memories
        if item["memory_id"] == target_id
    )

    assert target_memory["entity"] == "Authentication Service"
    assert target_memory["attribute"] == "Entity"
    assert target_memory["status"] == "current"

    relations = database.get_memory_relations(
        result["memory_id"]
    )

    assert any(
        relation["target_memory_id"] == target_id
        and relation["relation_type"] == "depends_on"
        for relation in relations
    )


def test_duplicate_dependency_does_not_create_duplicate_records(
    isolated_database
):

    database = isolated_database

    incoming = create_dependency(
        entity="Project Atlas",
        target_entity="PostgreSQL"
    )

    first_result = process_memory(incoming)
    second_result = process_memory(incoming)

    assert first_result["decision"] == "DEPENDENCY"
    assert second_result["decision"] == "DUPLICATE"

    assert (
        first_result["memory_id"]
        == second_result["memory_id"]
    )

    all_memories = database.get_all_memories()

    dependency_records = [
        item for item in all_memories
        if item["entity"] == "Project Atlas"
        and item["attribute"] == "Dependency"
    ]

    target_anchors = [
        item for item in all_memories
        if item["entity"] == "PostgreSQL"
        and item["attribute"] == "Entity"
    ]

    assert len(dependency_records) == 1
    assert len(target_anchors) == 1

    relations = database.get_memory_relations(
        first_result["memory_id"]
    )

    dependency_relations = [
        relation for relation in relations
        if relation["relation_type"] == "depends_on"
    ]

    assert len(dependency_relations) == 1


def test_dependency_context_is_preserved(
    isolated_database
):

    database = isolated_database

    production_dependency = create_dependency(
        entity="Payment Service",
        target_entity="Authentication Service",
        context="Production"
    )

    testing_dependency = create_dependency(
        entity="Payment Service",
        target_entity="Authentication Service",
        context="Testing"
    )

    production_result = process_memory(
        production_dependency
    )

    testing_result = process_memory(
        testing_dependency
    )

    assert production_result["decision"] == "DEPENDENCY"
    assert testing_result["decision"] == "DEPENDENCY"

    assert (
        production_result["memory_id"]
        != testing_result["memory_id"]
    )

    records = database.find_related_memories(
        "Payment Service",
        "Dependency"
    )

    assert len(records) == 2

    contexts = {
        item["context"] for item in records
    }

    assert contexts == {"Production", "Testing"}

    assert all(
        item["status"] == "current"
        for item in records
    )
