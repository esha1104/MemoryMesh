
import json

import core.llm_memory_extractor as extractor


def test_llm_memory_extraction(monkeypatch):

    test_input = """
    Aarav uses Python for his college project.
    Aarav uses Java for his internship.
    Aarav migrated Project Atlas to MongoDB.
    Riya works at Microsoft.
    """

    # Mock response must include statement_index.
    mock_response = {
        "memories": [
            {
                "statement_index": 0,
                "entity": "Aarav",
                "attribute": "Technology",
                "value": "Python",
                "context": "college project",
                "intent": "statement"
            },
            {
                "statement_index": 1,
                "entity": "Aarav",
                "attribute": "Technology",
                "value": "Java",
                "context": "internship",
                "intent": "statement"
            },
            {
                "statement_index": 2,
                "entity": "Project Atlas",
                "attribute": "Technology",
                "value": "MongoDB",
                "context": None,
                "intent": "update"
            },
            {
                "statement_index": 3,
                "entity": "Riya",
                "attribute": "Employer",
                "value": "Microsoft",
                "context": None,
                "intent": "statement"
            }
        ]
    }

    def fake_generate_response(*args, **kwargs):
        return json.dumps(mock_response)

    monkeypatch.setattr(
        extractor,
        "generate_response",
        fake_generate_response
    )

    memories, unsupported = extractor.extract_memories_with_llm(
        test_input
    )

    # Verify all four memories were extracted.
    assert len(memories) == 4
    assert len(unsupported) == 0

    extracted_pairs = {
        (memory["entity"], memory["value"])
        for memory in memories
    }

    expected_pairs = {
        ("Aarav", "Python"),
        ("Aarav", "Java"),
        ("Project Atlas", "MongoDB"),
        ("Riya", "Microsoft")
    }

    assert extracted_pairs == expected_pairs

    # Verify contexts.
    contexts = {
        memory["value"]: memory.get("context")
        for memory in memories
    }

    assert contexts["Python"] == "college project"
    assert contexts["Java"] == "internship"

    # Verify migration intent.
    mongo_memory = next(
        memory for memory in memories
        if memory["value"] == "MongoDB"
    )

    assert mongo_memory["intent"] == "update"
    assert mongo_memory["source_text"] == (
        "Aarav migrated Project Atlas to MongoDB."
    )


def test_llm_extractor_fallback(monkeypatch):

    def fake_generate_response(*args, **kwargs):
        raise RuntimeError("Simulated Groq API failure")

    monkeypatch.setattr(
        extractor,
        "generate_response",
        fake_generate_response
    )

    memories, unsupported = extractor.extract_memories_with_llm(
        "Aarav uses Python for his college project."
    )

    assert len(memories) >= 1

    assert any(
        memory["entity"] == "Aarav"
        and memory["value"] == "Python"
        for memory in memories
    )
