// Job Hunter Bridge MV3 Service Worker
// Envoie les offres collectées (WTTJ, Indeed, HelloWork, Meteojob) vers http://localhost:3000/api/ingest/extension
// (ou vers l'URL de production Vercel configurable depuis le popup).

const DEFAULT_CONFIG = {
  backendUrl: "http://localhost:3000",
  extensionToken: "divina-local-bridge-token",
  autoCloseTabs: true,
};

const TARGET_SEARCH_URLS = [
  {
    source: "wttj",
    url: "https://www.welcometothejungle.com/fr/jobs?query=Assistante%20administrative%20Office%20Manager%20Coordinatrice%20de%20projet&aroundQuery=%C3%8Ele-de-France%2C%20France",
  },
  {
    source: "indeed",
    url: "https://fr.indeed.com/jobs?q=Assistante+administrative+OR+Office+Manager+OR+Coordinatrice+de+projet&l=Montgeron+%2891%29",
  },
  {
    source: "hellowork",
    url: "https://www.hellowork.com/fr-fr/emploi/recherche.html?k=Assistante+administrative+Office+Manager+Coordinatrice+projet&l=Ile-de-France",
  },
  {
    source: "meteojob",
    url: "https://www.meteojob.com/jobs?what=Assistante+administrative+Office+Manager+Coordinatrice+de+projet&where=%C3%8Ele-de-France",
  },
];

function nextDailyTimestamp(hour, minute = 0) {
  const now = new Date();
  const target = new Date(now);
  target.setHours(hour, minute, 0, 0);
  if (target.getTime() <= now.getTime()) {
    target.setDate(target.getDate() + 1);
  }
  return target.getTime();
}

async function ensureScheduledAlarms() {
  await chrome.alarms.clearAll();
  chrome.alarms.create("job-hunter-0900", {
    when: nextDailyTimestamp(9, 0),
    periodInMinutes: 24 * 60,
  });
  chrome.alarms.create("job-hunter-1800", {
    when: nextDailyTimestamp(18, 0),
    periodInMinutes: 24 * 60,
  });
}

chrome.runtime.onInstalled.addListener(() => {
  ensureScheduledAlarms();
});

chrome.runtime.onStartup.addListener(() => {
  ensureScheduledAlarms();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name.startsWith("job-hunter-")) {
    runBridgeScanAllSources("alarm:" + alarm.name);
  }
});

async function getConfig() {
  const stored = await chrome.storage.local.get([
    "backendUrl",
    "extensionToken",
    "autoCloseTabs",
  ]);
  return {
    backendUrl: (stored.backendUrl || DEFAULT_CONFIG.backendUrl).replace(/\/$/, ""),
    extensionToken: stored.extensionToken || DEFAULT_CONFIG.extensionToken,
    autoCloseTabs:
      stored.autoCloseTabs !== undefined
        ? Boolean(stored.autoCloseTabs)
        : DEFAULT_CONFIG.autoCloseTabs,
  };
}

async function forwardBatchToBackend(source, jobs) {
  const cfg = await getConfig();
  const endpoint = `${cfg.backendUrl}/api/ingest/extension`;
  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Extension-Token": cfg.extensionToken,
    },
    body: JSON.stringify({ source, jobs }),
  });

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`HTTP ${response.status}: ${errText}`);
  }
  return response.json();
}

async function saveSourceTelemetry(source, status, count, error = null) {
  const data = await chrome.storage.local.get(["sourceTelemetry"]);
  const telemetry = data.sourceTelemetry || {};
  telemetry[source] = {
    status,
    count,
    error,
    updatedAt: new Date().toISOString(),
  };
  await chrome.storage.local.set({ sourceTelemetry: telemetry });
}

function waitForTabComplete(tabId, timeoutMs = 20000) {
  return new Promise((resolve) => {
    const timer = setTimeout(() => {
      chrome.tabs.onUpdated.removeListener(listener);
      resolve();
    }, timeoutMs);

    function listener(updatedId, info) {
      if (updatedId === tabId && info.status === "complete") {
        clearTimeout(timer);
        chrome.tabs.onUpdated.removeListener(listener);
        setTimeout(resolve, 2500);
      }
    }
    chrome.tabs.onUpdated.addListener(listener);
  });
}

async function collectFromTab(tabId, expectedSource) {
  const response = await chrome.tabs.sendMessage(tabId, {
    type: "COLLECT_LISTINGS",
  });
  if (!response || !Array.isArray(response.jobs)) {
    return { source: expectedSource, jobs: [] };
  }
  return response;
}

async function runBridgeScanAllSources(trigger = "manual") {
  const cfg = await getConfig();
  const results = [];

  for (const target of TARGET_SEARCH_URLS) {
    let tab = null;
    try {
      tab = await chrome.tabs.create({ url: target.url, active: false });
      await waitForTabComplete(tab.id);
      const extracted = await collectFromTab(tab.id, target.source);
      const syncResult = await forwardBatchToBackend(
        extracted.source || target.source,
        extracted.jobs
      );
      await saveSourceTelemetry(target.source, "ok", extracted.jobs.length);
      results.push({ source: target.source, status: "ok", ...syncResult });
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      await saveSourceTelemetry(target.source, "error", 0, msg);
      results.push({ source: target.source, status: "error", error: msg });
    } finally {
      if (tab && tab.id && cfg.autoCloseTabs) {
        try {
          await chrome.tabs.remove(tab.id);
        } catch (_e) {
          // Tab already closed
        }
      }
    }
  }

  await chrome.storage.local.set({
    lastBridgeRun: {
      trigger,
      finishedAt: new Date().toISOString(),
      results,
    },
  });
  return results;
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "JOB_HUNTER_EXTRACT") {
    forwardBatchToBackend(message.source, message.jobs || [])
      .then(async (res) => {
        await saveSourceTelemetry(
          message.source,
          "ok",
          (message.jobs || []).length
        );
        sendResponse({ ok: true, result: res });
      })
      .catch(async (err) => {
        const msg = err instanceof Error ? err.message : String(err);
        await saveSourceTelemetry(message.source, "error", 0, msg);
        sendResponse({ ok: false, error: msg });
      });
    return true;
  }

  if (message?.type === "SCAN_ALL_SOURCES") {
    runBridgeScanAllSources("popup")
      .then((results) => sendResponse({ ok: true, results }))
      .catch((err) => sendResponse({ ok: false, error: String(err) }));
    return true;
  }

  if (message?.type === "SCAN_ACTIVE_TAB") {
    (async () => {
      const [activeTab] = await chrome.tabs.query({
        active: true,
        currentWindow: true,
      });
      if (!activeTab?.id) {
        throw new Error("Aucun onglet actif détecté.");
      }
      const extracted = await collectFromTab(activeTab.id, "unknown");
      const result = await forwardBatchToBackend(
        extracted.source,
        extracted.jobs
      );
      await saveSourceTelemetry(
        extracted.source,
        "ok",
        extracted.jobs.length
      );
      return { source: extracted.source, count: extracted.jobs.length, result };
    })()
      .then((payload) => sendResponse({ ok: true, ...payload }))
      .catch((err) =>
        sendResponse({
          ok: false,
          error: err instanceof Error ? err.message : String(err),
        })
      );
    return true;
  }

  return false;
});
