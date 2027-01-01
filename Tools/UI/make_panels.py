"""Draws the art of the bag and the crafting window and packs it for the game.

    python Tools/UI/make_panels.py          atlas, then both windows as they look at 1920x1080

Writes Content/UI/panel_atlas.png and panel_atlas.json, which FRPGPanelArt loads at run time. The drawings are in panel_art.py,
the items in loot_icons.py, the small letters in font_small.py. panel_mockup.py shows the windows.
"""

import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import font_small  # noqa: E402
import panel_art  # noqa: E402
import pixel as px  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "Content" / "UI"
WIDTH = 1024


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
    atlas = px.blank(WIDTH, 4 * -(-(y + shelf) // 4))
    for name, (x, y, w, h) in places.items():
        atlas[y:y + h, x:x + w] = sprites[name]
    return atlas, places


def main():
    sprites, fonts = panel_art.sprites(), font_small.build()
    glyphs = {f"{cut}/{ord(c)}": s for cut, table in fonts.items() for c, (s, _) in table.items() if s is not None}
    atlas, places = pack({**sprites, **glyphs})
    # Always four channels: Unreal would load a grey picture into another pixel format.
    Image.fromarray(atlas).convert("RGBA").save(OUT / "panel_atlas.png", optimize=True)

    # Name, x, y, width, height. Letters: code point, x, y, width, height, advance. The same form as ui_atlas.json.
    data = {"Sprites": [[n, *places[n]] for n in sorted(sprites)], "Fonts": {}}
    for cut, table in fonts.items():
        data["Fonts"][cut] = {**font_small.METRICS, "Glyphs": [[ord(c), *(places[f"{cut}/{ord(c)}"] if s is not None else (0, 0, 0, 0)), advance]
                                                               for c, (s, advance) in sorted(table.items())]}
    text = json.dumps(data, separators=(",", ":")).replace('"Fonts"', '\n"Fonts"').replace('],"', '],\n"')
    (OUT / "panel_atlas.json").write_text(text + "\n", encoding="ascii", newline="\n")
    size = sum((OUT / f"panel_atlas.{kind}").stat().st_size for kind in ("png", "json"))
    print(f"{len(places)} sprites in {atlas.shape[1]} x {atlas.shape[0]}, {size // 1024} KB")

    import panel_mockup
    panel_mockup.main()


if __name__ == "__main__":
    main()
