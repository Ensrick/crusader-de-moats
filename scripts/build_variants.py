"""Generate the moat-water atlas overrides from the extracted vanilla tiles.

Input : _extracted/sprites/<group>.json + _extracted/crops/<group>/*.png (scripts/extract.py)
Config: scripts/moat_frames.json
Output: packages/<variant>/Override/Atlas/<group>/atlas.png + atlas.json   (SE 2.8.0 partial atlas override)

Variants
  sea        moat water pixels replaced by DE sea water (tile_sea_new_01)
  river      moat water pixels replaced by river water (tile_sea8 205-208)
  diagnostic every water frame of tile_sea8 / tile_sea_new_01 / tile_sea_shore tinted per id block and
             labelled with the block letter, to identify in-game which frames the moat really uses

How the recolour works (per moat frame):
  1. waterness w in [0,1] per pixel from the RGB distance to the vanilla moat water colour
     (mean of the reference frames): w=1 at <= NEAR, w=0 at >= FAR, linear between.
  2. target water T(x,y) is sampled from a canvas that tiles the target base frames on the game's
     64x32 iso lattice, anchored so the frame's footprint diamond lands exactly on one lattice cell.
     A pure-water moat frame therefore becomes pixel-identical to one real target tile, which is what
     makes moat-to-sea / moat-to-river joins seamless.
  3. out = lerp(orig, lerp(orig + (T - C_w), T, w), w): full water becomes T, partial (bank blend)
     pixels keep their bank texture and only lose the moat tint, banks/rocks/foam stay untouched.
  Alpha is kept from the vanilla frame.
"""
import json, os, sys, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
EXTRACTED = os.path.join(REPO, "_extracted")
NEAR, FAR = 22.0, 64.0
CELL_PAD = 2
COLS = 32


def ranges_to_ids(ranges):
    return [i for a, b in ranges for i in range(a, b + 1)]


def load_group(group):
    frames = json.load(open(os.path.join(EXTRACTED, "sprites", group + ".json")))
    return {int(f["name"].rsplit(" ", 1)[1]): f for f in frames}


def crop(group, idx):
    return Image.open(os.path.join(EXTRACTED, "crops", group, f"{group}_{idx:03d}.png")).convert("RGBA")


def stable_hash(*parts):
    return int(hashlib.md5("/".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def build_canvas(group, ids, cells=12):
    """Tile the target base frames on the iso lattice: cell (i,j) centre = (i*64 + (j%2)*32 + 32, j*16 + 16)."""
    tiles = [crop(group, i) for i in ids]
    tiles = [t for t in tiles if t.size == (64, 32)]
    if not tiles:
        sys.exit(f"no 64x32 target frames in {group} {ids}")
    W, H = cells * 64 + 96, cells * 16 + 48
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for j in range(cells + 2):
        for i in range(cells + 1):
            t = tiles[stable_hash(i, j) % len(tiles)]
            canvas.alpha_composite(t, (i * 64 + (j % 2) * 32, j * 16))
    return np.asarray(canvas).astype(np.float32), cells


def recolour(frame_img, frame_idx, canvas, cells, c_w):
    a = np.asarray(frame_img).astype(np.float32)
    h, w = a.shape[:2]
    # anchor lattice cell chosen per frame so different moat variants use different target variants
    ci = 2 + stable_hash("i", frame_idx) % (cells - 4)
    cj = 4 + 2 * (stable_hash("j", frame_idx) % ((cells - 6) // 2))
    cx, cy = ci * 64 + (cj % 2) * 32 + 32, cj * 16 + 16
    # footprint diamond centre inside the frame: x=32, y = h-16 from the top (pivot 16.5 px above bottom)
    x0, y0 = cx - 32, cy - (h - 16)
    t = canvas[y0:y0 + h, x0:x0 + w, :3]
    if t.shape[:2] != (h, w):
        raise RuntimeError(f"canvas too small for frame {frame_idx} ({w}x{h})")
    rgb = a[..., :3]
    d = np.linalg.norm(rgb - c_w, axis=-1)
    wt = np.clip((FAR - d) / (FAR - NEAR), 0.0, 1.0)[..., None]
    shifted = np.clip(rgb + (t - c_w), 0, 255)
    water = shifted * (1 - wt) + t * wt
    out = rgb * (1 - wt) + water * wt
    res = np.concatenate([out, a[..., 3:4]], axis=-1)
    return Image.fromarray(np.clip(res + 0.5, 0, 255).astype(np.uint8), "RGBA")


def pack(group, items, out_dir):
    """items: list of (idx, PIL image, vanilla frame meta). Writes atlas.png + atlas.json (bottom-left rects)."""
    cw = max(im.width for _, im, _ in items) + CELL_PAD * 2
    ch = max(im.height for _, im, _ in items) + CELL_PAD * 2
    cols = min(COLS, len(items))
    rows = (len(items) + cols - 1) // cols
    W, H = cols * cw, rows * ch
    W, H = (W + 3) // 4 * 4, (H + 3) // 4 * 4  # BC-compressible later
    atlas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    frames = []
    for n, (idx, im, meta) in enumerate(items):
        x = (n % cols) * cw + CELL_PAD
        top = (n // cols) * ch + CELL_PAD
        atlas.paste(im, (x, top))
        frames.append({
            "name": f"{group} {idx:03d}",
            "rect": {"x": x, "y": H - top - im.height, "w": im.width, "h": im.height},
            "pivot": meta["pivot"],
        })
    os.makedirs(out_dir, exist_ok=True)
    atlas.save(os.path.join(out_dir, "atlas.png"), optimize=True)
    with open(os.path.join(out_dir, "atlas.json"), "w") as fh:
        json.dump({"pixelsPerUnit": 64, "material": "Plain", "frames": frames}, fh, indent=1)
    print(f"  {out_dir}: {len(frames)} frames, {W}x{H}")


def build_recolour(variant, cfg, out_root):
    m = cfg["moat"]
    tgt = cfg["targets"][variant]
    moat_meta = load_group(m["group"])
    ref = np.concatenate([
        (lambda a: a[a[..., 3] > 200][:, :3])(np.asarray(crop(m["group"], i)).astype(np.float32))
        for i in m["water_reference_frames"]])
    c_w = ref.mean(0)
    canvas, cells = build_canvas(tgt["group"], ranges_to_ids(tgt["frames"]))
    items = []
    for idx in ranges_to_ids(m["frames"]):
        if idx not in moat_meta:
            print(f"  skip missing {m['group']} {idx}")
            continue
        items.append((idx, recolour(crop(m["group"], idx), idx, canvas, cells, c_w), moat_meta[idx]))
    print(f"[{variant}] moat water colour {c_w.round(1)} -> {tgt['group']} {tgt['frames']}")
    pack(m["group"], items, os.path.join(out_root, "Override", "Atlas", m["group"]))


DIAG_BLOCKS = {
    "tile_sea8": [("A", 1, 8), ("B", 9, 13), ("C", 205, 208), ("D", 237, 332), ("E", 333, 333),
                  ("F", 533, 536), ("G", 565, 632), ("H", 661, 661), ("I", 669, 676), ("J", 733, 736),
                  ("K", 765, 1196), ("L", 1197, 1452), ("M", 1453, 1708), ("N", 1709, 1804), ("O", 1805, 1864)],
    "tile_sea_new_01": [("P", 1, 42), ("Q", 43, 144), ("R", 145, 246), ("S", 1477, 2167)],
    "tile_sea_shore": [("T", 1, 816)],
}
DIAG_COLOURS = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180),
                (70, 240, 240), (240, 50, 230), (210, 245, 60), (250, 190, 212), (0, 128, 128), (220, 190, 255),
                (170, 110, 40), (255, 250, 200), (128, 0, 0), (170, 255, 195), (128, 128, 0), (255, 215, 180),
                (0, 0, 128), (255, 255, 255)]


def build_diagnostic(out_root):
    try:
        font = ImageFont.truetype("arialbd.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    n = 0
    for group, blocks in DIAG_BLOCKS.items():
        meta = load_group(group)
        items = []
        for letter, a, b in blocks:
            col = np.array(DIAG_COLOURS[n % len(DIAG_COLOURS)], np.float32)
            n += 1
            for idx in range(a, b + 1):
                if idx not in meta:
                    continue
                im = crop(group, idx)
                arr = np.asarray(im).astype(np.float32)
                arr[..., :3] = arr[..., :3] * 0.4 + col * 0.6
                im = Image.fromarray(arr.astype(np.uint8), "RGBA")
                dr = ImageDraw.Draw(im)
                cx, cy = 32, im.height - 16
                dr.text((cx, cy), letter, font=font, fill=(0, 0, 0, 255), anchor="mm", stroke_width=2,
                        stroke_fill=(255, 255, 255, 255))
                items.append((idx, im, meta[idx]))
        pack(group, items, os.path.join(out_root, "Override", "Atlas", group))


def main():
    variants = sys.argv[1:] or ["sea", "river", "diagnostic"]
    cfg = json.load(open(os.path.join(HERE, "moat_frames.json")))
    for v in variants:
        out_root = os.path.join(REPO, "packages", v)
        if v == "diagnostic":
            build_diagnostic(out_root)
        else:
            build_recolour(v, cfg, out_root)


if __name__ == "__main__":
    main()
