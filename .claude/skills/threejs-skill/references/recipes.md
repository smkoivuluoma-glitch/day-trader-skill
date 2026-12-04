# Three.js recipes

All snippets assume `import * as THREE from 'three'` and the import map from
SKILL.md. Addons come from `three/addons/...`.

## Load a glTF / GLB (with Draco, KTX2, Meshopt)

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const V = '0.180.0'; // same as the import map
const draco = new DRACOLoader().setDecoderPath(`https://cdn.jsdelivr.net/npm/three@${V}/examples/jsm/libs/draco/gltf/`);
const ktx2 = new KTX2Loader().setTranscoderPath(`https://cdn.jsdelivr.net/npm/three@${V}/examples/jsm/libs/basis/`).detectSupport(renderer);
const loader = new GLTFLoader().setDRACOLoader(draco).setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);

const gltf = await loader.loadAsync('model.glb', e => progress(e.loaded / (e.total || 1)));
const model = gltf.scene;
model.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } });
scene.add(model);
```

Frame any model, whatever its size or origin:

```js
const box = new THREE.Box3().setFromObject(model);
const size = box.getSize(new THREE.Vector3()).length();
const center = box.getCenter(new THREE.Vector3());
model.position.sub(center);                       // centre at origin
camera.near = size / 100; camera.far = size * 100; camera.updateProjectionMatrix();
camera.position.set(size * 0.6, size * 0.4, size * 0.8);
controls.target.set(0, 0, 0); controls.update();
```

## Animation (skinned or keyframed glTF)

```js
const mixer = new THREE.AnimationMixer(model);
const actions = Object.fromEntries(gltf.animations.map(c => [c.name, mixer.clipAction(c)]));
actions.Idle?.play();
// crossfade: next.reset().play(); current.crossFadeTo(next, 0.3, true);
// in the loop: mixer.update(dt);
```

## HDR environment

```js
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js'; // HDRLoader in newer releases
const hdr = await new RGBELoader().loadAsync('studio.hdr');
hdr.mapping = THREE.EquirectangularReflectionMapping;
scene.environment = hdr;            // lighting
scene.background = hdr;             // optional; or scene.backgroundBlurriness = 0.5
```

## Picking (raycasting) with pointer events

```js
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
renderer.domElement.addEventListener('pointerdown', e => {
  const r = renderer.domElement.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObjects(pickables, true)[0];
  if (hit) select(hit.object, hit.instanceId, hit.point);   // instanceId for InstancedMesh
});
```

Use the canvas rect, not the window, or picks are off in embedded panes.
For thousands of meshes, add `three-mesh-bvh` (accelerated raycast).

## Instancing with per-instance colour

```js
const mesh = new THREE.InstancedMesh(geo, mat, N);
const c = new THREE.Color();
for (let i = 0; i < N; i++) { mesh.setMatrixAt(i, matrix); mesh.setColorAt(i, c.setHSL(i / N, .6, .5)); }
mesh.instanceMatrix.needsUpdate = true;
mesh.instanceColor.needsUpdate = true;
mesh.computeBoundingSphere(); // after moving instances, or culling/raycast misses them
```

## Particles (Points) with a soft round sprite

```js
const N = 20000, pos = new Float32Array(N * 3);
for (let i = 0; i < pos.length; i++) pos[i] = (Math.random() - .5) * 20;
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
const cv = Object.assign(document.createElement('canvas'), { width: 64, height: 64 });
const g = cv.getContext('2d'), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
grd.addColorStop(0, '#fff'); grd.addColorStop(1, 'rgba(255,255,255,0)');
g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
const sprite = new THREE.CanvasTexture(cv); sprite.colorSpace = THREE.SRGBColorSpace;
scene.add(new THREE.Points(geo, new THREE.PointsMaterial({
  size: 0.08, map: sprite, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending
})));
```

To move them each frame, write into `pos` and set
`geo.attributes.position.needsUpdate = true`; for 100k+, move them in a
vertex shader with a `uTime` uniform instead.

## Custom shader

```js
const mat = new THREE.ShaderMaterial({
  uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(0x66ccff) } },
  vertexShader: /* glsl */`
    uniform float uTime; varying vec2 vUv;
    void main() {
      vUv = uv;
      vec3 p = position; p.z += sin(p.x * 4. + uTime) * .1;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
    }`,
  fragmentShader: /* glsl */`
    uniform vec3 uColor; varying vec2 vUv;
    void main() {
      gl_FragColor = vec4(uColor * (.5 + .5 * vUv.y), 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
});
// loop: mat.uniforms.uTime.value = clock.elapsedTime;
```

`ShaderMaterial` gets the built-in matrices and attributes; `RawShaderMaterial`
gets nothing. The two `#include`s make output match the rest of the scene
(tone mapping and sRGB). To tweak a built-in material instead of replacing
it, use `material.onBeforeCompile = shader => { shader.vertexShader =
shader.vertexShader.replace('#include <begin_vertex>', '...') }`.

## Post-processing

```js
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(w, h), 0.6, 0.4, 0.85));
composer.addPass(new OutputPass());          // tone mapping + sRGB; always last
// resize: composer.setSize(w, h); loop: composer.render() instead of renderer.render
```

Selective bloom: render bloom objects on a separate layer, or simply push
their `emissiveIntensity` above the bloom threshold. The `postprocessing`
npm library (pmndrs) merges effects into fewer passes and is faster.

## Text and HTML labels

- 3D text: `TextGeometry` + `FontLoader` (typeface JSON), or `troika-three-text`
  for crisp SDF text.
- Labels that stay readable: `CSS2DRenderer` overlaid on the canvas.

## Physics

Use `@dimforge/rapier3d-compat` (fast, WASM) or `cannon-es` (pure JS). Step
the world with a fixed timestep, then copy body transforms to meshes.

## react-three-fiber

```jsx
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Environment, useGLTF } from '@react-three/drei';

function Spin(props) {
  const ref = useRef();
  useFrame((_, dt) => (ref.current.rotation.y += dt));
  return <mesh ref={ref} {...props} castShadow><boxGeometry /><meshStandardMaterial color="tomato" /></mesh>;
}
export default () => (
  <Canvas shadows camera={{ position: [3, 2, 5], fov: 45 }} dpr={[1, 2]}>
    <Environment preset="city" />
    <directionalLight position={[5, 8, 4]} intensity={2.5} castShadow />
    <Spin position={[0, 1, 0]} />
    <OrbitControls makeDefault />
  </Canvas>
);
```

R3F disposes objects it created on unmount. Never `setState` in `useFrame`;
mutate refs. `useGLTF.preload(url)` warms the cache.

## WebGPU

Recent releases ship `WebGPURenderer` from `three/webgpu` and node materials
written in TSL (`three/tsl`), with a WebGL 2 fallback. Its init is async:
`await renderer.init()` (or use `setAnimationLoop`, which waits). Classic
`ShaderMaterial` GLSL does not run on it; use TSL node materials instead.
Stay on `WebGLRenderer` unless the user wants WebGPU or compute shaders, and
check the docs for the pinned version since this API is still moving.
