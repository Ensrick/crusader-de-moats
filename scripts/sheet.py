"""Contact sheet of a GM group's crops with index labels: sheet.py <group> <first> <last> [scale] [cols]"""
import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(__file__), "..", "_extracted")
g, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
scale = int(sys.argv[4]) if len(sys.argv) > 4 else 1
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 16
frames = json.load(open(os.path.join(ROOT, "sprites", g + ".json")))
sel = [f for f in frames if a <= int(f["name"].rsplit(" ", 1)[1]) <= b]
cw = int(max(f["rect"]["w"] for f in sel)) * scale + 4
ch = int(max(f["rect"]["h"] for f in sel)) * scale + 14
rows = (len(sel) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * cw, rows * ch), (255, 0, 255, 255))
dr = ImageDraw.Draw(sheet)
for i, f in enumerate(sel):
    im = Image.open(os.path.join(ROOT, "crops", g, f["name"].replace(" ", "_") + ".png"))
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    x, y = (i % cols) * cw, (i // cols) * ch
    sheet.alpha_composite(im, (x + 2, y + 12))
    dr.text((x + 2, y), f["name"].rsplit(" ", 1)[1], fill=(255, 255, 255, 255))
out = os.path.join(ROOT, f"sheet_{g}_{a}_{b}.png")
sheet.save(out)
print(out, sheet.size)
