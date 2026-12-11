// Written by build.py. Network first, cached copy when offline.
const CACHE = "anatomy-e59fcb0a8f";
const FILES = ["./", "about.html", "assets/app.js", "assets/apple-touch-icon.png", "assets/art/hero.svg", "assets/art/unit-01.svg", "assets/art/unit-02.svg", "assets/art/unit-03.svg", "assets/art/unit-04.svg", "assets/art/unit-05.svg", "assets/art/unit-06.svg", "assets/art/unit-07.svg", "assets/art/unit-08.svg", "assets/art/unit-09.svg", "assets/art/unit-10.svg", "assets/art/yoga-bridge.svg", "assets/art/yoga-child.svg", "assets/art/yoga-cobra.svg", "assets/art/yoga-dog.svg", "assets/art/yoga-fold.svg", "assets/art/yoga-mountain.svg", "assets/art/yoga-rest.svg", "assets/art/yoga-tree.svg", "assets/art/yoga-twist.svg", "assets/art/yoga-warrior.svg", "assets/data.js", "assets/icon-192.png", "assets/icon-512.png", "assets/icon-maskable.png", "assets/share.png", "assets/skeleton.css", "assets/style.css", "explorations.html", "index.html", "manifest.webmanifest", "practice.html", "questions.html", "start.html", "units/lesson-01-1.html", "units/lesson-01-2.html", "units/lesson-01-3.html", "units/lesson-02-1.html", "units/lesson-02-2.html", "units/lesson-02-3.html", "units/lesson-03-1.html", "units/lesson-03-2.html", "units/lesson-03-3.html", "units/lesson-04-1.html", "units/lesson-04-2.html", "units/lesson-04-3.html", "units/lesson-05-1.html", "units/lesson-05-2.html", "units/lesson-05-3.html", "units/lesson-06-1.html", "units/lesson-06-2.html", "units/lesson-06-3.html", "units/lesson-07-1.html", "units/lesson-07-2.html", "units/lesson-07-3.html", "units/lesson-08-1.html", "units/lesson-08-2.html", "units/lesson-08-3.html", "units/lesson-09-1.html", "units/lesson-09-2.html", "units/lesson-09-3.html", "units/lesson-10-1.html", "units/lesson-10-2.html", "units/lesson-10-3.html", "units/unit-01.html", "units/unit-02.html", "units/unit-03.html", "units/unit-04.html", "units/unit-05.html", "units/unit-06.html", "units/unit-07.html", "units/unit-08.html", "units/unit-09.html", "units/unit-10.html", "yoga.html"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys()
  .then(keys => Promise.all(keys.filter(k => k.startsWith("anatomy-") && k !== CACHE).map(k => caches.delete(k))))
  .then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request, { cache: "no-cache" }).then(response => {
    if (response.ok) { const copy = response.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
    return response;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
