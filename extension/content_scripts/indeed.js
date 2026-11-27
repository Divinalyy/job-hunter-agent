// Indeed France Content-Script Extractor
(() => {
  const B = window.JobHunterBridge;

  function extractIndeedJobs() {
    const cards = document.querySelectorAll(
      "div.job_seen_beacon, td.resultContent, li.css-5lfssm"
    );
    const jobs = [];
    for (const card of cards) {
      const linkEl = card.querySelector("h2.jobTitle a, a.jcs-JobTitle");
      if (!linkEl) continue;

      const title = B.cleanText(
        linkEl.querySelector("span")?.textContent || linkEl.textContent
      );
      const company = B.cleanText(
        card.querySelector('[data-testid="company-name"], span.companyName')
          ?.textContent
      );
      const location = B.cleanText(
        card.querySelector('[data-testid="text-location"], div.companyLocation')
          ?.textContent
      );
      const snippet = B.cleanText(
        card.querySelector("div.job-snippet, ul[style]")?.textContent
      );
      const contract = B.cleanText(
        card.querySelector('[data-testid="attribute_snippet_testid"]')?.textContent
      );
      const url = B.absoluteUrl(linkEl.getAttribute("href"));
      const jk = linkEl.getAttribute("data-jk") || "";

      if (!title) continue;
      jobs.push({
        source: "indeed",
        external_id: jk,
        title,
        company: company || "Entreprise Indeed",
        location: location || "Île-de-France",
        url,
        contract_type: contract,
        description: snippet,
      });
    }
    return jobs;
  }

  B.registerExtractor("indeed", extractIndeedJobs);
})();
