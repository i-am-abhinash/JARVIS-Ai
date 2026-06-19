import pandas as pd
from jarvis.memory.memory_manager import MemoryManager

def show_patterns(mm: MemoryManager) -> str:
    rows = mm.execute("SELECT trigger, action, confidence_score, dismiss_count FROM learned_patterns ORDER BY confidence_score DESC")
    if not rows:
        return "No patterns learned yet."
        
    df = pd.DataFrame([dict(row) for row in rows])
    return "\n--- Learned Patterns Dashboard ---\n" + df.to_string(index=False) + "\n----------------------------------"
