const offlineCatalogueSearch = document.getElementById("offline-catalogue-search");
const offlineCatalogueCards = Array.from(
  document.querySelectorAll("[data-offline-title]")
);
const offlineCatalogueCount = document.getElementById("offline-catalogue-count");
const offlineCatalogueNoResults = document.getElementById("offline-no-results");

if (offlineCatalogueSearch && offlineCatalogueCount && offlineCatalogueNoResults) {
  offlineCatalogueSearch.addEventListener("input", () => {
    const query = offlineCatalogueSearch.value.trim().toLocaleLowerCase();
    let visibleCount = 0;
    offlineCatalogueCards.forEach((card) => {
      const matches = card.dataset.offlineTitle.includes(query);
      card.hidden = !matches;
      if (matches) visibleCount += 1;
    });
    offlineCatalogueCount.textContent =
      `${visibleCount} ${visibleCount === 1 ? "game" : "games"} shown`;
    offlineCatalogueNoResults.hidden = visibleCount > 0;
  });
}
