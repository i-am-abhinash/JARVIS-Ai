class ToneRules:
    @staticmethod
    def detect_tone(user_input: str) -> dict:
        """Analyze user input for tone cues."""
        text = user_input.lower()
        
        casual = any(word in text for word in ["hey", "hi", "thanks", "cool", "dude", "bro", "lol", "haha"])
        emoji = any(char in text for char in ["\U0001f60a", "\U0001f602", "\U0001f44d", ":)", ":D", "\U0001f914"])
        concise = len(text.split()) < 5
        
        return {
            "casual": casual,
            "emoji": emoji,
            "concise": concise,
            "length": len(text.split())
        }
