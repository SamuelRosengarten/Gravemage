"""Draws the HUD and packs it for the game: Content/UI/hud.png and hud.json, DETAIL pixels for each unit of the interface.

    python Tools/UI/make_hud.py                      everything
    python Tools/UI/make_hud.py --only mana fury     only the sprites whose names begin like this, the rest stays as it was

At 4K one unit is four pixels, and the block of the player is shown at four fifths of that. Smaller screens use smaller copies, which the
game makes when it loads the sheet. The drawings are in hud.py and the renderer in forge.py. Needs numpy and Pillow.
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
import fine  # noqa: E402
import hud  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "Content" / "UI"
DETAIL = 4
WIDTH = 4096
ROOM = 6


def paint(job):
    name, painter, args = job
    return name, painter(DETAIL, *args)


def trim(rgba):
    rows, columns = np.flatnonzero(rgba[..., 3].any(1)), np.flatnonzero(rgba[..., 3].any(0))
    if not len(rows):
        return rgba[:1, :1], 0, 0
    y, x = rows[0], columns[0]
    return rgba[y:rows[-1] + 1, x:columns[-1] + 1], int(x), int(y)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="*", help="beginnings of names")
    args = parser.parse_args()
    begun = time.time()
    work = [(name, entry[0], entry[1:]) for name, entry in hud.jobs().items() if not args.only or name.startswith(tuple(args.only))]
    # The dear ones first, so that no process is left alone with them.
    work.sort(key=lambda j: -(3 if "frame" in j[0] or "boss" in j[0] or "moment" in j[0] else 1))
    with ProcessPoolExecutor(6) as pool:
        painted = dict(pool.map(paint, work, chunksize=2))
    if args.only:
        sheet = np.asarray(Image.open(OUT / "hud.png").convert("RGBA"))
        for name, x, y, w, h, left, top in json.loads((OUT / "hud.json").read_text())["Sprites"]:
            # Back on its full picture, as far as that is known.
            if name not in painted:
                painted[name] = np.pad(sheet[y:y + h, x:x + w], ((top, 0), (left, 0), (0, 0)))
    parts = {name: trim(s) for name, s in painted.items()}
    sheet, places = fine.pack({name: part[0] for name, part in parts.items()}, WIDTH, ROOM)
    fine.save(sheet, OUT / "hud.png")
    # Name, place and size, and where the trimmed part belongs in its full picture, all in pixels.
    rows = [[name, *places[name], *parts[name][1:]] for name in sorted(parts)]
    text = json.dumps({"Detail": DETAIL, "Sprites": rows}, separators=(",", ":")).replace("],[", "],\n[")
    (OUT / "hud.json").write_text(text + "\n", encoding="ascii", newline="\n")
    print(f"{len(rows)} sprites in {sheet.shape[1]} x {sheet.shape[0]}, {(OUT / 'hud.png').stat().st_size // 1024} KB, {time.time() - begun:.0f} s")


if __name__ == "__main__":
    main()
