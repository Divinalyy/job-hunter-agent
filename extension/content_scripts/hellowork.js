// HelloWork Content-Script Extractor
(() => {
  const B = window.JobHunterBridge;

  function extractHelloWorkJobs() {
    const cards = document.querySelectorAll(
      'li[data-id-storage-item-id], div[data-cy="offerCard"], a[href*="/emplois/"]'
    );
    const jobs = [];
    for (const card of cards) {
      const linkEl = card.matches("a")
        ? card
        : card.querySelector('a[href*="/emplois/"]');
      if (!linkEl) continue;

      const titleEl = card.querySelector("h3, h2, p[data-cy='jobTitle']") || linkEl;
      const companyEl = card.querySelector(
        "[data-cy='companyName'], span.tw-inline-block, p.tw-typo-s"
      );
      const locationEl = card.querySelector(
        "[data-cy='localisationCard'], div[data-cy='localisation']"
      );
      const contractEl = card.querySelector(
        "[data-cy='contractCard'], span[data-cy='contract']"
      );
      const url = B.absoluteUrl(linkEl.getAttribute("href"));
      const externalId = card.getAttribute("data-id-storage-item-id") || "";

      const title = B.cleanText(titleEl.textContent);
      if (!title || title.length < 3) continue;

      jobs.push({
        source: "hellowork",
        external_id: externalId,
        title,
        company: B.cleanText(companyEl?.textContent) || "Entreprise HelloWork",
        location: B.cleanText(locationEl?.textContent) || "Île-de-France",
        url,
        contract_type: B.cleanText(contractEl?.textContent),
        description: B.cleanText(card.textContent).slice(0, 700),
      });
    }
    return jobs;
  }

  B.registerExtractor("hellowork", extractHelloWorkJobs);
})();
