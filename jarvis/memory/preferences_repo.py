from jarvis.memory.memory_manager import MemoryManager

class PreferencesRepo:
    def __init__(self, memory_manager: MemoryManager):
        self.mm = memory_manager

    def set(self, key: str, value: str):
        self.mm.execute(
            "INSERT INTO preferences (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value)
        )

    def get(self, key: str, default: str = None) -> str:
        rows = self.mm.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        if rows:
            return rows[0]["value"]
        return default
