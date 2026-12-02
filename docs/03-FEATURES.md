# 03 · Features

## Feature matrix

| # | Feature | What the user experiences | Implementation | Status |
|---|---|---|---|---|
| 1 | Holographic boot | A short video plays before the dashboard appears | `QMediaPlayer` → `QVideoSink` → `paintEvent` | ✅ |
| 2 | Frameless dashboard | No title bar; the UI fills the screen | `FramelessWindowHint`, custom painting | ✅ |
| 3 | Particle field | Floating dots that orbit faster while thinking | `Particle` class, 30 ms timer, 100 instances | ✅ |
| 4 | Live telemetry | CPU and RAM percentages with bars | `psutil` sampled every second | ✅ |
| 5 | Status states | `INITIALIZING`, `THINKING`, `AWAITING INPUT` | `jivia_status` string in paint | ✅ |
| 6 | Voice input | Speak a command, it appears in chat | `Listener.py` + bridge file | ✅ |
| 7 | Text input | Type a command and press Enter | `QLineEdit.returnPressed` | ✅ |
| 8 | Neural speech | Replies are spoken naturally | Edge-TTS + `QMediaPlayer` queue | ✅ |
| 9 | Barge-in / stop | Say "stop" to silence immediately | Queue clear + player stop | ✅ |
| 10 | Multi-model switching | Pick a cloud or local brain from a dropdown | Combo box + backend dispatch | ✅ |
| 11 | Persona prompting | Concise replies, "Sir", female Hinglish grammar | System instruction | ✅ |
| 12 | Screen vision | Ask what is on screen and hear a description | PyAutoGUI + Gemini image input | ✅ |
| 13 | Web shortcuts | Open YouTube, GitHub, Gmail, ChatGPT, etc. | `webbrowser` + shortcut map | ✅ |
| 14 | Google search | Search any phrase | `webbrowser` search URL | ✅ |
| 15 | YouTube search | Search, optionally auto-open the first result | URL + PyAutoGUI tab/Enter | ✅ |
| 16 | Scripted browser automation | A headful Chromium session performs a search | Playwright | ✅ |
| 17 | Desktop control | Click, minimize, maximize, reposition, follow cursor | PyAutoGUI + Qt window methods | ✅ |
| 18 | Wikipedia follow-up | Offers to open a related article | Keyword detection + confirmation | ✅ |
| 19 | Persistent todos | Add and read tasks across restarts | JSON in home directory | ✅ |
| 20 | Three themes | Cyan, violet, emerald colorways | Stylesheet + RGB tuple swap | ✅ |
| 21 | Silent launch | Starts both processes without consoles | `run_jivia.vbs` | ✅ |
| 22 | Graceful degradation | Missing optional packages do not crash the app | `try/except ImportError` flags | ✅ |

## Command catalog

### Conversation and control

| Input | Behavior |
|---|---|
| anything not matched | Sent to the active model |
| `stop`, `ruk jao`, `chup`, `bas`, `halt`, `quiet` | Clears speech queue, stops playback |
| `exit`, `shutdown` | Speaks a sign-off, closes after 3 s |
| `yes`, `haan`, `open it`, `khol do` | Confirms a pending Wikipedia offer |

### Web

| Input | Behavior |
|---|---|
| `open youtube` | Sets "awaiting search topic" mode |
| `search for <x>` / `search about <x>` | Google search for `<x>` |
| `youtube <x>` / `search on youtube for <x>` | YouTube results; auto-clicks first video |
| `open <site>` | Known shortcut or raw domain |
| `automate web <x>` / `browse for <x>` | Playwright headful search |
| `<answer to "what should I search?">` | Runs the pending YouTube search |

Known shortcuts: YouTube, Google, GitHub, ChatGPT, Stack Overflow, Gmail,
WhatsApp Web, Physics Wallah (`pw.live`).

### Desktop and window

| Input | Behavior |
|---|---|
| `see my screen`, `screen dekh`, `what do you see` | Screenshot → Gemini vision → spoken summary |
| `click` | Left-click at the current cursor position |
| `minimize`, `corner`, `chota`, `hide` | Minimizes the window |
| `maximize`, `full screen`, `bada` | Full-screen mode |
| `top left` | 960×540 at the top-left corner |
| `other screen`, `second screen`, `dusri screen` | Moves to a secondary display region |
| `follow my cursor`, `follow me` | Snaps near the cursor position |

### Productivity

| Input | Behavior |
|---|---|
| `add task <x>`, `todo <x>`, `to-do <x>` | Appends to the persistent list |
| `show tasks`, `my tasks` | Reads the list aloud and on screen |

### Configuration

| Control | Options |
|---|---|
| Model | Gemini 1.5 Flash · GPT-OSS 20B (Groq) · GPT-OSS 120B (Groq) · Qwen 2.5 3B (Ollama) |
| Theme | Cyber Cyan · Neon Violet · Emerald Matrix |
| Mic | On / Off toggle button |

## Implementation notes

### Model routing

`on_model_changed` stores a tuple `(model_id, backend)` as item data. The backend
is used by `query_active_ai`; the model id is passed straight to the SDK. This
means adding a model is a one-line UI change plus a branch if the backend is new.

### Speech pipeline

Emojis are stripped with a Unicode regex before synthesis because some voices
read them literally. Each utterance becomes a uniquely named MP3 in the temp
directory. `QMediaPlayer.playbackStateChanged` advances the queue when a track
stops, which handles arbitrary-length replies without timers.

### "Thinking" state

Setting status to `THINKING...` does two things: it changes the label and switches
particles into orbit mode at 4× rotation speed. It is reset when a response
arrives. This is purely cosmetic but makes latency legible.

### Wikipedia offer

After a model reply, if the response mentions physics, quantum mechanics,
relativity, psychology, history, neurons, thermodynamics, or cognition, the
assistant appends "Kya ise Wikipedia par khol du, Sir?" and waits for confirmation.
The pending topic is stored in `pending_wiki_topic`.

### Theming

`on_theme_changed` swaps a color string and an RGB tuple, then restyles the
dropdowns, input, chat, mic button, and glow effect before repainting. The video
frame, particle colors, panels, and telemetry bars all read from the same tuple.

### Data persistence

Todos are loaded at startup and written on every mutation. The file is plain JSON,
so it can be edited by hand. Failures are logged and ignored — a corrupt file
resets to an empty list rather than crashing the assistant.

## Gaps and rough edges

- `conversation_history` is populated nowhere and never sent to a model.
- `MEMORY_FILE` is defined but unused — a memory feature was planned, not shipped.
- `"click" in command` matches any sentence containing the word.
- `showFullScreen`/`setGeometry` assume a 1920-wide layout.
- Icon and video paths are absolute and machine-specific.
- There is no wake word; the listener transcribes continuously when the mic is on.
- No rate limiting or request cancellation.
