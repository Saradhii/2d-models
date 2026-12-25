# Sloth, first 3D try

![Drawing and model side by side](renders/compare_front.png)

This is a real 3D model, not a picture: body, eyes, eyelids, nose, claws, pyjamas, buttons and about 312,000 fur strands.

## Files

| File | What it is |
|---|---|
| `sloth.blend` | The model. Open it in Blender 5.x. Camera and lights are already set. |
| `renders/` | Front, side, back and three-quarter pictures, side-by-side pictures with the drawings, and `turning.mp4` |
| `textures/` | Face and eye pictures |
| `shapes.py`, `paint_face.py`, `build.py`, `render.py` | The scripts that make everything |

`sloth.blend` is made by `build.py`. If you change the model by hand in Blender, save it under a new name, or the script will overwrite it.

## Make it again

```
pip install bpy scipy scikit-image pillow numpy
python paint_face.py
python build.py
python render.py front renders/front.png
```

## How close is it?

Scores from `tools/compare.py`, using `--as-is`. **It does not pass yet.** Only the front outline passes.

| Check | Front | Side | Back | Needed |
|---|---|---|---|---|
| Outline overlap | **0.956** | 0.939 | 0.929 | at least 0.95 |
| Colour difference | 9.2 | 14.3 | 10.0 | at most 6.0 |
| Worst face part (left eye) | 9.7 | - | - | at most 5.0 |

The lamps were set by calculation to match the three drawings. Stripe positions, eye outlines, nose and mouth were measured from the front drawing.

## What still needs work

1. **Fur.** The drawing has finer, wavier locks that sweep up from the forehead. Ours are shorter and stiffer.
2. **Side of the face.** This is the weakest view. In the side drawing the eye is bigger and further back, and the cheek is not covered by fur. The fur there is also lighter.
3. **Clothes.** No real folds yet. The collar notch, the seams on the trousers and back, and the cloth weave are missing or too weak.
4. **Hands and feet.** Claws are simpler than in the drawing.
5. **Game version.** This is the high-quality version. The fur strands are too heavy for most games and do not export to GLB or FBX. A game needs a lighter copy with fur made from flat cards or shells.
6. **Movement.** There is no skeleton yet, so he cannot walk or blink.
