
import pytest

from core.memory_extractor import extract_memory


TEST_CASES = [
    ("Server A uses Python 3.10.", "Server A", "3.10"),
    ("Server A has migrated to Python 3.12.", "Server A", "3.12"),
    ("Project Atlas uses PostgreSQL.", "Project Atlas", "PostgreSQL"),
    ("Project Atlas migrated to MongoDB.", "Project Atlas", "MongoDB"),
    ("Riya works at Google.", "Riya", "Google"),
    ("Riya moved to Microsoft.", "Riya", "Microsoft"),
    ("The API response time is 200 ms.", "The API", "200 ms"),
    ("The API response time increased to 450 ms.", "The API", "450 ms"),
]


@pytest.mark.parametrize(
    "statement, expected_entity, expected_value",
    TEST_CASES
)
def test_expanded_memory_extraction(
    statement,
    expected_entity,
    expected_value
):
    result = extract_memory(statement)

    assert result is not None, (
        f"Extraction failed for: {statement}"
    )

    assert isinstance(result, dict)

    assert result["entity"] == expected_entity
    assert result["value"] == expected_value

    assert "attribute" in result
    assert "context" in result
