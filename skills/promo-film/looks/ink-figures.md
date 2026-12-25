# Ink figures in a lit world

Simple drawn people in a place with real light. The drawing is cheap, the acting is not.

**Reads at a glance:** round heads, few lines, big reactions, a world with depth and proper lamps.
**Breaks it:** figures without shadow or rim light, still faces, daylight with no direction, copying a known channel's character.

## Cast
Draw your own: head shape, line weight, one prop or garment per person. Two people must be told apart as black shapes.
Avoid the plain white-headed stickman everybody uses. Try bean bodies, square heads, one-line faces, big noses, coats without legs.

## Materials
- World in 3D or painted layers, figures as flat cards that face the camera.
- Tie them in: contact shadow, rim line in the colour of the nearest lamp, tint by the light they stand in.
- Story text lives on things: a sign, a clock, a receipt, a phone.

## Movement
- Eyes first, then head, then body, 2 to 4 frames apart. Wind-up before every jump: `K.windUp`.
- Run: thigh swings, knee always bends back, body leans, head bobs at twice the leg speed.

```js
const f = t * speed, thigh = off => .85 * Math.sin(f + off), knee = off => -(.25 + 1.15 * (.5 - .5 * Math.cos(f + off + .9)));  // off: 0 and Math.PI
```
- Hold a reaction 0.6 to 1 s. Comedy is in the hold.
- Joins inside the story: a door, a passing bus, a look off screen answered by what they see.

## Sound
Footsteps with weight, cloth, one silly sound per film. Leave a gap before the punchline.

## Vary it
Ink on wet pavement at noon; felt-tip on receipts; figures as wire; as thumbprints; as punched holes; silhouettes in lit windows.

## Went wrong before
- In tall frames wide objects do not fit. Turn signs upright and cars three quarters.
- Switching a lamp on and off by adding it to the scene stops the film for a moment: keep it and set its strength.
- A street lamp grew out of a head. After adding any prop, look at every shot again.
