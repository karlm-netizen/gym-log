// Gym-Log Service Worker — Netz zuerst (Updates erreichen den Nutzer sofort),
// Cache nur als Offline-Rückfall. Assets einzeln cachen, damit eine fehlende
// Datei nicht die ganze Offline-Funktion killt (Lektion aus Dranbleiben).
const CACHE = 'gymlog-v0.163';
/* ⚠️ Was hier fehlt, gibt es ohne Netz nicht. Die Pruefung "Alles Nachgeladene steht
   in der Vorlade-Liste" haelt die Liste gegen index.html. (v0.133: zxing.min.js ist mit
   dem Barcode-Scanner raus.) */
const ASSETS = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-180.png',
  './icon-maskable-192.png', './icon-maskable-512.png', './icon.svg',
  './brock.png',
  './brock-1.png', './brock-2.png', './brock-3.png', './brock-4.png', './brock-5.png',
  './brock-6.png', './brock-7.png', './brock-8.png', './brock-9.png'];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      // v0.151: cache:'reload' -- sonst legte der neue Service Worker die ALTE Seite aus dem Browser-Cache ab.
      .then(c => Promise.all(ASSETS.map(a => c.add(new Request(a, {cache: 'reload'})).catch(() => {}))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* 🔴 NUR die eigene Seite. Gefunden beim Durchsehen am 27.08.2026 -- vorher lief JEDE
   GET-Anfrage hier durch, also auch die an Supabase. Das hatte zwei Folgen, und die zweite
   ist die schlimmere:

   1. **Die Trainingsdaten und alle Problemmeldungen lagen im Cache.** `gymlog_data?select=data`
      ist eine GET-Anfrage -- die Antwort mit dem kompletten Datenblock wurde hier abgelegt und
      blieb liegen. Auch nach dem Abmelden, denn das raeumt `localStorage` auf, nicht den Cache.

   2. **Ohne Netz log der Abgleich sich selbst an.** `cloudPull()` unterscheidet ausdruecklich
      "kein Netz" von "Konto ist leer" -- und zwar daran, ob die Anfrage durchgeht. Mit einer
      gecachten Antwort ging sie IMMER durch, mit einem alten Stand aus dem Cache. Die App hat
      dann offline gegen eine veraltete Cloud zusammengefuehrt, statt den oertlichen Stand
      gelten zu lassen. Genau diesen Fall beschreibt der Kommentar in `cloudSyncStart()` als
      den Datenverlust vom 24.08.2026.

   ⚠️ Fremde Adressen werden jetzt gar nicht angefasst -- ohne `respondWith` macht der
   Browser seine Sache selbst. Das gilt auch fuer Google (Foto-Schaetzung) und die
   Lebensmittel-Datenbank.                                                                */
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  let u;
  try { u = new URL(e.request.url); } catch (x) { return; }
  if (u.origin !== self.location.origin) return;     // Supabase, Google, Barcode-Datenbank
  /* v0.151 (Karl: „bei der iphone version auf dem pc dauert es echt lange"): am Browser-Cache vorbei beim Server
     nachfragen. GitHub Pages schickt max-age=600, und fetch(e.request) nahm bis zu 10 Minuten lang die alte Seite aus
     dem Browser-Cache -- „Netz zuerst" war fuer die Seite selbst also gar nicht Netz. 'no-cache' fragt jedes Mal nach
     (ETag; ist nichts neu, antwortet der Server kurz mit 304). Seitenaufrufe (mode 'navigate') lassen sich nicht mit
     Optionen neu bauen, darum dort die Adresse. */
  const netz = e.request.mode === 'navigate'
    ? fetch(e.request.url, {cache: 'no-cache', credentials: 'same-origin'})
    : fetch(e.request, {cache: 'no-cache'});
  e.respondWith(
    netz
      .then(r => { const cp = r.clone(); caches.open(CACHE).then(c => c.put(e.request, cp)); return r; })
      .catch(() => caches.match(e.request).then(m => m || caches.match('./index.html')))
  );
});
