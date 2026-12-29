"""eyes_put.py NAME-VIEW 'JSON' : writes work/NAME-VIEW_eyes.json (colour is taken from work/iris_colours.json), paints cloud_in/NAME-VIEW.png -> work/NAME-VIEW_eyes.png and shows it in work/heads.png"""
import os; os.chdir('/home/ubuntu/projects/2d-models-lab')
import sys, json, subprocess
q, e = sys.argv[1], json.loads(sys.argv[2]); n = q.rsplit("-", 1)[0]; c = json.load(open("work/iris_colours.json"))[n]; src = sys.argv[3] if len(sys.argv) > 3 else f"cloud_in/{q}.png"
for z in e: z.setdefault("colour", c)
json.dump(e, open(f"work/{q}_eyes.json", "w")); P = "venv/bin/python"; subprocess.run([P, "scripts/eyes_turned.py", src, f"work/{q}_eyes.png", f"work/{q}_eyes.json"], check=True); a = []
for z in e: x = [p[0] for p in z["ball"]]; y = [p[1] for p in z["ball"]]; w = int(max(max(x) - min(x), max(y) - min(y)) * 1.9); a += [f"work/{q}_eyes.png", str(int((max(x) + min(x)) / 2 - w / 2)), str(int((max(y) + min(y)) / 2 - w / 2)), str(w)]
subprocess.run([P, "scripts/heads.py", *a], check=True)
