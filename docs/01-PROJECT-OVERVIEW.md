# 01 · Project Overview

## One line

A voice-first, holographic desktop assistant for Windows that fuses a custom Qt
interface, four interchangeable language models, neural speech, screen vision,
and OS automation into a single always-available command center.

## The problem

Desktop assistants usually live in one of two extremes:

1. **Cloud chat apps** — capable, but detached from the desktop. They cannot see
   the screen, control the window, or feel present while you work.
2. **Scripted launchers** — fast and local, but brittle. Every new intent needs a
   new hardcoded rule, and the experience is a terminal, not an interface.

I wanted the middle: something that *feels* like a sci-fi operating system layer,
accepts natural language, can act on the machine, and can switch between cloud
intelligence and a fully local model depending on the task.

## Goals

| Goal | How it was pursued |
|---|---|
| Feel native to Windows | Frameless Qt window, boot video, custom painting, no browser shell |
| Accept natural input | Voice (5 s chunks) and text, both routed through one command handler |
| Stay responsive | Every blocking operation (TTS, inference, browser, vision) runs off the UI thread |
| Avoid vendor lock-in | Four backends behind one `query_active_ai` path |
| Degrade gracefully | Playwright and PyAutoGUI are optional; the app still boots without them |
| Look distinctive | 100-particle field, orbital "thinking" state, live CPU/RAM telemetry, three themes |

## What was built

### Interface layer
A frameless 1920×1080 `QWidget` painted at roughly 33 FPS. It plays an intro MP4
through `QMediaPlayer`/`QVideoSink`, then transitions into a dashboard with a
particle field, a status block, CPU/RAM bars, a chat log, a command input, a mic
toggle, a model selector, and a theme selector.

### Intelligence layer
A single routing function decides whether a command is a **local action** (open a
site, control the window, manage todos, capture the screen) or a **model query**.
Model queries are dispatched by backend:

- Google Gemini via `google-genai`
- Groq-hosted GPT-OSS 20B / 120B via the OpenAI-compatible client
- Qwen 2.5 3B via local Ollama

A persona system instruction enforces concise replies, addresses the user as
"Sir", and requires female Hindi/Hinglish grammar for the assistant's voice.

### Voice layer
`Listener.py` runs as a separate process. It records 16 kHz mono audio in
five-second windows with `sounddevice`, wraps the buffer as an in-memory WAV,
transcribes it with `SpeechRecognition` (Google Web API), and writes the text to
`~/.jivia_speech_bridge.txt`. The UI polls that file every second.

### Output layer
Responses are cleaned of emojis, synthesized to MP3 with Edge-TTS
(`hi-IN-SwaraNeural`) on a worker thread, pushed into a queue, and played
sequentially through `QMediaPlayer`. A "stop" command clears the queue instantly.

### Action layer
- **Browser:** `webbrowser` for shortcuts and searches; Playwright (headful
  Chromium) for scripted search sessions.
- **Desktop:** PyAutoGUI for clicks, cursor tracking, and clicking the first
  YouTube result via keyboard navigation.
- **Vision:** full-screen capture encoded to PNG in memory and sent to Gemini with
  a natural-language prompt.
- **Persistence:** JSON files for todos; a text file for the voice bridge.

## Scope and constraints

- **Platform:** Windows-only in practice (VBS launcher, `ctypes` AppUserModelID,
  PyAutoGUI, hardcoded Windows paths).
- **Single user:** no accounts, no multi-session support, no server component.
- **Prototype quality:** no tests, no packaging, and credentials were originally
  inlined. The security audit documents exactly what must change before release.
- **Two Python environments:** the Qt/AI stack runs in `.venv` (Python 3.14 in the
  original setup), while the audio stack runs in `venv312` (Python 3.12) because
  of binary-wheel availability.

## Honest limitations

- Conversation history is collected in a list but **not sent to the model**, so
  each answer is stateless.
- Voice capture uses **fixed 5-second windows**, not voice-activity detection, so
  short commands wait and long ones get cut.
- UI coordinates are **hardcoded for 1920×1080**; other resolutions need a layout
  pass.
- The command router is **keyword-based**, which makes it fast and predictable but
  prone to false positives (any sentence containing "click" triggers a click).
- There is **no wake word**; the mic is either on or off.

## Why it is a good portfolio piece

It is small enough to read in one sitting, but it touches an unusually wide slice
of engineering: GUI rendering, multithreading and signal/slot safety, audio I/O,
speech APIs, three different LLM SDKs, browser and desktop automation, local file
IPC, and practical security trade-offs. The interesting part is not the feature
list — it is how the pieces are wired together without the UI ever blocking.
