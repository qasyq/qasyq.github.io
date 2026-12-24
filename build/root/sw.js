importScripts('https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js');
const V = 'qasyq-portal-v6';
const B = '{{BASE}}';
const SHELL = [B + '/', B + '/manifest.webmanifest', B + '/icon-192.png', B + '/i18n.js', B + '/i18n/kk.json', B + '/kb/', B + '/kb/assets/style.css', B + '/kb/assets/qasyq-logo.svg', B + '/bank/', B + '/rotation/'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).catch(() => {}).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(Promise.all([
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))),
  self.clients.claim()
])));
const put = (req, res) => { if (res && res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(req, c)); } return res; };
const fresh = r => fetch(r, {cache: 'no-cache'}).then(res => put(r, res));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || !u.pathname.startsWith(B + '/')) return;
  // PDF не трогаем: на iPhone в установленном приложении PDF через service worker зависает (запросы по частям)
  if (/\.pdf$/i.test(u.pathname) || r.headers.has('range')) return;
  // словарь и скрипты портала: сразу из кэша, свежую версию докачиваем в фоне
  if (/\/i18n\/kk\.json$|\/i18n\.js$/.test(u.pathname)) {
    e.respondWith(caches.match(r, {ignoreSearch: true}).then(c => { const n = fresh(r).catch(() => c); if (c) e.waitUntil(n); return c || n; }));
    return;
  }
  // страницы и данные: сеть, но не дольше 1,5 с — иначе сохранённая копия (сеть обновит её в фоне)
  if (r.mode === 'navigate' || r.destination === 'document' || /\.(json|html)$|\/$/.test(u.pathname)) {
    const net = fresh(r);
    e.waitUntil(net.catch(() => {}));
    e.respondWith(caches.match(r, {ignoreSearch: true}).then(c => {
      if (!c) return net.catch(() => caches.match(B + '/'));
      const slow = new Promise(ok => setTimeout(() => ok(c), 1500));
      return Promise.race([net.catch(() => c), slow]);
    }));
    return;
  }
  // PDF, картинки, стили: из кэша, параллельно обновляем
  e.respondWith(caches.match(r).then(c => {
    const net = fetch(r).then(res => put(r, res)).catch(() => c);
    return c || net;
  }));
});
