from jarvis.memory.memory_manager import MemoryManager

class ActivityLogger:
    def __init__(self, memory_manager: MemoryManager):
        self.mm = memory_manager

    def log_activity(self, trigger: str, action: str):
        self.mm.execute_insert(
            "INSERT INTO activity_logs (trigger, action) VALUES (?, ?)",
            (trigger, action)
        )
