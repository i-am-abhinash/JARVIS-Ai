from jarvis.core.llm_client import LLMClient
from jarvis.memory.memory_manager import MemoryManager
from jarvis.memory.preferences_repo import PreferencesRepo
from jarvis.personality.style_profiler import StyleProfiler

class ChatSession:
    def __init__(self, mm=None):
        self.history = []
        self.mm = mm or MemoryManager()
        self.prefs = PreferencesRepo(self.mm)
        self.style_profiler = StyleProfiler(self.prefs)
        self.llm = LLMClient()

    def _get_dynamic_system_prompt(self) -> str:
        user_name = self.prefs.get("user_name", "User")
        style = self.prefs.get("style_preference", "helpful and concise")
        last_topic = self.prefs.get("last_topic", "none")
        return f"You are Jarvis, an Adaptive Personal Desktop AI Assistant. The user's name is {user_name}. Your style preference is {style}. The last topic discussed was {last_topic}."

    def add_user_message(self, text: str):
        self.history.append({"role": "user", "content": text})
        self.mm.execute_insert("INSERT INTO conversations (role, content) VALUES (?, ?)", ("user", text))
        self.style_profiler.process_input(text)

    def add_assistant_message(self, text: str):
        self.history.append({"role": "assistant", "content": text})
        self.mm.execute_insert("INSERT INTO conversations (role, content) VALUES (?, ?)", ("assistant", text))
        
        if len(text) > 10:
            self.prefs.set("last_topic", text[:50] + "...")

    def get_response(self) -> str:
        from jarvis.context.context_snapshot import get_context
        ctx = get_context(self.mm)
        
        ctx_prompt = f"\n\nCURRENT CONTEXT:\nTime: {ctx['time_of_day']}\n"
        if not ctx['privacy_mode']:
            ctx_prompt += f"Active App: {ctx['active_app']}\nWindow Title: {ctx['window_title']}\n"
        else:
            ctx_prompt += "Privacy Mode is ON. System context is hidden.\n"
            
        full_system_prompt = self._get_dynamic_system_prompt() + ctx_prompt
        
        response = self.llm.chat(self.history, full_system_prompt)
        self.add_assistant_message(response)
        return response

    def clear(self):
        self.history = []
