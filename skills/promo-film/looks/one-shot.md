# One unbroken 3D shot

No cuts. The camera travels, and each thing it passes becomes the next thing.

**Reads at a glance:** depth, one direction of travel, objects that transform as we arrive.
**Breaks it:** a hidden cut people notice, stopping dead at each station, flying for its own sake.

## Build
- Draw the route first: 4 to 6 stations, what is seen at each, what carries us to the next. If a hand-over needs explaining, change it.
- Repeat things as instances, thousands of them, each with its own delay from `K.hash(i)`.
- A few real lights with soft shadows, haze for depth, one accent that marks what to follow.
- Soften very bright colour instead of grey-washing it:

```glsl
vec3 k = vec3(.7), o = max(c - k, 0.); c = mix(c, k + (1. - k) * (1. - exp(-o / (1. - k))), step(k, c));
```

## Movement
- Camera position, look-at and lens each as `K.track(...)`. Equal keys give a true hold.
- Look-at arrives before the camera does, by about 0.2 s, the way a head turns.
- Bank into turns by a few degrees, from the difference between `cam(t + .06)` and `cam(t - .06)`. Never from the last frame.
- Fast stretches 0.5 to 1 s, stations at least 1.5 s. Long flights rise in the middle.

## Sound
One bed for the whole trip that changes with the place. A whoosh only for the fastest stretches, a soft arrival at stations.

## Vary it
Through a drawer cabinet; along a string; down a drain; inside a paper tube; one table filmed from above, the size of a city; an endless shelf.

## Went wrong before
- Text on moving objects cannot be read: slow to a hold, or let the text travel with the camera.
- Objects clipped by the lens in close passes: near plane at 0.05, and check a strip of frames there.
- Everything glowing on black. Try daylight.
