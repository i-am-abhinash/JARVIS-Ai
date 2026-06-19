from jarvis.personality.style_profiler import StyleProfiler
from jarvis.memory.preferences_repo import PreferencesRepo

def test_style_profiler_explicit_override(memory_manager):
    prefs = PreferencesRepo(memory_manager)
    profiler = StyleProfiler(prefs)
    
    profiler.process_input("Please be more concise.")
    assert prefs.get("style_preference") == "very concise and brief"

def test_style_profiler_implicit_tone(memory_manager):
    prefs = PreferencesRepo(memory_manager)
    profiler = StyleProfiler(prefs)
    
    profiler.process_input("hey dude lol :)")
    assert "casual" in prefs.get("style_preference")
