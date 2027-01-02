"""Draws the interface art and packs it for the game.

    python Tools/UI/make_ui.py                       everything: Content/UI/ui_atlas.png and ui_atlas.json, and the cursors
    python Tools/UI/make_ui.py --only spell_ logo    only the sprites whose names begin like this, the rest stays as it was
    python Tools/UI/mock.py                          what the windows look like, without the engine

FRPGUIArt loads both files at run time. Everything is generated: change the drawings, not the PNG. Frames are in ornaments.py, weapons and
items are renders of the models (things.py), spells, blood and the title are the distance fields of icons.py, frames.py, gothic.py and
backdrop.py, which fine.py makes smooth. Needs numpy and Pillow.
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
import fine  # noqa: E402  before everything that draws
import backdrop  # noqa: E402
import frames  # noqa: E402
import gothic  # noqa: E402
import hud  # noqa: E402
import icons  # noqa: E402
import ornaments  # noqa: E402
import pixel as px  # noqa: E402
import things  # noqa: E402
import wands  # noqa: E402
from forge import Piece, grid_of, smooth, still, to_linear  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "Content" / "UI"
WIDTH = 4096
K = fine.DETAIL
EMBLEM = 128
ITEMS = {r["Id"]: r for r in json.loads((REPO / "Content/Data/Items.json").read_text(encoding="utf-8-sig"))}


def emblem(*what):
    """A spell as a round picture in a ring of old gold. 16 units, EMBLEM pixels."""
    picture = icons.spell_icon(what[0], 32) if len(what) == 1 else icons.generic_icon(*what, 32)
    p = Piece(32, 32, 4, 21)
    d = np.hypot(p.X - 16, p.Y - 16)
    p.add(np.abs(d - 14.1) - 1.55, "gold", 0, 1.5, tint=(214, 184, 158))
    picture = fine.resized(picture, EMBLEM, EMBLEM)
    X, Y = grid_of(32, 32, 4)
    inside = still(np.ones((*X.shape, 3)), smooth(14.4, 13.8, np.hypot(X - 16, Y - 16)), 4)[..., 3]
    picture[..., 3] = np.uint8(picture[..., 3].astype(int) * inside // 255)
    picture[..., :3] = np.uint8(picture[..., :3] * np.clip(1.25 - (np.hypot(*(np.mgrid[0:EMBLEM, 0:EMBLEM] - EMBLEM / 2)) / (EMBLEM / 2))[..., None] ** 3 * 0.8, 0, 1))
    return px.paste(picture, p.render(), 0, 0)


def potion(name):
    """The bottles of the other resources: that of mana in another colour."""
    a = things.load("ManaPotionSmall").astype(float)
    light, grey = a[..., :3].max(-1, keepdims=True), a[..., :3].mean(-1, keepdims=True)
    blue = np.clip((a[..., 2:3] - a[..., :1] - 24) / 60, 0, 1)
    tone = {"Fury": (255, 120, 30), "Resolve": (242, 196, 96), "Energy": (158, 226, 62)}[name]
    a[..., :3] = a[..., :3] * (1 - blue) + (np.array(tone) / 255 * light * 0.92 + 0.14 * grey) * blue
    return np.uint8(np.clip(a, 0, 255))


def body_of_drip(index):
    """The upper end of a drip, which is stretched downwards."""
    tip = frames.drip(index)[1]
    return np.repeat(tip[:1], 4 * K, 0)


def lamp(element, n):
    """Light of a lantern on the title screen."""
    X, Y = grid_of(n, n, 2)
    r = np.hypot(X - n / 2, Y - n / 2) / (n / 2)
    colour = np.array(px.RAMPS[wands.ELEMENT_RAMP[element]][-3], float) / 255
    return still(to_linear(np.broadcast_to(colour, (*X.shape, 3))), 0.7 * np.clip(1 - r, 0, 1) ** 1.6, 2)


def flake(name):
    return frames.title_bats()[name]


def flame(side, step):
    """One of four steps of the fires on the title screen."""
    size, seed = {"l": (1.15, 3), "r": (1.3, 5)}[side]
    w, h = int(44 * size), int(60 * size)
    a = px.Art(w, h)
    backdrop.burn(a, w / 2, h, size, seed, step * np.pi / 2)
    return a.resolve()


def sign(name):
    """What can be done at a watchfire, 32 units: the fire itself, blood, something that grows, and a lantern for the road."""
    if name == "tree":
        import forge_pictures
        return fine.resized(forge_pictures.sprites()["heart_Sap"], 32 * K, 32 * K)
    if name == "travel":
        return fine.resized(things.load("StaffLantern"), 32 * K, 32 * K)
    if name == "rest":
        whole = hud.sculpted(K, "Brazier")
        h, w = whole.shape[:2]
        fire = hud.watch_flame(K, 0.3, False)
        picture = px.paste(px.paste(px.blank(w, h), fire, (w - fire.shape[1]) // 2, 0), whole, 0, 0)
    else:
        picture = hud.blood_drop(2 * K)
    h, w = picture.shape[:2]
    size = 32 * K
    scale = size / max(h, w)
    small = fine.resized(picture, round(w * scale), round(h * scale))
    return px.paste(px.blank(size, size), small, (size - small.shape[1]) // 2, (size - small.shape[0]) // 2)


def jobs():
    """Name, painter, its arguments, and how many units it is large when that does not follow from DETAIL."""
    out = {name: (entry, None) for name, entry in ornaments.kit_jobs().items()}
    for name, size in (("halo", (64, 64)),):
        out[name] = (out[name][0], size)
    for key in ornaments.slider():
        out[key] = ((part_of, "slider", key), None)
    out["vignette"] = ((ornaments.vignette,), (160, 90))
    for n in icons.SPELLS:
        out[f"spell_{n}"] = ((emblem, n), (16, 16))
    for e in icons.ELEMENTS:
        for s in icons.SHAPES:
            out[f"generic_{e}_{s}"] = ((emblem, e, s), (16, 16))
    for name, row in ITEMS.items():
        out[("wand_" if row["Type"] == "Staff" else "loot_") + name] = ((things.load, "MatBeatingHeart" if name.startswith("Soul") else name), (40, 40))   # a soul lies on the ground as that heart, too
    for name in ("Fury", "Resolve", "Energy"):
        out[f"loot_{name}Potion"] = ((potion, name), (40, 40))
    out.update({"logo": ((gothic.logo,), None), "you_died": ((frames.you_died,), None), "curtain": ((frames.curtain,), None), "divider": ((frames.divider,), None),
                "flourish_left": ((frames.flourish, 1), None), "flourish_right": ((frames.flourish, -1), None), "flourish_centre": ((frames.flourish_centre,), None),
                "splat_a": ((frames.splat, 3, 72, 48), None), "splat_b": ((frames.splat, 8, 96, 56, 34), None), "splat_c": ((frames.splat, 14, 48, 32, 18), None)})
    for i in range(4):
        out[f"drip_body_{i}"], out[f"drip_tip_{i}"] = ((body_of_drip, i), None), ((part_of, "drip", i), None)
    for key in ("button", "button_hover", "button_press", "button_off"):
        out[key] = ((part_of, "button", key), None)
    for name in ("rest", "level", "tree", "travel"):
        out[f"sign_{name}"] = ((sign, name), (32, 32))
    for key in ("arrow", "arrow_back"):
        out[key] = ((part_of, "kit", key), None)
    for name, element, n in (("glow_Fire_32", "Fire", 26), ("glow_Frost_40", "Frost", 34), ("glow_Void_80", "Void", 66)):
        out[name] = ((lamp, element, n), (n, n))
    for i in range(3):
        out[f"title_bat_{i}"] = ((flake, f"title_bat_{i}"), None)
    for side in "lr":
        for i in range(4):
            out[f"title_fire_{side}_{i}"] = ((flame, side, i), None)
    for name, seed in (("fog_a", 0), ("fog_b", 1)):
        out[name] = ((fog, seed), (256, 44))
    return out


def part_of(where, key):
    if where == "slider":
        return ornaments.slider()[key]
    if where == "button":
        return ornaments.buttons()[key]
    if where == "drip":
        return frames.drip(key)[1]
    return frames.arrow("gold")[:, ::1 if key == "arrow" else -1].copy()


def fog(seed):
    """Drifting mist that repeats sideways, two pixels for a unit."""
    w, h = 256, 44
    X, Y = grid_of(w, h, 2)
    turn = 2 * np.pi * X / w
    # A noise that is walked around in a circle comes back to where it began
    u, v = 40 + 26 * np.cos(turn), 40 + 26 * np.sin(turn)
    veil = px.noise(u + 0.35 * Y, v - 0.2 * Y, 70 + seed, 9, 4)
    alpha = smooth(0.34, 0.80, veil) * smooth(0, 16, Y) * smooth(h, h - 18, Y) * 0.5
    return still(to_linear(np.broadcast_to(np.array((150, 138, 178)) / 255, (*X.shape, 3))), alpha, 2)


def paint(job):
    name, (painter, *args), size = job
    picture = painter(*args)
    if size is None:
        picture = fine.whole(picture)
        size = (picture.shape[1] // K, picture.shape[0] // K)
    return name, picture, size


def designs():
    """Design, usual element, and the two halves of its name in Items.json."""
    return [[n, wands.DESIGNS[n][1] if n in wands.DESIGNS else "Arcane", *wands.NAMES.get(n, ("", ""))] for n, row in ITEMS.items() if row["Type"] == "Staff"]


def cursors():
    """The system draws the cursor in pixels of the screen, so there is one file for each size of the interface."""
    drawn = frames.cursor()
    h, w = (n // K for n in drawn.shape[:2])
    for k in range(1, 5):
        fine.save(fine.resized(drawn, w * k, h * k), OUT / f"cursor_x{k}.png")


def write_json(path, rows, **more):
    """Name, x, y, width and height in pixels, width and height in units."""
    data = {"Sprites": rows, **more}
    text = json.dumps(data, separators=(",", ":")).replace('"Wands"', '\n"Wands"').replace('],["', '],\n["')
    path.write_text(text + "\n", encoding="ascii", newline="\n")


def build(all_jobs, name, only, width, **more):
    """Paints, packs and writes one sheet."""
    begun = time.time()
    work = [(n, job, size) for n, (job, size) in all_jobs.items() if not only or n.startswith(tuple(only))]
    # The dear ones first, so that no process is left alone with them.
    work.sort(key=lambda j: -{"logo": 9, "you_died": 8, "panel": 7, "window": 7}.get(j[0], 2 if j[0].startswith(("slot", "spell", "generic", "title")) else 1))
    with ProcessPoolExecutor(6) as pool:
        painted = {n: (picture, size) for n, picture, size in pool.map(paint, work)}
    if only:
        sheet = np.asarray(Image.open(OUT / f"{name}.png").convert("RGBA"))
        for n, x, y, w, h, uw, uh, *_ in json.loads((OUT / f"{name}.json").read_text())["Sprites"]:
            if n not in painted and n in all_jobs:
                painted[n] = (sheet[y:y + h, x:x + w], (uw, uh))
    sheet, places = fine.pack({n: picture for n, (picture, _) in painted.items()}, width)
    fine.save(sheet, OUT / f"{name}.png")
    write_json(OUT / f"{name}.json", [[n, *places[n], *painted[n][1]] for n in sorted(painted)], **more)
    print(f"{name}: {len(places)} sprites in {sheet.shape[1]} x {sheet.shape[0]}, {(OUT / f'{name}.png').stat().st_size // 1024} KB, {time.time() - begun:.0f} s")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="*", help="beginnings of names")
    args = parser.parse_args()
    build(jobs(), "ui_atlas", args.only, WIDTH, Wands=designs())
    if not args.only:
        cursors()


if __name__ == "__main__":
    main()
