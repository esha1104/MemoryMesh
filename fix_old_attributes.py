
import sqlite3

from database.db import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("""
    UPDATE memories
    SET attribute = 'Technology'
    WHERE LOWER(attribute) IN (
        'uses',
        'use',
        'programming language',
        'database'
    )
""")

updated = cursor.rowcount

conn.commit()
conn.close()

print(f"Successfully updated {updated} memory records.")
