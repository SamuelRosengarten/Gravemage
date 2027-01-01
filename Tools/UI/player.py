"""The player's block in the top left corner: the level in a medallion that experience fills like a vial, and out of it the bars
of health and mana, each with a pointed end.

The fills are one colour per row, so they stay smooth and can be stretched to any length. SRPGHudOverlay::DrawPlayer puts them
between the back and the frame.
"""

import numpy as np

import pixel as px

WIDTH, HEIGHT = 242, 54
# x, y, width, height of the hollows in the frame. SRPGHudOverlay.cpp has the same numbers.
HEALTH, MANA, XP = (50, 8, 178, 16), (50, 30, 124, 10), (10, 10, 33, 33)
CENTRE, OUTER, INNER = 26, 24, 16

# Height, a line of light, then the colours from top to foot.
FILLS = {
    "health": (16, "ff9a80", "f0503e d42a2c bd1f26 a31821 86111c 5a0a14"),
    "health_low": (16, "ffd8b4", "ff8a62 f2483a dc2c2e be2026 9a1620 6e0e17"),
    "trail": (16, "ffe2a6", "f4b468 e89a56 da8447 c26c3a a0542c 6e3018"),
    "gain": (16, "f0ffc8", "b4e878 86cc58 66b048 4c923c 367432 204c26"),
    "mana": (10, "9ccbf6", "4a90e0 2e72ca 2660b2 1f5098 183f7c 112c5a"),
    "missing": (10, "ff9a80", "d64a4a b03840 983038 822832 6a1f2a 4a141e"),
    "xp": (33, "f6dcff", "b06ae6 8a48c4 64309c 442072 2c144e"),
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


def octagon(radius):
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    x, y = abs(x - CENTRE), abs(y - CENTRE)
    return (np.maximum(x, y) <= radius) & (x + y <= radius * 1.414)


def bar(cell, grow, tip):
    """A bar with a pointed end. It starts under the medallion."""
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    cx, cy, cw, ch = cell
    middle, half = cy + (ch - 1) / 2, (ch - 1) / 2 + grow
    end = cx + cw - 1 + grow
    return (x >= CENTRE) & (abs(y - middle) <= half) & (x <= end + (np.maximum(0, half - abs(y - middle)) if tip else 0))


def hollows():
    return [(cell, bar(cell, 0, False) & (np.mgrid[0:HEIGHT, 0:WIDTH][1] >= cell[0]) & ~octagon(OUTER)) for cell in (HEALTH, MANA)] + [(XP, octagon(INNER))]


def body():
    return octagon(OUTER) | bar(HEALTH, 3, True) | bar(MANA, 3, True)


def depth(mask, most):
    """How far inside the mask a pixel lies, up to most."""
    out, inside = np.zeros(mask.shape), mask
    for _ in range(most):
        out += inside
        wide = np.pad(inside, 1)
        inside = inside & wide[:-2, 1:-1] & wide[2:, 1:-1] & wide[1:-1, :-2] & wide[1:-1, 2:]
    return out


def back():
    """The hollows, dark versions of what fills them, so that an empty bar still says which one it is."""
    out = px.blank(WIDTH, HEIGHT)
    out[depth(body(), 2) > 1] = (17, 13, 22, 255)
    for ((_, hy, _, hh), mask), top, foot in zip(hollows(), ((28, 8, 13), (10, 13, 30), (20, 12, 32)), ((60, 18, 25), (24, 32, 62), (46, 28, 66))):
        k = np.clip((np.mgrid[0:HEIGHT, 0:WIDTH][0] - hy) / (hh - 1), 0, 1)[..., None]
        out[mask, :3] = (np.array(top) * (1 - k) + np.array(foot) * k)[mask]
    return out


def frame():
    """Lies over the fills. The same metal as the wand slots."""
    metal = body()
    for _, mask in hollows():
        metal &= ~mask
    disc = octagon(OUTER) & ~octagon(INNER)
    out = px.relief(np.where(disc, depth(disc, 4) + 1, depth(metal & ~octagon(OUTER), 3)), "rarityCommon", 0.3, 0.08, 0.13)
    out[~metal] = 0
    # A dark line where metal meets a hollow keeps the edges of the fills crisp.
    for _, mask in hollows():
        wide = np.pad(mask, 1)
        near = (wide[:-2, 1:-1] | wide[2:, 1:-1] | wide[1:-1, :-2] | wide[1:-1, 2:]) & metal
        out[near] = (13, 9, 15, 255)
    # A blood-red and a blue stone in the points.
    for (cx, cy, cw, ch), ramp in ((HEALTH, "blood"), (MANA, "mana")):
        x, y = cx + cw + 5, cy + ch // 2
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) <= 2:
                    out[y + dy, x + dx] = (*px.RAMPS[ramp][5 - (dx + dy + 2) // 2 if abs(dx) + abs(dy) < 2 else 1], 255)
    return px.add_outline(out)


def glow():
    """A soft edge around the whole block. White, for tinting."""
    big = np.pad(body(), 4)
    out = np.zeros((*big.shape, 4), np.uint8)
    ring = big
    for alpha in (150, 84, 36):
        wide = np.pad(ring, 1)
        grown = ring | wide[:-2, 1:-1] | wide[2:, 1:-1] | wide[1:-1, :-2] | wide[1:-1, 2:]
        out[grown & ~ring] = (255, 255, 255, alpha)
        ring = grown
    return out


def sweep():
    """A slanted gleam that runs over the health when a level is won. White, for tinting."""
    w, h = 40, HEALTH[3]
    y, x = np.mgrid[0:h, 0:w]
    light = np.clip(1 - np.abs(x + y * 0.5 - w / 2 - h / 4) / 14, 0, 1)
    out = px.blank(w, h)
    out[..., :3] = 255
    out[..., 3] = np.uint8(np.floor(light * 6) / 6 * 200)
    return out


def sprites():
    out = {"player_back": back(), "player_frame": frame(), "player_glow": glow(), "player_sweep": sweep()}
    out.update({f"player_{n}": fill(n) for n in FILLS})
    return out
