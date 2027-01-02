"""The letters of the interface without the engine, for the mockups. Sizes as in Source/RPG/UI/Art/RPGLetters.cpp."""

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[2] / "Content" / "UI" / "Fonts"
# File, height of the letter square, height of the capitals as a part of it, room for the capitals, and from line to line. All in units.
CUTS = {"Text": ("CrimsonText-SemiBold.ttf", 12, 0.647, 8, 14), "Bold": ("CrimsonText-Bold.ttf", 12, 0.647, 8, 14), "Small": ("CrimsonText-SemiBold.ttf", 10.5, 0.647, 7, 11),
        "Name": ("CrimsonText-Bold.ttf", 15, 0.647, 10, 18), "Title": ("PirataOne-Regular.ttf", 21, 0.771, 16, 28), "Gothic": ("PirataOne-Regular.ttf", 60, 0.771, 46, 62)}
EDGE = (9, 5, 9)


@lru_cache(None)
def font(cut, k, scale=1.0):
    return ImageFont.truetype(str(FONTS / CUTS[cut][0]), max(1, round(CUTS[cut][1] * k * scale)))


def measure(text, cut, k):
    return font(cut, k).getlength(text) / k


def wrap(text, cut, width, k):
    lines = []
    for word in text.split():
        if lines and measure(f"{lines[-1]} {word}", cut, k) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def write(image, text, x, y, cut, colour, k, align="left", alpha=1.0, scale=1.0, origin=(0, 0), edged=True):
    """On a picture of Pillow. x and y are units, y the top of the capitals. Without its dark edge it is ink on parchment."""
    if not text or alpha <= 0:
        return
    f = font(cut, k, scale)
    _, em, caps, room, _ = CUTS[cut]
    x -= f.getlength(text) / k * {"left": 0, "centre": 0.5, "right": 1}[align]
    foot = y + scale * 0.5 * (room + em * caps)
    edge = max(1, round(0.5 * k))
    at = (round(x * k) + origin[0], round(foot * k) + origin[1])
    box = f.getbbox(text, anchor="ls", stroke_width=edge)
    w, h = box[2] - box[0] + 4, box[3] - box[1] + 4
    layer = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(layer)
    place = (2 - box[0], 2 - box[1])
    if edged:
        draw.text(place, text, font=f, anchor="ls", fill=(*EDGE, 204), stroke_width=edge, stroke_fill=(*EDGE, 204))
    draw.text(place, text, font=f, anchor="ls", fill=(*colour, 255))
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    image.alpha_composite(layer, (max(0, at[0] + box[0] - 2), max(0, at[1] + box[1] - 2)))
