"""Draws the interface art and packs it for the game.

    python Tools/UI/make_ui.py            atlas, cursor and preview sheet
    python Tools/UI/mockup.py             the HUD over a picture, see docs/concepts/hud_mockup.png

Writes Content/UI/ui_atlas.png and ui_atlas.json, which FRPGUIArt loads at run time, and the cursor files.
Everything is generated: change the drawings, not the PNG files. Needs numpy and Pillow.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backdrop  # noqa: E402
import font  # noqa: E402
import frames  # noqa: E402
import gothic  # noqa: E402
import icons  # noqa: E402
import pixel as px  # noqa: E402
import player  # noqa: E402
import wands  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "Content" / "UI"
WIDTH = 1024
SWEEP = 32


def icon_job(job):
    kind, name, size = job
    if kind == "frame":
        return getattr(frames, name)(*size)
    if kind == "wand":
        return wands.render(name, size)
    if kind == "emblem":
        return icons.emblem(icons.spell_icon(name, 16) if isinstance(name, str) else icons.generic_icon(*name, 16))
    if kind == "gothic":
        return gothic.glyph(name) if name != "logo" else gothic.logo()
    if kind == "spell":
        return icons.spell_icon(name, size)
    if kind == "element":
        return icons.element_icon(name, size)
    if kind == "shape":
        return icons.generic_icon(*name, size)
    if kind == "item":
        return icons.item_icon(name, size)
    return icons.status_icon(name, size)


def painted_sprites():
    """The slow ones, on a few cores. Icons are 32 for the action bar, 48 for windows and 16 for lists."""
    jobs = {"you_died": ("frame", "you_died", ()), "crest": ("frame", "boss_crest", ()),
            "splat_a": ("frame", "splat", (3, 72, 48)), "splat_b": ("frame", "splat", (8, 96, 56, 34)), "splat_c": ("frame", "splat", (14, 48, 32, 18))}
    for size in sorted(wands.SIZES, reverse=True):
        for n in wands.DESIGNS:
            jobs[f"wands/{n}/{size}"] = ("wand", n, size)
    for n in icons.SPELLS:
        jobs[f"spell_{n}_16"] = ("emblem", n, 16)
    for e in icons.ELEMENTS:
        for s in icons.SHAPES:
            jobs[f"generic_{e}_{s}_16"] = ("emblem", (e, s), 16)
    for size in (32, 48):
        for n in icons.SPELLS:
            jobs[f"spell_{n}_{size}"] = ("spell", n, size)
        for n in icons.ELEMENTS:
            jobs[f"element_{n}_{size}"] = ("element", n, size)
        for e in icons.ELEMENTS:
            for s in icons.SHAPES:
                jobs[f"generic_{e}_{s}_{size}"] = ("shape", (e, s), size)
    for size in (16, 32):
        for n in icons.ITEMS:
            jobs[f"item_{n}_{size}"] = ("item", n, size)
    for n in icons.STATUSES:
        jobs[f"status_{n}"] = ("status", n, 14)
    jobs["logo"] = ("gothic", "logo", 0)
    for c in gothic.LETTERS:
        jobs[f"gothic_{c}"] = ("gothic", c, 0)
    with ProcessPoolExecutor(6) as pool:
        return dict(zip(jobs, pool.map(icon_job, jobs.values(), chunksize=2)))


def frame_sprites():
    n = frames.SLOT
    white = px.blank(4, 4)
    white[:] = 255
    out = {
        "white": white,
        "slot_a": frames.slot_frame("gold"), "slot_b": frames.slot_frame("gold", 1, (n - 6, n - 5)), "slot_c": frames.slot_frame("gold", 4, (5, n - 8)),
        "slot_selected": frames.slot_selected(), "slot_locked": frames.slot_frame("iron", 7, (n - 5, 6)), "slot_cooling": frames.slot_frame("dull", 3, (4, 7)),
        "slot_back": frames.slot_back(), "lock": frames.lock_overlay(), "key_plate": frames.key_plate(),
        "mouse_left": frames.mouse(True), "mouse_right": frames.mouse(False),
        "panel": frames.panel(), "panel_fill": frames.panel_fill(),
        "bar_boss": frames.bar_frame(9, 24, 24, crown=True),
        "flourish_left": frames.flourish(1), "flourish_right": frames.flourish(-1), "flourish_centre": frames.flourish_centre(),
        "shade": frames.shade(160, 44), "shade_right": frames.shade(150, 20, "left", 0.86),
        "curtain": frames.curtain(),
    }
    for i in range(4):
        out[f"drip_body_{i}"], out[f"drip_tip_{i}"] = frames.drip(i)
    for i in range(1, SWEEP + 1):
        out[f"sweep_{i}"] = frames.cooldown_frame(i / SWEEP)
    out.update(frames.vignette())
    out.update(frames.kit_sprites())
    out.update({"tear_16": icons.tear(16), "tear_32": icons.tear(32), "tear_48": icons.tear(48)})
    out.update(frames.wand_slots())
    out.update(player.sprites())
    out.update(frames.motion_sprites())
    out.update(backdrop.flame_sprites())
    out.update(frames.table_sprites())
    for size in wands.SIZES:
        out[f"wire_{size}"] = wands.wire(size)
        if wands.GLOW[size]:
            out.update({f"glow_{e}_{size}": wands.glow(e, size) for e in wands.ELEMENT_RAMP})
    out.update({f"flare_{i}": wands.flare(40, i) for i in range(3)})
    y, x = np.mgrid[0:16, 0:16] - 7.5
    out["tear_16"][np.hypot(x, y) > 5.4] = 0  # stays inside the rim of the round emblem
    out["wand_ghost"] = wands.ghost(40)
    out.update({f"sweep40_{i}": frames.cooldown_frame(i / SWEEP, 40, 150) for i in range(1, SWEEP + 1)})
    out.update({f"rarity_{r}": icons.rarity_glow(r) for r in icons.RARITIES})
    return out


def pack(sprites):
    """Shelves, tallest first, with a gap of one pixel."""
    x = y = shelf = 0
    places = {}
    for name in sorted(sprites, key=lambda k: (-sprites[k].shape[0], -sprites[k].shape[1], k)):
        h, w = sprites[name].shape[:2]
        if x + w > WIDTH:
            x, y, shelf = 0, y + shelf + 1, 0
        places[name] = (x, y, w, h)
        x, shelf = x + w + 1, max(shelf, h)
    height = 4 * -(-(y + shelf) // 4)
    atlas = px.blank(WIDTH, height)
    for name, (x, y, w, h) in places.items():
        atlas[y:y + h, x:x + w] = sprites[name]
    return atlas, places


def save(rgba, path):
    # Always four channels: Unreal would load a grey picture into another pixel format.
    Image.fromarray(rgba).convert("RGBA").save(path, optimize=True)


def build():
    sprites = {**frame_sprites(), **painted_sprites()}
    fonts = font.build()
    offsets = {}
    for key in [k for k in sprites if k.startswith("wands/")]:
        for name, (sprite, x, y) in sprites.pop(key).items():
            sprites[name], offsets[name] = sprite, (x, y)
    capitals = {c: sprites.pop(f"gothic_{c}") for c in gothic.LETTERS}
    fonts["Gothic"] = {**capitals, " ": (None, 18), "\ufffd": (None, 18)}
    glyphs = {f"{cut}/{ord(c)}": s for cut, table in fonts.items() for c, (s, _) in table.items() if s is not None}
    return sprites, fonts, glyphs, offsets


def main():
    sprites, fonts, glyphs, offsets = build()
    atlas, places = pack({**sprites, **glyphs})
    OUT.mkdir(parents=True, exist_ok=True)
    save(atlas, OUT / "ui_atlas.png")
    # The system draws the cursor in screen pixels, so there is one file per scale of the interface.
    for k in range(1, 5):
        save(px.enlarge(frames.cursor(), k), OUT / f"cursor_x{k}.png")

    # Rows of name, x, y, width, height, and for trimmed sprites where they belong in the full picture.
    data = {"Sprites": [[n, *places[n], *offsets.get(n, ())] for n in sorted(sprites)],
            # Design, usual element, and the two halves of its name in Items.json.
            "Wands": [[n, wands.DESIGNS[n][1], *wands.NAMES.get(n, ("", ""))] for n in wands.DESIGNS], "Fonts": {}}
    for cut, table in fonts.items():
        # Code point, x, y, width, height, advance. A width of 0 draws nothing.
        if cut == "Gothic":  # small letters look like capitals
            table = {**table, **{c.lower(): v for c, v in table.items()}}
        rows = [[ord(c), *(places[f"{cut}/{ord(c.upper() if cut == 'Gothic' else c)}"] if s is not None else (0, 0, 0, 0)), advance] for c, (s, advance) in sorted(table.items())]
        data["Fonts"][cut] = {**font.metrics(cut), "Glyphs": rows}
    text = json.dumps(data, separators=(",", ":")).replace('"Fonts"', '\n"Fonts"').replace('"Wands"', '\n"Wands"').replace('],"', '],\n"')
    (OUT / "ui_atlas.json").write_text(text + "\n", encoding="ascii", newline="\n")
    print(f"{len(places)} sprites in {atlas.shape[1]} x {atlas.shape[0]}, {(OUT / 'ui_atlas.png').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
