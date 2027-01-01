"""Cuts the renders of pieces.py into pictures of 128 pixels: piece_<Id>, heart_<Id>, grip_<Kind> and reaction_<Id>.

    python Tools/UI/forge_pictures.py sheet.png     all of them on one sheet
    blender --background --factory-startup --python Tools/UI/hud_forge.py -- --only Pieces,Spoils,Hearts,Grips,Reactions     renders them first

make_panels.py puts them into Content/UI/panel_atlas.png. For a shadow of what the player does not have, tint the picture black.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "Blender")]
import hud  # noqa: E402
import pieces  # noqa: E402

SIZE = 128


def sprites():
    out = {}
    for scene, (prefix, drawings) in pieces.SCENES.items():
        # Three pixels of the render for one of the picture, as the HUD at twice its size
        whole = np.asarray(hud.sculpted(2, scene))
        whole = whole if whole.dtype == np.uint8 else np.uint8(np.clip(whole, 0, 1) * 255 + 0.5)
        for index, name in enumerate(drawings):
            out[prefix + name] = whole[:, index * SIZE:(index + 1) * SIZE].copy()
    return out


def main():
    found = list(sprites().items())
    columns = 11
    sheet = Image.new("RGBA", (columns * (SIZE + 8), -(-len(found) // columns) * (SIZE + 8)), (38, 32, 44, 255))
    for i, (_, picture) in enumerate(found):
        part = Image.fromarray(picture, "RGBA")
        sheet.paste(part, ((i % columns) * (SIZE + 8) + 4, (i // columns) * (SIZE + 8) + 4), part)
    sheet.convert("RGB").save(sys.argv[1])
    print(len(found), "pictures")


if __name__ == "__main__":
    main()
