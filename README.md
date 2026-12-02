<p align="center">
  <img src="assets/banner.svg" alt="J.I.V.I.A. — Holographic Desktop AI Assistant" width="100%">
</p>

<h1 align="center">J.I.V.I.A.</h1>

<p align="center">
  <strong>Just-In-Time Virtual Intelligent Assistant</strong><br>
  A holographic, voice-first desktop AI assistant for Windows — built from scratch with Python and Qt.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white">
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6%20%2F%20Qt6-41CD52?logo=qt&logoColor=white">
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white">
  <img alt="Status" src="https://img.shields.io/badge/Status-Personal%20Project-56eaff">
</p>

---

## Overview

**J.I.V.I.A.** is a personal desktop assistant that behaves less like a chatbot window and more like an on-screen command center. It listens through the microphone or accepts typed commands, answers through a natural neural voice, and renders itself as a frameless holographic interface with live particles, system telemetry, and an animated boot sequence.

Under the hood it is a compact systems project: two Python processes, a file-based IPC bridge, four interchangeable LLM backends, an asynchronous text-to-speech pipeline, screen-vision analysis, and browser/desktop automation — all coordinated from a single Qt event loop.

> **Why it exists:** I wanted an assistant that felt native to the desktop instead of trapped in a browser tab, and I wanted to learn how far a single Python codebase could go across UI, audio, AI inference, and OS automation.

### At a glance

| | |
|---|---|
| **Role** | Solo — design, architecture, implementation, testing |
| **Codebase** | ~870 lines of Python + a Windows launcher |
| **Core stack** | Python, PySide6/Qt6, Gemini, Groq, Ollama, Edge-TTS, SpeechRecognition |
| **Interface** | Frameless 1920×1080 holographic dashboard, 100-particle render loop |
| **Input** | Voice (5-second chunks) and text |
| **Output** | Neural TTS (`hi-IN-SwaraNeural`) + on-screen chat log |
| **Models** | Gemini 1.5 Flash, GPT-OSS 20B/120B (Groq), Qwen 2.5 3B (local) |
| **Automation** | Playwright browser control, PyAutoGUI desktop control, screen vision |

---

## What it does

- **Talks and listens.** A separate listener process records 16 kHz audio, transcribes it with Google Speech Recognition, and hands commands to the UI through a text bridge file.
- **Speaks back.** Responses are converted to MP3 with Edge-TTS in a background thread and played through a queue, so speech never blocks the UI.
- **Switches brains on the fly.** A dropdown swaps between a hosted Gemini model, two Groq-hosted models, and a fully local Ollama model.
- **Sees the screen.** On request, it captures the desktop, sends the frame to Gemini, and describes what is visible.
- **Controls the machine.** It opens sites, searches YouTube (and optionally clicks the first result), launches Playwright browser tasks, clicks, moves/minimizes/maximizes its own window, and follows the cursor.
- **Keeps a task list.** A JSON-backed to-do list survives restarts.
- **Looks alive.** Boot video, particle field, CPU/RAM bars, status states (`INITIALIZING`, `THINKING`, `AWAITING INPUT`), and three color themes.

---

## Architecture at a glance

```mermaid
flowchart LR
    subgraph Audio["Voice Process (Python 3.12)"]
        MIC[Microphone] --> SD[sounddevice<br/>16 kHz capture]
        SD --> SR[SpeechRecognition<br/>Google Web API]
        SR --> BRIDGE[(~/.jivia_speech_bridge.txt)]
    end

    subgraph UI["J.I.V.I.A. Process (Python 3.14)"]
        BRIDGE --> POLL[1 s bridge poller]
        POLL --> ROUTER[Command router]
        TEXT[Text input] --> ROUTER
        ROUTER --> CMD[Local commands<br/>window, browser, todo, vision]
        ROUTER --> LLM[LLM abstraction layer]
        LLM --> GEM[Gemini]
        LLM --> GROQ[Groq / OpenAI-compatible]
        LLM --> OLL[Ollama local]
        LLM --> TTS[Edge-TTS worker thread]
        TTS --> QUEUE[Audio queue]
        QUEUE --> SPEAKER[QMediaPlayer]
        CMD --> QT[Qt event loop]
        LLM --> QT
        QT --> PAINT[Custom paintEvent<br/>particles + telemetry]
    end
```

Full breakdown: **[docs/02-ARCHITECTURE.md](docs/02-ARCHITECTURE.md)**

---

## Screenshots

> Add captures here before publishing. See [`assets/screenshots/README.md`](assets/screenshots/README.md) for the shot list and naming.

| Boot sequence | Holographic dashboard |
|---|---|
| _`assets/screenshots/01-boot.png`_ | _`assets/screenshots/02-dashboard.png`_ |

---

## Quick start

### 1. Prerequisites

- Windows 10/11
- Python **3.12** (listener) and Python **3.14** (Qt app) — or a single 3.12+ environment if your dependencies resolve
- A microphone
- API keys for [Google AI Studio](https://aistudio.google.com/) and [Groq](https://console.groq.com/) (optional: [Ollama](https://ollama.com/) for local inference)

### 2. Install

```powershell
git clone <your-repo-url> JIVIA
cd JIVIA

# UI / AI environment
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium

# Voice listener environment
py -3.12 -m venv venv312
.\venv312\Scripts\Activate.ps1
pip install -r requirements-listener.txt
```

### 3. Configure

Copy `.env.example` to `.env` and add your keys. The original prototype reads two hardcoded constants — see the **security note** below and the refactor in [`docs/08-SECURITY-AUDIT.md`](docs/08-SECURITY-AUDIT.md).

```env
GEMINI_API_KEY=your_key_here
GROQ_API_KEY=your_key_here
JIVIA_VIDEO_PATH=C:\Users\Public\Videos\jivia_intro.mp4
JIVIA_ICON_PATH=assets\icon.ico
```

Place the intro video at `JIVIA_VIDEO_PATH` (any short MP4 loops as the boot animation) and your icon at `JIVIA_ICON_PATH`.

### 4. Run

```powershell
# Launches the listener and the UI silently
cscript run_jivia.vbs

# …or run each process in its own terminal
.\venv312\Scripts\python.exe Listener.py
.\.venv\Scripts\python.exe main.py
```

---

## Command examples

| Say / type | Result |
|---|---|
| `open youtube` | Asks what to search, then opens results |
| `search for quantum computing` | Google search in the default browser |
| `automate web best python courses` | Headful Playwright search session |
| `see my screen` | Screenshot → Gemini vision → spoken description |
| `open github` | Opens a known shortcut |
| `add task finish portfolio` | Appends to the persistent to-do list |
| `show tasks` | Reads the list back |
| `minimize` / `maximize` / `top left` | Repositions the assistant window |
| `follow my cursor` | Snaps the window near the cursor |
| `stop` / `ruk jao` / `chup` | Clears the speech queue immediately |
| `exit` | Signs off and closes the app |

Full catalog: **[docs/06-USAGE.md](docs/06-USAGE.md)**

---

## Documentation

| Document | What's inside |
|---|---|
| [01 · Project Overview](docs/01-PROJECT-OVERVIEW.md) | Concept, goals, scope, honest limitations |
| [02 · Architecture](docs/02-ARCHITECTURE.md) | Processes, IPC, concurrency, rendering, data flow |
| [03 · Features](docs/03-FEATURES.md) | Feature-by-feature implementation notes |
| [04 · Tech Stack](docs/04-TECH-STACK.md) | Every dependency and why it is there |
| [05 · Setup](docs/05-SETUP.md) | Full install, assets, troubleshooting |
| [06 · Usage](docs/06-USAGE.md) | Voice/text commands, models, themes |
| [07 · Engineering Highlights](docs/07-ENGINEERING-HIGHLIGHTS.md) | The interesting technical decisions |
| [08 · Security Audit](docs/08-SECURITY-AUDIT.md) | Findings, severity, and concrete fixes |
| [09 · Case Study](docs/09-CASE-STUDY.md) | Problem → build → outcome, STAR format |
| [10 · Roadmap](docs/10-ROADMAP.md) | What ships next |
| [11 · Resume & Pitch](docs/11-RESUME-AND-PITCH.md) | Bullets, LinkedIn copy, 30-second pitch |
| [12 · Interview Prep](docs/12-INTERVIEW-PREP.md) | Likely questions with grounded answers |
| [13 · Publishing Guide](docs/13-PUBLISHING-GUIDE.md) | How to ship this safely as a portfolio repo |

Interactive one-page showcase: **[showcase/index.html](showcase/index.html)**

---

## Engineering highlights

1. **Thread-safe UI updates** — all AI/TTS work runs off the Qt thread and returns through `Signal`s, never by touching widgets directly.
2. **Queue-based speech** — overlapping responses are serialized into a playlist instead of cutting each other off.
3. **Two-process voice pipeline** — microphone capture is isolated from the UI, so a flaky audio device can't freeze the interface.
4. **Backend abstraction** — one `query_active_ai` path normalizes Gemini, OpenAI-compatible, and Ollama APIs.
5. **Graceful degradation** — Playwright and PyAutoGUI are optional imports; the app still runs when they are missing.
6. **Custom rendering** — the interface is painted with `QPainter` at ~33 FPS, not assembled from stock widgets.

More detail: **[docs/07-ENGINEERING-HIGHLIGHTS.md](docs/07-ENGINEERING-HIGHLIGHTS.md)**

---

## Security note

This repository documents a **personal prototype**. The original source contains API keys inline and an always-on microphone pipeline. Before publishing:

1. **Rotate both API keys.**
2. Move credentials to environment variables.
3. Review the privacy implications of cloud vision and continuous audio capture.

The audit and drop-in fixes are in **[docs/08-SECURITY-AUDIT.md](docs/08-SECURITY-AUDIT.md)**.

---

## Roadmap

- [ ] Environment-based configuration and a `config.py`
- [ ] Wake-word detection with VAD (replace fixed 5-second chunks)
- [ ] Streaming responses and streaming TTS for lower latency
- [ ] Conversation memory wired into prompts
- [ ] Settings panel for voice, hotkeys, and model defaults
- [ ] Unit tests for the command router
- [ ] Packaging via PyInstaller / MSIX

Full plan: **[docs/10-ROADMAP.md](docs/10-ROADMAP.md)**

---

## License

MIT — see [LICENSE](LICENSE). The character concept and UI are original; third-party services keep their own terms.

---

<p align="center">
  <sub>Built by Sunal · Python, Qt, and a stubborn refusal to use a browser tab.</sub>
</p>
