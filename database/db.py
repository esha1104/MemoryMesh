
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone, date


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "memorymesh.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def get_timestamp():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def get_connection():
    """Create and return a database connection."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():
    """Create database tables using schema.sql."""

    connection = get_connection()

    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
            schema = file.read()

        connection.executescript(schema)
        connection.commit()

        print("MemoryMesh database initialized successfully!")

    finally:
        connection.close()


# ==========================================
# ADD A NEW MEMORY
# ==========================================

def add_memory(
    entity,
    attribute,
    value,
    context=None,
    valid_from=None,
    valid_to=None,
    confidence=0.8,
    source=None,
    source_type=None,
    status="current",
    notes=None
):
    """Insert a new memory into the database."""

    memory_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO memories (
                memory_id,
                entity,
                attribute,
                value,
                context,
                valid_from,
                valid_to,
                recorded_at,
                confidence,
                source,
                source_type,
                status,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                memory_id,
                entity,
                attribute,
                value,
                context,
                valid_from,
                valid_to,
                get_timestamp(),
                confidence,
                source,
                source_type,
                status,
                notes
            )
        )

        connection.commit()

        return memory_id

    finally:
        connection.close()


# ==========================================
# RETRIEVE ALL MEMORIES
# ==========================================

def get_all_memories():

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT * FROM memories
            ORDER BY recorded_at DESC
            """
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


# ==========================================
# FIND MEMORIES BY ENTITY AND ATTRIBUTE
# ==========================================

def find_related_memories(entity, attribute):

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM memories
            WHERE LOWER(entity) = LOWER(?)
            AND LOWER(attribute) = LOWER(?)
            ORDER BY recorded_at DESC
            """,
            (entity, attribute)
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


# ==========================================
# UPDATE MEMORY STATUS
# ==========================================

def update_memory_status(memory_id, status):

    allowed_statuses = {
        "current",
        "historical",
        "disputed",
        "rejected"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid memory status")

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE memories
            SET status = ?
            WHERE memory_id = ?
            """,
            (status, memory_id)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


# ==========================================
# ADD MEMORY RELATIONSHIP
# ==========================================

def add_memory_relation(
    source_memory_id,
    target_memory_id,
    relation_type,
    description=None
):

    relation_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO memory_relations (
                relation_id,
                source_memory_id,
                target_memory_id,
                relation_type,
                description,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                relation_id,
                source_memory_id,
                target_memory_id,
                relation_type,
                description,
                get_timestamp()
            )
        )

        connection.commit()

        return relation_id

    finally:
        connection.close()


# ==========================================
# LOG A MEMORY DECISION
# ==========================================

def log_decision(
    memory_id,
    decision,
    reason,
    confidence=0.8
):

    decision_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO decision_logs (
                decision_id,
                memory_id,
                decision,
                reason,
                confidence,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                decision_id,
                memory_id,
                decision,
                reason,
                confidence,
                get_timestamp()
            )
        )

        connection.commit()

        return decision_id

    finally:
        connection.close()


# ==========================================
# RETRIEVE DECISION HISTORY
# ==========================================

def get_decision_history():

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM decision_logs
            ORDER BY timestamp DESC
            """
        )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def close_memory_validity(memory_id, valid_to):
    """
    Mark a memory as historical and set its validity end date.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE memories
            SET status = 'historical',
                valid_to = ?
            WHERE memory_id = ?
            """,
            (valid_to, memory_id)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def get_memory_relations(memory_id=None):
    """
    Retrieve memory relationships.
    If memory_id is provided, retrieve relationships
    involving that particular memory.
    """

    connection = get_connection()

    try:
        if memory_id:

            cursor = connection.execute(
                """
                SELECT *
                FROM memory_relations
                WHERE source_memory_id = ?
                   OR target_memory_id = ?
                ORDER BY created_at DESC
                """,
                (memory_id, memory_id)
            )

        else:

            cursor = connection.execute(
                """
                SELECT *
                FROM memory_relations
                ORDER BY created_at DESC
                """
            )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def resolve_disputed_memory(
    memory_id,
    action,
    reviewed_by="admin",
    reason=None
):
    """
    Resolve a disputed memory.

    action:
        accept - activate the disputed memory and archive
                 the previous current memory.
        reject - mark the disputed memory as rejected.

    All changes are performed in a single transaction.
    """

    if action not in {"accept", "reject"}:
        raise ValueError("Action must be 'accept' or 'reject'.")

    if not reason or not reason.strip():
        raise ValueError("A review reason is required.")

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        disputed = connection.execute(
            """
            SELECT *
            FROM memories
            WHERE memory_id = ?
            """,
            (memory_id,)
        ).fetchone()

        if disputed is None:
            raise ValueError("Memory not found.")

        disputed = dict(disputed)

        if disputed["status"] != "disputed":
            raise ValueError(
                "Only disputed memories can be reviewed."
            )

        today = date.today().isoformat()

        audit_reason = (
            f"Reviewed by {reviewed_by}. "
            f"Action: {action}. Reason: {reason.strip()}"
        )

        if action == "reject":

            connection.execute(
                """
                UPDATE memories
                SET status = 'rejected'
                WHERE memory_id = ?
                """,
                (memory_id,)
            )

            decision = "reject"

        else:

            # Find the currently accepted memories in the
            # same entity, attribute and context.
            current_memories = connection.execute(
                """
                SELECT *
                FROM memories
                WHERE LOWER(entity) = LOWER(?)
                  AND LOWER(attribute) = LOWER(?)
                  AND context IS ?
                  AND status = 'current'
                  AND memory_id != ?
                """,
                (
                    disputed["entity"],
                    disputed["attribute"],
                    disputed["context"],
                    memory_id
                )
            ).fetchall()

            # Archive old current memories.
            for old in current_memories:

                old = dict(old)

                connection.execute(
                    """
                    UPDATE memories
                    SET status = 'historical',
                        valid_to = ?
                    WHERE memory_id = ?
                    """,
                    (today, old["memory_id"])
                )

                # Preserve the replacement relationship.
                relation_id = str(uuid.uuid4())

                connection.execute(
                    """
                    INSERT OR IGNORE INTO memory_relations (
                        relation_id,
                        source_memory_id,
                        target_memory_id,
                        relation_type,
                        description,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        relation_id,
                        memory_id,
                        old["memory_id"],
                        "supersedes",
                        (
                            f"Human review accepted "
                            f"{disputed['value']} over "
                            f"{old['value']}."
                        ),
                        get_timestamp()
                    )
                )

            # Activate the accepted disputed memory.
            connection.execute(
                """
                UPDATE memories
                SET status = 'current',
                    valid_from = COALESCE(valid_from, ?)
                WHERE memory_id = ?
                """,
                (today, memory_id)
            )

            decision = "replace" if current_memories else "modify"

        # Record the human review decision.
        connection.execute(
            """
            INSERT INTO decision_logs (
                decision_id,
                memory_id,
                decision,
                reason,
                confidence,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                memory_id,
                decision,
                audit_reason,
                disputed["confidence"],
                get_timestamp()
            )
        )

        connection.commit()

        return {
            "success": True,
            "action": action,
            "memory_id": memory_id,
            "entity": disputed["entity"],
            "value": disputed["value"],
            "decision": decision,
            "reviewed_by": reviewed_by,
            "reason": reason.strip()
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

