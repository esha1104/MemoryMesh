import re

from database.db import (
    get_all_memories,
    get_memory_relations,
    get_decision_history,
)


# ==========================================
# ENTITY EXTRACTION
# ==========================================

def extract_entity(question, memories):
    question_lower = question.lower()

    entities = {
        memory["entity"]
        for memory in memories
        if memory.get("entity")
    }

    # Match longer entity names first to reduce ambiguity.
    for entity in sorted(entities, key=len, reverse=True):
        normalized_entity = re.sub(
            r"^(the|a|an)\s+",
            "",
            entity,
            flags=re.IGNORECASE,
        ).strip()

        if entity.lower() in question_lower:
            return entity

        if normalized_entity and normalized_entity.lower() in question_lower:
            return entity

    return None


# ==========================================
# ATTRIBUTE EXTRACTION
# ==========================================

def extract_attribute(question, memories):
    question_lower = question.lower()

    aliases = {
        "Python version": ["python version", "python", "version"],
        "Technology": [
            "technology stack",
            "tech stack",
            "programming languages",
            "programming language",
            "technology used",
            "database",
            "databases",
            "technology",
            "languages",
            "language",
        ],
        "Employer": [
            "employer", "employment", "working", "works",
            "work", "job", "company",
        ],
        "Response time": ["response time", "latency", "response"],
        "Accuracy": ["accuracy", "accurate"],
        "Memory usage": ["memory usage", "memory consumption"],
        "CPU usage": ["cpu usage", "processor usage"],
        "Error rate": ["error rate", "errors"],
        "Throughput": ["throughput", "requests per second"],
        "Dependency": [
            "depend on",
            "depends on",
            "depending on",
            "dependency",
            "dependencies",
            "rely on",
            "relies on",
            "require",
            "requires",
        ],
    }

    # Prefer the longest matching alias to avoid broad aliases
    # accidentally winning over more specific ones.
    candidates = []
    for attribute, keywords in aliases.items():
        for keyword in keywords:
            if keyword in question_lower:
                candidates.append((len(keyword), attribute))

    if candidates:
        candidates.sort(reverse=True)
        return candidates[0][1]

    # Fall back to attributes that actually exist for this entity.
    stored_attributes = sorted(
        {m["attribute"] for m in memories if m.get("attribute")},
        key=len,
        reverse=True,
    )

    for attribute in stored_attributes:
        if attribute.lower() in question_lower:
            return attribute

    return None


# ==========================================
# CONTEXT EXTRACTION AND MATCHING
# ==========================================

def extract_context(question):
    """Extract an explicit context such as 'college project' or 'internship'."""

    pattern = (
        r"\b(?:for|during|in)\s+"
        r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
        r"([a-z][a-z0-9_-]*(?:\s+[a-z][a-z0-9_-]*){0,3})"
    )

    match = re.search(pattern, question, re.IGNORECASE)
    if not match:
        return None

    return match.group(1).strip().lower()


def context_matches(memory_context, requested_context):
    """No requested context means all contexts are eligible."""

    if not requested_context:
        return True

    if not memory_context:
        return False

    return memory_context.strip().lower() == requested_context.strip().lower()


def format_memory_context(memory):
    context = memory.get("context")
    return f" (context: {context})" if context else ""


# ==========================================
# QUESTION TYPE
# ==========================================

def get_question_type(question):
    q = question.lower()

    if any(word in q for word in ["disputed", "conflict", "contradiction"]):
        return "disputed"

    if any(word in q for word in [
        "previous", "previously", "historical", "history",
        "used before", "earlier",
    ]):
        return "historical"

    if "why" in q or "reason" in q:
        return "reason"

    return "current"


# ==========================================
# MAIN RETRIEVAL ENGINE
# ==========================================

def answer_question(question):
    memories = get_all_memories()
    relations = get_memory_relations()
    decisions = get_decision_history()

    entity = extract_entity(question, memories)

    if not entity:
        return {
            "answer": (
                "I could not identify an entity in your question. "
                "Please mention an entity already stored in MemoryMesh."
            ),
            "evidence": [],
        }

    entity_memories = [
        memory for memory in memories
        if memory["entity"].lower() == entity.lower()
    ]

    question_type = get_question_type(question)
    requested_context = extract_context(question)

    # Restrict retrieval only when the question explicitly names a context.
    scoped_memories = [
        memory for memory in entity_memories
        if context_matches(memory.get("context"), requested_context)
    ]

    if requested_context and not scoped_memories:
        return {
            "answer": (
                f"No memories were found for {entity} "
                f"in the context '{requested_context}'."
            ),
            "evidence": [],
        }

    # ======================================
    # 1. DISPUTED INFORMATION
    # ======================================

    # A general disputed-memory question does not require an attribute.
    if question_type == "disputed":
        disputed = [
            memory for memory in scoped_memories
            if memory["status"] == "disputed"
        ]

        if not disputed:
            suffix = (
                f" in the context '{requested_context}'"
                if requested_context else ""
            )
            return {
                "answer": f"No disputed memories were found for {entity}{suffix}.",
                "evidence": [],
            }

        descriptions = [
            f"{memory['attribute']}: {memory['value']}"
            f"{format_memory_context(memory)}"
            for memory in disputed
        ]

        return {
            "answer": (
                f"I found {len(disputed)} disputed memory record(s) "
                f"for {entity}: {'; '.join(descriptions)}. "
                "These require verification."
            ),
            "evidence": disputed,
        }

    # ======================================
    # 2. ATTRIBUTE EXTRACTION
    # ======================================

    attribute = extract_attribute(question, scoped_memories)

    if not attribute:
        available = sorted({
            memory["attribute"] for memory in scoped_memories
            if memory.get("attribute")
        })

        if not available:
            return {
                "answer": f"No memories were found for {entity}.",
                "evidence": [],
            }

        return {
            "answer": (
                f"I found {entity}, but could not identify the attribute. "
                f"Available attributes: {', '.join(available)}."
            ),
            "evidence": [],
        }

    relevant = [
        memory for memory in scoped_memories
        if memory["attribute"].lower() == attribute.lower()
    ]

    if not relevant:
        return {
            "answer": f"No stored {attribute} information was found for {entity}.",
            "evidence": [],
        }

    # ======================================
    # DEPENDENCY-SPECIFIC ANSWERING
    # ======================================

    if attribute == "Dependency" and question_type == "current":
        current_dependencies = [
            memory for memory in relevant
            if memory["status"] == "current"
        ]
        disputed_dependencies = [
            memory for memory in relevant
            if memory["status"] == "disputed"
        ]

        if not current_dependencies:
            if disputed_dependencies:
                return {
                    "answer": (
                        f"The dependencies for {entity} cannot be confirmed "
                        "because disputed dependency information exists."
                    ),
                    "evidence": disputed_dependencies,
                }

            return {
                "answer": f"No current dependencies were found for {entity}.",
                "evidence": [],
            }

        descriptions = [
            f"{memory['value']}{format_memory_context(memory)}"
            for memory in current_dependencies
        ]

        answer = (
            f"{entity} depends on {', '.join(descriptions)}."
        )

        if disputed_dependencies:
            disputed_descriptions = [
                f"{memory['value']}{format_memory_context(memory)}"
                for memory in disputed_dependencies
            ]
            answer += (
                " Disputed dependency information also exists: "
                f"{'; '.join(disputed_descriptions)}. Verification is required."
            )

        return {
            "answer": answer,
            "evidence": current_dependencies + disputed_dependencies,
        }

    # ======================================
    # 3. HISTORICAL INFORMATION
    # ======================================

    if question_type == "historical":
        historical = [
            memory for memory in relevant
            if memory["status"] == "historical"
        ]

        if not historical:
            return {
                "answer": f"No historical {attribute} memories were found for {entity}.",
                "evidence": [],
            }

        historical.sort(
            key=lambda memory: (
                memory.get("valid_from") or "",
                memory.get("recorded_at") or "",
            ),
            reverse=True,
        )

        descriptions = [
            f"{memory['value']}{format_memory_context(memory)}"
            for memory in historical
        ]

        return {
            "answer": (
                f"Previous {attribute} values recorded for {entity}: "
                f"{', '.join(descriptions)}."
            ),
            "evidence": historical,
        }

    # ======================================
    # 4. REPLACEMENT REASONING
    # ======================================

    if question_type == "reason":
        relevant_ids = {memory["memory_id"] for memory in relevant}

        relevant_relations = [
            relation for relation in relations
            if relation["relation_type"] == "supersedes"
            and relation["source_memory_id"] in relevant_ids
        ]

        relevant_decisions = [
            decision for decision in decisions
            if decision["memory_id"] in relevant_ids
            and decision["decision"] in ["replace", "modify"]
        ]

        explanations = []

        for relation in relevant_relations:
            new_memory = next(
                (m for m in relevant if m["memory_id"] == relation["source_memory_id"]),
                None,
            )
            old_memory = next(
                (m for m in relevant if m["memory_id"] == relation["target_memory_id"]),
                None,
            )

            if new_memory and old_memory:
                decision_record = next(
                    (d for d in relevant_decisions if d["memory_id"] == new_memory["memory_id"]),
                    None,
                )

                reason = (
                    decision_record["reason"]
                    if decision_record
                    else relation.get("description") or "No reason was recorded."
                )

                explanations.append(
                    f"{entity} changed from {old_memory['value']} "
                    f"to {new_memory['value']}{format_memory_context(new_memory)}. "
                    f"Reason: {reason}"
                )

        return {
            "answer": (
                " ".join(explanations)
                if explanations
                else f"No replacement explanation was found for {entity}."
            ),
            "evidence": relevant_relations,
            "decision_evidence": relevant_decisions,
        }

    # ======================================
    # 5. CURRENT INFORMATION
    # ======================================

    current = [memory for memory in relevant if memory["status"] == "current"]
    disputed = [memory for memory in relevant if memory["status"] == "disputed"]

    if not current:
        if disputed:
            return {
                "answer": (
                    f"The current {attribute} for {entity} cannot be confirmed "
                    "because disputed information exists."
                ),
                "evidence": disputed,
            }

        return {
            "answer": f"No current {attribute} information was found for {entity}.",
            "evidence": [],
        }

    if len(current) > 1:
        descriptions = [
            f"{memory['value']}{format_memory_context(memory)}"
            for memory in current
        ]

        if disputed:
            disputed_descriptions = [
                f"{memory['value']}{format_memory_context(memory)}"
                for memory in disputed
            ]
            answer = (
                f"Multiple current {attribute} memories exist for {entity}: "
                f"{'; '.join(descriptions)}. Disputed values also exist: "
                f"{'; '.join(disputed_descriptions)}. Verification is required."
            )
        else:
            answer = (
                f"Multiple current {attribute} memories exist for {entity}: "
                f"{'; '.join(descriptions)}."
            )

        return {
            "answer": answer,
            "evidence": current + disputed,
        }

    memory = current[0]
    answer = f"{entity}'s current {attribute} is {memory['value']}."

    if memory.get("context"):
        answer += f" Context: {memory['context']}."

    if disputed:
        disputed_descriptions = [
            f"{item['value']}{format_memory_context(item)}"
            for item in disputed
        ]
        answer += (
            " Disputed information also exists: "
            f"{'; '.join(disputed_descriptions)}. This requires verification."
        )

    return {
        "answer": answer,
        "evidence": [memory] + disputed,
    }
