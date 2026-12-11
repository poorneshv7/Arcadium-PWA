const onlineStatus = document.getElementById("connection-status");
const offlineBanner = document.getElementById("offline-banner");

function updateConnectionStatus() {
  const online = navigator.onLine;
  if (onlineStatus) {
    onlineStatus.classList.toggle("offline", !online);
    onlineStatus.setAttribute("aria-label", online ? "Online" : "Offline");
  }
  if (offlineBanner) offlineBanner.hidden = online;
  document.querySelectorAll("[data-state-changing]").forEach((element) => {
    element.disabled = !online;
  });
}

window.addEventListener("online", updateConnectionStatus);
window.addEventListener("offline", updateConnectionStatus);
updateConnectionStatus();

document.querySelectorAll("[data-confirm]").forEach((button) => {
  button.closest("form").addEventListener("submit", (event) => {
    if (!window.confirm(button.dataset.confirm)) event.preventDefault();
  });
});

const viewToggle = document.getElementById("view-toggle");
const gameGrid = document.getElementById("game-grid");
if (viewToggle && gameGrid) {
  const preference = localStorage.getItem("arcadium-library-view");
  if (preference === "list") {
    gameGrid.classList.add("list-view");
    viewToggle.textContent = "Grid view";
    viewToggle.setAttribute("aria-pressed", "true");
  }
  viewToggle.addEventListener("click", () => {
    const isList = gameGrid.classList.toggle("list-view");
    viewToggle.textContent = isList ? "Grid view" : "List view";
    viewToggle.setAttribute("aria-pressed", String(isList));
    localStorage.setItem("arcadium-library-view", isList ? "list" : "grid");
  });
}

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/serviceworker.js").catch(() => {});
  });
}

let installPrompt = null;
const installButton = document.getElementById("install-button");
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  installPrompt = event;
  if (installButton) installButton.hidden = false;
});
if (installButton) {
  installButton.addEventListener("click", async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice;
    installPrompt = null;
    installButton.hidden = true;
  });
}
window.addEventListener("appinstalled", () => {
  installPrompt = null;
  if (installButton) installButton.hidden = true;
});

const settingsInstall = document.getElementById("settings-install");
if (settingsInstall) {
  if ("beforeinstallprompt" in window) settingsInstall.hidden = false;
  settingsInstall.addEventListener("click", async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice;
    installPrompt = null;
    settingsInstall.hidden = true;
  });
}
window.addEventListener("beforeinstallprompt", () => {
  if (settingsInstall) settingsInstall.hidden = false;
});

const clearPwaCache = document.getElementById("clear-pwa-cache");
if (clearPwaCache) {
  clearPwaCache.addEventListener("click", async () => {
    if (!navigator.serviceWorker.controller) {
      alert("No active Arcadium cache was found.");
      return;
    }
    const registration = await navigator.serviceWorker.getRegistration();
    await Promise.all((await caches.keys())
      .filter((name) => name.startsWith("arcadium-"))
      .map((name) => caches.delete(name)));
    if (registration) await registration.update();
    alert("Arcadium cache cleared. Reload the page to restore the cache.");
  });
}

const itemViewToggle = document.getElementById("item-view-toggle");
const itemGrid = document.getElementById("item-grid");
if (itemViewToggle && itemGrid) {
  const preference = localStorage.getItem("arcadium-item-view");
  if (preference === "list") {
    itemGrid.classList.add("list-view");
    itemViewToggle.setAttribute("aria-pressed", "true");
    itemViewToggle.querySelector("span").textContent = "Grid view";
  }
  itemViewToggle.addEventListener("click", () => {
    const isList = itemGrid.classList.toggle("list-view");
    itemViewToggle.setAttribute("aria-pressed", String(isList));
    itemViewToggle.querySelector("span").textContent = isList ? "Grid view" : "List view";
    localStorage.setItem("arcadium-item-view", isList ? "list" : "grid");
  });
}

const attributeFields = document.getElementById("attribute-fields");
const addAttribute = document.getElementById("add-attribute");
if (attributeFields && addAttribute) {
  addAttribute.addEventListener("click", () => {
    const row = document.createElement("div");
    row.className = "attribute-row";
    row.innerHTML = '<input name="attribute_name" aria-label="Attribute name" placeholder="Name"><input name="attribute_value" aria-label="Attribute value" placeholder="Value"><input name="attribute_unit" aria-label="Attribute unit" placeholder="Unit"><button type="button" class="remove-attribute button button--danger" aria-label="Remove attribute">Remove</button>';
    attributeFields.appendChild(row);
  });
  attributeFields.addEventListener("click", (event) => {
    if (event.target.classList.contains("remove-attribute")) {
      event.target.closest(".attribute-row").remove();
    }
  });
}

document.querySelectorAll("img").forEach((image) => {
  image.addEventListener("error", () => {
    if (!image.src.endsWith("/static/images/items/placeholder.svg") &&
        !image.src.endsWith("/static/images/placeholder.svg")) {
      image.src = image.closest(".item-card, .item-detail-cover")
        ? "/static/images/items/placeholder.svg"
        : "/static/images/placeholder.svg";
    }
  });
});