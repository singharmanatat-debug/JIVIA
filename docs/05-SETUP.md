# 05 · Setup

This guide reconstructs a working J.I.V.I.A. install from a clean Windows machine.
It assumes the repository contains the two Python files, the VBS launcher, and the
documentation pack — but **not** your API keys.

> If you are publishing this project, read
> [13 · Publishing Guide](13-PUBLISHING-GUIDE.md) first. Do not commit real keys.

---

## 1. Prerequisites

| Requirement | Notes |
|---|---|
| Windows 10 or 11 | The launcher, `ctypes` call, PyAutoGUI, and paths are Windows-specific |
| Python 3.12 | Required for the listener environment |
| Python 3.12+ (3.14 used originally) | For the UI/AI environment; 3.12 is the safest single choice |
| A microphone | Only needed for voice input |
| Internet | Gemini, Groq, Edge-TTS, and Google STT are cloud calls |
| ~2 GB free disk | Qt, Chromium (Playwright), and the Ollama model |

Verify the interpreters:

```powershell
py -0p          # list installed Python versions
py -3.12 --version
```

If `py` is unavailable, install Python from python.org and enable the launcher.

---

## 2. Get the code

```powershell
cd $HOME\Desktop
git clone <your-repo-url> JIVIA
cd JIVIA
```

If you are working from the original folder, copy these files into a clean
directory instead — never publish the folder that still contains real keys:

```
main.py
Listener.py
run_jivia.vbs
requirements.txt
requirements-listener.txt
.env.example
.gitignore
```

---

## 3. Create the two environments

The original build used **Python 3.14 for the app** and **3.12 for the listener**.
Use whatever combination installs cleanly on your machine; the only hard rule is
that the listener environment must have working `sounddevice` wheels.

### 3a. UI / AI environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

You can also skip activation and call the interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3b. Listener environment

```powershell
py -3.12 -m venv venv312
.\venv312\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-listener.txt
```

### 3c. Browser binary for Playwright

Playwright needs its own Chromium build:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
```

Skipping this does not crash the app; `automate web` simply reports failure.

---

## 4. Install the local model (optional)

The Ollama backend expects `qwen2.5:3b`:

```powershell
# 1. Install Ollama from https://ollama.com/download
# 2. Pull the model
ollama pull qwen2.5:3b
# 3. Confirm the service is up
ollama list
```

If Ollama is not installed, leave the default backend on Gemini; selecting the
Qwen entry without a running server returns a connection error spoken to the user.

---

## 5. Configure credentials

### 5a. The intended way (after applying the security refactor)

```powershell
Copy-Item .env.example .env
notepad .env
```

Fill in:

```env
GEMINI_API_KEY=your_google_ai_studio_key
GROQ_API_KEY=your_groq_key
OLLAMA_HOST=http://localhost:11434
JIVIA_VIDEO_PATH=C:\Users\Public\Videos\jivia_intro.mp4
JIVIA_ICON_PATH=assets\icon.ico
JIVIA_TTS_VOICE=hi-IN-SwaraNeural
JIVIA_DEFAULT_BACKEND=gemini
```

Where to get keys:

| Key | Console |
|---|---|
| Gemini | <https://aistudio.google.com/apikey> |
| Groq | <https://console.groq.com/keys> |

`.env` is already listed in `.gitignore`. Confirm with:

```powershell
git check-ignore -v .env
```

### 5b. The original prototype way

The checked-in prototype constructs its clients with inline strings:

```python
self.gemini_client = genai.Client(api_key="...")
self.cloud_client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key="...")
```

If your copy still does this, **replace the strings before running anything you
intend to publish**, and rotate the exposed keys. The drop-in `config.py` and the
two-line import change are in
[08 · Security Audit](08-SECURITY-AUDIT.md#fix-1-move-credentials-to-configuration).

---

## 6. Provide the media assets

The window reads two machine-specific paths:

| Asset | Original path | Purpose |
|---|---|---|
| Boot video | `C:\Users\Public\Videos\jivia_intro.mp4` | Intro animation before the dashboard |
| Icon | `C:\Users\sunal\Desktop\Jarvis\icon.ico` | Taskbar / window icon |

Place any short MP4 (5–15 s loops well) at the configured video path. If the file
is missing, `QMediaPlayer` reports an error but the 4-second timer still transitions
to the dashboard, so the app remains usable.

To make the project portable, change the two constants near the top of `main.py`
to resolve relative to the script:

```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_PATH = os.environ.get("JIVIA_VIDEO_PATH", os.path.join(BASE_DIR, "assets", "intro.mp4"))
ICON_PATH = os.environ.get("JIVIA_ICON_PATH", os.path.join(BASE_DIR, "assets", "icon.ico"))
```

…then pass `VIDEO_PATH` to `JiviaWindow(...)` and use `QIcon(ICON_PATH)`.

---

## 7. First run

### Option A — silent launcher

```powershell
cscript run_jivia.vbs
```

The VBS starts both interpreters with hidden consoles. Check Task Manager for two
`python.exe` processes (one from `.venv`, one from `venv312`).

### Option B — two terminals (recommended while debugging)

```powershell
# Terminal 1 — voice
.\venv312\Scripts\python.exe Listener.py

# Terminal 2 — UI
.\.venv\Scripts\python.exe main.py
```

### Expected sequence

1. Intro video plays full-screen for about 4 seconds.
2. A greeting is synthesized: “All systems online. Welcome back, Sir.”
3. The dashboard appears with `AWAITING INPUT...`, particles, and telemetry.
4. Speaking or typing a command adds it to the chat log.

---

## 8. Verification checklist

| Check | How | Expected |
|---|---|---|
| UI boots | Run `main.py` | Frameless dark window, particles move |
| Telemetry | Watch the CPU/RAM panel | Values update every second |
| Text command | Type `open github` | Browser opens GitHub, reply is spoken |
| Model switch | Pick a Groq model, ask a question | Answer arrives, no restart needed |
| Local model | Pick Qwen with Ollama running | Answer arrives without internet |
| Voice | Toggle mic on, say “open google” | Transcript appears within ~6 s |
| Vision | Say “see my screen” | Spoken description of the desktop |
| Todos | `add task test`, then `show tasks` | Task persists after restart |
| Barge-in | Say `stop` during a long reply | Speech stops immediately |

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ModuleNotFoundError: PySide6` | Wrong interpreter | Run `.\.venv\Scripts\python.exe main.py` |
| `No module named sounddevice` | Listener env not active | Use `venv312\Scripts\python.exe` |
| `OSError: [WinError 10049]` / audio error | No input device or exclusive use | Check Windows sound settings; close other recorders |
| `playwright` not found | Browser binary missing | `python -m playwright install chromium` |
| Vision says “problem aa gayi” | PyAutoGUI missing or Gemini key invalid | `pip install PyAutoGUI`; verify key |
| No speech, text still appears | Edge-TTS offline or voice name changed | Test internet; change `hi-IN-SwaraNeural` |
| Ollama connection refused | Service not running | Start Ollama; `ollama list` |
| Voice transcribed twice | Bridge dedupe missed a duplicate | Check `last_command` logic; clear the bridge file |
| Nothing happens on mic | Listener crashed or mic disabled | Run the listener in a visible terminal to see errors |
| Window appears on the wrong monitor | Hardcoded secondary-monitor geometry | Edit the `setGeometry(1920, 100, ...)` branch |
| Black window / no dashboard | Video never emits a frame and timer was altered | Ensure the 4 s `transition_to_dashboard` timer is intact |

### Resetting local state

```powershell
Remove-Item "$HOME\.jivia_speech_bridge.txt" -ErrorAction SilentlyContinue
Remove-Item "$HOME\.jivia_todo_list.json" -ErrorAction SilentlyContinue
Remove-Item "$env:TEMP\jivia_speech_*.mp3" -ErrorAction SilentlyContinue
```

---

## 10. Uninstall

```powershell
deactivate
Remove-Item -Recurse -Force .venv, venv312
Remove-Item .env
```

Remove the Ollama model with `ollama rm qwen2.5:3b` if you no longer need it.

---

## 11. Repository layout

```
JIVIA/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── requirements.txt
├── requirements-listener.txt
├── .env.example
├── .gitignore
├── assets/
│   ├── banner.svg
│   └── screenshots/
├── docs/
│   ├── 01-PROJECT-OVERVIEW.md
│   ├── ...
│   └── 13-PUBLISHING-GUIDE.md
└── showcase/
    └── index.html
```

The runnable source (`main.py`, `Listener.py`, `run_jivia.vbs`) lives alongside
these files in the working repository; it is intentionally omitted from this
documentation pack so the pack can be published without shipping code that still
contains credentials.
