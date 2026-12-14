window.__fastAI = true; window.__rbWait = 6000; window.__awayMax = 8000;
const K = 'mockdb:';
const snap = (p) => { const v = localStorage.getItem(K + p); return { exists: v !== null, data: () => JSON.parse(v) }; };
const subs = {};
window.addEventListener('storage', (e) => { if (!e.key || !e.key.startsWith(K)) return; const p = e.key.slice(K.length); (subs[p] || []).forEach((f) => f(snap(p))); });
const notify = (p) => (subs[p] || []).forEach((f) => setTimeout(() => f(snap(p)), 0));
const db = { doc: (p) => ({
  get: async () => snap(p),
  set: async (v) => { localStorage.setItem(K + p, JSON.stringify(v)); notify(p); },
  update: async (v) => { const o = JSON.parse(localStorage.getItem(K + p) || '{}'); Object.assign(o, v); localStorage.setItem(K + p, JSON.stringify(o)); notify(p); },
  delete: async () => { localStorage.removeItem(K + p); notify(p); },
  onSnapshot: (f) => { (subs[p] = subs[p] || []).push(f); setTimeout(() => f(snap(p)), 0); return () => { subs[p] = subs[p].filter((x) => x !== f); }; },
}) };
window.__mockNet = { db, uid: 'u' + Math.random().toString(36).slice(2, 8), live: true };
window.__liveSuffix = Math.random().toString(36).slice(2, 6);
