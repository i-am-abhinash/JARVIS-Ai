# Jarvis — Project State

## Current Phase: Distribution Layer (Completed)

## Completed Phases
- Phase 0 (Project Setup & First-Run Experience)
- Phase 1 (Core Assistant Foundation)
- Phase 2 (System Control Layer)
- Phase 3 (Memory and Persistence System)
- Phase 4 (Context Awareness Layer)
- Phase 5 (Behavior Learning System)
- Phase 6 (Personality and Tone Adaptation)
- Phase 7 (Background Assistant and UI)
- Phase 8 (Voice Interaction Layer)
- Phase 9 (Workload and Stress Awareness)
- Code Quality Layer
- Distribution Layer

## Known Issues / Deferred Items
(none yet)

## Decisions Log
- LLM mode: TBD per user configuration in first_run.py
- Crash logging: Implemented simple file write in `crash_guard.py` to avoid dependency on `loguru` before `health_check.py` verifies dependencies.
- Command parser: Uses simple regex for now. Confirmation prompts loop until valid y/n.

## File Inventory
- `.gitignore`: git exclusions
- `PROJECT_STATE.md`: Project tracking
- `config.toml`: non-secret settings
- `requirements.txt`: Python dependencies
- `README.md`: Project documentation
- `first_run.py`: Phase 0 setup wizard
- `health_check.py`: Phase 0 dependency/connection check
- `main.py`: CLI entry point through Phase 6
- `jarvis/__init__.py`: Package init
- `jarvis/core/__init__.py`: Package init
- `jarvis/core/chat_session.py`: Phase 1 — ChatSession class
- `jarvis/core/command_parser.py`: Phase 1 — CommandParser, action keywords
- `jarvis/core/llm_client.py`: Phase 1 — wraps openai SDK / ollama calls
- `jarvis/core/crash_guard.py`: Phase 0 — top-level exception handler
- `jarvis/system/__init__.py`: Package init
- `jarvis/system/app_launcher.py`: Phase 2
- `jarvis/system/file_manager.py`: Phase 2
- `jarvis/system/web_actions.py`: Phase 2
- `jarvis/system/screen_automation.py`: Phase 2 — pyautogui wrapper
- `jarvis/system/process_manager.py`: Phase 2 — psutil wrapper
- `jarvis/memory/__init__.py`: Package init
- `jarvis/memory/schema.sql`: Phase 3 — full SQLite schema, versioned
- `jarvis/memory/memory_manager.py`: Phase 3 — single interface for all storage
- `jarvis/memory/preferences_repo.py`: Phase 3
- `jarvis/memory/notes_repo.py`: Phase 3
- `jarvis/memory/tasks_repo.py`: Phase 3
- `jarvis/context/__init__.py`: Package init
- `jarvis/context/active_window.py`: Phase 4 — pywin32 foreground window
- `jarvis/context/clipboard_watcher.py`: Phase 4 — pyperclip, on-demand only
- `jarvis/context/context_snapshot.py`: Phase 4 — assembles context dict
- `jarvis/behavior/__init__.py`: Package init
- `jarvis/behavior/activity_logger.py`: Phase 5
- `jarvis/behavior/pattern.py`: Phase 5 — Pattern dataclass
- `jarvis/behavior/confidence_engine.py`: Phase 5 — scoring + decay logic
- `jarvis/behavior/suggestion_engine.py`: Phase 5
- `jarvis/behavior/pattern_dashboard.py`: Phase 5 — CLI/data view
- `jarvis/personality/__init__.py`: Package init
- `jarvis/personality/style_profiler.py`: Phase 6
- `jarvis/personality/tone_rules.py`: Phase 6 — heuristic detectors
- `jarvis/ui/__init__.py`: Package init
- `jarvis/ui/main_window.py`: Phase 7 — PyQt6 main chat window
- `jarvis/ui/tray_icon.py`: Phase 7 — pystray
- `jarvis/ui/settings_panel.py`: Phase 7
- `jarvis/ui/mini_widget.py`: Phase 7 — floating launcher bar
- `jarvis/ui/hotkey_manager.py`: Phase 7 — global hotkey + fallback
- `jarvis/ui/startup_registry.py`: Phase 7 — winreg boot entry
- `jarvis/voice/__init__.py`: Package init
- `jarvis/voice/speech_to_text.py`: Phase 8 — whisper + sounddevice
- `jarvis/voice/text_to_speech.py`: Phase 8 — pyttsx3
- `jarvis/voice/push_to_talk.py`: Phase 8 — keyboard hold detection
- `jarvis/voice/audio_worker.py`: Phase 8 — QThread worker
- `jarvis/workload/__init__.py`: Package init
- `jarvis/workload/session_timer.py`: Phase 9
- `jarvis/workload/error_burst_detector.py`: Phase 9
- `jarvis/workload/nudge_system.py`: Phase 9
- `jarvis/workload/frustration_keywords.py`: Phase 9
- `jarvis/utils/__init__.py`: Package init
- `jarvis/utils/config_loader.py`: tomllib + .env loader
- `jarvis/utils/logger.py`: loguru setup
- `tests/__init__.py`: Package init
- `tests/test_command_parser.py`: tests
- `tests/test_memory_manager.py`: tests
- `tests/test_confidence_engine.py`: Phase 5 tests
- `tests/test_style_profiler.py`: tests
- `tests/conftest.py`: pytest fixtures
- `packaging/jarvis.spec`: PyInstaller spec
- `packaging/installer.iss`: Inno Setup script
- `packaging/icon.ico`: icon
