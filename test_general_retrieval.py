
import database.db as db

from core.memory_extractor import extract_memory
from core.memory_manager import process_memory
from services.retrieval import answer_question


def test_generalized_memory_retrieval(tmp_path, monkeypatch):

    # 1. Create an isolated temporary database.
    temp_path = str(tmp_path / "retrieval_test.db")
    monkeypatch.setattr(db, "DB_PATH", temp_path)

    db.initialize_database()

    # 2. Insert memories covering different entities and attributes.
    statements = [
        "Project Atlas uses PostgreSQL.",
        "Project Atlas migrated to MongoDB.",
        "Riya works at Google.",
        "Riya moved to Microsoft.",
        "The API response time is 200 ms.",
        "The API response time increased to 450 ms."
    ]

    for statement in statements:

        memory = extract_memory(statement)

        assert memory is not None, (
            f"Extraction failed: {statement}"
        )

        result = process_memory(memory)

        assert isinstance(result, dict)
        assert "decision" in result

    # 3. Ask questions about current and historical information.
    test_cases = [
        (
            "What database does Project Atlas currently use?",
            "MongoDB"
        ),
        (
            "What database did Project Atlas use previously?",
            "PostgreSQL"
        ),
        (
            "Where does Riya currently work?",
            "Microsoft"
        ),
        (
            "Where did Riya work previously?",
            "Google"
        ),
        (
            "What is the API response time?",
            "450 ms"
        ),
        (
            "What was the previous API response time?",
            "200 ms"
        )
    ]

    # 4. Verify retrieval results.
    for question, expected_value in test_cases:

        result = answer_question(question)

        assert isinstance(result, dict)
        assert "answer" in result
        assert "evidence" in result

        assert result["evidence"], (
            f"No supporting evidence for: {question}"
        )

        assert expected_value.lower() in result["answer"].lower(), (
            f"Expected '{expected_value}' in answer for: {question}. "
            f"Actual answer: {result['answer']}"
        )
