# Dog, game version

The dog for a browser game made with three.js. He has a skeleton, 8 movements, and a tail, ears and backpack that swing along. His paint comes straight from the approved drawings.

![Drawings above, game model below](pictures/drawing_and_model.png)
![Seen from other sides](pictures/all_round.png)
![Walking, running, jumping, waving, happy, falling asleep](pictures/moving.png)

**Try him:** download `try-it.html` and open it in a browser. Nothing to install. The button **Compare with the drawing** lets you slide the drawing over the 3D dog.

## Files

| File | What it is |
|---|---|
| `dog.glb` | **The file your game loads** (5 MB) |
| `demo/dog-look.js` | **Your game needs this too.** It gives him the right light and picks the right paint for the camera |
| `try-it.html` | A small playable page to test him |
| `dog_game.blend` | The same model for Blender, to change or add movements by hand |
| `textures/` | His two sets of paint, and the hair along his outline |
| `demo/` | The code of the test page |
| `body.py` ... `to_blender.py` | The scripts that make everything |

## Numbers

- About 67,000 triangles and 2 draw calls (a shadow adds more).
- About 1 m tall. Feet at height 0, looking towards +Z, Y is up.

## Use him in three.js

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { dressDog } from './dog-look.js';

const gltf = await new GLTFLoader().loadAsync('dog.glb');
const look = await dressDog(gltf);
scene.add(gltf.scene, look.lights);

const mixer = new THREE.AnimationMixer(gltf.scene), act = {};
for (const clip of gltf.animations) act[clip.name] = mixer.clipAction(clip);
for (const n of ['Jump', 'Wave', 'Happy', 'Sleepy', 'Blink']) act[n].setLoop(THREE.LoopOnce);
act.Idle.play();

// for every picture:
mixer.update(seconds);
look.update(camera);                               // before renderer.render
```

- Turn the renderer's `antialias` on, or the hair along his outline looks rough.
- `look.lights` also lights everything else in the scene. The three.js default (no tone mapping) keeps the colours right.
- If your page has strict safety rules and he turns up white, see the `createImageBitmap` line in `demo/main.js`.
- **Without `dog-look.js`** (in Blender, or another engine) he works and moves, but the sides use the wrong paint and loose hair shows around his outline. Hide the mesh `DogHair` there.

### Movements

| Name | Seconds | Use |
|---|---|---|
| `Idle` | 4 | Loop. Slow breathing, tail moves a little |
| `Walk` | 0.95 | Loop. Move him at **0.443 m/s** or his feet will slide |
| `Run` | 0.56 | Loop. Move him at **1.311 m/s** |
| `Jump` | 1.2 | Once. The jump height is already in it |
| `Wave` | 2.6 | Once. Right hand |
| `Happy` | 2.4 | Once. Arms out, wags his tail |
| `Sleepy` | 6 | Once. Nods off, wakes up |
| `Blink` | 0.3 | Once, on top of any other. Play it every 2 to 5 seconds |
| `DrawingFront`, `DrawingSide`, `DrawingBack` | - | The pose of each drawing. Only for comparing |

He moves on the spot, so the game decides where he goes. Both speeds are also in the file: `gltf.asset.extras`.

### Bones

`Root, Hips, Spine, Belly, Chest, Pack, Neck, Head, Jaw, Tail1` to `Tail4`, and for `Left` and `Right`: `Eyelid, Ear, EarTip, Shoulder, UpperArm, LowerArm, Hand, UpperLeg, LowerLeg, Foot, Toes`.

## How close is he to the drawings?

Scores from `tools/compare.py --as-is`, measured on pictures from the real browser page. **He passes in all three views.** The numbers for the sloth are there to compare.

| Check | Back | Front | Side | Needed | Sloth (back, front, side) |
|---|---|---|---|---|---|
| Outline overlap | **0.965** | **0.961** | **0.958** | at least 0.95 | 0.940, 0.949, 0.952 |
| Colour difference | **2.9** | **3.2** | **3.8** | at most 6.0 | 9.1, 9.9, 10.7 |
| Worst face part (right eye) | - | **2.8** | - | at most 5.0 | 9.6 |

Two things to know:

- **The three drawings do not show the same pose.** The legs, arms and head are a little different in each one, so no single 3D pose can match all three. For the scores he takes the pose of each drawing (the `Drawing...` movements).
- **It is a pass, not a perfect copy.** Zoomed in, single hairs differ. In between the drawn views nobody drew him, so there the paint is a mix.

## What still needs work

1. **Drawings from the corners.** Half way between front and side the paint of two drawings meets. You can see soft seams at the neck, the cheek and the inside of the arms. Corner drawings (front-left, back-left) would fix this best.
2. **Eye from the side.** It is thinner than in the drawing, and the brow is a bit more orange.
3. **Top of the head** has no drawing. It is filled in with fur from next to it.
4. **Hands** have no fingers that bend.
5. **Speed on real phones is not measured.** It was only tested on a machine without a graphics card.

## Make it again

```
pip install bpy scipy scikit-image pillow numpy xatlas fast-simplification
python body.py        # shapes
python paint.py       # which drawing sees which spot
python colour.py      # the two sets of paint
python cards.py       # hair along the outline
python tufts.py       # fur tufts
python rig.py         # skeleton, movements -> dog.glb
python to_blender.py  # dog_game.blend  (overwrites it: save your own work under another name)
cd demo && npm install && node build.mjs            # try-it.html
```

To change a movement, edit `anim.py` and run `rig.py`.
