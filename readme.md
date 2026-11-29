# FlagSmith Local DevTools & FlagTUI — Self-Hosted Flagsmith Developer Suite

> **Toggle Wars: The Flagsmith Experimentation Hackathon**  
> **Track 03:** Build on Open Source Flagsmith

A developer toolkit for **self-hosted Flagsmith** (`http://localhost:8000`) combining a **Chrome toolbar popup extension** and a **Python Terminal UI (`FlagTUI`)** so engineers can inspect environment drift, resolve mismatches, and batch-apply QA scenarios without navigating away from their active browser tab or terminal.

---

## What It Solves (Beyond a Split-Screen Browser Tab)
1. **Environment Drift Detection & One-Click Resolution (`⚠ DRIFT` → `Sync → Production`):** Automatically compares `Development` against `Production` and lets you sync a flag's state and Remote Config across environments with a confirmation prompt.
2. **Multi-Flag QA Snapshots & Guarded Kill-Switch:** Batch-toggle **All ON**, trigger an **All OFF Kill Switch** (with confirmation prompts on non-development environments), or **Save QA / Load QA** multi-flag snapshots in one click.
3. **Zero Tab-Switching & Optional Auto-Reload:** Opens directly as a toolbar popup over your active web app (`localhost:3000`) and optionally reloads the active tab whenever a flag changes.
4. **Terminal-Native Control (`flagtui.py`):** Keyboard-driven `Textual` TUI (`Space` to toggle, `E` to edit Remote Config, `Tab` to switch environments) for terminal-first workflows.

### Scope & Architecture Note
Both the Chrome extension and `FlagTUI` interact with Flagsmith's **Management API** (`/api/v1/environments/{env_key}/featurestates/`). Because they modify environment-level feature states on the Flagsmith server rather than local client overrides, toggling a flag updates that environment for any client connected to your self-hosted instance—making it ideal for local Docker development and shared staging environments (with built-in confirmation dialogs protecting non-development environments).

---

## Quick Start (Run in 3 Minutes)

### 1. Start Self-Hosted Flagsmith via Docker
```bash
docker compose up -d
```
Open **`http://localhost:8000`**, create your local admin account, and create:
1. A Project (`FlagTUI Demo`) with three flags in **Development**:
   * `dark_mode` (Boolean, `ON`)
   * `discount_banner` (String `"FLAT 20% OFF"`, `ON`)
   * `ai_assistant` (Boolean, `OFF`)
2. An **Organisation Admin API Key** (**Organisation Settings → API Keys**).
3. Your **Development Client-Side Environment Key** (**Development → SDK Keys**).

### 2. Load the Chrome Extension
1. Open **`chrome://extensions`** in Chrome and enable **Developer mode**.
2. Click **Load unpacked** and select the `chrome-extension/` folder.
3. Click the **FlagSmith Local DevTools** toolbar icon, paste your Organisation Admin API Key, and click **Connect to Local Flagsmith**.

### 3. Run the Live Target App (and Optional Terminal TUI)
```bash
python -m venv .venv
.venv\Scripts\activate      # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env        # Paste your API Token and Dev Environment Key

# Terminal 1: Live Target Web App (http://localhost:3000)
python demo_app.py

# Terminal 2 (Optional): Keyboard-Driven Terminal Dashboard
python flagtui.py
```

---

## Project Structure
```text
├── chrome-extension/        # Manifest V3 Chrome toolbar popup (manifest.json, popup.html, popup.js)
├── docker-compose.yml       # Pinned self-hosted Flagsmith (v2.163.0) + PostgreSQL stack
├── flagtui.py               # Python Textual terminal control center
├── demo_app.py              # Live target web app polling local Flagsmith
├── requirements.txt         # Python dependencies
└── .env.example             # Safe environment variable template
```