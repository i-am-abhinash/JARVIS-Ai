# JARVIS AI

## Native desktop setup

The default main.py uses the separately maintained native language model. Place the matching model repository beside this checkout as model/general_assistant, or set JARVIS_NATIVE_DIR to the absolute path of that trusted general_assistant directory. It must include companion.py, native.py and native.json. Access to the private model package is required. Install requirements.txt and run python main.py on Windows. No API key or external model server is needed. Missing model files stop startup with a setup message.

This experimental English text build supports short chat, narrow story and letter generation, typed notes, Word export and selected desktop commands. Try “Write a story about a lost violin”, then “Save as Word”. The assistant keeps recent turns in RAM and explicit preferences in a local profile. Search opens the browser. Speech playback and open-ended speech transcription are disabled. Tests and modules for previous providers remain as historical code and may need their former dependencies.

### Windows quick start

Use Python 3.12 and run START_NATIVE.bat from the JARVIS-Ai checkout. The launcher creates a dedicated environment and installs dependencies on first run or when requirements change. Initial setup needs internet access. Use an up-to-date sibling model checkout.

### Teach a voice shortcut

Type a phrase such as “Open Calculator”. Click Teach phrase, pause briefly, and speak it within three seconds. Repeat for up to three samples, then clear the text field. Click Listen and repeat the phrase. Check the proposed text before pressing Send. Silence or ambiguous matches can be rejected. Misrecognition is possible. Any short phrase can stand for a longer typed message up to 160 characters.

The matcher compares spectral features using dynamic time warping. Only enrolled phrases are recognized. It stores up to 20 phrase labels and their derived voice features in plain JSON under Documents/Jarvis Drafts/voice-phrases.json. No raw audio is saved. Forget voice deletes the file after confirmation. Synthetic audio tests cover the matching logic and review step. Real microphone recognition has not been measured.

## Historical project overview

The descriptions of external providers, voice and setup below refer to the previous build and do not apply to the native entry point.

<p align="center">
  <img src="./docs/readme-hero.svg" width="100%" alt="JARVIS AI — Adaptive personal desktop AI assistant" />
</p>

<p align="center">
  <a href="#what-is-jarvis">What is JARVIS?</a> &nbsp;·&nbsp; <a href="#capabilities">Capabilities</a> &nbsp;·&nbsp; <a href="#architecture">Architecture</a> &nbsp;·&nbsp; <a href="#voice-architecture">Voice Architecture</a> &nbsp;·&nbsp; <a href="#event-driven-architecture">Event-Driven Architecture</a> &nbsp;·&nbsp; <a href="#project-architecture">Project Architecture</a>
</p>

<div align="center">


### Adaptive Personal Desktop AI Assistant

<p>
A local-first desktop AI assistant combining conversational AI, memory,
voice interaction, system automation, screen awareness, and proactive
productivity assistance.
</p>

<br>

<a href="https://github.com/i-am-abhinash/JARVIS-Ai">
  <img src="https://img.shields.io/badge/GitHub-JARVIS--Ai-181717?style=for-the-badge&logo=github" alt="GitHub">
</a>

<img src="https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">

<img src="https://img.shields.io/badge/PyQt6-Desktop%20UI-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PyQt6">

<img src="https://img.shields.io/badge/Ollama-Local%20LLM-black?style=for-the-badge" alt="Ollama">

<img src="https://img.shields.io/badge/Whisper-Local%20STT-412991?style=for-the-badge" alt="Whisper">

<br><br>

<img src="https://img.shields.io/badge/Voice-Enabled-6366F1?style=flat-square" alt="Voice">

<img src="https://img.shields.io/badge/Memory-Enabled-0EA5E9?style=flat-square" alt="Memory">

<img src="https://img.shields.io/badge/Automation-Enabled-F59E0B?style=flat-square" alt="Automation">

<img src="https://img.shields.io/badge/Proactive%20Intelligence-Enabled-16A34A?style=flat-square" alt="Proactive Intelligence">

<img src="https://img.shields.io/badge/Platform-Desktop-475569?style=flat-square" alt="Desktop">

</div>

---

## Contents

- [What is JARVIS?](#what-is-jarvis)
- [The Problem](#the-problem)
- [Core Philosophy](#core-philosophy)
- [Capabilities](#capabilities)
- [Architecture](#architecture)
- [Interaction Pipeline](#interaction-pipeline)
- [Voice Architecture](#voice-architecture)
- [Memory System](#memory-system)
- [Proactive Intelligence](#proactive-intelligence)
- [Desktop Interface](#desktop-interface)
- [Event-Driven Architecture](#event-driven-architecture)
- [Project Architecture](#project-architecture)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
- [Security & System Permissions](#security--system-permissions)
- [Testing](#testing)
- [Packaging](#packaging)
- [Current Development Status](#current-development-status)
- [Known Limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Why JARVIS?](#why-jarvis)
- [Author](#author)

## What is JARVIS?

**JARVIS-Ai** is an adaptive personal desktop AI assistant designed to
interact with a user's computer, understand context, remember preferences,
perform system actions, and provide proactive assistance.

The project goes beyond a simple chatbot by combining:

- 💬 Conversational AI
- 🧠 Persistent memory
- 👁️ Context awareness
- 🎙️ Local speech recognition
- 🔊 Local text-to-speech
- 🖥️ Desktop interaction
- 📁 File management
- 🌐 Web actions
- ⚙️ System control
- 🔎 Screen analysis
- 📊 Activity tracking
- 💡 Proactive suggestions
- ⏱️ Workload awareness

The application is designed around the idea that a useful desktop assistant
should understand **what the user is doing**, not only what the user types.

---

## The Problem

Most AI assistants operate primarily as conversational interfaces.

A traditional interaction looks like:

```text
User
  |
  v
Question
  |
  v
AI
  |
  v
Answer
```

But a desktop assistant has access to a much richer environment:

- Current activity
- Open applications
- Files
- System state
- Previous interactions
- User preferences
- Voice input
- Workload patterns

JARVIS explores how these signals can be combined into a more adaptive
assistant.

```text
User + Environment + History
              |
              v
          JARVIS
              |
              v
    Context-Aware Assistance
```

---

## Core Philosophy

<div align="center">

### **Don't just answer the user. Understand the context around the user.**

</div>

JARVIS is built around several layers:

```text
                 +----------------------+
                 |       JARVIS         |
                 +----------+-----------+
                            |
        +-------------------+-------------------+
        |                   |                   |
        v                   v                   v
   Conversation          Context             Memory
        |                   |                   |
        +-------------------+-------------------+
                            |
                            v
                    Decision / Action
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
          Response       Automation    Suggestion
```

---

## Capabilities

<table>
<tr>

<td width="50%" valign="top">

### Conversational AI

JARVIS provides a conversational interface backed by a local LLM integration
layer.

The architecture includes an OpenAI-compatible wrapper for local model
communication.

</td>

<td width="50%" valign="top">

### Persistent Memory

JARVIS includes a memory layer for storing information and user preferences.

The project uses SQLite-based memory infrastructure and a dedicated
preferences repository.

</td>

</tr>

<tr>

<td width="50%" valign="top">

### Context Awareness

The assistant can gather contextual information from the desktop environment,
including active-window information.

This provides additional signals beyond the conversation itself.

</td>

<td width="50%" valign="top">

### Voice Interaction

The voice subsystem includes:

- Local Whisper speech-to-text
- Local pyttsx3 text-to-speech
- Audio processing
- Push-to-talk
- Global hotkeys

</td>

</tr>

<tr>

<td width="50%" valign="top">

### File Management

JARVIS includes file-management capabilities covering:

- Create
- Read
- Update
- Delete
- Search
- Organize

</td>

<td width="50%" valign="top">

### Web Actions

The assistant includes web-action capabilities for:

- Basic search
- Text scraping

These capabilities allow JARVIS to interact with external information
sources rather than remaining limited to local conversation.

</td>

</tr>

<tr>

<td width="50%" valign="top">

### System Control

System-level functionality includes:

- Process management
- Screenshots
- Desktop automation

The project uses libraries such as `psutil`, `pyautogui`, and keyboard
automation components.

</td>

<td width="50%" valign="top">

### Screen Analysis

JARVIS includes basic screen-analysis functionality using OCR technologies
such as `pytesseract`.

This provides a foundation for extracting information from visible desktop
content.

</td>

</tr>

<tr>

<td width="50%" valign="top">

### Proactive Intelligence

JARVIS can generate suggestions based on activity and workload signals.

The proactive layer includes:

- Workload nudges
- Quiet hours
- Time tracking
- Error-burst detection
- Frustration detection
- Session timing

</td>

<td width="50%" valign="top">

### Adaptive Behaviour

The behavior layer includes:

- Command parsing
- Memory management
- Preference handling
- Style profiling
- Suggestion generation
- Activity logging

The style profiler can account for factors such as tone and verbosity.

</td>

</tr>
</table>

---

## Architecture

<div align="center">

```text
                         +-------------------+
                         |       USER        |
                         +---------+---------+
                                   |
                    +--------------+--------------+
                    |                             |
                    v                             v
             Text Interaction              Voice Interaction
                    |                             |
                    |                      +------v------+
                    |                      |   Whisper   |
                    |                      |    STT      |
                    |                      +------+------+
                    |                             |
                    +--------------+--------------+
                                   |
                                   v
                         +-------------------+
                         |  Command Parser   |
                         +---------+---------+
                                   |
                  +----------------+----------------+
                  |                |                |
                  v                v                v
             Chat Layer        Memory Layer     Context Layer
                  |                |                |
                  |                v                |
                  |          SQLite / Preferences  |
                  |                                 |
                  +----------------+----------------+
                                   |
                                   v
                         +-------------------+
                         |   Action Layer   |
                         +---------+---------+
                                   |
          +------------------------+------------------------+
          |              |               |                 |
          v              v               v                 v
       Files          Web Actions    System Control   Screen Analysis
          |              |               |                 |
          +--------------+---------------+-----------------+
                                   |
                                   v
                         +-------------------+
                         |  Behaviour Layer  |
                         |                   |
                         | Suggestions       |
                         | Activity Logging  |
                         | Style Profiling   |
                         +---------+---------+
                                   |
                                   v
                         +-------------------+
                         | Proactive Layer   |
                         |                   |
                         | Nudges            |
                         | Error Detection   |
                         | Frustration       |
                         | Session Timing    |
                         +---------+---------+
                                   |
                                   v
                         +-------------------+
                         |       JARVIS      |
                         |       Response    |
                         +-------------------+

```

</div>

---

## Interaction Pipeline

A typical interaction can move through multiple layers:

```text
User Input
    |
    v
+------------------+
| Text / Voice     |
+--------+---------+
         |
         v
+------------------+
| Command Parser   |
+--------+---------+
         |
         v
+------------------+
| Context + Memory |
+--------+---------+
         |
         v
+------------------+
| Chat / Action    |
| Decision Layer   |
+--------+---------+
         |
         +-------------------+
         |                   |
         v                   v
     AI Response          System Action
         |                   |
         +---------+---------+
                   |
                   v
            Activity Logging
                   |
                   v
            Proactive Layer
                   |
                   v
                JARVIS
```

---

## Voice Architecture

The voice system is designed to operate locally.

```text
                 Microphone
                     |
                     v
              Audio Capture
                     |
                     v
              Local Whisper
                     |
                     v
              Speech-to-Text
                     |
                     v
                JARVIS Core
                     |
                     v
              Generated Response
                     |
                     v
                 pyttsx3
                     |
                     v
               Spoken Output
```

The project state documents local Whisper-based STT, pyttsx3 TTS, push-to-talk
global hotkeys, and integration with the main application. 

---

## Memory System

JARVIS includes a persistent memory layer built around SQLite.

The memory architecture provides a foundation for:

- User preferences
- Stored information
- Activity information
- Suggestion state
- Persistent assistant context

```text
             JARVIS
                |
                v
        +---------------+
        | Memory Manager|
        +-------+-------+
                |
        +-------+-------+
        |               |
        v               v
   Preferences      Persistent
    Repository        Memory
        |               |
        +-------+-------+
                |
                v
              SQLite
```

---

## Proactive Intelligence

One of the distinguishing aspects of JARVIS is that it is not designed to
wait for every interaction to be explicitly requested.

The proactive subsystem includes:

| Component | Purpose |
| --- | --- |
| ⏱️ Session Timer | Tracks active sessions |
| 🔔 Nudge System | Provides workload-aware nudges |
| ⚠️ Error Burst Detector | Detects bursts of errors |
| 😤 Frustration Detection | Detects frustration-related signals |
| 💡 Suggestion Engine | Generates contextual suggestions |
| 📋 Activity Logger | Records relevant activity |

The main application periodically checks the workload and suggestion systems
and uses an event bus to deliver suggestions. 

---

## Desktop Interface

The application uses **PyQt6** for its desktop interface.

The current application architecture includes:

- Main window
- Settings panel
- System tray icon
- Global hotkey manager
- Mini widget
- Voice controls

The application is configured to remain available through the system tray
rather than behaving like a conventional single-window application. 

---

## Event-Driven Architecture

JARVIS uses an internal **EventBus** to connect different subsystems.

```text
+-------------------+
|    Event Source   |
+---------+---------+
          |
          v
+-------------------+
|     EventBus      |
+---------+---------+
          |
     +----+----+----+
     |         |    |
     v         v    v
 Suggestions  UI  Logging
```

This allows components such as the suggestion engine and user interface to
communicate without tightly coupling every subsystem together.

---

## Project Architecture

The project is organized into separate functional layers.

```text
JARVIS-Ai/
│
├── jarvis/
│   │
│   ├── core/
│   │   ├── Chat / command processing
│   │   ├── Event system
│   │   └── Crash handling
│   │
│   ├── memory/
│   │   ├── Memory manager
│   │   └── Preferences repository
│   │
│   ├── voice/
│   │   ├── Speech-to-text
│   │   ├── Text-to-speech
│   │   ├── Audio worker
│   │   └── Push-to-talk
│   │
│   ├── behavior/
│   │   ├── Suggestion engine
│   │   └── Activity logger
│   │
│   ├── workload/
│   │   ├── Session timer
│   │   ├── Error burst detector
│   │   ├── Nudge system
│   │   └── Frustration detection
│   │
│   └── ui/
│       ├── Main window
│       ├── Settings
│       ├── Tray icon
│       ├── Hotkeys
│       └── Mini widget
│
├── packaging/
│
├── scripts/
│
├── tests/
│
├── first_run.py
├── health_check.py
├── main.py
├── requirements.txt
├── PROJECT_STATE.md
└── README.md
```

---

## Technology Stack

<table>
<tr>
<th>Category</th>
<th>Technology</th>
</tr>

<tr>
<td><b>Language</b></td>
<td>Python</td>
</tr>

<tr>
<td><b>Desktop UI</b></td>
<td>PyQt6</td>
</tr>

<tr>
<td><b>Local LLM</b></td>
<td>Ollama / OpenAI-compatible interface</td>
</tr>

<tr>
<td><b>Speech Recognition</b></td>
<td>OpenAI Whisper</td>
</tr>

<tr>
<td><b>Text-to-Speech</b></td>
<td>pyttsx3</td>
</tr>

<tr>
<td><b>Memory</b></td>
<td>SQLite</td>
</tr>

<tr>
<td><b>System Interaction</b></td>
<td>PyAutoGUI · psutil · keyboard · pywin32</td>
</tr>

<tr>
<td><b>Screen Processing</b></td>
<td>OCR / pytesseract</td>
</tr>

<tr>
<td><b>Data Processing</b></td>
<td>Pandas · NumPy</td>
</tr>

<tr>
<td><b>Logging</b></td>
<td>Loguru</td>
</tr>

<tr>
<td><b>Testing</b></td>
<td>Pytest</td>
</tr>

<tr>
<td><b>Packaging</b></td>
<td>PyInstaller</td>
</tr>

</table>

The dependency list in the repository confirms the project's use of PyQt6,
Whisper, pyttsx3, PyAutoGUI, psutil, keyboard, Pandas, NumPy, Loguru, and
related components. 

---

## Getting Started

### Prerequisites

- Python 3.x
- Windows is the primary tested platform
- A local LLM runtime such as Ollama for local model functionality
- Audio hardware if using voice features

---

### 1. Clone the repository

```bash
git clone https://github.com/i-am-abhinash/JARVIS-Ai.git
cd JARVIS-Ai
```

---

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

---

### 3. Run first-time setup

```bash
python first_run.py
```

The first-run utility initializes the local environment and configuration
files. 

---

### 4. Run the health check

```bash
python health_check.py
```

This checks the local environment, dependencies, and configuration before
starting the application. 

---

### 5. Start JARVIS

```bash
python main.py
```

The application's main entry point initializes the memory, behavior,
workload, voice, UI, event bus, and other core components. 

---

## Security & System Permissions

JARVIS interacts directly with the desktop environment.

Some functionality relies on libraries capable of:

- Keyboard automation
- Mouse automation
- Screen capture
- Process management
- System-level interaction

Because of this, Windows Defender or SmartScreen may flag parts of the
application.

This is an expected consequence of desktop automation capabilities rather than
an indication that the project intentionally performs malicious activity. The
original project README explicitly documents this behavior. 

### Important

Only run JARVIS from a source you trust and review the permissions and
automation capabilities before using it on a production machine.

---

## Testing

The project includes an automated testing suite based on **pytest**.

The project state currently reports approximately **13% test coverage**, with
additional coverage still needed, particularly across the UI and voice
modules. 

Run tests with:

```bash
pytest
```

---

## Packaging

The project includes a PyInstaller specification for distributing JARVIS as a
desktop application.

The distribution layer has been tested with a primary focus on Windows and
includes a dedicated PyInstaller specification. 

---

## Current Development Status

<div align="center">

### Core Architecture Implemented

</div>

The project state documents the following completed development areas:

| Phase | Status |
| --- | --- |
| 🏗️ Foundation | ✅ Completed |
| 🧠 Core Capabilities | ✅ Completed |
| 🎭 Behaviour & Personality | ✅ Completed |
| 💡 Proactive Intelligence | ✅ Completed |
| 🎙️ Voice & Interaction | ✅ Completed |
| 📦 Distribution Layer | ✅ Completed |

The project state describes all six phases as completed, while also noting
known areas that still require improvement. 

---

## Known Limitations

Current documented limitations include:

- Process-kill functionality currently relies on exact matching.
- Interactive process disambiguation could be improved.
- UI test coverage needs expansion.
- Voice-module test coverage needs expansion.

These are documented as areas for future refinement rather than hidden from
the project status. 

---

## Roadmap

### Intelligence

- [ ] More advanced contextual reasoning
- [ ] Improved intent understanding
- [ ] Better long-term memory retrieval
- [ ] Richer context fusion

### Desktop Automation

- [ ] Interactive process disambiguation
- [ ] More robust application control
- [ ] Expanded automation workflows

### Voice

- [ ] Improved speech recognition reliability
- [ ] Better voice activity detection
- [ ] Expanded voice commands
- [ ] More natural conversational interaction

### Proactive Assistance

- [ ] More sophisticated workload modelling
- [ ] Context-aware recommendation ranking
- [ ] Improved suggestion explainability

### Engineering

- [ ] Increase test coverage
- [ ] Expand UI test suite
- [ ] Expand voice-module test suite
- [ ] Improve cross-platform validation

---

## Why JARVIS?

Most personal AI projects stop at:

```text
Chatbot
   |
   v
Response
```

JARVIS attempts to build something broader:

```text
                   +-------------+
                   | Conversation|
                   +------+------+
                          |
+-----------+      +-----v-----+      +-----------+
|  Memory   +----->|  JARVIS   |<-----+  Context  |
+-----------+      +-----+-----+      +-----------+
                          |
          +---------------+---------------+
          |               |               |
          v               v               v
       Voice         Automation       Suggestions
          |               |               |
          +---------------+---------------+
                          |
                          v
                  Adaptive Assistant
```

The goal is to create an assistant that can **remember, perceive, act, and
adapt** rather than simply generate text.

---

## Author

<div align="center">

### Gowri Abhinash

**AI/ML Engineering Student & Software Developer**

<br>

<a href="https://github.com/i-am-abhinash">
  <img src="https://img.shields.io/badge/GitHub-i--am--abhinash-181717?style=for-the-badge&logo=github" alt="GitHub">
</a>

<a href="https://www.linkedin.com/in/gowri-abhinash-modugumudi-a7a1aa2b">
  <img src="https://img.shields.io/badge/LinkedIn-Gowri%20Abhinash-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn">
</a>

</div>

---

<div align="center">

### JARVIS-Ai

**Remember. Understand. Act. Adapt.**

<br>

⭐ Explore the repository and follow the evolution of the assistant.

</div>

## Native voice reliability checks

Update both checkouts together. The native assistant now requires arithmetic.py. The microphone rejects broadband noise during enrollment and matching. A damaged or oversized voice profile raises a recovery message. Synthetic tone and noise checks do not measure accuracy on human speech. Run python -m unittest discover -s tests -p "test_phrase_voice.py" for these checks.
