"""Cuts the renders of pieces.py into pictures of 256 pixels: piece_<Id>, heart_<Id>, grip_<Kind> and reaction_<Id>.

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
import fine  # noqa: E402
import hud  # noqa: E402
import pieces  # noqa: E402
from forge import blur  # noqa: E402

SIZE = 256


def finished(rgba):
    """One cell of a render: smaller, a little sharper, and with the dark line of everything else."""
    a = fine.resized(rgba, SIZE - 8, SIZE - 8).astype(float) / 255
    a = np.pad(a, ((4, 4), (4, 4), (0, 0)))
    rgb, alpha = a[..., :3], a[..., 3:]
    soft = blur(rgb * alpha, 2) / np.maximum(blur(alpha, 2), 0.05)
    rgb = np.clip(rgb + 0.35 * (rgb - soft), 0, 1)
    rgb = np.clip(rgb * 1.10 - 0.30 * rgb * (1 - rgb) ** 2, 0, 1)
    return fine.add_outline(np.uint8(np.dstack([rgb, alpha]) * 255 + 0.5), (8, 5, 10), alpha=235, width=0.42)


def cells(scene, names):
    whole = np.asarray(Image.open(hud.FORGED / f"{scene}.webp").convert("RGBA"))
    wide = whole.shape[1] / len(names)
    return [finished(whole[:, round(i * wide):round((i + 1) * wide)]) for i in range(len(names))]


def sprites():
    out = {}
    for scene, (prefix, drawings) in pieces.SCENES.items():
        out.update(zip((prefix + n for n in drawings), cells(scene, list(drawings))))
    return out


def main():
    found = list(sprites().items())
    columns, side = 12, 150
    sheet = Image.new("RGB", (columns * side, -(-len(found) // columns) * side), (30, 27, 38))
    for i, (_, picture) in enumerate(found):
        part = Image.fromarray(fine.resized(picture, side - 8, side - 8), "RGBA")
        sheet.paste(part, (i % columns * side + 4, i // columns * side + 4), part)
    sheet.save(sys.argv[1])
    print(len(found), "pictures")


if __name__ == "__main__":
    main()
