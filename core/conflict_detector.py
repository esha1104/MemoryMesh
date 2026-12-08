
def detect_conflict(new_memory, existing_memories):

    if not existing_memories:
        return {
            "type": "NEW",
            "reason": "No previous memory exists.",
            "matched_memory": None
        }

    new_context = (
        new_memory.get("context") or ""
    ).strip().lower()

    current_memories = [
        memory for memory in existing_memories
        if memory["status"] == "current"
    ]

    # Compare only memories belonging to the same context.
    same_context_memories = [
        memory for memory in existing_memories
        if (
            (memory.get("context") or "").strip().lower()
            == new_context
        )
    ]

    same_context_current = [
        memory for memory in same_context_memories
        if memory["status"] == "current"
    ]

    # If a context is specified but no existing memory
    # belongs to that context, the information can coexist.
    if new_context and not same_context_memories:

        return {
            "type": "COEXIST",
            "reason": (
                "The information belongs to a different context "
                "and does not replace existing memories."
            ),
            "matched_memory": None
        }

    # Check for exact duplicates within the same context.
    for old_memory in same_context_memories:

        same_value = (
            str(old_memory["value"]).strip().lower()
            == str(new_memory["value"]).strip().lower()
        )

        if same_value:

            return {
                "type": "DUPLICATE",
                "reason": (
                    "The same information already exists "
                    "in this context."
                ),
                "matched_memory": old_memory
            }

    # Explicit update intent.
    if new_memory.get("intent") == "update":

        return {
            "type": "UPDATE",
            "reason": (
                "The statement explicitly describes "
                "an upgrade or migration."
            ),
            "matched_memory": (
                same_context_current[0]
                if same_context_current
                else None
            )
        }

    # Different values in the same context.
    return {
        "type": "CONTRADICTION",
        "reason": (
            "Different values exist for the same entity, "
            "attribute and context."
        ),
        "matched_memory": (
            same_context_current[0]
            if same_context_current
            else None
        )
    }
