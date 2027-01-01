/* Samodejno ustvarjeno ob gradnji (vite.config.ts). */
const CACHE = "jezkov-kviz-fe7955c2a16f";
const FILES = ["./","./apple-touch-icon.png","./assets/index-Bs2_tlOJ.css","./assets/index-CiFVo7SO.js","./assets/nunito-latin-800-normal-D-J0wlBY.woff","./assets/nunito-latin-800-normal-Dz8SOQK_.woff2","./assets/nunito-latin-900-normal-BVB1fGs6.woff2","./assets/nunito-latin-900-normal-CVn49sIn.woff","./assets/nunito-latin-ext-800-normal-CDcxIxx8.woff","./assets/nunito-latin-ext-800-normal-CtU8tJOV.woff2","./assets/nunito-latin-ext-900-normal-CTBZd6bf.woff","./assets/nunito-latin-ext-900-normal-Dllsvgjo.woff2","./druzina.enc","./icon-192.png","./icon-512.png","./icon-maskable-512.png","./icon.svg","./index.html","./manifest.webmanifest"];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('jezkov-kviz-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== self.location.origin) return;
  e.respondWith(caches.match(r, { ignoreSearch: true, ignoreVary: true }).then((hit) => hit || (r.mode === 'navigate' ? caches.match('./index.html') : fetch(r))));
});
