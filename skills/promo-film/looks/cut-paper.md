# Cut paper

Layers of card and coloured paper, lit by one real light, moved by hand.

**Reads at a glance:** a pale, slightly torn edge around every shape, visible fibres, soft shadows that differ with height.
**Breaks it:** clean vector edges, digital gradients, text floating as a page overlay, fast cameras, emoji.

## Materials
- `K.cutout(w, h, draw, { border, seed })` gives a shape with fibre, blotches and a rough border. Same `seed` for variants of one
  piece (blink, mouth), or the paper flickers when you swap them.
- Shadow says height: 4 to 8 px blur for a sticker, 20 to 40 for something that hovers. All shadows fall the same way.
- Inside a piece, let each colour drop a tiny shadow on the one below.
- Four to six papers, one of them patterned. Colours from your direction card, a little less pure than on a screen.
- In 3D: textured planes, roughness .9, alpha test .5, soft shadow maps, layers 0.2 to 0.6 units apart. Farther apart gives ghost blobs.

## Movement
- Pieces on 12 steps a second, camera smooth: `const s = K.onSteps(t, 12)`.
- Puppets turn at pins: shoulder, elbow, neck. Give the pin a visible brass split pin or hide it under a piece.
- Arrivals: unfold from the bottom edge, slide in from outside the frame, drop with a small turn. Not scaling up from nothing.
- Joins: turn the page, lift a flap, a hand takes the sheet away. A page curl:

```glsl
// uD: direction of the pull, uS: how far, uR: radius of the roll
float d = dot(p.xy, uD) - uS, th = 0.;
if (d > 0.) { float half_ = 3.14159 * uR;
  if (d < half_) { th = d / uR; p.xy -= uD * (d - uR * sin(th)); p.z = uR * (1. - cos(th)); }
  else { th = 3.14159; p.xy -= uD * (2. * d - half_); p.z = 2. * uR; } }
```

## Sound
Paper, card on wood, scissors, a room. Every landing gets a different rustle.

## Vary it
Newsprint and one colour; white on white with only shadows; kraft and string; torn magazine; shadow puppets behind a sheet; a pop-up book.

## Went wrong before
- Faces came out dark: radial gradients need an inner radius of 0.
- Two arms on one side after a pose change: hide one when the other appears, on the same frame.
- Mirrored print on the back of a turning sheet: give it a separate back.
