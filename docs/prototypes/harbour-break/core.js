// Rules of Harbour Break, shared by the page and bots.mjs. A round sea of N x N cells.
export const N = 104, RAD = 50, SPEED = 8.5, DT = 1 / 30;
export const BREAK = { warn: 5, maxWait: 25, wind: 5 }; // seconds
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const inside = (x, y) => (x - N / 2) ** 2 + (y - N / 2) ** 2 < RAD * RAD;
export const SEA = (() => { let n = 0; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) n += inside(x + .5, y + .5); return n; })();
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));

export function makeSea(seed, count = 6) {
  const r = rng(seed), land = new Uint8Array(N * N), wake = new Uint8Array(N * N), when = new Float32Array(N * N);
  const g = { land, wake, r, time: 0, boats: [], events: [] };
  const id = (x, y) => (y | 0) * N + (x | 0);
  g.at = (x, y) => x < 0 || y < 0 || x >= N || y >= N ? 0 : land[id(x, y)];
  g.spawn = b => {
    let x, y, q = 0; do { const a = r() * 6.283, d = Math.sqrt(r()) * (RAD - 9); x = N / 2 + Math.cos(a) * d; y = N / 2 + Math.sin(a) * d; q++; }
    while (q < 80 && g.boats.some(o => o !== b && o.alive && Math.hypot(o.x - x, o.y - y) < 17) || q < 60 && land[id(x, y)]);
    Object.assign(b, { x, y, a: r() * 6.283, to: null, trail: [], out: false, alive: true, plan: null, boost: 0, outAt: 0, hx: x, hy: y, area: 0 }); b.to = b.a;
    for (let j = -4; j <= 4; j++) for (let i = -4; i <= 4; i++) if (i * i + j * j < 18 && inside(x + i, y + j)) land[id(x + i, y + j)] = b.id;
    g.events.push({ k: 'spawn', b });
  };
  for (let i = 1; i <= count; i++) { const b = { id: i, alive: false, bot: i > 1, wild: .5 + r() * .8, kills: 0 }; g.boats.push(b); g.spawn(b); }
  g.kill = (b, by) => { if (!b.alive) return; b.alive = false; b.dead = g.time; for (let i = 0; i < land.length; i++) { if (land[i] === b.id) land[i] = 0; if (wake[i] === b.id) wake[i] = 0; } if (by && by !== b) by.kills++; g.events.push({ k: 'dead', b, by }); };
  g.capture = b => {
    const seen = new Uint8Array(N * N), q = [], me = b.id, wall = i => land[i] === me || wake[i] === me;
    for (let i = 0; i < N; i++) for (const c of [i, (N - 1) * N + i, i * N, i * N + N - 1]) if (!seen[c] && !wall(c)) { seen[c] = 1; q.push(c); }
    while (q.length) { const c = q.pop(), x = c % N; for (const n of [x ? c - 1 : -1, x < N - 1 ? c + 1 : -1, c - N, c + N]) if (n >= 0 && n < N * N && !seen[n] && !wall(n)) { seen[n] = 1; q.push(n); } }
    const got = []; for (let i = 0; i < N * N; i++) if (!seen[i] && land[i] !== me && inside(i % N + .5, (i / N | 0) + .5)) { land[i] = me; got.push(i); } for (let i = 0; i < N * N; i++) if (wake[i] === me) wake[i] = 0;
    g.events.push({ k: 'claim', b, got, trail: b.trail }); b.trail = []; b.out = false;
  };
  g.areas = () => { const n = new Array(count + 1).fill(0); for (const v of land) n[v]++; g.boats.forEach(b => b.area = n[b.id] / SEA); };
  const turn = 5.2;
  g.step = () => {
    g.time += DT;
    for (const b of g.boats) {
      if (!b.alive) { if (b.bot && g.time - b.dead > 3) g.spawn(b); continue; }
      if (b.auto || b.bot) think(b);
      const d = wrap(b.to - b.a); b.a += Math.max(-turn * DT, Math.min(turn * DT, d)); b.boost = Math.max(0, b.boost - DT);
      const v = SPEED * (b.boost ? 1.3 : 1) * DT; let nx = b.x + Math.cos(b.a) * v, ny = b.y + Math.sin(b.a) * v;
      if (!inside(nx, ny)) { const t = Math.atan2(ny - N / 2, nx - N / 2); nx = N / 2 + Math.cos(t) * (RAD - .4); ny = N / 2 + Math.sin(t) * (RAD - .4); const s = wrap(b.a - t) > 0 ? 1 : -1; b.a = t + s * 1.6; }
      b.x = nx; b.y = ny; const c = id(nx, ny), w = wake[c];
      if (w && w !== b.id) g.kill(g.boats[w - 1], b); else if (w === b.id && g.time - when[c] > .9) { g.kill(b, b); continue; }
      if (land[c] === b.id) { b.hx = nx; b.hy = ny; if (b.out) g.capture(b); }
      else { if (!b.out) { b.out = true; b.outAt = g.time; b.trail = [[b.hx, b.hy]]; } if (wake[c] !== b.id) { wake[c] = b.id; when[c] = g.time; } const l = b.trail.at(-1); if (Math.hypot(l[0] - nx, l[1] - ny) > .35) b.trail.push([nx, ny]); }
    }
    if ((g.tick = (g.tick || 0) + 1) % 15 === 0) g.areas();
  };
  // nearest rival boat to any part of this boat's wake, and nearest rival wake to this boat
  g.danger = b => { let m = 99; for (const o of g.boats) if (o !== b && o.alive) { m = Math.min(m, Math.hypot(o.x - b.x, o.y - b.y)); for (let k = 0; k < b.trail.length; k += 5) m = Math.min(m, Math.hypot(o.x - b.trail[k][0], o.y - b.trail[k][1])); } return m; };
  g.prey = b => { let m = 99, p = null; for (const o of g.boats) if (o !== b && o.alive && o.out) for (let k = 0; k < o.trail.length; k += 3) { const d = Math.hypot(o.trail[k][0] - b.x, o.trail[k][1] - b.y); if (d < m) { m = d; p = o.trail[k]; } } return [m, p]; };
  const nearestHome = b => { let m = 1e9, p = [b.hx, b.hy]; for (let i = 0; i < land.length; i += 3) if (land[i] === b.id) { const x = i % N + .5, y = (i / N | 0) + .5, d = (x - b.x) ** 2 + (y - b.y) ** 2; if (d < m) { m = d; p = [x, y]; } } return [Math.sqrt(m), p]; };
  function think(b) {
    b.n = (b.n || 0) + 1; if (b.n % 4) return;
    const [pd, pp] = g.prey(b), [hd, hp] = b.out ? nearestHome(b) : [0, [b.x, b.y]], dg = b.out ? g.danger(b) : 99;
    if (!b.plan) { const a = r() * 6.283, d = 5 + r() * 9 * b.wild + Math.sqrt(b.area * SEA) * .25, s = r() < .5 ? 1 : -1; b.plan = [[a, d], [a + s * .8, d * 1.05], [a + s * 1.5, d]].map(([t, q]) => { let x = b.x + Math.cos(t) * q - N / 2, y = b.y + Math.sin(t) * q - N / 2; const l = Math.hypot(x, y), m = Math.min(1, (RAD - 4) / l); return [N / 2 + x * m, N / 2 + y * m]; }); b.planAt = g.time; }
    if (!b.out && g.time - b.planAt > 9) { b.plan = null; return; }
    let goal; if (pd < 7 && pd < dg && hd < 14) goal = pp; else if (b.out && (dg < 3 + hd * .45 * (1.4 - b.wild * .4) || b.plan.length === 0)) goal = hp; else goal = b.plan[0];
    if (!goal) { b.plan = null; return; }
    if (goal === b.plan[0] && Math.hypot(goal[0] - b.x, goal[1] - b.y) < 2) b.plan.shift(); if (!b.out && b.plan.length === 0) b.plan = null; if (goal === hp && hd < 1.2) b.plan = null;
    let want = Math.atan2(goal[1] - b.y, goal[0] - b.x), best = want, bc = 1e9;
    for (const o of [0, .4, -.4, .8, -.8, 1.3, -1.3, 1.9, -1.9, 2.6, -2.6]) { const t = want + o; let c = Math.abs(o) + Math.abs(wrap(t - b.a)) * .25; for (let k = 1; k <= 5; k++) { const x = b.x + Math.cos(t) * k * .9, y = b.y + Math.sin(t) * k * .9; if (!inside(x, y)) c += 3 / k; else if (wake[id(x, y)] === b.id && g.time - when[id(x, y)] > .25) c += 14 / k; } if (c < bc) { bc = c; best = t; } }
    b.to = best;
  }
  g.areas(); return g;
}

// When does a break start? rule 'timer': a fixed time, wherever the player is. rule 'harbour': on the player's next return to their own land.
export function breakClock(every, rule) {
  const c = { due: every, state: 'sail', wait: 0, log: [] };
  c.step = (g, b) => {
    if (c.state === 'sail') { c.due -= DT; if (c.due <= 0) { c.state = 'due'; c.wait = 0; } return null; }
    c.wait += DT; const home = b.alive && !b.out;
    const go = rule === 'timer' ? c.wait >= BREAK.warn : (home && c.wait > .6) || c.wait >= BREAK.maxWait;
    if (!go) return null; const e = { out: b.out, danger: g.danger(b), prey: g.prey(b)[0], wait: c.wait, home }; c.log.push(e); c.state = 'sail'; c.due = every; return e;
  };
  return c;
}
