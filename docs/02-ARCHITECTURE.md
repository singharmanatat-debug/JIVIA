# 02 · Architecture

## System context

J.I.V.I.A. is a local desktop application composed of two cooperating processes
and four external services. There is no backend server and no database — all
state lives in the user's home directory as small JSON/text files.

```mermaid
flowchart TB
    USER([User])

    subgraph Machine["Windows PC"]
        subgraph P1["Process 1 · Listener.py (Python 3.12)"]
            MIC[Microphone]
            REC[5 s recorder<br/>sounddevice]
            STT[SpeechRecognition<br/>Google Web API]
            MIC --> REC --> STT
        end

        BRIDGE[("~/.jivia_speech_bridge.txt")]
        STT --> BRIDGE

        subgraph P2["Process 2 · main.py (Python 3.14)"]
            POLL[QTimer · 1 s poller]
            ROUTER[Command router]
            WORKER[AI worker threads]
            TTS[Edge-TTS worker]
            AUDIO[Audio queue]
            QT[Qt event loop<br/>paintEvent @ 30 ms]

            POLL --> ROUTER
            ROUTER --> WORKER
            WORKER --> TTS --> AUDIO
            ROUTER --> QT
            WORKER --> QT
        end

        BRIDGE --> POLL
        AUDIO --> SPK[Speakers]
        QT --> SCREEN[Screen]
    end

    USER -->|speaks| MIC
    USER -->|types| ROUTER
    USER -->|views| SCREEN

    WORKER -->|HTTPS| GEM[Google Gemini]
    WORKER -->|HTTPS| GROQ[Groq Cloud]
    WORKER -->|HTTP| OLL[Ollama localhost]
    ROUTER -->|HTTP| GEM
```

## Runtime topology

| Process | Environment | Responsibility | Why separate |
|---|---|---|---|
| `main.py` | `.venv` (Python 3.14 in the original) | UI, routing, inference, TTS, automation | Owns the Qt event loop and cloud SDKs |
| `Listener.py` | `venv312` (Python 3.12) | Microphone capture and transcription | Audio wheels (`sounddevice`, `SpeechRecognition`) were most reliable on 3.12; isolation prevents audio crashes from taking down the UI |

The two are launched silently by `run_jivia.vbs`, which starts each with its own
interpreter and no console window.

## Component inventory

| Component | File / class | Responsibility |
|---|---|---|
| Launcher | `run_jivia.vbs` | Starts both processes hidden |
| Voice bridge | `Listener.py` | Records, transcribes, writes text |
| App window | `JiviaWindow` | UI, routing, state, rendering |
| Signals | `WorkerSignals` | Thread-safe `str` delivery to the UI thread |
| Particle | `Particle` | Per-particle motion and orbit behavior |
| Browser agent | `WebAutomationAgent` | Headful Playwright search session |
| Render loop | `animate` + `paintEvent` | 30 ms tick, custom painting |
| Telemetry | `update_telemetry` | `psutil` CPU/RAM sample every 1 s |
| Audio queue | `generate_and_queue` → `play_next_in_queue` | Sequential speech playback |
| Persistence | `load_todos` / `save_todos` | JSON to-do list |

## Data flow

### 1. Voice command

```mermaid
sequenceDiagram
    actor U as User
    participant L as Listener.py
    participant B as Bridge file
    participant W as JiviaWindow
    participant R as Router
    participant AI as Model backend
    participant T as Edge-TTS

    U->>L: speech
    L->>L: record 5 s @ 16 kHz
    L->>L: Google STT
    L->>B: write transcript
    W->>B: poll every 1 s
    B-->>W: transcript
    W->>W: dedupe (last_command)
    W->>R: handle_command_string()
    alt local intent
        R->>R: execute action
        R->>T: reply text
    else model intent
        R->>AI: prompt + system instruction
        AI-->>R: reply
        R->>T: reply text
    end
    T-->>W: audio_ready signal
    W->>W: enqueue + play
```

### 2. Text command

The input field's `returnPressed` signal calls `process_text_command`, which
clears the field, appends the user message to the chat log, and calls the same
`handle_command_string` used by voice. Text and voice are therefore behaviorally
identical — only the transport differs.

### 3. Screen vision

```mermaid
sequenceDiagram
    participant W as JiviaWindow
    participant P as PyAutoGUI
    participant G as Gemini
    participant T as Edge-TTS

    W->>W: set status THINKING
    W->>P: screenshot()
    P-->>W: PIL image
    W->>W: encode PNG in BytesIO
    W->>G: image part + Hinglish instruction
    G-->>W: description
    W->>T: speak description
```

The screenshot never touches disk: it is encoded in memory and sent directly to
the model.

### 4. Browser automation

`WebAutomationAgent.perform_browser_task` launches headful Chromium, navigates to
Google, fills the query box, presses Enter, waits seven seconds, and closes the
browser. It runs on a daemon thread so the interface stays live while Chromium
starts.

## Concurrency model

The Qt event loop is the only thread allowed to touch widgets. Everything else
funnels through two signals.

```python
class WorkerSignals(QObject):
    response_ready = Signal(str)
    audio_ready = Signal(str)
```

| Work | Execution | Return path |
|---|---|---|
| Model inference | `threading.Thread(daemon=True)` | `response_ready.emit(reply)` |
| TTS synthesis | `threading.Thread(daemon=True)` | `audio_ready.emit(filename)` |
| Screen vision | daemon thread | `response_ready.emit(text)` |
| Playwright | daemon thread | none (fire-and-forget) |
| YouTube auto-click | daemon thread | none |
| Animation | `QTimer(30 ms)` | `update()` |
| Telemetry | `QTimer(1000 ms)` | state + `update()` |
| Bridge polling | `QTimer(1000 ms)` | router call |

**Why signals and not direct calls?** Qt widgets are not thread-safe. Emitting a
signal from a worker queues the slot onto the GUI thread, which is the supported
way to cross the boundary. The alternative — worker code calling `append_chat`
directly — produces intermittent crashes that are hard to reproduce.

**Backpressure:** there is deliberately no thread pool. Each user action starts at
most one inference and one TTS job. The audio *queue* is the only buffer, and it
is drained in order. This keeps the prototype simple; a production version would
add cancellation tokens and request IDs.

## State and storage

| State | Location | Format | Lifetime |
|---|---|---|---|
| To-do list | `~/.jivia_todo_list.json` | JSON array | Persistent |
| Voice transcript | `~/.jivia_speech_bridge.txt` | Plain text | Transient, cleared after read |
| Speech audio | `%TEMP%/jivia_speech_*.mp3` | MP3 | Until temp cleanup |
| Conversation history | In-memory list | Python list | Process lifetime (currently unused in prompts) |
| UI state | `JiviaWindow` attributes | — | Process lifetime |

The bridge file doubles as a mutex of sorts: the writer truncates after reading,
and the reader clears after consuming. A failed read is swallowed, so a partial
write is retried on the next tick.

## Rendering pipeline

`paintEvent` is a pure function of window state:

1. If the intro video is active and a frame is available, draw the scaled frame
   and return early — the dashboard is not painted underneath.
2. Fill the background (`#050a12`).
3. Draw 100 particles at `alpha=220` when thinking, `120` otherwise.
4. Draw the identity panel (name + status).
5. Draw the telemetry panel (CPU and RAM labels plus bar fills scaled by `2.2 × %`).
6. End the painter.

The animation timer only mutates particle positions and the rotation angle; it
does not allocate widgets. This separation keeps the paint path predictable and
avoids layout thrash.

## Model abstraction

All backends answer the same question — "given a system instruction and a prompt,
return a string" — but their SDKs differ:

| Backend | Client | Call | Config |
|---|---|---|---|
| Gemini | `genai.Client` | `models.generate_content` | `GenerateContentConfig(system_instruction, temperature=0.7)` |
| Groq | `OpenAI(base_url=...)` | `chat.completions.create` | System + user messages |
| Ollama | `ollama` | `ollama.chat` | System + user messages |

`query_active_ai` normalizes the three responses into one string, strips stray
`json` code fences, and optionally appends a Wikipedia follow-up prompt when the
answer touches topics like physics, history, or cognition.

## Failure handling

| Failure | Behavior |
|---|---|
| Missing Playwright | Feature reports unavailability; app continues |
| Missing PyAutoGUI | Same; vision/desktop commands explain the requirement |
| Model call raises | User hears "Connection me thodi problem hai…" |
| TTS raises | Exception logged; text still appears in chat |
| Bridge read fails | Silently skipped; retried next second |
| Unknown command | Falls through to the model |

This is intentionally forgiving: a personal assistant that crashes on a missing
optional dependency is worse than one that explains what is unavailable.

## Design trade-offs

| Decision | Benefit | Cost |
|---|---|---|
| File-based IPC | Zero infrastructure, debuggable with Notepad | Polling latency, no delivery guarantee |
| Fixed 5 s recording | Simple, works with Google STT | Awkward pacing, cut-off speech |
| Keyword router | Instant, deterministic, offline | False positives, limited language coverage |
| One window class | Easy to reason about | 800-line file, hardcoded geometry |
| No conversation memory | Cheap and predictable | No follow-up context |
| Daemon threads | Never blocks shutdown | No graceful cancellation |

## Extension points

- **New model backend:** add an item to `model_selector`, extend the `if/elif` in
  `query_active_ai`.
- **New command:** add a branch in `handle_command_string` before the model
  fallback.
- **New theme:** add a tuple to the `themes` dict and a selector entry.
- **New voice:** change the Edge-TTS voice constant per user setting.
- **New IPC:** replace the bridge file with a local socket while keeping the same
  `check_voice_bridge` contract.
