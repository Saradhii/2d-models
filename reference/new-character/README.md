# How to draw a new character

Read this before drawing. It is based on the five approved characters and on what was missing when we tried to build one of them in 3D.

**Cuteness comes first.** If a rule here makes the character less cute, stop and ask.

## 1. Make it look like one of the family

Open `family-lineup.jpg` and keep it next to you while you draw. The numbers below were measured on the five characters. New characters should stay inside them, unless there is a good reason.

| | Range in the five | Notes |
|---|---|---|
| Total height | 85% to 100% of the fox | Rabbit 85, bison 95, sloth 96, dog 99, fox 100 |
| Head, without ears, horns or hair tuft | about 30% to 45% of the height | Big head, short body |
| Body width, front view | 55% to 76% of the height | Round and soft, never thin |
| Eye width | 4.4% to 7.2% of the height | Fox and rabbit have the largest eyes |
| Coloured part of the eye | 55% to 90% of the eye width | Black pupil is 56% to 73% of that |
| Eyes | 74% to 84% of the way up | |

What all five share:

- Standing on two short legs, arms hanging down, feet flat on the ground
- Large round eyes with clean whites, a dark pupil and a small white dot
- One clear feeling in the face: hopeful rabbit, happy dog, cool fox, worried bison, calm sloth
- One easy-to-remember item: raincoat, backpack, jacket, cardigan, pyjamas
- Real, soft materials: knitted wool, corduroy, rubber raincoat, leather, wood
- Real fur with visible strands, on a simple cartoon shape
- Two or three main colours, soft and warm

A new character needs its **own** feeling, item and main colour. Do not repeat one from the list.

## 2. Draw these pictures

Work in this order. **Get the front approved before you draw anything else.**

| File | What it shows |
|---|---|
| `front.png` | Straight from the front |
| `side.png` | Straight from the side, facing right |
| `back.png` | Straight from the back |
| `three_quarter.png` | Turned halfway between front and side, facing right |
| `faces.png` | The head from the front, 6 times: normal, eyes closed, happy, sad, surprised, talking |
| `close_eyes.png` `close_mouth.png` `close_hand.png` `close_foot.png` | Drawn larger with real extra detail. A zoomed-in crop does not help |
| `hidden.png` | Inside of the mouth, soles of the feet, and the body without coat, bag or hat |
| `fur.png` | Arrows for the direction of the fur, and its length on each part. See `../characters/*/fur.png` |

## 3. Rules for every picture

1. **Size:** 3000 x 3000 pixels, no background (transparent). Use `template.png` as a guide layer and hide it before saving: feet on the 0% line, body in the middle.
2. **Same character in every view:** same height, clothes, buttons, claws, fur colour and arm pose. This was the biggest problem in the first pack.
3. **Even light.** No warm light from one side, no blue shadows, no bright edge, no shadow on the floor. See `../characters/*/even_light_front.png`.
4. **No tilt.** Look straight at the middle of the body, not from above or below.
5. **Arms a little away from the body,** so the sides of the clothes can be seen.
6. **Tail** in the same position in every view.
7. **Nothing cut off** at the edge of the picture.
8. No text, no props, no second character in the picture.

## 4. Before you call it finished

```
pip install pillow numpy
python tools/check_drawings.py path/to/new_character
```

It finds missing views, backgrounds, cut-off parts, different heights, small pictures and light from one side. It **cannot** see if the character is cute, or if a button moved between two views. A person must check that.

Then ask:

- [ ] Is it cute at first sight, also when the picture is small?
- [ ] Does it belong next to the other five in `family-lineup.jpg`?
- [ ] Can you tell who it is from the black outline alone?
- [ ] Is it the same character in every view? Compare button by button, claw by claw.

**Finish and approve one new character completely before starting the next ones.** A mistake found then costs one character, not ten.

## 5. A text you can copy

Replace the parts in [brackets].

> Draw a new character for a cozy game: a [animal] who feels [one feeling] and always wears [one item], main colour [colour].
> Follow `reference/new-character/README.md` exactly and match the style of `reference/new-character/family-lineup.jpg`.
> Start with `front.png` only and show it to me. Do not draw the other views until I approve it.
