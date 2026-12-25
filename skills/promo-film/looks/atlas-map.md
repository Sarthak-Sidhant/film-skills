# Paper atlas map

A printed map comes alive: relief, borders, pins, columns that rise from real places.

**Reads at a glance:** printed paper, engraved coast lines, serif place names, long lens, shallow focus.
**Breaks it:** flat colour fills, neon, satellite pictures, labels without a halo, a visible edge of the paper by accident.

## Data first
- Get outlines and points from a source you may use, and note it. Credit it on screen or in the post if it asks for that.
- Disputed borders: ask the user which version applies where the film is shown.
- Check three places you know against another map before you draw anything pretty. Mirrored and shifted maps are common.
- One number per column or colour, with a legend. Same scale through the whole film.

## Materials
- Paint the map once, large (6000 to 8000 px), in this order: sea, water lines, coast shadow, land, relief, borders, names, sea names.
- Relief: light from the same side as the 3D sun, or hills turn into holes.
- Focus blur as two passes, strongest at top and bottom of the frame:

```glsl
float r = maxR * smoothstep(focusHalf, focusHalf + .34, abs(uv.y - focusY)); vec4 s = vec4(0.); float w = 0.;
for (int i = -10; i <= 10; i++) { float x = float(i) / 10., g = exp(-x * x * 2.2); s += texture(tex, uv + dir * px * x * r) * g; w += g; }
```

## Movement
- Flights 1.4 to 1.8 s, higher in the middle, starting on the word that names the place.
- Columns rise in a wave across the land with uneven delays, then stop. When one region matters, the others sink flat, not just fade.
- Outline of a region draws on, then its label, then its number.

## Sound
Paper, a brass pin, wind very low. Rising columns: one soft texture, not hundreds of ticks.

## Vary it
Folded road map with a finger on it; linen school wall map; city as a wooden model; tide chart; metro diagram; a map stitched on cloth.

## Went wrong before
- Two planes at almost the same height flicker: separate them, raise the near plane.
- Hundreds of dimmed columns hid the map. Flatten them.
- Label over the anchor it points to. Move the camera target, not the label.
