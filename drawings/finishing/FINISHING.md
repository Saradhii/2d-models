# Finishing a raw drawing (guide for helpers)

You get one raw drawing (896x1152, grey backdrop) of ONE character. You turn it into `new/NAME/front.png` that looks like it belongs to the same family as the characters already on main. The main session does the last check and publishes. **Never** run `publish.py`, `ship.sh`, git commands or `sd-cli`, and never touch files of other characters.

Folder: `/home/ubuntu/projects/2d-models-lab` (all paths below are inside it). Python: `venv/bin/python`. Only write files whose names start with your character's name (`work/NAME_...`, `new/NAME/`). The tools here are shared: do not change them. If you need a special fix, write a small script `work/NAME_fix.py`. The server has little memory: run one command at a time and nothing in the background.

## What good looks like
Look at these first: `repo/reference/gallery/everyone.jpg`, `new/penguin/front.png`, `new/squirrel/front.png`, `new/frog/front.png`. Your character's plan is in `prompts/set2/NAME.txt`.
- **Eyes** (most important): big, round, both looking straight at the viewer, same size, same height, same colour. Clean whites, one iris colour, solid black pupil, ONE small round white dot (upper left in both eyes). No window reflections, no second highlight, no grey haze in the pupil.
- **Feeling:** one clear feeling, the one in the plan. It must be readable when the picture is small.
- **Cute first.** Big head, short chubby body, standing, feet flat.
- **Nothing odd:** no lettering or label-like marks (zips, buttons, belts, patches, hems), no logos, no stray buttons, no extra fingers or limbs, no fangs unless planned, no half-missing parts, no props.
- **Left and right match** where they should: sleeves, buttons, collar, ears.
- **Clean edge** on light AND dark backgrounds: no grey halo, no specks, no holes, no floor shadow under the feet.
- **Colours alive:** the evened light sometimes turns bright cloth brownish or dull. Compare with the raw drawing and with the plan.

## Steps
1. **Look** at the raw drawing at full size. Write down everything that is wrong. If the body, outfit or species is wrong in a way small repairs cannot fix, stop and report "needs a new drawing" with the reason and a better wording for the prompt.
2. **Zoom in on the eyes** with coordinates: `venv/bin/python scripts/eyes_grid.py SRC work/NAME_grid.png x0 y0 x1 y1` and view it. Read off, in drawing pixels, each eyeball outline (the visible white + iris, bounded by the lids) and the iris centre.
3. **Repaint iris, pupil and dot** (the raw ones nearly always have reflections):
   `venv/bin/python scripts/eyes.py SRC work/NAME_painted.png "cx,cy,rx,ry,pr,r,g,b" "cx,cy,rx,ry,pr,r,g,b"`
   (iris centre, iris radii, pupil radius = 56-73% of the iris, iris colour; same numbers left and right, mirrored position.)
   Then keep the paint inside the eyeballs, so lids and lashes stay in front:
   `venv/bin/python scripts/clip_eyes.py SRC work/NAME_painted.png work/NAME_eyes.png "x,y x,y ... (about 12-16 points clockwise)" "x,y x,y ..."`
   If the whites themselves are dirty, or the eyes are too small or look sideways: first new eyeballs with `scripts/eyeball.py IN OUT "cx,cy,rx,ry" ...`; for eyes on domes `scripts/eye_domes.py`; sleepy or annoyed lids `scripts/lids.py`, `scripts/lid_line.py`. Read the first lines of a tool for its arguments.
   View the result enlarged. Eyes that look pasted on are not finished.
4. **Repair other flaws** in the drawing (still in drawing pixels) and view each repair enlarged.
5. **Cut out, scale, even the light:** `scripts/finish_character.sh NAME work/NAME_eyes.png` (third argument = x of the nose in drawing pixels if a tail, fan or shell stands beside the head as high as the head). It may wait a minute for another helper's cutout.
6. **Put the eyes back** after the light step: `venv/bin/python scripts/keep_eyes.py work/NAME.cut.png new/NAME/front.png "outline" "outline"` (same outlines as in step 3).
7. **Edges:** for white or light fur or cloth run `venv/bin/python scripts/clean_white_edge.py new/NAME/front.png`, but keep a copy first and compare: it can pale stripes or thin coloured cords. Keep it only if it is better.
   For smooth skin, short fur and cloth: `venv/bin/python scripts/smooth_edge.py IN OUT .8 2 7` makes one clean outline with edge colours from just inside (removes grey rims, see-through double rims and nibbles). Not for long fluffy fur or fine hairs.
   For long fluffy fur (manes, tails): `venv/bin/python scripts/fur_edge.py IN OUT 9 .12 HUE x0,y0,x1,y1` gives pale hair tips the colour of the fur just inside; use boxes to keep it off shiny clothes.
   Zoom in on an edge on light, dark, orange and blue: `venv/bin/python scripts/zoom.py new/NAME/front.png work/NAME_zoom.png X Y SIZE 4`.
8. **Light:** `venv/bin/python scripts/head_light.py new/NAME/front.png`: the median must be between -7 and 7.
9. **Look again:** `scripts/look.sh NAME`, then view `work/NAME_check.png` (light and dark background) and `work/NAME_face.png`. Go through "What good looks like" line by line. Fix and repeat until every line is true.
10. **Check:** `venv/bin/python repo/tools/check_drawings.py new/NAME`. "whole character inside the picture" and the light line must be ok (a tall tail or fan can fool the light line; then the number from step 8 counts). The "at least 2000 pixels" line fails for everyone, that is known.

## Lessons from earlier characters
- **Keep what makes the drawing cute.** Brows, lids, lashes, dimples and the mouth carry the feeling. Never paint full round eyeballs over brows or lids; clip the paint to the visible eyeball so they stay in front. A first bat was rejected for this: its cheeky scary look was gone.
- **Clean, do not delete.** A button with a lettering-like mark gets a plain face, it is not wiped off the coat. Wiped spots leave smudges.
- **Compare with the raw drawing side by side** at the end. If the raw one has more charm in any spot, that spot is not finished.
- **Thin strands** (feathers, whiskers, gills, tufts): `cutout.py` leaves grey between them. `work/peacock_fix.py` shows a way that works: alpha from the difference to the fitted backdrop, then the backdrop colour is taken out of half-transparent pixels. Copy the idea into your own script.
- **Big tails, fans, shells, hats and manes fool the light measure.** Judge the face and the coat against their own mirror side.
- **One foot or hand tinted blue** by the drawing's side light: bring it back to the colour of the other one.
- Look at the result on light, dark AND a strong colour (orange, blue) before you call it ready.

## Side, three-quarter and back views
1. Eyes seen at an angle: measure with `eyes_grid.py`, write `work/NAME-VIEW_eyes.json` (see the first lines of `scripts/eyes_turned.py`), run `venv/bin/python scripts/eyes_turned.py SRC work/NAME-VIEW_eyes.png work/NAME-VIEW_eyes.json`. Same iris colour as the front, one round dot.
2. `scripts/finish_view.sh NAME VIEW work/NAME-VIEW_eyes.png`: cut out at the height of the front, feet on the same line, eyes made solid. It lists holes: only gaps between arm, tail, legs and body may be there. View `work/NAME-VIEW_check.png`.
3. Edges as in step 7. Small metal parts (zip pulls, buckles) get frayed by the cut-out: repaint them on the canvas (example `work/lion_views_fix.py`).
4. Next to the front: same clothes, buttons, colours, hem all round at the same height, tail on the correct side, exactly ONE tail.
5. `venv/bin/python scripts/glass.py work/NAME_glass.png new/NAME/VIEW.png` maps half see-through areas (inside the figure there may be none). `scripts/solid_rim.py IN OUT x0,y0,x1,y1` makes a glassy rim solid (face, sleeves, paws; not fine hair). Silver or grey parts at the outline (zip teeth, teeth) are cut out as gaps: see `work/lion_side_zip.py`, `work/lion_side_zip2.py`, `work/lion_side_teeth.py`.
6. Do all this before enlarging, so the picture is enlarged only once.

## Report (short)
What was wrong in the raw drawing, what you repaired, what you are still not happy with (be honest, the main session looks at it anyway), the height in % of the fox, the head light number, and your verdict: ready / needs a face redraw / needs a new drawing. For a face redraw, leave a cleaned-up sketch at `work/NAME_sketch.png` (full drawing, 896x1152) and suggest the prompt.
