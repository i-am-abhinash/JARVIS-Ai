from datetime import datetime

class ConfidenceEngine:
    """
    Explicit documented formula for confidence:
    - Base increment per repetition: +0.2
    - Time decay: -0.05 per day since last_seen
    - Dismissal penalty: -0.4 per dismissal. If dismiss_count >= 2, score is heavily suppressed (-10.0)
    - Max score: 1.0, Min score: -10.0
    """
    
    BASE_INCREMENT = 0.2
    DECAY_PER_DAY = 0.05
    DISMISS_PENALTY = 0.4
    
    @staticmethod
    def calculate_new_score(current_score: float, last_seen: datetime, dismiss_count: int, repetition: bool = True) -> float:
        # 1. Calculate time decay
        now = datetime.now()
        days_passed = max(0, (now - last_seen).days)
        decay = days_passed * ConfidenceEngine.DECAY_PER_DAY
        
        score = current_score - decay
        
        # 2. Apply dismissal suppression
        if dismiss_count >= 2:
            return -10.0 # Strongly suppressed
            
        score -= (dismiss_count * ConfidenceEngine.DISMISS_PENALTY)
        
        # 3. Add repetition increment
        if repetition:
            score += ConfidenceEngine.BASE_INCREMENT
            
        return max(-10.0, min(1.0, score))
