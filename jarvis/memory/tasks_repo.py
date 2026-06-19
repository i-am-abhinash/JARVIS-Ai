from jarvis.memory.memory_manager import MemoryManager
from typing import List, Dict

class TasksRepo:
    def __init__(self, memory_manager: MemoryManager):
        self.mm = memory_manager

    def add_task(self, description: str) -> int:
        return self.mm.execute_insert(
            "INSERT INTO tasks (description) VALUES (?)",
            (description,)
        )

    def get_pending_tasks(self) -> List[Dict]:
        rows = self.mm.execute("SELECT id, description, status, created_at FROM tasks WHERE status = 'pending' ORDER BY created_at ASC")
        return [dict(row) for row in rows]
        
    def mark_completed(self, task_id: int):
        self.mm.execute("UPDATE tasks SET status = 'completed' WHERE id = ?", (task_id,))
