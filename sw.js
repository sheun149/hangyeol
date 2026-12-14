/* 한결 — Network-First 서비스 워커
   항상 네트워크를 먼저 시도하고, 실패하면 캐시로 응답한다.
   (새 버전을 올리면 다음 접속에서 바로 반영되고, 지하철처럼 끊겨도 열린다.) */
const CACHE = "hangyeol-v2-voice";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./PretendardVariable.woff2",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png",
  "./icons/apple-touch-icon-180.png",
  "./icons/favicon-32.png"
];
/* v2 (2026-12-14): 음성 가이드(보이스 가이드) 통합 — 캐시를 새로 받아 폰에 바로 반영 */

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    fetch(req)
      .then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(async () => {
        const hit = await caches.match(req, { ignoreSearch: true });
        if (hit) return hit;
        if (req.mode === "navigate") {
          const page = await caches.match("./index.html");
          if (page) return page;
        }
        return new Response("오프라인 상태예요. 연결되면 다시 열어 주세요.", {
          status: 503,
          headers: { "Content-Type": "text/plain; charset=utf-8" }
        });
      })
  );
});
