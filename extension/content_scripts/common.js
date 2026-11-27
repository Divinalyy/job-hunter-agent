// Shared MV3 Content-Script Utilities (JSON-LD JobPosting + DOM normalization)

window.JobHunterBridge = {
  cleanText(value) {
    return (value || "").replace(/\s+/g, " ").trim();
  },

  absoluteUrl(href) {
    if (!href) return "";
    try {
      return new URL(href, window.location.origin).toString();
    } catch (_e) {
      return href;
    }
  },

  extractJsonLdJobs(source) {
    const jobs = [];
    const scripts = document.querySelectorAll('script[type="application/ld+json"]');
    for (const script of scripts) {
      try {
        const parsed = JSON.parse(script.textContent || "{}");
        const items = Array.isArray(parsed)
          ? parsed
          : parsed["@graph"]
          ? parsed["@graph"]
          : [parsed];

        for (const item of items) {
          if (!item || item["@type"] !== "JobPosting") continue;
          const loc = item.jobLocation?.address?.addressLocality ||
            item.jobLocation?.address?.addressRegion ||
            "Île-de-France";
          jobs.push({
            source,
            external_id: String(item.identifier?.value || item.url || ""),
            title: this.cleanText(item.title),
            company: this.cleanText(item.hiringOrganization?.name || "Entreprise"),
            location: this.cleanText(loc),
            url: this.absoluteUrl(item.url || window.location.href),
            description: this.cleanText(
              (item.description || "").replace(/<[^>]+>/g, " ")
            ).slice(0, 1500),
            contract_type: this.cleanText(
              Array.isArray(item.employmentType)
                ? item.employmentType.join(", ")
                : item.employmentType || ""
            ),
            posted_at: item.datePosted || "",
          });
        }
      } catch (_e) {
        // Ignore malformed LD+JSON blocks
      }
    }
    return jobs;
  },

  dedupeJobs(list) {
    const map = new Map();
    for (const item of list) {
      if (!item.title || !item.url) continue;
      const key = `${item.url}::${item.title}`.toLowerCase();
      if (!map.has(key)) {
        map.set(key, item);
      }
    }
    return Array.from(map.values());
  },

  registerExtractor(source, domExtractorFn) {
    chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
      if (msg?.type === "COLLECT_LISTINGS") {
        try {
          const domJobs = domExtractorFn() || [];
          const ldJobs = this.extractJsonLdJobs(source);
          const merged = this.dedupeJobs([...domJobs, ...ldJobs]);
          sendResponse({ source, jobs: merged });
        } catch (err) {
          sendResponse({ source, jobs: [], error: String(err) });
        }
        return true;
      }
      return false;
    });
  },
};
