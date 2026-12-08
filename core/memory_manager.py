
from datetime import date

from database.db import (
    add_memory,
    find_related_memories,
    get_all_memories,
    get_memory_relations,
    close_memory_validity,
    add_memory_relation,
    log_decision
)

from core.conflict_detector import detect_conflict
from core.confidence_engine import calculate_confidence
from services.provenance import create_provenance


def process_dependency(memory):
    """
    Store an entity dependency and connect its memory records
    through a directed depends_on relationship.

    Direction:
        dependent entity -> dependency target
    """

    entity = memory["entity"]
    target_entity = memory["target_entity"]
    context = memory.get("context")

    source_type = memory.get("source_type", "user_statement")

    provenance = create_provenance(
        source=memory.get("source_text", "Unknown"),
        source_type=source_type,
        submitted_by=memory.get("submitted_by", "user"),
        verified=memory.get("source_verified", False)
    )

    confidence_result = calculate_confidence(
        source_type=source_type,
        source_verified=memory.get("source_verified", False)
    )

    confidence = confidence_result["confidence"]
    today = date.today().isoformat()

    all_memories = get_all_memories()

    # =====================================
    # STEP 1: FIND AN EXISTING DEPENDENCY
    # =====================================

    dependency_memories = [
        item for item in all_memories
        if (
            item["entity"].strip().lower() == entity.strip().lower()
            and item["attribute"].strip().lower() == "dependency"
            and item["value"].strip().lower()
            == target_entity.strip().lower()
            and (item.get("context") or "").strip().lower()
            == (context or "").strip().lower()
        )
    ]

    current_dependency = next(
        (
            item for item in dependency_memories
            if item["status"] == "current"
        ),
        None
    )

    if current_dependency:
        dependency_memory_id = current_dependency["memory_id"]
        dependency_created = False

    else:
        dependency_memory_id = add_memory(
            entity=entity,
            attribute="Dependency",
            value=target_entity,
            context=context,
            valid_from=today,
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current"
        )

        dependency_created = True

    # =====================================
    # STEP 2: FIND THE TARGET ENTITY
    # =====================================

    target_memories = [
        item for item in all_memories
        if item["entity"].strip().lower()
        == target_entity.strip().lower()
    ]

    current_targets = [
        item for item in target_memories
        if item["status"] == "current"
    ]

    if current_targets:
        target_memory = current_targets[0]

    elif target_memories:
        target_memory = target_memories[0]

    else:
        # Create a minimal entity anchor because the
        # relationship requires a valid target memory ID.
        target_memory_id = add_memory(
            entity=target_entity,
            attribute="Entity",
            value=target_entity,
            valid_from=today,
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current",
            notes="Entity anchor created for a dependency relationship."
        )

        target_memory = {
            "memory_id": target_memory_id,
            "entity": target_entity,
            "attribute": "Entity",
            "value": target_entity,
            "status": "current"
        }

    target_memory_id = target_memory["memory_id"]

    # =====================================
    # STEP 3: CHECK EXISTING RELATIONSHIP
    # =====================================

    existing_relations = get_memory_relations(
        dependency_memory_id
    )

    relationship_exists = any(
        relation["source_memory_id"] == dependency_memory_id
        and relation["target_memory_id"] == target_memory_id
        and relation["relation_type"] == "depends_on"
        for relation in existing_relations
    )

    if not relationship_exists:

        add_memory_relation(
            source_memory_id=dependency_memory_id,
            target_memory_id=target_memory_id,
            relation_type="depends_on",
            description=(
                f"{entity} depends on {target_entity}"
                + (f" in {context}" if context else "")
            )
        )

    # =====================================
    # STEP 4: LOG THE DECISION
    # =====================================

    if dependency_created:
        log_decision(
            dependency_memory_id,
            "store",
            f"Dependency recorded: {entity} depends on {target_entity}.",
            confidence
        )

    return {
        "decision": (
            "DEPENDENCY"
            if dependency_created or not relationship_exists
            else "DUPLICATE"
        ),
        "message": (
            "Dependency relationship created successfully."
            if dependency_created or not relationship_exists
            else "This dependency relationship already exists."
        ),
        "memory_id": dependency_memory_id,
        "target_memory_id": target_memory_id,
        "relationship": "depends_on",
        "entity": entity,
        "target_entity": target_entity,
        "confidence": confidence_result,
        "provenance": provenance
    }


def process_memory(memory):
    """
    Process incoming information and manage memory automatically.
    """

    # Dependency records use a separate processing path.
    if memory.get("record_type") == "dependency":
        return process_dependency(memory)

    entity = memory["entity"]
    attribute = memory["attribute"]
    value = memory["value"]

    # =====================================
    # STEP 1: GENERATE PROVENANCE
    # =====================================

    source_type = memory.get("source_type", "user_statement")

    provenance = create_provenance(
        source=memory.get("source_text", "Unknown"),
        source_type=source_type,
        submitted_by=memory.get("submitted_by", "user"),
        verified=memory.get("source_verified", False)
    )

    # =====================================
    # STEP 2: CALCULATE CONFIDENCE
    # =====================================

    confidence_result = calculate_confidence(
        source_type=source_type,
        source_verified=memory.get("source_verified", False)
    )

    confidence = confidence_result["confidence"]

    # =====================================
    # STEP 3: FIND EXISTING MEMORIES
    # =====================================

    existing = find_related_memories(entity, attribute)

    result = detect_conflict(memory, existing)

    decision = result["type"]
    reason = result["reason"]

    today = date.today().isoformat()

    # =====================================
    # CASE 1: DUPLICATE
    # =====================================

    if decision == "DUPLICATE":

        old_memory = result["matched_memory"]

        log_decision(
            old_memory["memory_id"],
            "store",
            "Duplicate information ignored.",
            old_memory["confidence"]
        )

        return {
            "decision": "DUPLICATE",
            "message": "Memory already exists.",
            "memory_id": old_memory["memory_id"],
            "confidence": {
                "confidence": old_memory["confidence"],
                "level": "EXISTING"
            },
            "provenance": provenance
        }

    # =====================================
    # CASE 2: NEW MEMORY
    # =====================================

    if decision == "NEW":

        new_id = add_memory(
            entity=entity,
            attribute=attribute,
            value=value,
            context=memory.get("context"),
            valid_from=memory.get("valid_from"),
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current"
        )

        log_decision(
            new_id,
            "store",
            "New memory stored.",
            confidence
        )

        return {
            "decision": "NEW",
            "message": "New memory stored successfully.",
            "memory_id": new_id,
            "confidence": confidence_result,
            "provenance": provenance
        }

    # =====================================
    # CASE 3: REPLACE / UPDATE
    # =====================================

    if decision == "UPDATE":

        current_memories = [
            item for item in existing
            if item["status"] == "current"
            and item["context"] == memory.get("context")
        ]

        new_id = add_memory(
            entity=entity,
            attribute=attribute,
            value=value,
            context=memory.get("context"),
            valid_from=memory.get("valid_from") or today,
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current"
        )

        for old in current_memories:

            close_memory_validity(old["memory_id"], today)

            add_memory_relation(
                source_memory_id=new_id,
                target_memory_id=old["memory_id"],
                relation_type="supersedes",
                description=f"{old['value']} superseded by {value}"
            )

        log_decision(
            new_id,
            "replace",
            reason,
            confidence
        )

        return {
            "decision": "UPDATE",
            "message": "Old memory archived and new memory activated.",
            "memory_id": new_id,
            "confidence": confidence_result,
            "provenance": provenance
        }

    # =====================================
    # CASE 4: MODIFY
    # =====================================

    if decision == "MODIFY":

        old_memory = result.get("matched_memory")

        if not old_memory:
            return {
                "decision": "NEEDS_REVIEW",
                "message": (
                    "Modification requested, but no matching "
                    "current memory was found."
                ),
                "confidence": confidence_result,
                "provenance": provenance
            }

        new_id = add_memory(
            entity=entity,
            attribute=attribute,
            value=value,
            context=memory.get("context"),
            valid_from=memory.get("valid_from") or today,
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current"
        )

        close_memory_validity(
            old_memory["memory_id"],
            today
        )

        add_memory_relation(
            source_memory_id=new_id,
            target_memory_id=old_memory["memory_id"],
            relation_type="modifies",
            description=(
                f"Memory refined from '{old_memory['value']}' "
                f"to '{value}'"
            )
        )

        log_decision(
            new_id,
            "modify",
            reason,
            confidence
        )

        return {
            "decision": "MODIFY",
            "message": (
                "Existing memory refined. Previous version "
                "preserved as historical."
            ),
            "memory_id": new_id,
            "previous_memory_id": old_memory["memory_id"],
            "confidence": confidence_result,
            "provenance": provenance
        }

    # =====================================
    # CASE 5: CONTRADICTION
    # =====================================

    if decision == "CONTRADICTION":

        new_id = add_memory(
            entity=entity,
            attribute=attribute,
            value=value,
            context=memory.get("context"),
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="disputed"
        )

        for old in existing:

            if old["status"] == "current":

                add_memory_relation(
                    source_memory_id=new_id,
                    target_memory_id=old["memory_id"],
                    relation_type="contradicts",
                    description="Conflicting information detected."
                )

        log_decision(
            new_id,
            "flag_for_review",
            reason,
            confidence
        )

        return {
            "decision": "CONTRADICTION",
            "message": "Conflicting information stored for review.",
            "memory_id": new_id,
            "confidence": confidence_result,
            "provenance": provenance
        }

    # =====================================
    # CASE 6: COEXIST
    # =====================================

    if decision == "COEXIST":

        new_id = add_memory(
            entity=entity,
            attribute=attribute,
            value=value,
            context=memory.get("context"),
            confidence=confidence,
            source=provenance["source"],
            source_type=provenance["source_type"],
            status="current"
        )

        log_decision(
            new_id,
            "coexist",
            reason,
            confidence
        )

        return {
            "decision": "COEXIST",
            "message": "Both contextual memories preserved.",
            "memory_id": new_id,
            "confidence": confidence_result,
            "provenance": provenance
        }

    # =====================================
    # DEFAULT CASE
    # =====================================

    return {
        "decision": "NEEDS_REVIEW",
        "message": "Memory requires manual verification.",
        "confidence": confidence_result,
        "provenance": provenance
    }
