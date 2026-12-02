# 10 · Roadmap

The prototype is feature-complete enough to demonstrate the idea. Everything below is
about turning it from "impressive demo" into "software other people can safely run."
Items are grouped by intent, not by date, because a solo project's calendar is a
fiction.

**Effort:** `S` ≈ an evening · `M` ≈ a weekend · `L` ≈ a week or more.
**Impact:** how much it improves trust, usability, or the portfolio story.

---

## Guiding principles

1. **Security and reproducibility before features.** A key leak or a broken clone
   undoes more goodwill than any new command earns.
2. **Fix the seams, not the symptoms.** The bridge, the worker layer, and the router
   are where future features will hurt if they stay as-is.
3. **Every phase must stay demoable.** No long branch that leaves `main` broken.
4. **Measure before optimizing.** Latency and reliability claims should come from
   instrumentation, not vibes.

---

## Phase 1 — Harden (Now)

The goal of this phase is simple: **a stranger can clone, configure, and run the app
without leaking credentials or being surprised by the microphone.**

| # | Item | Effort | Impact | Notes |
|---|---|---|---|---|
| 1.1 | `config.py` + `.env` loading | S | Critical | Fix 1 in [08 · Security Audit](08-SECURITY-AUDIT.md#fix-1-move-credentials-to-configuration) |
| 1.2 | Rotate and revoke both keys | S | Critical | Do this before anything is pushed |
| 1.3 | Purge keys from git history or re-init the repo | S | High | Rotation is mandatory; history rewrite is hygiene |
| 1.4 | Relative asset paths (`BASE_DIR`) | S | High | Removes username disclosure and fixes clones |
| 1.5 | Mic defaults to off + recording indicator | M | High | Fix 3 in the audit |
| 1.6 | Delete temp MP3s after playback; sweep at startup | S | Medium | Fix 6 |
| 1.7 | Pin dependencies (`requirements.lock.txt`) | S | Medium | Commit both intent and lock |
| 1.8 | Window centers on the available screen | S | Medium | Fixes the 1920×1080 assumption |
| 1.9 | `README` privacy disclosure | S | High | Audio, screenshots, prompts leave the device |

**Definition of done:** fresh Windows VM, clone, copy `.env.example`, add keys, run —
no edits to source, no secrets in the tree, mic off by default.

---

## Phase 2 — Reliability (Next)

Now make it behave like software rather than a demo.

| # | Item | Effort | Impact | Notes |
|---|---|---|---|---|
| 2.1 | Unit tests for the command router | M | High | Pure string logic; highest test ROI |
| 2.2 | Request IDs + cancellation in the worker layer | M | High | Fixes interleaved replies; enables "stop generating" |
| 2.3 | Replace the file bridge with a local socket | M | High | `127.0.0.1` or a named pipe; removes polling and unauthenticated writes |
| 2.4 | Structured logging (rotating file, no secrets) | S | Medium | Debuggability without leaking prompts by default |
| 2.5 | Startup self-check | S | Medium | Report missing mic, Chromium, Ollama, keys in one panel |
| 2.6 | Graceful shutdown for both processes | S | Medium | `exit` should stop the listener too |
| 2.7 | Crash-safe todo writes (temp file + atomic replace) | S | Low–Medium | Current write can truncate on power loss |
| 2.8 | Retry/backoff for cloud calls | S | Medium | Distinguish rate limit, auth failure, and offline |
| 2.9 | CI: lint + tests on push | S | Medium | GitHub Actions, Python 3.12 |

**Definition of done:** `pytest` covers the router; CI is green; killing the listener
does not affect the UI; restarting the UI does not duplicate commands.

---

## Phase 3 — Experience (Next+)

The features that make it feel less like a prototype without changing its soul.

| # | Item | Effort | Impact | Notes |
|---|---|---|---|---|
| 3.1 | Wake word + VAD | M | High | Replaces fixed 5-second windows; removes always-on upload |
| 3.2 | Streaming model responses | M | High | Show tokens as they arrive; speak sentence-by-sentence |
| 3.3 | Streaming TTS | M | Medium | Cuts time-to-first-audio; needs a chunked player pipeline |
| 3.4 | Conversation memory wired into prompts | S | High | `conversation_history` already exists but is unused |
| 3.5 | Settings panel | M | Medium | Voice, hotkey, default model, mic behavior, theme |
| 3.6 | Global hotkey / tray icon | S | Medium | Usable without alt-tabbing to the window |
| 3.7 | Multi-monitor aware geometry | S | Medium | Persist last position per screen |
| 3.8 | Keyboard-first command palette | M | Medium | Faster than typing full sentences |
| 3.9 | Better error surface | S | Medium | Distinguish "no internet" from "bad key" from "model down" |

**Definition of done:** a user can enable the mic, say a wake word, interrupt a reply,
and ask a follow-up ("what about the second one?") without restating the subject.

---

## Phase 4 — Platform (Later)

Only worth doing if the project is going to be used beyond the author's machine.

| # | Item | Effort | Impact | Notes |
|---|---|---|---|---|
| 4.1 | Packaging (PyInstaller or MSIX) | L | High | Biggest adoption blocker |
| 4.2 | Signed installer + auto-update | L | Medium | Trust and maintenance |
| 4.3 | Tool calling with an allow-list | L | High | Powerful, but must require confirmation per action |
| 4.4 | Local STT (whisper.cpp / faster-whisper) | M | High | Removes the Google audio dependency |
| 4.5 | Local vision model | M | Medium | Removes the screenshot dependency |
| 4.6 | Plugin/skill manifest | L | Medium | Extensibility without editing `main.py` |
| 4.7 | Cross-platform shell (macOS/Linux) | L | Low–Medium | Audio and automation layers differ substantially |
| 4.8 | Telemetry (opt-in, local-first) | M | Low | Only if there are real users |

**Definition of done:** a non-developer installs a signed build, grants microphone
permission explicitly, and can uninstall cleanly.

---

## 4.1 The tool-calling design (if it happens)

Tool calling is the highest-risk feature on this list, so it gets its own note. The
current architecture is safe by omission: the model cannot execute anything.

If that changes, the minimum bar is:

1. **Allow-list, not dispatch.** A fixed set of actions (`open_url`, `search_web`,
   `add_todo`, `get_time`) with typed arguments.
2. **Confirmation for side effects.** Anything that opens a browser, moves the cursor,
   or spends money asks first — out loud, with a visible prompt.
3. **No free-form URLs from model output.** Validate scheme and host; block
   `file:`, `javascript:`, and unicode-confusable domains.
4. **Separate trust levels.** Read-only actions may auto-run; write actions may not.
5. **Audit log.** Every executed action is written locally with the prompt that
   triggered it.

Without those five, tool calling turns a safe demo into a prompt-injection target.

---

## Explicitly not planned

Saying no is part of the roadmap.

- **A web version.** The entire value is desktop integration; a browser tab is the
  thing this project was built to avoid.
- **Multi-user accounts or cloud sync.** That is a different product with a different
  threat model.
- **A general plugin marketplace.** A manifest plus a folder of scripts is enough for
  a personal tool.
- **Fine-tuning a model.** The persona works through prompting; training would add
  cost and complexity for marginal gain.
- **Voice cloning.** Interesting technically, ethically fraught, and unnecessary for
  the demo.

---

## Milestones

| Milestone | Exit criteria | Roughly |
|---|---|---|
| **M1 — Publishable** | Phase 1 complete; audit checklist green; showcase live | 1–2 weekends |
| **M2 — Trustworthy** | Tests, CI, socket IPC, no interleaved replies | +2–3 weekends |
| **M3 — Pleasant** | Wake word, streaming, memory, settings | +1–2 months of spare time |
| **M4 — Installable** | Signed build, first-run wizard, clean uninstall | +1–2 months |

No dates. A personal project that ships in bursts should not pretend to have a Gantt
chart.

---

## How progress will be measured

Only metrics that can be collected locally and honestly:

| Metric | Why | Target |
|---|---|---|
| Cold start to interactive | Perceived speed | < 4 s (currently ~4 s) |
| Wake word → transcript | Voice usability | < 1.5 s with VAD (currently ~5–6 s) |
| Transcript → first audio | Conversational feel | < 2 s with streaming (currently full synthesis) |
| Router test coverage | Refactor safety | > 80% of branches |
| Fresh-clone success rate | Onboarding | 100% on a clean Windows VM |
| Secret scan findings | Trust | 0 |

Latency should be logged as timestamps, not stopwatch guesses.

---

## Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| API pricing or model deprecation | Medium | Backend abstraction already isolates it; keep Ollama path working |
| Google STT endpoint changes | Medium | Abstract transcription; local STT on the roadmap |
| Scope creep into a "real product" | High | The "not planned" list is a contract with yourself |
| Security debt resurfacing in new features | Medium | Add the pre-publish checklist to CI and PR template |
| Windows-only APIs blocking portability | High | Accept it; document it; do not fake cross-platform support |

---

## The one-sentence version

**Harden the secrets and the microphone, test the router, replace the file bridge,
then earn the right to add features.**

---

**Previous:** [09 · Case Study](09-CASE-STUDY.md) · **Next:** [11 · Resume & Pitch](11-RESUME-AND-PITCH.md)
