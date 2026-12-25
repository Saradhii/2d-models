# Sloth, game version

A light sloth for a browser game made with three.js. He has a skeleton and 7 movements. The back view got the most care, because players will mostly see him from behind.

![Drawings above, game model below](pictures/drawing_and_model.png)
![Walking, waving, sleeping](pictures/moving.png)

**Try him:** download `try-it.html` and open it in a browser. Nothing to install.

## Files

| File | What it is |
|---|---|
| `sloth.glb` | **The file your game loads** (4.4 MB) |
| `try-it.html` | A small playable page to test him |
| `sloth_game.blend` | The same model for Blender, to change or add movements by hand |
| `textures/` | His painted colours and surface detail |
| `demo/` | The code of the test page |
| `body.py`, `details.py`, `paint.py`, `rig.py`, `anim.py`, `to_blender.py` | The scripts that make everything |

## Numbers

- About 49,500 triangles, 4 draw calls, one 2048 colour picture and one 1024 detail picture.
- About 1 m tall. Feet at height 0, looking towards +Z, Y is up.
- The fur is made of small solid tufts, with no see-through parts. That keeps it quick to draw.

## Use him in three.js

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const gltf = await new GLTFLoader().loadAsync('sloth.glb');
const sloth = gltf.scene;
sloth.traverse(o => { if (o.isMesh) { o.frustumCulled = false; o.castShadow = true; } });
scene.add(sloth);

const mixer = new THREE.AnimationMixer(sloth), act = {};
for (const clip of gltf.animations) act[clip.name] = mixer.clipAction(clip);
act.Idle.play();                                   // then call mixer.update(seconds) for every picture

for (const n of ['Jump', 'Wave', 'Sleepy', 'Blink']) act[n].setLoop(THREE.LoopOnce);
act.Blink.reset().play();                          // Blink goes on top of any other movement
```

If your page has strict safety rules and he turns up white, see the `createImageBitmap` line in `demo/main.js`.

### Movements

| Name | Seconds | Use |
|---|---|---|
| `Idle` | 4 | Loop. Slow breathing |
| `Walk` | 1 | Loop. Move him at **0.337 m/s** or his feet will slide |
| `Run` | 0.6 | Loop. Move him at **1.019 m/s** |
| `Jump` | 1.2 | Once. The jump height is already in it |
| `Wave` | 2.6 | Once. Right hand |
| `Sleepy` | 6 | Once. Nods off, wakes up, looks around |
| `Blink` | 0.3 | Once, on top of any other. Play it every 2 to 5 seconds |

He moves on the spot, so the game decides where he goes. Both speeds are also in the file: `gltf.asset.extras`.

### Bones

`Root, Hips, Spine, Belly, Chest, Neck, Head`, and for `Left` and `Right`: `Shoulder, UpperArm, LowerArm, Hand, UpperLeg, LowerLeg, Foot, Toes, EyelidHinge, Eyelid`.

To close an eye by hand, turn its `Eyelid` 80 degrees round X.

### Light

The colours were tuned for these two lights, with no tone mapping (the three.js default). In the test page the main light follows the camera.

```js
new THREE.HemisphereLight(0xa9b8ca, 0xfbebff, 1.98);
new THREE.DirectionalLight(0xfff3df, 4.4);         // from the camera: left 1.84, up 2.12, towards the viewer 1.06
```

## How close is he to the drawings?

Scores from `tools/compare.py --as-is`, measured on pictures from the real browser page. **He does not pass yet.** Only the side outline passes.

| Check | Back | Front | Side | Needed |
|---|---|---|---|---|
| Outline overlap | 0.940 | 0.949 | **0.952** | at least 0.95 |
| Colour difference | 9.1 | 9.9 | 10.7 | at most 6.0 |
| Worst face part (nose) | - | 9.6 | - | at most 5.0 |

A good part of the colour difference comes from single hairs and from light that is painted into each drawing. A light game model cannot copy those exactly.

## What still needs work

1. **Side view.** The face is flatter than in the drawing, and the fur covers more of the cheek.
2. **Fur.** The tufts are simpler than the drawn locks. The forehead lacks the swept-up tuft.
3. **Hands.** They have claws but no fingers that bend.
4. **Neck.** When he nods far, a darker strip of neck shows above the collar.
5. **Speed on real phones is not measured.** It was only tested on a machine without a graphics card.
6. The fur is a mix: the back drawing's colour behind, the front drawing's colour in front, because the drawings differ.

## Make it again

```
pip install bpy scipy scikit-image pillow numpy xatlas fast-simplification
python body.py        # shapes            (each step takes under 20 seconds)
python paint.py       # colours
python rig.py         # fur, skeleton, movements -> sloth.glb
python to_blender.py  # sloth_game.blend  (overwrites it: save your own work under another name)
cd demo && npm install && node build.mjs            # try-it.html
```

To change a movement, edit `anim.py` and run `rig.py`, or work in Blender and export a GLB.
