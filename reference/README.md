# Approved reference: start here

The goal: 3D models for a cozy game that look exactly like these characters. **Cuteness comes first**, so the face matters most.

Use the pictures in `reference/characters/`. They replace the ones in `models-pack.zip`, which is kept only as the original source.

## What is in each character folder

| File | What it is for |
|---|---|
| `front.png` `side.png` `back.png` | Clean pictures with no background. All 1200 x 1200, same height, feet on the same line (y = 1140) |
| `three_quarter.png` | The same character turned 45 degrees to the right, same height and feet line, 1200 x 1200 (not yet for: rabbit, dog, fox, bison) |
| `large/` | Front, three-quarter, side and back at 3000 x 3000, for close-ups. Same pictures, enlarged. All measurements and `tools/compare.py` count in the 1200 x 1200 pictures |
| `turnaround.jpg` | All three views next to each other with height lines |
| `colours.png` / `colours.json` | The right colours, with the exact place each was read from |
| `measurements.json` | Positions of eyes, nose, mouth and more, in pixels on `front.png` |
| `even_light_front.png` `even_light_side.png` `even_light_back.png` | The same pictures with most of the painted light and shadow removed. Use them to see where each colour starts and ends. Take the exact colour from `colours.json` |
| `fur.png` | Arrows for which way the fur grows, and how long it is on each part |

**Drawing a new character?** Go to [`new-character/`](new-character/README.md).
**Finishing these five?** The missing drawings are listed in [`still-to-draw.md`](still-to-draw.md).

"left" and "right" always mean the side of the **picture**. The front views are at their original size; only the background was removed. Side and back views were smaller, so they were enlarged about 1.1 to 1.55 times and are a little softer.

How far to trust the two new kinds of files:

- **Even light** was made by a computer from the drawings, not drawn again. The light is about two to four times more even than before, but not perfect: some small shadows remain, mostly on the dog's back and on the side views. For the shape and for `tools/compare.py`, use the normal pictures.
- **Fur arrows** were read from the strands in the drawing. Dark blue is a clear reading, light blue is a guess. The **lengths** were measured by eye with a ruler, in pixels on the 1200 x 1200 pictures, so take them as about right, not exact.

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

We learned this by building the sloth in 3D from these drawings. New characters should have all of it from the start.

| | These five characters | New characters |
|---|---|---|
| Front, side, back | Yes | Draw |
| Same design in every view | Mostly. Differences are listed above | Must be right |
| Even light | Yes, made from the drawings | Draw it that way |
| Correct colours | Yes | Read from the finished drawing |
| Fur direction and length | Yes | Draw |
| Three-quarter view | **Missing** | Draw |
| Faces for the game | **Missing** | Draw |
| Real close-ups | **Missing** | Draw |
| Hidden parts | **Missing** | Draw |
| Arms a little away from the body | **No** | Draw it that way |
| At least 2000 pixels tall | **No**, about 900 to 1050 | Draw at 3000 x 3000 |

How to draw them: [`new-character/README.md`](new-character/README.md).
