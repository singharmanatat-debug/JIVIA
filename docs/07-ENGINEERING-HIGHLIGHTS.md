# 07 · Engineering Highlights

The feature list is the easy part. This document is about the decisions that made
the thing hold together: thread safety, queueing, process isolation, backend
normalization, custom rendering, and failure containment.

---

## 1. Keeping Qt single-threaded with signals

**Problem.** Model calls, Edge-TTS, Playwright, and screenshots all block. Running
them on the GUI thread freezes the particles, telemetry, and input. Touching
widgets from a worker thread causes intermittent crashes that are painful to
reproduce.

**Solution.** One tiny signal object is the only bridge back to the UI:

```python
class WorkerSignals(QObject):
    response_ready = Signal(str)
    audio_ready = Signal(str)
```

```python
self.signals = WorkerSignals()
self.signals.response_ready.connect(self.on_ai_response_received)
self.signals.audio_ready.connect(self.on_audio_file_ready)
```

Every worker ends with `emit`, never with `self.append_chat(...)`:

```python
threading.Thread(
    target=self.query_active_ai,
    args=(prompt,),
    daemon=True,
).start()
```

**Why it works.** Qt delivers a signal emitted from a worker as a queued
invocation on the receiver's thread. The slot runs on the GUI thread, so widget
access is legal and ordered. Daemon threads mean a closed window never waits on a
stuck network call.

**What it costs.** No request IDs, no cancellation, and no result ordering. Two
rapid commands can interleave responses. That is acceptable for a single-user
prototype but is the first thing to fix in a production version.

---

## 2. A speech queue instead of “play the newest file”

**Problem.** Pressing Enter twice quickly starts two TTS jobs. Naively calling
`setSource()` on the second result cuts off the first sentence mid-word.

**Solution.** Synthesis and playback are decoupled by a list and a state flag:

```python
def on_audio_file_ready(self, filename):
    self.audio_queue.append(filename)
    if not self.is_speaking:
        self.play_next_in_queue()

def check_audio_queue(self, state):
    if state == QMediaPlayer.PlaybackState.StoppedState and self.is_speaking:
        self.play_next_in_queue()
```

`playbackStateChanged` is the clock. There are no duration guesses and no
`sleep()` calls, so a 2-second reply and a 40-second reply use the same code path.

**Barge-in** is the inverse operation:

```python
self.audio_queue.clear()
self.speech_player.stop()
self.is_speaking = False
```

Clearing before stopping prevents the `StoppedState` callback from immediately
starting the next queued track.

**Trade-off.** Every utterance is fully synthesized before playback starts, which
adds latency. Streaming TTS would reduce time-to-first-audio but requires chunked
synthesis and a different player pipeline.

---

## 3. Process isolation for audio

**Problem.** Audio stacks are the most fragile part of a Windows Python app:
exclusive-mode devices, missing PortAudio DLLs, sample-rate mismatches, and driver
resets. A crash in the recorder should not take down the dashboard.

**Solution.** `Listener.py` is a separate process with its own interpreter and
dependencies. It owns the microphone end-to-end and communicates through a single
text file:

```
~/.jivia_speech_bridge.txt
```

Writer side (listener):

```python
with open(BRIDGE_FILE, "w", encoding="utf-8") as f:
    f.write(text)
```

Reader side (UI, every second):

```python
with open(BRIDGE_FILE, "r", encoding="utf-8") as f:
    command = f.read().strip()
if command:
    with open(BRIDGE_FILE, "w", encoding="utf-8") as f:
        f.write("")          # consume
    if command == self.last_command:
        return               # dedupe
    self.last_command = command
```

**Why a file?** Zero infrastructure, trivially debuggable with Notepad, and
survives either process restarting. For a local single-user app, the 1-second
polling latency is invisible next to the 5-second recording window.

**Honest limitations.** There is no atomic rename, no file lock, and no delivery
acknowledgement. The reader swallows exceptions and retries, which handles partial
writes in practice but is not a correctness guarantee. A production version would
use a local socket or a named pipe.

---

## 4. Normalizing three AI SDKs behind one function

**Problem.** Gemini, Groq (OpenAI-compatible), and Ollama have different clients,
message formats, and response shapes. The UI should not care.

**Solution.** `query_active_ai(prompt)` is the single entry point:

```python
if self.model_backend == "gemini":
    response = self.gemini_client.models.generate_content(
        model=self.ai_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=self.system_instruction,
            temperature=0.7,
        ),
    )
    reply = response.text.strip()

elif self.model_backend == "groq":
    messages = [
        {"role": "system", "content": self.system_instruction},
        {"role": "user", "content": prompt},
    ]
    completion = self.cloud_client.chat.completions.create(
        model=self.ai_model, messages=messages
    )
    reply = completion.choices[0].message.content.strip()

elif self.model_backend == "ollama":
    response = ollama.chat(model=self.ai_model, messages=messages)
    reply = response["message"]["content"].strip()
```

The UI stores `(model_id, backend)` as combo-box item data, so adding a model is a
one-line UI change. Adding a *backend* means one branch here.

**Design note.** The abstraction is deliberately a function, not a class hierarchy.
Three branches are easier to read than three adapter classes for a 800-line app.
The seam exists where it matters: the router calls one name.

---

## 5. Painting the interface instead of stacking widgets

**Problem.** A “sci-fi dashboard” built from nested frames, labels, and stylesheets
becomes a layout engine fight: rounded panels, glows, and particles do not map
cleanly onto box layouts.

**Solution.** The window is a single `QWidget` with a custom `paintEvent`:

```python
painter = QPainter(self)
painter.setRenderHint(QPainter.RenderHint.Antialiasing)
painter.fillRect(self.rect(), QColor("#050a12"))

for p in self.particles:
    painter.setBrush(QColor(*self.theme_rgb, alpha))
    painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)

# identity panel, telemetry panel, bars ...
```

Only the interactive controls (combo boxes, chat, input, mic button) are real
widgets. Everything decorative is drawn.

**Why it works.** Painting is a pure function of state: particle positions, the
theme tuple, CPU/RAM numbers, and the status string. The 30 ms timer mutates only
those values and calls `update()`; it never allocates widgets. That keeps the paint
path predictable and avoids layout thrash.

**Cost.** No accessibility tree, no CSS, no layout manager for the custom areas,
and hardcoded coordinates. A production UI would use a hybrid: real widgets for
everything interactive, a painted layer only for ambience.

---

## 6. Particle motion with two behavioural modes

Each of the 100 particles is a small state machine:

```python
self.mode = random.choice(["random", "circle"])
self.orbit_radius = random.uniform(60, 180)
self.orbit_speed = random.uniform(0.03, 0.07)
```

- **Idle:** drift at 0.5× velocity, wrap/reset when off-screen.
- **Thinking:** orbit particles follow a circle at 4× rotation; drifting particles
  move at 1.5×. Alpha rises from 120 to 220.

The “thinking” state is therefore not a spinner — the whole field changes
behaviour, which makes model latency legible without a progress bar.

`reset()` re-randomizes position, velocity, size, mode, angle, radius, and speed,
so the field never settles into a visible pattern.

---

## 7. Graceful degradation as a first-class path

Optional dependencies are imported behind flags:

```python
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False
```

Every call site checks the flag and returns a spoken explanation:

```python
if PYAUTOGUI_AVAILABLE:
    pos = pyautogui.position()
    ...
else:
    reply = "PyAutoGUI available nahi hai, Sir."
```

**Why it matters.** A portfolio reviewer may clone the repo without installing
Chromium or PyAutoGUI. The app still boots, still talks, still answers questions.
The failure is localized and explained in the product's own voice.

The same philosophy applies at runtime: a failed model call returns a friendly
line, a failed TTS job leaves the text in chat, and a corrupt todo file resets to
an empty list instead of raising.

---

## 8. In-memory vision pipeline

Screen analysis avoids the filesystem entirely:

```python
screenshot = pyautogui.screenshot()
buffered = BytesIO()
screenshot.save(buffered, format="PNG")

response = self.gemini_client.models.generate_content(
    model="gemini-1.5-flash",
    contents=[
        types.Part.from_bytes(data=buffered.getvalue(), mime_type="image/png"),
        f"User ne pucha: '{user_prompt}.' ...",
    ],
)
```

**Why it matters.** No temp files to clean up, no path handling, and no risk of a
screenshot lingering on disk. The image exists only in memory for the duration of
the request.

**Privacy cost.** The bytes go to Google. This is documented as a security finding,
not hidden in a footnote.

---

## 9. Persona engineering in the system instruction

The assistant's character is enforced with a single instruction string:

```python
self.professional_instruction = (
    "You are J.I.V.I.A., an advanced, highly efficient, and professional female "
    "personal AI assistant. Keep responses concise, direct, helpful, and natural "
    "(1-2 sentences max). Address the user as Sir. "
    "MANDATORY GRAMMAR RULE: When speaking or replying in Hindi or Hinglish, you "
    "MUST always use female pronouns and verb endings for yourself ... "
    "Never reply in pure English if the user speaks Hindi/Hinglish. ..."
)
```

Three constraints do most of the work: **length** (1–2 sentences keeps TTS
snappy), **address** (“Sir” gives consistent tone), and **grammar** (gendered
Hindi verb endings, which models otherwise default to masculine).

The same string is reused across Gemini (as `system_instruction`) and the
message-based backends (as a `system` message), so persona is backend-independent.

---

## 10. Boot sequence as a state transition

The intro is not a splash screen with a fixed sleep. It is a media pipeline with a
timer fallback:

```python
self.player.setSource(QUrl.fromLocalFile(mp4_filename))
self.player.play()

QTimer.singleShot(1000, lambda: self.generate_and_queue("All systems online..."))
QTimer.singleShot(4000, self.transition_to_dashboard)
```

`paintEvent` draws the latest video frame while `show_intro_video` is true and
returns early; `transition_to_dashboard` stops the player, flips the flag, reveals
the controls, focuses the input, and repaints.

**Why it works.** If the video is missing or codec support is absent, the timer
still fires and the dashboard appears. The boot experience degrades to a black
screen for four seconds instead of a dead app.

---

## Summary of engineering themes

| Theme | Concrete expression |
|---|---|
| Thread safety by construction | One signal object, no widget access from workers |
| Queue over interruption | Ordered speech playback, explicit barge-in |
| Isolation of fragile subsystems | Separate process for audio |
| Normalize at the seam | One `query_active_ai` for three SDKs |
| Render from state | Pure `paintEvent`, timer mutates data only |
| Fail small | Optional imports, friendly fallbacks, ignored corrupt state |
| Keep the prototype readable | Functions over frameworks, one file over ten |

These are the decisions worth discussing in an interview — more than any single
feature, they show how the system was reasoned about.
