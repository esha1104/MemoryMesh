
import os
import pytest

import services.llm_answer_service as llm_service


def sample_retrieval_result():
    return {
        "answer": "Nisha's current Technology is Python. Context: college project.",
        "evidence": [
            {
                "entity": "Nisha",
                "attribute": "Technology",
                "value": "Python",
                "context": "college project",
                "status": "current",
                "confidence": 0.9
            }
        ],
        "decision_evidence": []
    }


def test_grounded_answer_uses_retrieved_evidence(monkeypatch):

    retrieval_result = sample_retrieval_result()

    captured_messages = {}

    # Mock the Groq response to avoid an API call.
    def fake_generate_response(messages, temperature=0.2, json_mode=False):
        captured_messages["messages"] = messages
        return "Nisha uses Python for her college project."

    monkeypatch.setattr(
        llm_service,
        "generate_response",
        fake_generate_response
    )

    answer = llm_service.generate_grounded_answer(
        "What programming language does Nisha use for her college project?",
        retrieval_result
    )

    assert isinstance(answer, str)
    assert "Python" in answer
    assert "college project" in answer

    # Verify that retrieved evidence was supplied to the LLM.
    assert "messages" in captured_messages

    user_message = captured_messages["messages"][1]["content"]

    assert "Nisha" in user_message
    assert "Python" in user_message
    assert "college project" in user_message


def test_grounded_answer_falls_back_without_evidence(monkeypatch):

    retrieval_result = {
        "answer": "No relevant memories were found.",
        "evidence": [],
        "decision_evidence": []
    }

    def unexpected_api_call(*args, **kwargs):
        pytest.fail("LLM should not be called without evidence.")

    monkeypatch.setattr(
        llm_service,
        "generate_response",
        unexpected_api_call
    )

    answer = llm_service.generate_grounded_answer(
        "What does Nisha use?",
        retrieval_result
    )

    assert answer == "No relevant memories were found."


@pytest.mark.skipif(
    os.getenv("RUN_GROQ_TESTS") != "1",
    reason="Live Groq integration tests are disabled by default."
)
def test_live_groq_grounded_answer():

    retrieval_result = sample_retrieval_result()

    answer = llm_service.generate_grounded_answer(
        "What programming language does Nisha use for her college project?",
        retrieval_result
    )

    assert isinstance(answer, str)
    assert answer.strip() != ""
    assert "Python" in answer
