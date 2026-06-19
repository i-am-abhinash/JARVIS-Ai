FRUSTRATION_KEYWORDS = [
    "damn", "shit", "fuck", "stop", "stupid", "idiot", "not working",
    "hate", "cancel", "ugh", "annoying", "bad"
]

def contains_frustration(text: str) -> bool:
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in FRUSTRATION_KEYWORDS)
