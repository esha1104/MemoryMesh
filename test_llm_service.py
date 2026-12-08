
from types import SimpleNamespace

import services.llm_service as llm_service


def test_generate_response_returns_llm_reply(monkeypatch):

    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="MemoryMesh LLM service is ready."
                    )
                )
            ]
        )

    monkeypatch.setattr(
        llm_service.client.chat.completions,
        "create",
        fake_create
    )

    reply = llm_service.generate_response(
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: MemoryMesh LLM service is ready."
            }
        ]
    )

    assert reply == "MemoryMesh LLM service is ready."
    assert captured["model"] == llm_service.GROQ_MODEL
    assert captured["temperature"] == 0.2
    assert "response_format" not in captured


def test_generate_response_json_mode(monkeypatch):

    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content='{"memories": []}'
                    )
                )
            ]
        )

    monkeypatch.setattr(
        llm_service.client.chat.completions,
        "create",
        fake_create
    )

    reply = llm_service.generate_response(
        messages=[
            {
                "role": "user",
                "content": "Return an empty memories JSON object."
            }
        ],
        temperature=0,
        json_mode=True
    )

    assert reply == '{"memories": []}'
    assert captured["temperature"] == 0
    assert captured["response_format"] == {
        "type": "json_object"
    }
