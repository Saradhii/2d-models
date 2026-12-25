# Approved reference: start here

The goal: 3D models for a cozy game that look exactly like these characters. **Cuteness comes first**, so the face matters most.

Use the pictures in `reference/characters/`. They replace the ones in `models-pack.zip`, which is kept only as the original source.

## What is in each character folder

| File | What it is for |
|---|---|
| `front.png` `side.png` `back.png` | Clean pictures with no background. All 1200 x 1200, same height, feet on the same line (y = 1140) |
| `turnaround.jpg` | All three views next to each other with height lines |
| `colours.png` / `colours.json` | The right colours, with the exact place each was read from |
| `measurements.json` | Positions of eyes, nose, mouth and more, in pixels on `front.png` |

"left" and "right" always mean the side of the **picture**. The front views are at their original size; only the background was removed. Side and back views were smaller, so they were enlarged about 1.1 to 1.55 times and are a little softer.

## Problems found, and what to follow

| Character | Problem in the original pack | Follow this |
|---|---|---|
| Rabbit | Two different designs | Navy collar, brown buttons on one side only (`front.png`). Ignore both `red-scarf-friends` pictures |
| Rabbit | Dark line down the back of the head, small grey bits above the ears | Drawing mistakes. Do not model them |
| Dog | Arms bent forward in the side view, hanging in front and back | Arms hang down. The side view here was corrected, using the dog's own fur |
| Dog | Tail looks different in each view | It is a tail that moves. Use the side view for its shape and size |
| Fox | Tail tip is white in front and side, almost grey in back | White tip |
| Fox | Bright white edge around the back and side views | That is light, not fur colour |
| Sloth | Long claws in front and back, almost hidden in the side view | Long claws, three per hand (`front.png`) |
| Sloth | Fur is browner in front, paler in side and back | Front colours |
| All | Old colour sheets had wrong colours: orange raincoat, near-black tongue | `colours.json` here |
| All | Close-ups were plain crops with no extra detail | Zoom into the views here |
| All | Floor shadows and grey backgrounds in the pictures | Removed |

**When two views disagree, the front view wins.**

## Rules for building a model

1. Match the face first: eye size, eye spacing, the white dot in each eye, nose, mouth.
2. Then the outline from the front, side and back.
3. Then colours, using `colours.json`. The drawings have light painted in: use `mid` as the base colour and let your lights make the rest.
4. Fur must match in length, direction, colour and softness. Single hairs do not need to match.
5. Keep the characters' sizes compared to each other. The rabbit is the shortest.

## Check your work

Render the model from the front, side and back with a transparent background, then run the check below.

Use this camera. We worked it out from the sloth drawings, and a first 3D test of the sloth lined up with it. The other four characters have not been tested yet:

- height: the middle of the body, looking straight ahead (not down)
- distance: about 2.6 times the body height, so there is a little perspective
- picture: 1200 x 1200, with the character's height and feet where they are in `front.png`

```
pip install pillow numpy
python tools/compare.py sloth front my_render.png
```

It prints pass or fail and saves a picture showing what is wrong and where. The limits are a starting point. Passing is needed, but a person must still look and say "that's them".

## What a full character set needs

We learned this by building the sloth in 3D from these drawings. New characters should have all of it from the start. Finish and approve one full set before drawing many.

1. **Views:** front, side, back and three-quarter. Without the three-quarter view the shape of the face is a guess.
2. **One design in every view:** same fur colour, same claws, same buttons, same arm pose, same height.
3. **Flat, even light.** Warm or blue light painted into the drawing hides the real colours.
4. **Real close-ups** of the eyes, nose, mouth, hands and feet, drawn larger. Not crops.
5. **A fur guide:** which way the fur grows, and how long it is on each part.
6. **Arms a little away from the body,** so the clothes and the sides can be seen.
7. **Faces for the game:** eyes closed, happy, sad, surprised, talking.
8. **Parts that are normally hidden:** inside of the mouth, soles of the feet, body under the clothes.
9. **Size:** at least 2000 pixels tall. The largest one here is 1152.
