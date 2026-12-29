"""first_five.py : three-quarter prompts and reference pictures for the user's own first five characters, into the cloud recipe; copies their front, side and back to new/NAME (untouched)"""
import json, shutil, sys, numpy as np
from PIL import Image
sys.path.insert(0, "scripts"); from views_cast import L, R, END
C = {  # name: (animal, look, face, what is seen from this angle, tail)
"rabbit": ("rabbit", "red-brown fur with lighter cheeks, two long floppy ears hanging down at the sides of the head with dark tips, a small tuft of hair on top of the head, wearing an open yellow raincoat with short wide sleeves and a hood over a navy-blue and cream striped knitted sweater with a navy collar, cream belly fur below the sweater",
  "short rounded muzzle with a small pink nose, a small open smile with two white front teeth, thin whiskers, big emerald-green eyes with a cream patch around each eye, dark eyebrows",
  "the near ear hangs down beside the cheek in front of the hood, the far ear is partly hidden behind the head, the yellow hood lies on the back behind the neck, the raincoat is open at the front and shows the striped sweater, three round brown buttons sit in one row along the near front edge of the raincoat, one white cord hangs on each side of the collar, one flap pocket is on the near side of the coat, large furry feet with cream toes",
  "a small round fluffy red-brown pompom tail"),
"dog": ("shaggy dog", "long wavy golden-cream fur everywhere, a white stripe on the forehead, floppy red-brown ears, a long cream beard and moustache, a white chest, wearing no clothes, only an olive-green canvas backpack with brown leather buckles on the back",
  "broad muzzle covered with a big fluffy cream moustache, a big black nose, mouth open in a happy smile with a pink tongue, long beard under the chin, round white eyes with small dark-brown irises",
  "the near floppy ear, both olive-green shoulder straps with their small brown buckles in front of the shoulders, the olive-green backpack on the back sticking out behind the near shoulder at the left, long shaggy fur on arms, chest and legs, dark claws at the feet",
  "a bushy golden-cream shaggy tail"),
"fox": ("grey fox", "silver-grey fur, a dark grey mask around the eyes, white cheeks and muzzle, big pointed ears with black edges and cream fluff inside, dark brown-black hands and feet, wearing an open rust-orange corduroy jacket with a collar, metal buttons, chest pockets and turned-up cuffs over a cream cable-knit sweater, and dark grey trousers with turned-up hems",
  "slim pointed white muzzle with a small black nose, a calm closed-mouth smirk, amber-brown eyes, the near eyelid half lowered and the far eye a little more open, thick dark eyebrows",
  "the near chest pocket with its flap, the row of metal buttons along the near front edge of the open jacket, the cream cable-knit sweater between the two front edges, the turned-up cuffs, the dark hands with fingers, the dark grey trousers",
  "a very big bushy grey fox tail with a dark band and a white tip, hanging low and curving out"),
"bison": ("bison", "dark brown shaggy fur, a curly fringe on the forehead, two curved cream horns with dark grey tips, small brown ears to the sides below the horns, peach-coloured hands, dark grey hooves, wearing a chunky knitted grass-green cardigan with a wide ribbed shawl collar, ribbed cuffs and three round copper buttons, dark brown furry legs without trousers",
  "very broad heavy peach-coloured muzzle with a wide dark grey nose with two big nostrils, a worried closed mouth turned down, round white eyes with small brown irises, worried raised dark eyebrows",
  "the near horn and the near small ear at the side of the head, the wide ribbed green collar, the closed front of the cardigan with three copper buttons in one row over the round belly, the near knitted sleeve, the peach-coloured hand with thick fingers",
  "a small short dark brown tuft tail just below the hem of the cardigan"),
"sloth": ("sloth", "shaggy grey-brown fur, a flat cream face with a dark brown patch around each eye running down to the cheek, long arms, three long dark grey claws on each hand, wearing lilac pyjamas with darker purple vertical stripes: a short-sleeved top with a wide round neckline and three purple buttons, and wide short trousers",
  "flat cream face with a short rounded muzzle and a black nose, a wide content closed-mouth smile, big round amber-brown eyes in the dark brown patches",
  "the shaggy fur around the flat face, the wide neckline, the front edge of the pyjama top with three purple buttons in one row, the vertical stripes, the short sleeve, the shaggy arm with exactly three long claws, short striped trousers, feet with dark claws", ""),
}
st = json.load(open(R / "style.json")); lf = np.asarray(Image.open(R / "refs/lion-front.png").convert("RGB")).astype(int); bg = tuple(int(v) for v in lf[5, 5])
for n, (a, look, face, seen, tail) in C.items():
    t = f"Exactly one tail, {tail}, is visible behind the body at the left side of the picture." if tail else "No tail is visible."
    p = f"Character turnaround sheet, three-quarter view: the same {a} character as in the reference picture, a cute 3D animated film {a} with {look}. Now the whole character, head and body together, is turned 45 degrees to the right, halfway between front view and side view, facing to the right side of the picture. Both eyes are visible, the far eye at the right partly closer to the edge of the face, and both look in the direction the head points. The face: {face}. All parts of the clothes from the reference picture are seen from this angle: {seen}. Both feet point to the lower right. {t} {END}"
    (R / f"prompts/{n}-three_quarter.txt").write_text(p + "\n"); st[f"{n}-three_quarter"] = f"{n}-front"; print(n, len(p.split()), "words")
    im = Image.open(L / f"repo/reference/characters/{n}/front.png").convert("RGBA"); m = np.asarray(im)[..., 3] > 127; y, x = np.where(m); x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
    h = max((y1 - y0) / .90, (x1 - x0) / .92 * 864 / 672); w = h * 672 / 864; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - .005 * h
    g = Image.new("RGBA", (round(w), round(h)), bg + (255,)); b = Image.new("RGBA", (1800, 1800)); b.paste(im, (300, 300)); g.alpha_composite(b.crop((round(cx - w / 2) + 300, round(cy - h / 2) + 300, round(cx - w / 2) + 300 + round(w), round(cy - h / 2) + 300 + round(h)))); g.convert("RGB").resize((672, 864), Image.LANCZOS).save(R / f"refs/{n}-front.png")
    (L / f"new/{n}").mkdir(exist_ok=True)
    for v in ("front", "side", "back"): shutil.copy(L / f"repo/reference/characters/{n}/{v}.png", L / f"new/{n}/{v}.png")
json.dump(st, open(R / "style.json", "w"), indent=1)
