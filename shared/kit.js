// kit.js: motion, noise and drawing helpers. No dependencies. Everything depends only on its input, so frame t is always the same.
//   import * as K from './kit.js'

// ------------------------------------------------------------------ numbers
export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
/** 0 to 1 while t goes from a to b, held outside. */
export const span = (t, a, b) => clamp((t - a) / (b - a));

// ------------------------------------------------------------------ easing (all take and return 0..1)
export const inOut = k => k * k * k * (k * (k * 6 - 15) + 10);      // starts and stops with no jolt: cameras, heavy things
export const out = k => 1 - (1 - k) ** 3;                           // already moving, then settles: arrivals
export const into = k => k * k * k;                                 // speeds up and leaves: exits
export const fall = k => k * k;                                     // gravity
/** Arrives at 1, passes it a little, settles. s: seconds since the start. */
export const spring = (s, freq = 2.2, damp = .55) => { if (s <= 0) return 0; const w = freq * TAU, d = w * Math.sqrt(1 - damp * damp);
  return 1 - Math.exp(-damp * w * s) * (Math.cos(d * s) + damp * w / d * Math.sin(d * s)); };
/** Wind up, go, settle. back: how far it pulls away first (0..0.2). */
export const windUp = (k, back = .08) => k < .25 ? -back * Math.sin(k / .25 * Math.PI / 2) : lerp(-back, 1, inOut((k - .25) / .75));
/** After a hit: 1 at the hit, shaking down to 0. s: seconds since the hit. */
export const ring = (s, freq = 9, decay = 7) => s < 0 ? 0 : Math.exp(-decay * s) * Math.cos(TAU * freq * s);

// ------------------------------------------------------------------ seeded chance
/** One generator per job, so adding one thing does not reshuffle the rest. */
export const rng = seed => () => { seed = seed + 0x6D2B79F5 | 0; let r = Math.imul(seed ^ seed >>> 15, 1 | seed);
  r = r + Math.imul(r ^ r >>> 7, 61 | r) ^ r; return ((r ^ r >>> 14) >>> 0) / 4294967296; };
export const hash = (a, b = 0, c = 0) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(c | 0, 1274126177) | 0;
  h = Math.imul(h ^ h >>> 13, 1274126177); h = Math.imul(h ^ h >>> 16, 0x85ebca6b); return ((h ^ h >>> 15) >>> 0) / 4294967296; };
export const shuffle = (list, seed) => { const a = [...list], r = rng(seed); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

// ------------------------------------------------------------------ smooth noise, about -1..1
const fade = k => k * k * k * (k * (k * 6 - 15) + 10);
export function noise1(x, seed = 0) { const i = Math.floor(x), f = x - i, g = n => hash(n, seed) * 2 - 1;
  return lerp(g(i) * f, g(i + 1) * (f - 1), fade(f)) * 2.2; }
export function noise2(x, y, seed = 0) { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = fade(f), v = fade(g);
  const d = (a, b) => { const h = hash(i + a, j + b, seed) * TAU; return Math.cos(h) * (f - a) + Math.sin(h) * (g - b); };
  return lerp(lerp(d(0, 0), d(1, 0), u), lerp(d(0, 1), d(1, 1), u), v) * 1.5; }
export function fbm1(x, oct = 3, seed = 0) { let s = 0, a = .5, n = 0; for (let i = 0; i < oct; i++) { s += a * noise1(x, seed + i * 17); n += a; x *= 2.03; a *= .5; } return s / n; }
export function fbm2(x, y, oct = 4, seed = 0) { let s = 0, a = .5, n = 0; for (let i = 0; i < oct; i++) { s += a * noise2(x, y, seed + i * 17); n += a; x = x * 2.03 + 7.1; y = y * 2.03 + 3.7; a *= .5; } return s / n; }

// ------------------------------------------------------------------ time
/** Hand-made feel: the scene moves on 8 or 12 steps a second while the camera stays smooth. */
export const onSteps = (t, perSecond = 12) => Math.floor(still(t) * perSecond + 1e-6) / perSecond;
/** The same time for every moment that film.py mixes into one frame. Use it for things that jump: counters, swapped pictures,
 *  blinks, typed text. Otherwise the frame where they change shows both versions on top of each other. */
export const still = (t) => t - (globalThis.__late || 0);
/** Start time of item i of n inside a window. bias < 1 bunches the start, > 1 the end. jitter breaks the machine-gun rhythm. */
export const stagger = (i, n, from, to, { bias = 1, jitter = .25, seed = 0 } = {}) => { const step = (to - from) / Math.max(1, n - 1);
  return from + (to - from) * (n < 2 ? 0 : (i / (n - 1)) ** bias) + (hash(i, seed) - .5) * step * jitter * 2 * (i > 0 && i < n - 1); };
/** Smooth path through [time, value or [values]] keys. Two equal keys in a row are a true hold: it never overshoots. */
export function track(keys) {
  const V = keys.map(k => [k[0], [].concat(k[1])]), many = Array.isArray(keys[0][1]), N = V.length;
  for (let i = 1; i < N; i++) if (V[i][0] <= V[i - 1][0]) throw Error(`track: key ${i} at ${V[i][0]} s is not after key ${i - 1}`);
  const slope = (i, c) => { if (i === 0 || i === N - 1) return 0;                     // rests at both ends
    const a = (V[i][1][c] - V[i - 1][1][c]) / (V[i][0] - V[i - 1][0]), b = (V[i + 1][1][c] - V[i][1][c]) / (V[i + 1][0] - V[i][0]);
    return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  return t => { let i = 0; while (i < N - 2 && t > V[i + 1][0]) i++;
    const [t0, a] = V[i], [t1, b] = V[i + 1], h = t1 - t0, k = clamp((t - t0) / h), k2 = k * k, k3 = k2 * k;
    const r = a.map((v, c) => (2 * k3 - 3 * k2 + 1) * v + (k3 - 2 * k2 + k) * h * slope(i, c) + (3 * k2 - 2 * k3) * b[c] + (k3 - k2) * h * slope(i + 1, c));
    return many ? r : r[0]; }; }
/** A person holding a camera: slow sway plus a little breath. Returns {x, y, roll}, x and y in units of amp, roll in radians.
    calm: 0..1, turn it up while someone has to read. Never use per-frame random for this. */
export const handheld = (t, { amp = 1, seed = 1, speed = 1, calm = 0 } = {}) => { const a = amp * (1 - calm), s = t * speed;
  return { x: a * (fbm1(s * .55, 3, seed) + .12 * noise1(s * 3.1, seed + 50)), y: a * (fbm1(s * .5, 3, seed + 9) + .1 * noise1(s * 2.7, seed + 60)), roll: a * .006 * fbm1(s * .4, 2, seed + 23) }; };
/** Never quite still: a held object keeps breathing. Whole periods, so it also loops over `loop` seconds. */
export const alive = (t, { amp = 1, period = 4, phase = 0, loop = 0 } = {}) => { const p = loop ? loop / Math.max(1, Math.round(loop / period)) : period;
  return amp * (.8 * Math.sin(TAU * (t / p + phase)) + .2 * Math.sin(TAU * (2 * t / p + phase * 1.7))); };

// ------------------------------------------------------------------ timing to a voice. words: [[word, start, end], ...]
export function beats(words) { const n = s => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), W = words.map(w => [n(w[0]), w[1], w[2]]);
  const find = (word, nth = 1) => { const hit = W.filter(w => w[0] === n(word)); if (!hit[nth - 1]) throw Error(`beats: "${word}" #${nth} is not in the voice (found ${hit.length})`); return hit[nth - 1]; };
  return { at: (w, nth) => find(w, nth)[1], end: (w, nth) => find(w, nth)[2], last: W.length ? W[W.length - 1][2] : 0,
    /** Captions in short groups: {text: [[word, isCurrent]], from, to} or null. breaks at pauses, punctuation and `max` words. */
    caption(t, max = 4) { t = still(t); const G = this._g ??= group(words, max); const g = G.find((g, i) => t >= g.from - .06 && t < (G[i + 1] ? Math.min(G[i + 1].from - .06, g.to + .5) : g.to + .5));
      return g && { from: g.from, to: g.to, text: g.w.map((w, i) => [w[0], t >= w[1] - .03 && (i === g.w.length - 1 || t < g.w[i + 1][1] - .03)]) }; } }; }
function group(words, max) { const G = []; let g = null; words.forEach((w, i) => { if (!g) G.push(g = { w: [], from: w[1] }); g.w.push(w); g.to = w[2];
  const nx = words[i + 1]; if (!nx || g.w.length >= max || /[.,?!;:]$/.test(w[0]) || nx[1] - w[2] > .35) g = null; }); return G; }

// ------------------------------------------------------------------ canvas materials. Build once while loading, never per frame.
export const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
/** Surface texture as a see-through layer: soft blotches, fine tooth, short fibres. Draw it over a shape with 'multiply' or clipped with 'source-atop'. */
export function surface(w, h, { seed = 1, blotch = .05, blotchSize = 160, tooth = .06, fibres = .0008, dark = [60, 45, 30], light = [255, 252, 244], scale = 1 } = {}) {
  const c = canvas(w, h), x = c.getContext('2d'), I = x.createImageData(c.width, c.height), d = I.data, q = 8, gw = Math.ceil(c.width / q) + 2, gh = Math.ceil(c.height / q) + 2;
  const B = new Float32Array(gw * gh); for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) B[j * gw + i] = fbm2(i * q / (blotchSize * scale), j * q / (blotchSize * scale), 3, seed);
  const r = rng(seed * 7 + 1);
  for (let j = 0, p = 0; j < c.height; j++) { const v = j / q, jj = v | 0, fv = v - jj; for (let i = 0; i < c.width; i++, p += 4) { const u = i / q, ii = u | 0, fu = u - ii, o = jj * gw + ii;
    const b = lerp(lerp(B[o], B[o + 1], fu), lerp(B[o + gw], B[o + gw + 1], fu), fv), s = b * blotch * 2 + (r() + r() - 1) * tooth, k = s < 0 ? dark : light; d[p] = k[0]; d[p + 1] = k[1]; d[p + 2] = k[2]; d[p + 3] = Math.min(255, Math.abs(s) * 255); } }
  x.putImageData(I, 0, 0); x.lineCap = 'round';
  for (let i = 0, n = c.width * c.height * fibres / (scale * scale); i < n; i++) { const a = r() * TAU, l = (6 + r() * 22) * scale, X = r() * c.width, Y = r() * c.height, b = (r() - .5) * l; x.strokeStyle = `rgba(${(r() < .6 ? dark : light).join()},${.05 + r() * .12})`;
    x.lineWidth = (.5 + r() * .7) * scale; x.beginPath(); x.moveTo(X, Y); x.quadraticCurveTo(X + Math.cos(a) * l / 2 - Math.sin(a) * b, Y + Math.sin(a) * l / 2 + Math.cos(a) * b, X + Math.cos(a) * l, Y + Math.sin(a) * l); x.stroke(); }
  return c; }
/** Turn a drawing into a cut piece: draw(ctx, w, h) makes the art, then texture goes on, then a rough border grows around it.
    Returns a canvas that is `pad` larger on each side. */
export function cutout(w, h, draw, { border = 7, rough = .5, paper = '#faf5ea', seed = 1, tex = {} } = {}) {
  const pad = Math.ceil(border * 2.5), W = Math.ceil(w + pad * 2), H = Math.ceil(h + pad * 2), art = canvas(W, H), a = art.getContext('2d');
  a.save(); a.translate(pad, pad); draw(a, w, h); a.restore(); a.globalCompositeOperation = 'source-atop'; a.drawImage(surface(W, H, { seed, ...tex }), 0, 0);
  const out = canvas(W, H), o = out.getContext('2d'); out.pad = pad;
  if (border > 0) { o.filter = `blur(${border * .3}px)`; for (let i = 0; i < 20; i++) o.drawImage(art, Math.cos(i / 20 * TAU) * border * .85, Math.sin(i / 20 * TAU) * border * .85); o.filter = 'none';
    const I = o.getImageData(0, 0, W, H), d = I.data, [r, g, b] = rgb(paper);
    for (let y = 0, p = 0; y < H; y++) for (let x = 0; x < W; x++, p += 4) { let v = d[p + 3] / 255; if (v > 0 && v < .99) { const n = fbm2(x / (border * 1.7), y / (border * 1.7), 3, seed) * rough; v = clamp((v - .5 + n * .55) * 5 + .5); }
      d[p] = r; d[p + 1] = g; d[p + 2] = b; d[p + 3] = v * 255; }
    o.putImageData(I, 0, 0); o.globalCompositeOperation = 'source-atop'; o.drawImage(surface(W, H, { seed: seed + 5, ...tex }), 0, 0); o.globalCompositeOperation = 'source-over'; }
  o.drawImage(art, 0, 0); return out; }
export const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
export const mix = (a, b, k) => { const A = rgb(a), B = rgb(b); return '#' + A.map((v, i) => Math.round(lerp(v, B[i], k)).toString(16).padStart(2, '0')).join(''); };
/** A drawn line that wobbles like a hand and can be drawn on: k 0..1. points: [[x, y], ...]. Same seed, same wobble. */
export function pen(ctx, points, { k = 1, width = 3, color = '#000', wobble = 1.2, seed = 1, pressure = .35 } = {}) {
  let L = [0]; for (let i = 1; i < points.length; i++) L.push(L[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
  const T = L[L.length - 1], end = T * clamp(k); if (end <= 0) return null; let i = 1, tip = null; ctx.strokeStyle = color; ctx.lineCap = 'round'; const step = 7; let prev = null;
  for (let s = 0; ; s += step) { s = Math.min(s, end); while (i < L.length - 1 && L[i] < s) i++; const f = (s - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]), [ax, ay] = points[i - 1], [bx, by] = points[i], l = Math.max(1e-6, L[i] - L[i - 1]);
    const n = noise1(s / 60, seed) * wobble, x = lerp(ax, bx, f) - (by - ay) / l * n, y = lerp(ay, by, f) + (bx - ax) / l * n;
    if (prev) { ctx.lineWidth = width * (1 + pressure * noise1(s / 90, seed + 3)); ctx.beginPath(); ctx.moveTo(...prev); ctx.lineTo(x, y); ctx.stroke(); } prev = tip = [x, y]; if (s >= end) break; }
  return tip; }
