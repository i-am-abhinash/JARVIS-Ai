from datetime import datetime, timedelta

class ErrorBurstDetector:
    def __init__(self, threshold: int = 3, time_window_seconds: int = 60):
        self.threshold = threshold
        self.time_window = timedelta(seconds=time_window_seconds)
        self.errors = []
        
    def log_error(self):
        now = datetime.now()
        self.errors.append(now)
        self.errors = [t for t in self.errors if now - t <= self.time_window]
        
    def is_burst(self) -> bool:
        return len(self.errors) >= self.threshold
