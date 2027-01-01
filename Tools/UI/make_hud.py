"""Draws the HUD and packs it for the game, once for each scale of the interface.

    python Tools/UI/make_hud.py                all scales: Content/UI/hud_x1.png to hud_x3.png and hud.json
    python Tools/UI/make_hud.py --scale 2      only 1080p, while trying something out. Writes no hud.json
    python Tools/UI/make_hud.py --scale 2 --only mana fury    only the sprites whose names begin like this, the rest stays as it was
    python Tools/UI/hud_mockup.py              the HUD of every class over pictures of the game

FRPGHudArt loads the picture for the scale it needs. 4K uses the one of 1080p with pixels of two by two. The drawings are in
hud.py and the renderer in forge.py. Needs numpy and Pillow.
"""

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hud  # noqa: E402
import pixel as px  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "Content" / "UI"
SCALES = (1, 2, 3)
WIDTH = 2048


def paint(job):
    k, name, painter, args = job
    return (k, name), painter(k, *args)


def paint_all(scales, only=None):
    work = [(k, name, entry[0], entry[1:]) for k in scales for name, entry in hud.jobs().items() if not only or name.startswith(tuple(only))]
    # The dear ones first, so that no process is left alone with them.
    work.sort(key=lambda j: -j[0] * (3 if "frame" in j[1] or "boss" in j[1] else 1))
    with ProcessPoolExecutor(6) as pool:
        return dict(pool.map(paint, work, chunksize=2))


def trim(rgba):
    rows, columns = np.flatnonzero(rgba[..., 3].any(1)), np.flatnonzero(rgba[..., 3].any(0))
    if not len(rows):
        return rgba[:1, :1], 0, 0
    y, x = rows[0], columns[0]
    return rgba[y:rows[-1] + 1, x:columns[-1] + 1], int(x), int(y)


def pack(sprites, width):
    """Shelves, tallest first. Name, place, size, and where the trimmed part belongs in its full picture, in pixels."""
    parts = {name: trim(s) for name, s in sprites.items()}
    x = y = shelf = 0
    rows = []
    for name in sorted(parts, key=lambda n: (-parts[n][0].shape[0], -parts[n][0].shape[1], n)):
        h, w = parts[name][0].shape[:2]
        if x + w > width:
            x, y, shelf = 0, y + shelf + 1, 0
        rows.append([name, x, y, w, h, parts[name][1], parts[name][2]])
        x, shelf = x + w + 1, max(shelf, h)
    sheet = px.blank(width, 4 * -(-(y + shelf) // 4))
    for name, x, y, w, h, *_ in rows:
        sheet[y:y + h, x:x + w] = parts[name][0]
    return sheet, sorted(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scale", type=int, help="only this one")
    parser.add_argument("--only", nargs="*", help="beginnings of names, together with --scale")
    args = parser.parse_args()
    begun = time.time()
    scales = (args.scale,) if args.scale else SCALES
    painted = paint_all(scales, args.only)
    data = {}
    if args.only:
        sheet = np.asarray(Image.open(OUT / f"hud_x{args.scale}.png").convert("RGBA"))
        for name, x, y, w, h, left, top in json.loads((OUT / "hud.json").read_text())[f"x{args.scale}"]:
            # Back on its full picture, as far as that is known.
            if (args.scale, name) not in painted:
                painted[args.scale, name] = np.pad(sheet[y:y + h, x:x + w], ((top, 0), (left, 0), (0, 0)))
    for k in scales:
        sheet, rows = pack({name: s for (scale, name), s in painted.items() if scale == k}, WIDTH // (2 if k == 1 else 1))
        path = OUT / f"hud_x{k}.png"
        Image.fromarray(sheet).save(path, optimize=True)
        data[f"x{k}"] = rows
        print(f"{path.name}: {len(rows)} sprites in {sheet.shape[1]} x {sheet.shape[0]}, {path.stat().st_size // 1024} KB")
    places = OUT / "hud.json"
    if args.scale and places.exists():
        data = {**json.loads(places.read_text()), **data}
    places.write_text(json.dumps(data, separators=(",", ":")).replace("],[", "],\n[") + "\n", encoding="ascii", newline="\n")
    print(f"{time.time() - begun:.0f} s")


if __name__ == "__main__":
    main()
