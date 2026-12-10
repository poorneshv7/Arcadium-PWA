const onlineStatus = document.getElementById("connection-status");
const offlineBanner = document.getElementById("offline-banner");

function updateConnectionStatus() {
  const online = navigator.onLine;
  if (onlineStatus) {
    onlineStatus.classList.toggle("offline", !online);
    onlineStatus.lastChild.textContent = online ? " Online" : " Offline";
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