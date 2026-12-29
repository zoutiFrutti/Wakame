// Fait tourner le vrai moteur de index.html hors navigateur. Lancer : node --test tests/moteur.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const page = readFileSync(process.env.PAGE || new URL('../app/src/main/assets/index.html', import.meta.url), 'utf8');
const source = page.match(/function makeEngine[\s\S]*?\n}\n(?=<\/script>)/)[0];
const makeEngine = new Function(source + ';return makeEngine')();
const SR = 48000;

const head = o => ({ on: true, rev: false, speed: 1, pitch: 0, level: 0.8, pan: 0, ...o });
const base = {
  mix: 0.3, freeze: false, vol: 0.8, space: 0.55, shine: 0.25, grain: 0.08, filt: 0, wow: 0.35, wear: 0.5, grave: [false, false],
  heads: [head(), head({ speed: 0.5 }), head({ speed: 0.75, rev: true }), head({ speed: 1.5, pitch: 12 })]
};

function run(params, seconds, before = () => {}, during = () => {}) {
  const got = [], e = makeEngine(SR, m => got.push(m)), L = new Float32Array(128), R = new Float32Array(128);
  e.msg({ k: 'p', p: { ...base, ...params } });
  for (const t of [0, 1]) {
    const l = new Float32Array(44100 * 2).map((_, i) => 0.6 * Math.sin(2 * Math.PI * (t ? 220 : 330) * i / 44100) * Math.exp(-(i % 44100) / 44100 * 3));
    e.msg({ k: 'tape', t, l, r: l.slice(), sr: 44100, nb: 100 });
  }
  before(e); e.msg({ k: 'play', on: true });
  let peak = 0, bad = 0; const rms = [], blocks = Math.floor(seconds * SR / 128), part = Math.floor(blocks / 6); let sum = 0;
  for (let b = 0; b < part * 6; b++) {
    during(e, b * 128 / SR); e.render(null, L, R);
    for (const c of [L, R]) for (const x of c) { if (!Number.isFinite(x)) bad++; peak = Math.max(peak, Math.abs(x)); sum += x * x; }
    if (b % part === part - 1) { rms.push(Math.sqrt(sum / part / 256)); sum = 0; }
  }
  return { peak, bad, rms, got, pre: e.stats ? e.stats.pre : NaN };
}

for (const [name, p] of Object.entries({
  'réglages de départ': {}, 'effets à fond': { space: 1, shine: 1, grain: 1, wow: 1 }, 'figé': { freeze: true },
  'filtre bas': { filt: -1 }, 'filtre haut': { filt: 1 }
})) test(name + ' : son présent, jamais saturé', () => {
  const o = run(p, 12); assert.equal(o.bad, 0); assert.ok(o.peak < 1, 'crête ' + o.peak); assert.ok(o.rms[0] > 0.001);
});

test('gravure : le niveau tient sur une trentaine de tours', () => {
  const o = run({ grave: [true, false], mix: 0 }, 60), [a, ...rest] = o.rms.slice(1);
  assert.equal(o.bad, 0); assert.ok(o.got.filter(m => m.k === 'pos').at(-1).n[0] > 25);
  for (const x of rest) assert.ok(x > a * 0.4 && x < a * 2.5, 'niveau ' + x + ' contre ' + a);
});

test('gravure : la bande change, et reste intacte sans gravure', () => {
  const dump = g => { const o = run({ grave: [g, false] }, 8, undefined, (e, t) => { if (t > 7.9 && !e.done) { e.done = 1; e.msg({ k: 'dump', t: 0 }); } }); return o.got.find(m => m.k === 'dump').l; };
  const clean = dump(false), worn = dump(true); let d = 0; clean.forEach((x, i) => { d += Math.abs(x - worn[i]); });
  assert.ok(Math.abs(clean[100] - 0.6 * Math.sin(2 * Math.PI * 330 * 100 / 44100) * Math.exp(-300 / 44100)) < 1e-6);
  assert.ok(d / clean.length > 0.001);
});

test('rafale : la prise a la longueur demandée', () => {
  const o = run({}, 3, e => e.msg({ k: 'rec', n: 24000, out: true })); const n = o.got.filter(m => m.k === 'rec').reduce((s, m) => s + m.l.length, 0);
  assert.equal(n, 24000); assert.equal(o.got.filter(m => m.k === 'recEnd').length, 1);
});

/* Non-régression : relecture de décembre 2026 */

// Une sinusoïde qui boucle sans couture, une seule tête, aucun effet : tout saut dans le signal vient du moteur
function pure(seconds, during, params = {}, sec = 1) {
  const got = [], e = makeEngine(SR, m => got.push(m)), L = new Float32Array(128), R = new Float32Array(128), off = head({ on: false });
  const p = { ...base, mix: 0, space: 0, shine: 0, grain: 0, wow: 0, heads: [head(), off, off, off], ...params };
  e.msg({ k: 'p', p });
  for (const t of [0, 1]) { const l = new Float32Array(SR * sec).map((_, i) => 0.5 * Math.sin(2 * Math.PI * 200 * i / SR)); e.msg({ k: 'tape', t, l, r: l.slice(), sr: SR, nb: [168, 126][t] }); }
  e.msg({ k: 'play', on: true });
  const out = new Float32Array(Math.floor(seconds * SR / 128) * 128);
  for (let b = 0; b * 128 < out.length; b++) { during(e, b * 128 / SR, p); e.render(null, L, R); out.set(L, b * 128); }
  return { out, got, e };
}
const steps = (o, a, b) => { let m = 0; for (let i = Math.floor(a * SR) + 1; i < b * SR; i++) m = Math.max(m, Math.abs(o[i] - o[i - 1])); return m; };
const level = (o, a, b) => { let s = 0; const i0 = Math.floor(a * SR), i1 = Math.floor(b * SR); for (let i = i0; i < i1; i++) s += o[i] * o[i]; return Math.sqrt(s / (i1 - i0)); };

test('cercle tourné à la main : pas de clic, et la tête arrive où la main l\'emmène', () => {
  let n = 0, a = 0, z = 0; const last = got => got.filter(m => m.k === 'pos').at(-1).p[0][0];
  const { out, got } = pure(3.5, (e, t) => {
    if (t > 1.5 && !a) { a = 1; e.msg({ k: 'hold', h: 0, t: 0, on: true }); }
    if (a && t < 2.3 && ++n % 3 === 0) e.msg({ k: 'scrub', h: 0, t: 0, d: t < 1.9 ? 0.008 : -0.008 });
    if (t > 2.8 && !z) { z = 1; e.msg({ k: 'hold', h: 0, t: 0, on: false }); }
  });
  assert.ok(steps(out, 1.4, 3.2) < steps(out, 1, 1.4) * 2.5, 'saut ' + steps(out, 1.4, 3.2).toFixed(3) + ' contre ' + steps(out, 1, 1.4).toFixed(3));
  assert.ok(level(out, 2.6, 2.8) < level(out, 1, 1.4) * 0.05, 'main immobile : le son doit s\'arrêter'); assert.ok(level(out, 3.1, 3.4) > level(out, 1, 1.4) * 0.8, 'main levée : le son doit repartir');
  assert.ok(last(got) >= 0 && last(got) < 1);
});

test('panoramique brusque : pas de clic', () => {
  let c = 0; const { out } = pure(3, (e, t, p) => { if (t > 1.5 && !c) { c = 1; e.msg({ k: 'p', p: { ...p, heads: [head({ pan: 1 }), ...p.heads.slice(1)] } }); } });
  assert.ok(steps(out, 1.4, 1.7) < steps(out, 1, 1.4) * 1.5, 'saut ' + steps(out, 1.4, 1.7).toFixed(3));
});

test('arrêt système : silence, et rien ne ressort au retour', () => {
  let a = 0, b = 0; const { out, got } = pure(8, (e, t, p) => {
    if (t > 4 && !a) { a = 1; e.msg({ k: 'p', p: { ...p, heads: p.heads.map(h => ({ ...h, on: false })) } }); e.msg({ k: 'play', on: false }); e.msg({ k: 'still' }); }
    if (t > 5 && !b) { b = 1; e.msg({ k: 'play', on: true }); }
  }, { space: 1 });
  assert.ok(level(out, 3, 4) > 0.01); assert.ok(level(out, 4.4, 5) < 1e-5, 'il reste ' + level(out, 4.4, 5)); assert.ok(level(out, 6, 8) < 1e-3, 'la réverbe est ressortie');
  assert.equal(got.filter(m => m.k === 'still').length, 1);
});

test('pause musicale : la réverbe continue de sonner', () => {
  let a = 0; const { out } = pure(6, (e, t) => { if (t > 4 && !a) { a = 1; e.msg({ k: 'play', on: false }); } }, { space: 0.8 }); assert.ok(level(out, 4.5, 5) > 1e-4);
});

test('micro disparu : la prise se termine seule en gardant le début', () => {
  const got = [], e = makeEngine(SR, m => got.push(m)), L = new Float32Array(128), R = new Float32Array(128), mic = new Float32Array(128).fill(0.1);
  e.msg({ k: 'p', p: base }); e.msg({ k: 'rec', n: SR * 30, out: false });
  for (let b = 0; b < SR * 3 / 128; b++) e.render(b < SR / 128 ? mic : undefined, L, R);
  assert.equal(got.filter(m => m.k === 'recEnd').length, 1); const n = got.filter(m => m.k === 'rec').reduce((s, m) => s + m.l.length, 0); assert.ok(Math.abs(n - SR) < 256, String(n));
});

test('capture : le moteur respecte la limite tout seul', () => {
  const { got } = pure(3, (e, t) => { if (t === 0) e.msg({ k: 'cap', n: SR * 2, on: true }); });
  assert.equal(got.filter(m => m.k === 'cap').reduce((s, m) => s + m.l.length, 0), SR * 2); assert.equal(got.filter(m => m.k === 'capEnd').length, 1);
});

test('bandes très courtes gravées : le moteur ne noie pas l\'écran de messages', () => {
  const { got } = pure(4, () => {}, { grave: [true, true], mix: 0.5 }, 0.15); assert.ok(got.length / 4 < 40, Math.round(got.length / 4) + ' messages par seconde');
  assert.ok(got.some(m => m.pk && m.pk[0] && m.pk[1]), 'l\'onde usée doit quand même arriver');
});

test('niveau avant limiteur : marge raisonnable aux réglages de départ', () => { const o = run({}, 20); assert.ok(o.pre < 1.2, 'crête ' + o.pre.toFixed(2)); });

test('gravure longue à fond : le son ne meurt pas et n\'explose pas', () => {
  const o = run({ grave: [true, true], mix: 0.5, space: 1, shine: 1, grain: 1, wow: 1, wear: 1 }, 300); assert.equal(o.bad, 0);
  for (const x of o.rms) assert.ok(x > o.rms[0] * 0.2 && x < o.rms[0] * 4, o.rms.map(v => v.toFixed(3)).join(' '));
});
