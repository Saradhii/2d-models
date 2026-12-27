# Bison, sloth, dog and fox in 3D: the still models

Level 1 of 2. These four stand still, so that their look can be reviewed first. Bones, movements and faces come after that.

**To look at them:** `review.html` holds all four in one file and works without internet. Drag to turn, pinch to come
closer, and slide the line under "Compare" to see the drawing against the model.

| File | What it is |
| --- | --- |
| `review.html` | The review page with all four |
| `still.js` | Shows a model in three.js |
| `../bison/game/bison.glb`, `../sloth/...`, `../dog/...`, `../fox/...` | The models, 6.8 to 8.7 MB each |
| `source/` | The scripts that build them from the drawings |

## How close are they to the drawings?

Measured with `tools/compare.py` on pictures from a real browser (headless Chrome):

| Character | View | Outline (at least 0.95) | Colour difference (at most 6) | Worst face part (at most 5) |
| --- | --- | --- | --- | --- |
| Bison | front / side / back | 0.986 / 0.981 / 0.980 | 0.57 / 0.56 / 0.57 | 1.02 |
| Sloth | front / side / back | 0.985 / 0.981 / 0.984 | 0.48 / 0.45 / 0.49 | 1.03 |
| Dog | front / side / back | 0.969 / 0.970 / 0.963 | 0.54 / 0.54 / 0.53 | 1.05 |
| Fox | front / side / back | 0.976 / 0.980 / 0.965 | 0.53 / 0.50 / 0.53 | 0.95 |

All twelve views pass. The rest of the outline is soft fur: single hairs in the drawings are finer than the hair of the models.

## How it works, and its limits

- **At the front, side and back** the model shows the drawing's own pixels. While it turns, they fade into the model's own
  paint, which is mixed from all three drawings.
- **The three drawings do not show exactly the same body.** A collar, hem or tail sits a little differently in each. The
  model changes its shape slightly while it turns, so that each view is right. You can see small shifts if you look for them.
- **Between the drawn views** nothing can be checked against a drawing. That part was judged by eye.
- **Dog:** the cheek is a little too yellow, and the fur has a few pale spots under the arms, when he is seen at an angle.
- **All of this happens in `still.js`.** In Blender the files show the plain paint without the drawn light. They pass the
  official glTF checker without errors or warnings, but have not been opened in Blender.
- **Weight:** 148,000 to 191,000 triangles each. Fine for one or two on screen. A lighter version for phones and
  for groups is not made yet. Nothing here has been tried on a real phone.

## In three.js

Tested with three.js 0.188.

```js
import { Still } from './still.js';

const fox = await Still.load('fox.glb');
scene.add(fox.object);       // stands on y = 0 and looks towards +z

// for every picture:
fox.update(camera);
```

## Building them again

`source/` expects this repository at `source/repo`, a Python environment at `source/venv`, `npm install` in `source/`, and
a headless Chrome in `source/browser`. Then, for each character: `./kit.sh fox shape`, `coat`, `layer`, `export`.
Everything special about one character is in `source/characters/<name>/spec.py`.
