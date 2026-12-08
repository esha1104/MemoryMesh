
def calculate_confidence(
    source_type,
    source_verified=False,
    supporting_evidence=0,
    conflicting_evidence=0
):
    """
    Calculate a transparent memory reliability score.

    Returns a score between 0 and 1.
    """

    source_scores = {
        "official_document": 0.95,
        "verified_database": 0.95,
        "verified_user": 0.90,
        "user_statement": 0.75,
        "conversation": 0.70,
        "unknown": 0.40
    }

    score = source_scores.get(
        source_type,
        0.40
    )

    if source_verified:
        score += 0.10

    score += min(supporting_evidence, 5) * 0.03

    score -= min(conflicting_evidence, 5) * 0.10

    score = max(0.0, min(1.0, score))

    if score >= 0.80:
        level = "HIGH"

    elif score >= 0.55:
        level = "MEDIUM"

    else:
        level = "LOW"

    return {
        "confidence": round(score, 2),
        "level": level
    }
