from jarvis.memory.memory_manager import MemoryManager
from typing import List, Dict

class NotesRepo:
    def __init__(self, memory_manager: MemoryManager):
        self.mm = memory_manager

    def add_note(self, title: str, content: str) -> int:
        return self.mm.execute_insert(
            "INSERT INTO notes (title, content) VALUES (?, ?)",
            (title, content)
        )

    def get_all_notes(self) -> List[Dict]:
        rows = self.mm.execute("SELECT id, title, content, created_at FROM notes ORDER BY created_at DESC")
        return [dict(row) for row in rows]
        
    def delete_note(self, note_id: int):
        self.mm.execute("DELETE FROM notes WHERE id = ?", (note_id,))
