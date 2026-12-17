/* 마켓라이브 서비스워커 — 앱 셸 오프라인 캐시
 * 정책: 같은 출처 GET은 네트워크 우선(항상 최신 앱), 실패 시 캐시.
 *       아이콘·매니페스트 등 정적 자원은 캐시 우선.
 */
const VERSION = 'ml-v4.5.4.4';
const SHELL = [
  './',
  './index.html',
  './styles.css',
  './app.js',
  './data/calendar.json',
  './i18n.js',
  './i18n-data.js',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()).catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;      // 외부 시세 API는 건드리지 않음

  const isStatic = /\.(png|jpg|jpeg|svg|webp|ico|woff2?)$/i.test(url.pathname);
  if (isStatic) {
    e.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      }).catch(() => caches.match('./icons/icon-192.png')))
    );
    return;
  }

  e.respondWith(
    fetch(req, { cache: req.mode === 'navigate' ? 'no-cache' : 'default' })
      .then((res) => {
        const copy = res.clone();
        caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      })
      .catch(() => caches.match(req).then((hit) => hit || caches.match('./index.html')))
  );
});
