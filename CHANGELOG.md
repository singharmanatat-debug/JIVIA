# Changelog

All notable changes to J.I.V.I.A. are recorded here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-02

### Added
- Portfolio documentation pack: overview, architecture, features, setup, usage,
  engineering highlights, security audit, case study, roadmap, resume copy,
  interview prep, and publishing guide.
- Interactive single-page showcase (`showcase/index.html`).
- Holographic SVG banner and screenshot capture guide.
- Dependency manifests for both runtime environments.
- Environment template (`.env.example`) and publishing-safe `.gitignore`.
- MIT license.

### Documented
- Dual-process voice architecture using a file-based IPC bridge.
- Four-backend LLM abstraction (Gemini, Groq 20B, Groq 120B, Ollama).
- Queue-based Edge-TTS playback pipeline.
- Custom `QPainter` particle and telemetry rendering.
- Command router for window control, browser automation, screen vision, and todos.
- Security findings: inline credentials, continuous audio capture, cloud screen
  transmission, plaintext local bridge, and fixed asset paths.

## [0.1.0] — 2025

### Initial prototype
- Frameless PySide6 holographic dashboard with boot video.
- Gemini, Groq, and Ollama model switching.
- Voice input via `Listener.py` and spoken responses via Edge-TTS.
- Screen vision, Playwright automation, PyAutoGUI window control.
- JSON-backed to-do list and three UI themes.
