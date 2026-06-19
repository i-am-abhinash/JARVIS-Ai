from datetime import datetime, timedelta

class SessionTimer:
    def __init__(self):
        self.start_time = datetime.now()
        
    def get_session_duration(self) -> timedelta:
        return datetime.now() - self.start_time
        
    def reset(self):
        self.start_time = datetime.now()
