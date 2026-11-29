let config = {
  apiUrl: "http://localhost:8000/api/v1",
  apiToken: "",
  autoReload: false
};

let project = null;
let environments = [];
let currentEnvKey = "";
let currentStates = [];
let otherEnvMap = {}; // Used for Dev vs Prod drift comparison
let featureNameMap = {};

const statusEl = document.getElementById("status");
const setupPanel = document.getElementById("setup-panel");
const workspace = document.getElementById("workspace");
const envSelect = document.getElementById("env-select");
const flagList = document.getElementById("flag-list");

function setStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.style.color = isError ? "#f87171" : "#94a3b8";
}

async function apiFetch(path, options = {}) {
  const res = await fetch(`${config.apiUrl}${path}`, {
    ...options,
    headers: {
      "Authorization": `Api-Key ${config.apiToken}`,
      "Content-Type": "application/json",
      ...(options.headers || {})
    }
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  }
  return res.json();
}

async function maybeReloadActiveTab() {
  if (!config.autoReload) return;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab && tab.id) {
    chrome.tabs.reload(tab.id);
  }
}

async function init() {
  const stored = await chrome.storage.local.get(["apiUrl", "apiToken", "autoReload"]);
  if (stored.apiUrl) config.apiUrl = stored.apiUrl;
  if (stored.apiToken) config.apiToken = stored.apiToken;
  if (typeof stored.autoReload === "boolean") config.autoReload = stored.autoReload;

  document.getElementById("api-url").value = config.apiUrl;
  document.getElementById("api-token").value = config.apiToken;
  document.getElementById("auto-reload").checked = config.autoReload;

  if (!config.apiToken) {
    setupPanel.style.display = "block";
    workspace.style.display = "none";
    setStatus("Enter your Flagsmith Organisation API Token to connect.");
    return;
  }

  setupPanel.style.display = "none";
  workspace.style.display = "block";
  await loadProjectAndEnvs();
}

async function loadProjectAndEnvs() {
  try {
    setStatus("Connecting to self-hosted Flagsmith...");
    const projects = await apiFetch("/projects/");
    project = projects[0];

    const featuresResp = await apiFetch(`/projects/${project.id}/features/`);
    const features = featuresResp.results || featuresResp;
    featureNameMap = {};
    for (const f of features) {
      featureNameMap[f.id] = f.name;
    }

    environments = await apiFetch(`/projects/${project.id}/environments/`);
    envSelect.innerHTML = "";

    // Sort so Development appears first
    environments.sort((a, b) => (a.name.toLowerCase() === "development" ? -1 : 1));

    for (const env of environments) {
      const opt = document.createElement("option");
      opt.value = env.api_key;
      opt.textContent = `Env: ${env.name}`;
      envSelect.appendChild(opt);
    }

    currentEnvKey = environments[0].api_key;
    await loadFlags();
  } catch (err) {
    setStatus(`Connection failed: ${err.message}`, true);
    setupPanel.style.display = "block";
  }
}

async function loadFlags() {
  try {
    const statesResp = await apiFetch(`/environments/${currentEnvKey}/featurestates/`);
    currentStates = statesResp.results || statesResp;

    // Fetch comparison environment states to detect Dev vs Prod drift
    otherEnvMap = {};
    const otherEnv = environments.find((e) => e.api_key !== currentEnvKey);
    if (otherEnv) {
      const otherResp = await apiFetch(`/environments/${otherEnv.api_key}/featurestates/`);
      const otherStates = otherResp.results || otherResp;
      for (const s of otherStates) {
        otherEnvMap[s.feature] = s.enabled;
      }
    }

    renderFlags();
    const activeEnv = environments.find((e) => e.api_key === currentEnvKey);
    setStatus(`Synced ${currentStates.length} flags (${project.name} • ${activeEnv.name})`);
  } catch (err) {
    setStatus(`Error loading flags: ${err.message}`, true);
  }
}

function renderFlags() {
  flagList.innerHTML = "";

  for (const state of currentStates) {
    const fname = featureNameMap[state.feature] || `Feature #${state.feature}`;
    const hasDrift =
      Object.prototype.hasOwnProperty.call(otherEnvMap, state.feature) &&
      otherEnvMap[state.feature] !== state.enabled;

    const card = document.createElement("div");
    card.className = "flag-card";

    card.innerHTML = `
      <div class="flag-top">
        <div>
          <span class="flag-name">${fname}</span>
          ${hasDrift ? `<span class="drift-badge" title="Differs from other environment">⚠ DRIFT</span>` : ""}
        </div>
        <label class="switch">
          <input type="checkbox" ${state.enabled ? "checked" : ""} data-state-id="${state.id}" />
          <span class="slider"></span>
        </label>
      </div>
      <div class="flag-bottom">
        <input class="val-input" type="text" value="${state.feature_state_value ?? ""}" placeholder="Remote config value (null)" data-input-id="${state.id}" />
        <button class="save-val-btn" data-save-id="${state.id}">Save</button>
      </div>
    `;

    // Toggle listener
    const checkbox = card.querySelector("input[type='checkbox']");
    checkbox.addEventListener("change", async (e) => {
      const enabled = e.target.checked;
      try {
        await apiFetch(`/environments/${currentEnvKey}/featurestates/${state.id}/`, {
          method: "PATCH",
          body: JSON.stringify({ enabled })
        });
        setStatus(`Updated '${fname}' → ${enabled ? "ON" : "OFF"}`);
        await loadFlags();
        await maybeReloadActiveTab();
      } catch (err) {
        setStatus(`Toggle failed: ${err.message}`, true);
        e.target.checked = !enabled;
      }
    });

    // Save Remote Config value listener
    const saveBtn = card.querySelector(".save-val-btn");
    const valInput = card.querySelector(".val-input");
    saveBtn.addEventListener("click", async () => {
      const raw = valInput.value.trim();
      const newVal = raw === "" ? null : raw;
      try {
        await apiFetch(`/environments/${currentEnvKey}/featurestates/${state.id}/`, {
          method: "PATCH",
          body: JSON.stringify({ feature_state_value: newVal })
        });
        setStatus(`Saved config for '${fname}'`);
        await loadFlags();
        await maybeReloadActiveTab();
      } catch (err) {
        setStatus(`Save failed: ${err.message}`, true);
      }
    });

    flagList.appendChild(card);
  }
}

async function batchSetAll(enabledState) {
  try {
    setStatus(`Updating all flags to ${enabledState ? "ON" : "OFF"}...`);
    await Promise.all(
      currentStates.map((s) =>
        apiFetch(`/environments/${currentEnvKey}/featurestates/${s.id}/`, {
          method: "PATCH",
          body: JSON.stringify({ enabled: enabledState })
        })
      )
    );
    await loadFlags();
    await maybeReloadActiveTab();
    setStatus(`All flags turned ${enabledState ? "ON" : "OFF"}!`);
  } catch (err) {
    setStatus(`Batch update failed: ${err.message}`, true);
  }
}

// Event Listeners
document.getElementById("settings-btn").addEventListener("click", () => {
  setupPanel.style.display = setupPanel.style.display === "none" ? "block" : "none";
});

document.getElementById("refresh-btn").addEventListener("click", loadFlags);

document.getElementById("save-config-btn").addEventListener("click", async () => {
  config.apiUrl = document.getElementById("api-url").value.trim().replace(/\/$/, "");
  config.apiToken = document.getElementById("api-token").value.trim();
  await chrome.storage.local.set({
    apiUrl: config.apiUrl,
    apiToken: config.apiToken
  });
  setupPanel.style.display = "none";
  workspace.style.display = "block";
  await loadProjectAndEnvs();
});

envSelect.addEventListener("change", async (e) => {
  currentEnvKey = e.target.value;
  await loadFlags();
});

document.getElementById("auto-reload").addEventListener("change", async (e) => {
  config.autoReload = e.target.checked;
  await chrome.storage.local.set({ autoReload: config.autoReload });
});

document.getElementById("btn-all-on").addEventListener("click", () => batchSetAll(true));
document.getElementById("btn-kill-all").addEventListener("click", () => batchSetAll(false));

document.getElementById("btn-save-preset").addEventListener("click", async () => {
  const snapshot = {};
  for (const s of currentStates) {
    const fname = featureNameMap[s.feature];
    if (fname) {
      snapshot[fname] = { enabled: s.enabled, value: s.feature_state_value };
    }
  }
  await chrome.storage.local.set({ qaPreset: snapshot });
  setStatus(`Saved QA Preset (${Object.keys(snapshot).length} flags)!`);
});

document.getElementById("btn-load-preset").addEventListener("click", async () => {
  const { qaPreset } = await chrome.storage.local.get("qaPreset");
  if (!qaPreset) {
    setStatus("No QA Preset saved yet. Click 'Save QA' first.", true);
    return;
  }
  try {
    setStatus("Applying QA Preset...");
    await Promise.all(
      currentStates.map((s) => {
        const fname = featureNameMap[s.feature];
        if (!fname || !qaPreset[fname]) return Promise.resolve();
        return apiFetch(`/environments/${currentEnvKey}/featurestates/${s.id}/`, {
          method: "PATCH",
          body: JSON.stringify({
            enabled: qaPreset[fname].enabled,
            feature_state_value: qaPreset[fname].value
          })
        });
      })
    );
    await loadFlags();
    await maybeReloadActiveTab();
    setStatus("Applied saved QA Preset!");
  } catch (err) {
    setStatus(`Preset apply failed: ${err.message}`, true);
  }
});

init();