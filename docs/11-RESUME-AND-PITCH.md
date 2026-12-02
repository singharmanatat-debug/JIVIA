# 11 · Resume & Pitch

Ready-to-use language for a CV, LinkedIn, a portfolio site, and the first two minutes
of a conversation. Everything here is grounded in what the project actually does — no
invented users, metrics, or titles.

> **Before you paste:** replace `<repo-url>` and `<demo-url>` once they exist. If you
> have not completed the fixes in [08 · Security Audit](08-SECURITY-AUDIT.md), describe
> the project as a prototype and keep the security work framed as an audit with a
> remediation plan, not as completed hardening.

---

## 1. Resume entry

### Full version (projects section)

**J.I.V.I.A. — Holographic Desktop AI Assistant** · Solo project · Python, Qt6
<`<repo-url>`>

- Built a voice-first Windows assistant as two coordinated Python processes: a Qt6
  dashboard with a custom-painted 100-particle interface and a separate 16 kHz audio
  listener, connected by a file-based IPC bridge.
- Designed a thread-safe worker layer around Qt signals and a queue-based Edge-TTS
  pipeline, enabling barge-in and ordered speech without blocking the UI.
- Unified Gemini, Groq (OpenAI-compatible), and local Ollama inference behind a single
  `query_active_ai` seam with four selectable models and per-backend persona prompts.
- Added screen-vision analysis, Playwright browser automation, PyAutoGUI window/cursor
  control, and a JSON-persisted task list, all with graceful degradation when optional
  dependencies are absent.
- Audited the prototype's security posture (credential handling, microphone privacy,
  unauthenticated IPC, screen capture) and published severity-ranked findings with
  drop-in fixes.

### Compact version (two lines)

- **J.I.V.I.A.** — Solo Python/Qt6 desktop AI assistant: custom-rendered holographic UI,
  two-process voice pipeline, four LLM backends, TTS queue with barge-in, screen vision,
  and browser/desktop automation. `<repo-url>`
- Documented architecture, security audit, and roadmap; refactored hardcoded
  credentials into environment-based configuration.

### One-line version (CV "selected projects" row)

> **J.I.V.I.A.** — Voice-first holographic desktop assistant in Python/Qt6 with a
> two-process audio pipeline, four interchangeable LLM backends, and custom UI
> rendering.

---

## 2. Role-specific bullets

Pick the set that matches the job. Do not use all of them at once.

### Software engineering (general)

- Architected a two-process desktop application to isolate fragile audio capture from
  the UI, using a minimal file-based IPC contract and a 1-second consumer loop.
- Eliminated cross-thread UI corruption by routing all worker results through a single
  Qt signal object; no widget is touched outside the GUI thread.
- Implemented a queue-based media pipeline whose state transitions are driven by player
  callbacks rather than timers or duration guesses.
- Made optional subsystems (browser automation, desktop control, local inference)
  degrade into spoken, in-character errors instead of crashes.

### Backend / integration

- Normalized three SDKs with incompatible request/response shapes behind one function,
  keeping provider-specific logic out of the command router.
- Designed a provider-agnostic model selector using `(model_id, backend)` metadata, so
  adding a model requires no routing changes.
- Added retry-aware error surfaces that distinguish authentication, rate-limit, and
  connectivity failures (roadmap item with a documented design).

### Frontend / UI engineering

- Built a frameless, themeable dashboard with a custom `QPainter` render loop at
  ~33 FPS, including particles, telemetry bars, and animated state transitions.
- Separated decorative rendering (pure function of state) from interactive widgets to
  keep the paint path predictable and avoid layout thrash.
- Implemented a boot sequence that transitions on a timer independent of media
  playback, so a missing codec degrades to a usable dashboard rather than a dead app.

### AI / ML engineering

- Integrated hosted and local LLMs (Gemini 1.5 Flash, GPT-OSS 20B/120B via Groq,
  Qwen 2.5 3B via Ollama) behind one interface with runtime switching.
- Engineered a persona prompt that enforces response length, address style, and
  gendered Hindi/Hinglish grammar consistently across providers.
- Implemented an in-memory vision pipeline that captures the desktop, encodes PNG
  bytes, and queries a multimodal model without writing screenshots to disk.
- Documented the trust boundary for model I/O: prompts, audio, and screenshots leave
  the device on cloud backends; only Ollama keeps inference local.

### Security-minded engineering

- Performed a threat-model-driven audit of a local AI assistant covering credential
  storage, microphone capture, screen transmission, IPC trust, and artifact retention.
- Produced severity-ranked findings with concrete, minimal-diff remediations
  (`config.py` + `python-dotenv`, mic gating, HMAC bridge, capture cropping, temp-file
  cleanup).
- Verified that model output cannot execute local actions, limiting indirect prompt
  injection to misleading speech rather than tool abuse.

---

## 3. LinkedIn

### Headline option

> Software engineer · Python, Qt, and applied AI — I build desktop tools that feel native

### Post (project launch)

> I built a desktop AI assistant that doesn't live in a browser tab.
>
> **J.I.V.I.A.** is a voice-first assistant for Windows: a frameless holographic
> dashboard, a separate audio process, four switchable LLM backends, neural speech,
> screen vision, and browser/desktop automation. About 870 lines of Python and Qt.
>
> The parts I'm proudest of aren't the features:
>
> → All AI and TTS work runs off the Qt thread and returns through signals, so the UI
> never freezes and widgets are never touched from a worker.
> → Speech is queued, not interrupted, with a real barge-in path.
> → Audio capture is its own process, because audio stacks are the most fragile part
> of a Windows Python app.
> → The app still works when Playwright, PyAutoGUI, or Ollama are missing — it explains
> what's unavailable, in character.
>
> I also audited it. The first version had API keys inline, an always-on microphone,
> and full-screen capture sent to a cloud model. Instead of hiding that, I published
> the findings and the fixes: credential externalization, mic gating, capture cropping,
> IPC hardening.
>
> A prototype is a set of trade-offs, not a list of features. Happy to talk about the
> ones I'd make differently next time.
>
> Code and docs: `<repo-url>`
>
> #Python #Qt #AI #SoftwareEngineering #Portfolio

### Shorter variant

> A holographic desktop assistant in ~870 lines of Python/Qt: two processes, four LLM
> backends, queued neural speech, screen vision, and automation — plus an honest
> security audit of the prototype. Docs and demo: `<repo-url>`

### GitHub repository description (160 chars max)

> Voice-first holographic desktop AI assistant in Python/Qt6 — two-process audio
> pipeline, four LLM backends, TTS queue, screen vision. Docs + security audit included.

### GitHub topics

`python` `qt6` `pyside6` `desktop-app` `ai-assistant` `voice-assistant` `llm`
`gemini` `groq` `ollama` `edge-tts` `playwright` `pyautogui` `windows`

---

## 4. The 30-second pitch

> "J.I.V.I.A. is a voice-first desktop assistant I built in Python and Qt. It listens,
> answers through a neural voice, and renders itself as a frameless holographic
> dashboard with live telemetry. Under the hood it's two processes — a Qt UI and a
> separate audio listener — with four switchable LLM backends, a queued TTS pipeline,
> screen vision, and browser automation. The interesting engineering is thread safety
> and failure containment: nothing blocks the UI, and missing dependencies degrade into
> spoken errors instead of crashes. I also audited it and documented the security
> trade-offs, because the first version had keys inline and an always-on mic."

**Delivery notes:** pause after "two processes." The listener split is the detail that
makes people ask a follow-up. Do not lead with "it's like Jarvis" — lead with what you
built.

---

## 5. The 2-minute pitch

> **The problem.** Desktop assistants mostly live in browser tabs. I wanted something
> that felt native: always there, voice-first, and visually distinct.
>
> **What it is.** J.I.V.I.A. is a Windows desktop app in Python and Qt. It has a
> frameless holographic interface — custom-painted particles, CPU/RAM telemetry, three
> themes, an animated boot sequence. You talk to it or type, and it answers out loud
> with a neural voice.
>
> **Architecture.** There are two processes. The listener owns the microphone: 16 kHz
> capture, five-second windows, Google speech recognition, and it writes the transcript
> to a bridge file. The UI polls that file once a second and routes the command. I split
> them because audio stacks on Windows fail in ways that should never freeze the
> dashboard.
>
> **Concurrency.** Model calls, TTS, Playwright, and screenshots all block, so they run
> on worker threads. The only path back to the UI is one signal object with two signals
> — `response_ready` and `audio_ready`. Qt queues them onto the GUI thread, so widgets
> are never touched from a worker. That's correctness by construction, not discipline.
>
> **Speech.** Replies are synthesized with Edge-TTS into an MP3 and appended to a queue.
> Playback advances on the player's state callback, not a timer, so a two-second reply
> and a forty-second reply use the same code. Saying "stop" clears the queue before
> stopping the player — that ordering matters, or the next track starts immediately.
>
> **Models.** One function, `query_active_ai`, normalizes Gemini, Groq's
> OpenAI-compatible API, and local Ollama. The dropdown stores model ID and backend
> together, so adding a model is a UI line and adding a backend is one branch.
>
> **Extras.** Screen vision captures the desktop in memory and asks Gemini what's
> visible. Playwright opens search sessions; PyAutoGUI moves the window and follows the
> cursor; a JSON file keeps the to-do list across restarts.
>
> **Honesty.** It's a prototype. There are no tests, no packaging, and the first version
> had hardcoded keys and an always-on microphone. I wrote a security audit with severity
> and fixes rather than pretending otherwise. The roadmap is config externalization,
> router tests, a socket instead of the file bridge, and wake-word detection.
>
> **What I'd want you to take away:** I can take an ambiguous idea, make the trade-offs
> explicit, ship something that works end to end, and explain exactly where it would
> break.

---

## 6. Demo script (5 minutes)

Rehearse this once with a timer. The goal is a smooth arc, not every feature.

| Time | Beat | Say | Do |
|---|---|---|---|
| 0:00 | Hook | "Most assistants live in a browser tab. This one is part of the desktop." | Show the boot video → dashboard |
| 0:30 | Voice | "It listens through a separate process, so audio can't freeze the UI." | Toggle mic, say "open github" |
| 1:15 | Brain switch | "Four backends behind one function." | Switch Gemini → Groq, ask a question |
| 1:50 | Speech queue | "Replies are queued, and I can interrupt." | Trigger two answers, say "stop" mid-speech |
| 2:30 | Vision | "It can look at the screen — in memory, no file on disk." | "see my screen" with a neutral desktop |
| 3:10 | Automation | "Browser and desktop control are optional and degrade gracefully." | "automate web python decorators" or "follow my cursor" |
| 3:50 | Persistence | "Small state survives restarts." | "add task update portfolio", "show tasks" |
| 4:10 | Engineering | "The hard part was thread safety and failure containment." | Show `WorkerSignals` and the fallback branch |
| 4:40 | Honesty | "It's a prototype; here's the audit and what I'd fix first." | Open the security doc, point at the findings table |

**Demo hygiene**

- Use a clean desktop: no keys, tokens, personal messages, or customer data.
- Pre-warm the models; a cold Ollama load looks like a bug.
- Have a text fallback ready if the mic or network misbehaves.
- Disable notifications before recording.
- Record at 1080p; the UI was designed for it.

---

## 7. Portfolio site blurb

### Card

> **J.I.V.I.A.**
> A holographic, voice-first desktop assistant built with Python and Qt6. Two processes,
> four LLM backends, queued neural speech, screen vision, and desktop automation — plus
> an honest security audit and a roadmap.
> `Python` `Qt6` `AI` `Systems`

### Case-study intro

> I wanted an assistant that felt native to Windows instead of trapped in a browser tab.
> J.I.V.I.A. became a compact systems project: a custom-painted Qt dashboard, an isolated
> audio process, a provider-agnostic LLM layer, and a speech pipeline that can be
> interrupted. It also became a lesson in documenting trade-offs — including the security
> ones I would fix before letting anyone else run it.

---

## 8. Things not to say

| Avoid | Why | Say instead |
|---|---|---|
| "It's basically Jarvis from Iron Man." | Invites a comparison you cannot win | "A voice-first desktop assistant with a holographic UI." |
| "It's production-ready." | It has no tests, packaging, or hardened secrets | "It's a working prototype with a documented path to production." |
| "Users love it." | There are no users | "I use it daily on my own machine." |
| "It uses AI to do everything." | Vague and inflated | Name the four models and what each is for. |
| "The UI is accessible." | Custom-painted canvas, no a11y tree | "The painted layer is decorative; accessibility is a known gap." |
| "I built a framework." | It is one file by design | "I kept it to one file so every seam stays inspectable." |

---

## 9. Keyword bank

Use these where they are true, not as filler:

`Python` · `PySide6` · `Qt6` · `QPainter` · `signals/slots` · `threading` ·
`producer-consumer` · `IPC` · `file bridge` · `sounddevice` · `SpeechRecognition` ·
`Edge-TTS` · `QMediaPlayer` · `Gemini API` · `Groq` · `OpenAI-compatible API` ·
`Ollama` · `prompt engineering` · `multimodal` · `screen capture` · `Playwright` ·
`PyAutoGUI` · `psutil` · `JSON persistence` · `graceful degradation` ·
`threat modeling` · `secret management` · `python-dotenv` · `technical writing`

---

**Previous:** [10 · Roadmap](10-ROADMAP.md) · **Next:** [12 · Interview Prep](12-INTERVIEW-PREP.md)
