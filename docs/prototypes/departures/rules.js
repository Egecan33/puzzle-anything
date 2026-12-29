// Rules of Departures, shared by the page and bots.mjs.
export const GOODS = ['lemon', 'teapot', 'boot', 'umbrella', 'cactus', 'guitar', 'radio', 'fish', 'mushroom', 'balloon', 'gift', 'clock'];
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
// kinds: different goods, sets: how many threes, seconds: waiting time of each train
export const LEVELS = [
  { name: 'Morning post', cols: 2, shelves: 4, kinds: 4, sets: 6, trains: 2, wagons: 2, seconds: 50, free: 3, seed: 5 },
  { name: 'Market day', cols: 3, shelves: 6, kinds: 7, sets: 11, trains: 3, wagons: 2, seconds: 60, free: 4, seed: 11 },
  { name: 'Holiday rush', cols: 3, shelves: 9, kinds: 9, sets: 17, trains: 3, wagons: 3, seconds: 64, free: 5, seed: 21 },
  { name: 'Last train home', cols: 3, shelves: 9, kinds: 12, sets: 23, trains: 4, wagons: 3, seconds: 85, free: 5, seed: 34 },
];
export const clone = s => s.map(h => h.map(l => [...l]));
const empty = l => l.every(x => x == null);
// Move one item from the front of a shelf to an empty front slot. Returns what was cleared.
export function move(s, a, i, b, j) {
  const from = s[a]?.[0], to = s[b]?.[0]; if (!from || !to || a === b || from[i] == null || to[j] != null) return null;
  to[j] = from[i]; from[i] = null; const got = [];
  if (to.every(x => x === to[0])) { got.push(to[0]); s[b][0] = [null, null, null]; }
  for (const k of [a, b]) while (s[k].length > 1 && empty(s[k][0])) s[k].shift();
  return { got };
}
export const done = s => s.every(h => h.every(empty));
export function moves(s) { const m = [], seen = new Set();
  s.forEach((h, a) => h[0].forEach((x, i) => { if (x == null) return; s.forEach((g, b) => { if (a === b) return; const j = g[0].indexOf(null); if (j < 0) return;
    const key = a + '' + x + '>' + b; if (seen.has(key)) return; seen.add(key); m.push([a, i, b, j]); }); })); return m; }
// How a sensible player values a move. want = goods the train at the platform still needs.
export function value(s, [a, i, b], want = []) {
  const x = s[a][0][i], to = s[b][0].filter(v => v != null), src = s[a][0].filter(v => v != null), same = to.filter(v => v === x).length, w = want.includes(x) ? 1 : 0;
  if (same === 2) return 100 + 30 * w;
  const away = src.filter(v => v === x).length - 1; let v = 0;
  const onFront = s.reduce((n, h) => n + h[0].filter(q => q === x).length, 0);
  if (same === 1 && to.length === 1) v += onFront >= 3 ? 40 + 20 * w : 14; else if (same === 1) v += 2; else if (!to.length) v += 3; else v -= 6;
  if (src.length === 1 && s[a].length > 1) v += 16; else if (src.length === 1) v += 5;
  if (away === 1) v -= 34; if (src.length === 2 && src.filter(q => q !== x).length && s[a].length > 1) v += 5;
  return v;
}
export function autoplay(s, r, { noise = 5, max = 260, want = () => [], step } = {}) {
  s = clone(s); const order = [], path = []; let prev = null;
  for (let n = 0; n < max && !done(s); n++) {
    let best = null, bv = -1e9; const w = want();
    for (const m of moves(s)) { let v = value(s, m, w) + r() * noise; if (prev && m[0] === prev[2] && m[2] === prev[0]) v -= 40; if (v > bv) { bv = v; best = m; } }
    if (!best) break; const o = move(s, ...best); path.push(best); order.push(...o.got); prev = best; if (step?.(o.got) === false) break;
  }
  return { ok: done(s), order, path };
}
// Shuffle the goods, keep only a layout that a full play-through clears, and let the trains ask in that order.
export function build(L) {
  for (let t = 0; t < 4000; t++) {
    const r = rng(L.seed * 1000 + t), bag = []; for (let i = 0; i < L.sets; i++) bag.push(...Array(3).fill(GOODS[i % L.kinds]));
    for (let i = bag.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [bag[i], bag[j]] = [bag[j], bag[i]]; }
    const s = Array.from({ length: L.shelves }, () => [[null, null, null]]), slots = [];
    const front = L.shelves * 3 - L.free; let layer = 0, left = bag.length;
    while (left > 0) { const cells = []; for (let a = 0; a < L.shelves; a++) for (let i = 0; i < 3; i++) cells.push([a, i]);
      cells.sort(() => r() - .5); const n = Math.min(left, layer ? L.shelves * 3 : front); slots.push(cells.slice(0, n)); left -= n; layer++; }
    slots.forEach((cs, k) => cs.forEach(([a, i]) => { while (s[a].length <= k) s[a].push([null, null, null]); s[a][k][i] = bag.pop(); }));
    for (const h of s) for (let k = h.length - 1; k >= 0; k--) if (empty(h[k]) && h.length > 1) h.splice(k, 1);
    if (s.some(h => h.some(l => l[0] != null && l.every(x => x === l[0])))) continue;
    for (let q = 0; q < 6; q++) { const p = autoplay(s, rng(t * 31 + q)); if (!p.ok) continue;
      const orders = []; let k = 0; for (let n = 0; n < L.trains; n++) { orders.push(p.order.slice(k, k + L.wagons)); k += L.wagons + (n % 2); }
      return { shelves: s, orders, path: p.path, tries: t + 1 }; }
  }
  throw new Error('no clearable layout for ' + L.name);
}
