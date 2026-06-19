from jarvis.memory.preferences_repo import PreferencesRepo
from jarvis.personality.tone_rules import ToneRules

class StyleProfiler:
    def __init__(self, prefs: PreferencesRepo):
        self.prefs = prefs
        
    def process_input(self, user_input: str):
        lower_input = user_input.lower()
        if "be more concise" in lower_input or "shorter" in lower_input:
            self.prefs.set("style_preference", "very concise and brief")
            return
        elif "explain more" in lower_input or "detailed" in lower_input:
            self.prefs.set("style_preference", "detailed and comprehensive")
            return
            
        tone = ToneRules.detect_tone(user_input)
        current_style = self.prefs.get("style_preference", "helpful and concise")
        
        if tone["casual"] and tone["emoji"]:
            if "casual" not in current_style:
                self.prefs.set("style_preference", "casual, friendly, and use emojis")
        elif tone["concise"]:
            if "concise" not in current_style and "brief" not in current_style:
                self.prefs.set("style_preference", "helpful and concise")
