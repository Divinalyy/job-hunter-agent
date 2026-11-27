// Meteojob Content-Script Extractor
(() => {
  const B = window.JobHunterBridge;

  function extractMeteojobJobs() {
    const cards = document.querySelectorAll(
      'article.job-card, li[data-job-id], div[class*="JobCard"], a[href*="/emploi/"]'
    );
    const jobs = [];
    for (const card of cards) {
      const linkEl = card.matches("a")
        ? card
        : card.querySelector('a[href*="/emploi/"], a[href*="/job/"]');
      if (!linkEl) continue;

      const titleEl = card.querySelector("h2, h3, .job-title") || linkEl;
      const companyEl = card.querySelector(".company-name, [class*='company']");
      const locationEl = card.querySelector(".location, [class*='location']");
      const contractEl = card.querySelector(".contract, [class*='contract']");
      const url = B.absoluteUrl(linkEl.getAttribute("href"));
      const title = B.cleanText(titleEl.textContent);

      if (!title || title.length < 3) continue;

      jobs.push({
        source: "meteojob",
        external_id: card.getAttribute("data-job-id") || "",
        title,
        company: B.cleanText(companyEl?.textContent) || "Entreprise Meteojob",
        location: B.cleanText(locationEl?.textContent) || "Île-de-France",
        url,
        contract_type: B.cleanText(contractEl?.textContent),
        description: B.cleanText(card.textContent).slice(0, 700),
      });
    }
    return jobs;
  }

  B.registerExtractor("meteojob", extractMeteojobJobs);
})();
