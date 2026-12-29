# Finishing side, three-quarter and back views (2026-12-27)
Work in `/home/ubuntu/projects/2d-models-lab` (start every command with `cd` there). Python: `venv/bin/python`. No drawing program here, no git, no push, no edits outside the files named below: the main session looks at your result and pushes.

New drawings land in `cloud_in/NAME-VIEW.png` (VIEW = side, three_quarter, back; 896x1152). A loop cuts each one out by itself and makes two sheets:
* `work/NAME-views_raw.png`: finished front | three-quarter | side | back, as drawn. **Look at this first.**
* `work/NAME-VIEW_cu.png`: the cut-out large on dark and on light. Red ticks (left half) = pixels of the drawing, for eyes. Green ticks (right half) = canvas pixels, for `put_back.py` and `spot.py`.
Result that counts: `new/NAME/VIEW.png` (1200x1200, same height as the front, feet at y=1140).

## 1. Judge it next to the front (be strict, this is art people will look at)
Same animal, same face, colours, clothes, buttons, pockets, proportions. Exactly ONE tail (a second tip or stump is a typical fault). Two hands, two feet, right number of ears. Clothes with one even hem, no strips or rags hanging out. Side = real profile to the right; three-quarter = turned to the right; back = no face.
If something big is wrong (other animal shape, wrong outfit, squeezed body), do not repair it: report `REDRAW NAME-VIEW: reason, and what the prompt must say`. Small and middle faults: repair.

## 2. Eyes (side and three-quarter): family look
Clean white, one iris colour as in the front, solid black pupil, ONE round white dot in the upper left of the pupil. If the drawn eye already is like that (small oval dot in a very narrow side eye is fine), leave it.
Else: read the place from the red ticks, zoom with `venv/bin/python scripts/heads.py cloud_in/NAME-VIEW.png X Y WIDTH [picture X Y WIDTH ...]` (-> `work/heads.png`; use `HEADS_OUT=work/heads_NAME.png` in front so that helpers do not overwrite each other), then
`HEADS_OUT=work/heads_NAME.png venv/bin/python scripts/eyes_put.py NAME-VIEW '[{"iris":[cx,cy,rx,ry,tilt],"pupil":[cx,cy,rx,ry],"dot":[x,y,r],"white":[238,239,240],"ball":[[x,y],...]}]'` (last argument: other source picture, optional).
`ball` = outline of the visible eyeball, 14-22 points, lids and lashes outside. `tilt` positive = top leans to the left. Colour comes from the front by itself. Good examples: `work/fawn-three_quarter_eyes.json`, `work/tiger-side_eyes.json`, `work/turtle-side_eyes.json`. View the result, correct until it looks alive and matches the front; both eyes look the same way.

## 3. Repairs in the drawing itself (before the cut-out)
Paint in a copy `work/NAME-VIEW_t.png` with a small script of your own (`work/NAME_VIEW_fix.py`; example with soft masks: `work/squirrel_side_tooth.py`), and give it to `eyes_put.py` as last argument. Removing something at the outline is easier after the cut-out (step 4).

## 4. Cut out again and check the outline
`scripts/fin.sh NAME-VIEW [SOURCE.png]` takes `work/NAME-VIEW_eyes.png` if it exists, else SOURCE, else the drawing (30 s, waits its turn). Look at `work/NAME-VIEW_cu.png` again.
* Parts eaten by the cut-out (white dots, pale flowers, zips, teeth, thin stems): `SPOT_OUT=work/spot_NAME.png venv/bin/python scripts/spot.py NAME-VIEW x0 y0 x1 y1` shows dark | light | drawing with canvas grid; then `venv/bin/python scripts/put_back.py NAME-VIEW "x,y x,y x,y ..." ["second polygon"]` puts the drawing back inside the polygons (stay half a pixel inside the edge).
* Something too much (stump, rag, specks): set the alpha to 0 with a soft-edged polygon, example `work/polar_tail.py`.
* Pale or grey hair tips on dark long fur: `venv/bin/python scripts/fur_edge.py new/NAME/VIEW.png new/NAME/VIEW.png 5 .12 0 x0,y0,x1,y1` only inside boxes with fur, never over cloth.
* Holes: `fin.sh` lists them; right only between arm, tail and body.
`fin.sh` overwrites `new/NAME/VIEW.png`, so keep all after-steps in a script `work/NAME_VIEW_after.sh`.

## 5. Report
Per view one line: ready / REDRAW + reason, what you repaired, what you are not happy with. Honest is more useful than nice.

## 6. New tools (2026-12-27)
* `scripts/key_area.py NAME-VIEW "x,y x,y ..." ...` (polygons in pixels of the DRAWING): for lacy parts that are darker or more colourful than the backdrop (peacock feathers, crests, tassels, thin twigs): works the see-through part out again from the drawing, also between the hairs. Replaces the cut-out inside the polygon; must not contain floor shadow, nor white or grey parts. Example: `work/peacock_side_after.sh`.
* `scripts/key_in.py NAME-VIEW x0,y0,x1,y1 ...` (boxes in the DRAWING, keep them tight): brings back small lost things (flowers, stems, whiskers), white ones too. Example: `work/turtle_back_after.sh`.
* `scripts/stroke.py NAME-VIEW R,G,B WIDTH "x,y x,y ..."` (canvas): thin solid lines.
* `work/furlib.py` (`mask`, `low`, `fur(shape, cx, cy, size, angle)`): paints fur into the drawing before the cut-out. Examples: `work/fawn_back_fix.py`, `work/tiger_back_fix.py`.
* `work/koala_edge.py FILE 3 x0,y0,x1,y1 ...`: smooth outline without grey rim (cloth, skin, short fur). `work/red-panda_fringe.py`: new fur edge.
* Eyes at the outline (far eye): after `fin.sh` look whether a grey strip is left between the eye and the empty backdrop, and take it away with `scripts/erase.py`. Look for hairline cracks beside noses and muzzles too.
* Back views: ears show their outside (no pink), no palms, tail starts where it starts in the side view.

## 7. Checks at full size that found something (27 December, afternoon)
* Double outline: a thin line runs along forehead, nose bridge, chin or sleeve, with a see-through gap to the body. `venv/bin/python scripts/rims.py new/NAME/VIEW.png` prints the places (at 1200 px and at 3000 px). At 1200 px take the line away with `scripts/erase.py`, at 3000 px with `scripts/big_fix.py NAME-VIEW trim x0,y0,x1,y1`. Whiskers, hair, grass and spectacles are found too: look first.
* `scripts/big_fix.py NAME-VIEW holes 10` first, then `trim ...`, last `inner 100` (half see-through lines inside the outline become solid).
* A pale sliver beside the far eye when the eyeball polygon goes further out than the face: erase it.
* `scripts/big_all.sh NAME` runs the usual last steps on all three enlarged views (always from the untouched `work/big/NAME-VIEW_keep.png`) and shows the faces. `noedge` leaves out `big_edge.py` (peacock wheel).
* `scripts/big_edge.py NAME-VIEW`: half see-through seams along the outline (grey on a dark page) become solid. With `cut` it also takes seams of another colour away, but that can leave notches: look.
* `scripts/ab.py A.png B.png x0,y0,x1,y1 ...`: the same places of two large pictures, on dark and light. `scripts/set4.py NAME`: all views next to each other.
* `scripts/detint.py IN OUT "poly" sampleX,sampleY`: takes a coloured reflection out of fur (otter tail).
* Peacock back: the drawn fan was far too small; `work/peacock_wheel.py` builds the wheel out of the front's own feathers. Good way when a big shape is known from the front.

## 8. Added on 29 December
* Tail side: a tail at the viewer's RIGHT in the front view belongs at the viewer's LEFT in the back view. If a back view is right apart from that, mirror it (check pockets, partings and buttons afterwards).
* `scripts/fill_edge.py PICTURE "x,y x,y ..." ...`: fills nicks, slits and double rims at the outline inside the polygons with the colour next to them. Works at any size and changes the file, so keep a copy.
* `scripts/vfill.py`: takes a small flaw out of a smooth surface of a large picture. `scripts/skin_match.py`: brings one skin colour of a view to the front's.
* When the model cannot draw a tail in the back view (cat: floating, doubled, a stump), let it draw the body from a reference WITHOUT tail and put the tail of the finished side view on, bent along a new line: `work/cat_back_tail.py`.
* `scripts/seal_edge.py PICTURE x0,y0,x1,y1 ...`: closes slits, double rims and nicks along the outline inside the boxes; finds the outline by itself (cat's ears at 3000 px).
* `fin.sh` takes `work/cutout.lock` itself. Never put `flock` in front of it, it would wait for itself.
* KNITTING at 3000 px (found on the bison): the enlarger turns stitches and fine ribs into cracked leather or plain lines. Always compare knitted parts with the small picture. `scripts/keep_cloth.py NAME-VIEW green` (or `poly .12 "x,y x,y ..."`) brings the original stitches back; `plain` does the same without sharpening (eye reflections).
* `scripts/defringe.py PICTURE 60 boxes`: pale backdrop between the hairs of warm fur. `scripts/clear_gaps.py PICTURE min=165 boxes`: white wedges between hand and body.
* Tools must save to a `.tmp.png` and rename: the fetch loop once took a file that was just being written for missing and fetched the raw one again.

## 9. Cloth at 3000 px (29 December, evening)
* The enlarger spoils fine patterns: knitting becomes cracks, checks become round cobbles, twill becomes ridges, felt and jersey become smooth leather, sequins become cracked leather. Found on 20 characters that were already on main. So compare EVERY garment with the small picture before shipping: `work/orig_main.py NAME-VIEW:x,y,size ...` (up to 8 places, original on top).
* Repair of a new enlarged picture: `scripts/keep_cloth.py NAME-VIEW COLOUR .1 [boxes] [not:boxes] ["polygons"]`. Repair of a picture that is on main: `scripts/cloth_main.sh` with the same words (always starts from main's version, keeps places repaired by hand).
* COLOUR: `H0-H1-S0-S1-V0-V1` (OpenCV numbers, several joined with `+`; measure them first), `check135` (dark or checked cloth beside white fur), `green`, `rust`. Skin or fur in the same colour range: draw polygons around the cloth (`work/fawn_dress.sh`).
* `SHARP` .45 to .6 for plain cloth, .75 for checks, .9 for sequins. `GRAIN` .010 to .018.
* Look twice: `work/cloth_whole.py NAME` (red = new cloth; no red on hands, faces, fur) and `work/ba.py NAME-VIEW:x,y,size ...` (before on top).
* `scripts/match_tint.py`: brings a tint of one view to the front's.
* `seal_edge.py` and `big_fix.py trim` once cut parts off (dog's tail, rabbit's ear). They now keep every larger part, but zoom in after each use. `big_fix.py` needs the word before every box: `trim BOX trim BOX`.
* `work/pub.sh NAME "Title" "Text"`: takes the views, runs the checker and ships only when the checker finds nothing. Raccoon and squirrel: the checker complains about the light because the raised tail counts as head; measure with `scripts/head_light.py` (7.1 and 5.9, limit 7), then `FORCE=1`.
