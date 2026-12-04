---
name: threejs-skill
description: >-
  Build, fix and speed up 3D scenes in the browser with Three.js: a starter
  page that renders on the first try, current (r150+) APIs, model loading
  (glTF, Draco, KTX2), lights and shadows, animation, picking, post-processing,
  custom shaders, and performance work (draw calls, instancing, disposal).
  Use when the user says "three.js", "threejs", "3D scene", "WebGL", "render a
  model", "load a glb/gltf", "orbit controls", "my scene is black", "shader",
  "particles", "3D in the browser", "react-three-fiber", or pastes Three.js
  code that throws or shows nothing.
argument-hint: "[what to build or the file to fix]"
---

# threejs-skill

Three.js changes fast and most examples online are for old versions. Old
code fails silently: a black canvas, washed-out colours, an import that 404s.
This skill is the short list of what is true now, and a starter that works.

`${CLAUDE_SKILL_DIR}` is this skill's folder.

- `templates/starter.html`: one-file scene with import map, OrbitControls,
  correct colour management, resize, shadows, a clock and cleanup. Copy it
  and build on it rather than writing setup code from memory.
- `references/recipes.md`: loaders, instancing, raycasting, post-processing,
  shaders, particles, animation mixer, react-three-fiber, WebGPU notes.
- `references/migration.md`: what changed between versions, for fixing old
  code.

## Workflow

1. Find the version. Check `package.json`, the import map or the CDN URL.
   If none is pinned, pin one exact version (the template uses `0.180.0`).
   Never mix versions of `three` and `three/addons`.
2. Start from the template, or diff the user's setup against it.
3. Build the scene. Keep one `renderer.setAnimationLoop(tick)`; no second
   `requestAnimationFrame` loop.
4. Check it renders (see "Verify" below) before reporting it done.

## Rules that prevent the usual failures

**Imports.** Since r160 there is no `build/three.min.js` global build worth
using and `examples/js` is gone (removed in r148). Use ES modules:

```html
<script type="importmap">
{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/"
} }
</script>
<script type="module">
  import * as THREE from 'three';
  import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
</script>
```

With a bundler: `npm i three` and `import ... from 'three/addons/...'`.
`THREE.OrbitControls` no longer exists; it is always an import.

**Colour.** Defaults since r152 are right: `renderer.outputColorSpace =
SRGBColorSpace`, `ColorManagement.enabled = true`. Set
`texture.colorSpace = THREE.SRGBColorSpace` on colour maps (map, emissiveMap)
you load yourself; leave normal, roughness, metalness and AO maps linear.
GLTFLoader already does this. `outputEncoding` and `sRGBEncoding` are gone.

**Lights.** Since r155 lights use physical units and `useLegacyLights` is
gone (removed r165). Old scenes look dark: raise intensities (a
`DirectionalLight` around 2 to 3, `AmbientLight`/`HemisphereLight` around 1
to 2, point and spot lights in candela, often 10s to 100s, with `decay = 2`).
`MeshStandardMaterial` and `MeshPhysicalMaterial` look flat without an
environment: use `RoomEnvironment` through `PMREMGenerator` or an HDR.

**Tone mapping.** `ACESFilmicToneMapping` or `AgXToneMapping` for realistic
scenes, `NeutralToneMapping` for product shots that must keep their colours.
Tone mapping applies only when rendering to the screen, or in the
`OutputPass` when using `EffectComposer`.

**Size.** Size the canvas from its container, not the window, and cap the
pixel ratio: `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`. Use a
`ResizeObserver` on the container; update `camera.aspect`, then
`camera.updateProjectionMatrix()`, then `renderer.setSize(w, h, false)`.

**Shadows.** Three switches, all needed: `renderer.shadowMap.enabled`,
`light.castShadow`, and `castShadow`/`receiveShadow` on meshes. Fit the
directional light's `shadow.camera` (left/right/top/bottom/near/far) tightly
around the scene, `shadow.mapSize` 1024 to 2048, and set a small
`shadow.bias` (-0.0005) or `normalBias` (0.02) against acne.

**Disposal.** Removing a mesh does not free the GPU. Call `dispose()` on
geometries, materials, textures, render targets and controls you drop, and
`renderer.dispose()` when the page or component unmounts. Watch
`renderer.info.memory` and `renderer.info.render.calls`.

## Performance, in order of payoff

1. Draw calls: under a few hundred on phones. Many copies of one thing →
   `InstancedMesh` (or `BatchedMesh` for different geometries, same
   material). Static scenery → `BufferGeometryUtils.mergeGeometries`.
2. Pixel ratio cap 2 (1.5 on weak phones); skip MSAA when using post FX and
   add `SMAAPass`/FXAA instead.
3. Textures: KTX2/Basis compressed, power of two, mipmaps on. Meshes: Draco
   or Meshopt compressed glTF (`gltf-transform optimize in.glb out.glb`).
4. Shadows: one shadow-casting light, small frustum; bake static shadows.
5. Render on demand for static viewers: render in the controls' `change`
   event instead of every frame.
6. No allocation in the loop: reuse `Vector3`/`Matrix4` scratch objects.

## Verify

You cannot see the canvas, so check it. Chromium and Playwright are in the
cloud container. Serve the folder (`python3 -m http.server 8000`) and run a
short script that opens the page, collects `console` errors and
`pageerror`, waits a second, and takes a screenshot; then look at the image.
A black or blank canvas almost always means: camera inside or facing away
from the object, no light on a lit material, wrong import URL (check the
console), or a zero-size container. If the CDN is blocked in the sandbox,
`npm i three@<same version>` and point the import map at `node_modules`.

## Hosting as a claude.ai artifact

The artifact CSP allows scripts from cdn.jsdelivr.net/npm/, unpkg.com and
cdnjs, so the import map above works. Remote textures and models do not
load: embed small assets as data: URIs or ship them as artifact files, or
generate geometry and textures in code (CanvasTexture, DataTexture).

## Don't

- Don't write `new THREE.Geometry()` (removed r125) or `Face3`; use
  `BufferGeometry`.
- Don't put `scene.add` or `new Material` inside the animation loop.
- Don't set `MeshBasicMaterial` and wonder why lights do nothing.
- Don't rely on `window.innerWidth` inside an embedded or resizable pane.
- Don't recreate a game, film or brand's characters, art or levels; build
  original scenes.
