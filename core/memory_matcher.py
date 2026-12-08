
from database.db import find_related_memories


def find_matching_memories(memory):
    """
    Find existing memories with the same entity and attribute.
    """

    entity = memory["entity"]
    attribute = memory["attribute"]

    existing_memories = find_related_memories(
        entity,
        attribute
    )

    return existing_memories


def classify_memory(memory, existing_memories):
    """
    Classify incoming memory based on existing records.
    """

    if not existing_memories:
        return {
            "type": "NEW",
            "message": "No existing memory found."
        }

    for existing in existing_memories:

        if existing["value"] == memory["value"]:

            return {
                "type": "DUPLICATE",
                "message": "This information already exists."
            }

    return {
        "type": "POTENTIAL_CONFLICT",
        "message": "Different information exists for the same entity and attribute."
    }
