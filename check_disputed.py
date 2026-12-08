
from database.db import get_all_memories

memories = get_all_memories()

print("\nDISPUTED MEMORIES IN DATABASE\n")

for memory in memories:
    if memory["status"] == "disputed":
        print(memory)
