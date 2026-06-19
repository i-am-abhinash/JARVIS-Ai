# Jarvis

Jarvis is an Adaptive Personal Desktop AI Assistant.

## Security Notice
**WARNING:** This application utilizes `pyautogui` and keyboard-simulation libraries which can trigger Windows Defender or SmartScreen flags due to their ability to automate UI actions. These are legitimate functionalities required for Jarvis's Screen Automation and Context Awareness layers.

## Setup
1. Run `python first_run.py` to generate the `.env` and `config.toml` files.
2. Run `python health_check.py` to ensure all dependencies and configurations are working.
3. Run `python main.py` to start Jarvis.