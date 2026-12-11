const CACHE_NAME = "arcadium-shell-v6";
const CORE_ASSETS = [
  "/",
  "/library",
  "/achievements",
  "/leaderboard",
  "/statistics",
  "/settings",
  "/settings/data",
  "/offline",
  "/items",
  "/static/css/style.css",
  "/static/js/app.js",
  "/static/images/logo.svg",
  "/static/images/placeholder.svg",
  "/static/icons/ui/lucide.svg",
  "/static/manifest.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key.startsWith("arcadium-") && key !== CACHE_NAME).map((key) => caches.delete(key)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;

  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request).then((response) => {
        if (response.ok && (url.pathname === "/" || url.pathname.startsWith("/library") || url.pathname.startsWith("/games/") || url.pathname.startsWith("/items") || url.pathname === "/achievements" || url.pathname === "/leaderboard" || url.pathname === "/statistics" || url.pathname.startsWith("/settings"))) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        }
        return response;
      }).catch(async () => {
        const cached = await caches.match(event.request);
        return cached || caches.match("/offline");
      })
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cached) =>
      cached || fetch(event.request).then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        }
        return response;
      })
    )
  );
});