from jarvis.memory.memory_manager import MemoryManager
from jarvis.behavior.confidence_engine import ConfidenceEngine
from jarvis.utils.config_loader import load_config
from datetime import datetime
import schedule

class SuggestionEngine:
    THRESHOLD = 0.7

    def __init__(self, memory_manager: MemoryManager, event_bus):
        self.mm = memory_manager
        self.event_bus = event_bus
        config = load_config()
        self.quiet_hours = config.get("behavior", {}).get("quiet_hours", [])

    def _is_quiet_hours(self) -> bool:
        current_hour = datetime.now().hour
        return current_hour in self.quiet_hours

    def process_activity(self, trigger: str, action: str):
        rows = self.mm.execute("SELECT * FROM learned_patterns WHERE trigger = ? AND action = ?", (trigger, action))
        
        if rows:
            row = rows[0]
            last_seen_str = row["last_seen"]
            try:
                last_seen = datetime.strptime(last_seen_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    last_seen = datetime.fromisoformat(last_seen_str)
                except Exception:
                    last_seen = datetime.now()
                    
            new_score = ConfidenceEngine.calculate_new_score(
                current_score=row["confidence_score"],
                last_seen=last_seen,
                dismiss_count=row["dismiss_count"],
                repetition=True
            )
            self.mm.execute(
                "UPDATE learned_patterns SET confidence_score = ?, last_seen = CURRENT_TIMESTAMP WHERE id = ?",
                (new_score, row["id"])
            )
        else:
            new_score = ConfidenceEngine.BASE_INCREMENT
            self.mm.execute(
                "INSERT INTO learned_patterns (trigger, action, confidence_score, dismiss_count) VALUES (?, ?, ?, ?)",
                (trigger, action, new_score, 0)
            )

    def get_suggestions(self):
        if self._is_quiet_hours():
            return
            
        rows = self.mm.execute("SELECT * FROM learned_patterns WHERE confidence_score >= ?", (self.THRESHOLD,))
        for row in rows:
            suggestion_text = f"Suggestion: Based on your habits, would you like me to '{row['action']}'?"
            self.event_bus.publish("suggestion_ready", {
                "id": row["id"],
                "text": suggestion_text,
                "action": row["action"]
            })

    def dismiss_suggestion(self, pattern_id: int):
        rows = self.mm.execute("SELECT dismiss_count, confidence_score FROM learned_patterns WHERE id = ?", (pattern_id,))
        if rows:
            row = rows[0]
            new_score = ConfidenceEngine.calculate_new_score(
                current_score=row["confidence_score"],
                last_seen=datetime.now(),
                dismiss_count=row["dismiss_count"] + 1,
                repetition=False
            )
            self.mm.execute("UPDATE learned_patterns SET dismiss_count = dismiss_count + 1, confidence_score = ? WHERE id = ?", (new_score, pattern_id))

    def accept_suggestion(self, pattern_id: int):
        self.mm.execute("UPDATE learned_patterns SET dismiss_count = 0 WHERE id = ?", (pattern_id,))
