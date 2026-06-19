import os
import subprocess
import sys
from pathlib import Path

def check_ollama() -> bool:
    print("Checking for local Ollama installation...")
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True, check=False)
        if result.returncode == 0:
            print("[\u2713] Ollama is installed and running.")
            return True
        else:
            print("[!] Ollama command failed or service is not running.")
            return False
    except FileNotFoundError:
        print("[!] Ollama is not installed or not in PATH.")
        return False

def main():
    print("="*50)
    print(" Jarvis \u2014 First Run Setup")
    print("="*50)

    print("\nPlease choose your LLM operating mode:")
    print("1. Ollama-only (Local inference, free)")
    print("2. API-only (OpenAI API, requires key)")
    print("3. Hybrid (Ollama for simple tasks, API for complex)")
    
    mode_choice = ""
    while mode_choice not in ["1", "2", "3"]:
        try:
            mode_choice = input("Enter 1, 2, or 3: ").strip()
        except EOFError:
            print("\n[!] EOF reached. Exiting.")
            sys.exit(1)

    mode_map = {"1": "ollama", "2": "api", "3": "hybrid"}
    selected_mode = mode_map[mode_choice]
    
    api_key = ""
    provider = "gemini"
    if selected_mode in ["api", "hybrid"]:
        print("\nChoose your API provider:")
        print("1. Gemini (Default)")
        print("2. OpenAI")
        prov_choice = input("Enter 1 or 2 [default 1]: ").strip()
        provider = "openai" if prov_choice == "2" else "gemini"
        
        prompt_str = "OpenAI API Key (sk-...)" if provider == "openai" else "Gemini API Key"
        api_key = input(f"\nEnter your {prompt_str}: ").strip()
        if not api_key:
            print("[!] API key is required for this mode.")
            sys.exit(1)
            
    if selected_mode in ["ollama", "hybrid"]:
        if not check_ollama():
            if selected_mode == "ollama":
                print("[!] Cannot proceed with Ollama-only mode without Ollama running.")
                sys.exit(1)
            else:
                print("[-] Proceeding with Hybrid mode, but Ollama features may fail until started.")

    # Write .env
    env_content = ""
    if api_key:
        env_var_name = "OPENAI_API_KEY" if provider == "openai" else "GEMINI_API_KEY"
        env_content += f"{env_var_name}={api_key}\n"
    
    with open(".env", "w", encoding="utf-8") as f:
        f.write(env_content)
    print("\n[\u2713] Created .env file")

    # Write config.toml
    config_content = f"""[llm]
mode = "{selected_mode}"
provider = "{provider}"
model = "gemini-flash-latest"
"""
    with open("config.toml", "w", encoding="utf-8") as f:
        f.write(config_content)
    print("[\u2713] Created config.toml file")

    # Ensure data directory exists
    Path("data/logs").mkdir(parents=True, exist_ok=True)
    
    print("\nSetup complete! You can now run `python health_check.py` to verify.")

if __name__ == "__main__":
    main()
