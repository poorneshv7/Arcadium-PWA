const onlineStatus = document.getElementById("connection-status");
const offlineBanner = document.getElementById("offline-banner");
let serviceWorkerRegistrationError = false;

function updateConnectionStatus() {
  const online = navigator.onLine;
  if (onlineStatus) {
    onlineStatus.classList.toggle("offline", !online);
    onlineStatus.setAttribute("aria-label", online ? "Online" : "Offline");
  }
  if (offlineBanner) {
    offlineBanner.hidden = online && !serviceWorkerRegistrationError;
    offlineBanner.textContent = online
      ? "Offline support could not be enabled. Live pages still require the Arcadium server."
      : "You are offline. Live database pages and changes require a connection to the Arcadium server.";
  }
  document.querySelectorAll("[data-state-changing]").forEach((element) => {
    element.disabled = !online;
  });
}

window.addEventListener("online", updateConnectionStatus);
window.addEventListener("offline", updateConnectionStatus);
updateConnectionStatus();

const interfaceLayoutControls = document.querySelectorAll('input[name="interface_layout"]');
const interfaceLayoutPreviewStatus = document.getElementById("interface-layout-preview-status");
interfaceLayoutControls.forEach((control) => {
  control.addEventListener("change", () => {
    if (!control.checked) return;
    document.body.dataset.interfaceLayout = control.value;
    if (interfaceLayoutPreviewStatus) {
      interfaceLayoutPreviewStatus.textContent =
        `${control.value[0].toUpperCase()}${control.value.slice(1)} layout preview applied. Save settings to keep your selection.`;
    }
  });
});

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
  const registerArcadiumServiceWorker = () => {
    navigator.serviceWorker.register("/serviceworker.js").then(() => {
      serviceWorkerRegistrationError = false;
      updateConnectionStatus();
    }).catch((error) => {
      console.error("Arcadium service worker registration failed.", error);
      serviceWorkerRegistrationError = true;
      updateConnectionStatus();
    });
  };
  window.addEventListener("load", registerArcadiumServiceWorker);
  window.addEventListener("online", () => {
    if (serviceWorkerRegistrationError) registerArcadiumServiceWorker();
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

const commandSearch = document.getElementById("command-search");
const commandActions = Array.from(document.querySelectorAll(".command-action"));
const commandPalette = document.querySelector(".command-palette");
const commandSuggestions = document.getElementById("command-suggestions");
const commandEmpty = document.getElementById("command-empty");
const closeCommandSuggestions = () => {
  if (!commandSearch || !commandSuggestions || !commandPalette) return;
  commandSuggestions.hidden = true;
  commandSearch.setAttribute("aria-expanded", "false");
  commandPalette.classList.remove("is-open");
};
if (commandSearch && commandActions.length && commandPalette && commandSuggestions) {
  const openCommandSuggestions = () => {
    commandSuggestions.hidden = false;
    commandSearch.setAttribute("aria-expanded", "true");
    commandPalette.classList.add("is-open");
  };
  const filterCommands = () => {
    const query = commandSearch.value.trim().toLocaleLowerCase();
    let visibleCount = 0;
    commandActions.forEach((action) => {
      const matches = `${action.dataset.command} ${action.textContent}`
        .toLocaleLowerCase()
        .includes(query);
      action.hidden = !matches;
      if (matches) visibleCount += 1;
    });
    if (commandEmpty) commandEmpty.hidden = visibleCount > 0;
  };
  commandSearch.addEventListener("focus", () => {
    openCommandSuggestions();
    filterCommands();
  });
  commandSearch.addEventListener("input", filterCommands);
  commandSearch.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      closeCommandSuggestions();
    }
  });
  document.addEventListener("pointerdown", (event) => {
    if (!commandPalette.contains(event.target)) closeCommandSuggestions();
  });
  const clearCommandSearch = document.getElementById("clear-command-search");
  if (clearCommandSearch) {
    clearCommandSearch.addEventListener("click", () => {
      commandSearch.value = "";
      filterCommands();
      closeCommandSuggestions();
    });
  }
}

const mobileMoreTrigger = document.getElementById("mobile-more-trigger");
const mobileMoreMenu = document.getElementById("mobile-more-menu");
if (mobileMoreTrigger && mobileMoreMenu) {
  const closeMobileMore = (returnFocus = false) => {
    mobileMoreMenu.hidden = true;
    mobileMoreTrigger.setAttribute("aria-expanded", "false");
    if (returnFocus) mobileMoreTrigger.focus();
  };
  mobileMoreTrigger.addEventListener("click", () => {
    const opening = mobileMoreMenu.hidden;
    mobileMoreMenu.hidden = !opening;
    mobileMoreTrigger.setAttribute("aria-expanded", String(opening));
  });
  mobileMoreMenu.addEventListener("click", (event) => {
    if (event.target.closest("a")) closeMobileMore();
  });
  document.addEventListener("pointerdown", (event) => {
    if (!mobileMoreMenu.hidden &&
        !mobileMoreMenu.contains(event.target) &&
        !mobileMoreTrigger.contains(event.target)) {
      closeMobileMore();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !mobileMoreMenu.hidden) {
      event.preventDefault();
      closeMobileMore(true);
    }
  });
}

const playSessionDialog = document.getElementById("play-session-dialog");
const openPlaySession = document.getElementById("open-play-session");
const closePlaySession = document.getElementById("close-play-session");
if (playSessionDialog && openPlaySession && closePlaySession) {
  openPlaySession.addEventListener("click", () => {
    playSessionDialog.showModal();
    closeCommandSuggestions();
  });
  closePlaySession.addEventListener("click", () => playSessionDialog.close());
}

const appearanceControls = document.querySelectorAll("[data-appearance-control]");
if (appearanceControls.length) {
  const appearancePreview = document.getElementById("appearance-preview");
  const motionPreview = document.getElementById("motion-preview");
  const appearanceForm = appearanceControls[0].form;
  const updateAppearancePreview = () => {
    const theme = appearanceForm.querySelector('input[name="theme"]:checked').value;
    const textSize = appearanceForm.querySelector('input[name="text_size"]:checked').value;
    const reduceMotion = appearanceForm.querySelector('[name="reduce_motion"]').checked;
    const highContrast = appearanceForm.querySelector('[name="high_contrast"]').checked;
    document.body.dataset.theme = theme;
    document.body.dataset.textSize = textSize;
    document.body.classList.toggle("reduce-motion", reduceMotion);
    document.body.classList.toggle("high-contrast", highContrast);
    if (appearancePreview) {
      appearancePreview.dataset.theme = theme;
      appearancePreview.dataset.textSize = textSize;
    }
    if (motionPreview) {
      motionPreview.textContent = reduceMotion
        ? "Reduced motion preferences"
        : "Standard motion preferences";
    }
  };
  appearanceControls.forEach((control) => {
    control.addEventListener("change", updateAppearancePreview);
  });
}