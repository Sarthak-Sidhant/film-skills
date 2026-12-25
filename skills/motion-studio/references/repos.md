# Repos

Licence, version and size were read from GitHub and npm on 25 December 2026. Versions and licences change: read the
README again before you install. The notes on driving each one come from its documentation; not every one was run here.

Rule for all: **bake or seek, never "play and record".** Pin the exact version in the project folder.

| Repo | Licence | Seen | Unpacked |
|---|---|---|---|
| [three.js](https://github.com/mrdoob/three.js) | MIT | 0.188.0 | 19 MB |
| [postprocessing](https://github.com/pmndrs/postprocessing) | Zlib | 6.39.6 | 3 MB |
| [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer) | MIT | 0.0.31 | 1 MB, plus three-mesh-bvh 3 MB |
| [LYGIA](https://github.com/patriciogonzalezvivo/lygia) | Prosperity 3.0 or a paid licence | 1.4.1 | 4 MB |
| [three.quarks](https://github.com/Alchemist0823/three.quarks) | MIT | 0.18.0 | 1 MB |
| [Rapier](https://github.com/dimforge/rapier) | Apache-2.0 | 0.21.0 | 15 MB |
| [Genesis World](https://github.com/Genesis-Embodied-AI/genesis-world) | Apache-2.0 | active | several GB with PyTorch |
| [CesiumJS](https://github.com/CesiumGS/cesium) | Apache-2.0, data has its own terms | 1.148.1 | 81 MB |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) | MIT | 1.3.0 | under 1 MB |
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | GPL-3.0 | active | small, needs uv |
| Blender Skills (two repos, below) | MIT | active | text |
| [Infinigen](https://github.com/princeton-vl/infinigen) | BSD-3-Clause | active | large, brings its own Blender |
| [UniRig](https://github.com/VAST-AI-Research/UniRig) | MIT | June 2026 | several GB with PyTorch and models |
| [unreal-mcp](https://github.com/chongdashu/unreal-mcp) | README says MIT, no licence file | April 2025 | small |
| [GSAP](https://github.com/greensock/GSAP) | own "no charge" licence | 3.15.1 | 6 MB |
| [lottie-web](https://github.com/airbnb/lottie-web) | MIT | 5.13.0 | 25 MB |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Apache-2.0 | 0.10.69 | 29 MB |
| [Tone.js](https://github.com/Tonejs/Tone.js) | MIT | 15.1.22 | 5 MB |

## In the browser

**Three.js** `npm install three@0.188.0`
- Load it with the import map in stage.html. No bundler needed.
- `renderer.setPixelRatio(DPR)`, never `window.devicePixelRatio` by hand: `--scale` works through `DPR`.
- `mixer.setTime(t)` for model animations, never `mixer.update(delta)`. No `Clock`.
- In `ready`: await every loader, then `await renderer.compileAsync(scene, camera)`, or the first still is slow and may lack textures.
- Trap: shadow camera too big gives blocky shadows. Fit it to the hero.

**Postprocessing** `npm install postprocessing@6.39.6`
- Trap: this version asks for three **below 0.188**. Use three 0.187 with it, or check for a newer release.
- `new EffectComposer(renderer, { frameBufferType: HalfFloatType })`, or bright lights clip and gradients band.
- Renderer: `antialias: false, stencil: false, depth: false`, tone mapping `NoToneMapping`. Tone mapping is an effect and comes last.
- Call `composer.render(1 / fps)` with a fixed number. Noise that builds up from time will fail `--repeat`: write your own grain from the frame number.

**GPU Pathtracer** `npm install three-gpu-pathtracer@0.0.31 three-mesh-bvh@0.10.1`
- Needs WebGPU and three 0.187 or newer. The WebGPU version calls itself not yet stable: lock both packages.
- `import { WebGPUPathTracer } from 'three-gpu-pathtracer/webgpu'`, `await pathTracer.setScene(scene, camera)`.
- One frame: set the pose, call the matching `update...` function or `setScene`, set `maxSamples`, then call `renderSample()` until `complete` is true. `seek` returns that promise.
- Raise `--timeout`. Time one clean frame at full size, multiply, and tell the user before you commit.
- 100 to 300 samples with a denoiser for motion, 1000 and up for a still. Denoising each frame alone can shimmer: check a strip.

**LYGIA** `git clone https://github.com/patriciogonzalezvivo/lygia` (pin a commit)
- Licence first: free for noncommercial use, 30 day trial for commercial work, then paid. Tell the user in those words **before** you clone. Anyone who gets a copy must get the licence text too.
- `#include "lygia/generative/snoise.glsl"` is not WebGL. Resolve includes yourself: fetch the file, replace the line, repeat, and skip files already included.
- For client work write your own noise. Hash, value noise and fbm are 25 lines.

**three.quarks** `npm install three.quarks@0.18.0`
- It moves forward by a delta and uses `Math.random`. Replace `Math.random` with a seeded one **before** the import, using `await import(...)` afterwards.
- To seek: `restart()` the systems, reseed, step at 1/120 s up to `t`. Fine for a few seconds. For longer effects go through the film in order once and keep the drawn particle buffers.
- Do not switch on soft particles or trails until the base looks right, they hide mistakes.
- One system per kind of matter: sheet, drops, mist. One system for all always looks like dots.

**Rapier** `npm install @dimforge/rapier3d-compat@0.21.0`
- The old rapier.js repo is archived. The code lives in dimforge/rapier, in the `typescript` folder. The npm name is the same.
- `await RAPIER.init()`, then `world.timestep = 1 / 240` and step in `ready`. Store position and rotation of each body per step. In `seek`, mix two stored poses (slerp for rotation).
- Need the same result on other machines: `@dimforge/rapier3d-deterministic-compat`.
- Trap: fast small bodies fall through. Turn on CCD for them and give floors real thickness.
- Units are metres and kilograms. A scene in centimetres falls ten times too slowly.

**CesiumJS** `npm install cesium@1.148.1`
- Terrain, imagery and buildings from Cesium ion need the user's own free token. They create it, and you read it from a local file that is not shared. Never put it in the page you hand over.
- Credits stay readable in the video. A "Data attribution" link is not enough in an MP4: write the credit text into the picture. [Their guide](https://cesium.com/learn/ion/content-usage-and-attribution-guide/)
- `useDefaultRenderLoop: false`. In `seek`: set the clock and the camera, render, and repeat until `globe.tilesLoaded` and each tileset's `tilesLoaded` are true for several renders in a row.
- Tiles that change detail between frames flicker. Lower `maximumScreenSpaceError`, and go through the path once first to fill the cache.

**meshoptimizer** `npm install --save-dev gltfpack@1.3.0`
- `npx gltfpack -i in.glb -o out.glb -cc -si 0.5 -kn -km`. `-si` is the share of triangles to keep, `-kn` keeps names, `-km` keeps materials.
- Compressed files need `loader.setMeshoptDecoder(MeshoptDecoder)`, from `three/addons/libs/meshopt_decoder.module.js`.
- Compare original and result at the nearest camera distance, side by side, before you keep it.

**GSAP** `npm install gsap@3.15.1`
- Free, also in commercial films. Not allowed: building a no-code animation tool that competes with Webflow.
- One `gsap.timeline({ paused: true })`. `seek` does `tl.seek(t, false)` once per call. No ScrollTrigger, no `delayedCall`, no `random()` strings.
- Eases with a start speed (`power4.out`) are sudden by design: list the start in `hits`.

**Lottie** `npm install lottie-web@5.13.0`
- Last release May 2025. Stable, few fixes.
- `autoplay: false`, wait for `DOMLoaded`, then `anim.goToAndStop(t * anim.frameRate, true)`. `setSubframe(true)` for smooth motion at 60 fps.
- Use the SVG renderer. Avoid expressions, layer effects and fonts that are not outlined.

**HyperFrames** needs Node 22.19 or newer and ffmpeg
- `npx hyperframes init name`, `preview`, `render`. It has its own frame clock and renderer: do not run shoot.py on top.
- Scenes are HTML elements with `data-start`, `data-duration`, `data-track-index`.
- The local route needs no account. `cloud render` and `share` upload the project: ask first.

**Tone.js** `npm install tone@15.1.22`
- `await Tone.Offline(({ transport }) => { ...; transport.start() }, seconds)` gives a buffer. Turn it into a WAV and use that file.
- Noise and reverb are random: render once, keep the WAV, do not expect the same bytes twice.
- Note times in one JSON that both the sound and the picture read.

## In Python, Blender and Unreal

**MCP for Blender** (the package was called blender-mcp before)
- `claude mcp add blender uvx mcp-for-blender`, then `uvx mcp-for-blender install-addon`. The user does both and clicks Start in Blender (press N, tab "MCP for Blender").
- It runs Python inside the open file. Save a copy first, work in your own collection, save after each stage.
- It can also fetch models from online services. Those have their own licences: ask first. Read its section on telemetry and tell the user.
- Without it: `blender -b file.blend -P build.py`, then `blender -b file.blend -o //f_##### -a`.

**Blender Skills**: two good sets, both MIT
- [arjun988/blender-skills](https://github.com/arjun988/blender-skills), 95 short ones. For film work: `materials`, `lighting`, `camera-cinematography`, `cloth-sim`, `physics-sim`, `vfx-fx`, `vegetation-artist`.
- [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), 28 with headless tools, for Blender 5.2 and 5.3. For film work: `blender-lighting-lookdev`, `blender-camera-framing`, `blender-simulation`, `blender-weather-fx`.
- Copy only the 2 to 4 you need and read them first, scripts included. More makes the choice worse.

**Infinigen**
- Python 3.11. Minimal install (objects and materials): `INFINIGEN_MINIMAL_INSTALL=True uv pip install -e .` in a clone. Linux and Mac are supported, Windows is experimental.
- Terrain and full scenes need the bigger install. For trees and plants the minimal one is enough.
- Same seed, same plant: write the seed list down. Start with one and time it.
- Bring the result into your own scene and light it there.

**Genesis World**
- Python 3.12 to 3.14. PyTorch first, then `pip install genesis-world`. Runs on NVIDIA, AMD, Apple Metal and CPU, but one feature (the IPC solver) needs NVIDIA on Linux or Windows.
- Simulate, export meshes and poses per frame to files, render from the files.
- Start with few particles and a coarse step. When it blows up: smaller step first, then softer material.

**UniRig**
- NVIDIA card with 8 GB or more, CUDA, Python 3.11. It does not run on a Mac.
- Skeleton, then skin, then merge: `launch/inference/generate_skeleton.sh`, `generate_skin.sh`, `merge.sh`. Merge the **skin** result: the skeleton file alone moves nothing.
- One clean mesh, arms away from the body. Bend each joint 60 degrees and look before you animate.
- Without the card: Blender's Rigify, or build the character from separate rigid parts.

**Unreal MCP**
- The listed repo has not changed since April 2025 and calls itself experimental. Look for a maintained one, and check Epic's release notes for the user's engine version first.
- List the tools, place a cube, read it back, delete it. If that fails, stop and say so.
- For the film use Movie Render Queue with a fixed frame rate, not a screen recording.

## Before you install

One message: name, what for, licence in plain words, size, and what you would do without it. Then wait.
