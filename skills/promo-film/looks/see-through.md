# See-through model

A building or machine on a table. A plane passes through it and the outside turns to glass.

**Reads at a glance:** a detailed model, one moving cut, coloured cut faces, white leader lines to the thing being named.
**Breaks it:** grey unlit boxes, a cut that shows empty rooms, floating labels, camera through walls.

## Materials
- Outside: weathered, with streaks below edges, dirt near the ground, small differences between repeats.
- Inside: furnish what we will see. Every room gets five things that prove someone uses it.
- The cut: throw away what is beyond the plane, draw the same part again as thin glass, cap the cut with hatching.

```glsl
if (worldPos.x > cut) discard;                                                    // glass copy: the other way round
float rim = pow(1. - abs(dot(n, v)), 2.), edge = exp(-uvEdge / 1.6), band = exp(-abs(cut - worldPos.x) * 2.4);
color = glass * (.012 + .08 * rim + .7 * edge) + glass * band * .55;             // added light, no depth write
```
- The part that was cut away must not throw a shadow any more: give the shadow pass the same rule.
- Repeated props as instances with their own colours.

## Movement
- The cut moves with the sentence and slows where it matters.
- Leader line draws on from the object to the label, not the other way.
- To count things, lift the floor above away and look straight down.
- Camera corridors: fly every path once in grey and remove what stands in it.

## Sound
A long soft slide for the cut, small sounds from inside each room as it opens.

## Vary it
Doll's house with a hinged front; ship in a bottle; loaf cut in slices, each slice a floor; frozen in ice; stage set seen from backstage; a stack of glass plates.

## Went wrong before
- Glass too strong: the inside looked milky. The edges carry it, the fill is almost nothing.
- Floors flickered: structure 3 cm below the visible floor.
- Labels at the frame edge were cut off. Clamp them to the text zone and let the line get longer.
