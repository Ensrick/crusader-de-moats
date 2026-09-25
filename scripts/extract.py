"""Extract the AllTileSprites atlas + per-sprite rects for the water GM groups into _extracted/ (gitignored).

Read-only against the game. Output:
  _extracted/AllTileSprites.png          full 8192x8192 atlas (decoded)
  _extracted/sprites/<group>.json        [{name, rect{x,y,w,h} (bottom-left origin), pivot{x,y}, ppu, textureRect...}]
  _extracted/crops/<group>/<name>.png    per-sprite crops
"""
import json, os, sys
import UnityPy
from PIL import Image

DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\Stronghold Crusader Definitive Edition_Data"
ROOT = os.path.join(os.path.dirname(__file__), "..", "_extracted")
GROUPS = sys.argv[1:] or ["tile_sea8", "tile_sea_new_01", "tile_sea_shore", "tile_land8", "tile_land_macros",
                          "tile_land3", "tile_land_and_stones", "tile_chevrons", "tile_cliffs"]

env = UnityPy.load(os.path.join(DATA, "resources.assets"))
atlas_img = None
atlas_path = os.path.join(ROOT, "AllTileSprites.png")
os.makedirs(os.path.join(ROOT, "sprites"), exist_ok=True)
if os.path.exists(atlas_path):
    atlas_img = Image.open(atlas_path)
out = {g: [] for g in GROUPS}
for obj in env.objects:
    if obj.type.name == "Texture2D" and atlas_img is None:
        d = obj.read()
        if d.m_Name == "AllTileSprites":
            atlas_img = d.image
            atlas_img.save(atlas_path)
            print("saved atlas", atlas_img.size)
for obj in env.objects:
    if obj.type.name != "Sprite":
        continue
    d = obj.read()
    n = d.m_Name
    if " " not in n:
        continue
    g = n.rsplit(" ", 1)[0]
    if g not in out:
        continue
    tr = d.m_RD.textureRect
    rect = d.m_Rect
    off = d.m_RD.textureRectOffset
    piv = d.m_Pivot
    out[g].append({
        "name": n,
        "rect": {"x": tr.x, "y": tr.y, "w": tr.width, "h": tr.height},
        "spriteRect": {"w": rect.width, "h": rect.height},
        "rectOffset": {"x": off.x, "y": off.y},
        "pivot": {"x": piv.x, "y": piv.y},
        "pixelsPerUnit": d.m_PixelsToUnits,
        "packed": bool(getattr(d.m_RD, "settingsRaw", 0) & 1),
    })
H = atlas_img.size[1]
for g, frames in out.items():
    frames.sort(key=lambda f: int(f["name"].rsplit(" ", 1)[1]))
    with open(os.path.join(ROOT, "sprites", g + ".json"), "w") as fh:
        json.dump(frames, fh, indent=1)
    cdir = os.path.join(ROOT, "crops", g)
    os.makedirs(cdir, exist_ok=True)
    for f in frames:
        r = f["rect"]
        box = (round(r["x"]), round(H - r["y"] - r["h"]), round(r["x"] + r["w"]), round(H - r["y"]))
        atlas_img.crop(box).save(os.path.join(cdir, f["name"].replace(" ", "_") + ".png"))
    print(g, len(frames))
