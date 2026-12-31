"""Turns paintings into full-screen pictures on the pixel grid of the game, 960 by 540 with a limited palette.

    python Tools/UI/pictures.py                    Tools/UI/source/end_back.png, if there is one, to Content/UI
    python Tools/UI/pictures.py scene <shot.png>   a screenshot with the first HUD in it to source/court.png, for the mock-ups
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

import pixel as px

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
SIZE = (960, 540)


def cover(image, size):
    k = max(size[0] / image.width, size[1] / image.height)
    w, h = size[0] / k, size[1] / k
    left, top = (image.width - w) / 2, (image.height - h) / 2
    return image.resize(size, Image.Resampling.BOX, box=(left, top, left + w, top + h))


def reduce(image, colours, dither=5.0):
    """Few colours with light ordered dithering, chosen from the picture itself."""
    palette = image.quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    a = np.asarray(image).astype(float)
    h, w = a.shape[:2]
    a += (np.tile(px.BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither)[..., None]
    return Image.fromarray(np.uint8(np.clip(a, 0, 255))).quantize(palette=palette, dither=Image.Dither.NONE).convert("RGB")


def scene(path):
    """Hides the first interface, piece by piece, behind floor and wall from right next to it."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(float)
    out = a.copy()

    def patch(x0, y0, x1, y1, source, soft=8):
        h, w = y1 - y0, x1 - x0
        x = np.minimum(np.arange(w), np.arange(w)[::-1]) + 1
        y = np.minimum(np.arange(h), np.arange(h)[::-1]) + 1
        k = (np.clip(x / soft, 0, 1)[None, :] * np.clip(y / soft, 0, 1)[:, None])[..., None]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - k) + source * k

    def floor_above(x0, y0, x1, y1):
        """The floor just above, mirrored."""
        patch(x0, y0, x1, y1, a[2 * y0 - y1:y0, x0:x1][::-1])

    floor_above(486, 898, 660, 1072)     # orbs
    floor_above(1262, 898, 1434, 1072)
    floor_above(640, 918, 1282, 1080)    # wooden bar with the level on it
    floor_above(366, 1002, 494, 1062)    # gold
    floor_above(1432, 994, 1568, 1062)   # potions
    # Boss bar: plain wall, there and back again.
    wall = a[134:206, 648:926]
    wall = np.concatenate([wall[::-1], wall, wall[::-1]])[72 - 118 + 72:][:118]
    wide = np.concatenate([wall, wall[:, ::-1], wall, wall[:, ::-1]], axis=1)
    patch(505, 14, 1378, 132, wide[:, :873])
    return Image.fromarray(np.uint8(np.clip(out, 0, 255))).resize(SIZE, Image.Resampling.BOX)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "scene":
        scene(sys.argv[2]).save(ROOT / "source" / "court.png", optimize=True)
        return
    for name in ("end_back",):  # the title screen has layers, see backdrop.py
        source = ROOT / "source" / f"{name}.png"
        if source.exists():
            reduce(cover(Image.open(source).convert("RGB"), SIZE), 160).convert("RGBA").save(REPO / "Content" / "UI" / f"{name}.png", optimize=True)
            print(name)


if __name__ == "__main__":
    main()
