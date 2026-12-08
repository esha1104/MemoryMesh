
import database.db as db

from core.memory_extractor import extract_memory
from core.memory_manager import process_memory
from services.retrieval import answer_question


def test_context_aware_retrieval(tmp_path, monkeypatch):

    # Create an isolated database for testing.
    temp_path = str(tmp_path / "memorymesh_test.db")
    monkeypatch.setattr(db, "DB_PATH", temp_path)

    db.initialize_database()

    # Step 1: Insert context-aware memories.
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

    for statement, expected in zip(
        statements,
        expected_decisions
    ):
        memory = extract_memory(statement)

        assert memory is not None

        result = process_memory(memory)

        assert result["decision"] == expected

    # Step 2: Ask context-specific questions.
    questions = [
        "What programming language does Riya use for her college project?",
        "What programming language does Riya use for her internship?",
        "What technology does Riya use?",
        "Are there any disputed memories about Riya?",
        "Are there any disputed memories about Riya for her college project?"
    ]

    results = []

    for question in questions:
        result = answer_question(question)

        assert isinstance(result, dict)
        assert "answer" in result
        assert "evidence" in result

        results.append(result)

    # Step 3: Verify college project retrieval.
    assert "Python" in results[0]["answer"]
    assert "college project" in results[0]["answer"].lower()

    # Step 4: Verify internship retrieval.
    assert "Java" in results[1]["answer"]
    assert "disputed" in results[1]["answer"].lower()

    # Step 5: Verify general technology retrieval.
    assert "college project" in results[2]["answer"].lower()
    assert "internship" in results[2]["answer"].lower()

    # Step 6: Verify general disputed memory retrieval.
    assert len(results[3]["evidence"]) == 1

    # Step 7: College project should have no disputed memories.
    assert len(results[4]["evidence"]) == 0
