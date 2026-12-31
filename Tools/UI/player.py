"""The player's bars above the wands: health, mana, and the line of experience that starts at the level.

One frame of the metal of the wand slots. The fills are one colour per row, so they stay smooth and can be stretched to any
length. SRPGHudOverlay::DrawPlayer puts them between the back and the frame.
"""

import numpy as np

import frames
import pixel as px

WIDTH, HEIGHT = 315, 50
# x, y, width, height of the hollows in the frame. SRPGHudOverlay.cpp has the same numbers.
HEALTH, MANA, XP = (5, 5, 305, 18), (5, 25, 305, 10), (50, 41, 233, 3)

# Height, a line of light, then the colours from top to foot.
FILLS = {
    "health": (18, "ff9a80", "f0503e d42a2c bd1f26 a31821 86111c 5a0a14"),
    "health_low": (18, "ffd8b4", "ff8a62 f2483a dc2c2e be2026 9a1620 6e0e17"),
    "trail": (18, "ffe2a6", "f4b468 e89a56 da8447 c26c3a a0542c 6e3018"),
    "gain": (18, "f0ffc8", "b4e878 86cc58 66b048 4c923c 367432 204c26"),
    "mana": (10, "9ccbf6", "4a90e0 2e72ca 2660b2 1f5098 183f7c 112c5a"),
    "missing": (10, "ff9a80", "d64a4a b03840 983038 822832 6a1f2a 4a141e"),
    "xp": (3, "f6dcff", "c684f4 8f4fc8"),
    "boss": (9, "ff8a6c", "d63430 b8242a 9c1c22 82141c 6a0e16 480a12"),
    "shield": (2, "f4ffff", "a4e0ea"),
}


def fill(name):
    height, light, stops = FILLS[name]
    colours = lambda text: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in text.split()], float)
    stops = colours(stops)
    at = np.linspace(0, len(stops) - 1, height - 1)
    rows = np.vstack([colours(light), np.stack([np.interp(at, np.arange(len(stops)), stops[:, k]) for k in range(3)], 1)])
    out = px.blank(8, height)
    out[..., :3] = np.uint8(rows + 0.5)[:, None]
    out[..., 3] = 255
    return out


def back():
    """The hollows, dark versions of what fills them, so that an empty bar still says which one it is."""
    out = px.blank(WIDTH, HEIGHT)
    out[2:-2, 2:-2] = (17, 13, 22, 255)
    for (hx, hy, hw, hh), top, foot in ((HEALTH, (28, 8, 13), (60, 18, 25)), (MANA, (10, 13, 30), (24, 32, 62)), (XP, (22, 14, 34), (50, 32, 70))):
        for i in range(hh):
            k = i / max(hh - 1, 1)
            out[hy + i, hx:hx + hw, :3] = [int(a + (b - a) * k) for a, b in zip(top, foot)]
        out[hy - 1, hx - 1:hx + hw + 1, :3] = (6, 4, 9)
        out[hy + hh, hx - 1:hx + hw + 1, :3] = (48, 40, 54)
    return out


def frame():
    """Lies over the fills: the rail and the corners of the wand slots, and their shadow."""
    w, h = WIDTH, HEIGHT
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
    height = frames.ring(w, h, 1, 3) + frames.ring(w, h, 2, 2)
    height[1, 1] = height[1, -2] = height[-2, 1] = height[-2, -2] = 0
    height = np.maximum(height, frames.corners(w, h, frames.CORNER))
    out = px.blank(w, h)
    out[(edge == 3) | (edge == 4)] = (13, 9, 15, 255)
    out[edge == 4] = (24, 18, 28, 255)
    px.paste(out, px.relief(height, "rarityCommon", 0.3, 0.08, 0.13), 0, 0)
    out = px.add_outline(out)
    studs = px.RAMPS["rarityCommon"][-2]
    for i in range(15, w // 2 - 6, 14):
        for at in (i, w - 1 - i):
            out[1, at, :3] = out[h - 2, at, :3] = studs
    return out


def sweep():
    """A slanted gleam that runs over the bars when a level is won. White, for tinting."""
    w, h = 64, HEIGHT - 8
    y, x = np.mgrid[0:h, 0:w]
    light = np.clip(1 - np.abs(x + y * 0.5 - w / 2 - h / 4) / 20, 0, 1)
    out = px.blank(w, h)
    out[..., :3] = 255
    out[..., 3] = np.uint8(np.floor(light * 6) / 6 * 200)
    return out


def sprites():
    out = {"player_back": back(), "player_frame": frame(), "player_sweep": sweep()}
    out.update({f"player_{n}": fill(n) for n in FILLS})
    return out
