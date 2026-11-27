// Welcome to the Jungle (WTTJ) Content-Script Extractor
(() => {
  const B = window.JobHunterBridge;

  function extractWttjJobs() {
    const cards = document.querySelectorAll(
      'li[data-testid="search-results-list-item-wrapper"], article[data-testid*="job"], a[href*="/jobs/"]'
    );
    const jobs = [];
    for (const card of cards) {
      const linkEl = card.matches("a")
        ? card
        : card.querySelector('a[href*="/jobs/"]');
      if (!linkEl) continue;

      const titleEl =
        card.querySelector('h4, h3, [data-testid*="job-title"]') || linkEl;
      const companyEl = card.querySelector(
        '[data-testid*="company-name"], span[class*="Company"], header span'
      );
      const metaText = B.cleanText(card.textContent || "");
      const title = B.cleanText(titleEl.textContent);
      const url = B.absoluteUrl(linkEl.getAttribute("href"));

      if (!title || title.length < 3) continue;

      const contractMatch = metaText.match(
        /(Alternance|Stage|CDI|CDD|Apprentissage|Professionnalisation)/i
      );
      const locationEl = card.querySelector('[data-testid*="location"], i + span');

      jobs.push({
        source: "wttj",
        external_id: url.split("/").pop() || "",
        title,
        company: B.cleanText(companyEl?.textContent) || "Entreprise WTTJ",
        location: B.cleanText(locationEl?.textContent) || "Paris / Île-de-France",
        url,
        contract_type: contractMatch ? contractMatch[0] : "",
        description: metaText.slice(0, 800),
      });
    }
    return jobs;
  }

  B.registerExtractor("wttj", extractWttjJobs);
})();
