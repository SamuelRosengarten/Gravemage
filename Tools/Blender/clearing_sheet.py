"""Lays the glow over a picture of clearing_view.py, puts it beside the goal picture, and cuts three pieces out of it at full size.

    python Tools/Blender/clearing_sheet.py Saved/Test/clearing/view.png      writes view_sheet.jpg and view_crops.jpg beside it
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

GOAL = Path(__file__).resolve().parents[2] / "docs" / "art" / "target.jpg"
# In shares of the picture: the gate and the way, the middle of the fight, mushrooms and the wood behind
CROPS = ((0.30, 0.30), (0.53, 0.66), (0.78, 0.27))


def glow(picture):
    """What is bright and colourful shines over its surroundings, as in the finish of the game."""
    a = (np.asarray(picture.convert("RGB")).astype(np.float32) / 255) ** 2.2
    small = picture.convert("RGB").resize((picture.width // 4, picture.height // 4), Image.BOX)
    s = (np.asarray(small).astype(np.float32) / 255) ** 2.2
    vivid = np.clip(s.max(2) - s.min(2) - 0.16, 0, 1)[..., None]
    light = Image.fromarray(np.uint8(np.clip(s * vivid * 1.6, 0, 1) * 255))
    for share, strength in ((0.004, 0.30), (0.014, 0.28), (0.045, 0.26)):
        wide = light.filter(ImageFilter.GaussianBlur(share * picture.width / 4)).resize(picture.size, Image.BICUBIC)
        a = a + np.asarray(wide).astype(np.float32) / 255 * strength
    return Image.fromarray(np.uint8(np.clip(a, 0, 1) ** (1 / 2.2) * 255 + 0.5))


def main():
    path = Path(sys.argv[1])
    picture = glow(Image.open(path))
    goal = Image.open(GOAL).convert("RGB")
    high = 1080
    both = [p.resize((high * 16 // 9, high), Image.LANCZOS) for p in (goal, picture)]
    sheet = Image.new("RGB", (both[0].width * 2 + 12, high))
    sheet.paste(both[0], (0, 0))
    sheet.paste(both[1], (both[0].width + 12, 0))
    sheet.save(path.with_name(path.stem + "_sheet.jpg"), quality=92)
    wide, tall = 1200, 1000
    crops = Image.new("RGB", (wide * 3 + 24, tall))
    for i, (x, y) in enumerate(CROPS):
        left, top = int(x * picture.width - wide / 2), int(y * picture.height - tall / 2)
        left, top = min(max(0, left), picture.width - wide), min(max(0, top), picture.height - tall)
        crops.paste(picture.crop((left, top, left + wide, top + tall)), (i * (wide + 12), 0))
    crops.save(path.with_name(path.stem + "_crops.jpg"), quality=92)


main()
