import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
from dotenv import load_dotenv

load_dotenv()

ENV_KEY = os.getenv("FLAGSMITH_ENV_KEY", "")
FLAGSMITH_URL = os.getenv("FLAGSMITH_URL", "http://localhost:8000/api/v1")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>FlagTUI Live Demo App</title>
  <style>
    :root {
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --border: #e2e8f0;
      --accent: #7c3aed;
    }
    body.dark {
      --bg: #0b0f19;
      --card: #151c2c;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --border: #263147;
      --accent: #a855f7;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
    body {
      background: var(--bg);
      color: var(--text);
      transition: background 0.25s ease, color 0.25s ease;
      min-height: 100vh;
    }
    #banner {
      background: linear-gradient(90deg, #7c3aed, #ec4899);
      color: white;
      text-align: center;
      padding: 12px 16px;
      font-weight: 700;
      letter-spacing: 0.4px;
      display: none;
    }
    .container {
      max-width: 760px;
      margin: 40px auto;
      padding: 0 20px;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
    }
    .pill {
      font-size: 12px;
      padding: 6px 12px;
      border-radius: 999px;
      background: var(--card);
      border: 1px solid var(--border);
      color: var(--muted);
    }
    .dot {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #22c55e;
      margin-right: 6px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 24px;
      margin-bottom: 20px;
      transition: background 0.25s ease, border-color 0.25s ease;
    }
    h1 { font-size: 24px; }
    h2 { font-size: 18px; margin-bottom: 8px; }
    p { color: var(--muted); line-height: 1.5; }
    .status-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 16px;
    }
    .flag-box {
      padding: 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg);
    }
    .flag-name { font-family: monospace; font-size: 13px; font-weight: 700; }
    .flag-state { margin-top: 6px; font-size: 13px; font-weight: 600; }
    .on { color: #22c55e; }
    .off { color: #ef4444; }
    #ai-card {
      border: 2px solid var(--accent);
      display: none;
    }
    .badge {
      display: inline-block;
      background: var(--accent);
      color: white;
      font-size: 11px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      margin-bottom: 8px;
    }
  </style>
</head>
<body>
  <div id="banner"></div>

  <div class="container">
    <div class="header">
      <h1>FlagTUI Live Target App</h1>
      <div class="pill"><span class="dot"></span>Polling Local Flagsmith (1s)</div>
    </div>

    <div class="card">
      <h2>Real-Time Feature Flag State</h2>
      <p>Toggle flags or edit Remote Config values inside <strong>FlagTUI</strong> in your terminal and watch this page react immediately without refreshing.</p>

      <div class="status-grid">
        <div class="flag-box">
          <div class="flag-name">dark_mode</div>
          <div id="state-dark" class="flag-state">Loading...</div>
        </div>
        <div class="flag-box">
          <div class="flag-name">discount_banner</div>
          <div id="state-banner" class="flag-state">Loading...</div>
        </div>
        <div class="flag-box">
          <div class="flag-name">ai_assistant</div>
          <div id="state-ai" class="flag-state">Loading...</div>
        </div>
      </div>
    </div>

    <div id="ai-card" class="card">
      <span class="badge">NEW FEATURE UNLOCKED</span>
      <h2>AI Shopping & Code Assistant</h2>
      <p>This module is controlled by the <code>ai_assistant</code> feature flag on your self-hosted Flagsmith server. Flip it OFF in FlagTUI to trigger an instant kill-switch rollback.</p>
    </div>
  </div>

  <script>
    const ENV_KEY = "__ENV_KEY__";
    const API_URL = "__FLAGSMITH_URL__/flags/";

    async function pollFlags() {
      try {
        const res = await fetch(API_URL, {
          headers: { "X-Environment-Key": ENV_KEY }
        });
        const flags = await res.json();

        const map = {};
        for (const item of flags) {
          map[item.feature.name] = {
            enabled: item.enabled,
            value: item.feature_state_value
          };
        }

        // 1. Dark Mode
        const dark = map["dark_mode"] || { enabled: false };
        document.body.classList.toggle("dark", dark.enabled);
        const darkEl = document.getElementById("state-dark");
        darkEl.textContent = dark.enabled ? "● ON (Dark Theme)" : "○ OFF (Light Theme)";
        darkEl.className = "flag-state " + (dark.enabled ? "on" : "off");

        // 2. Discount Banner + Remote Config
        const banner = map["discount_banner"] || { enabled: false, value: null };
        const bannerEl = document.getElementById("banner");
        const bannerStateEl = document.getElementById("state-banner");
        if (banner.enabled) {
          bannerEl.style.display = "block";
          bannerEl.textContent = banner.value || "SPECIAL OFFER ACTIVE";
          bannerStateEl.textContent = "● ON (" + (banner.value || "default") + ")";
          bannerStateEl.className = "flag-state on";
        } else {
          bannerEl.style.display = "none";
          bannerStateEl.textContent = "○ OFF (Hidden)";
          bannerStateEl.className = "flag-state off";
        }

        // 3. AI Assistant
        const ai = map["ai_assistant"] || { enabled: false };
        document.getElementById("ai-card").style.display = ai.enabled ? "block" : "none";
        const aiEl = document.getElementById("state-ai");
        aiEl.textContent = ai.enabled ? "● ON (Visible)" : "○ OFF (Killed)";
        aiEl.className = "flag-state " + (ai.enabled ? "on" : "off");

      } catch (err) {
        console.error("Flagsmith poll failed:", err);
      }
    }

    pollFlags();
    setInterval(pollFlags, 1000);
  </script>
</body>
</html>
"""


class DemoHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            content = (
                HTML_TEMPLATE.replace("__ENV_KEY__", ENV_KEY)
                .replace("__FLAGSMITH_URL__", FLAGSMITH_URL)
                .encode("utf-8")
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass  # Keep terminal output clean


if __name__ == "__main__":
    if not ENV_KEY:
        raise RuntimeError("FLAGSMITH_ENV_KEY missing in .env file.")
    port = 3000
    print(f"Live Demo App running at http://localhost:{port}")
    print("Open it side-by-side with FlagTUI and toggle flags!")
    HTTPServer(("127.0.0.1", port), DemoHandler).serve_forever()