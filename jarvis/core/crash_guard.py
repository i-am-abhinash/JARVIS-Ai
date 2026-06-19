import sys
import traceback
from datetime import datetime
from jarvis.utils.logger import get_logger

log = get_logger("crash_guard")
from pathlib import Path
from typing import Callable, Any

def setup_crash_logger():
    # Ensure log directory exists
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"crash_{timestamp}.log"
    return log_file

def crash_guard(func: Callable) -> Callable:
    """Top-level try/except wrapper that logs full traceback and exits gracefully."""
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            log_file = setup_crash_logger()
            error_msg = f"FATAL CRASH: {type(e).__name__}: {str(e)}\n"
            
            with open(log_file, "w", encoding="utf-8") as f:
                f.write(error_msg)
                f.write(traceback.format_exc())
            
            log.error(f"A fatal error occurred: {str(e)}")
            log.info(f"Full crash log saved to: {log_file}")
            sys.exit(1)
            
    return wrapper
