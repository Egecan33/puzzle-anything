// Rules of Second Bloom, shared by the page and bots.mjs. A vase holds four drops, listed from the bottom up.
export const CAP = 4;
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const run = v => { let n = 0; for (let i = v.length - 1; i >= 0 && v[i] === v.at(-1); i--) n++; return n; };
export const full = v => v.length === CAP && run(v) === CAP;
export const won = s => s.every(v => !v.length || full(v));
export const amount = (s, a, b) => { if (a === b || !s[a].length || full(s[a]) || s[b].length === CAP || s[b].length && s[b].at(-1) !== s[a].at(-1)) return 0; return Math.min(run(s[a]), CAP - s[b].length); };
export const pour = (s, a, b) => { const n = amount(s, a, b), t = s.map(v => v.slice()); for (let i = 0; i < n; i++) t[b].push(t[a].pop()); return t; };
// pours that change something: moving a single-colour vase into an empty one does not
export const moves = s => { const out = []; let seen = false; for (let a = 0; a < s.length; a++) for (let b = 0; b < s.length; b++) { if (!amount(s, a, b)) continue; if (!s[b].length) { if (run(s[a]) === s[a].length) continue; if (s.findIndex(v => !v.length) !== b) continue; } out.push([a, b]); } return out; };
const key = s => s.map(v => v.join('')).sort().join('|');
// can this state still be won? null means the search gave up
export function solvable(s, memo = new Map(), limit = 60000) {
  const st = [s], seen = new Set([key(s)]); let n = 0;
  while (st.length) { const c = st.pop(); if (won(c)) return true; const k = key(c); if (memo.get(k) === true) return true; if (memo.get(k) === false) continue; if (++n > limit) return null;
    for (const [a, b] of moves(c)) { const t = pour(c, a, b), q = key(t); if (!seen.has(q)) { seen.add(q); st.push(t); } } }
  for (const k of seen) memo.set(k, false); return false;
}
export function deal(colors, seed, empty = 2) { const r = rng(seed); for (;;) { const d = []; for (let c = 1; c <= colors; c++) for (let i = 0; i < CAP; i++) d.push(c); for (let i = d.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [d[i], d[j]] = [d[j], d[i]]; } const s = Array.from({ length: colors }, (_, i) => d.slice(i * CAP, i * CAP + CAP)).concat(Array.from({ length: empty }, () => [])); if (!s.some(full) && solvable(s) === true) return s; } }
// the last state in the history that could still be won
export const turning = (hist, memo) => { for (let i = hist.length - 1; i >= 0; i--) if (solvable(hist[i], memo) === true) return i; return 0; };
