
import pytest

import database.db as db


@pytest.fixture
def isolated_database(monkeypatch, tmp_path):
    """Create a fresh temporary database for every test."""

    test_db_path = tmp_path / "resolution_test.db"

    monkeypatch.setattr(db, "DB_PATH", test_db_path)

    db.initialize_database()

    return db


def create_test_memory(
    database,
    entity,
    value,
    status,
    confidence=0.75,
    source="Test statement"
):
    return database.add_memory(
        entity=entity,
        attribute="Python version",
        value=value,
        confidence=confidence,
        source=source,
        status=status
    )


def test_accept_disputed_memory(isolated_database):

    database = isolated_database

    old_id = create_test_memory(
        database,
        entity="Server Test",
        value="3.10",
        status="current"
    )

    disputed_id = create_test_memory(
        database,
        entity="Server Test",
        value="3.12",
        status="disputed",
        confidence=0.90,
        source="Conflicting statement"
    )

    database.add_memory_relation(
        disputed_id,
        old_id,
        "contradicts",
        "Conflicting information detected."
    )

    result = database.resolve_disputed_memory(
        memory_id=disputed_id,
        action="accept",
        reviewed_by="tester",
        reason="Verified against the official server configuration."
    )

    memories = database.get_all_memories()

    old = next(
        memory for memory in memories
        if memory["memory_id"] == old_id
    )

    accepted = next(
        memory for memory in memories
        if memory["memory_id"] == disputed_id
    )

    assert result["success"] is True
    assert result["action"] == "accept"
    assert result["decision"] == "replace"

    assert old["status"] == "historical"
    assert old["valid_to"] is not None

    assert accepted["status"] == "current"

    # Verify the supersedes relationship.
    relations = database.get_memory_relations(disputed_id)

    assert any(
        relation["relation_type"] == "supersedes"
        and relation["target_memory_id"] == old_id
        for relation in relations
    )


def test_reject_disputed_memory(isolated_database):

    database = isolated_database

    current_id = create_test_memory(
        database,
        entity="Server Reject",
        value="3.10",
        status="current"
    )

    rejected_id = create_test_memory(
        database,
        entity="Server Reject",
        value="3.14",
        status="disputed",
        confidence=0.40,
        source="Unverified information"
    )

    result = database.resolve_disputed_memory(
        memory_id=rejected_id,
        action="reject",
        reviewed_by="tester",
        reason="The submitted source could not be verified."
    )

    memories = database.get_all_memories()

    current = next(
        memory for memory in memories
        if memory["memory_id"] == current_id
    )

    rejected = next(
        memory for memory in memories
        if memory["memory_id"] == rejected_id
    )

    assert result["success"] is True
    assert result["action"] == "reject"
    assert result["decision"] == "reject"

    assert current["status"] == "current"
    assert rejected["status"] == "rejected"


def test_both_review_decisions_are_logged(isolated_database):

    database = isolated_database

    # Create and accept one disputed memory.
    old_id = create_test_memory(
        database,
        entity="Server Accept",
        value="3.10",
        status="current"
    )

    accepted_id = create_test_memory(
        database,
        entity="Server Accept",
        value="3.12",
        status="disputed"
    )

    database.resolve_disputed_memory(
        memory_id=accepted_id,
        action="accept",
        reviewed_by="tester",
        reason="Verified configuration."
    )

    # Create and reject another disputed memory.
    rejected_id = create_test_memory(
        database,
        entity="Server Reject",
        value="3.14",
        status="disputed",
        confidence=0.40
    )

    database.resolve_disputed_memory(
        memory_id=rejected_id,
        action="reject",
        reviewed_by="tester",
        reason="Source could not be verified."
    )

    decisions = database.get_decision_history()

    assert any(
        decision["memory_id"] == accepted_id
        and decision["decision"] == "replace"
        and "Verified configuration" in decision["reason"]
        for decision in decisions
    )

    assert any(
        decision["memory_id"] == rejected_id
        and decision["decision"] == "reject"
        and "Source could not be verified" in decision["reason"]
        for decision in decisions
    )
