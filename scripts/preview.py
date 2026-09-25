"""Offline preview of a built variant: before/after strip of every replaced frame, plus an iso mock-up where
the left half is real target water and the right half is recoloured moat (pure-water frames) so the join can be
inspected. Writes dist/preview_<variant>.png (gitignored)."""
import json, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from build_variants import crop, ranges_to_ids, stable_hash  # noqa: E402

variant = sys.argv[1]
cfg = json.load(open(os.path.join(HERE, "moat_frames.json")))
g = cfg["moat"]["group"]
adir = os.path.join(REPO, "packages", variant, "Override", "Atlas", g)
atlas = Image.open(os.path.join(adir, "atlas.png")).convert("RGBA")
meta = json.load(open(os.path.join(adir, "atlas.json")))
H = atlas.height
new = {}
for f in meta["frames"]:
    r = f["rect"]
    new[int(f["name"].rsplit(" ", 1)[1])] = atlas.crop((r["x"], H - r["y"] - r["h"], r["x"] + r["w"], H - r["y"]))
ids = sorted(new)
S = 2
strip = Image.new("RGBA", (len(ids) * 66 * S // 2 + 8, 2 * 66 * S + 8), (40, 40, 40, 255))
for n, i in enumerate(ids):
    x = (n % (len(ids) // 2 + 1)) * 66 * S
    y = (n // (len(ids) // 2 + 1)) * 66 * S
    b = crop(g, i).resize((64 * S, crop(g, i).height * S), Image.NEAREST)
    a = new[i].resize((64 * S, new[i].height * S), Image.NEAREST)
    strip.alpha_composite(b, (x, y))
    strip.alpha_composite(a, (x, y + 33 * S))
tgt = cfg["targets"][variant]
tg_ids = [i for i in ranges_to_ids(tgt["frames"])]
pure = list(cfg["moat"]["water_reference_frames"])
cells = 10
mock = Image.new("RGBA", (cells * 64 + 96, cells * 16 + 48), (0, 0, 0, 255))
for j in range(cells + 2):
    for i in range(cells + 1):
        if i < cells // 2:
            t = crop(tgt["group"], tg_ids[stable_hash(i, j) % len(tg_ids)])
        else:
            t = new[pure[stable_hash(i, j) % len(pure)]]
        mock.alpha_composite(t, (i * 64 + (j % 2) * 32, j * 16))
mock = mock.resize((mock.width * 2, mock.height * 2), Image.NEAREST)
out = Image.new("RGBA", (max(strip.width, mock.width), strip.height + mock.height + 8), (20, 20, 20, 255))
out.alpha_composite(strip, (0, 0))
out.alpha_composite(mock, (0, strip.height + 8))
os.makedirs(os.path.join(REPO, "dist"), exist_ok=True)
p = os.path.join(REPO, "dist", f"preview_{variant}.png")
out.save(p)
print(p, out.size)
