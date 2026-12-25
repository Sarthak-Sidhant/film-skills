# What gives it away

Look for these in this order. The top ones ruin a frame even when everything below is perfect.
Name the fault with a place and a direction, then fix only the worst one.

## 1. Light

| You see | Fix |
|---|---|
| Everything is evenly bright | Remove lights until one key is left. Ambient at 5 to 15% of the key, tinted by the sky or the room |
| Object floats | Contact shadow: dark and sharp where it touches, soft further away. Add ambient occlusion in the last few centimetres |
| Shadow is neutral grey | Shadow takes the colour of the fill light: blue under a sun, warm in a lamp-lit room |
| All shadows equally sharp | Give the light a real size. A lamp is 5 to 20 cm, a window 1 m, the sun half a degree |
| A lamp glows but lights nothing | Put a real light at every visible source, with the same colour, falling off with distance squared |
| Hero melts into the background | A thin rim from behind, or a lighter patch behind the dark side |
| Pure white patches, no detail | Lower the key or exposure. In shoot.py stills "pure white" should stay near 0% unless you see the lamp or the sun |
| Milky blacks | Fog or bloom is lifting them. Less of it, or let it start further away |

## 2. Scale and lens

| You see | Fix |
|---|---|
| Big thing looks like a toy | Longer time for the same move, finer detail, less blur in the background, haze on the far parts |
| Small thing looks huge | Shallow focus, bigger dust and scratches, softer light relative to its size |
| Wide lens feels like a game | 35 mm or longer, and bring the camera to a height where a person could hold it |
| Everything is in focus | Pick one plane. The blur grows with distance from it, also toward the camera |
| Horizon at mid frame, hero in the centre, no overlap | Put something out of focus near the lens, push the hero off the middle |

## 3. Surface

| You see | Fix |
|---|---|
| Plastic | Roughness is one number. Give it a map: smooth where hands touch, rough in the corners |
| Razor edges | Bevel everything. 0.5 to 2 mm on hand-sized objects, 1 cm on furniture and walls. The edge highlight does the work |
| Metal is grey | Metal is what it reflects. Give it an environment with big soft shapes and dark gaps |
| Texture repeats | Two scales of noise at sizes that do not divide evenly, rotated copies, and one unique stain near the camera |
| Too clean | Dirt follows a cause: gravity (streaks under bolts), touch (shine on handles), weather (dust on top faces) |
| Wet looks like varnish | Water darkens the material, lowers roughness, and lies flat in the low spots. Edges of the puddle are darker |
| Leaves, wax, skin, milk look dead | Light must pass through: brighter and more saturated when lit from behind |
| Copies are identical | Seeded change of size, turn, tint and wear. One in ten is broken, missing or the wrong way round |

## 4. Water, smoke, spray, fire

| You see | Fix |
|---|---|
| Round soft dots | Stretch along the velocity, mix sizes on a steep curve (many tiny, few big), break up the outline |
| Even cloud | Clumps and holes. Density from noise that moves with the flow |
| Smoke is flat | Light it from behind or the side. The side toward the light is brighter, the inside darker |
| Drops hang or all fall alike | Gravity for all, drag by size: big ones keep their arc, mist stops in the air |
| Foam painted on | It starts at a break, stretches into strings, thins and dies. It never moves against the water |
| Waves look like cloth | Sum of several lengths and directions, sharp crests with broad troughs, small ones ride on big ones |

## 5. Picture

| You see | Fix |
|---|---|
| Glow on everything | Bloom only above white. If a wall blooms, the threshold is wrong |
| Grain that swims or freezes | New seeded grain per frame: `hash(Math.round(t * fps))`. Stronger in the mid tones |
| Banding in skies and gradients | Render in half float, add grain of about one step before the 8 bit output |
| Crawling edges | Draw at twice the size, or 4x samples. Thin wires need to be a bit thicker far away |
| Colours scream | Lower saturation as things get brighter. Filmic tone mapping, once, last |
| Blue shadow, orange light, on everything | Take one of the two away. Let the materials bring the colour |

## 6. Flat design and type

| You see | Fix |
|---|---|
| Looks like a template | One size contrast that is almost too big. Remove the box around the text |
| Everything fades in | It arrives: from an edge, from behind something, by growing out of the last scene |
| All at once | Neighbours 2 to 3 frames apart, biggest first |
| Text hard to read | One line shorter. At 1080 wide nothing below 36 px, and hold 0.3 s per word |
| Glyph boxes or a wrong font for one frame | The font was not loaded. Await `document.fonts.load('700 80px Name')` in `ready` |

## How to look

1. The sheet at arm's length: is there one clear shape per picture?
2. One frame turned grey: can you still find the hero?
3. One frame upside down: you notice light and balance instead of the story.
4. Two crops at 100%: where the hero touches the world, and the brightest edge.
5. A photo of the real thing in your mind: list what it has that yours does not.
