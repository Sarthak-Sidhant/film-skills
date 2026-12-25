# Clay

A small set on a table, pushed around by thumbs, photographed twelve times a second.

**Reads at a glance:** soft dents, thumb marks, one big soft lamp, shapes a hand could make, everything a bit too round.
**Breaks it:** straight edges, smooth motion, plastic highlights, thin parts, small text.

## Materials
- Three layers of surface: big dents (1/3 of the object), thumb marks (patches with fine ridges), tiny specks. All in the object's own space.
- Broad weak highlight. Light bleeds a little into the shadow side: wrap the light by 0.25 to 0.4.
- Colour in the lump, not painted on: each piece one colour, slight streaks where two were kneaded.
- Easy route without a library: one distance-field shader, with value noise for the dents and `smin` to press parts together.
- Lettering: roll it as snakes of clay, or press it into a slab. Short words only.

```glsl
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }  // pressed together
float dents = .030 * (noise(p * 3.2 + boil) - .5) + .012 * (noise(p * 9. + boil * 1.7) - .5);                        // boil: new value 6 times a second
```

## Movement
- Scene on 12 steps, surface re-made on 6, camera smooth or also on 12. Never the surface on every frame: it fizzes.
- Squash before, stretch during, squash on landing, same volume. Big shapes 10 to 20%.
- Things change by being re-made: a ball becomes a bird in five steps, with real in-between lumps.

## Sound
Soft pats, squeaks, a pop, a wooden table. Dry, close, no echo.

## Vary it
Plasticine relief on a board; unfired terracotta in hard sun; dough and flour; wax with a flame behind; soap carving.

## Went wrong before
- Too bright: pale clay clips fast. Keep the key so the brightest side stays under 90%.
- Holes inside the model when a lid lifts: look at every part from the angle the camera gets.
- The set filled a third of the frame. Clay wants to be close.
