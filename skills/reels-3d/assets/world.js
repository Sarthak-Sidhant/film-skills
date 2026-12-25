// world.js: small 3D worlds for reels, on top of three.js: painted, low-poly, pixel art, old console. Everything is drawn from t only.
//   import * as K from './kit.js';  import * as P from './world.js';
import * as THREE from './lib/three.module.js';
import * as K from './kit.js';
{ const r = K.rng(20260101); Math.random = r; }                          // three.js makes ids with it: seeded, so nothing can differ between runs
export { THREE };
const V = (a) => a.isVector3 ? a : new THREE.Vector3(...a), lin = (c) => new THREE.Color(c);

/** Looks. Copy one, change at least two numbers, and the series becomes yours.
 *  bands: light steps (0 = smooth). hold: how much of the banding is used. stroke: how visible the brush is. ink: outline strength.
 *  flat: facets instead of round shading. pixel: height of the picture in pixels (0 = off), palette: the only colours allowed, dither: 0..1.
 *  snap: old-console wobble, corners jump on a grid of this many steps.
 *  bare: 0..1, how much of the colour is replaced by `paper`, so that only the drawn lines stay (plans, sketches).
 *  finish: what the picture is made of, one of FINISHES. cell: size of its dots, stitches or tiles (picture 1920 high).
 *  bloom: 0..1, soft light around lamps, windows and bright edges. rim: 0..2, light from behind that lifts things off the background.
 *  map: colours from dark to light that replace all others (heat camera, two inks, night view). */
export const LOOKS = {
  gouache: { bands: 4, hold: .55, stroke: .30, ink: .25, inkColor: '#2a1c18', cool: '#5b6b9a', warm: '#fff0d8', sat: 1.08 },
  poster:  { bands: 3, hold: .90, stroke: .12, ink: .85, inkColor: '#17161c', cool: '#46507e', warm: '#fff6e6', sat: 1.18 },
  crayon:  { bands: 5, hold: .35, stroke: .55, ink: .10, inkColor: '#3b2a22', cool: '#7a6a9c', warm: '#fff2cf', sat: 1.12 },
  toy:     { bands: 0, hold: 0,   stroke: .06, ink: 0,   inkColor: '#000000', cool: '#6d78a8', warm: '#fffaf0', sat: 1.10 },
  lowpoly: { bands: 0, hold: 0,   stroke: .05, ink: 0,   inkColor: '#000000', cool: '#5a5fa8', warm: '#fff1d6', sat: 1.16, flat: true },
  pixel:   { bands: 3, hold: .8,  stroke: .10, ink: .55, inkColor: '#1a1330', cool: '#4a4a90', warm: '#ffe9c0', sat: 1.15, pixel: 240, dither: .55, palette: null },
  console: { bands: 0, hold: 0,   stroke: .22, ink: 0,   inkColor: '#000000', cool: '#56607a', warm: '#fff0dc', sat: 1.0, flat: true, pixel: 270, dither: .9, snap: 60, depth: 14 },
  dusk:    { bands: 4, hold: .45, stroke: .24, ink: .35, inkColor: '#10131f', cool: '#33508c', warm: '#ffd9a0', sat: 1.02 },
};
let LOOK = LOOKS.gouache;
export const FINISHES = ['none', 'dots', 'lines', 'cross', 'riso', 'copy', 'wash', 'paper', 'crt', 'vhs', 'led', 'bead', 'stitch', 'knit', 'weave', 'tile', 'studs', 'leaded'];

const NOISE = `
float h31(vec3 p){ p = fract(p*.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y)*p.z); }
float vn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ return vn(p)*.5 + vn(p*2.03+7.1)*.28 + vn(p*4.1+3.7)*.22; }
float brush(vec3 p, vec3 ax){ vec3 q = p - ax*dot(p,ax)*.88; return vn(q*3.1)*.5 + vn(q*7.7+4.)*.32 + vn(q*17.+9.)*.18; }`;

/** Painted material. grain: direction of the brush in the object's own space. second: a colour that comes through in patches.
 *  code: GLSL that may change `vec3 base` and `float gloss` (0..1, 1 = rough), using op (object position), and uniforms you pass in `uniforms`.
 *  relief: how deep the brush marks are; use .05 on things smaller than .1.
 *  drop: GLSL condition that removes a fragment, from the shadow too. */
export function paint({ color = '#cccccc', second = null, patch = .5, grain = [0, 1, 0], scale = 1, rough = .75, metal = 0, stroke = null, relief = .5, glow = 0, code = '', drop = '', uniforms = {}, seed = 0, side = THREE.FrontSide, opacity = 1, look = LOOK } = {}) {
  const m = new THREE.MeshStandardMaterial({ color, flatShading: !!look.flat, roughness: rough, metalness: metal, side, transparent: opacity < 1, opacity, emissive: color, emissiveIntensity: glow });
  const U = { uSecond: { value: lin(second || color) }, uPatch: { value: second ? patch : 0 }, uAx: { value: V(grain).clone().normalize() }, uSc: { value: scale }, uStroke: { value: stroke ?? look.stroke }, uRelief: { value: relief },
    uBands: { value: look.bands }, uHold: { value: look.hold }, uCool: { value: lin(look.cool) }, uWarm: { value: lin(look.warm) }, uSeed: { value: seed * 3.17 }, ...uniforms };
  const names = Object.entries(uniforms).map(([n, u]) => `uniform ${u.value?.isVector3 || u.value?.isColor ? 'vec3' : u.value?.isTexture ? 'sampler2D' : 'float'} ${n};`).join('\n');
  const vert = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOp;').replace('#include <begin_vertex>', `#include <begin_vertex>
    vOp = position;
    #ifdef USE_INSTANCING
      vOp += instanceMatrix[0].xyz*3.1 + instanceMatrix[1].xyz*1.7;
    #endif`); if (look.snap) s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
      { float w = gl_Position.w, g = ${look.snap.toFixed(1)}; gl_Position.xy = floor(gl_Position.xy/w*vec2(g*.5625, g) + .5)/vec2(g*.5625, g)*w; }`); };
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); vert(s);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vOp; uniform vec3 uSecond, uAx, uCool, uWarm; uniform float uPatch, uSc, uStroke, uRelief, uBands, uHold, uSeed; float gBr, gGloss;\n${names}\n${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec3 op = vOp; ${drop ? `if (${drop}) discard;` : ''}
        vec3 qq = op*uSc + uSeed; gBr = brush(qq, uAx); gGloss = 0.; float big = fbm(qq*.9 + 11.);
        vec3 base = mix(diffuseColor.rgb, uSecond, smoothstep(.62 - .25*uPatch, .70 - .1*uPatch, big + (gBr - .5)*.35)*step(.001, uPatch));
        base *= 1. + uStroke*(gBr - .5)*1.5 + uStroke*.6*(big - .5); float gloss = roughness; ${code}
        gGloss = gloss - roughness; diffuseColor.rgb = base;`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + gGloss + (gBr - .5)*.22, .08, 1.);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= .85 + .3*gBr;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec3 dx = dFdx(vViewPosition), dy = dFdy(vViewPosition); float hx = dFdx(gBr), hy = dFdy(gBr); vec3 r1 = cross(dy, normal), r2 = cross(normal, dx); float dt = dot(dx, r1);
          vec3 gr = sign(dt)*(hx*r1 + hy*r2); normal = normalize(abs(dt)*normal - gr*uRelief*.035/uSc*uStroke*3.); }`)
      .replace('#include <opaque_fragment>', `
        { vec3 own = totalEmissiveRadiance, lit = max(outgoingLight - own, 0.); float al = max(dot(diffuseColor.rgb, vec3(.3,.6,.1)), .02), l = dot(lit, vec3(.3,.6,.1))/al;
          float w = l + (gBr - .5)*.22*min(1., l*3.), n = max(uBands, 1.)/1.25, f = fract(w*n), q = (floor(w*n) + smoothstep(.30, .70, f))/n; float ramp = uBands > 0. && l < 1.25 ? mix(1., (q + .03)/(l + .03), uHold) : 1.;
          vec3 tint = mix(uCool*1.7, uWarm, smoothstep(.02, .62, l)); outgoingLight = lit*ramp*mix(vec3(1.), tint, .55) + own; }
        #include <opaque_fragment>`); };
  m.customProgramCacheKey = () => names + code + drop + (look.snap || 0); m.userData.uniforms = U;
  if (drop) { const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); m.shadowSide = THREE.DoubleSide;
    d.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms); vert(s); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vOp;\n${names}`).replace('#include <clipping_planes_fragment>', `{ vec3 op = vOp; if (${drop}) discard; }`); };
    d.customProgramCacheKey = () => 'd' + names + drop; m.userData.depth = d; }
  return m;
}
/** Clear shell: only its edges catch light. For glass, steam domes and "see inside" bodies. */
export function glass({ color = '#cfe6ff', fill = .05, edge = .9, power = 2.4 } = {}) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: lin(color) }, a: { value: 1 } },
    vertexShader: 'varying vec3 n, v; void main(){ vec4 p = modelViewMatrix*vec4(position,1.); n = normalMatrix*normal; v = -p.xyz; gl_Position = projectionMatrix*p; }',
    fragmentShader: `varying vec3 n, v; uniform vec3 c; uniform float a; void main(){ float r = pow(1. - abs(dot(normalize(n), normalize(v))), ${power.toFixed(2)}); gl_FragColor = vec4(c*(${fill.toFixed(3)} + ${edge.toFixed(3)}*r)*a, 1.); }` });
}
export function mesh(geo, mat, { at = [0, 0, 0], turn = [0, 0, 0], scale = 1, cast = true, receive = true } = {}) { const m = new THREE.Mesh(geo, mat); m.position.set(...at); m.rotation.set(...turn);
  Array.isArray(scale) ? m.scale.set(...scale) : m.scale.setScalar(scale); m.castShadow = cast; m.receiveShadow = receive; if (mat.userData.depth) m.customDepthMaterial = mat.userData.depth; return m; }

// ------------------------------------------------------------------ shapes that do not look like primitives
/** Box with soft edges. A sharp edge is the first thing that says "computer". */
export function block(w, h, d, r = .06, seg = 3) { r = Math.min(r, w / 2.01, h / 2.01, d / 2.01); const n = seg * 2 + 1, g = new THREE.BoxGeometry(1, 1, 1, n, n, n), p = g.attributes.position, q = new THREE.Vector3(), c = new THREE.Vector3(), N = g.attributes.normal, H = [w / 2 - r, h / 2 - r, d / 2 - r];
  for (let i = 0; i < p.count; i++) { q.fromBufferAttribute(p, i); const s = q.toArray().map((v, k) => { const j = Math.round((v + .5) * n), a = j <= seg ? -1 : 1, u = j <= seg ? 1 - j / seg : (j - seg - 1) / seg; return [a * H[k], a * u]; });
    c.set(...s.map(e => Math.tan(e[1] * Math.PI / 4))); c.normalize(); if (!c.lengthSq()) c.copy(q).normalize(); p.setXYZ(i, s[0][0] + c.x * r, s[1][0] + c.y * r, s[2][0] + c.z * r); N.setXYZ(i, c.x, c.y, c.z); }
  g.computeBoundingSphere(); return g; }
/** Turns any shape into facets and knocks its corners about: rocks, hills, trees, animals. amount in world units. Same corner, same push, so no gaps. */
export function facet(geo, amount = .05, seed = 1) { const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position, r = (v) => Math.round(v * 500); for (let i = 0; i < p.count; i++) { const a = r(p.getX(i)), b = r(p.getY(i)), c = r(p.getZ(i)); p.setXYZ(i, p.getX(i) + (K.hash(a, b, c + seed) - .5) * 2 * amount, p.getY(i) + (K.hash(b, c, a + seed) - .5) * 2 * amount, p.getZ(i) + (K.hash(c, a, b + seed) - .5) * 2 * amount); } g.computeVertexNormals(); return g; }
/** Smooth outline through [radius, height] points. A third value 1 keeps that corner sharp. */
export function profile(points, per = 8) { const out = [], n = points.length; for (let i = 0; i < n - 1; i++) { const a = points[i], b = points[i + 1], z = points[i - 1], c = points[i + 2], ma = !z || a[2] ? [0, 1].map(k => (b[k] - a[k])) : [0, 1].map(k => (b[k] - z[k]) / 2), mb = !c || b[2] ? [0, 1].map(k => (b[k] - a[k])) : [0, 1].map(k => (c[k] - a[k]) / 2);
    const straight = a[2] && b[2], m = straight ? 1 : per; for (let j = 0; j < m; j++) { const u = j / m, u2 = u * u, u3 = u2 * u; out.push([0, 1].map(k => (2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * ma[k] + (3 * u2 - 2 * u3) * b[k] + (u3 - u2) * mb[k])); } }
  out.push(points[n - 1].slice(0, 2)); return out.map(p => [Math.max(0, p[0]), p[1]]); }
/** Something made on a lathe (pot, bottle, bulb, screw, wheel) that can be cut open like a cake. `outline` is a closed cross-section:
 *  outside from bottom to top, then inside from top to bottom. Set `.cut(k)` 0..1 to open it toward angle `face`. */
export function turned(outline, opts = {}, { inside = '#8a3b2c', open = 2.2, face = 0, seg = 96 } = {}) {
  const g = new THREE.Group(), uCut = { value: 0 }, uFace = { value: face }, pts = [...outline, outline[0]].map(p => new THREE.Vector2(...p));
  const drop = 'uCut > .001 && abs(mod(atan(op.x, op.z) - uFace + 9.42478, 6.28319) - 3.14159) < uCut';
  const wall = mesh(new THREE.LatheGeometry(pts, seg), paint({ ...opts, side: THREE.DoubleSide, drop, uniforms: { ...(opts.uniforms || {}), uCut, uFace } })); g.add(wall);
  const shape = new THREE.Shape(outline.map(p => new THREE.Vector2(...p))), cm = paint({ color: inside, rough: .85, scale: opts.scale || 1, side: THREE.DoubleSide }), caps = [-1, 1].map(s => { const c = mesh(new THREE.ShapeGeometry(shape, 1), cm, { cast: false }); g.add(c); return [c, s]; });
  g.cut = (k) => { uCut.value = open / 2 * k; for (const [c, s] of caps) { c.visible = k > .001; c.rotation.y = face + s * open / 2 * k - Math.PI / 2; } }; g.cut(0); g.wall = wall; return g; }
/** Tube along points, thickness may change: r is a number or a function of 0..1. */
export function rope(points, r = .05, { closed = false, seg = 80, around = 12 } = {}) { const c = new THREE.CatmullRomCurve3(points.map(V), closed), g = new THREE.TubeGeometry(c, seg, 1, around, closed), p = g.attributes.position, n = g.attributes.normal, R = typeof r === 'function' ? r : () => r;
  for (let i = 0; i <= seg; i++) for (let j = 0; j <= around; j++) { const k = i * (around + 1) + j, q = R(i / seg) - 1; p.setXYZ(k, p.getX(k) + n.getX(k) * q, p.getY(k) + n.getY(k) * q, p.getZ(k) + n.getZ(k) * q); } g.computeBoundingSphere(); g.userData.curve = c; return g; }
/** Many of one thing. place(i, t) returns null (hidden) or {p: [x,y,z], s: size or [x,y,z], r: [x,y,z]}. Use hash(i) for differences, never random. */
export function crowd(n, geo, mat, place, { cast = true, receive = true } = {}) { const m = new THREE.InstancedMesh(geo, mat, n), o = new THREE.Object3D(); m.frustumCulled = false; m.castShadow = cast; m.receiveShadow = receive; if (mat.userData.depth) m.customDepthMaterial = mat.userData.depth;
  m.at = (t) => { for (let i = 0; i < n; i++) { const q = place(i, t); if (!q) { o.position.set(0, -999, 0); o.scale.setScalar(1e-6); } else { o.position.set(...q.p); o.rotation.set(...(q.r || [0, 0, 0])); Array.isArray(q.s) ? o.scale.set(...q.s) : o.scale.setScalar(q.s ?? 1); } o.updateMatrix(); m.setMatrixAt(i, o.matrix); } m.instanceMatrix.needsUpdate = true; }; m.at(0); return m; }
/** Soft puffs that face the camera: steam, smoke, dust, glow. place(i, t) returns null or {p, s, a, r}. add: glows instead of covers. */
export function puffs(n, place, { color = '#ffffff', add = false, seed = 1, soft = .5 } = {}) { const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(2, 2); g.index = q.index; g.setAttribute('position', q.attributes.position); const A = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), B = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); g.setAttribute('ia', A); g.setAttribute('ib', B); g.instanceCount = n;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms: { c: { value: lin(color) } },
    vertexShader: 'attribute vec4 ia; attribute vec3 ib; varying vec2 u; varying vec3 b; void main(){ u = position.xy; b = ib; float c = cos(ib.y), s = sin(ib.y); vec4 p = modelViewMatrix*vec4(ia.xyz,1.); p.xy += mat2(c,s,-s,c)*position.xy*ia.w; gl_Position = projectionMatrix*p; }',
    fragmentShader: `varying vec2 u; varying vec3 b; uniform vec3 c; ${NOISE} void main(){ float d = length(u), n = fbm(vec3(u*1.7, b.z*7.) + ${seed.toFixed(1)}); float a = smoothstep(1., ${(1 - soft).toFixed(2)}*.6, d + (n - .5)*.9)*b.x; if (a < .003) discard; gl_FragColor = vec4(c*(.82 + .36*n + .10*u.y), a); }` }));
  m.frustumCulled = false; m.renderOrder = 5; m.at = (t) => { for (let i = 0; i < n; i++) { const p = place(i, t); if (!p || p.a <= 0) A.setXYZW(i, 0, -999, 0, 0); else { A.setXYZW(i, ...p.p, p.s ?? 1); B.setXYZ(i, p.a ?? 1, p.r ?? 0, K.hash(i, 77)); } } A.needsUpdate = B.needsUpdate = true; }; m.at(0); return m; }
/** A flat picture on something: a sign, a screen, a dial. draw(ctx, w, h, ...values). Call .set(...values) each frame; it redraws only on change. */
export function screen(w, h, px, draw, { glow = 0, rough = .6 } = {}) { const c = K.canvas(px, px * h / w), g = c.getContext('2d'), tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
  const m = mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tx, roughness: rough, emissive: '#fff', emissiveMap: tx, emissiveIntensity: glow }), { cast: false }); let was; m.set = (...v) => { const k = JSON.stringify(v); if (k === was) return; was = k; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, c.width, c.height); draw(g, c.width, c.height, ...v); tx.needsUpdate = true; }; return m; }

// ------------------------------------------------------------------ 2.5D: flat things in a deep world
/** A cut-out picture that stands in the world and throws the right shadow. draw(ctx, w, h, ...values) on a clear canvas; .set(...values) redraws.
 *  thick: cardboard edge in world units. edge: its colour. crisp: hard pixels for sprites. Call .face(cam) to keep it turned to the camera like an old game. */
export function card(w, h, px, draw, { thick = 0, edge = '#b98f63', crisp = false, glow = 0 } = {}) { const g = new THREE.Group(), c = K.canvas(px, px * h / w), x = c.getContext('2d'), tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; if (crisp) { tx.magFilter = tx.minFilter = THREE.NearestFilter; tx.generateMipmaps = false; }
  const o = { map: tx, alphaTest: .5, side: THREE.DoubleSide, roughness: .95 }, dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tx, alphaTest: .5, side: THREE.DoubleSide }), geo = new THREE.PlaneGeometry(w, h); geo.translate(0, h / 2, 0); const n = thick ? 6 : 1;
  for (let i = 0; i < n; i++) { const m = mesh(geo, i === n - 1 ? new THREE.MeshStandardMaterial({ ...o, emissive: '#fff', emissiveMap: tx, emissiveIntensity: glow }) : new THREE.MeshStandardMaterial({ ...o, color: '#000', emissive: lin(edge), emissiveIntensity: .55 }), { at: [0, 0, thick * (i / Math.max(1, n - 1) - 1)] }); m.customDepthMaterial = dm; g.add(m); }
  let was; g.set = (...v) => { const k = JSON.stringify(v); if (k === was) return; was = k; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); draw(x, c.width, c.height, ...v); tx.needsUpdate = true; }; g.face = (cam) => { g.rotation.y = Math.atan2(cam.position.x - g.position.x, cam.position.z - g.position.z); }; return g; }
/** Camera pose for a board-game view with almost no perspective. tall: how many units fit in the height. turn 45 and tilt 35 are the classic ones. */
export function iso(center, tall, { turn = 45, tilt = 35 } = {}) { const f = 5, d = tall / 2 / Math.tan(f * Math.PI / 360), a = turn * Math.PI / 180, b = tilt * Math.PI / 180; return { pos: [center[0] + d * Math.sin(a) * Math.cos(b), center[1] + d * Math.sin(b), center[2] + d * Math.cos(a) * Math.cos(b)], look: center, fov: f, focus: center, lens: 0, hand: 0, away: d }; }

// ------------------------------------------------------------------ the gallery: themes.txt
const LIGHT = { noon: { from: [2.5, 9, 4], power: 3.6, fill: 1.5 }, low: { from: [8, 3.6, 4], power: 3.8, fill: 1.3 }, back: { from: [4, 5, -8], power: 4, fill: 2 }, side: { from: [-9, 5, 3], power: 3.4, fill: 1.5 }, lamp: { from: [-3, 6, 7], power: 2.6, fill: 1.2 }, night: { from: [5, 8, 6], power: 1.5, fill: 1.5 }, flat: { from: [-3, 8, 8], power: 1.7, fill: 2.4 }, fog: { from: [-3, 9, 5], power: 1.8, fill: 2, haze: .055 } };
/** Reads one theme by number or name: { n, name, family, color: { ground, main, second, spark, high, low }, options, build, idea, stage } . Give `stage` to stage(): stage(canvas, { W, H, DPR, ...T.stage }) */
export async function theme(id, url = new URL('./themes.txt', import.meta.url)) { const L = (await (await fetch(url)).text()).split('\n'); let fam = null, base = {}; const opt = (s) => Object.fromEntries(s.trim().split(/\s+/).filter(x => x.includes('=')).map(x => x.split('=')));
  for (const l of L) { if (l.startsWith('## ')) { const [a, b] = l.slice(3).split('|'); fam = a.trim(); base = opt(b); continue; } const c = l.split('|').map(s => s.trim()); if (c.length !== 6 || (c[0] !== String(id) && c[1].toLowerCase() !== String(id).toLowerCase())) continue;
    const o = { ...base, ...opt(c[2]) }, h = c[3].split(/\s+/).map(x => '#' + [...x].map(y => y + y).join('')), color = { ground: h[0], main: h[1], second: h[2], spark: h[3], high: h[4], low: h[5] }, li = LIGHT[o.light] || LIGHT.noon, look = { bloom: .8, rim: 1, ...LOOKS[o.look || 'gouache'] };
    const mixed = K.mix(color.high, '#777777', .35); look.cool = K.mix(look.cool, color.high, .45); for (const [a, b] of [['px', 'pixel'], ['snap', 'snap'], ['cell', 'cell'], ['ink', 'ink'], ['bare', 'bare'], ['sat', 'sat'], ['dither', 'dither'], ['depth', 'depth']]) if (o[a] !== undefined) look[b] = +o[a]; if (o.fin) look.finish = o.fin;
    look.paper = o.paper === 'low' ? color.low : o.paper === 'high' ? color.high : '#f3ead6'; look.second = color.spark; if (o.bare || ['cross', 'copy', 'riso', 'leaded', 'lines'].includes(o.fin)) look.inkColor = o.line === 'main' ? color.main : o.line === 'low' ? color.low : o.line === 'spark' ? color.spark : color.ground;
    const all = Object.values(color); if (o.colours === 'only') { look.palette = [...all, '#15121c', K.mix(color.main, '#000000', .5), K.mix(color.second, '#000000', .45), K.mix(color.ground, '#ffffff', .35), K.mix(color.main, '#ffffff', .4), '#a8683e', '#6e4028']; } if (o.map) look.map = o.map === 'heat' ? ['#0a0a33', '#5a1a8c', '#d8325a', '#ff9a2e', '#fff6c0'] : [...all].sort((a, b) => K.rgb(a).reduce((s, v) => s + v) - K.rgb(b).reduce((s, v) => s + v)).filter((_, i, A) => o.map === 'all' || i === 0 || i === A.length - 1 || (o.map === 'three' && i === 3));
    return { n: +c[0], name: c[1], family: fam, color, options: o, build: c[4], idea: c[5], stage: { look, sky: color.high === color.low ? color.low : [color.high, color.low], haze: +(o.haze ?? li.haze ?? .004), key: { from: li.from, power: li.power, color: K.mix('#fff2dc', color.spark, .12) }, fill: { up: K.mix(color.high, '#ffffff', .45), down: K.mix(color.ground, mixed, .3), power: li.fill } } }; }
  throw Error(`no theme called ${id}`); }

// ------------------------------------------------------------------ the stage: one key light, soft fill, camera, ink, contact shade, focus, colour
/** sky: one colour, or a list from top to bottom. */
export function stage(canvas, { W, H, DPR = 1, look = 'gouache', sky = '#26304a', haze = .0, key = {}, fill = {} } = {}) {
  LOOK = typeof look === 'string' ? LOOKS[look] : look; const R = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }); R.setPixelRatio(DPR); R.setSize(W, H, false); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.outputColorSpace = THREE.LinearSRGBColorSpace;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, W / H, .05, 200); if (Array.isArray(sky)) { const c = K.canvas(8, 512), g = c.getContext('2d'), a = g.createLinearGradient(0, 0, 0, 512); sky.forEach((s, i) => a.addColorStop(i / (sky.length - 1), s)); g.fillStyle = a; g.fillRect(0, 0, 8, 512); const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; scene.background = x; } else scene.background = lin(sky);
  if (haze) scene.fog = new THREE.FogExp2(Array.isArray(sky) ? sky.at(-1) : sky, haze);
  const k = { from: [-4, 7, 5], to: [0, 0, 0], color: '#ffe2b8', power: 3, reach: 6, blur: 5, ...key }, sun = new THREE.DirectionalLight(k.color, k.power); sun.position.set(...k.from); sun.target.position.set(...k.to); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -k.reach, right: k.reach, top: k.reach, bottom: -k.reach, near: .1, far: 60 }); sun.shadow.radius = k.blur; sun.shadow.bias = -.0012; sun.shadow.normalBias = .035; scene.add(sun, sun.target);
  if (LOOK.rim) { const b = new THREE.DirectionalLight(k.color, k.power * .45 * LOOK.rim); b.position.set(-k.from[0], Math.max(4, k.from[1] * .8), -Math.abs(k.from[2]) - 5); scene.add(b); }
  const f = { up: '#9fb2e0', down: '#6b4a35', power: 1.1, ...fill }, hemi = new THREE.HemisphereLight(f.up, f.down, f.power); scene.add(hemi);
  const pix = LOOK.pixel || 0, w = pix ? Math.round(pix * W / H) : W * DPR, h = pix || H * DPR, depth = new THREE.DepthTexture(w, h, THREE.UnsignedIntType), rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: pix ? 0 : 4, depthTexture: depth });
  const post = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: rt.texture }, z: { value: depth }, px: { value: new THREE.Vector2(1 / w, 1 / h) }, near: { value: cam.near }, far: { value: cam.far }, focus: { value: 5 }, lens: { value: 0 }, ink: { value: LOOK.ink }, inkC: { value: lin(LOOK.inkColor) }, sat: { value: LOOK.sat }, ao: { value: .8 }, aoR: { value: .22 }, tanH: { value: .3 }, asp: { value: W / H }, sd: { value: 0 }, vig: { value: .28 }, dim: { value: 0 }, bare: { value: LOOK.bare || 0 }, away: { value: 1 }, bl: { value: null }, bs: { value: LOOK.bloom || 0 }, sheet: { value: lin(LOOK.paper || '#f4ecd8') }, unit: { value: Math.max(h / 1920, .3) } },
    vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `varying vec2 u; uniform sampler2D c, z; uniform vec2 px; uniform vec3 inkC; uniform float near, far, focus, lens, ink, sat, ao, aoR, tanH, asp, sd, vig, dim, unit, bare, away, bs; uniform vec3 sheet; uniform sampler2D bl;
      float D(vec2 p){ float d = texture2D(z, p).x*2. - 1.; return 2.*near*far/(far + near - d*(far - near)); }
      vec3 P(vec2 p){ float d = D(p); return vec3((p*2. - 1.)*vec2(tanH*asp, tanH)*d, -d); }
      float ign(vec2 p){ return fract(52.9829189*fract(dot(p, vec2(.06711056, .00583715)))); }
      float coc(float d){ return clamp(abs(d - focus)/d*lens, 0., 1.)*17.*unit; }
      vec3 shade(vec2 p){ vec3 o = texture2D(c, p).rgb; return min(o, 6.); }
      void main(){ float d = D(u), jit = ign(gl_FragCoord.xy + sd*5.588), R0 = coc(d); vec3 col = shade(u); float sum = 1.;
        if (lens > 0.) for (int i = 1; i < 40; i++) { float fi = float(i), r = sqrt((fi + jit*.7)/40.)*17.*unit, a = fi*2.39996 + jit*6.283; vec2 q = u + vec2(cos(a), sin(a))*r*px; float dq = D(q), cq = coc(dq); float lim = dq > d ? min(cq, R0*1.6) : cq; float wt = smoothstep(r - 1.5*unit, r + 1.5*unit, lim); col += shade(q)*wt; sum += wt; }
        col /= sum;
        vec3 p0 = P(u), nx = P(u + vec2(px.x, 0.)) - p0, nx2 = p0 - P(u - vec2(px.x, 0.)), ny = P(u + vec2(0., px.y)) - p0, ny2 = p0 - P(u - vec2(0., px.y)); if (abs(nx2.z) < abs(nx.z)) nx = nx2; if (abs(ny2.z) < abs(ny.z)) ny = ny2; vec3 n = normalize(cross(nx, ny));
        float occ = 0.; for (int i = 0; i < 20; i++) { float fi = float(i) + jit, r = (fi + .5)/20., a = fi*2.39996 + jit*6.283; vec2 q = u + vec2(cos(a)/asp, sin(a))*r*aoR/(d*tanH*2.); vec3 v = P(q) - p0; float l = length(v) + 1e-4; occ += max(dot(v/l, n) - .12, 0.)*smoothstep(aoR*1.6, aoR*.4, l); }
        float sh = 1. - ao*clamp(occ/20.*2.6, 0., 1.)*(1. - .7*clamp(R0/12., 0., 1.)); col *= mix(vec3(.30, .22, .30), vec3(1.), sh); if (bs > 0.) col += texture2D(bl, u).rgb*bs;
        float e = 1.35*unit; vec2 ex = vec2(px.x*e, 0.), ey = vec2(0., px.y*e); float g = abs(D(u + ex) + D(u - ex) - 2.*d) + abs(D(u + ey) + D(u - ey) - 2.*d); float line = smoothstep(.010, .035, g/d*away)*(1. - clamp(R0/5., 0., 1.))*smoothstep(80., 30., d/away); col = mix(col, sheet*(.86 + .14*smoothstep(.0, .5, dot(col, vec3(.33)))), bare); col = mix(col, inkC, line*ink);
        col *= 1. - dim; float L = dot(col, vec3(.2126, .7152, .0722)); col = max(mix(vec3(L), col, sat), 0.); col *= 1. - vig*smoothstep(.35, .95, length((u - .5)*vec2(asp*1.25, 1.)));
        vec3 kn = vec3(.62), ov = max(col - kn, 0.); col = min(col, kn) + (1. - kn)*(1. - exp(-ov/(1. - kn)));
        col = mix(col*12.92, 1.055*pow(max(col, 1e-5), vec3(1./2.4)) - .055, step(.0031308, col)); gl_FragColor = vec4(col + (ign(gl_FragCoord.xy + 9.) - .5)/255., 1.); }` });
  const pal = (LOOK.palette || []).map(lin).map(c => c.convertLinearToSRGB()), small = pix ? new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false }) : null;
  const up = pix ? new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: small.texture }, sz: { value: new THREE.Vector2(w, h) }, di: { value: LOOK.dither ?? .5 }, lv: { value: LOOK.depth || 12 }, ...(pal.length ? { pal: { value: pal.map(c => new THREE.Vector3(c.r, c.g, c.b)) } } : {}) }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `varying vec2 u; uniform sampler2D c; uniform vec2 sz; uniform float di, lv; ${pal.length ? `uniform vec3 pal[${pal.length}];` : ''}
      float b2(vec2 a){ a = floor(a); return fract(a.x/2. + a.y*a.y*.75); } float b8(vec2 a){ return b2(a*.25)*.0625 + b2(a*.5)*.25 + b2(a); }
      void main(){ vec2 p = floor(u*sz); vec3 x = texture2D(c, (p + .5)/sz).rgb; float d = (b8(p)*.76 - .5)*di;
        ${pal.length ? `x += d*.22; float m = 1e9; vec3 o = x; for (int i = 0; i < ${pal.length}; i++) { vec3 e = (x - pal[i])*vec3(.55, .75, .45); float q = dot(e, e); if (q < m) { m = q; o = pal[i]; } } x = o;` : 'x = floor(x*lv + d + .5)/lv;'} gl_FragColor = vec4(x, 1.); }` }) : null;
  // soft light around bright things: a small blurred copy of everything brighter than white
  const bw = Math.max(8, w >> 3), bh = Math.max(8, h >> 3), glowT = LOOK.bloom ? [0, 1].map(() => new THREE.WebGLRenderTarget(bw, bh, { type: THREE.HalfFloatType, depthBuffer: false })) : null;
  const blur = glowT ? new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: null }, d: { value: new THREE.Vector2() }, first: { value: 1 } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: 'varying vec2 u; uniform sampler2D c; uniform vec2 d; uniform float first; void main(){ vec3 s = vec3(0.); float n = 0.; for (int i = -9; i < 10; i++) { float w = exp(-float(i*i)/32.); vec3 v = min(texture2D(c, u + d*float(i)).rgb, 5.); if (first > .5) v *= smoothstep(1.05, 2.0, max(v.r, max(v.g, v.b))); s += v*w; n += w; } gl_FragColor = vec4(s/n, 1.); }' }) : null;
  if (glowT) post.uniforms.bl.value = glowT[1].texture;
  // the last pass: what the picture is made of
  const fin = Math.max(0, FINISHES.indexOf(LOOK.finish || 'none')), ramp = LOOK.map || [], last = fin || ramp.length, FW = W * DPR, FH = H * DPR, whole = last ? new THREE.WebGLRenderTarget(FW, FH, { depthBuffer: false }) : null, tone = (h) => { const c = lin(h).convertLinearToSRGB(); return new THREE.Vector3(c.r, c.g, c.b); };
  const made = last ? new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: whole.texture }, sz: { value: new THREE.Vector2(FW, FH) }, cs: { value: (LOOK.cell || 14) * FH / 1920 }, t: { value: 0 }, sheet: { value: tone(LOOK.paper || '#f4ecd8') }, inkC: { value: tone(LOOK.inkColor || '#1c1720') }, second: { value: tone(LOOK.second || '#e2583e') }, ...(ramp.length ? { ramp: { value: ramp.map(tone) } } : {}) }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `varying vec2 u; uniform sampler2D c; uniform vec2 sz; uniform float cs, t; uniform vec3 sheet, inkC, second; ${ramp.length ? `uniform vec3 ramp[${ramp.length}];` : ''} ${NOISE}
      float lum(vec3 v){ return dot(v, vec3(.299, .587, .114)); } vec3 S(vec2 p){ return texture2D(c, clamp(p/sz, .001, .999)).rgb; } mat2 rot(float a){ return mat2(cos(a), -sin(a), sin(a), cos(a)); }
      float dot2(vec2 p, float a, float v, float s){ vec2 f = fract(rot(a)*p/s) - .5; return smoothstep(.06, -.06, length(f) - .72*sqrt(clamp(1. - v, 0., 1.))); }
      float hatch(vec2 p, float a, float v, float s){ vec2 q = rot(a)*p; q.y += (vn(vec3(q/s*.18, 2.)) - .5)*s*.9; float w = clamp(1. - v, 0., 1.)*.52; return smoothstep(.08, -.04, abs(fract(q.y/s) - .5) - w); }
      void main(){ vec2 p = u*sz, q = floor(p/cs), f = fract(p/cs), m = (q + .5)*cs; vec3 x = S(p); float r = length(f - .5), k = h31(vec3(q, 3.));
        ${{ none: '', dots: 'x = mix(sheet, x*.80, dot2(p, .785, lum(x)*1.06, cs));', lines: 'x = mix(sheet, mix(inkC, x*.45, .35), hatch(p, .35, lum(x)*1.15, cs));',
    cross: 'float L = lum(x); float a = max(hatch(p, .7, L*1.25 + .10, cs), max(hatch(p, -.75, L*1.6 + .30, cs), hatch(p, .05, L*2.4 + .45, cs))); x = mix(sheet, inkC, a*.88);',
    riso: 'float a = dot2(p + cs*.4, .26, lum(S(p + cs*.4))*1.05, cs), warm = clamp((x.r - x.b)*1.6 + .15, 0., 1.), b = dot2(p - cs*.35, 1.30, 1. - warm*.8, cs*1.1); x = sheet*mix(vec3(1.), inkC, a)*mix(vec3(1.), second, b*.92); x *= .95 + .08*h31(vec3(p, 1.));',
    copy: 'float L = lum(x) + (h31(vec3(p, 2.)) - .5)*.38 + (vn(vec3(p.x/sz.x*60., 1., 1.)) - .5)*.10; x = mix(inkC, sheet, smoothstep(.38, .50, L)); x *= 1. - .25*step(.9985, h31(vec3(floor(p/3.), 5.)));',
    wash: 'vec2 w = (vec2(fbm(vec3(p/90., 1.)), fbm(vec3(p/90., 7.))) - .5)*26.; vec3 a = S(p + w), b = (S(p + w + vec2(9., 0.)) + S(p + w - vec2(9., 0.)) + S(p + w + vec2(0., 9.)) + S(p + w - vec2(0., 9.)))*.25; float e = length(a - b); x = mix(a, sheet, .26 + .30*fbm(vec3(p/160., 3.))); x *= 1. - e*1.1; x *= .93 + .12*vn(vec3(p/3., 2.));',
    paper: 'x *= .88 + .20*vn(vec3(p.x/2.5, p.y/9., 1.)); x = mix(x, sheet, .10 + .10*vn(vec3(p/40., 4.)));',
    crt: 'vec2 v = u*2. - 1.; v *= 1. + .05*dot(v.yx, v.yx); vec2 w = (v*.5 + .5)*sz; x = vec3(S(w + vec2(3., 0.)).r, S(w).g, S(w - vec2(3., 0.)).b); float s = .5 + .5*sin(w.y/cs*6.2832); x *= .72 + .42*s; x *= .92 + .10*vec3(step(mod(w.x, 6.), 2.), step(2., mod(w.x, 6.))*step(mod(w.x, 6.), 4.), step(4., mod(w.x, 6.))); x *= 1.18*step(abs(v.x), 1.)*step(abs(v.y), 1.);',
    vhs: 'float l = floor(p.y/cs), j = (h31(vec3(l, floor(t*15.), 1.)) - .5)*3. + 60.*smoothstep(.04, 0., u.y)*sin(u.y*300. + t*40.); vec2 w = p + vec2(j, 0.); vec3 a = S(w), b = (S(w + vec2(14., 2.)) + S(w + vec2(22., 0.)) + S(w - vec2(6., 0.)))/3.; x = vec3(lum(a)) + (b - vec3(lum(b)))*1.25; x += (h31(vec3(floor(p/2.), floor(t*30.))) - .5)*.10; x = x*.92 + .04;',
    led: 'x = S(m); x = x*x*2.1*smoothstep(.46, .26, r) + x*.10*smoothstep(.9, .3, r);', bead: 'x = S(m)*(.90 + .2*k); vec2 g = f - .5; x *= .62 + .75*clamp(.5 + dot(g, vec2(-.7, .9)), 0., 1.); x += .35*smoothstep(.12, .0, length(g - vec2(-.14, .18))); x *= smoothstep(.51, .44, r); x *= .45 + .55*smoothstep(.07, .13, r);',
    stitch: 'x = S(m)*(.92 + .16*k); float d1 = abs(f.x - f.y), d2 = abs(f.x + f.y - 1.); float a = max(smoothstep(.30, .12, d1), smoothstep(.30, .12, d2)*.86); x = mix(sheet*.62, x*(.78 + .30*a), a);',
    knit: 'vec2 g = p/cs; float side = step(.5, fract(g.x)); g.y += (abs(fract(g.x) - .5) - .25)*1.5; vec2 id = floor(g); vec2 h = fract(g); x = S(vec2((floor(p.x/cs) + .5)*cs, (id.y + .5)*cs)); float e = min(h.y, 1. - h.y), ex = min(fract(h.x*2.), 1. - fract(h.x*2.)); x *= .55 + .62*smoothstep(0., .30, e)*smoothstep(0., .28, ex); x *= .93 + .14*vn(vec3(p/2., 1.));',
    weave: 'float o = mod(q.x + q.y, 2.); x = S(m)*(.92 + .16*k); float a = o > .5 ? f.x : f.y; x *= .55 + .62*sin(a*3.1416); x *= .90 + .16*vn(vec3(o > .5 ? p*vec2(.8, .1) : p*vec2(.1, .8), 1.));',
    tile: 'vec2 g = p + (vec2(vn(vec3(q, 1.)), vn(vec3(q, 9.))) - .5)*cs*.35; q = floor(g/cs); f = fract(g/cs); k = h31(vec3(q, 3.)); x = S((q + .5)*cs)*(.80 + .42*k); float e = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y)); x = mix(sheet*.72, x, smoothstep(.05, .11, e)); x += .10*step(.9, k);',
    studs: 'x = S(m); float e = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y)); x *= .72 + .28*smoothstep(.0, .06, e); float a = smoothstep(.33, .30, r); x *= 1. + a*.10 + .35*smoothstep(.05, .0, abs(r - .31))*sign(dot(f - .5, vec2(-.6, .8)));',
    leaded: 'float d1 = 9., d2 = 9.; vec2 id; for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) { vec2 g = vec2(float(i), float(j)), o = vec2(h31(vec3(q + g, 1.)), h31(vec3(q + g, 7.))); float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; id = (q + g + o)*cs; } else if (d < d2) d2 = d; } x = S(id); x = x*x*1.35 + x*.25; x *= .82 + .36*vn(vec3(p/30., 2.)); x = mix(inkC, x, smoothstep(.05, .10, d2 - d1));' }[FINISHES[fin]]}
        ${ramp.length ? `float g = clamp(lum(x), 0., .9999)*${(ramp.length - 1).toFixed(1)}; vec3 o = ramp[0]; for (int i = 0; i < ${ramp.length - 1}; i++) if (g >= float(i)) o = mix(ramp[i], ramp[i + 1], g - float(i)); x = o;` : ''} gl_FragColor = vec4(x, 1.); }` }) : null;
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), post), qs = new THREE.Scene(), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; qs.add(quad);
  const S = { W, H, scene, cam, sun, hemi, post: post.uniforms, renderer: R, look: LOOK, add: (...o) => { scene.add(...o); return o[0]; },
    /** pose: {pos, look, fov, roll, focus (a point or a distance), lens (blur 0..1)} */
    render(t, pose) { cam.position.set(...pose.pos); cam.up.set(Math.sin(pose.roll || 0), Math.cos(pose.roll || 0), 0); cam.lookAt(...pose.look); cam.fov = pose.fov || 30; const aw = pose.away || 0; cam.near = aw ? aw * .4 : .05; cam.far = aw ? aw * 2.5 : 200; post.uniforms.near.value = cam.near; post.uniforms.far.value = cam.far; post.uniforms.away.value = Math.max(1, aw / 14); if (scene.fog) scene.fog.density = haze * (aw ? 14 / aw : 1); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
      const fo = pose.focus ?? pose.look, u = post.uniforms; u.focus.value = Array.isArray(fo) ? -V(fo).clone().applyMatrix4(cam.matrixWorldInverse).z : fo; u.lens.value = pose.lens ?? .5; u.tanH.value = Math.tan(cam.fov * Math.PI / 360); u.sd.value = Math.round(t * 960) % 61;
      R.setRenderTarget(rt); R.render(scene, cam); if (glowT) { quad.material = blur; blur.uniforms.c.value = rt.texture; blur.uniforms.first.value = 1; blur.uniforms.d.value.set(1.4 / bw, 0); R.setRenderTarget(glowT[0]); R.render(qs, qc); blur.uniforms.c.value = glowT[0].texture; blur.uniforms.first.value = 0; blur.uniforms.d.value.set(0, 1.4 / bh); R.setRenderTarget(glowT[1]); R.render(qs, qc); quad.material = post; } R.setRenderTarget(small || whole); R.render(qs, qc); if (small) { quad.material = up; R.setRenderTarget(whole); R.render(qs, qc); } if (made) { made.uniforms.t.value = K.still(t); quad.material = made; R.setRenderTarget(null); R.render(qs, qc); } quad.material = post; },
    /** A flat picture instead of a 3D one: draw(g, W, H) gets a clean 2D canvas every frame, then pixel, palette and finish steps run on it. See flat.js. */
    page(t, draw) { if (!S.sheet) { const cv = K.canvas(pix ? w : FW, pix ? h : FH), tx = new THREE.CanvasTexture(cv); tx.minFilter = tx.magFilter = THREE.LinearFilter; tx.generateMipmaps = false; tx.colorSpace = THREE.NoColorSpace; S.sheet = { cv, g: cv.getContext('2d'), tx, mat: new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: tx } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 u; uniform sampler2D c; void main(){ gl_FragColor = vec4(texture2D(c, u).rgb, 1.); }' }) }; if (up) up.uniforms.di.value *= .18; }
      const { cv, g, tx, mat } = S.sheet; g.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H); draw(g, W, H); tx.needsUpdate = true; quad.material = mat; R.setRenderTarget(small || whole); R.render(qs, qc); if (small) { quad.material = up; R.setRenderTarget(whole); R.render(qs, qc); } if (made) { made.uniforms.t.value = K.still(t); quad.material = made; R.setRenderTarget(null); R.render(qs, qc); } quad.material = post; },
    /** Where a point of the world is on the picture, in pixels. */
    see(p) { const v = V(p).clone().project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H, v.z < 1]; } };
  return S;
}

// ------------------------------------------------------------------ shots
/** shots: [{at: seconds, from: pose, to: pose, ease, join}] sorted by time. A pose: {pos, look, fov, roll, focus, lens}. `to` may leave out what does not change.
 *  join: 'cut' (default), or a number of seconds: the camera flies from where the last shot was. Cuts are put exactly on a frame.
 *  Give `move` seconds to finish early and hold; without it the move lasts the whole shot, slowly. */
export function shots(list, fps, duration, { hand = .006, seed = 3 } = {}) { const L = list.map((s, i) => ({ ...s, at: i ? Math.round(s.at * fps) / fps : 0 })); L.forEach((s, i) => { s.end = L[i + 1]?.at ?? duration; if (!(s.end > s.at)) throw Error(`shot ${i + 1} has no time: check the order`); });
  const N = ['pos', 'look', 'fov', 'roll', 'focus', 'lens'], mixv = (a, b, k) => Array.isArray(a) ? a.map((v, i) => K.lerp(v, b[i], k)) : K.lerp(a, b, k), blend = (a, b, k) => Object.fromEntries(N.filter(n => a[n] !== undefined || b[n] !== undefined).map(n => [n, a[n] === undefined ? b[n] : b[n] === undefined ? a[n] : typeof a[n] !== typeof b[n] ? (k < .5 ? a[n] : b[n]) : mixv(a[n], b[n], k)]));
  const own = (s, t) => { const u = K.span(t, s.at, s.at + (s.move || s.end - s.at)); return s.to ? blend({ focus: undefined, ...s.from }, { ...s.from, ...s.to }, (s.ease || (s.move ? K.inOut : (v) => v))(u)) : s.from; };
  const f = (t) => { const now = K.still(t), i = Math.max(0, L.findLastIndex(s => now >= s.at - 1e-6)), s = L[i]; let p = own(s, t); if (i && typeof s.join === 'number' && t < s.at + s.join) p = blend(own(L[i - 1], s.at), p, K.inOut(K.span(t, s.at, s.at + s.join)));
    const h = K.handheld(t, { seed, amp: 1 }), d = Math.hypot(...p.pos.map((v, j) => v - p.look[j])) * hand * (s.hand ?? 1); return { ...p, i, away: s.from.away, name: s.name, pos: [p.pos[0] + h.x * d, p.pos[1] + h.y * d, p.pos[2]], focus: p.focus ?? p.look, roll: (p.roll || 0) + h.roll * (s.hand ?? 1) }; };
  f.cuts = L.slice(1).filter(s => typeof s.join !== 'number').map(s => s.at); f.list = L; return f; }

// ------------------------------------------------------------------ words on the picture
/** script: one phrase per line or split by |, the important word in *stars*. Matched to the spoken words, so captions follow the voice. */
export function phrases(script, words) { const n = s => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), W = words.filter(w => n(w[0])); let i = 0;
  const L = script.split(/[|\n]/).map(s => s.trim()).filter(s => s && !s.startsWith('#')).map(s => { let hot = false; const w = s.split(/\s+/).map(x => { const a = x.startsWith('*'), z = /\*\W*$/.test(x); if (a) hot = true; const o = { text: x.replace(/\*/g, ''), hot }; if (z) hot = false; return o; });
    for (const o of w) { if (!n(o.text)) { o.at = i ? W[i - 1][2] : 0; continue; } if (!W[i] || n(W[i][0]) !== n(o.text)) throw Error(`phrases: the script says "${o.text}", the voice says "${W[i]?.[0] ?? 'nothing'}" (word ${i + 1})`); o.at = W[i][1]; o.end = W[i][2]; i++; } return { w, from: w[0].at, to: w.findLast(o => o.end)?.end ?? w[0].at }; });
  if (i < W.length) throw Error(`phrases: the voice goes on after the script ends ("${W[i][0]}")`); L.forEach((p, j) => p.out = L[j + 1] ? Math.min(p.to + .5, L[j + 1].from - .04) : p.to + .7); return L; }

/** Overlay for captions and labels. Everything it draws is also written down in `boxes`, so layout.py can check it. */
export function overlay(canvas, { W, H, DPR = 1, font = '"Avenir Next", "Segoe UI", "Noto Sans", sans-serif', ink = '#fff', back = '#16131a', accent = '#ffcf4a' } = {}) { canvas.width = W * DPR; canvas.height = H * DPR; const g = canvas.getContext('2d'), O = { g, boxes: [] };
  const box = (kind, text, x, y, w, h, size, a = 1) => { if (a > .4) O.boxes.push({ kind, text, x, y, w, h, size }); };
  O.clear = () => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, canvas.width, canvas.height); g.setTransform(DPR, 0, 0, DPR, 0, 0); O.boxes.length = 0; };
  /** Tell the checker where something important is (a face, a dial, the thing being explained). */
  O.keep = (name, x, y, w, h) => box('keep', name, x, y, w, h, 0);
  /** style: 'marker' (brushed bar), 'under' (drawn line), 'tape' (paper strip behind the phrase), 'color'. Words arrive with the voice. */
  O.caption = (list, t0, { y = .17, size = 68, style = 'marker', max = .9, weight = 600 } = {}) => { const t = K.still(t0), p = list.find(q => t >= q.from - .07 && t < q.out); if (!p) return;
    const f = hot => `${hot ? 800 : weight} ${size}px ${font}`, sp = size * .27; let rows = [[]], x = 0; for (const o of p.w) { g.font = f(o.hot); o.width = g.measureText(o.text).width; if (x && x + o.width > W * max) { rows.push([]); x = 0; } rows.at(-1).push(o); x += o.width + sp; }
    if (rows.length === 2 && rows[1].length === 1 && rows[0].length > 2) rows[1].unshift(rows[0].pop()); const lh = size * 1.26, y0 = H * y - lh * (rows.length - 1) / 2; g.textBaseline = 'middle'; g.textAlign = 'left'; const seed = Math.round(p.from * 100); let X0 = W, X1 = 0;
    rows.forEach((r, ri) => { const w = r.reduce((s, o) => s + o.width + sp, -sp); let X = (W - w) / 2; const Y = y0 + ri * lh; X0 = Math.min(X0, X); X1 = Math.max(X1, X + w);
      if (style === 'tape') { const k = K.out(K.span(t, p.from - .07, p.from + .12)); g.fillStyle = back; g.globalAlpha = .92; g.beginPath(); const l = X - size * .4, rr = l + (w + size * .8) * k; g.moveTo(l, Y - lh * .5 + 3 * K.hash(seed, ri)); g.lineTo(rr, Y - lh * .5 - 4 * K.hash(seed, ri + 5)); g.lineTo(rr - 6, Y + lh * .47); g.lineTo(l + 5, Y + lh * .5); g.fill(); g.globalAlpha = 1; }
      for (const o of r) { const k = K.out(K.span(t, o.at - .07, o.at + .09)); if (k > 0) { g.globalAlpha = k; const yy = Y + (1 - k) * size * .22;
          if (o.hot && style === 'marker') { const s = K.out(K.span(t, o.at - .05, o.at + .16)); g.fillStyle = accent; g.beginPath(); const a = X - size * .14, b = a + (o.width + size * .28) * s, h = size * .60; g.moveTo(a, yy - h + 5 * K.hash(seed, 1)); for (let i = 1; i <= 6; i++) g.lineTo(K.lerp(a, b, i / 6), yy - h + 7 * (K.hash(seed, i, 2) - .5)); g.lineTo(b + 5, yy + h * .9); for (let i = 5; i >= 0; i--) g.lineTo(K.lerp(a, b, i / 6), yy + h + 7 * (K.hash(seed, i, 3) - .5)); g.fill(); }
          g.font = f(o.hot); if (!(o.hot && style === 'marker') && style !== 'tape') { g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = size * .22 * DPR; g.shadowOffsetY = size * .04 * DPR; g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = size * .07; g.lineJoin = 'round'; g.strokeText(o.text, X, yy); }
          g.fillStyle = o.hot ? (style === 'marker' ? back : accent) : ink; g.fillText(o.text, X, yy); g.shadowColor = 'transparent'; g.shadowBlur = g.shadowOffsetY = 0;
          if (o.hot && style === 'under') K.pen(g, [[X, yy + size * .52], [X + o.width * .5, yy + size * .56], [X + o.width, yy + size * .5]], { k: K.out(K.span(t, o.at, o.at + .25)), width: size * .09, color: accent, seed }); g.globalAlpha = 1; } X += o.width + sp; } });
    box('caption', p.w.map(o => o.text).join(' '), X0, y0 - lh / 2, X1 - X0, lh * rows.length, size); };
  /** Label with a line to a point. from, to: seconds on screen. dx, dy: where the text sits, seen from the point, in pixels. */
  O.label = (S, point, text, t0, { from = 0, to = 1e9, dx = 160, dy = -160, size = 44, color = ink } = {}) => { const t = K.still(t0); if (t < from || t > to) return; const [x, y, front] = S.see(point); if (!front) return; const a = K.out(K.span(t, from, from + .3)), o = 1 - K.into(K.span(t, to - .18, to)); g.font = `700 ${size}px ${font}`; const w = g.measureText(text).width, side = dx < 0 ? -1 : 1, ex = K.clamp(x + dx, side < 0 ? 70 + w : 70, side < 0 ? W - 70 : W - 70 - w), ey = y + dy, tx = side < 0 ? ex - w : ex; g.globalAlpha = o;
    g.lineCap = 'round'; for (const [lw, c] of [[9, 'rgba(0,0,0,.45)'], [4, color]]) { g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); g.moveTo(x, y); g.lineTo(K.lerp(x, ex, Math.min(1, a * 1.6)), K.lerp(y, ey, Math.min(1, a * 1.6))); if (a > .6) g.lineTo(ex + side * w * (a - .6) / .4, ey); g.stroke(); } g.fillStyle = color; g.beginPath(); g.arc(x, y, 9 * a, 0, 7); g.fill();
    if (a > .5) { g.globalAlpha = o * K.span(a, .5, .9); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.shadowColor = 'rgba(0,0,0,.7)'; g.shadowBlur = 14 * DPR; g.fillStyle = color; g.fillText(text, tx, ey - size * .32); g.fillText(text, tx, ey - size * .32); g.shadowBlur = 0; g.shadowColor = 'transparent'; box('label', text, tx, ey - size * 1.2, w, size * 1.2, size, o * a); } g.globalAlpha = 1; };
  return O; }
