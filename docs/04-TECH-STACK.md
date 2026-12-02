# 04 · Tech Stack

## Philosophy

The stack was chosen for **reach per line of code**: one language (Python) covers
the GUI, audio capture, cloud inference, local inference, speech synthesis, and OS
automation. Every dependency below earns its place by removing a subsystem that
would otherwise have to be written by hand.

```mermaid
flowchart TB
    subgraph App["Application"]
        QT[PySide6 / Qt 6]
        TH[threading + asyncio]
    end
    subgraph AI["Intelligence"]
        GEN[google-genai]
        OAI[openai client → Groq]
        OLL[ollama client]
    end
    subgraph Media["Audio / Video"]
        TTS[edge-tts]
        AUD[QMediaPlayer + QAudioOutput]
    end
    subgraph Automation["Automation"]
        PW[Playwright]
        PAG[PyAutoGUI]
        WB[webbrowser]
    end
    subgraph System["System"]
        PS[psutil]
        CT[ctypes / win32]
    end
    App --> AI
    App --> Media
    App --> Automation
    App --> System
```

---

## Runtime environments

| Environment | Python | Purpose | Key reason |
|---|---|---|---|
| `.venv` | 3.14 in the original build (3.12+ works) | Qt UI, AI SDKs, TTS, automation | Newest interpreter for the Qt 6 wheels available at build time |
| `venv312` | 3.12 | `Listener.py` only | `sounddevice` / `SpeechRecognition` binary wheels were the most reliable on 3.12 |
| System | Windows 10/11 | Host OS | VBS launcher, `ctypes` AppUserModelID, PyAutoGUI, Win32 window behaviour |

Splitting the environments is a deliberate containment boundary: a broken audio
wheel cannot prevent the dashboard from starting, and the UI environment does not
need to carry NumPy/SoundDevice.

---

## Application dependencies

### PySide6 (Qt 6)

**Used for:** window, widgets, painting, timers, signals/slots, multimedia.

Why it is here:

- **Custom painting.** `paintEvent` + `QPainter` draws the particles, panels, and
  telemetry bars directly. A web-tech shell would have added a browser runtime for
  the same result.
- **Thread-safe cross-thread delivery.** `Signal(str)` queues slots onto the GUI
  thread, which is the supported way to update widgets from worker threads.
- **Batteries included.** `QMediaPlayer`, `QVideoSink`, and `QAudioOutput` handle
  MP4 playback and MP3 speech without a second media library.
- **Frameless windows.** `Qt.FramelessWindowHint` is a one-line switch.

Trade-off: PySide6 is a large dependency (~150 MB installed) and Qt's multimedia
backend varies by machine. For a single-user desktop app, that is acceptable.

### google-genai

**Used for:** Gemini 1.5 Flash text generation and screen-vision analysis.

```python
self.gemini_client = genai.Client(api_key=...)
response = self.gemini_client.models.generate_content(
    model="gemini-1.5-flash",
    contents=prompt,
    config=types.GenerateContentConfig(
        system_instruction=self.system_instruction,
        temperature=0.7,
    ),
)
```

Gemini is the only backend that accepts an **image part** in this codebase, which
is why screen vision is pinned to it regardless of the selected chat model.

### openai (pointed at Groq)

**Used for:** GPT-OSS 20B and GPT-OSS 120B through Groq's OpenAI-compatible API.

```python
self.cloud_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=...,
)
completion = self.cloud_client.chat.completions.create(
    model=self.ai_model,
    messages=[{"role": "system", ...}, {"role": "user", ...}],
)
```

Using the official `openai` SDK instead of a Groq-specific client keeps the call
shape familiar and makes swapping to another OpenAI-compatible host a base-URL
change. The model IDs (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`) are passed
straight through.

### ollama

**Used for:** fully local inference with Qwen 2.5 3B.

```python
response = ollama.chat(model="qwen2.5:3b", messages=messages)
```

This is the offline / privacy path: no prompt leaves the machine, at the cost of
model quality and speed on CPU. The client talks to `localhost:11434` by default.

### edge-tts

**Used for:** neural text-to-speech (`hi-IN-SwaraNeural`).

- Free, no key, high-quality neural voices.
- Returns MP3, which `QMediaPlayer` plays natively.
- Async API is wrapped in `asyncio.run()` inside a daemon thread.

Trade-off: it is a cloud service. Speech text leaves the machine, and synthesis
fails without a connection. The code degrades to text-only output on failure.

### psutil

**Used for:** CPU and RAM percentages once per second for the telemetry panel.

A single `psutil.cpu_percent()` / `virtual_memory().percent` pair is enough; no
platform-specific performance counters are needed.

### Playwright

**Used for:** headful Chromium browser automation (`automate web <query>`).

Why Playwright over Selenium: bundled browser binaries, a synchronous API that is
easy to run on a worker thread, and auto-waiting selectors. It is imported inside
`try/except ImportError` so the app still runs without it.

### PyAutoGUI

**Used for:** screenshots, mouse clicks, cursor position, and keyboard tab/enter
navigation for the YouTube auto-open path.

It is also optional. Every call site checks `PYAUTOGUI_AVAILABLE` first and
returns a spoken explanation when the package is missing.

### python-dotenv

**Recommended, not yet wired in.** The prototype hardcodes credentials; the
security audit shows the exact refactor that uses `python-dotenv` to load
`GEMINI_API_KEY` and `GROQ_API_KEY` from `.env`.

---

## Listener dependencies

| Package | Role | Notes |
|---|---|---|
| `sounddevice` | 16 kHz mono capture | PortAudio bindings; needs a working input device |
| `numpy` | Audio buffer math | Concatenates frames and converts to int16 |
| `SpeechRecognition` | Google Web Speech API wrapper | `recognize_google` uploads the WAV to Google |

`SpeechRecognition` is the reason the listener is isolated: it performs a network
request inside the recording loop, and any failure there should not affect the UI.

---

## Standard library leverage

| Module | Use |
|---|---|
| `threading` | Daemon workers for inference, TTS, Playwright, auto-click |
| `asyncio` | Runs the async Edge-TTS client inside a thread |
| `tempfile` | Per-utterance MP3 filenames |
| `json` | To-do persistence |
| `webbrowser` | Shortcuts, Google, YouTube, Wikipedia |
| `base64`, `io.BytesIO` | In-memory PNG encoding for vision |
| `ctypes` | Windows AppUserModelID for taskbar identity |
| `re` | Emoji stripping before synthesis |
| `math`, `random` | Particle motion and orbit |

---

## External services

| Service | Auth | Data sent | Used by |
|---|---|---|---|
| Google Gemini | API key | Prompts, system instruction, screenshots | Chat + vision |
| Groq Cloud | API key | Prompts, system instruction | Chat |
| Google Web Speech | None (public endpoint) | Recorded audio | Listener |
| Edge-TTS | None | Reply text | Speech synthesis |
| Ollama | None (local) | Prompts | Local chat |
| Wikipedia / websites | None | Search terms | `webbrowser` |

Privacy consequence: with the default settings, **microphone audio and screen
captures leave the machine**. The security audit treats this as a first-class
finding, not a footnote.

---

## Version and compatibility notes

- `PySide6>=6.7,<7.0` — Qt 6 only; the code uses `Qt.WindowType` enums and
  `QVideoSink`, both Qt 6 APIs.
- `google-genai>=1.0` — the newer `google-genai` SDK, not the legacy
  `google-generativeai` package. Imports are `from google import genai`.
- `openai>=1.40` — `chat.completions.create` is stable across 1.x.
- `ollama>=0.4` — `ollama.chat` returns a mapping with `["message"]["content"]`.
- `numpy>=2.0` — only used by the listener; keep it out of the UI environment.
- `edge-tts>=7.0` — `Communicate.save()` is async; the code uses `asyncio.run`.

### Why two Python versions?

Binary wheel availability, not language features. Qt 6, NumPy 2, and SoundDevice
do not always publish wheels for a brand-new interpreter on day one. Pinning the
audio process to 3.12 removed an entire class of install failures while letting
the UI use the newest interpreter. A production build would unify on one version
once the wheel matrix catches up.

---

## What was deliberately not used

| Alternative | Why not |
|---|---|
| Electron / Tauri | The UI is custom-painted; a browser runtime adds weight without helping |
| Flask / FastAPI backend | Single-user local app; a server would add attack surface and latency |
| A database | Three small JSON/text files are sufficient and hand-editable |
| LangChain | The abstraction needed is one function, not an orchestration framework |
| Whisper local STT | Larger install and slower on CPU; Google STT was adequate for a prototype |
| A thread pool | One inference and one TTS job per action is the intended concurrency ceiling |

The through-line: **use the smallest tool that removes the hardest part of the
job**, and keep the seams visible enough to replace later.
