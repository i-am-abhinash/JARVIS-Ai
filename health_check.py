import os
import sys
import subprocess
from pathlib import Path

# Add project root to path for imports to work
sys.path.insert(0, str(Path(__file__).parent))
from jarvis.core.crash_guard import crash_guard

def check_dependencies():
    print("Checking dependencies...")
    try:
        import dotenv
        import loguru
        import openai
        # Try importing tomllib (built-in in Python 3.11+)
        try:
            import tomllib
        except ImportError:
            print("[!] Python 3.11+ is required for 'tomllib'.")
            sys.exit(1)
            
        print("[\u2713] All Phase 0-1 dependencies imported cleanly.")
    except ImportError as e:
        print(f"[!] Missing dependency: {e.name}")
        print("    Run: pip install -r requirements.txt")
        sys.exit(1)

def check_db_writability():
    print("Checking database writability...")
    db_path = Path("data/jarvis.db")
    try:
        # Ensure parent dirs exist
        db_path.parent.mkdir(parents=True, exist_ok=True)
        # Touch file
        with open(db_path, "a", encoding="utf-8") as f:
            pass
        print(f"[\u2713] Database path '{db_path}' is writable.")
    except Exception as e:
        print(f"[!] Cannot write to database path '{db_path}': {e}")
        sys.exit(1)

def check_llm_config():
    print("Checking LLM configuration...")
    try:
        import tomllib
        with open("config.toml", "rb") as f:
            config = tomllib.load(f)
            
        mode = config.get("llm", {}).get("mode")
        provider = config.get("llm", {}).get("provider", "gemini")
        if not mode:
            print("[!] LLM mode not found in config.toml")
            sys.exit(1)
            
        print(f"[\u2713] Configuration loaded. Mode: {mode}, Provider: {provider}")
        
        from dotenv import load_dotenv
        load_dotenv()
        
        if mode in ["api", "hybrid"]:
            env_var = "OPENAI_API_KEY" if provider == "openai" else "GEMINI_API_KEY"
            api_key = os.environ.get(env_var)
            if not api_key:
                print(f"[!] {env_var} is missing in .env but required for API/Hybrid mode with {provider}.")
                sys.exit(1)
            
            # Simple API validation (check if openai client can be instantiated)
            from openai import OpenAI
            try:
                if provider == "gemini":
                    client = OpenAI(api_key=api_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
                else:
                    client = OpenAI(api_key=api_key)
                print(f"[\u2713] {provider.capitalize()} API key is configured.")
            except Exception as e:
                print(f"[!] API client error for {provider}: {e}")
                sys.exit(1)
                
        if mode in ["ollama", "hybrid"]:
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True, check=False)
            if result.returncode == 0:
                print("[\u2713] Ollama is accessible.")
            else:
                print("[!] Ollama is not accessible. Make sure it is installed and running.")
                sys.exit(1)

    except FileNotFoundError:
        print("[!] config.toml not found. Run first_run.py first.")
        sys.exit(1)
    except Exception as e:
        print(f"[!] Config check failed: {e}")
        sys.exit(1)

@crash_guard
def main():
    print("="*50)
    print(" Jarvis \u2014 Health Check")
    print("="*50)
    
    check_dependencies()
    check_db_writability()
    check_llm_config()
    
    print("\n[\u2713] All health checks passed! Jarvis Phase 0 is ready.")

if __name__ == "__main__":
    main()
