"""Draws the bough of a pine, texel by texel: two different ones side by side, each growing from the middle of its lower edge.

    python Tools/Textures/boughs.py [--show view.png]

Writes out/T_pine_bough_D.png. One texel is about one pixel of the screen. The root is dark and the needles at the tips catch
the moon, in the greens of bark_leaves. Tools/Blender/growth.py bends the pictures over the boughs of kit.pine.
"""

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "out"
SIDE, WIDE = 256, 128
GREENS = ((7, 17, 24), (10, 29, 33), (16, 44, 43), (26, 66, 55), (46, 96, 68), (82, 136, 84), (132, 178, 108))
WOOD = ((20, 14, 18), (38, 27, 29))


def bough(rng):
    """Main twig, side twigs that sweep forward, and needles on all of them. Later strokes lie on top."""
    rgb, solid = np.zeros((SIDE, WIDE, 3), np.uint8), np.zeros((SIDE, WIDE), bool)

    def dot(x, y, colour):
        x, y = int(x), int(y)
        if 1 <= x < WIDE - 1 and 1 <= y < SIDE - 1:
            rgb[y, x], solid[y, x] = colour, True

    def stroke(x, y, a, length, low, high, width=1):
        for k in range(int(length) + 1):
            t = k / max(1, length)
            tone = GREENS[max(0, min(6, int(low + (high - low) * t)))]
            for w in range(width if t < 0.7 else 1):
                dot(x + math.sin(a) * k + w, y - math.cos(a) * k, tone)

    def twig(x, y, a, length, light):
        points, bend = [], -math.copysign(rng.uniform(0.1, 0.3), a)
        for k in range(int(length)):
            t = k / length
            points.append((x, y, a + bend * t, t))
            x, y = x + math.sin(a + bend * t), y - math.cos(a + bend * t)
        for x, y, turn, t in points[::2]:
            long = (10 if length > 30 else 8) * (0.55 + 0.45 * math.sin(math.pi * min(1, 0.2 + t * 0.8))) * rng.uniform(0.8, 1.2)
            for side in (-1, 1):
                # The side towards the tip of the bough is lit
                lit = light + 1.5 * t + (0.7 if side * a < 0 else -0.4) + rng.uniform(-0.4, 0.4)
                stroke(x, y, turn + side * rng.uniform(0.55, 0.85), long, lit - 1.3, lit + 0.9, 2)
        x, y, turn, _ = points[-1]
        for side in (-0.35, 0, 0.35):
            stroke(x, y, turn + side, 7, light + 1, light + 3, 1)
        for x, y, _, t in points[:int(length * 0.55)]:
            dot(x, y, WOOD[0])

    sway = [0.0]
    for _ in range(SIDE):
        sway.append(sway[-1] * 0.985 + rng.uniform(-0.22, 0.22))
    middle = lambda y: WIDE / 2 + sway[int(SIDE - 1 - y)] * 1.6
    rows = list(range(16, SIDE - 34, 13))
    for i, up in enumerate(rows):
        t = up / (SIDE - 34)
        reach = 62 * (0.42 + 0.58 * math.sin(math.pi * min(1.0, 0.24 + t * 0.62))) * (1 - 0.55 * max(0, t - 0.55) / 0.45)
        for side in (-1, 1):
            y = SIDE - 3 - up - rng.uniform(-4, 4)
            twig(middle(y), y, side * rng.uniform(0.72, 0.98) * (1 - 0.3 * t), reach * rng.uniform(0.82, 1.12), 1.3 + 1.9 * t)
    twig(middle(44), 44, 0.02, 32, 3.3)
    for up in range(0, SIDE - 46):
        y = SIDE - 2 - up
        for w in range(-2 if up < 70 else -1, 2 if up < 150 else 1):
            dot(middle(y) + w, y, WOOD[1 if w < 0 else 0])
        if up % 3 == 0 and up > 12:
            stroke(middle(y), y, rng.choice((-1, 1)) * rng.uniform(0.3, 0.6), 8, 1 + up / 90, 2.5 + up / 80, 1)
    return np.dstack([rgb, np.uint8(solid) * 255])


def main():
    sheet = np.hstack([bough(random.Random(5)), bough(random.Random(18))])
    # What is invisible gets the colour of the needles, so that no dark seam shows when the picture is made smaller
    empty = sheet[..., 3] == 0
    sheet[empty, :3] = GREENS[2]
    image = Image.fromarray(sheet)
    image.save(OUT / "T_pine_bough_D.png")
    print(f"pine_bough: {SIDE} px, {100 - empty.mean() * 100:.0f}% covered")
    if "--show" in sys.argv:
        view = Image.new("RGB", (SIDE, SIDE), (52, 60, 84))
        view.paste(image, (0, 0), image)
        view.resize((SIDE * 3, SIDE * 3), Image.NEAREST).save(sys.argv[sys.argv.index("--show") + 1])


if __name__ == "__main__":
    main()
