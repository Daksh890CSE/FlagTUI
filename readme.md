# FlagSmith Local DevTools & FlagTUI — Self-Hosted Flagsmith Developer Suite

> **Toggle Wars: The Flagsmith Experimentation Hackathon**  
> **Track 03:** Build on Open Source Flagsmith

A complete, zero-context-switch developer toolkit for **self-hosted Flagsmith** (`http://localhost:8000`). Instead of forcing engineers to squish their browser into a split-screen or click through multiple dashboard menus every time they test a flag, this suite brings Flagsmith's control plane directly on top of their active browser tab (**Chrome Extension**) and inside their terminal (**FlagTUI**).

---

## Why This Exists (Beyond a Split-Screen Browser Tab)
Keeping the Flagsmith dashboard open in a second browser tab still slows down local development:
* **No Environment Drift Visibility:** You cannot see at a glance if a flag in `Development` differs from `Production`.
* **No Multi-Flag QA Snapshots:** Testing complex feature combinations requires manually toggling switches one by one.
* **Layout Squishing & Manual Reloads:** Split-screening breaks responsive web layouts, and toggling a flag in Flagsmith doesn't reload your app tab.

### What This Suite Solves
1. **Chrome Extension (`chrome-extension/` — Manifest V3):**
   * **Floating Overlay:** Sits directly over your full-width web app (`localhost:3000`).
   * **Live `⚠ DRIFT` Detection:** Automatically compares `Development` vs. `Production` and flags mismatches.
   * **1-Click QA Scenarios & Kill-Switch:** Batch-toggle **All ON**, trigger an instant **Kill Switch (All OFF)**, or **Save QA / Load QA** snapshots of multi-flag states + Remote Config values.
   * **Auto-Reload Tab:** Optionally reloads your active app tab automatically on every flag change.
2. **Terminal Dashboard (`flagtui.py` — Python Textual):**
   * Keyboard-driven TUI (`Space` to toggle, `E` to edit Remote Config, `Tab` to switch environments) for terminal-first workflows.
3. **One-Command Self-Hosted Stack (`docker-compose.yml` + `demo_app.py`):**
   * Spins up local Flagsmith + PostgreSQL and includes a live target web app (`localhost:3000`) for immediate testing.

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
3. Click the **FlagSmith Local DevTools** icon, paste your Organisation Admin API Key, and click **Connect to Local Flagsmith**.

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
├── chrome-extension/        # Manifest V3 Chrome Extension (manifest.json, popup.html, popup.js)
├── docker-compose.yml       # Self-hosted Flagsmith + PostgreSQL stack
├── flagtui.py               # Python Textual terminal control center
├── demo_app.py              # Live target web app polling local Flagsmith
├── requirements.txt         # Python dependencies
└── .env.example             # Safe environment variable template
```