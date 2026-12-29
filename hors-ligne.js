// Garde Wakame sur l'appareil : elle s'ouvre sans réseau. Une nouvelle version se charge derrière et sert au lancement suivant.
const NOM = 'wakame-c33d1cb4e51f', TOUT = ['./', 'wakame.webmanifest', 'icone-180.png', 'icone-192.png', 'icone-512.png'];
addEventListener('install', e => e.waitUntil(caches.open(NOM).then(c => c.addAll(TOUT.map(u => new Request(u, { cache: 'reload' })))).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('wakame-') && n !== NOM).map(n => caches.delete(n)))).then(() => clients.claim())));
addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(registration.scope)) return;
  e.respondWith(caches.open(NOM).then(c => c.match(e.request.mode === 'navigate' ? './' : e.request, { ignoreSearch: true })).then(r => r || fetch(e.request)));
});
