# 13 · Publishing Guide

This pack is the **presentation layer** for J.I.V.I.A. — documentation, screenshots,
and a one-page showcase. It deliberately does **not** duplicate the runtime source,
because the original prototype contains live-looking API keys and machine-specific
paths. Publishing the folder as-is would present the story without the code; publishing
the source without the fixes below would leak credentials.

This guide covers both paths and the order that keeps you out of trouble.

> **The only non-negotiable rule:** rotate the two API keys before anything becomes
> public. A key that has been in a file, a screenshot, a zip, or a chat message is
> already burned.

---

## 1. Choose what you are publishing

There are three honest options. Pick one before creating the repository.

| Option | What goes public | Best for | Trade-off |
|---|---|---|---|
| **A · Full source + docs** | Sanitized `main.py`, `Listener.py`, launcher, docs, showcase | Strongest portfolio signal | You must apply the security fixes and test a clean clone |
| **B · Docs + demo only** | This pack, screenshots, video, showcase | Privacy, or a codebase you do not want to open-source | Reviewers cannot inspect the implementation |
| **C · Private source, public case study** | Docs and showcase; source stays private | Client work or a future product | Weakest proof of engineering; the audit has to carry the credibility |

**Recommendation:** Option A if you are comfortable open-sourcing it, B if you are not.
Do not publish a repository whose README says "clone and run" while the code is absent.
Either add the source or change the quick-start section to link a private demo.

The steps below assume Option A. Option B skips §3 and the source-related checks in §2.

---

## 2. Pre-flight: clean the room before inviting guests

Work through this table in order. Do not create the public repository until every
critical row is green.

| # | Check | Why it matters | Done |
|---|---|---|---|
| 1 | Rotate and revoke the Gemini key | The old key must stop working, not just disappear from a file | [ ] |
| 2 | Rotate and revoke the Groq key | Same | [ ] |
| 3 | Replace inline credentials with `.env` | Prevents the next commit from re-leaking them | [ ] |
| 4 | Confirm `.env` is ignored | `git check-ignore -v .env` must print a match | [ ] |
| 5 | Remove personal paths and usernames | `C:\Users\sunal\...` discloses identity and breaks clones | [ ] |
| 6 | Remove runtime artifacts | Bridge file, todo JSON, temp MP3s, logs | [ ] |
| 7 | Review screenshots and video | No keys, email, tabs, notifications, or private documents | [ ] |
| 8 | Confirm the license and author name | MIT is already present; update "Sunal" if needed | [ ] |
| 9 | Run the secret scan | Both working tree and full history | [ ] |
| 10 | Test a fresh clone in a clean environment | The first-clone experience is the real demo | [ ] |

### 2.1 Rotate the keys first

Open both consoles and revoke the existing credentials:

- Google AI Studio: <https://aistudio.google.com/apikey>
- Groq Console: <https://console.groq.com/keys>

Create replacements **after** the old ones are revoked. Check usage and billing for
unexpected activity. If the provider shows requests you did not make, treat it as an
incident and follow §10.

### 2.2 Remove the secrets from the working tree

The drop-in `config.py` and the two-line constructor change are in
[08 · Security Audit](08-SECURITY-AUDIT.md#fix-1-move-credentials-to-configuration).
After applying them, verify the tree:

```powershell
# Should print nothing. Exit code 1 means "no matches" and is good news.
git grep -n -E "AQ\.Ab8|gsk_[A-Za-z0-9]|api_key\s*=\s*[\"']" -- .

# Check for the old machine-specific paths.
git grep -n -E "C:\\\\Users\\\\|Desktop\\\\Jarvis|1920, 100, 1280, 720" -- .

# Confirm the environment file is ignored.
git check-ignore -v .env
```

If the first command prints a match, stop. Fix it before staging anything. If the
second prints a match, replace it with a `BASE_DIR`-relative path or an environment
override — see [05 · Setup §6](05-SETUP.md#6-provide-the-media-assets).

### 2.3 Remove local state and media

These files should never be in the pack or the repository:

```text
.env
.jivia_speech_bridge.txt
.jivia_todo_list.json
.jivia_memory_core.json
%TEMP%\jivia_speech_*.mp3
*.log
.venv\
venv312\
__pycache__\
.vscode\settings.json
```

The included `.gitignore` already covers them. Ignore rules only protect files that
were **never tracked**; if any of these were committed once, see §2.4.

### 2.4 Check the history, not just the file

A secret removed in a later commit is still in history.

```powershell
# Inspect every commit for the key prefixes.
git log -p --all -S "AQ.Ab8" -- .
git log -p --all -S "gsk_" -- .
```

For a new, never-pushed repository, the simplest clean start is:

```powershell
Remove-Item -Recurse -Force .git
git init -b main
git add .
git commit -m "docs: add J.I.V.I.A. portfolio pack"
```

For a repository that was already pushed, rotation is mandatory; history rewriting is
optional hygiene. `git filter-repo` or BFG can clean the objects, but forks, caches, and
search indexes may retain the old value. The only reliable fix is a revoked key.

### 2.5 Take publishable screenshots

Use the shot list in [assets/screenshots/README.md](../assets/screenshots/README.md).
Capture on a neutral desktop with:

- no API key visible in settings, terminals, or browser tabs;
- no personal file names, email, or notifications;
- the app in a deliberate state (dashboard, conversation, vision result);
- a 16:9 crop that matches the README table.

Prefer PNG for UI text and a short MP4/GIF for motion. Compress large files before
committing; a portfolio repo should clone in seconds.

---

## 3. Assemble the public source tree

Skip this section for Option B.

The source lives in `C:\Users\sunal\OneDrive\Desktop\Jarvis`; this pack lives in
`C:\Users\sunal\OneDrive\Desktop\JIVIA`. Do not publish the original folder directly —
it contains environments, caches, media, and editor state.

### 3.1 Stage a clean copy

Work on a copy so a failed cleanup never touches the only version:

```powershell
$source = "C:\Users\sunal\OneDrive\Desktop\Jarvis"
$stage  = "C:\Users\sunal\AppData\Local\Temp\jivia-stage"

robocopy $source $stage /E `
  /XD .venv venv312 __pycache__ .git .vscode .idea `
  /XF *.mp3 *.mp4 *.wav *.log Thumbs.db

# Review what actually arrived before copying it into the pack.
Get-ChildItem $stage -Recurse | Select-Object FullName
```

Apply the fixes from [08 · Security Audit](08-SECURITY-AUDIT.md) in the staged copy:
`config.py`, environment-based keys, relative asset paths, temp-MP3 cleanup, and the
microphone disclosure or gate.

### 3.2 Merge the source into the pack

```powershell
# Copy source files beside the docs. Existing documentation is preserved.
robocopy $stage "C:\Users\sunal\OneDrive\Desktop\JIVIA" /E `
  /XF README.md LICENSE CHANGELOG.md .gitignore .env.example requirements.txt `
      requirements-listener.txt
```

Then confirm the final tree has both halves:

```text
JIVIA\
├── main.py
├── Listener.py
├── run_jivia.vbs
├── config.py                 # after the security refactor
├── requirements.txt
├── requirements-listener.txt
├── .env.example
├── README.md
├── docs\
├── assets\
└── showcase\
```

If you prefer to keep the documentation and code in separate repositories, that is
fine too. In that case, make the README's quick start point to the code repository and
state clearly that this repository is the case study.

### 3.3 Run the first-clone test

Before publishing, copy the assembled folder to a fresh location (or a Windows Sandbox)
and follow [05 · Setup](05-SETUP.md) literally. You are testing for:

- no hardcoded key errors;
- no missing `icon.ico` or intro video crash;
- a working `pip install` from both requirement files;
- the dashboard reaching `AWAITING INPUT`;
- the listener starting without a traceback;
- a clean `git status` after a normal run.

If the setup guide and the code disagree, fix one of them. A reviewer will follow the
guide, not your memory.

---

## 4. Create the repository

### 4.1 Initialize and inspect

```powershell
cd C:\Users\sunal\OneDrive\Desktop\JIVIA
git init -b main
git add .
git status --short
git diff --cached --stat
```

Read the staged list. If you see `.env`, an environment folder, a screenshot with
private data, or a media file you did not intend to publish, unstage it now:

```powershell
git restore --staged <path>
```

### 4.2 Commit

```powershell
git commit -m "docs: add J.I.V.I.A. portfolio pack"
```

If the source is included, use a message that says so:

```text
feat: publish J.I.V.I.A. desktop assistant with portfolio docs
```

### 4.3 Create the remote

With the GitHub CLI:

```powershell
gh repo create jivia --public --source=. --remote=origin --push
```

Or create the repository in the browser, then:

```powershell
git remote add origin https://github.com/<user>/jivia.git
git push -u origin main
```

### 4.4 Set the repository surface

| Setting | Recommended value |
|---|---|
| **Description** | Voice-first holographic desktop AI assistant in Python/Qt6 — two-process audio pipeline, four LLM backends, TTS queue, screen vision. Docs + security audit included. |
| **Website** | Your GitHub Pages showcase URL (after §5) |
| **Topics** | `python` `qt6` `pyside6` `desktop-app` `ai-assistant` `voice-assistant` `llm` `gemini` `groq` `ollama` `edge-tts` `playwright` `pyautogui` `windows` |
| **Social preview** | A 1280×640 PNG made from `assets/banner.svg` with the project name and one-line pitch |
| **Issues** | On, with a short note that this is a personal prototype |
| **Discussions** | Optional; useful if you want questions separated from bug reports |
| **Security** | Enable secret scanning, push protection, and Dependabot alerts |

The description and topics are also in [11 · Resume & Pitch](11-RESUME-AND-PITCH.md),
so the language stays consistent across GitHub, LinkedIn, and your CV.

### 4.5 Enable push protection before the next commit

GitHub's secret scanning push protection blocks recognized credentials at push time.
Turn it on in **Settings → Code security and analysis**. It is not a substitute for
rotation, but it catches the next accidental paste.

---

## 5. Publish the showcase with GitHub Pages

`showcase/index.html` is a static, dependency-free page. It references
`../assets/banner.svg` and links into `../docs/`, so **the whole repository must be
available at the site root** for those relative paths to resolve.

### Recommended: deploy from the repository root

1. Push the repository to GitHub.
2. Open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select branch **main** and folder **/ (root)**.
5. Save, wait for the deployment, then open:

   ```text
   https://<user>.github.io/jivia/showcase/
   ```

The repository root itself may return a 404 because there is no root `index.html`.
That is expected. Share the `/showcase/` URL, or add a small root redirect:

```html
<!doctype html>
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=showcase/">
<title>J.I.V.I.A.</title>
<a href="showcase/">Open the J.I.V.I.A. showcase</a>
```

Do **not** configure Pages to publish only the `showcase` folder unless you also copy
`docs/` and `assets/` into it. Otherwise the documentation and banner links break.

### Alternative: GitHub Actions

If you prefer an explicit deployment, use the official Pages actions and upload the
repository root as the artifact, not just `showcase/`:

```yaml
name: Deploy showcase

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: .
      - id: deployment
        uses: actions/deploy-pages@v4
```

Then set **Settings → Pages → Source** to **GitHub Actions**. The showcase remains at
`/showcase/`; the root may still 404 without a redirect.

### Check the deployed page

- Open it in a private window, logged out.
- Click every documentation link and the banner.
- Test at 360 px, 768 px, and 1440 px widths.
- Confirm the page respects reduced motion and keyboard focus.
- Run Lighthouse; aim for 90+ in accessibility and best practices. A static page should
  not lose points to scripts it does not need.

---

## 6. Cut a release

A tag gives reviewers a stable snapshot and makes the changelog real.

```powershell
git tag -a v1.0.0 -m "J.I.V.I.A. v1.0.0 — portfolio pack"
git push origin main --tags
gh release create v1.0.0 --title "J.I.V.I.A. v1.0.0" --notes-from-tag
```

If you have a demo video, attach it to the release instead of committing a large MP4:

```powershell
gh release upload v1.0.0 .\assets\demo.mp4
```

Release notes should state what is included and what is deliberately not:

- documentation pack and showcase;
- security audit and known limitations;
- screenshot/demo status;
- no packaged installer, no tests yet, no support promise.

That honesty is more impressive than a feature list that overpromises.

---

## 7. Make the repository easy to trust

Small signals do a lot of work:

- **Pin the repository** on your GitHub profile.
- **Put the demo link at the top of the README**, not only at the bottom.
- **Add one real screenshot** above the fold. A wall of text loses the visual point.
- **Keep the security note visible.** It shows judgment, not weakness.
- **Add a short "Status" line:** `Personal prototype · Windows · not packaged`.
- **Add a demo video or GIF** under 15 seconds that shows boot → voice → response.
- **Link the case study from your portfolio site**, not just the repository.

If you add CI, keep it honest and small:

```yaml
name: checks
on: [push, pull_request]
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install ruff
      - run: ruff check .
```

Do not add a test badge until there are tests. A green badge for a linter is fine; a
fake "tests passing" badge is not.

---

## 8. Announce it without overselling

Use the launch copy in [11 · Resume & Pitch](11-RESUME-AND-PITCH.md), but keep these
rules:

1. **Lead with the constraint, not the sci-fi.** "A desktop assistant that never blocks
   its UI" is more credible than "JARVIS is here."
2. **Show one concrete engineering decision.** The two-process audio pipeline or the
   signal-based thread boundary is the hook.
3. **Say "prototype" once.** It sets expectations and pre-empts the obvious critique.
4. **Link the showcase and the source.** Do not make people hunt.
5. **Ask for one specific critique.** "What would you change about the IPC bridge?"
   gets better replies than "thoughts?"

Suggested channels:

| Channel | Angle |
|---|---|
| LinkedIn | The build story and the thread-safety lesson; link the case study |
| X / Twitter | One short clip + one architecture detail; no thread-of-threads |
| Reddit (`r/Python`, `r/QtFramework`) | Technical write-up; read each community's self-promotion rules first |
| Hacker News | Only if you have a genuinely unusual technical angle; expect scrutiny |
| Discord / Qt communities | Ask for feedback on the rendering or audio approach, not for stars |

Do not buy stars, engagement, or followers. Reviewers notice.

---

## 9. Maintain it like a portfolio piece

A portfolio repo that rots is worse than one that was never published.

### Monthly

- [ ] `pip list --outdated` and `pip check` in both environments.
- [ ] Review Dependabot alerts and secret-scanning alerts.
- [ ] Re-run the secret scan over the full history.
- [ ] Check that the showcase and demo links still work.
- [ ] Update the changelog if anything changed.

### Quarterly

- [ ] Fresh clone into a clean Windows Sandbox or VM; follow the setup guide.
- [ ] Re-capture screenshots if the UI changed.
- [ ] Review the roadmap and close items that no longer matter.
- [ ] Rotate keys that have been exposed to any shared environment.
- [ ] Check provider usage and billing for anomalies.

### Before every release

- [ ] `git status` is clean and no `.env` is tracked.
- [ ] `CHANGELOG.md` has an entry under the new version.
- [ ] The README's quick start still matches the code.
- [ ] The release notes are honest about limitations.
- [ ] The showcase reflects the current feature set.

---

## 10. If a key leaks

Assume the worst and act in this order.

1. **Revoke the key in the provider console.** Deleting the repository does not revoke
   anything.
2. **Create a replacement** and update your local `.env` only.
3. **Check usage and billing** for both providers. Look for unfamiliar models, volume,
   or regions.
4. **Remove the secret from the working tree and history.** For a new repo, re-init.
   For a public repo, use `git filter-repo` or BFG, then force-push.
5. **Treat old clones and caches as compromised.** Forks, CI logs, screenshots, and
   search indexes may retain the value; rotation is the only real containment.
6. **Turn on push protection and secret scanning** if they were off.
7. **Write a short postmortem for yourself:** how it got in, why the check missed it,
   and what now prevents the repeat.

Optional local scan with [gitleaks](https://github.com/gitleaks/gitleaks):

```powershell
gitleaks detect --source . --log-opts="--all" --redact
```

No scanner replaces rotation.

---

## 11. Final publishing checklist

Copy this into the release issue and tick it honestly.

- [ ] Both API keys revoked and replaced; old keys no longer work.
- [ ] No `api_key="..."` literals anywhere in the tree or history.
- [ ] `.env` exists only locally and is ignored.
- [ ] No personal paths, usernames, or private screenshots.
- [ ] No runtime artifacts, environments, or caches in the repository.
- [ ] Source, docs, and showcase are consistent about what is included.
- [ ] Quick start verified on a clean machine.
- [ ] Screenshots and demo captured with a neutral desktop.
- [ ] LICENSE and author name correct.
- [ ] Repository description, topics, and social preview set.
- [ ] Secret scanning and push protection enabled.
- [ ] GitHub Pages live at `/showcase/`; every link works logged out.
- [ ] Release tagged and notes published.
- [ ] Launch post links the demo and asks for one specific piece of feedback.
- [ ] A maintenance reminder exists for next month.

---

## The one-sentence version

**Publish the docs, not the secrets; rotate first, sanitize second, and make the first
clone boring.**

---

**Previous:** [12 · Interview Prep](12-INTERVIEW-PREP.md) · **Related:**
[05 · Setup](05-SETUP.md) · [08 · Security Audit](08-SECURITY-AUDIT.md) ·
[11 · Resume & Pitch](11-RESUME-AND-PITCH.md)
