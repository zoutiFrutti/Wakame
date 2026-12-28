// Fait tourner le vrai moteur de index.html hors navigateur. Lancer : node --test tests/moteur.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const page = readFileSync(new URL('../app/src/main/assets/index.html', import.meta.url), 'utf8');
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
  return { peak, bad, rms, got };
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
