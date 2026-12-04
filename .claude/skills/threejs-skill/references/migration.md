# Fixing old Three.js code

Find the version the code was written for, then apply every row below that
is newer than it. Symptoms first, so you can match a bug report.

| Symptom | Cause | Fix |
|---|---|---|
| `THREE.Geometry is not a constructor` | Removed r125 | `BufferGeometry` + `setAttribute`; `BoxGeometry` etc. are already buffer geometries |
| `THREE.OrbitControls is not a constructor`, 404 on `examples/js/...` | `examples/js` removed r148 | `import { OrbitControls } from 'three/addons/controls/OrbitControls.js'` |
| 404 on `build/three.min.js` | Non-module builds dropped (r160) | Import map + `build/three.module.js` |
| Colours washed out or too dark | `outputEncoding`/`sRGBEncoding` removed r152 | `renderer.outputColorSpace = THREE.SRGBColorSpace`, `texture.colorSpace = THREE.SRGBColorSpace` on colour maps |
| Scene suddenly dark after upgrade | Physical light units by default r155; `useLegacyLights` removed r165 | Raise intensities; point/spot `decay = 2`, intensity in candela |
| Black PBR materials | No light or environment | Add `scene.environment` (RoomEnvironment via PMREM) |
| `BufferGeometryUtils.mergeBufferGeometries` undefined | Renamed r151 | `mergeGeometries` |
| `geometry.addAttribute` undefined | Renamed r110 | `setAttribute` |
| `Face3`, `geometry.vertices`, `faces` | Removed with Geometry | Read/write `geometry.attributes.position.array` |
| `THREE.Math` undefined | Renamed r113 | `THREE.MathUtils` |
| `Clock` deprecation warning | `Timer` added as successor in recent releases | Either works; `Timer` needs `timer.update()` each frame |
| `CapsuleBufferGeometry` etc. | `*BufferGeometry` aliases removed r154 | `CapsuleGeometry`, `BoxGeometry`... |
| Post FX look different from plain render | Tone mapping/colour space not applied in composer | Add `OutputPass` last |
| Bloom on everything after upgrade | Output now in linear until OutputPass | Raise `UnrealBloomPass` threshold |
| `RGBELoader` deprecation | Renamed `HDRLoader` in recent releases | Use whichever the pinned version exports |
| Shadows blocky or missing | Shadow camera too big/small | Fit `shadow.camera` bounds; `CameraHelper(light.shadow.camera)` to see it |

Always check the browser console first: Three.js logs a deprecation warning
naming the replacement for most renamed APIs.
