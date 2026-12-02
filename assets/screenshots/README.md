# Screenshot Guide

Drop your captures in this folder, then reference them from the root README and
the showcase page. Keep images at **1920×1080** or **1600×900**, PNG, under ~1 MB.

## Shot list

| File | When to capture | Notes |
|---|---|---|
| `01-boot.png` | During the intro video | Shows the cinematic boot sequence |
| `02-dashboard.png` | Idle, after transition | Full interface: particles, telemetry, chat, controls |
| `03-thinking.png` | While a response is generating | Status reads `THINKING...`, particles orbit faster |
| `04-vision.png` | After "see my screen" | Assistant describing the desktop |
| `05-theme-violet.png` | Violet theme selected | Proves theming works |
| `06-model-menu.png` | Model dropdown open | Shows the four backends |
| `07-tasks.png` | After adding a few tasks | Persistent to-do list |

## Capture tips

- Use `Win + Shift + S` or the Snipping Tool in full-screen mode.
- Hide personal files, notifications, and any visible API keys before capturing.
- The assistant is frameless; capture the whole screen, not the window.
- Compress large PNGs with `pngquant` or [Squoosh](https://squoosh.app/) if needed.
- Record a short demo with `Win + G` (Xbox Game Bar) and link it from the README.

## Suggested README block

```markdown
| Boot sequence | Holographic dashboard |
|---|---|
| ![Boot](assets/screenshots/01-boot.png) | ![Dashboard](assets/screenshots/02-dashboard.png) |
```
