# 09 · Case Study

A portfolio case study has one job: show how you think. This one is written in STAR
format, keeps the scope honest (a personal prototype, not a shipped product), and
focuses on the decisions that were actually hard.

---

## At a glance

| | |
|---|---|
| **Project** | J.I.V.I.A. — a holographic, voice-first desktop assistant |
| **Role** | Solo: concept, UI design, architecture, implementation, testing, documentation |
| **Timeline** | Personal project, built iteratively over evenings and weekends |
| **Stack** | Python, PySide6/Qt6, Gemini, Groq, Ollama, Edge-TTS, SpeechRecognition, Playwright, PyAutoGUI |
| **Size** | ~870 lines: one 808-line UI/AI process, one 56-line listener, one VBS launcher |
| **Status** | Working prototype on Windows; documented, audited, not packaged |
| **What is real** | Every feature in [03 · Features](03-FEATURES.md) runs on the original machine |
| **What is not** | No users, no telemetry, no production hardening, no test suite |

---

## Situation

I wanted a desktop assistant that felt like part of the operating system instead of a
chat tab. The existing options fell into two camps: browser-based assistants that
disappear when the tab closes, and heavyweight frameworks that bury the interesting
parts under configuration. Neither taught me how the pieces fit together.

The constraints I set were deliberately tight:

- **One machine, one user.** Windows 10/11, a microphone, and a normal desktop.
- **Python and Qt.** No Electron, no web view, no second language.
- **Voice first, but text always available.** The app must be usable in a quiet room
  and in a meeting.
- **Multiple brains.** A hosted model, a fast hosted model, and a fully local model,
  switchable at runtime.
- **Visible craft.** The interface should look like nothing else on the desktop.
- **Small enough to understand.** A single developer should be able to read the whole
  thing in an afternoon.

The implicit goal was not "ship a product." It was "build the smallest system that
exercises UI rendering, concurrency, audio, cloud APIs, local inference, and OS
automation together — and document the seams honestly."

---

## Task

Concretely, the build had to:

1. Render a frameless, always-on-top dashboard with a custom aesthetic and live
   telemetry.
2. Capture speech continuously, transcribe it, and route the text into the same
   command pipeline as typed input.
3. Speak responses through a neural voice without blocking the UI or cutting off
   overlapping replies.
4. Abstract three different AI APIs behind a single call.
5. Perform local actions: open sites, run browser automation, move the window, manage
   a persistent to-do list, and analyze the screen.
6. Degrade gracefully when optional pieces (Playwright, PyAutoGUI, Ollama, the
   microphone) are missing.
7. Stay readable: no framework, no plugin system, no premature abstraction.

---

## Action

### 1. Split the fragile part into its own process

Audio is where Windows Python apps go to die: exclusive-mode devices, missing
PortAudio DLLs, sample-rate mismatches, driver resets. Putting the recorder in the
Qt process meant any audio failure froze the dashboard.

I made the listener a separate Python 3.12 process with its own virtual environment
and a single job: record, transcribe, write. The UI polls a text file once per second.
The seam is deliberately boring:

```
microphone → 5 s WAV → Google STT → ~/.jivia_speech_bridge.txt → UI router
```

**Trade-off:** one second of polling latency and no delivery acknowledgement, in
exchange for crash isolation and a bridge you can inspect in Notepad. For a
single-user local app, that is the right trade. For anything networked, it is not —
which is why the roadmap replaces it with a local socket.

### 2. Make thread safety structural, not careful

Qt widgets may only be touched from the GUI thread. The naive fix is discipline:
"remember not to call `append_chat` from the worker." Discipline fails under deadline.

Instead, one tiny `QObject` owns the only two signals back to the UI:

```python
class WorkerSignals(QObject):
    response_ready = Signal(str)
    audio_ready = Signal(str)
```

Every worker ends in `emit`. No worker holds a widget reference. Qt's queued
connections move the slot onto the GUI thread, so correctness comes from the
architecture rather than from memory.

**Trade-off:** no request IDs and no cancellation, so two rapid commands can interleave.
Acceptable for one user; the first thing I would add for multi-user.

### 3. Queue speech instead of interrupting it

The first version called `setSource()` as soon as synthesis finished. Two quick
commands produced a sentence that started twice and ended once. The fix was to
separate synthesis from playback with a list and a state flag, and to use
`playbackStateChanged` as the clock:

```python
def on_audio_file_ready(self, filename):
    self.audio_queue.append(filename)
    if not self.is_speaking:
        self.play_next_in_queue()
```

Barge-in is the inverse: clear the queue **before** stopping the player, so the
`StoppedState` callback cannot immediately start the next track.

**Trade-off:** full synthesis before playback adds latency. Streaming TTS would fix
it but needs a different player pipeline; that is a roadmap item, not a prototype
requirement.

### 4. Normalize at the seam, not with a class hierarchy

Gemini, Groq (OpenAI-compatible), and Ollama disagree about clients, message shapes,
and response objects. The UI should not know any of that. One function,
`query_active_ai(prompt)`, branches on the backend and returns a string:

```python
if self.model_backend == "gemini":
    ...
elif self.model_backend == "groq":
    ...
elif self.model_backend == "ollama":
    ...
```

The combo box stores `(model_id, backend)` as item data, so adding a model is a UI
line and adding a backend is one branch. Three branches are easier to read than three
adapter classes in an 800-line app; the seam exists where it matters — the router
calls one name.

### 5. Paint the interface instead of stacking widgets

A sci-fi dashboard built from nested frames and stylesheets turns into a layout-engine
fight. Rounded panels, glows, scanlines, and 100 particles do not map onto box layouts.

I made the window a single widget with a custom `paintEvent`. Only the interactive
controls are real widgets: chat log, input, mic button, two combo boxes. Everything
decorative — particles, panels, telemetry bars, status text — is drawn.

```python
painter.fillRect(self.rect(), QColor("#050a12"))
for p in self.particles:
    painter.setBrush(QColor(*self.theme_rgb, alpha))
    painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)
```

Painting is a pure function of state: particle positions, theme tuple, CPU/RAM
numbers, status string. A 30 ms timer mutates only those values and calls `update()`.

**Trade-off:** no accessibility tree and hardcoded coordinates. A production UI would
keep the painted layer for ambience and move everything interactive into real,
focusable widgets.

### 6. Design failure as a first-class path

Optional dependencies are imported behind flags, and every call site returns a spoken
explanation instead of raising:

```python
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
```

The same pattern covers PyAutoGUI, Ollama, a missing video file, a corrupt todo JSON,
a failed model call, and a failed TTS job. A reviewer who clones the repo without
installing Chromium still gets a working assistant that explains what is missing —
in character.

### 7. Treat the persona as an engineering constraint

The system instruction is not decoration. It encodes three constraints that change
the product's feel:

- **Length:** 1–2 sentences, because long replies are painful over TTS.
- **Address:** "Sir," for a consistent voice.
- **Grammar:** female Hindi/Hinglish verb endings, which models otherwise default to
  masculine.

The same string is reused across all backends, so switching models does not switch
personality.

### 8. Audit the thing before calling it portfolio-ready

The original code had live API keys inline, an always-on microphone, and full-screen
capture sent to a cloud model. Those are not footnotes; they are the most important
things a reviewer should know. I wrote [08 · Security Audit](08-SECURITY-AUDIT.md)
with severity, evidence, and drop-in fixes rather than quietly deleting the evidence.

---

## Result

### What works

- Boots into an animated dashboard in about four seconds.
- Accepts voice and text through one router.
- Switches between four models without a restart.
- Speaks through a queue, with working barge-in (`stop`, `ruk jao`, `chup`).
- Opens sites, runs Playwright searches, moves its own window, tracks the cursor.
- Describes the screen through Gemini vision.
- Persists a to-do list across restarts.
- Survives missing optional dependencies with spoken, in-character errors.

### What it demonstrates

| Skill | Evidence |
|---|---|
| Desktop UI engineering | Custom `paintEvent`, frameless window, theme system, live telemetry |
| Concurrency | Worker threads, queued signals, TTS queue, barge-in |
| Systems integration | Two processes, file IPC, 16 kHz audio capture, STT |
| API abstraction | One function over three SDKs and four models |
| Local inference | Ollama backend with a small Qwen model |
| Automation | Playwright browser control, PyAutoGUI cursor and window control |
| Product thinking | Persona constraints, graceful degradation, status states |
| Security judgment | Documented threat model, severity ranking, concrete fixes |
| Communication | This documentation pack |

### What it does not claim

- No users, retention, or revenue metrics. It is a personal prototype.
- No latency benchmarks beyond observed behavior (voice ≈ 5–6 s; text is immediate).
- No automated tests. The verification checklist in [05 · Setup](05-SETUP.md#8-verification-checklist)
  is manual.
- No production hardening. The security audit is a plan, not a completed remediation.

Being precise about this is part of the portfolio: a reviewer can trust the claims
that *are* made.

---

## Challenges and how they were resolved

| Challenge | Symptom | Resolution | Residual cost |
|---|---|---|---|
| Audio crashed the UI | Dashboard froze when the mic driver reset | Separate listener process + file bridge | 1 s latency, no ack |
| Overlapping speech | Second reply cut the first mid-word | Synthesis queue + playback state machine | Full synthesis before playback |
| Cross-thread widget access | Intermittent Qt crashes | Single `WorkerSignals` object, emit-only workers | No request IDs or cancellation |
| Three incompatible SDKs | Router filled with client-specific code | One `query_active_ai` seam | A long function instead of adapters |
| Sci-fi UI vs. Qt layouts | Nested frames fought every resize | Custom paint path for decoration | No accessibility tree |
| Missing optional tools | Import errors on a fresh clone | Flag-guarded imports + spoken fallbacks | Some features silently unavailable |
| Boot video failure | Black window on unsupported codecs | Timer-driven transition independent of media | Four seconds of black screen |
| Secrets in source | Keys in `main.py` | Audit + `config.py` refactor + rotation | Requires manual key rotation |

---

## Lessons

1. **Put the fragile thing in its own process.** Audio, browser automation, and model
   calls all fail in ways that should not take down the UI. Isolation is cheaper than
   defensive coding.
2. **Make correctness structural.** A single signal object beats a hundred careful
   comments about which thread may touch a widget.
3. **Choose the seam before the abstraction.** One function over three SDKs was right
   for this size. A class hierarchy would have been ceremony.
4. **Design the failure text.** "PyAutoGUI available nahi hai, Sir" is better product
   design than a traceback, and it costs one `else`.
5. **A prototype's security debt is part of the story.** Rotating keys and writing an
   audit demonstrates more judgment than pretending the first version was clean.
6. **Scope is a feature.** One file, one user, one machine made it possible to finish
   and to explain every line.
7. **Documentation is engineering work.** Writing the architecture forced me to notice
   the unused memory file, the missing acknowledgement, and the hardcoded geometry.

---

## If I built it again

- **Start with configuration.** `.env` + `config.py` from commit one; never let a key
  touch source.
- **Use a local socket for IPC.** Same simplicity, lower latency, real backpressure.
- **Add a request ID and a cancellation token** to the worker layer before adding a
  second feature that depends on ordering.
- **Write five router tests first.** The command parser is pure string logic and is
  the easiest part to test.
- **Separate the painted ambience from the interactive UI** so accessibility and
  layout come for free.
- **Instrument latency from day one** (capture → STT → model → first audio) instead of
  estimating it after the fact.

---

**Next:** [10 · Roadmap](10-ROADMAP.md) · **Back to:** [README](../README.md)
