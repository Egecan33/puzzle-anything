import * as THREE from 'three';
import * as C from 'cannon-es';
import { makeGame, LEVELS, RULE, DECK } from './sim.js';

const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const R = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true });
R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.35;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#1d1030');
const cam = new THREE.PerspectiveCamera(42, 1, .1, 80);
const mat = (color, rough = .6, metal = 0) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal });
const add = (geo, m, x, y, z, cast = true) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = cast; o.receiveShadow = true; scene.add(o); return o; };

// --- theatre
scene.add(new THREE.HemisphereLight('#cfe9ff', '#5a2350', 1.1));
const spot = new THREE.SpotLight('#ffe2ad', 520, 60, .5, .55, 1.7); spot.position.set(-5, 15, 13); spot.target.position.set(0, 2, 0);
spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); spot.shadow.bias = -.0006; scene.add(spot, spot.target);
const fill = new THREE.PointLight('#ff8f7a', 60, 30); fill.position.set(7, 5, 7); scene.add(fill);
function curtain(w, h, folds, color, x, y, z) {
  const g = new THREE.PlaneGeometry(w, h, 160, 1), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin((p.getX(i) / w) * folds * 6.283) * .28);
  g.computeVertexNormals(); return add(g, new THREE.MeshStandardMaterial({ color, roughness: .85, side: THREE.DoubleSide }), x, y, z, false);
}
curtain(34, 20, 26, '#0f7f86', 0, 7, -5);
const wings = [curtain(6, 22, 5, '#0b5c68', -7.6, 7, 1.6), curtain(6, 22, 5, '#0b5c68', 7.6, 7, 1.6)];
add(new THREE.BoxGeometry(34, .5, 8), mat('#7a4327', .55), 0, -3.4, -2, false);
add(new THREE.BoxGeometry(DECK.w, 1, DECK.d), mat('#c9753f', .5), 0, -.5, 0);
add(new THREE.BoxGeometry(DECK.w + .3, .16, DECK.d + .3), mat('#ffc23d', .35, .3), 0, -.1, 0, false).scale.y = .9;
for (const x of [-2.9, 2.9]) add(new THREE.CylinderGeometry(.35, .5, 2.4, 20), mat('#5a2350'), x, -2.1, 0);
// audience
const heads = []; const dark = mat('#150a24', .95);
for (let r = 0; r < 2; r++) for (let i = -5; i <= 5; i++) {
  const h = add(new THREE.SphereGeometry(.42, 18, 14), dark, i * 1.12 + r * .5, -3.05 - r * .55, 6 + r * 1.3, false); h.scale.y = 1.15;
  const b = new THREE.Mesh(new THREE.SphereGeometry(.7, 18, 10), dark); b.position.y = -.85; h.add(b); h.userData = { y: h.position.y, p: Math.random() * 6 }; heads.push(h); }
// cannon
const cannon = new THREE.Group(); const brass = mat('#ffc23d', .25, .75);
{ const b = new THREE.Mesh(new THREE.CylinderGeometry(.34, .46, 1.6, 28), mat('#ff6b57', .35)); b.rotation.x = -Math.PI / 2; b.position.z = -.5; cannon.add(b);
  const m = new THREE.Mesh(new THREE.TorusGeometry(.36, .09, 14, 30), brass); m.position.z = -1.3; cannon.add(m); }
cannon.position.set(0, -1.05, 8.6); scene.add(cannon);

// --- pieces
const COL = { b: '#ff6b57', l: '#ffc23d', m: '#ffe6b0', t: '#35b7b4', s: '#f49ac1', h: '#8d5bd1' };
function pieceMesh(p) {
  const g = new THREE.Group(), m = mat(COL[p.type], .5), k = .035;
  const solid = p.type === 't' ? new THREE.CylinderGeometry(p.w / 2, p.w / 2, p.h - .02, 26) : bevel(p.w, p.h, p.d);
  const body = new THREE.Mesh(solid, m); body.castShadow = body.receiveShadow = true; g.add(body);
  const trim = mat('#fff3dc', .5);
  if (p.type === 't') for (const y of [-.42, .42]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(p.w / 2 + k, p.w / 2 + k, .12, 26), trim); r.position.y = y; g.add(r); }
  if (p.type === 'b' || p.type === 'h') { const s = new THREE.Mesh(star(.27), trim); s.position.z = p.d / 2 + .002; g.add(s); }
  if (p.type === 'l' || p.type === 'm') for (const x of [-1, 1]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(.08, .08, .03, 14), trim); r.rotation.x = Math.PI / 2; r.position.set(x * (p.w / 2 - .25), 0, p.d / 2 + .01); g.add(r); }
  return g;
}
const cache = {};
function bevel(w, h, d) { const k = [w, h, d] + ''; if (cache[k]) return cache[k]; const r = .07, s = new THREE.Shape(), a = w / 2 - r, b = h / 2 - r;
  s.moveTo(-a, -b); s.lineTo(a, -b); s.lineTo(a, b); s.lineTo(-a, b); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * r, bevelEnabled: true, bevelSize: r, bevelThickness: r, bevelSegments: 3 }); g.translate(0, 0, -(d - 2 * r) / 2); return cache[k] = g; }
function star(r) { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 + Math.PI / 2, q = i % 2 ? r * .48 : r; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); } return new THREE.ShapeGeometry(s); }

// --- sound
let ac, mute = false;
function tone(f, t, type = 'sine', v = .15, to = f) { if (!ac || mute) return; const o = ac.createOscillator(), g = ac.createGain(), n = ac.currentTime; o.type = type;
  o.frequency.setValueAtTime(f, n); o.frequency.exponentialRampToValueAtTime(to, n + t); g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.001, n + t); o.connect(g).connect(ac.destination); o.start(); o.stop(n + t); }
function noise(t, f, v, clap) { if (!ac || mute) return; const b = ac.createBuffer(1, ac.sampleRate * t, ac.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (clap ? (Math.random() < .02 ? 1 : .15) * Math.sin(Math.PI * i / d.length) : (1 - i / d.length) ** 3);
  const s = ac.createBufferSource(), q = ac.createBiquadFilter(), g = ac.createGain(); q.type = 'bandpass'; q.frequency.value = f; q.Q.value = .7; g.gain.value = v; s.buffer = b; s.connect(q).connect(g).connect(ac.destination); s.start(); }

// --- game
let g, meshes = [], balls = new Map(), idx = 0, encore = true, running = false, cheer = 0, open = 0, sparks = [];
function load(i) {
  idx = i; for (const m of meshes) scene.remove(m); for (const m of balls.values()) scene.remove(m); balls.clear();
  g = makeGame(C, LEVELS[i], { encore }); meshes = g.pieces.map(p => { const m = pieceMesh(p); scene.add(m); return m; });
  sync(); hud(); fit();
}
function sync() {
  g.pieces.forEach((p, i) => { meshes[i].position.copy(p.body.position); meshes[i].quaternion.copy(p.body.quaternion); meshes[i].visible = !p.out; });
  for (const s of g.shots) { let m = balls.get(s); if (!m && !s.gone) { m = new THREE.Mesh(new THREE.SphereGeometry(.38, 26, 20), brass); m.castShadow = true; scene.add(m); balls.set(s, m); }
    if (m) { m.position.copy(s.body.position); m.visible = !s.gone; } }
}
function hud() {
  $('balls').querySelector('b').textContent = g.balls; $('left').querySelector('b').textContent = g.left();
  const s = g.shots.at(-1), n = s ? s.credit : 0; $('rule').style.visibility = encore ? '' : 'hidden';
  $('meter').innerHTML = Array.from({ length: RULE.need }, (_, i) => `<i class="${i < n ? 'on' : ''}"></i>`).join('');
}
function cry(t, sub = '') { const c = $('cry'); c.className = ''; c.textContent = t; if (sub) { const s = document.createElement('small'); s.textContent = sub; c.append(s); } void c.offsetWidth; c.className = 'go'; }
function burst() { if (calm) return; for (let i = 0; i < 46; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(.16, .24), new THREE.MeshBasicMaterial({ color: Object.values(COL)[i % 6], side: 2 }));
  m.position.set((Math.random() - .5) * 7, 9 + Math.random() * 3, 1.5 + Math.random() * 2); m.userData = { v: 2 + Math.random() * 2, r: Math.random() * 6 }; scene.add(m); sparks.push(m); } }
function events() {
  for (const e of g.events) {
    if (e.k === 'fire') { tone(150, .25, 'triangle', .35, 45); noise(.18, 500, .5); }
    if (e.k === 'down') { tone(260 + 70 * Math.min(e.credit, 8), .12, 'triangle', .12); noise(.12, 1400, .25); }
    if (e.k === 'encore') { cheer = 1.6; cry('Encore!', 'Your ball is back'); noise(1.7, 2300, 1.6, true); [523, 659, 784].forEach((f, i) => setTimeout(() => tone(f, .3, 'triangle', .16), i * 80)); }
    if (e.k === 'won') { cheer = 3; burst(); noise(2.6, 2300, 1.8, true); setTimeout(won, 1100); }
    if (e.k === 'lost') setTimeout(lost, 500);
  }
  if (g.events.length) hud(); g.events.length = 0;
}
// --- screens
function panel(html, on = {}) { $('card').innerHTML = html; $('panel').hidden = false; $('hud').hidden = $('menu').hidden = true; running = false; for (const k in on) $(k).onclick = on[k]; $('card').querySelector('button')?.focus({ preventScroll: true }); }
function start(i) { ac ??= new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); load(i); $('panel').hidden = true; $('hud').hidden = $('menu').hidden = false; running = true; cry(LEVELS[i].name, encore ? 'Drop 5 pieces in one shot to keep the ball' : 'Encore rule is off'); }
const toggle = () => `<label><input type="checkbox" id="enc" ${encore ? 'checked' : ''}><span>Encore rule. Turn it off to feel the same tower without it.</span></label>`;
const bind = () => { $('enc').onchange = e => encore = e.target.checked; };
function home() { panel(`<h1>Encore</h1><p>Tap a piece to fire at it. Clear the stage before the balls run out. Drop five pieces with one shot and the ball comes back to you.</p>
<div class="row"><button id="go">Play</button><button class="quiet" id="why">Why this rule</button></div>${toggle()}
<p class="note">One new rule, imagined for Royal Smash! by Cypher Games. Code and art are mine; this is an independent prototype. Egecan Aktan</p>`, { go: () => start(0), why }); bind(); }
function menu() { const r = running; panel(`<h2>${LEVELS[idx].name}</h2><div class="row"><button id="on">Continue</button><button class="quiet" id="re">Restart</button><button class="quiet" id="snd">${mute ? 'Sound on' : 'Sound off'}</button><button class="quiet" id="why">Why this rule</button></div>
<div class="row">${LEVELS.map((l, i) => `<button class="quiet" id="l${i}">${i + 1}</button>`).join('')}</div>${toggle()}<p class="note">The rule changes when a stage starts.</p>`,
  { on: () => { $('panel').hidden = true; $('hud').hidden = $('menu').hidden = false; running = true; }, re: () => start(idx), snd: () => { mute = !mute; menu(); }, why, ...Object.fromEntries(LEVELS.map((_, i) => ['l' + i, () => start(i)])) }); bind(); }
function won() { const last = idx === LEVELS.length - 1; panel(`<h2>Bravo!</h2><p>${g.used} ${g.used === 1 ? 'shot' : 'shots'}, ${g.back ? `${g.back} of them on the house` : 'no encores this time'}.</p><div class="row"><button id="nx">${last ? 'Play again' : 'Next stage'}</button><button class="quiet" id="re">Same stage</button><button class="quiet" id="why">Why this rule</button></div>`, { nx: () => start(last ? 0 : idx + 1), re: () => start(idx), why }); }
function lost() { const n = g.left(); panel(`<h2>So close</h2><p>${n} ${n === 1 ? 'piece' : 'pieces'} still standing. ${encore ? 'Aim low: what rests on top comes down with it, and five in one shot gives the ball back.' : 'The Encore rule was off.'}</p><div class="row"><button id="re">Try again</button><button class="quiet" id="mn">Menu</button></div>${toggle()}`, { re: () => start(idx), mn: menu }); bind(); }
const DATA = [['7 balls', 46], ['9 balls', 77], ['7 balls + Encore', 78, 'e']];
function why() { panel(`<h2>Fewer balls, but fair</h2>
<p>A Google Play review of Royal Smash! from 18 September 2026 is stuck on level 234: the player had seen it played with 22 balls and now gets fewer. Cutting balls makes a level harder, but the player gets nothing new to do about it.</p>
<p>Encore gives a good shot its ball back. Bots of average aim cleared my “Three towers” stage as often with seven balls and Encore as with nine balls and no rule:</p>
${DATA.map(d => `<div class="bar ${d[2] || ''}"><span>${d[0]}</span><i style="width:${d[1]}%"></i><b>${d[1]}%</b></div>`).join('')}
<p class="note">200 simulated games per bar on my own stage, not on a Royal Smash! level. Live, I would test it on a few hard levels first and watch level win rate, quits after a loss and extra-ball purchases together.</p>
<div class="row"><button id="bk">Back</button></div>
<p class="note"><a href="https://egecan33.github.io/galios-den/play/" target="_blank" rel="noopener">Play my Unity game, Gabalio’s Den</a><br><a href="https://github.com/Egecan33" target="_blank" rel="noopener">github.com/Egecan33</a></p>`, { bk: () => g && g.time > 0 && g.state === 'play' ? menu() : home() }); }

// --- input and loop
const ray = new THREE.Raycaster(), face = new THREE.Plane(new THREE.Vector3(0, 0, 1), -.5), hit = new THREE.Vector3();
function aim(e) { ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), cam); return ray.ray.intersectPlane(face, hit); }
$('c').addEventListener('pointermove', e => { if (running && aim(e)) cannon.lookAt(cannon.position.x * 2 - hit.x, cannon.position.y * 2 - hit.y - 2, 17.2 - hit.z); });
$('c').addEventListener('pointerdown', e => { if (!running || !aim(e)) return; cannon.lookAt(-hit.x, cannon.position.y * 2 - hit.y - 2, 17.2 - hit.z); if (g.fire(hit.x, Math.max(-.2, hit.y))) cannon.position.z = 9.1; });
$('pause').onclick = menu;
function fit() { const w = innerWidth, h = innerHeight; R.setSize(w, h, false); cam.aspect = w / h; const top = g ? Math.max(5, ...g.pieces.map(p => p.y + p.h)) : 6;
  const half = Math.tan(cam.fov * Math.PI / 360), need = Math.max((DECK.w / 2 + .5) / (half * cam.aspect), (top + 5.4) / 2 / half * 1.12);
  cam.position.set(0, top / 2 + .6, need + 1.2); cam.lookAt(0, top / 2 - .9, 0); cam.updateProjectionMatrix(); const x = Math.max(7.7, half * cam.aspect * need * .98 + 1.6); wings[0].position.x = -x; wings[1].position.x = x; }
addEventListener('resize', fit);
let last = performance.now(), acc = 0;
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000); last = now;
  if (running || g?.state !== 'play') { acc += dt; let n = 0; while (acc >= RULE.dt && n++ < 3) { g.step(); acc -= RULE.dt; events(); } if (n > 3) acc = 0; sync(); }
  cannon.position.z += (8.6 - cannon.position.z) * .15; cheer = Math.max(0, cheer - dt);
  for (const h of heads) h.position.y = h.userData.y + (cheer && !calm ? Math.abs(Math.sin(now / 95 + h.userData.p)) * .5 * Math.min(1, cheer) : 0);
  sparks = sparks.filter(m => { m.position.y -= m.userData.v * dt; m.rotation.set(now / 300 + m.userData.r, now / 420, 0); if (m.position.y > -5) return true; scene.remove(m); return false; });
  R.render(scene, cam);
}
load(3); home(); requestAnimationFrame(frame);
addEventListener('visibilitychange', () => { if (document.hidden && running) menu(); });
window.__t = { get g() { return g; }, start, cam, THREE, sync, hold() { running = false; } };
