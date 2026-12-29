import { makeSea, breakClock, N, RAD, DT, BREAK, inside } from './core.js';
const $ = id => document.getElementById(id), cv = $('c'), x = cv.getContext('2d'), K = 8, GOAL = .3, EVERY = 25, AD = 3;
const COL = [null, ['#ff5d73', '#c23350'], ['#ffd23f', '#cf9a10'], ['#8b6cff', '#5b3fd0'], ['#7bd63f', '#4b9a1c'], ['#ff9d42', '#cc6a14'], ['#fff6e0', '#cdb98c']];
const NAMES = ['', 'You', 'Marlin', 'Otter', 'Puffin', 'Barnacle', 'Pelican'];
let g, clock, layers, rule = true, on = false, ad = 0, grace = 0, over = false, seed = 3, cam = { x: N / 2, y: N / 2 }, stats, ac, mute = false, drag = null, keys = new Set();
const mk = () => { const c = document.createElement('canvas'); c.width = c.height = N * K; return c.getContext('2d'); };
function tone(f, t = .15, v = .1, to = f) { if (!ac || mute) return; const o = ac.createOscillator(), q = ac.createGain(), n = ac.currentTime; o.type = 'triangle'; o.frequency.setValueAtTime(f, n); o.frequency.exponentialRampToValueAtTime(to, n + t); q.gain.setValueAtTime(v, n); q.gain.exponentialRampToValueAtTime(.001, n + t); o.connect(q).connect(ac.destination); o.start(); o.stop(n + t); }
function say(t) { const e = $('say'); e.className = ''; e.textContent = t; void e.offsetWidth; e.className = 'go'; }

// --- land is drawn once per claim, from the real curve of the wake
layers = Array.from({ length: 7 }, () => [mk(), mk()]);
function paint(id, shape) { for (let i = 1; i < 7; i++) layers[i].forEach((c, k) => { c.save(); c.globalCompositeOperation = i === id ? 'source-over' : 'destination-out'; c.fillStyle = c.strokeStyle = COL[id][k]; c.lineJoin = c.lineCap = 'round'; shape(c); c.restore(); }); }
function events() {
  for (const e of g.events) {
    const b = e.b;
    if (e.k === 'spawn') paint(b.id, c => { c.beginPath(); c.arc(b.x * K, b.y * K, 4.4 * K, 0, 7); c.fill(); }), b.home = [b.x, b.y];
    if (e.k === 'claim' && e.trail.length > 1) { paint(b.id, c => { c.beginPath(); e.trail.forEach((p, i) => c[i ? 'lineTo' : 'moveTo'](p[0] * K, p[1] * K)); c.lineTo(b.x * K, b.y * K); c.lineWidth = K * 1.7; c.stroke(); for (const i of e.got) { if (![1, -1, N, -N].every(d => g.land[i + d] === b.id)) continue; c.beginPath(); c.arc((i % N + .5) * K, ((i / N | 0) + .5) * K, K * .9, 0, 7); c.fill(); } });
      if (b.id === 1) { tone(420, .1); tone(630, .16, .1); if (e.got.length > 90) say('Land ahoy!'); } }
    if (e.k === 'dead') { layers[b.id].forEach(c => c.clearRect(0, 0, N * K, N * K)); if (b.id === 1) { tone(220, .5, .16, 60); setTimeout(() => finish(false, e.by === b ? 'You crossed your own wake.' : `${NAMES[e.by.id]} cut your wake.`), 600); } else if (e.by?.id === 1) { say(`${NAMES[b.id]} sunk!`); tone(300, .3, .14, 120); } }
  }
  g.events.length = 0;
}
function start() { ac ??= new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); layers.flat().forEach(c => c.clearRect(0, 0, N * K, N * K)); g = makeSea(++seed); events(); clock = breakClock(EVERY, rule ? 'harbour' : 'timer'); clock.due = 12; stats = { n: 0, cut: 0 }; over = false; ad = 0; grace = .8; cam = { x: g.boats[0].x, y: g.boats[0].y }; $('panel').hidden = true; $('hud').hidden = $('menu').hidden = false; on = true; say('Set sail'); }

// --- drawing
let W, H, D; function size() { D = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W * D; cv.height = H * D; } size(); addEventListener('resize', size);
function draw(now) {
  const z = Math.max(9, Math.min(W, H) / 36), X = v => (v - cam.x) * z + W / 2, Y = v => (v - cam.y) * z + H * .5; x.setTransform(D, 0, 0, D, 0, 0);
  x.fillStyle = '#0e9fb0'; x.fillRect(0, 0, W, H); x.fillStyle = '#17c3ce'; x.beginPath(); x.arc(X(N / 2), Y(N / 2), RAD * z, 0, 7); x.fill(); x.strokeStyle = '#f3ffff'; x.lineWidth = 5; x.setLineDash([16, 12]); x.stroke(); x.setLineDash([]);
  x.strokeStyle = '#52dde0'; x.lineWidth = 2.5; x.lineCap = 'round'; const s = 6, bob = Math.sin(now / 900) * .25;
  for (let j = Math.floor((cam.y - H / z / 2) / s); j <= (cam.y + H / z / 2) / s; j++) for (let i = Math.floor((cam.x - W / z / 2) / s) - 1; i <= (cam.x + W / z / 2) / s; i++) { const a = i * s + (j & 1) * 3 + bob, b = j * s; if (!inside(a, b)) continue; x.beginPath(); x.arc(X(a), Y(b), z * .5, .3, 2.8); x.arc(X(a + .95), Y(b), z * .5, 2.84, .3, true); x.stroke(); }
  const im = (c, dy) => x.drawImage(c.canvas, X(0), Y(0) + dy, N * z, N * z);
  for (let i = 1; i < 7; i++) im(layers[i][1], z * .55); for (let i = 1; i < 7; i++) im(layers[i][0], 0);
  for (const b of g.boats) if (b.alive && b.out && b.trail.length) { x.lineJoin = x.lineCap = 'round'; x.beginPath(); b.trail.forEach((p, i) => x[i ? 'lineTo' : 'moveTo'](X(p[0]), Y(p[1]))); x.lineTo(X(b.x), Y(b.y)); x.strokeStyle = '#f3ffffcc'; x.lineWidth = z * 1.25; x.stroke(); x.strokeStyle = COL[b.id][0]; x.globalAlpha = .75; x.lineWidth = z * .75; x.stroke(); x.globalAlpha = 1; }
  for (const b of g.boats) { if (b.home && b.alive && g.at(...b.home) === b.id) { const a = X(b.home[0]), t = Y(b.home[1]), q = z; x.fillStyle = '#073b4c30'; x.beginPath(); x.ellipse(a + q * .5, t + q * .15, q * 1.1, q * .4, 0, 0, 7); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.moveTo(a - q * .6, t); x.lineTo(a - q * .35, t - q * 2.3); x.lineTo(a + q * .35, t - q * 2.3); x.lineTo(a + q * .6, t); x.fill(); x.fillStyle = COL[b.id][1]; x.fillRect(a - q * .5, t - q * 1.3, q, q * .5); x.beginPath(); x.moveTo(a - q * .55, t - q * 2.3); x.lineTo(a, t - q * 3); x.lineTo(a + q * .55, t - q * 2.3); x.fill(); } }
  for (const b of g.boats) if (b.alive) { x.save(); x.translate(X(b.x), Y(b.y)); x.rotate(b.a); const q = z * .95; x.fillStyle = '#073b4c35'; x.beginPath(); x.ellipse(-q * .1, q * .3, q * 1.35, q * .75, 0, 0, 7); x.fill(); x.beginPath(); x.moveTo(q * 1.6, 0); x.quadraticCurveTo(q * .7, -q * .85, -q * 1.1, -q * .62); x.lineTo(-q * 1.1, q * .62); x.quadraticCurveTo(q * .7, q * .85, q * 1.6, 0); x.fillStyle = COL[b.id][1]; x.strokeStyle = '#073b4c'; x.lineWidth = 2; x.fill(); x.stroke();
    x.fillStyle = '#fff'; x.beginPath(); x.moveTo(q * .55, 0); x.quadraticCurveTo(-q * .1, -q * .5, -q * .15, -q * 1.15); x.quadraticCurveTo(-q * .85, 0, -q * .15, q * 1.15); x.quadraticCurveTo(-q * .1, q * .5, q * .55, 0); x.fill(); x.stroke(); if (b.boost) { x.strokeStyle = '#fff'; for (const o of [-.9, 0, .9]) { x.beginPath(); x.moveTo(-q * 1.6, o * q); x.lineTo(-q * (2.4 + Math.sin(now / 60 + o) * .3), o * q); x.stroke(); } } x.restore();
    x.font = '800 15px "Baloo 2",sans-serif'; x.textAlign = 'center'; x.lineWidth = 4; x.strokeStyle = '#073b4c'; x.fillStyle = '#fff'; x.strokeText(NAMES[b.id], X(b.x), Y(b.y) - z * 1.9); x.fillText(NAMES[b.id], X(b.x), Y(b.y) - z * 1.9); }
}
// --- loop
let last = performance.now(), acc = 0;
function steer() { const b = g.boats[0]; let kx = keys.has('ArrowRight') - keys.has('ArrowLeft') + keys.has('d') - keys.has('a'), ky = keys.has('ArrowDown') - keys.has('ArrowUp') + keys.has('s') - keys.has('w'); if (kx || ky) b.to = Math.atan2(ky, kx); }
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.06, (now - last) / 1000); last = now; const b = g.boats[0];
  if (on && ad > 0) { ad -= dt; $('ad').querySelector('.t i').style.transform = `scaleX(${Math.max(0, ad / AD)})`; if (ad <= 0) { $('ad').hidden = true; grace = 1; if (rule) { b.boost = BREAK.wind; say('Fair wind!'); } else say('Ready?'); } }
  else if (on && grace > 0) grace -= dt;
  else if (on || demo) { acc += dt; while (acc >= DT) { acc -= DT; if (on) steer(); g.step(); events(); if (on && b.alive) { const e = clock.step(g, b); if (e) { onBreak(e); break; } if (b.area >= GOAL) { finish(true); break; } } } }
  if (demo && !on && !over && b.alive) { b.auto = true; }
  if (b.alive) { cam.x += (b.x - cam.x) * .12; cam.y += (b.y - cam.y) * .12; } else if (demo) g.spawn(b);
  if (on) { $('goal').querySelector('i').style.width = `calc(${Math.min(100, b.area / GOAL * 100)}% - 8px)`; $('goal').querySelector('span').textContent = `${Math.round(b.area * 100)}% of the sea, goal ${GOAL * 100}%`;
    const c = $('chip'), d = clock.state === 'due'; c.className = d ? 'due' : ''; c.textContent = d ? rule ? 'Break when you reach your land' : `Break in ${Math.max(1, Math.ceil(BREAK.warn - clock.wait))}` : 'Next break in ' + Math.ceil(clock.due); }
  draw(now);
}
function onBreak(e) { stats.n++; if (e.out) stats.cut++; ad = AD; $('ad').hidden = false; $('adtext').textContent = e.out ? 'You were out at sea with your wake open.' : 'You were safe on your own land.'; }
// --- input: drag anywhere to steer; a mouse steers by pointing
cv.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY]; if (e.pointerType === 'mouse') point(e); });
addEventListener('pointermove', e => { if (!on) return; if (e.pointerType === 'mouse') return point(e); if (!drag) return; const dx = e.clientX - drag[0], dy = e.clientY - drag[1], l = Math.hypot(dx, dy); if (l > 10) { g.boats[0].to = Math.atan2(dy, dx); if (l > 46) drag = [e.clientX - dx / l * 46, e.clientY - dy / l * 46]; } });
const point = e => { if (on) g.boats[0].to = Math.atan2(e.clientY - H / 2, e.clientX - W / 2); };
addEventListener('pointerup', () => drag = null);
addEventListener('keydown', e => { keys.add(e.key); if (e.key.startsWith('Arrow') && on) e.preventDefault(); }); addEventListener('keyup', e => keys.delete(e.key));
// --- screens
let demo = false;
function panel(h, act) { $('card').innerHTML = h; $('panel').hidden = false; $('panel').scrollTop = 0; $('hud').hidden = $('menu').hidden = true; on = false; for (const k in act) $(k).onclick = act[k]; $('panel').className = act.b ? 'full' : ''; const t = $('tg'); if (t) t.onchange = () => rule = t.checked; }
const tg = () => `<label><input type="checkbox" id="tg" ${rule ? 'checked' : ''}><span>Harbour rule. Turn it off to feel a break on a fixed timer.</span></label>`;
function home() { demo = true; panel(`<h1>Harbour Break</h1><p>Sail out, draw a wake, come home to claim the land inside it. If someone cuts your wake, you sink. When a break is due, it waits until you are back on your own land.</p><div class="row"><button id="p">Set sail</button><button class="alt" id="w">Why this rule</button></div>${tg()}<p class="note">One new rule, imagined for Paper.io 2 by Voodoo. Code and art are mine; this is an independent prototype. Egecan Aktan</p>`, { p: go, w: why }); }
const go = () => { demo = false; start(); };
$('menu').onclick = () => { panel(`<h2>Anchored</h2><div class="row"><button id="c">Continue</button><button class="alt" id="r">New sea</button><button class="alt" id="m">${mute ? 'Sound on' : 'Sound off'}</button><button class="alt" id="w">Why this rule</button></div>${tg()}<p class="note">The rule changes on a new sea.</p>`, { c: () => { $('panel').hidden = true; $('hud').hidden = $('menu').hidden = false; grace = .8; on = true; }, r: go, m: () => { mute = !mute; $('menu').onclick(); }, w: why }); };
function finish(won, t = '') { if (over) return; over = true; const a = Math.round(g.boats[0].area * 100); if (won) [523, 659, 784].forEach((f, i) => setTimeout(() => tone(f, .3, .12), i * 110));
  panel(`<h2>${won ? 'The sea is yours' : 'Sunk'}</h2><p>${t} ${stats.n ? `${stats.n} ${stats.n === 1 ? 'break' : 'breaks'}, ${stats.cut ? `${stats.cut} in the middle of a trip` : 'none in the middle of a trip'}.` : 'No break came up this time.'}</p><div class="row"><button id="p">Sail again</button><button class="alt" id="w">Why this rule</button></div>${tg()}`, { p: go, w: why }); }
const DATA = [['Fixed timer', 58], ['Harbour rule', 0, 'e']];
function why() { panel(`<h2>Same breaks, better moment</h2><p>A Paper.io 2 player wrote on the App Store on 7 November 2026 that a break arrives just as they are about to beat someone. In this kind of game a player is only at risk while their trail is open. That makes the good moment easy to find: when they are home.</p><p>Share of breaks that landed in the middle of a trip, with bots at the helm:</p>${DATA.map(d => `<div class="cmp ${d[2] || ''}"><span>${d[0]}</span><i style="width:${d[1]}%"></i><b>${d[1]}%</b></div>`).join('')}<p class="note">My own sea and rules, simulated: 160 seas, 10 minutes each, a break due every 60 seconds. Zero is by design, so the wait was the thing to measure: half the breaks started within 0.9 seconds of being due, 95% within 4.1, the longest took 9.6. The number of breaks did not drop (1,412 against 1,281).</p><p>Five seconds of fair wind after the break gives a reason to come home. Live, I would test it against the current timing and watch ads per player, quits within a minute of a break, and day-one retention.</p><div class="row"><button id="b">Back</button></div><p class="note"><a href="https://egecan33.github.io/galios-den/play/" target="_blank" rel="noopener">Play my Unity game, Gabalio’s Den</a><br><a href="https://github.com/Egecan33" target="_blank" rel="noopener">github.com/Egecan33</a></p>`, { b: home }); }
document.addEventListener('visibilitychange', () => { if (document.hidden && on && !ad) $('menu').onclick(); });
g = makeSea(seed); events(); g.boats[0].auto = true; home(); requestAnimationFrame(frame);
window.__t = { get g() { return g; }, go, get stats() { return stats; }, get on() { return on; }, set rule(v) { rule = v; } };
