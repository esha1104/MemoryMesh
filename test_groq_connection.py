
import os
import pytest


@pytest.mark.skipif(
    os.getenv("RUN_GROQ_TESTS") != "1",
    reason="Groq integration tests are disabled by default."
)
def test_groq_connection():

    # Import only when the integration test is enabled.
    from services.llm_service import generate_response

    response = generate_response(
        messages=[
            {
                "role": "user",
                "content": (
                    "Reply with exactly: "
                    "MemoryMesh Groq connection successful"
                )
            }
        ],
        temperature=0.2
    )

    assert response is not None
    assert isinstance(response, str)
    assert "MemoryMesh Groq connection successful" in response
