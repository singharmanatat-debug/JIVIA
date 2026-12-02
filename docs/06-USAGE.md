# 06 · Usage

J.I.V.I.A. accepts **voice and text through the same router**, so every command in
this document works either way. Voice adds about 5–6 seconds of latency because of
the fixed recording window and the Google transcription round-trip; text is
immediate.

---

## Startup

| Moment | What happens |
|---|---|
| 0 s | Intro video plays; status is `INITIALIZING...` |
| 1 s | Greeting is synthesized in the background |
| 4 s | Dashboard appears; status becomes `AWAITING INPUT...` |
| 5–8 s | Greeting audio plays through the queue |

The mic is **on by default**. Use the mic button to mute it; queued voice commands
are dropped while muted, but text commands still work.

---

## Interface map

| Region | Control | Behavior |
|---|---|---|
| Top right | Theme selector | Cyber Cyan · Neon Violet · Emerald Matrix |
| Top right | Model selector | Gemini 1.5 Flash · GPT-OSS 20B · GPT-OSS 120B · Qwen 2.5 3B |
| Right panel | Chat log | Scrolls to the newest message automatically |
| Bottom left | Command input | Type and press `Enter` |
| Bottom center | Mic toggle | Enable/disable voice capture |

Theme changes are instant and recolor the particles, panels, text, borders, input
glow, and telemetry bars. The video frame is unaffected.

---

## Status states

| Status | Meaning |
|---|---|
| `INITIALIZING...` | Boot video is playing |
| `AWAITING INPUT...` | Idle and ready |
| `THINKING...` | A model call or vision analysis is in flight; particles orbit at 4× speed |

There is no separate “speaking” state. Audio playback is visible only through the
chat log and the sound itself.

---

## Command reference

### 1. Conversation

Anything that does not match a local rule is sent to the selected model with the
J.I.V.I.A. persona: concise (1–2 sentences), addresses you as “Sir”, female
Hindi/Hinglish grammar, no emojis.

| Say / type | Result |
|---|---|
| `what is a neural network` | Model answer, spoken and shown |
| `explain quantum entanglement simply` | Model answer, possibly followed by a Wikipedia offer |
| `write a haiku about the moon` | Model answer |

**Follow-up behavior is stateless.** Conversation history is collected in memory
but never sent to the model, so pronouns like “it” have no referent. Restate the
subject for reliable answers.

### 2. Interrupting speech

| Say / type | Result |
|---|---|
| `stop` | Clears the queue and stops playback |
| `ruk jao` | Same |
| `chup` | Same |
| `bas` | Same |
| `halt`, `quiet` | Same |

The assistant replies “Ruk gayi hu, Sir.” and resets to `AWAITING INPUT...`.
Already-synthesized MP3s remain in the temp folder but are not played.

### 3. Exit

| Say / type | Result |
|---|---|
| `exit` | Speaks a sign-off, closes after 3 seconds |
| `shutdown` | Same |

Both processes must be stopped separately when launched by VBS; `exit` closes the
UI window, and the listener keeps running until its console is closed or the VBS
host process is terminated.

### 4. Web shortcuts

| Say / type | Opens |
|---|---|
| `open youtube` | YouTube (asks what to search first) |
| `open google` | Google |
| `open github` | GitHub |
| `open chatgpt` | ChatGPT |
| `open stackoverflow` | Stack Overflow |
| `open gmail` | Gmail |
| `open whatsapp` | WhatsApp Web |
| `open physics wallah` / `open pw` | `pw.live` |
| `open example.com` | Any bare domain with a dot |
| `open <phrase>` | Google search for the phrase |
| `search for <phrase>` | Google search for the phrase |

### 5. YouTube

| Say / type | Result |
|---|---|
| `open youtube` | Sets “awaiting search topic”, asks what to search |
| `youtube lofi beats` | Opens YouTube results for `lofi beats` |
| `search on youtube for python decorators` | Same, with the keyword stripped |
| `search for quantum computing` | Google search (not YouTube) |

When PyAutoGUI is installed, the YouTube path also waits 4 seconds, presses `Tab`
seven times, and presses `Enter` to open the first result. This is a best-effort
keyboard heuristic and depends on YouTube's layout and focus order.

### 6. Scripted browser automation

| Say / type | Result |
|---|---|
| `automate web best python courses` | Headful Chromium opens Google, searches, waits 7 s, closes |
| `browse for mechanical keyboards` | Same |

Requires `playwright` and the Chromium binary. The browser is visible by design —
the automation is a demonstration, not a stealth scraper.

### 7. Screen vision

| Say / type | Result |
|---|---|
| `see my screen` | Captures the desktop, sends it to Gemini, speaks a description |
| `see the screen` | Same |
| `look at my screen` | Same |
| `what's on my screen` | Same |
| `what do you see` | Same |
| `screen dekh` / `screen dikhai` | Same |

The screenshot is encoded to PNG in memory and never written to disk. It **is**
uploaded to Google Gemini. Hide sensitive windows first.

### 8. Desktop and window control

| Say / type | Result |
|---|---|
| `click` | Left-click at the current cursor position |
| `minimize` / `corner` / `chota` / `hide` | Minimizes the window |
| `maximize` / `full screen` / `bada` | Full-screen mode |
| `top left` | Normal window, 960×540 at `(0, 0)` |
| `other screen` / `second screen` / `dusri screen` | Normal window at `(1920, 100)`, 1280×720 |
| `follow my cursor` / `follow me` | Moves the window 20 px down-right of the cursor |

`click` matches **any** sentence containing the word — “click on the second link”
will click wherever the pointer currently is, not the link. Treat it as a literal
mouse action.

### 9. Persistent to-dos

| Say / type | Result |
|---|---|
| `add task finish portfolio` | Appends “finish portfolio” |
| `todo buy milk` | Appends “buy milk” |
| `to-do call the dentist` | Appends “call the dentist” |
| `show tasks` | Reads the list aloud and in chat |
| `my tasks` | Same |

Stored at `~/.jivia_todo_list.json`. There is no delete or complete command yet;
edit the JSON directly or delete the file to reset.

### 10. Wikipedia follow-up

After a model reply, if the answer mentions physics, quantum mechanics,
relativity, psychology, history, neurons, thermodynamics, or cognition, the
assistant appends:

> “Kya ise Wikipedia par khol du, Sir?”

| Reply | Result |
|---|---|
| `yes`, `haan`, `sure`, `yup`, `open it`, `khol do` | Opens the English Wikipedia article for the detected topic |
| anything else | Cancels the offer |

The topic is derived from keywords in the answer, so the article may be broader
than the question.

---

## Model selection

| Entry | Backend | Characteristics |
|---|---|---|
| Gemini 1.5 Flash | Google GenAI | Fast, strong general answers, required for vision |
| GPT-OSS 20B (Groq) | Groq / OpenAI-compatible | Very low latency, concise |
| GPT-OSS 120B (Groq) | Groq / OpenAI-compatible | Higher quality, still fast |
| Qwen 2.5 3B (Ollama) | Local Ollama | Private and offline, slower on CPU |

Switching models does **not** reset the chat log or the persona. Vision always uses
Gemini regardless of the selected chat model.

---

## Themes

| Theme | Accent | Mood |
|---|---|---|
| Cyber Cyan | `#56eaff` | Default holographic look |
| Neon Violet | `#b45cff` | High-contrast synthwave |
| Emerald Matrix | `#39ff88` | Terminal green |

The selection updates stylesheets and the `theme_rgb` tuple used by the painter, so
particles and bars recolor together.

---

## Voice pipeline timing

| Stage | Typical time |
|---|---|
| Record fixed window | 5.0 s |
| Upload + Google STT | 0.5–2 s |
| Bridge poll interval | up to 1.0 s |
| Model response | 0.4 s (Groq) to several seconds (local) |
| Edge-TTS synthesis | 0.5–1.5 s |
| **Perceived total** | **~7–10 s** |

Text commands skip the first three stages.

---

## Practical tips

- **Speak in short commands.** The recorder captures a fixed five-second window;
  long sentences get truncated at the start or end.
- **Wait for the status to return to `AWAITING INPUT...`** before issuing the next
  voice command, or the previous transcript may still be queued.
- **Mute before watching a video.** The listener does not use voice-activity
  detection and will transcribe nearby speech and media audio.
- **Use text for precision.** Domain names, punctuation, and mixed-case queries
  survive text input intact.
- **Keep a local model installed** if you want a fallback when cloud keys expire.
- **Say `stop` early.** There is no request cancellation; stopping only silences
  output, not the in-flight model call.

---

## Message and error catalog

| Spoken message | Trigger |
|---|---|
| “Ruk gayi hu, Sir.” | Stop command |
| “Connection me thodi problem hai, Sir…” | Model call raised |
| “Screen check karne me thodi problem aa gayi, Sir.” | Vision failure |
| “PyAutoGUI required hai screen vision ke liye, Sir.” | Vision without PyAutoGUI |
| “PyAutoGUI module installed nahi hai, Sir.” | Click/follow without PyAutoGUI |
| “Kya search karu YouTube pe, Sir?” | YouTube opened without a query |
| “Aapki task list bilkul clean hai, Sir.” | Empty to-do list |
| “Logging off. Apna dhyan rakhna, Sir.” | Exit |

These strings are the fastest way to identify which branch handled a command.
