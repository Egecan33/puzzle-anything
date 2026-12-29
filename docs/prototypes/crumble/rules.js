// Rules of Crumble, shared by the page and bots.mjs. A 7 x 7 match board; every matched sweet is thrown at the biscuit gate.
export const S = 7, KINDS = 5, MOVES = 16;
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const matches = g => { const hit = new Map(); const line = (i, d, room) => { if (!g[i]) return; let n = 1; while (n < room && g[i + d * n] === g[i]) n++; if (n > 2) for (let k = 0; k < n; k++) hit.set(i + d * k, Math.max(hit.get(i + d * k) || 0, n)); };
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = y * S + x; if (!x || g[i - 1] !== g[i]) line(i, 1, S - x); if (!y || g[i - S] !== g[i]) line(i, S, S - y); } return hit; };
export const near = (a, b) => Math.abs(a % S - b % S) + Math.abs((a / S | 0) - (b / S | 0)) === 1;
export const swap = (g, a, b) => { const t = g.slice(); [t[a], t[b]] = [t[b], t[a]]; return t; };
export const legal = g => { const out = []; for (let i = 0; i < S * S; i++) for (const j of [i % S < S - 1 ? i + 1 : -1, i + S < S * S ? i + S : -1]) if (j > 0 && g[i] !== g[j]) { const m = matches(swap(g, i, j)); if (m.size) out.push([i, j, m.size]); } return out; };
export const board = r => { for (;;) { const g = []; for (let i = 0; i < S * S; i++) { let k; do k = 1 + (r() * KINDS | 0); while (i % S > 1 && g[i - 1] === k && g[i - 2] === k || i >= 2 * S && g[i - S] === k && g[i - 2 * S] === k); g.push(k); } if (legal(g).length > 2) return g; } };
// damage of one wave: a sweet each, more for lines of four and five, more for later waves
export const damage = (hit, wave) => { let d = 0; for (const n of hit.values()) d += n > 4 ? 3 : n > 3 ? 2 : 1; return d + wave * 2; };
// clear the hits, let sweets fall, fill from the top. from[i]: how many rows the sweet now at i fell
export const settle = (g, hit, r) => { const t = g.slice(), from = new Array(S * S).fill(0); for (let x = 0; x < S; x++) { let w = S - 1; for (let y = S - 1; y >= 0; y--) { const i = y * S + x; if (hit.has(i)) continue; t[w * S + x] = g[i]; from[w * S + x] = w - y; w--; } for (let y = w; y >= 0; y--) { t[y * S + x] = 1 + (r() * KINDS | 0); from[y * S + x] = w + 1; } } return [t, from]; };
export function turn(g, a, b, r) { let t = swap(g, a, b), dmg = 0, wave = 0; for (;;) { const h = matches(t); if (!h.size) break; dmg += damage(h, wave++); [t] = settle(t, h, r); } if (legal(t).length < 1) t = board(r); return [t, dmg]; }
export const KEEP = .25; // share of a lost try's damage that stays as cracks
export const cracks = (old, dealt, rule) => rule ? old + Math.round(dealt * KEEP) : 0;
