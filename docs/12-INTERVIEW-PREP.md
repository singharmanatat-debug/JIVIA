# 12 · Interview Prep

Questions an interviewer can reasonably ask about this project, with answers that
match the code. Each answer is short enough to say out loud, followed by the deeper
point to use if they push.

The best signal you can give is **knowing where your own system breaks**. Several
answers below volunteer a weakness before the interviewer finds it.

---

## 1. The 60-second whiteboard

If they say "draw it," draw this and narrate the arrows:

```
┌─────────────────────────┐        ┌──────────────────────────────┐
│ Listener (Python 3.12)  │        │ UI / AI (Python 3.14, Qt6)   │
│                         │        │                              │
│ mic → 16 kHz capture    │        │ 1 s poller → command router  │
│     → 5 s windows       │        │      ├─ local actions        │
│     → Google STT        │        │      ├─ LLM abstraction      │
│     → bridge file  ─────┼───────▶│      │    ├─ Gemini           │
└─────────────────────────┘        │      │    ├─ Groq             │
                                   │      │    └─ Ollama           │
                                   │      └─ Edge-TTS worker      │
                                   │             ↓                │
                                   │        audio queue           │
                                   │             ↓                │
                                   │        QMediaPlayer          │
                                   │                              │
                                   │ custom paintEvent ← 30 ms    │
                                   └──────────────────────────────┘
```

Narration: "Two processes, one file contract. The listener isolates the fragile audio
stack. The UI owns routing, models, speech, and rendering. Workers never touch widgets;
they emit signals and Qt queues them onto the GUI thread."

That sentence covers architecture, concurrency, and the main design constraint in
about fifteen seconds.

---

## 2. Architecture and design

### Q: Why two processes instead of threads?

**Short:** Audio is the most failure-prone part of a Windows Python app. A crashed or
blocked recorder should not freeze the dashboard.

**Deeper:** Threads share an interpreter and a GIL; a native audio call that hangs can
still hold resources and is hard to kill. A separate process gives real isolation, a
separate dependency set, and the ability to restart the listener without losing UI
state. The cost is IPC and a second environment — worth it for this failure mode.

### Q: Why a file for IPC? Why not a socket?

**Short:** Zero infrastructure, inspectable with Notepad, survives either process
restarting. For a local single-user app, one-second polling is invisible next to a
five-second recording window.

**Deeper:** It is the weakest part of the design and I say so in the docs. There is no
atomicity, no acknowledgement, and no authentication. A local socket or named pipe
fixes latency and identity; that is the first Phase 2 roadmap item. I chose the file
because it made the seam debuggable while I was still learning the audio stack.

### Q: Walk me through a command from speech to sound.

1. Listener records five seconds at 16 kHz.
2. Google Web Speech returns a transcript.
3. Listener writes it to `~/.jivia_speech_bridge.txt`.
4. UI polls once per second, reads, truncates the file, dedupes against the last
   command.
5. Router checks local rules first (exit, stop, open, todo, vision, window).
6. Otherwise it starts a daemon thread calling `query_active_ai`.
7. The worker emits `response_ready`; the UI appends to chat.
8. A second worker calls Edge-TTS, writes an MP3 to `%TEMP%`, emits `audio_ready`.
9. The UI appends to the audio queue and starts playback if idle.
10. `playbackStateChanged` advances the queue when a track ends.

**The trap in that flow:** steps 7 and 8 are independent. Text can appear before audio,
and two rapid commands can interleave. That is a known limitation, not an accident.

### Q: Why is there a `last_command` dedupe?

The bridge file can be read twice if the truncate fails or the listener rewrites the
same text. The dedupe prevents double execution.

**But:** it also swallows a legitimately repeated command. Saying "stop" twice in a row
executes once. The correct fix is a message ID or a queue with acknowledgements, not a
single string comparison.

---

## 3. Concurrency

### Q: How do you keep Qt thread-safe?

**Short:** One `QObject` owns the only two signals back to the UI. Workers emit; they
never call widget methods.

```python
class WorkerSignals(QObject):
    response_ready = Signal(str)
    audio_ready = Signal(str)
```

**Deeper:** Qt's `AutoConnection` becomes a queued connection when emitter and receiver
live in different threads, so the slot runs on the receiver's thread. Because the
receiver is the window (GUI thread), widget access is legal and ordered. The design
makes the unsafe thing hard to write: there is no widget reference in the worker.

**Follow-up — "What if someone passes the window into the thread?"** Then you are back
to undefined behavior and intermittent crashes. The guard is code review plus keeping
workers as small functions that take strings and return strings.

### Q: The GIL — doesn't that make threads useless here?

No, because the work is I/O-bound: HTTP calls to Gemini/Groq, network TTS, file reads,
and Playwright's out-of-process browser. The GIL is released during I/O. Threads keep
the UI responsive without the complexity of asyncio inside a Qt event loop.

**When it would matter:** heavy local inference or image processing in-process. Ollama
runs as a separate service, so even local inference is an HTTP call. If I added
in-process CV, I would move it to a process.

### Q: Daemon threads — what's the risk?

The process can exit without joining them. A TTS write or a chat append can be cut off
at shutdown, and there is no cancellation for an in-flight model call. For a desktop
app that the user closes deliberately, the worst case is a missing final sentence. For
anything with durable work, I would use a thread pool with shutdown semantics and a
cancellation token.

### Q: Two commands at once — what happens?

Two daemon threads race. Responses can arrive out of order, and the chat log reflects
arrival order, not request order. Speech is serialized by the queue, so audio does not
overlap, but the *content* can be out of order. Fix: request IDs, a single worker
queue, and cancellation of superseded requests.

### Q: How does barge-in work?

```python
self.audio_queue.clear()
self.speech_player.stop()
self.is_speaking = False
```

Order matters. If you stop first, `playbackStateChanged(StoppedState)` fires and the
queue handler immediately starts the next track. Clearing first makes the stop final.

---

## 4. LLM integration

### Q: How do you support three providers without a mess?

One function, `query_active_ai(prompt)`, branches on `self.model_backend`:

- **Gemini:** `models.generate_content` with a `system_instruction` config.
- **Groq:** OpenAI-compatible `chat.completions.create` with a system message.
- **Ollama:** `ollama.chat` with the same message list.

The UI stores `(model_id, backend)` as combo-box item data. Adding a model is a UI
line; adding a backend is one branch.

**Why not adapter classes?** For three providers in an 800-line app, a class hierarchy
is ceremony. The important seam is the call site, and that is already singular. If the
providers grew to ten or needed per-provider retry/streaming, I would extract a
protocol with three implementations.

### Q: Where does the persona live?

A single instruction string, reused as Gemini's `system_instruction` and as the
`system` message for message-based providers. It encodes length (1–2 sentences),
address ("Sir"), and gendered Hindi/Hinglish grammar. Reusing one string means
switching models does not switch personality.

**Interviewer probe — "Isn't that fragile?"** Yes. Prompt-level persona is best-effort.
A structured post-check (sentence count, language detection) would make it testable.

### Q: How does vision work, and what does it cost?

`pyautogui.screenshot()` → PNG bytes in a `BytesIO` → `Part.from_bytes` → Gemini 1.5
Flash with the user's question. No temp file, so no screenshot lingers on disk.

Costs: the image leaves the machine; the call is pinned to Gemini even if another
backend is selected; full-screen capture can include sensitive content. The audit
recommends cropping to the active window and confirming before sending.

### Q: What happens if the API key is invalid or the network is down?

The worker catches the exception and emits a friendly string. The UI stays alive, the
text remains in chat, and TTS still runs on the error message. That is deliberate
graceful degradation — but it also means failures are easy to miss during development.
Structured error classes and logging are on the roadmap.

### Q: How would you cut latency?

1. **VAD + wake word** instead of fixed five-second windows (biggest win: ~5 s → ~1 s).
2. **Stream model tokens** and speak sentence-by-sentence instead of waiting for the
   full response.
3. **Stream TTS** so first audio starts before the full MP3 is written.
4. **Prewarm** the Ollama model and reuse HTTP connections.
5. **Cache** the boot greeting audio.

Measure each stage with timestamps before and after; do not guess.

---

## 5. UI and rendering

### Q: Why custom painting instead of widgets and stylesheets?

Nested frames fight you on rounded panels, glows, particles, and non-rectangular
layouts. A single `paintEvent` makes the visual layer a pure function of state:
particle positions, theme tuple, CPU/RAM, status string.

Only interactive controls are real widgets — chat, input, mic button, two combos.
Everything decorative is drawn.

**Cost:** no accessibility tree, no layout manager for the painted regions, hardcoded
coordinates. A production version would keep painting for ambience and use real,
focusable widgets for everything interactive.

### Q: How do the particles work?

Each of 100 particles has position, velocity, size, alpha, and a mode (`random` or
`circle`). Idle drifts at 0.5×; thinking multiplies drift by 1.5× and orbits at 4×,
with alpha rising from 120 to 220. `reset()` re-randomizes everything when a particle
leaves the screen, so the field never settles into a visible pattern.

The point is that "thinking" is legible without a spinner: the whole field changes
behavior.

### Q: 30 ms timer at 100 particles — is that expensive?

It is fine on a modern desktop: simple ellipse draws, no allocations per frame, no
layout. The paint path only reads state. The bigger cost is full-window repaints at
~33 FPS on a 4K screen; dirty-rectangle repainting would be the optimization if needed.

### Q: Why PySide6 rather than PyQt?

Licensing: PySide6 is LGPL, which is friendlier for a project that might be shared.
The APIs are close enough that the choice is mostly legal, not technical.

### Q: How do themes work?

A single RGB tuple per theme (`cyan`, `violet`, `emerald`) feeds particles, borders,
text, bars, and glows. Switching updates the tuple and calls `update()`; the paint path
recolors everything on the next frame. No stylesheet reload, no widget walk.

---

## 6. Security

### Q: What are the security problems in this project?

I can rank them:

1. **Critical:** live API keys were hardcoded. Rotation and `config.py` are mandatory
   before publishing.
2. **High:** always-on microphone with no consent or indicator; audio goes to Google.
3. **High:** full-screen capture sent to a cloud vision model.
4. **Medium:** unauthenticated file bridge — any local process can inject commands.
5. **Medium:** TTS MP3s persist in `%TEMP%`.
6. **Low–Medium:** unpinned dependencies.

The full table, evidence, and fixes are in [08 · Security Audit](08-SECURITY-AUDIT.md).

### Q: Is prompt injection a problem here?

Not for local execution, because the model's output is only displayed and spoken.
Local actions are chosen by keyword rules *before* the model is called, and there is no
tool-calling loop. So injected screen text can mislead the user verbally, but it cannot
click, browse, or delete anything.

**If I added tool calling,** that changes completely: I would need an allow-list, typed
arguments, per-action confirmation, URL validation, and an audit log.

### Q: How would you store secrets in a real product?

Not in a desktop client at all. A thin local client should talk to a backend that holds
the provider keys and enforces per-user quotas. If the app must call providers
directly, use OS-backed storage (Windows Credential Manager / DPAPI), short-lived
tokens where supported, and never ship a shared key in an installer.

### Q: What about the microphone privacy?

The honest answer: the prototype records continuously while the listener runs and
uploads five-second windows. That is a real privacy cost, documented rather than
hidden. The fix is a deliberate toggle with a visible indicator, then wake-word + VAD,
then local STT.

---

## 7. Testing and quality

### Q: There are no tests. How would you add them?

Start where the logic is pure:

1. **Extract `parse_command(text)`** from the router. It is string matching with no Qt
   or network dependencies.
2. **Table-driven tests** for each branch: open site, YouTube flow, todo, stop, exit,
   vision, fallthrough to LLM.
3. **Fake clients** for the three backends; assert the normalized return shape.
4. **`pytest-qt`** for signal delivery and queue ordering.
5. **Bridge tests** with a temp directory: write, read, consume, dedupe, partial write.

That would cover most regressions without a UI automation framework.

### Q: How do you manually verify a release?

The checklist in [05 · Setup §8](05-SETUP.md#8-verification-checklist): boot, telemetry,
text command, model switch, local model, voice, vision, todos, barge-in. It is manual
and I say so.

### Q: What would you refactor first?

`main.py` into four modules: `ui/` (window, painting), `core/` (router, workers),
`providers/` (Gemini, Groq, Ollama), `services/` (TTS, bridge, todos). Not because
files are inherently good, but because the router and providers are the parts I want
to unit test, and they are currently entangled with widgets.

---

## 8. Product and trade-offs

### Q: Who is this for?

Me, primarily. It is a personal tool and a learning vehicle. The portfolio value is the
engineering reasoning, not market fit. If it became a product, the first question would
be "why not just use an existing assistant?" — and the answer would have to be deeper
OS integration or a specific workflow, not "it looks cool."

### Q: What did you deliberately not build?

- No web version — the point is desktop integration.
- No multi-user accounts — different threat model.
- No plugin marketplace — a manifest and a folder is enough.
- No fine-tuning — prompting handles the persona.
- No installer yet — packaging is Phase 4, after hardening.

### Q: What's the most impressive part?

The failure containment, not the visuals. Optional dependencies degrade into spoken
errors; a missing video still boots; a corrupt todo file resets; a failed model call
leaves the text intact. That is the difference between a demo and something you can
hand to someone.

### Q: What's the weakest part?

The IPC bridge and the lack of request correlation. It works because one person uses
it sequentially. Under concurrent commands it can interleave or drop duplicates. I
would replace it with a socket and a message ID before adding any feature that depends
on ordering.

### Q: If you had two more weeks, what would you do?

Week one: config externalization, mic gating, temp cleanup, router tests, CI.
Week two: socket IPC, request IDs, streaming responses, and a first-run self-check
panel. No new features until those are done — the roadmap already says this.

---

## 9. Behavioral angles

Use these as STAR skeletons; fill in your own specifics.

| Prompt | Situation | Action | Result |
|---|---|---|---|
| "Tell me about a hard bug." | Intermittent Qt crashes when workers updated the chat | Replaced direct widget calls with a single signal object; audited every worker | Crashes stopped; the pattern became the standard for new features |
| "A time you simplified something." | Three SDKs were leaking into the router | Introduced one `query_active_ai` seam; kept it a function, not a hierarchy | Router became provider-agnostic; adding a model became a UI line |
| "A trade-off you made." | Full synthesis vs. streaming TTS | Chose queue + full synthesis for reliability; documented latency cost | Predictable playback and working barge-in; streaming moved to roadmap |
| "How do you handle scope?" | Feature ideas kept expanding | Wrote an explicit "not planned" list and a phased roadmap | Finished a demoable prototype instead of an unfinished platform |
| "A time you found a risk." | Preparing to publish | Audited keys, mic, capture, IPC, temp files; ranked by severity | Published findings and fixes instead of leaking credentials |

---

## 10. Questions to ask them

Pick two or three; they signal seniority.

- "How do you decide when a prototype is ready to harden versus when to throw it away?"
- "Where does this team draw the line between client-side and server-side secrets?"
- "What does your review culture do with 'known limitation' comments — keep, ticket, or block?"
- "How do you test UI-heavy desktop or client code today?"
- "What's the most expensive incident you've had from a leaked credential?"

---

## 11. Red flags to avoid in your own answers

| Don't | Do |
|---|---|
| Claim it is production-ready | Call it a prototype with a hardening plan |
| Hide the hardcoded keys | Lead with the audit and the rotation step |
| Say "it scales" without a plan | Describe the socket, request IDs, and per-user isolation |
| Pretend the file bridge is elegant | Name its atomicity and auth gaps |
| Overstate user numbers | "I use it daily; there are no other users" |
| Blame Qt/Windows for limitations | Explain the trade-off you chose and what you'd change |

---

**Previous:** [11 · Resume & Pitch](11-RESUME-AND-PITCH.md) · **Next:** [13 · Publishing Guide](13-PUBLISHING-GUIDE.md)
