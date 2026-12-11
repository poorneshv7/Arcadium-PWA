const CACHE_NAME = "arcadium-shell-v8";
const CORE_ASSETS = [
  "/offline",
  "/static/css/style.css",
  "/static/js/app.js",
  "/static/images/logo.svg",
  "/static/images/placeholder.svg",
  "/static/icons/ui/lucide.svg",
  "/static/manifest.json"
];
const CACHEABLE_ASSETS = new Set(CORE_ASSETS.filter((path) => path.startsWith("/static/")));

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key.startsWith("arcadium-") && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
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
        if (response.status >= 500) {
          throw new Error(`The Arcadium server returned ${response.status}.`);
        }
        return response;
      }).catch(async () => {
        const offlinePage = await caches.match("/offline");
        return offlinePage || new Response(
          "Arcadium could not reach its server. Reconnect and try again.",
          { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } }
        );
      })
    );
    return;
  }

  if (!CACHEABLE_ASSETS.has(url.pathname)) return;
  event.respondWith(
    caches.match(event.request).then((cached) =>
      cached || fetch(event.request).then(async (response) => {
        const contentLength = Number(response.headers.get("content-length") || 0);
        const contentType = response.headers.get("content-type") || "";
        if (
          response.ok &&
          contentLength <= 1024 * 1024 &&
          (contentType.startsWith("text/") ||
            contentType.includes("javascript") ||
            contentType.includes("json") ||
            contentType.includes("image/svg+xml"))
        ) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(event.request, response.clone());
        }
        return response;
      })
    )
  );
});
