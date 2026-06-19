import os
import subprocess
from openai import OpenAI
from jarvis.utils.config_loader import load_config

class LLMClient:
    def __init__(self):
        self.config = load_config()
        self.mode = self.config.get("llm", {}).get("mode", "api")
        self.provider = self.config.get("llm", {}).get("provider", "gemini")
        self.model_name = self.config.get("llm", {}).get("model", "gemini-1.5-flash")
        
        self.openai_client = None
        if self.mode in ["api", "hybrid"]:
            import dotenv
            dotenv.load_dotenv()
            
            if self.provider == "gemini":
                api_key = os.environ.get("GEMINI_API_KEY")
                if api_key:
                    self.openai_client = OpenAI(api_key=api_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
                else:
                    raise ValueError("ConfigError: GEMINI_API_KEY not found in environment, but required for gemini provider in api mode.")
            else:
                api_key = os.environ.get("OPENAI_API_KEY")
                if api_key:
                    self.openai_client = OpenAI(api_key=api_key)
                else:
                    raise ValueError("ConfigError: OPENAI_API_KEY not found in environment, but required for openai provider in api mode.")

    def chat(self, messages, system_prompt=None):
        msgs = []
        if system_prompt:
            msgs.append({"role": "system", "content": system_prompt})
        msgs.extend(messages)
        
        if self.mode == "api":
            return self._call_api(msgs)
        elif self.mode == "ollama":
            return self._call_ollama(msgs)
        elif self.mode == "hybrid":
            try:
                return self._call_ollama(msgs)
            except Exception:
                return self._call_api(msgs)
        return "Error: Unknown LLM mode."

    def _call_api(self, messages):
        if not self.openai_client:
            return f"Error: API client not initialized. Please set your {self.provider.upper()}_API_KEY in the .env file."
        try:
            response = self.openai_client.chat.completions.create(
                model=self.model_name,
                messages=messages
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"API Error ({self.provider}): {str(e)}"

    def _call_ollama(self, messages):
        # Format for Ollama CLI
        prompt = ""
        for m in messages:
            prompt += f"{m['role']}: {m['content']}\n"
        
        try:
            result = subprocess.run(
                ["ollama", "run", "llama3"],
                input=prompt,
                capture_output=True, text=True, check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise Exception(f"Ollama error: {e.stderr}")
        except FileNotFoundError:
            raise Exception("Ollama command not found.")
