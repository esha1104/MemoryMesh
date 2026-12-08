
import json

from services.llm_service import generate_response
from core.memory_extractor import split_statements, extract_memory


SYSTEM_PROMPT = """
You are the structured fact extraction engine for MemoryMesh.

Extract factual memories and entity dependencies from the supplied
statements.

STRICT RULES:

1. Extract only facts and relationships explicitly stated.
   Never invent information.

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

8. Ignore questions, opinions, greetings and unsupported facts.

9. A sentence can contain multiple facts.

10. Extract dependencies separately from ordinary memories.
    A dependency describes one entity relying on another entity.

11. For dependency statements:
    - entity = the entity that depends on something.
    - target_entity = the entity it depends on.
    - Do not invent an attribute or value for a dependency.
    - Do not reverse the direction of the dependency.

EXAMPLES:

Input: Aarav uses Python for his college project.

Memory:
entity=Aarav
attribute=Technology
value=Python
context=college project
intent=statement

Input: Aarav migrated Project Atlas to MongoDB.

Memory:
entity=Project Atlas
attribute=Technology
value=MongoDB
context=null
intent=update

Input: Riya works at Microsoft.

Memory:
entity=Riya
attribute=Employer
value=Microsoft
context=null
intent=statement

Input: Project Atlas depends on PostgreSQL.

Dependency:
entity=Project Atlas
target_entity=PostgreSQL
context=null

Input: Payment Service depends on Authentication Service
for production.

Dependency:
entity=Payment Service
target_entity=Authentication Service
context=production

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
  "dependencies": [
    {
      "statement_index": 1,
      "entity": "Project Atlas",
      "target_entity": "PostgreSQL",
      "context": null
    }
  ],
  "unsupported_indices": []
}

Use zero-based statement_index values.

Use only "statement" or "update" for memory intent.

Use null when context is not explicitly stated.

If a statement contains both an ordinary fact and a dependency,
extract both separately.
"""


def normalize_context(context):
    if context is None:
        return None

    context = str(context).strip()

    return context if context else None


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

    return {
        "entity": str(item["entity"]).strip(),
        "attribute": normalize_attribute(item["attribute"]),
        "value": str(item["value"]).strip().rstrip("."),
        "context": normalize_context(item.get("context")),
        "intent": intent,
        "source_text": statement
    }


def valid_dependency(item, statement):
    """Validate and normalize one extracted dependency."""

    if not isinstance(item, dict):
        return None

    entity = item.get("entity")
    target_entity = item.get("target_entity")

    if not entity or not target_entity:
        return None

    entity = str(entity).strip().rstrip(".")
    target_entity = str(target_entity).strip().rstrip(".")

    if not entity or not target_entity:
        return None

    if entity.lower() == target_entity.lower():
        return None

    return {
        "record_type": "dependency",
        "entity": entity,
        "target_entity": target_entity,
        "context": normalize_context(item.get("context")),
        "source_text": statement
    }


def extract_memories_with_llm(text):
    """
    Extract ordinary memories and dependencies using Groq.

    Rule-based extraction is used as a fallback when the LLM
    fails or cannot extract a statement.

    Returns:
        extracted_records, unsupported_statements

    Ordinary memory records retain their existing structure.
    Dependency records contain record_type='dependency'.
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
            raise ValueError(
                "LLM returned an invalid JSON structure."
            )

        memories = result.get("memories", [])
        dependencies = result.get("dependencies", [])

        if not isinstance(memories, list):
            raise ValueError(
                "The memories field must be a list."
            )

        if not isinstance(dependencies, list):
            raise ValueError(
                "The dependencies field must be a list."
            )

        processed_indices = set()

        # Process ordinary memories.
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

        # Process dependency relationships separately.
        for item in dependencies:

            if not isinstance(item, dict):
                continue

            index = item.get("statement_index")

            if not isinstance(index, int):
                continue

            if index < 0 or index >= len(statements):
                continue

            statement = statements[index]

            dependency = valid_dependency(item, statement)

            if dependency:
                extracted.append(dependency)
                processed_indices.add(index)

        # Use the existing rule-based extractor for statements
        # that the LLM did not successfully process.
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

    return aliases.get(
        value,
        str(attribute).strip().capitalize()
    )
