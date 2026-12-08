
from datetime import datetime, timezone


def create_provenance(
    source,
    source_type,
    submitted_by="user",
    verified=False
):
    """
    Generate provenance information for a memory.
    """

    return {
        "source": source,
        "source_type": source_type,
        "submitted_by": submitted_by,
        "verified": verified,
        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def explain_provenance(memory):

    return {
        "memory_id": memory["memory_id"],
        "source": memory.get("source"),
        "source_type": memory.get("source_type"),
        "recorded_at": memory.get("recorded_at"),
        "confidence": memory.get("confidence"),
        "status": memory.get("status")
    }
