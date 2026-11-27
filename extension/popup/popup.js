const backendInput = document.getElementById("backendUrl");
const tokenInput = document.getElementById("extensionToken");
const statusBox = document.getElementById("statusBox");
const telemetryList = document.getElementById("telemetryList");

async function loadState() {
  const data = await chrome.storage.local.get([
    "backendUrl",
    "extensionToken",
    "sourceTelemetry",
  ]);
  backendInput.value = data.backendUrl || "http://localhost:3000";
  tokenInput.value = data.extensionToken || "divina-local-bridge-token";
  renderTelemetry(data.sourceTelemetry || {});
}

function renderTelemetry(telemetry) {
  const sources = ["wttj", "indeed", "hellowork", "meteojob"];
  telemetryList.innerHTML = "";
  for (const src of sources) {
    const info = telemetry[src] || { status: "idle", count: 0 };
    const div = document.createElement("div");
    div.className = "telemetry-item";
    div.innerHTML = `<strong>${src}</strong><span>${info.status} (${info.count || 0})</span>`;
    telemetryList.appendChild(div);
  }
}

document.getElementById("saveConfig").addEventListener("click", async () => {
  const url = backendInput.value.trim().replace(/\/$/, "");
  await chrome.storage.local.set({
    backendUrl: url || "http://localhost:3000",
    extensionToken: tokenInput.value.trim(),
  });
  statusBox.textContent = `Config enregistrée (${url || "http://localhost:3000"}).`;
});

document.getElementById("scanActive").addEventListener("click", () => {
  statusBox.textContent = "Extraction de l'onglet actif en cours...";
  chrome.runtime.sendMessage({ type: "SCAN_ACTIVE_TAB" }, async (res) => {
    if (res?.ok) {
      statusBox.textContent = `Synchronisé : ${res.count} offres depuis ${res.source}.`;
    } else {
      statusBox.textContent = `Erreur : ${res?.error || "onglet non supporté"}`;
    }
    const updated = await chrome.storage.local.get(["sourceTelemetry"]);
    renderTelemetry(updated.sourceTelemetry || {});
  });
});

document.getElementById("scanAll").addEventListener("click", () => {
  statusBox.textContent = "Collecte sur WTTJ, Indeed, HelloWork et Meteojob...";
  chrome.runtime.sendMessage({ type: "SCAN_ALL_SOURCES" }, async (res) => {
    if (res?.ok) {
      statusBox.textContent = "Collecte terminée sur les 4 plateformes.";
    } else {
      statusBox.textContent = `Erreur : ${res?.error || "échec"}`;
    }
    const updated = await chrome.storage.local.get(["sourceTelemetry"]);
    renderTelemetry(updated.sourceTelemetry || {});
  });
});

loadState();
