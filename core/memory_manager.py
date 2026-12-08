
from datetime import date

from database.db import (
    add_memory,
    find_related_memories,
    close_memory_validity,
    add_memory_relation,
    log_decision
)

from core.conflict_detector import detect_conflict
from core.confidence_engine import calculate_confidence
from services.provenance import create_provenance


def process_memory(memory):
    """
    Process incoming information and manage memory automatically.
    """

    entity = memory["entity"]
    attribute = memory["attribute"]
    value = memory["value"]

    # =====================================
    # STEP 1: GENERATE PROVENANCE
    # =====================================

    source_type = memory.get(
        "source_type",
        "user_statement"
    )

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

    existing = find_related_memories(
        entity,
        attribute
    )

    result = detect_conflict(
        memory,
        existing
    )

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
    # CASE 3: UPDATE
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

            close_memory_validity(
                old["memory_id"],
                today
            )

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
    # CASE 4: CONTRADICTION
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
    # CASE 5: COEXIST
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
