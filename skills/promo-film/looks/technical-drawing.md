# Technical drawing

Someone draws the thing, cuts it open and measures it. The drawing explains itself while it grows.

**Reads at a glance:** two inks, even lines in three widths, dimension arrows, labels on leader lines, a title block.
**Breaks it:** more than two inks, glow, thick outlines everywhere, labels that point at nothing.

## Materials
- Paper first: tinted, mottled, folded, a faint grid. Blue with white lines is only one choice: try cream and navy, grey and red pencil, graph green.
- Three line widths with fixed jobs: outline, detail, dimension. Second ink only for what is being talked about.
- `K.pen(ctx, points, { k, wobble, seed })` draws a line on and returns the tip, so a pen can follow it.
- Cut faces get 45 degree hatching. Clip to outline minus inside, with the `evenodd` rule.
- In 3D: parallel projection, opaque paper-coloured faces, lines on top, light only as three tints: top, left, right.

## Movement
- Lines grow at hand speed: 500 to 1400 px a second, slower for the important one. Two or three pens at most.
- Order: outline, detail, cut, numbers. Labels type on after their leader arrives.
- Explode along one axis and keep thin guide lines, so people see where each part came from.
- The sheet drifts by a few pixels. The camera moves to what is being drawn just before the pen gets there.

## Sound
Pencil strokes cut to the length of the line, a ruler, paper, a small stamp. A quiet room.

## Vary it
Patent sheet with figure numbers; carpenter's pencil on plywood; chalk plan on asphalt; museum plate with watercolour; sewing pattern; circuit diagram.

## Went wrong before
- Frame 0 was an empty sheet. Begin with the pen already halfway through a big line.
- Steam, water and arrows ran through the labels. Reserve space for labels first, then draw.
- Hairlines vanished on phones: nothing thinner than 2 px at 1080 wide, no label under 26 px.
- Made-up dimensions on a real product: use real ones or none.
