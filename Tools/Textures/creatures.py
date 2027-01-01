"""Draws the sheet of small living and falling things for the sprite field of the game: out/FX_Nature.png, 4 x 4 frames.

    python Tools/Textures/creatures.py [--show view.png]

Row 1: a leaf that tumbles. Row 2: a moth that flaps. Row 3: a crow in flight. Row 4: a crow that sits, a crow that pecks,
a falling drop, the splash of a drop. Same format as the sheets of Tools/FX: red is the place on the colour ramp from dark to
hot, green picks the second ramp, alpha is hard. Tools/Unreal/import_stage.py makes T_FX_Nature of it.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "out"
N = 32


def frame(draw):
    """heat, mix and alpha from a drawing in three grey images."""
    heat, mask = Image.new("L", (N, N), 0), Image.new("L", (N, N), 0)
    h, m = ImageDraw.Draw(heat), ImageDraw.Draw(mask)

    def polygon(points, value):
        h.polygon(points, fill=int(value * 255))
        m.polygon(points, fill=255)

    def line(a, b, value, width=1):
        h.line([a, b], fill=int(value * 255), width=width)
        m.line([a, b], fill=255, width=width)

    draw(polygon, line)
    r, a = np.asarray(heat), np.asarray(mask).copy()
    a[0] = a[-1] = a[:, 0] = a[:, -1] = 0
    return np.dstack([r, np.zeros_like(r), r, a])


def leaf(turn):
    """Seen from four sides while it turns over."""
    wide, light = ((1.0, 0.62), (0.55, 0.85), (0.16, 0.5), (0.62, 0.36))[turn]

    def draw(polygon, line):
        c, s = math.cos(0.5), math.sin(0.5)
        at = lambda u, v: (15.5 + u * 11 * c - v * 7 * wide * s, 15.5 + u * 11 * s + v * 7 * wide * c)
        polygon([at(-0.9, 0), at(-0.3, -0.9), at(0.35, -0.7), at(1.0, 0)], light)
        polygon([at(-0.9, 0), at(-0.3, 0.9), at(0.35, 0.7), at(1.0, 0)], light * 0.62)
        line(at(-1.25, 0), at(0.8, 0), light * 0.4)
    return frame(draw)


def moth(beat):
    up = (1.0, 0.45, -0.25, 0.4)[beat]

    def draw(polygon, line):
        for side in (-1, 1):
            tip = (15.5 + side * (11 - 4 * abs(up)), 15 - 10 * up)
            polygon([(15.5, 12), tip, (15.5 + side * 9, 17 - 3 * up), (15.5, 17)], 0.78 if side < 0 else 0.62)
            polygon([(15.5, 16), (15.5 + side * 7, 18 - 2 * up), (15.5 + side * 5, 22), (15.5, 19)], 0.5)
        line((15, 11), (15, 21), 0.28, 2)
        line((15, 11), (12, 8), 0.4)
        line((16, 11), (19, 8), 0.4)
    return frame(draw)


def crow(beat):
    """Flies to the right."""
    up = (1.0, 0.35, -0.7, -0.15)[beat]

    def draw(polygon, line):
        far, near = (11, 15 - 11 * up), (7, 16 - 13 * up)
        polygon([(18, 15), (15, 12 - 5 * up), far, (12, 16)], 0.16)
        polygon([(4, 18), (9, 15), (19, 13), (23, 15), (19, 18), (10, 19)], 0.26)
        polygon([(1, 17), (8, 16), (8, 19), (2, 21)], 0.18)
        polygon([(21, 12), (25, 12), (27, 14), (24, 16), (20, 16)], 0.3)
        line((26, 14), (30, 15), 0.5)
        polygon([(19, 15), (15, 13 - 6 * up), near, (5, 18 - 11 * up), (11, 17)], 0.36)
        line((19, 15), near, 0.52)
        line((24, 13), (24, 13), 1.0)
    return frame(draw)


def sitting(pecks):
    def draw(polygon, line):
        line((14, 24), (13, 29), 0.4)
        line((17, 24), (18, 29), 0.4)
        polygon([(3, 26), (10, 17), (19, 14), (22, 18), (19, 24), (11, 26)], 0.26)
        polygon([(3, 27), (9, 18), (17, 17), (15, 23)], 0.38)
        line((9, 18), (17, 17), 0.5)
        if pecks:
            polygon([(19, 15), (24, 18), (26, 22), (23, 24), (19, 20)], 0.32)
            line((25, 24), (26, 28), 0.5)
            line((24, 21), (24, 21), 1.0)
        else:
            polygon([(18, 16), (19, 9), (23, 7), (26, 10), (23, 16)], 0.32)
            line((26, 10), (30, 11), 0.5)
            line((23, 9), (23, 9), 1.0)
    return frame(draw)


def drop():
    return frame(lambda polygon, line: (line((15, 6), (15, 24), 0.5, 2), line((15, 20), (15, 25), 0.95, 2)))


def splash():
    def draw(polygon, line):
        for a, b in (((15, 27), (15, 13)), ((13, 27), (8, 17)), ((18, 27), (23, 17)), ((12, 28), (4, 23)), ((19, 28), (27, 23))):
            line(a, b, 0.66)
            line(b, b, 1.0)
        polygon([(9, 29), (15, 26), (22, 29)], 0.55)
    return frame(draw)


def main():
    frames = [leaf(i) for i in range(4)] + [moth(i) for i in range(4)] + [crow(i) for i in range(4)] + [sitting(False), sitting(True), drop(), splash()]
    sheet = np.vstack([np.hstack(frames[i * 4:i * 4 + 4]) for i in range(4)])
    Image.fromarray(sheet, "RGBA").save(OUT / "FX_Nature.png")
    print(f"FX_Nature: {sheet.shape[1]} x {sheet.shape[0]}, {len(frames)} frames")
    if "--show" in sys.argv:
        grey = np.where(sheet[..., 3:] > 0, sheet[..., :1] * 0.8 + 50, 24).astype(np.uint8)
        Image.fromarray(np.repeat(grey, 3, 2)).resize((768, 768), Image.NEAREST).save(sys.argv[sys.argv.index("--show") + 1])


if __name__ == "__main__":
    main()
