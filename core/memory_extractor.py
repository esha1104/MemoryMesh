import re


def split_context(raw_value):
    """
    Separate a value from a supported context suffix.

    Examples:
        Python for her college project -> ("Python", "college project")
        Java for her internship -> ("Java", "internship")
    """
    pattern = (
        r"^(.*?)\s+"
        r"(?:for|during|in)\s+"
        r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
        r"(.+?)\s*$"
    )
    match = re.match(pattern, raw_value.strip(), re.IGNORECASE)

    if match:
        value = match.group(1).strip()
        context = match.group(2).strip().rstrip(".")
        return value, context

    return raw_value.strip().rstrip("."), None


def split_statements(text):
    """
    Split a user input containing multiple sentences into individual
    statements. Decimal points in values such as Python 3.12 are preserved.
    """
    if not text or not text.strip():
        return []

    # Newlines always separate input statements. Sentence punctuation
    # separates statements when followed by whitespace and a capital letter.
    chunks = re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z])", text.strip())
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def extract_memory(text):
    """
    Extract one structured memory from a supported natural-language statement.

    Returns:
        entity, attribute, value, context, intent, source_text

    This is a rule-based extractor, not unrestricted NLP.
    """
    if not text or not text.strip():
        return None

    text = text.strip()

    def build_memory(entity, attribute, raw_value, intent):
        value, context = split_context(raw_value)
        return {
            "entity": entity.strip(),
            "attribute": attribute.strip(),
            "value": value.strip(),
            "context": context,
            "intent": intent,
            "source_text": text
        }

    # 1. PYTHON VERSION STATEMENTS
    python_patterns = [
        (
            r"^(?P<entity>.+?)\s+(?:uses|runs|is running)\s+"
            r"Python\s+(?P<version>\d+(?:\.\d+)+)"
            r"(?:\s+(?:for|during|in)\s+"
            r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
            r"(?P<context>.+?))?\.?$",
            "statement"
        ),
        (
            r"^(?P<entity>.+?)\s+"
            r"(?:has migrated to|migrated to|upgraded to|"
            r"has upgraded to|switched to)\s+"
            r"Python\s+(?P<version>\d+(?:\.\d+)+)"
            r"(?:\s+(?:for|during|in)\s+"
            r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
            r"(?P<context>.+?))?\.?$",
            "update"
        )
    ]

    for pattern, intent in python_patterns:
        match = re.match(pattern, text, re.IGNORECASE)
        if match:
            data = match.groupdict()
            memory = build_memory(
                data["entity"], "Python version", data["version"], intent
            )
            memory["context"] = (
                data.get("context").strip().rstrip(".")
                if data.get("context") else None
            )
            return memory

    # 2. TECHNOLOGY / DATABASE STATEMENTS
    technology_patterns = [
        (
            r"^(?P<entity>.+?)\s+"
            r"(?:uses|utilizes|works with|runs on)\s+"
            r"(?P<technology>.+?)\.?$",
            "statement"
        ),
        (
            r"^(?P<entity>.+?)\s+"
            r"(?:has migrated to|migrated to|switched to|"
            r"has switched to|upgraded to|has upgraded to)\s+"
            r"(?P<technology>.+?)\.?$",
            "update"
        )
    ]

    for pattern, intent in technology_patterns:
        match = re.match(pattern, text, re.IGNORECASE)
        if match:
            data = match.groupdict()
            return build_memory(
                data["entity"], "Technology", data["technology"], intent
            )

    # 3. EMPLOYMENT / ORGANIZATION STATEMENTS
    employment_patterns = [
        (
            r"^(?P<entity>.+?)\s+"
            r"(?:works at|is employed at|works for|is working at)\s+"
            r"(?P<organization>.+?)\.?$",
            "statement"
        ),
        (
            r"^(?P<entity>.+?)\s+"
            r"(?:moved to|joined|switched to|has joined)\s+"
            r"(?P<organization>.+?)\.?$",
            "update"
        )
    ]

    for pattern, intent in employment_patterns:
        match = re.match(pattern, text, re.IGNORECASE)
        if match:
            data = match.groupdict()
            return build_memory(
                data["entity"], "Employer", data["organization"], intent
            )

    # 4. NUMERIC METRIC STATEMENTS
    metric_patterns = [
        (
            r"^(?P<entity>.+?)\s+"
            r"(?P<attribute>response time|latency|accuracy|memory usage|"
            r"CPU usage|error rate|throughput)\s+"
            r"(?:is|was|equals|stands at)\s+"
            r"(?P<value>\d+(?:\.\d+)?\s*"
            r"(?:%|ms|s|seconds?|MB|GB|requests/sec|req/s))"
            r"(?:\s+(?:for|during|in)\s+"
            r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
            r"(?P<context>.+?))?\.?$",
            "statement"
        ),
        (
            r"^(?P<entity>.+?)\s+"
            r"(?P<attribute>response time|latency|accuracy|memory usage|"
            r"CPU usage|error rate|throughput)\s+"
            r"(?:increased|decreased|rose|fell|improved|dropped)\s+to\s+"
            r"(?P<value>\d+(?:\.\d+)?\s*"
            r"(?:%|ms|s|seconds?|MB|GB|requests/sec|req/s))"
            r"(?:\s+(?:for|during|in)\s+"
            r"(?:(?:my|his|her|their|our|the|a|an)\s+)?"
            r"(?P<context>.+?))?\.?$",
            "update"
        )
    ]

    for pattern, intent in metric_patterns:
        match = re.match(pattern, text, re.IGNORECASE)
        if match:
            data = match.groupdict()
            memory = build_memory(
                data["entity"],
                data["attribute"].capitalize(),
                data["value"],
                intent
            )
            memory["context"] = (
                data.get("context").strip().rstrip(".")
                if data.get("context") else None
            )
            return memory

    return None


def extract_memories(text):
    """
    Extract every supported statement from a multi-sentence input.

    Unsupported sentences are reported separately so the caller can avoid
    silently pretending they were stored.
    """
    extracted = []
    unsupported = []

    for statement in split_statements(text):
        memory = extract_memory(statement)
        if memory is None:
            unsupported.append(statement)
        else:
            extracted.append(memory)

    return extracted, unsupported
