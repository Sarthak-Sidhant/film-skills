# Building the worlds

## Smallest page

Put it next to `assets/`. It must be served over http; `shoot.py` and `film.py` do that themselves.

```html
<!doctype html><meta charset="utf-8">
<style>body{margin:0;background:#111}#stage{position:relative;width:1080px;height:1920px}canvas{position:absolute;left:0;top:0;width:1080px;height:1920px}</style>
<div id="stage"><canvas id="world"></canvas><canvas id="text"></canvas></div>
<script type="module">
import * as K from './assets/kit.js'; import * as P from './assets/world.js';
const { THREE, paint, mesh, facet, block } = P, W = 1080, H = 1920, FPS = 30, D = 4, DPR = devicePixelRatio || 1, LAND = 2.0;
const S = P.stage(document.getElementById('world'), { W, H, DPR, look: 'lowpoly', sky: ['#4f86c6', '#f6d9a8'], key: { from: [5, 8, 4], reach: 5 } });      // make the stage before any material
const O = P.overlay(document.getElementById('text'), { W, H, DPR });
S.add(mesh(new THREE.BoxGeometry(12, .2, 12), paint({ color: '#c98f5a' }), { at: [0, -.1, 0] }));
const mango = S.add(mesh(facet(new THREE.IcosahedronGeometry(.4, 2), .03), paint({ color: '#f2a51e', second: '#c8452c', patch: .4 })));
const y = K.track([[0, 3], [1.2, 3], [LAND, .35], [D, .35]]);
const view = P.shots([{ at: 0, from: { pos: [0, 1.6, 7], look: [0, 1.4, 0], fov: 34, lens: .1 }, to: { pos: [0, 1.4, 6] } }], FPS, D);
function draw(t) { mango.position.y = y(t); mango.scale.y = 1 - .2 * K.ring(t - LAND, 3, 6); S.render(t, view(t)); O.clear(); O.label(S, mango.position.toArray(), 'mango', t, { from: 2.4 }); }
window.studio = { width: W, height: H, fps: FPS, duration: D, ready: document.fonts.load('700 48px "Avenir Next"'), seek: draw, cuts: view.cuts, hits: [LAND], boxes: () => O.boxes };
</script>
```

## Toolbox (`world.js`)

One unit is whatever you decide, but decide it: metres for streets, 10 cm for a kitchen shelf.

| Call | What for |
|---|---|
| `stage(canvas, { W, H, DPR, look, sky, haze, key: { from, to, color, power, reach, blur }, fill: { up, down, power } })` | the world. `sky` is a colour or a list from top to bottom. `reach`: half the size of the area that gets shadows; too large means blurry shadows |
| `paint({ color, second, patch, stroke, scale, relief, rough, metal, glow, opacity, code })` | every surface. `second` shows through in patches. `code` is GLSL that may change `base`, using `op`, the position in the object: stripes, bricks, painted bands |
| `mesh(geometry, material, { at, turn, scale, cast, receive })` | put something somewhere |
| `block(w, h, d, r)` | box with soft edges |
| `facet(geometry, amount, seed)` | any shape into uneven flat faces |
| `turned(outline, paintOptions, { inside, open, face })` | pots, bottles, wheels. `.cut(0..1)` opens it like a cake |
| `profile(points)` | smooth outline for `turned` |
| `rope(points, r)` | wires, arms, handles |
| `crowd(n, geometry, material, (i, t) => ({ p, s, r }))` | many of one thing. Call `.at(t)` each frame |
| `puffs(n, (i, t) => ({ p, s, a, r }), { color, soft })` | steam, dust, smoke. Call `.at(t)` each frame |
| `screen(w, h, px, (ctx, w, h, ...values) => {})` | signs, dials, slates. Call `.set(...values)`, at least once |
| `shots([{ at, from, to, move, join, hand, name }], fps, duration)` | camera. `move`: seconds until it stops. `join: .8`: flies there instead of cutting |
| `overlay(canvas, { W, H, DPR, font, accent })` | `.caption(phrases, t, { y, size, style })`, `.label(S, point, text, t, { from, to, dx, dy })`, `.keep(name, x, y, w, h)` |

A look is only numbers: `look: { ...P.LOOKS.pixel, pixel: 384, palette: [...] }`. Change some of them every time.

## From a theme

```js
const T = await P.theme(42), c = T.color;                                    // c.ground main second spark high low
const S = P.stage(canvas, { W, H, DPR, ...T.stage });                        // look, light, sky, haze and finish are set
```

`scripts/themes.py` deals three unused ones; also `42`, `--families`, `--family pixel`, `--find rain`, `--keep 42`. The list is `assets/themes.txt`,
one line each, so you can add your own.

`T.build` says how to build it, `T.idea` is a start. Handmade themes have `T.options.step`: move the figures with `K.onSteps(t, 12)`.

## Flat: no 3D at all

`S.page(t, draw)` gives you an empty 2D canvas for every frame, then runs the same pixel, palette and finish steps as the 3D worlds.
`brush()` in `flat.js` is the hand that draws on it: `cut`, `paint`, `crayon`, `chalk`, `print`, `line` or `pixel`.

```js
import { brush } from './assets/flat.js';
function draw(t) { S.page(t, (g) => {
  const F = brush(g, { style: T.options.flat, seed: 7, ink: S.look.inkColor, paper: S.look.paper, boil: K.onSteps(t, 6) * 6 % 3 | 0, unit: S.look.pixel ? 1920 / S.look.pixel : 4 });
  F.sky(0, 0, W, 1300, c.high, c.low); F.rect(-20, 1300, W + 40, 640, c.ground);
  F.at(x(t), 1500, 1, () => { F.oval(0, -100, 120, 100, c.main); F.line([[-60, 0], [60, 0]], c.second, 12); }, { turn: .1 });      // move, scale, turn a group
}); }
```

- `rect oval poly blob line glow sky grain at`. Options of a shape: `shade: 0` no dark side, `line: false` no outline, `lift: 1` paper shadow, `r` round corners.
- `boil` redraws the wobble a few times a second. Leave it at 0 for pixel and cut paper. More than 8 a second looks like a fault.
- `F.edge = 3` before the hero gives it a thin dark edge when it has the colour of the background.
- Depth without 3D: layers that move at different speeds, `lift`, and things in front that are cut by the frame.
- Draw your own things. There is no box of ready pictures, on purpose: the same cat in every reel is slop too.

## 2.5D

`card(w, h, px, draw, { thick, edge })` is a flat drawing with a thickness that stands in the 3D world; `.face(cam)` turns it to the camera.
`iso([x, y, z], tall, { turn, tilt })` is a camera from above with almost no perspective, for toy cities and board games.

## Finishes

What the picture is made of, for flat and 3D: `look: { ...P.LOOKS.poster, finish: 'stitch', cell: 16 }`. One of `dots lines cross riso copy wash paper crt vhs
led bead stitch knit weave tile studs leaded`. `cell` is the size of one stitch or dot at 1920 high. Big cells need big shapes: a face of
four stitches is not a face. `map: ['#dark', ..., '#light']` recolours by brightness. `bare: 1, ink: 1` leaves only lines.
`bloom` and `rim` (themes set them) make lamps glow and lift things off the background.

## Low-poly

- **Few, large, uneven faces.** 60 to 600 triangles per object. A sphere with 5,000 faces and flat shading is not low-poly, it is noise.
- Exaggerate the proportions: short legs, big head, fat tyres.
- One strong sun, coloured shadow (`cool`), sky in two to four colours, and far hills with the sky's colour in them.
- Faces: two boxes for eyes. The head turn does the acting. Horizontal pupils make a goat, brows make an uncle.
- Glass: `opacity: .2`, or nobody sees the driver.
- Weak spot: large empty ground. Give the road a crack, patches, painted stones.

## Pixel art

- `pixel` is the picture height in pixels. 1920 must divide evenly by it: 192, 240, 320, 384, 480. 240 is chunky, 384 can hold a face.
- **Give it a palette of 12 to 18 colours**, dark to light, with two or three skin and wood tones. Without skin tones, faces turn red. Dithering mixes the rest.
- Things under about 4 pixels disappear. An eye needs 3 by 4.
- Move the scene on 15 steps a second: `const t = K.onSteps(T, 15)`. Use `--blur 1 --grain 0`.
- In a dark scene give people, animals and hands a little `glow` (.3 to .6), or they sink into the night.
- Camera straight on, long lens (`fov` about 20, far away), moves only up or sideways. A free orbit makes pixels crawl.
- Signs: a normal font at a large size through `screen()` survives; body text does not.

## Old console

- `console` has low resolution, few colours, and corners that jump on a grid (`snap`). The wobble needs movement: a slowly gliding camera.
- Boxes with 4 to 8 sided cylinders. Big flat walls split into pieces, or they do not wobble.
- `haze` around .06 to .12 and a sky in the same colour. The world ends in fog, and that is the mood.
- Plain daylight or office light. Do not add horror; ordinary is stranger.

## Painted: gouache, poster, crayon, toy, dusk

- Round, thick, soft edges. Paper-thin walls look like a computer model, so make a cut wall two to three times thicker than real and colour the cut (`inside`).
- Little detail, but each with a thickness: knob, rivet, lid.
- `relief: .05` on small things, or they look like gravel.
- See-through water and steam: count and speed of the bits must follow the real quantity.
- `poster` has an ink line, `gouache` broken light steps, `crayon` rough strokes, `toy` smooth plastic, `dusk` blue shadows. The difference is
  small. Shape and colour have to do the rest.

## Mistakes we made, so you do not have to

| It looked like | Cause and cure |
|---|---|
| dark stripes on walls | the shadow map. Smaller `reach`, or light less flat to the wall |
| captions fight with a sign behind them | hide the sign in that shot, or frame it lower |
| arm longer than the picture vanished or became a string of beads | draw only the visible part, and put the pieces closer together |
| camera drove through the car | keep twice the width of the vehicle, look at the sheet with 0.2 s steps |
| character faces the camera with the back of the head | print the angles: 0 looks at +z, usually the camera |
| objects at the edge cut in half | the vertical picture is narrow. At distance d you see about `2 * d * tan(fov/2) * 0.56` in width |
| a thing leaves a ghost when it jumps | use `K.still(t)` for jumps, `K.onSteps` for steps |
