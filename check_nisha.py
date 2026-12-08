
from database.db import get_all_memories

memories = get_all_memories()

print("\nMEMORIES STORED FOR NISHA")
print("=" * 60)

for memory in memories:
    if memory.get("entity", "").lower() == "nisha":
        print({
            "entity": memory.get("entity"),
            "attribute": memory.get("attribute"),
            "value": memory.get("value"),
            "context": memory.get("context"),
            "status": memory.get("status")
        })
