
from datetime import date


def analyze_temporal_validity(memory):

    today = date.today()

    valid_from = memory.get("valid_from")
    valid_to = memory.get("valid_to")

    start_date = (
        date.fromisoformat(valid_from)
        if valid_from else None
    )

    end_date = (
        date.fromisoformat(valid_to)
        if valid_to else None
    )

    if start_date and start_date > today:

        return "FUTURE"

    if end_date and end_date < today:

        return "HISTORICAL"

    return "CURRENT"


def compare_temporal_validity(old_memory, new_memory):

    old_start = old_memory.get("valid_from")
    new_start = new_memory.get("valid_from")

    if not old_start or not new_start:

        return "INSUFFICIENT_DATE_INFORMATION"

    if new_start > old_start:

        return "NEWER"

    if new_start < old_start:

        return "OLDER"

    return "SAME_TIME"
