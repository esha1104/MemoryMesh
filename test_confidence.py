
import pytest

from core.confidence_engine import calculate_confidence
from services.provenance import create_provenance


@pytest.mark.parametrize(
    "source_type, source_verified, expected_confidence, expected_level",
    [
        ("official_document", True, 1.0, "HIGH"),
        ("user_statement", False, 0.75, "MEDIUM"),
        ("unknown", False, 0.4, "LOW"),
    ],
)
def test_calculate_confidence(
    source_type,
    source_verified,
    expected_confidence,
    expected_level
):
    result = calculate_confidence(
        source_type=source_type,
        source_verified=source_verified
    )

    assert isinstance(result, dict)
    assert result["confidence"] == expected_confidence
    assert result["level"] == expected_level


@pytest.mark.parametrize(
    "source_type, verified",
    [
        ("official_document", True),
        ("user_statement", False),
        ("unknown", False),
    ],
)
def test_create_provenance(source_type, verified):

    provenance = create_provenance(
        source="Test source",
        source_type=source_type,
        verified=verified
    )

    assert provenance is not None
