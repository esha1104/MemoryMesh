
import json

from services.llm_service import generate_response
from core.memory_extractor import split_statements, extract_memory



SYSTEM_PROMPT = """
You are the structured fact extraction engine for MemoryMesh.

Extract factual memories from the supplied statements.

STRICT RULES:

1. Extract only facts explicitly stated. Never invent information.

2. Identify the actual subject/entity being described.
   Example: "Aarav migrated Project Atlas to MongoDB."
   Entity = Project Atlas, NOT Aarav.

3. Identify the attribute being described, not the action verb.

4. Use these canonical attribute names:
   - Technology: programming languages, databases, frameworks,
     tools and technologies.
   - Employer: company or organization a person works for.
   - Python version: version of Python being used.
   - Response time, Latency, Accuracy, Memory usage,
     Cpu usage, Error rate, Throughput: corresponding metrics.

5. Do not use verbs such as "uses", "works at", "migrated",
   "upgraded", or "joined" as attributes.

6. For migration, upgrade, switch, or replacement statements,
   extract the destination technology as the value and use
   intent "update".

7. Extract context only when explicitly mentioned.
   Example: "for his internship" -> "internship".

8. Ignore questions, opinions, greetings and unsupported facts.

9. A sentence can contain multiple facts.

EXAMPLES:

Input: Aarav uses Python for his college project.
Output:
entity=Aarav
attribute=Technology
value=Python
context=college project
intent=statement

Input: Aarav migrated Project Atlas to MongoDB.
Output:
entity=Project Atlas
attribute=Technology
value=MongoDB
context=null
intent=update

Input: Riya works at Microsoft.
Output:
entity=Riya
attribute=Employer
value=Microsoft
context=null
intent=statement

Return valid JSON in this exact structure:

{
  "memories": [
    {
      "statement_index": 0,
      "entity": "Project Atlas",
      "attribute": "Technology",
      "value": "MongoDB",
      "context": null,
      "intent": "update"
    }
  ],
  "unsupported_indices": []
}

Use zero-based statement_index values.
Use only "statement" or "update" for intent.
Use null when context is not explicitly stated.
"""



def valid_memory(item, statement):
    """Validate and normalize one LLM-extracted memory."""

    required = ["entity", "attribute", "value", "intent"]

    if not isinstance(item, dict):
        return None

    if not all(item.get(field) for field in required):
        return None

    intent = str(item["intent"]).lower().strip()

    if intent not in ("statement", "update"):
        intent = "statement"

    context = item.get("context")

    if context is not None:
        context = str(context).strip()
        if not context:
            context = None

    return {
        "entity": str(item["entity"]).strip(),
        "attribute": normalize_attribute(item["attribute"]),
        "value": str(item["value"]).strip().rstrip("."),
        "context": context,
        "intent": intent,
        "source_text": statement
    }


def extract_memories_with_llm(text):
    """
    Extract memories using Groq.

    Existing rule-based extraction is used as a fallback
    if the LLM fails or cannot extract a statement.

    Returns:
        extracted_memories, unsupported_statements
    """

    statements = split_statements(text)

    if not statements:
        return [], []

    indexed_statements = [
        {
            "statement_index": index,
            "text": statement
        }
        for index, statement in enumerate(statements)
    ]

    extracted = []
    unsupported = []

    try:
        response = generate_response(
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        indexed_statements,
                        ensure_ascii=False
                    )
                }
            ],
            temperature=0,
            json_mode=True
        )

        result = json.loads(response)

        if not isinstance(result, dict):
            raise ValueError("LLM returned an invalid JSON structure.")

        memories = result.get("memories", [])

        if not isinstance(memories, list):
            raise ValueError("The memories field must be a list.")

        processed_indices = set()

        for item in memories:

            if not isinstance(item, dict):
                continue

            index = item.get("statement_index")

            if not isinstance(index, int):
                continue

            if index < 0 or index >= len(statements):
                continue

            statement = statements[index]

            memory = valid_memory(item, statement)

            if memory:
                extracted.append(memory)
                processed_indices.add(index)

        # Use the existing rule-based extractor for statements
        # the LLM did not successfully extract.
        for index, statement in enumerate(statements):

            if index in processed_indices:
                continue

            fallback_memory = extract_memory(statement)

            if fallback_memory:
                extracted.append(fallback_memory)
            else:
                unsupported.append(statement)

    except Exception as error:

        print(f"LLM extraction failed: {error}")
        print("Using rule-based extraction as fallback.")

        extracted = []
        unsupported = []

        for statement in statements:

            fallback_memory = extract_memory(statement)

            if fallback_memory:
                extracted.append(fallback_memory)
            else:
                unsupported.append(statement)

    return extracted, unsupported


def normalize_attribute(attribute):
    value = str(attribute).strip().lower()

    aliases = {
        "uses": "Technology",
        "use": "Technology",
        "programming language": "Technology",
        "programming languages": "Technology",
        "database": "Technology",
        "database technology": "Technology",
        "technology": "Technology",
        "employer": "Employer",
        "organization": "Employer",
        "python version": "Python version",
        "response time": "Response time",
        "latency": "Latency",
        "accuracy": "Accuracy",
        "memory usage": "Memory usage",
        "cpu usage": "Cpu usage",
        "error rate": "Error rate",
        "throughput": "Throughput"
    }

    return aliases.get(value, str(attribute).strip().capitalize())