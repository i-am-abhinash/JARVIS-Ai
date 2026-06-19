import re
from typing import Callable, List, Dict

class CommandParser:
    def __init__(self):
        self.patterns = {
            "open": re.compile(r"\b(?:open|launch|start)\b\s+(.+)", re.IGNORECASE),
            "search": re.compile(r"\b(?:search|find)\b\s+(.+)", re.IGNORECASE),
            "delete": re.compile(r"\b(?:delete|remove|kill)\b\s+(.+)", re.IGNORECASE),
            "close": re.compile(r"\b(?:close)\b\s+(.+)", re.IGNORECASE),
            "screenshot": re.compile(r"\b(?:screenshot|capture screen)\b", re.IGNORECASE)
        }

    def parse(self, text: str) -> List[Dict]:
        """Parses text and returns a list of action dictionaries."""
        actions = []
        # Handle 'and' splitting for multiple commands
        parts = re.split(r'\s+and\s+', text, flags=re.IGNORECASE)
        
        for part in parts:
            part_matched = False
            for action, pattern in self.patterns.items():
                match = pattern.search(part)
                if match:
                    target = match.group(1).strip() if len(match.groups()) > 0 else ""
                    
                    needs_confirmation = False
                    if action == "delete":
                        needs_confirmation = True
                            
                    actions.append({"action": action, "target": target, "needs_confirmation": needs_confirmation})
                    part_matched = True
                    break
            
            if not part_matched:
                pass
                
        if not actions:
            return [{"action": "chat", "target": text}]
            
        return actions
