// Physics and rules of Encore. Used by the page and by bots.mjs, so both play the same game.
export const RULE = { need: 5, dt: 1 / 60, gravity: -16, flight: 0.42, cooldown: 0.45 };
export const DECK = { w: 7.6, d: 2.6 };
const CANNON_POS = [0, 0.4, 11];

// Each level: rows from the ground up. Token = type + optional width. '.' is a gap of half a unit.
// b box 1x1, l long plank 3x0.5, m plank 2x0.5, t tall drum 0.8x1.4, s small box 0.7x0.7, h heavy box
const T = { b: [1, 1], l: [3, .5], m: [2, .5], t: [.8, 1.4], s: [.7, .7], h: [1.1, 1] };
export const LEVELS = [
  { name: 'Opening night', balls: 5, rows: ['b..b..b', 'm.m', 'b..b', 'm', 'b'] },
  { name: 'The balcony', balls: 6, rows: ['t.t..t.t', 'm..m', 's.s..s.s', 'm..m', 'b....b'] },
  { name: 'Bridge scene', balls: 6, rows: ['h......h', 'b......b', 'l...l', 'b..b..b', 'l', 's..s', 'm'] },
  { name: 'Three towers', balls: 7, rows: ['b.b..b.b..b.b', 'm..m..m', 't.t..t.t..t.t', 'm..m..m', 's....s....s'] },
  { name: 'Grand finale', balls: 8, rows: ['h.b.b.b.b.h', 'l.l', 't.t.t.t.t', 'l.l', 'b..b..b', 'l', 's.s.s', 'm', 'b'] },
];

export function layout(level) {
  const out = []; let y = 0;
  for (const row of level.rows) {
    const cells = [...row], w = cells.reduce((a, c) => a + (c === '.' ? .5 : T[c][0] + .02), 0);
    let x = -w / 2, h = 0;
    for (const c of cells) {
      if (c === '.') { x += .5; continue; }
      const [bw, bh] = T[c];
      out.push({ type: c, x: x + bw / 2, y: y + bh / 2, w: bw, h: bh, d: c === 't' || c === 's' ? bw : 1 });
      x += bw + .02; h = Math.max(h, bh);
    }
    y += h;
  }
  return out;
}

export function makeGame(C, level, { encore = true, balls = level.balls } = {}) {
  const world = new C.World({ gravity: new C.Vec3(0, RULE.gravity, 0) });
  world.allowSleep = true; world.solver.iterations = 12;
  const wood = new C.Material('wood'), iron = new C.Material('iron');
  world.addContactMaterial(new C.ContactMaterial(wood, wood, { friction: .45, restitution: .05 }));
  world.addContactMaterial(new C.ContactMaterial(wood, iron, { friction: .25, restitution: .2 }));
  const deck = new C.Body({ mass: 0, material: wood, shape: new C.Box(new C.Vec3(DECK.w / 2, .5, DECK.d / 2)) });
  deck.position.set(0, -.5, 0); world.addBody(deck);
  const pieces = layout(level).map(p => {
    const body = new C.Body({ mass: p.type === 'h' ? 2.4 : p.w * p.h * p.d * .9, material: wood,
      shape: new C.Box(new C.Vec3(p.w / 2, p.h / 2, p.d / 2)), sleepSpeedLimit: .25, sleepTimeLimit: .4, linearDamping: .02, angularDamping: .05 });
    body.position.set(p.x, p.y, 0); world.addBody(body); body.sleep();
    return { ...p, body, down: false };
  });
  const g = { world, pieces, shots: [], balls, encore, time: 0, lastShot: -9, state: 'play', events: [], used: 0, back: 0 };
  g.left = () => pieces.reduce((a, p) => a + !p.down, 0);
  g.velocity = (x, y, z = .5) => { const t = RULE.flight; const [cx, cy, cz] = CANNON_POS;
    return [(x - cx) / t, (y - cy) / t - RULE.gravity * t / 2, (z - cz) / t]; };
  g.fire = (x, y) => {
    if (g.state !== 'play' || g.balls < 1 || g.time - g.lastShot < RULE.cooldown) return null;
    const body = new C.Body({ mass: 2.2, material: iron, shape: new C.Sphere(.38), linearDamping: .01 });
    body.allowSleep = false; body.position.set(...CANNON_POS); body.velocity.set(...g.velocity(x, y)); world.addBody(body);
    const s = { body, credit: 0, paid: false, born: g.time, gone: false };
    g.shots.push(s); g.balls--; g.used++; g.lastShot = g.time; g.events.push({ k: 'fire', s }); return s;
  };
  g.step = () => {
    world.step(RULE.dt); g.time += RULE.dt;
    const shot = g.shots[g.shots.length - 1];
    for (const p of pieces) if (!p.down && p.body.position.y < -.9) {
      p.down = true; p.fell = g.time;
      if (shot) { shot.credit++; g.events.push({ k: 'down', p, credit: shot.credit });
        if (encore && !shot.paid && shot.credit >= RULE.need) { shot.paid = true; g.balls++; g.back++; g.events.push({ k: 'encore', s: shot }); } }
    }
    for (const p of pieces) if (p.down && !p.out && p.body.position.y < -9) { p.out = true; world.removeBody(p.body); }
    for (const s of g.shots) if (!s.gone && (s.body.position.y < -9 || g.time - s.born > 4)) { s.gone = true; world.removeBody(s.body); }
    if (g.state === 'play') {
      if (!g.left()) { g.state = 'won'; g.events.push({ k: 'won' }); }
      else if (!g.balls && g.time - g.lastShot > 1.6 && (g.quiet() || g.time - g.lastShot > 6)) { g.state = 'lost'; g.events.push({ k: 'lost' }); }
    }
  };
  g.quiet = () => pieces.every(p => p.down || p.body.sleepState === C.Body.SLEEPING || p.body.velocity.lengthSquared() < .02);
  return g;
}
