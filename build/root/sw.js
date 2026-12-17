importScripts('https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js');
const V = 'qasyq-portal-v3';
const B = '{{BASE}}';
const SHELL = [B + '/', B + '/manifest.webmanifest', B + '/icon-192.png', B + '/kb/', B + '/kb/assets/style.css', B + '/kb/assets/qasyq-logo.svg', B + '/bank/', B + '/rotation/'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).catch(() => {}).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(Promise.all([
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))),
  self.clients.claim()
])));
const put = (req, res) => { if (res && res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(req, c)); } return res; };
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || !u.pathname.startsWith(B + '/')) return;
  // страницы и данные: сначала сеть (всегда свежее), без сети — из кэша
  if (r.mode === 'navigate' || r.destination === 'document' || /\.(json|html)$|\/$/.test(u.pathname)) {
    e.respondWith(fetch(r, {cache: 'no-cache'}).then(res => put(r, res)).catch(() => caches.match(r, {ignoreSearch: true}).then(c => c || caches.match(B + '/'))));
    return;
  }
  // PDF, картинки, стили: из кэша, параллельно обновляем
  e.respondWith(caches.match(r).then(c => {
    const net = fetch(r).then(res => put(r, res)).catch(() => c);
    return c || net;
  }));
});
