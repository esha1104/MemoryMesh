
import json

from services.llm_service import generate_response


SYSTEM_PROMPT = """
You are the answer generation engine for MemoryMesh.

Answer the user's question using ONLY the memory evidence
provided to you.

STRICT RULES:

1. Never invent facts or fill gaps using outside knowledge.
2. Treat the supplied memory records as the only source of truth.
3. Respect memory statuses:
   - current: currently valid information
   - historical: previously valid information
   - disputed: conflicting information awaiting verification
   - rejected: rejected information; do not present it as valid
4. Never present disputed information as confirmed.
5. If multiple current values exist in different contexts,
   explain each context separately.
6. If the evidence is insufficient, clearly say so.
7. Keep answers concise, natural and easy to understand.
8. Do not invent confidence scores, dates or sources.
9. Preserve important context and qualifications.

Return only the answer in plain text.
"""


def prepare_evidence(retrieval_result):
    """Prepare database evidence for the LLM."""

    evidence = retrieval_result.get("evidence", [])

    decision_evidence = retrieval_result.get(
        "decision_evidence", []
    )

    prepared = {
        "deterministic_answer": retrieval_result.get("answer", ""),
        "supporting_evidence": evidence,
        "decision_evidence": decision_evidence
    }

    return json.dumps(prepared, default=str, ensure_ascii=False)


def generate_grounded_answer(question, retrieval_result):
    """
    Generate an LLM answer grounded in MemoryMesh retrieval results.

    Falls back to the original deterministic answer if:
    - No supporting evidence exists.
    - The LLM request fails.
    """

    fallback_answer = retrieval_result.get(
        "answer",
        "I could not find an answer."
    )

    evidence = retrieval_result.get("evidence", [])

    if not evidence:
        return fallback_answer

    try:
        evidence_json = prepare_evidence(retrieval_result)

        response = generate_response(
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": (
                        f"USER QUESTION:\n{question}\n\n"
                        f"MEMORYMESH EVIDENCE:\n{evidence_json}\n\n"
                        "Generate an answer using only this evidence."
                    )
                }
            ],
            temperature=0.1
        )

        answer = response.strip()

        if not answer:
            return fallback_answer

        return answer

    except Exception as error:
        print(f"LLM answer generation failed: {error}")
        print("Using the original MemoryMesh answer.")

        return fallback_answer
