"""publish_five.py NAME ... : first five characters. The user's 1200 pictures stay as they are; new: three_quarter.png (1200) beside them, large/ with all four views at 3000, a gallery sheet, and the notes in reference/."""
import sys, shutil, pathlib, re, subprocess, numpy as np
from PIL import Image
L = pathlib.Path("/home/ubuntu/projects/2d-models-lab"); C = L / "repo/reference/characters"; R = L / "repo/reference"; FIVE = ["rabbit", "dog", "fox", "bison", "sloth"]; V = ["front", "three_quarter", "side", "back"]
for n in sys.argv[1:]:
    assert n in FIVE; d = C / n; big = d / "large"; big.mkdir(exist_ok=True)
    for v in V:
        s = L / f"cloud_in/big/{n}-{v}.png"; assert Image.open(s).size == (3000, 3000), s; shutil.copy(s, big / f"{v}.png")
    shutil.copy(L / f"new/{n}/three_quarter.png", d / "three_quarter.png")
ready = [n for n in FIVE if all((C / n / f"large/{v}.png").exists() for v in V)]; left = [n for n in FIVE if n not in ready]
# notes
p = R / "README.md"; t = p.read_text()
row = "| `three_quarter.png` | The same character turned 45 degrees to the right, same height and feet line, 1200 x 1200 |\n| `large/` | Front, three-quarter, side and back at 3000 x 3000, for close-ups. Same pictures, enlarged. All measurements and `tools/compare.py` count in the 1200 x 1200 pictures |\n"
if "| `large/` |" not in t: t = t.replace("| `turnaround.jpg` | ", row + "| `turnaround.jpg` | ", 1)
t = re.sub(r"\| `three_quarter\.png` \| .*\|\n", "| `three_quarter.png` | The same character turned 45 degrees to the right, same height and feet line, 1200 x 1200" + (f" (not yet for: {', '.join(left)})" if left else "") + " |\n", t); p.write_text(t)
p = R / "still-to-draw.md"; t = p.read_text()
a = f"1. **Three-quarter view.** Without it, the depth of the face is a guess. Ready for {', '.join(ready)}; still missing: {', '.join(left)}." if left else "1. ~~Three-quarter view.~~ Done for all five: `three_quarter.png`."
b = f"5. **Larger front, side and back,** at 3000 x 3000. Ready for {', '.join(ready)} in `large/`, enlarged by a computer from the 1200 x 1200 pictures; still missing: {', '.join(left)}." if left else "5. ~~Larger front, side and back.~~ Done for all five: `large/`, enlarged by a computer from the 1200 x 1200 pictures."
t = re.sub(r"(?m)^1\. .*Three-quarter view.*$", lambda m: a, t); t = re.sub(r"(?m)^5\. .*Larger front, side and back.*$", lambda m: b, t); p.write_text(t)
subprocess.run([sys.executable, str(L / "scripts/publish.py"), "--sheets", *sys.argv[1:]], check=True); print("ready", ready, "left", left)
