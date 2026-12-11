const CACHE_NAME = "arcadium-shell-v11";
const CORE_ASSETS = [
  "/offline",
  "/offline/catalogue",
  "/static/css/style.css",
  "/static/js/app.js",
  "/static/js/offline-catalogue.js",
  "/static/images/logo.svg",
  "/static/images/placeholder.svg",
  "/static/icons/ui/lucide.svg",
  "/static/manifest.json"
];
const OFFLINE_COVERS = [
  "/static/images/games/apex.jpg",
  "/static/images/games/cod%20mw4.jpg",
  "/static/images/games/cs2.jpg",
  "/static/images/games/cyberpunk2077.jpg",
  "/static/images/games/dota2.jpg",
  "/static/images/games/eldenring.jpg",
  "/static/images/games/eurotruck.jpg",
  "/static/images/games/forza.jpg",
  "/static/images/games/gta5.png",
  "/static/images/games/gta6.webp",
  "/static/images/games/marvel%20rivals.jpg",
  "/static/images/games/miencraft.jpg",
  "/static/images/games/overwatch.jpg",
  "/static/images/games/rainbow6.jpg",
  "/static/images/games/rdr2.jpg",
  "/static/images/games/stray.jpg",
  "/static/images/games/terraria.jpg",
  "/static/images/games/trackmania.jpg",
  "/static/images/games/valorant.jpg",
  "/static/images/games/warframe.jpg"
];
const OFFLINE_COVER_SET = new Set(OFFLINE_COVERS);
const CACHEABLE_ASSETS = new Set([
  ...CORE_ASSETS.filter((path) => path.startsWith("/static/")),
  ...OFFLINE_COVERS
]);
const MAX_ASSET_BYTES = 1024 * 1024;
const MAX_COVER_BYTES = 512 * 1024;

async function responseFitsCachePolicy(response, path) {
  if (!response.ok) return false;
  const contentType = response.headers.get("content-type") || "";
  const isOfflineDocument = path === "/offline" || path === "/offline/catalogue";
  const isApprovedCover = OFFLINE_COVER_SET.has(path) && contentType.startsWith("image/");
  const isApprovedStaticAsset =
    path.startsWith("/static/") &&
    (contentType.startsWith("text/") ||
      contentType.includes("javascript") ||
      contentType.includes("json") ||
      contentType.includes("image/svg+xml"));
  if (
    (isOfflineDocument && !contentType.includes("text/html")) ||
    (!isOfflineDocument && !isApprovedCover && !isApprovedStaticAsset)
  ) {
    return false;
  }
  const maxBytes = isApprovedCover ? MAX_COVER_BYTES : MAX_ASSET_BYTES;
  const contentLength = Number(response.headers.get("content-length") || 0);
  if (contentLength > maxBytes) return false;
  return (await response.clone().blob()).size <= maxBytes;
}

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    for (const path of CORE_ASSETS) {
      const response = await fetch(path);
      if (!await responseFitsCachePolicy(response, path)) {
        throw new Error(`Arcadium core asset failed cache validation: ${path}`);
      }
      await cache.put(path, response);
    }
    for (const path of OFFLINE_COVERS) {
      const response = await fetch(path);
      if (!await responseFitsCachePolicy(response, path)) {
        throw new Error(`Arcadium offline cover failed cache validation: ${path}`);
      }
      await cache.put(path, response);
    }
    await self.skipWaiting();
  })());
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
    event.respondWith((async () => {
      try {
        const response = await fetch(event.request);
        if (url.pathname === "/offline/catalogue" && response.ok) {
          if (await responseFitsCachePolicy(response, url.pathname)) {
            try {
              const cache = await caches.open(CACHE_NAME);
              await cache.put("/offline/catalogue", response.clone());
            } catch (error) {
              console.error("Arcadium could not refresh its offline catalogue snapshot.", error);
            }
          }
        }
        return response;
      } catch (_error) {
        const cachedSnapshot = url.pathname === "/offline/catalogue"
          ? await caches.match("/offline/catalogue")
          : null;
        const offlinePage = await caches.match("/offline");
        return cachedSnapshot || offlinePage || new Response(
          "Arcadium could not reach its server. Reconnect and try again.",
          { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } }
        );
      }
    })());
    return;
  }

  if (!CACHEABLE_ASSETS.has(url.pathname)) return;
  event.respondWith(caches.match(event.request).then(async (cached) => {
    if (cached) return cached;
    const response = await fetch(event.request);
    if (await responseFitsCachePolicy(response, url.pathname)) {
      const cache = await caches.open(CACHE_NAME);
      await cache.put(event.request, response.clone());
    }
    return response;
  }));
});
