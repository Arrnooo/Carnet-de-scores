/* Service worker : met l'application en cache pour l'utiliser hors ligne.
   Changer VERSION à chaque nouvelle version de l'application. */
const VERSION = 'carnet-1.5.2';
const FICHIERS = ['./', 'index.html', 'manifest.webmanifest', 'icons/icone-192.png', 'icons/icone-512.png', 'icons/icone-maskable-512.png', 'icons/apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FICHIERS)));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return; /* serveur de synchro, bibliothèque : jamais en cache */
  e.respondWith(
    caches.match(r, { ignoreSearch: true }).then(c => c || fetch(r)).catch(() => caches.match('index.html'))
  );
});
