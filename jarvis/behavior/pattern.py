from dataclasses import dataclass
from datetime import datetime

@dataclass
class Pattern:
    trigger: str
    action: str
    confidence_score: float
    last_seen: datetime
    dismiss_count: int
