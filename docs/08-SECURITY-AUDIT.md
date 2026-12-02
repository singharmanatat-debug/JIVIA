# 08 · Security Audit

This document treats J.I.V.I.A. the way a reviewer should: as a personal prototype
that touches microphones, screens, API keys, and OS automation, and therefore has a
real attack surface. Nothing here is theoretical hand-waving — every finding points
at a line in the original source, states the realistic impact, and gives a fix that
fits an 800-line project.

> **Scope.** The audit covers `main.py`, `Listener.py`, `run_jivia.vbs`, and the two
> virtual environments. It assumes a single-user Windows machine and a local
> attacker model (another process or user on the same box) plus the usual
> "publishing to GitHub" exposure. It does not assume a hardened corporate endpoint.

---

## 1. Summary

| ID | Finding | Severity | Realistic impact |
|---|---|---|---|
| S1 | Live-looking Gemini and Groq API keys hardcoded in `main.py` | **Critical** | Billing abuse, quota theft, key revocation once pushed to GitHub |
| S2 | Always-on microphone with no consent, indicator, or retention policy | **High** | Continuous ambient audio leaves the machine; workplace/privacy harm |
| S3 | Full-screen captures sent to a third-party vision model | **High** | Desktop contents (messages, tokens, documents) disclosed to Google |
| S4 | Unauthenticated file bridge accepts commands from any local process | **Medium** | Local command injection into browser and PyAutoGUI actions |
| S5 | No integrity check on the bridge or the model endpoint config | **Medium** | Silent tampering; a modified `OLLAMA_HOST` can exfiltrate prompts |
| S6 | Synthesized MP3s persist in `%TEMP%` with no cleanup | **Medium** | Private replies readable by other local users; disk growth |
| S7 | Unpinned dependencies and a floating `>=` floor | **Low–Medium** | Supply-chain drift; a compromised release is pulled automatically |
| S8 | Hardcoded absolute paths and 1920×1080 geometry | **Low** | Information disclosure (username), broken installs, not a security bug per se |
| S9 | Automation is user-triggered only; no model tool loop | *(Positive)* | Prompt injection cannot directly execute local actions |

Severity is judged by **likelihood × impact on a personal machine**, not by CVSS
theatre. S1 is critical because it is the one finding that turns a portfolio repo
into someone else's bill.

---

## 2. Threat model in one page

```mermaid
flowchart LR
    subgraph Trust["Trusted locally"]
        USER[User]
        APP[J.I.V.I.A. UI]
        LIS[Listener]
    end

    subgraph Untrusted["Outside the machine"]
        GEM[Google Gemini API]
        GST[Google Web Speech]
        GROQ[Groq API]
        EDGE[Edge-TTS service]
    end

    subgraph Local["Same machine, untrusted"]
        PROC[Any other process]
        FS[(Home directory files)]
        TMP[(%TEMP% MP3s)]
    end

    USER -->|voice / text| APP
    LIS -->|16 kHz audio| GST
    APP -->|prompts + screenshots| GEM
    APP -->|prompts| GROQ
    APP -->|text| EDGE
    PROC -->|write command| FS
    FS -->|poll every 1 s| APP
    APP -->|write MP3| TMP
    PROC -->|read| TMP
```

**Assets:** API credentials, microphone audio, screen contents, transcripts,
conversation text, todo list, and the ability to drive a browser and the cursor.

**Trust boundaries:**

1. **Cloud boundary** — prompts, audio, and screenshots leave the device. Whatever
   the provider logs is outside your control.
2. **Local process boundary** — the bridge file and temp directory are readable and
   writable by the same Windows user (and often by administrators).
3. **Repository boundary** — anything committed is effectively public forever.

The design has no authentication, no encryption at rest, and no per-command
confirmation. That is acceptable for a solo prototype and unacceptable for anything
multi-user. The fixes below close the gaps in order of risk.

---

## 3. Findings

### S1 · Hardcoded API credentials — Critical

**Evidence.** The Gemini and Groq clients are constructed with inline strings:

```python
# main.py, around lines 128–132
self.gemini_client = genai.Client(api_key="AQ.Ab8...")
self.cloud_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key="gsk_...",
)
```

**Why it matters.**

- A GitHub push exposes both keys to scrapers within minutes. Public-key scanning is
  automated and relentless.
- Even a private repo leaks through screenshots, screen shares, `git log -p`, forks,
  CI logs, and archived copies. Deleting the commit later does not un-leak it.
- The keys are bearer credentials: anyone who has them can spend your quota, hit
  rate limits, or get the account suspended.

**Fix.** See [Fix 1](#fix-1-move-credentials-to-configuration) below. Rotate first;
refactor second.

---

### S2 · Always-on microphone — High

**Evidence.** `Listener.py` opens the default input device and records fixed
five-second windows in a loop for the lifetime of the process:

```python
with sd.InputStream(samplerate=16000, channels=1, dtype="int16") as stream:
    frames.append(stream.read(int(16000 * 5))[0])
```

There is no push-to-talk gate, no visual recording indicator, and no local buffer
retention policy. Every window is sent to Google's Web Speech endpoint.

**Impact.** Ambient conversation, meetings, and background audio are captured
whenever the listener is running. On a shared or work machine this is a privacy and
possibly a policy violation, independent of whether transcription succeeds.

**Fix.** See [Fix 3](#fix-3-make-the-microphone-deliberate). At minimum: default the
mic to off, require an explicit toggle, show a persistent recording indicator, and
document the retention behavior. Better: wake-word + VAD, or a local STT engine.

---

### S3 · Screen contents sent to a third party — High

**Evidence.** The vision path grabs the entire desktop and posts the PNG bytes to
Gemini:

```python
screenshot = pyautogui.screenshot()
...
types.Part.from_bytes(data=buffered.getvalue(), mime_type="image/png")
```

**Impact.** Full-screen capture includes whatever is open: password managers, private
messages, customer data, tokens in terminals. The image is transient in memory (good)
but fully visible to the provider (not good), and the user gets no preview or
confirmation.

**Fix.** See [Fix 4](#fix-4-constrain-screen-vision). Crop to the active window,
require an explicit confirmation, and prefer a local vision model for sensitive
desktops.

---

### S4 · Unauthenticated local command bridge — Medium

**Evidence.** The UI trusts any content written to a predictable path:

```python
BRIDGE_FILE = os.path.join(os.path.expanduser("~"), ".jivia_speech_bridge.txt")
...
with open(BRIDGE_FILE, "r", encoding="utf-8") as f:
    command = f.read().strip()
```

**Impact.** Any process running as the same user can inject `open <url>`,
`automate web <anything>`, `follow my cursor`, or a long prompt that consumes API
quota. On a single-user machine the attacker already has code execution, so this is
escalation-of-convenience rather than a sandbox escape — but it is still an
unauthenticated control channel, and it becomes serious the moment the app is
packaged as a service or shared between users.

**Fix.** See [Fix 5](#fix-5-harden-the-bridge). A local socket or named pipe with an
ACL is the correct long-term answer. For the prototype, add an HMAC nonce and a
per-user ACL.

---

### S5 · Mutable endpoint configuration — Medium

**Evidence.** `OLLAMA_HOST` and the two cloud base URLs are plain strings, and the
local model path sends the same prompts that may contain private context.

**Impact.** A tampered environment (or a malicious `.env` in a cloned repo) can point
the "local" backend at a remote host, silently exfiltrating prompts. The app performs
no TLS or host validation for Ollama because the default is `http://localhost`.

**Fix.** Validate that `OLLAMA_HOST` resolves to loopback unless an explicit
`JIVIA_ALLOW_REMOTE_OLLAMA=1` flag is set, and never auto-load a `.env` from a
directory the user did not choose.

---

### S6 · Persistent TTS artifacts — Medium

**Evidence.** Every reply is written to a predictable temp path and never removed:

```python
filename = os.path.join(temp_dir, f"jivia_speech_{random.randint(10000, 99999)}.mp3")
```

**Impact.** Spoken replies — which may include task lists, search queries, or screen
descriptions — accumulate in `%TEMP%`. Other local users can often read that
directory, and the files survive reboots. A five-digit random suffix is not a
security control.

**Fix.** See [Fix 6](#fix-6-clean-up-speech-artifacts). Delete each file after
playback completes, and sweep stale `jivia_speech_*.mp3` files on startup.

---

### S7 · Dependency drift — Low to Medium

**Evidence.** `requirements.txt` uses open-ended floors (`google-genai>=1.0`,
`playwright>=1.45`, `PyAutoGUI>=0.9.54`).

**Impact.** A fresh install can pull a breaking or compromised release with no review.
For a demo repo this is mostly a reproducibility problem; for anything distributed it
is a supply-chain risk.

**Fix.** Pin exact versions in a lock file (`pip freeze` or `uv lock`), keep the
`>=` ranges only in a human-facing "known good" table, and review upgrades
deliberately.

---

### S8 · Machine-specific paths and geometry — Low

**Evidence.**

```python
VIDEO_PATH = r"C:\Users\Public\Videos\jivia_intro.mp4"
ICON_PATH = r"C:\Users\sunal\Desktop\Jarvis\icon.ico"
self.setGeometry(1920, 100, 1280, 720)
```

**Impact.** The icon path discloses a username, the app breaks on other machines, and
the window can land off-screen on a single-monitor setup. Not an exploit, but it is
the kind of detail that makes a portfolio repo fail its first clone test.

**Fix.** Already covered in [05 · Setup §6](../docs/05-SETUP.md#6-provide-the-media-assets):
resolve paths relative to `__file__`, allow environment overrides, and center the
window on the available screen.

---

### S9 · No model-driven tool execution — Positive

The model's output is only displayed and spoken. Local actions are selected by
keyword rules **before** the model is called, and the model cannot emit a command
that the router will execute. That design choice removes the most common
LLM-agent vulnerability class (indirect prompt injection leading to tool abuse).
If tool calling is added later, it must introduce an allow-list and a confirmation
step — see [10 · Roadmap](10-ROADMAP.md).

---

## 4. Fixes

Each fix is small enough to apply in one sitting. They are ordered by risk.

### Fix 1: Move credentials to configuration

Create `config.py` beside `main.py`:

```python
"""Central configuration. Reads .env, validates required values, never logs secrets."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(
            f"{name} is not set. Copy .env.example to .env and fill it in."
        )
    return value


GEMINI_API_KEY = _required("GEMINI_API_KEY")
GROQ_API_KEY = _required("GROQ_API_KEY")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
TTS_VOICE = os.environ.get("JIVIA_TTS_VOICE", "hi-IN-SwaraNeural")
DEFAULT_BACKEND = os.environ.get("JIVIA_DEFAULT_BACKEND", "gemini")
VIDEO_PATH = Path(
    os.environ.get("JIVIA_VIDEO_PATH", BASE_DIR / "assets" / "intro.mp4")
)
ICON_PATH = Path(os.environ.get("JIVIA_ICON_PATH", BASE_DIR / "assets" / "icon.ico"))
```

Replace the two constructors in `main.py`:

```python
from config import GEMINI_API_KEY, GROQ_API_KEY, OLLAMA_HOST

self.gemini_client = genai.Client(api_key=GEMINI_API_KEY)
self.cloud_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY,
)
```

Then:

1. `Copy-Item .env.example .env` and fill in the values.
2. Confirm `.env` is ignored: `git check-ignore -v .env`.
3. Search the whole tree for the old prefixes before committing:

   ```powershell
   git grep -n -E "AQ\.Ab8|gsk_" || Write-Host "clean"
   ```

4. **Rotate both keys in the provider consoles**, not just in the file. A key that
   has ever been in a repo, screenshot, or zip must be considered burned.

> **Rule of thumb:** the fix is not "the string is gone from `main.py`." The fix is
> "the old key no longer works."

### Fix 2: Purge secrets from git history (if already pushed)

If the key was ever committed, rotation is mandatory and history rewriting is
optional hygiene. For a solo repo, the simplest safe path is:

```powershell
# 1. Rotate keys first — assume the old ones are public.
# 2. If the repo is new and unpushed, delete .git and re-init.
Remove-Item -Recurse -Force .git
git init
git add .
git commit -m "Initial commit: J.I.V.I.A. portfolio pack"
```

If the repo is already public, rewriting history does not recall forks or caches.
Rotate, then use `git filter-repo` only if you need the history clean for a security
review, and force-push with the understanding that old clones still contain the key.

### Fix 3: Make the microphone deliberate

Minimum viable change in `Listener.py` and the UI:

```python
# Listener: wait for a start signal instead of recording forever
def wait_for_enable(bridge_path):
    while True:
        try:
            with open(bridge_path, encoding="utf-8") as f:
                if f.read().strip() == "__MIC_ON__":
                    return
        except FileNotFoundError:
            pass
        time.sleep(0.5)
```

In the UI, default `mic_enabled = False`, and make the toggle write a distinct
control token so the listener can pause. Draw a red recording dot in `paintEvent`
while capture is active. In the README, state plainly: *the mic is off until you turn
it on; audio is sent to Google for transcription.*

The stronger version is wake-word detection:

```python
# Pseudocode — a small local model or Porcupine/openWakeWord
if wake_word.detected():
    audio = record_until_silence(max_seconds=8)   # VAD, not a fixed window
    text = transcribe(audio)
```

That removes both the always-on upload and the five-second latency floor.

### Fix 4: Constrain screen vision

```python
# Capture only the foreground window, not the whole desktop.
import pygetwindow as gw

win = gw.getActiveWindow()
box = (win.left, win.top, win.width, win.height)
screenshot = pyautogui.screenshot(region=box)
```

Before sending, show a small confirmation dialog or require an explicit phrase
(`see my screen` already is one — keep it, but display a "sending to Gemini" badge).
For sensitive work, prefer a local vision model or skip vision entirely. Document
that the image is transmitted to Google and not retained locally.

### Fix 5: Harden the bridge

The prototype's file bridge is fine for one user; make the trust boundary explicit:

```python
import hashlib
import hmac
import os

BRIDGE = os.path.join(os.path.expanduser("~"), ".jivia_speech_bridge.txt")
SECRET = os.environ["JIVIA_BRIDGE_SECRET"].encode()

def write_command(text: str) -> None:
    mac = hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()
    with open(BRIDGE, "w", encoding="utf-8") as f:
        f.write(f"{mac}\n{text}")

def read_command() -> str | None:
    with open(BRIDGE, encoding="utf-8") as f:
        mac, _, text = f.read().partition("\n")
    expected = hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        return None
    return text.strip() or None
```

Also restrict the file ACL to the current user:

```powershell
icacls "$HOME\.jivia_speech_bridge.txt" /inheritance:r /grant:r "$env:USERNAME:(R,W)"
```

The correct long-term replacement is a local socket (`127.0.0.1`) or a Windows named
pipe with a security descriptor. That removes polling latency and gives you
connection-level identity.

### Fix 6: Clean up speech artifacts

```python
def play_next_in_queue(self):
    ...
    self.speech_player.mediaStatusChanged.connect(self._cleanup_after_play)

def _cleanup_after_play(self, status):
    if status == QMediaPlayer.MediaStatus.EndOfMedia:
        path = self.speech_player.source().toLocalFile()
        if path and os.path.basename(path).startswith("jivia_speech_"):
            try:
                os.remove(path)
            except OSError:
                pass
```

On startup, sweep leftovers:

```python
for name in os.listdir(tempfile.gettempdir()):
    if name.startswith("jivia_speech_") and name.endswith(".mp3"):
        try:
            os.remove(os.path.join(tempfile.gettempdir(), name))
        except OSError:
            pass
```

### Fix 7: Dependency hygiene

```powershell
# Pin what actually works on your machine
pip freeze > requirements.lock.txt

# Review before upgrading
pip install --upgrade <package>
pip check
```

Keep `requirements.txt` as the readable intent and `requirements.lock.txt` as the
reproducible set. Commit both.

---

## 5. Privacy note for users

If you run this project, understand four things before enabling the microphone:

1. **Audio leaves the device.** The listener sends five-second windows to Google's
   Web Speech endpoint for transcription.
2. **Screens leave the device** when you invoke vision. The full desktop is captured
   and sent to Gemini.
3. **Prompts leave the device** for every cloud backend (Gemini, Groq). Only the
   Ollama backend keeps inference local.
4. **Replies are cached on disk** in `%TEMP%` until the cleanup fix is applied.

The app is a personal tool, not a privacy product. The documentation says so on
purpose.

---

## 6. Pre-publish checklist

- [ ] Both API keys rotated; old keys revoked in Google AI Studio and Groq Console
- [ ] `config.py` in place; no `api_key="..."` literals anywhere
- [ ] `.env` present locally, listed in `.gitignore`, never staged
- [ ] `git grep -n -E "AQ\.Ab8|gsk_|api_key\s*=\s*[\"']"` returns nothing
- [ ] Git history checked (or repo re-initialized) if keys were ever committed
- [ ] Mic defaults to off, or the always-on behavior is disclosed prominently
- [ ] Vision path documented as third-party transmission
- [ ] Temp MP3 cleanup implemented or documented as a known issue
- [ ] Screenshots taken with no keys, tokens, or personal data visible
- [ ] `requirements.lock.txt` committed
- [ ] LICENSE and a short security/contact note present

---

## 7. What a reviewer should take from this

The interesting part of this audit is not the list of mistakes — prototypes have
mistakes. It is that the system's **architecture limits blast radius**:

- Model output cannot execute local actions (S9), which removes the worst
  LLM-agent failure mode.
- Vision is in-memory only, so screenshots do not linger (S3 is about transmission,
  not storage).
- Automation is optional and degrades gracefully, so a missing dependency cannot
  silently widen the attack surface.
- The bridge is a single, inspectable seam — easy to secure once you decide to.

The fixes are deliberately proportional: a `config.py`, a mic gate, a crop, an HMAC,
and a cleanup hook. None require a rewrite. That is what "secure enough for the
threat model, honest about the rest" looks like in practice.

---

**Next:** [09 · Case Study](09-CASE-STUDY.md) · **Related:** [05 · Setup](05-SETUP.md#5-configure-credentials) ·
[13 · Publishing Guide](13-PUBLISHING-GUIDE.md)
