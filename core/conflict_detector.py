
def detect_conflict(new_memory, existing_memories):
    """
    Detect duplicates, updates, modifications, coexistence,
    and contradictions between incoming and existing memories.
    """

    if not existing_memories:
        return {
            "type": "NEW",
            "reason": "No previous memory exists.",
            "matched_memory": None
        }

    new_context = (
        new_memory.get("context") or ""
    ).strip().lower()

    intent = (
        new_memory.get("intent") or ""
    ).strip().lower()

    # =====================================
    # STEP 1: FIND SAME-CONTEXT MEMORIES
    # =====================================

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

    # =====================================
    # STEP 2: CHECK CONTEXTUAL COEXISTENCE
    # =====================================

    if new_context and not same_context_memories:
        return {
            "type": "COEXIST",
            "reason": (
                "The information belongs to a different context "
                "and does not replace existing memories."
            ),
            "matched_memory": None
        }

    # =====================================
    # STEP 3: CHECK DUPLICATES
    # =====================================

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

    # =====================================
    # STEP 4: EXPLICIT UPDATE / REPLACE
    # =====================================

    if intent == "update":
        return {
            "type": "UPDATE",
            "reason": (
                "The statement explicitly describes "
                "an upgrade or replacement."
            ),
            "matched_memory": (
                same_context_current[0]
                if same_context_current
                else None
            )
        }

    # =====================================
    # STEP 5: EXPLICIT MODIFICATION
    # =====================================

    if intent == "modify":

        if same_context_current:
            return {
                "type": "MODIFY",
                "reason": (
                    "The statement explicitly describes "
                    "a refinement or correction of an "
                    "existing memory."
                ),
                "matched_memory": same_context_current[0]
            }

        return {
            "type": "NEW",
            "reason": (
                "A modification was requested, but no current "
                "memory exists in this context. Stored as new."
            ),
            "matched_memory": None
        }

    # =====================================
    # STEP 6: CONTRADICTION
    # =====================================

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
