import { LEVELS, build, move, clone, done } from './rules.js';
import { svg } from './goods.js';
const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const HOLD = 20, built = {};
let L, B, s, past, sel, idx = 1, rule = true, on = false, ti, need, load, at, clock, holds, full, over, leaving, stock, mute = false, ac;
const loco = `<svg class="loco" viewBox="0 0 86 80"><path d="M6 12H42V60H6Z" fill="#ff4a32" stroke="#2a1a4a" stroke-width="2"/><path d="M13 20H34V36H13Z" fill="#fff7fb" stroke="#2a1a4a" stroke-width="2"/><path d="M42 32H72C82 32 84 60 80 60H42Z" fill="#ff4a32" stroke="#2a1a4a" stroke-width="2"/><path d="M58 32V14H70V32Z" fill="#2a1a4a"/><path d="M2 6H46V13H2Z" fill="#2a1a4a"/><path d="M52 33V60M62 33V60" stroke="#2a1a4a" stroke-width="2"/><circle cx="18" cy="67" r="11" fill="#2a1a4a"/><circle cx="18" cy="67" r="4" fill="#fff"/><circle cx="46" cy="69" r="9" fill="#2a1a4a"/><circle cx="46" cy="69" r="3" fill="#fff"/><circle cx="69" cy="69" r="9" fill="#2a1a4a"/><circle cx="69" cy="69" r="3" fill="#fff"/></svg>`;
const wagon = (g, f) => `<div class="wag ${f ? 'full' : ''}" data-g="${f ? '' : g}"><span>${svg(g, 34)}</span></div>`;
function tone(f, t = .12, v = .12, type = 'triangle', d = 0) { if (!ac || mute) return; const o = ac.createOscillator(), g = ac.createGain(), n = ac.currentTime + d; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.001, n + t); o.connect(g).connect(ac.destination); o.start(n); o.stop(n + t); }
const whistle = () => { tone(740, .5, .07, 'square'); tone(932, .5, .06, 'square'); };

function start(i) {
  ac ??= new (window.AudioContext || window.webkitAudioContext)(); ac.resume();
  idx = i; L = LEVELS[i]; B = built[i] ??= build(L); s = clone(B.shelves); past = []; sel = null; ti = 0; clock = 0; full = 0; holds = 1; over = false; leaving = false; stock = [];
  arrive(); $('name').textContent = L.name; $('panel').hidden = true; on = true; board(); whistle();
}
function arrive() { need = B.orders[ti]?.map(g => { const k = stock.indexOf(g); if (k >= 0) stock.splice(k, 1); return { g, f: k >= 0 }; }) ?? []; at = clock; train(); if (need.length && need.every(w => w.f)) setTimeout(() => depart(true), 700); if (rule && need.length && !calm) $('train').animate([{ transform: 'translateX(-420px)' }, { transform: 'none' }], { duration: 650, easing: 'cubic-bezier(.2,.8,.3,1)' }); }
function train() { $('train').innerHTML = need.map(w => wagon(w.g, w.f)).join('') + (need.length ? loco : ''); score(); }
function score() { $('score').textContent = rule ? `${full} of ${L.trains} trains full` : ''; $('hold').disabled = !holds || (rule && !need.length); $('hold').textContent = rule ? (holds ? `Hold the train +${HOLD}s` : 'No holds left') : (holds ? `Add ${HOLD}s` : 'No extra time left'); $('undo').disabled = !past.length; }
function depart(ok) {
  if (leaving) return; leaving = true; if (ok) { full++; [523, 659, 784].forEach((f, i) => tone(f, .2, .12, 'triangle', i * .08)); } whistle(); score();
  const next = () => { leaving = false; ti++; arrive(); }; if (calm) return next();
  const a = $('train').animate([{ transform: 'none' }, { transform: 'translateX(620px)' }], { duration: 800, delay: ok ? 350 : 0, easing: 'cubic-bezier(.6,0,.9,.6)' }); a.onfinish = () => on || !over ? next() : 0;
}
function board() {
  const b = $('board'); b.style.gridTemplateColumns = `repeat(${L.cols},1fr)`; b.style.gridAutoRows = `minmax(62px,${L.cols > 2 ? 88 : 104}px)`;
  b.innerHTML = s.map((h, a) => `<div class="shelf" data-a="${a}">${h[1] ? `<div class="back">${h[1].map(g => `<div>${g ? svg(g) : ''}</div>`).join('')}</div>` : ''}${h[0].map((g, i) => `<div class="slot ${sel && sel[0] === a && sel[1] === i ? 'sel' : ''}" data-a="${a}" data-i="${i}" role="button" tabindex="0" aria-label="${g ?? 'empty'}">${g ? svg(g) : ''}</div>`).join('')}${h.length > 2 ? `<b class="more">+${h.length - 1}</b>` : ''}</div>`).join('');
}
function put(a, i, b) {
  const row = s[b][0], j = row.indexOf(null); if (a === b || j < 0) return false;
  const keep = clone(s), o = move(s, a, i, b, j); if (!o) return false; past.push(keep); sel = null; tone(320, .06);
  if (o.got.length) { past = []; const box = document.querySelector(`.shelf[data-a="${b}"]`).getBoundingClientRect(); sent(o.got[0], box); }
  board(); if (o.got.length) document.querySelector(`.shelf[data-a="${b}"]`).classList.add('pop'); score();
  if (done(s)) setTimeout(() => finish(true), 900); return true;
}
function sent(g, box) {
  [523, 659].forEach((f, i) => tone(f, .14, .12, 'triangle', i * .07));
  const w = rule && !leaving && need.find(w => w.g === g && !w.f); if (!w) { stock.push(g); return; } // kept on the platform for a later train
  const el = $('train').querySelector(`[data-g="${g}"]`), to = el.getBoundingClientRect(); w.f = true;
  if (!calm) for (let k = 0; k < 3; k++) { const f = document.createElement('div'); f.className = 'fly'; f.innerHTML = svg(g, 44); f.style.cssText = `left:${box.left + k * box.width / 3}px;top:${box.top + 10}px;transition-delay:${k * 50}ms`; document.body.append(f); f.offsetWidth; f.style.transform = `translate(${to.left + 16 - box.left - k * box.width / 3}px,${to.top - box.top}px) scale(.6)`; setTimeout(() => f.remove(), 620); }
  setTimeout(() => { train(); if (need.every(w => w.f)) depart(true); }, calm ? 0 : 520);
}
// --- pointer: tap an item then a shelf, or drag it there
let drag = null;
$('board').addEventListener('pointerdown', e => { const el = e.target.closest('.slot'), sh = e.target.closest('.shelf'); if (!on || !sh) return; const a = +sh.dataset.a, i = el ? +el.dataset.i : -1;
  if (sel && a !== sel[0] && s[a][0].includes(null)) { put(sel[0], sel[1], a); return; }
  if (el && s[a][0][i]) { const same = sel && sel[0] === a && sel[1] === i; sel = same ? null : [a, i]; board(); if (!same) { tone(440, .05); drag = { a, i, x: e.clientX, y: e.clientY, g: s[a][0][i] }; } } });
addEventListener('pointermove', e => { if (!drag) return; if (!drag.el && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 9) { drag.el = document.createElement('div'); drag.el.id = 'ghost'; drag.el.innerHTML = svg(drag.g, 48); document.body.append(drag.el); }
  if (drag.el) { drag.el.style.left = e.clientX + 'px'; drag.el.style.top = e.clientY + 'px'; } });
addEventListener('pointerup', e => { if (!drag) return; const d = drag; drag = null; if (!d.el) return; d.el.remove(); const sh = document.elementFromPoint(e.clientX, e.clientY)?.closest?.('.shelf'); if (!sh || !on || !put(d.a, d.i, +sh.dataset.a)) { sel = null; board(); } });
addEventListener('pointercancel', () => { drag?.el?.remove(); drag = null; });
$('board').addEventListener('keydown', e => { if (e.key !== 'Enter' && e.key !== ' ') return; const el = e.target.closest('.slot'); if (!el) return; e.preventDefault(); const a = +el.dataset.a, i = +el.dataset.i; if (sel && a !== sel[0]) put(sel[0], sel[1], a); else if (s[a][0][i]) { sel = [a, i]; board(); } document.querySelector(`.slot[data-a="${a}"][data-i="${i}"]`)?.focus(); });
$('undo').onclick = () => { if (past.length) { s = past.pop(); sel = null; board(); score(); } };
$('hold').onclick = () => { if (holds) { holds--; at += HOLD; score(); tone(600, .2); } };
$('menu').onclick = menu;
// --- time
let last = performance.now();
function tick(now) { requestAnimationFrame(tick); const dt = Math.min(.1, (now - last) / 1000); last = now; if (!on) return; if (!leaving) clock += dt;
  const tot = rule ? L.seconds : L.seconds * L.trains, left = tot - (clock - at), some = !rule || need.length;
  $('wait').style.visibility = some ? '' : 'hidden'; $('lab').textContent = rule ? `Leaves in ${Math.max(0, Math.ceil(left))}` : `Time ${Math.floor(Math.max(0, left) / 60)}:${String(Math.ceil(Math.max(0, left)) % 60).padStart(2, 0)}`;
  $('bar').firstChild.style.transform = `scaleX(${Math.max(0, Math.min(1, left / tot))})`; $('bar').className = left < 10 ? 'low' : ''; $('train').style.visibility = rule ? '' : 'hidden';
  if (left <= 0 && !leaving && !done(s)) { if (!rule) finish(false); else if (need.length && !need.every(w => w.f)) depart(false); } }
// --- panels
function panel(h, act) { $('panel').innerHTML = h; $('panel').hidden = false; on = false; for (const k in act) { const b = $('panel').querySelector('#' + k); if (b) b.onclick = act[k]; } const t = $('panel').querySelector('#tg'); if (t) t.onchange = () => rule = t.checked; }
const poster = `<div id="poster"><div class="t">${wagon('lemon')}${wagon('radio', 1)}${loco}</div></div>`, tg = () => `<label><input type="checkbox" id="tg" ${rule ? 'checked' : ''}><span>Trains. Turn it off to play the same shelves against one clock.</span></label>`;
function home() { panel(`${poster}<h1>Departures</h1><p>Put three of a kind on one shelf to clear them. Trains wait for the goods on their wagons and leave on their own time. A late order costs you a train, and the level goes on.</p><div class="row"><button id="p">Play</button><button class="alt" id="w">Why this rule</button></div>${tg()}<p class="note">One new rule, imagined for Sort Express! by Circle Games. Code and art are mine; this is an independent prototype. Egecan Aktan</p>`, { p: () => start(0), w: why }); }
function menu() { panel(`${poster}<h2>${L.name}</h2><div class="row"><button id="c">Continue</button><button class="alt" id="r">Restart</button><button class="alt" id="m">${mute ? 'Sound on' : 'Sound off'}</button><button class="alt" id="w">Why this rule</button></div><div class="row">${LEVELS.map((x, i) => `<button class="alt" id="l${i}">${i + 1}</button>`).join('')}</div>${tg()}<p class="note">The rule changes when a level starts.</p>`,
  { c: () => { if (rule !== was) return start(idx); $('panel').hidden = true; on = true; }, r: () => start(idx), m: () => { mute = !mute; menu(); }, w: why, ...Object.fromEntries(LEVELS.map((_, i) => ['l' + i, () => start(i)])) }); const was = rule; }
function finish(ok) { if (over) return; over = true; const end = idx === LEVELS.length - 1;
  if (ok) [523, 659, 784, 1046].forEach((f, i) => tone(f, .3, .13, 'triangle', i * .1));
  panel(`${poster}<h2>${ok ? 'Shelves clear' : 'Out of time'}</h2><p>${!ok ? 'With one clock, everything you sorted is gone. Turn the trains on and try the same shelves.' : rule ? `${full} of ${L.trains} trains left full, in ${Math.round(clock)} seconds.` : `Cleared with ${Math.max(0, Math.round(L.seconds * L.trains - clock))} seconds to spare.`}</p><div class="row"><button id="n">${ok ? (end ? 'Play again' : 'Next level') : 'Try again'}</button>${ok ? '<button class="alt" id="r">Same shelves</button>' : ''}<button class="alt" id="w">Why this rule</button></div>${tg()}`, { n: () => start(ok ? (end ? 0 : idx + 1) : idx), r: () => start(idx), w: why }); }
const DATA = [['One clock', 77], ['Departures', 97, 'e']];
function why() { const back = L && !over ? menu : home; panel(`<h2>Pressure without a wall</h2><p>Sort Express players like the sorting and the graphics. In App Store reviews from July to December 2026, the complaint that keeps coming back is the clock: high levels end before the player does, and more time costs coins.</p><p>Here the clock belongs to a train. Bots that need about 4.6 seconds a move, on my level “Holiday rush”:</p>${DATA.map(d => `<div class="cmp ${d[2] || ''}"><span>${d[0]}</span><i style="width:${d[1]}%"></i><b>${d[1]}%</b></div>`).join('')}<p class="note">Share of 500 simulated games that cleared the shelves. Same shelves, same total time. With Departures those bots also filled 2.3 of 3 trains on average, so there is still something to come back for.</p><p>The offer stays: holding the train sits where extra time is sold today, but it now buys one named order. Live, I would watch level win rate, quits after a loss, and time-booster use together.</p><div class="row"><button id="b">Back</button></div><p class="note"><a href="https://egecan33.github.io/galios-den/play/" target="_blank" rel="noopener">Play my Unity game, Gabalio’s Den</a><br><a href="https://github.com/Egecan33" target="_blank" rel="noopener">github.com/Egecan33</a></p>`, { b: back }); }
document.addEventListener('visibilitychange', () => { if (document.hidden && on) menu(); });
home(); requestAnimationFrame(tick);
window.__t = { start, get s() { return s; }, get B() { return B; }, put, get full() { return full; }, get over() { return over; }, set clock(v) { clock = v; } };
