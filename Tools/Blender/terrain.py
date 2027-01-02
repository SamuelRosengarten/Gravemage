"""How high the land is. Plain Python with numpy, no bpy.

    python Tools/Blender/terrain.py [picture.png]      writes Content/Data/Terrain_BloodForest.bin, which Core/RPGTerrain.h reads

One number for each point of the world, in cm: height(x, y). The ground of a stage, everything that stands on it, its collision and
everything the game lays down use the same grid. What a stage composes stays as if the ground were flat: openwood.lift() raises it all at
the end. The land is a round one of terraces that climb up the screen, with a mountain in the middle. Four things make the height:

STEPS    edges of terraces, one line each across the whole land from left to right. Steep rock, with wide ramps where RAMPS are near.
         Up the screen of the line is up, so the rock looks at the camera and never hides anybody. Ways down the screen are gentle everywhere.
MOUNT    where the land sinks again up the screen, behind the castle: a long gentle slope, which the camera cannot see past if it is steep.
PADS     what was composed for a flat floor or lies around level water, and every ring of a boss, each with a level of its own.
BROOKS   they cut their bed into it, with soft banks that can be walked through. They only ever run down.
"""

import functools
import json
import struct
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "Content" / "Data"
ZONE = "BloodForest"
MAGIC = 0x52504748
CELL = 150
LOW, HIGH = (-7500, -7500), (43500, 60000)  # Of the world. Beyond it the last height goes on
STEEPEST = 0.62  # What can still be walked: rise over run

# Each step as [(x, y, how much it rises here)] from left to right, in metres and cm, x up the screen and y to the right. y only grows
STEPS = [
    # The wall behind the clearing, the edge over the low meadow, and the slope below the gallows
    [(24, -45, 430), (30, -12, 430), (19, 20, 430), (28, 38, 430), (50, 47, 430), (56, 62, 430), (53, 77, 430), (40, 83, 430), (36, 98, 430), (24, 124, 470), (15, 150, 600), (2, 172, 620),
     (-14, 188, 620), (-17, 225, 620), (-15, 276, 620), (8, 300, 620), (34, 318, 620), (47, 338, 620), (50, 380, 620), (48, 430, 620), (56, 480, 620), (52, 600, 620)],
    # Over the gorge, below the old road, through the gallows hill and behind the outer wall
    [(76, -45, 520), (72, 0, 520), (68, 34, 520), (76, 62, 520), (86, 80, 520), (92, 112, 450), (106, 126, 450), (109, 170, 450), (111, 250, 450), (121, 290, 450), (112, 336, 450), (115, 372, 450), (126, 404, 450),
     (134, 430, 450), (138, 500, 450), (146, 540, 450), (140, 600, 450)],
    # Across the moor and along the foot of the mountain
    [(186, -60, 480), (176, 0, 480), (192, 40, 480), (180, 82, 480), (186, 118, 480), (200, 150, 480), (187, 190, 480), (190, 260, 480), (186, 330, 480), (190, 400, 480), (204, 440, 480), (196, 490, 480), (206, 560, 480), (204, 600, 480)],
    # The second terrace of the mountain, which runs out into the ridge and the heath
    [(296, -60, 450), (290, 20, 450), (298, 60, 450), (288, 104, 450), (262, 136, 450), (224, 164, 450), (208, 200, 450), (211, 262, 450), (207, 330, 450), (214, 390, 450), (224, 416, 450), (238, 436, 450), (256, 450, 450), (279, 468, 450), (272, 520, 450), (280, 600, 450)],
    # The castle rock
    [(236, 130, 0), (236, 146, 0), (232, 170, 500), (228, 225, 500), (232, 262, 500), (230, 330, 500), (240, 384, 500), (246, 412, 500), (254, 440, 0), (262, 470, 0)],
]
# Behind the castle the rock of the last step sinks again: its middle line, and half the width of the slope
MOUNT = ([(296, 100), (300, 165), (306, 250), (340, 290), (372, 312), (374, 404), (330, 440), (300, 470)], 19)
# (x, y, radius): here the step is a slope
RAMPS = [(27, -19, 10), (20, 12, 9), (38, 88, 15), (30, 126, 12), (68, 42, 11), (88, 94, 12), (85, 80, 8),
         # From the low meadow up to the drowned fields, the island of the Red Ford and the gallows
         (16, 150, 11), (-15, 205, 11), (48, 350, 12),
         # To the crossroads, over the silk bridge, up the gallows hill, and out of the Gallows Gate
         (114, 150, 12), (120, 288, 14), (114, 360, 15), (144, 524, 12),
         # Over the moor, and from the old road to the foot of the mountain and the heath
         (186, 58, 13), (184, 106, 12), (187, 204, 13), (188, 292, 13), (188, 372, 12), (202, 458, 13), (200, 520, 12),
         # To the ridge, to the castle gate, and up the heath
         (296, 76, 13), (209, 232, 12), (207, 306, 13), (224, 412, 12), (268, 460, 12), (275, 512, 12),
         (230, 294, 11), (236, 156, 11)]
# (x0, y0, x1, y1, level): floors that stay flat. In metres
PADS = [(-7, -6, 8, 27, 0), (10, 38, 21, 51, 110), (21.5, 61, 33.5, 78, 260), (43.5, 83.5, 61.5, 101.5, 620), (51, 106, 60, 118, 620),
        # The drowned fields and their river, the crossroads, the arms of the Red Ford
        (28.5, 116, 64, 176, 620), (60, 108, 107, 164, 620), (121, 137, 136, 178, 1070), (0, 176, 76, 262, 620), (0, 258, 112, 281, 620), (34, 280, 112, 322, 620), (60, 318, 102, 346, 620),
        # The old road, the gallows hill, the Gallows Gate with its wall
        (120, 176, 152, 272, 1070), (128, 272, 152, 300, 1070), (120, 300, 152, 346, 1070), (80, 342, 107, 402, 620), (122, 342, 142, 384, 1070), (140, 353, 167, 406, 1070),
        (84, 400, 124, 540, 620), (108, 510, 137, 538, 620),
        # The castle on its rock, and the Red Courtyard
        (238, 172, 272, 262, 2500), (243, 258, 314, 342, 2500), (237, 288, 246, 300, 2500), (290, 298, 362, 408, 2500), (355, 100, 392, 152, 2000)]
# Clearings of the wild places that were made for these heights: each is flat at the height that it has. (x0, y0, x1, y1)
CLEARINGS = [
    # The high moor, the ridge with the way behind the castle, the windy heath, the foot of the mountain, the low meadow
    (98, 64, 114, 86), (126, 30, 150, 56), (138, 90, 164, 114), (204, 26, 230, 50), (206, 88, 232, 112), (264, 70, 280, 90),
    (308, 62, 332, 90), (360, 84, 378, 105), (314, 118, 338, 146), (332, 176, 354, 204), (384, 226, 410, 254), (391, 298, 414, 328), (388, 368, 412, 394),
    (164, 446, 186, 470), (212, 452, 236, 478), (210, 504, 236, 528), (292, 486, 318, 514), (300, 444, 326, 468), (352, 444, 378, 472), (150, 515, 166, 531),
    (214, 152, 224, 172), (193, 210, 206, 236), (198, 280, 209, 304), (192, 350, 205, 378), (213, 286, 225, 302), (217, 332, 227, 352), (225, 386, 236, 406),
    (-26, 94, -6, 114), (-46, 138, -22, 166), (-50, 190, -28, 212), (-48, 238, -26, 253), (-48, 282, -26, 306), (-4, 322, 20, 350), (10, 388, 34, 416)]
SLOPING = [(213, 286, 225, 302)]  # Of these, the ones between two steps, which need their whole width for the climb
# Lakes: (x, y, half sizes). Level as well, and no brook digs into them
LAKES = [(250, 62, 12, 20), (258, 494, 13, 19)]
# (points downstream, half width, depth). The creek falls from the ridge through the tarn of the moor into the gorge, where the red river begins
BROOKS = [([(346, 48), (334, 52), (322, 50), (304, 50), (290, 44), (268, 48), (252, 62), (230, 74), (208, 78), (184, 72), (166, 78), (148, 74), (126, 84), (110, 94), (96, 94)], 1.5, 140),
          ([(98, 0), (86, 7), (78, 5), (66, 11), (55, 11), (47, 17), (37, 19), (29, 25), (21, 25), (15, 31), (8, 31.5), (2, 37), (-9, 37), (-18, 42), (-40, 43)], 1.1, 135)]
WATER = 34  # Above the bed


def smooth(a, b, t):
    t = np.clip((t - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _line(x, y, points):
    """Distance to a line, and whether it lies to the left of it."""
    best, side = np.full(np.shape(x), 1e9), np.zeros(np.shape(x))
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        far = np.hypot(x - ax - dx * t, y - ay - dy * t)
        sign = np.sign((x - ax) * dy - (y - ay) * dx)
        side = np.where(far < best, sign, side)
        best = np.minimum(best, far)
    return best, side


def _wave(x, y):
    return 1.6 * np.sin(x / 9.1 + 1.2 * np.sin(y / 12.7)) + 1.3 * np.sin(y / 7.3 + 0.9 * np.sin(x / 8.1)) + 0.4 * np.sin(x / 2.9 + y / 3.7)


def _far(x, y, pad):
    return np.hypot(np.maximum(np.maximum(pad[0] - x, x - pad[2]), 0), np.maximum(np.maximum(pad[1] - y, y - pad[3]), 0))


@functools.lru_cache(maxsize=1)
def _landmarks():
    """What the player walks up to stands level: a small pad for each fire, chest and shrine of the world, in metres."""
    rows = json.loads((DATA / f"World_{ZONE}.json").read_text(encoding="utf-8"))
    points = [[(row["At"][k] + e["At"][k]) / 100 for k in (0, 1)] for row in rows for key in ("Watchfires", "Chests", "Shrines") for e in row.get(key, [])]
    return [(x - 1.8, y - 1.8, x + 1.8, y + 1.8) for x, y in points]


def _dry(x, y, own=True):
    """The land before the brooks, in cm, for arrays of metres."""
    h = 34 * np.sin(x / 17 + 1.1 * np.sin(y / 23)) + 30 * np.sin(y / 19 + 1.3 * np.sin(x / 21))  # Ground is never quite even
    for points in STEPS:
        far, side = _line(x, y, [p[:2] for p in points])
        rise = np.interp(y, [p[1] for p in points], [p[2] for p in points])
        ramp = np.zeros(np.shape(x))
        for rx, ry, r in RAMPS:
            ramp = np.maximum(ramp, 1 - smooth(r, r * 1.8, np.hypot(x - rx, y - ry)))
        half = 1.4 + (np.maximum(rise, 190) / 100 / 0.36 * 0.75 - 1.4) * ramp
        h = h + rise * smooth(-half, half, far * side + _wave(x, y) * (1 - 0.7 * ramp))
    points, half = MOUNT
    far, side = _line(x, y, points)
    last = STEPS[-1]
    h = h - np.interp(y, [p[1] for p in last], [p[2] for p in last]) * smooth(-half, half, far * side + _wave(x, y))
    # The levels of what is flat reach as far into the land as a gentle slope needs.
    total, level = np.zeros(np.shape(x)), np.zeros(np.shape(x))
    for pad in PADS + (_own_levels() if own else []):
        reach = np.clip(np.abs(h - pad[4]) / 100 / 0.285, 7, 21)
        w = (1 - smooth(0.6, reach, _far(x, y, pad))) ** 1.5
        w = np.where(w > 0.999, 1e4, w)
        total, level = total + w, level + w * pad[4]
    near = np.minimum(total, 1.0)
    h = h * (1 - near) + np.where(total > 0, level / np.maximum(total, 1e-9), 0) * near
    return h


@functools.lru_cache(maxsize=1)
def _own_levels():
    """The pads that lie as high as the land has them."""
    result = []
    # A lake that a brook runs into lies lower than the land around it, or the brook could not have a bed above it
    fed = [any(_line(np.float64(a), np.float64(b), points)[0] < min(c, d) for points, _, _ in BROOKS) for a, b, c, d in LAKES]
    lakes = [((a - c, b - d, a + c, b + d), 130 * below) for (a, b, c, d), below in zip(LAKES, fed)]
    for c, below in [(c, 0) for c in CLEARINGS if c not in SLOPING] + lakes + [(c, 0) for c in _landmarks()]:
        x, y = np.meshgrid(np.linspace(c[0], c[2], 5), np.linspace(c[1], c[3], 5), indexing="ij")
        result.append((*c, float(np.mean(_dry(x, y, False))) - below))
    return result


@functools.lru_cache(maxsize=None)
def _beds(index):
    """A brook as points every half metre, and how high its bed is at each of them: it only ever falls."""
    points, _, depth = BROOKS[index]
    way = [((a + (c - a) * k / n), (b + (d - b) * k / n)) for (a, b), (c, d) in zip(points, points[1:]) for n in [max(1, round(np.hypot(c - a, d - b) * 2))] for k in range(n)] + [points[-1]]
    x, y = np.array(way).T
    land = _dry(x, y)
    bed = np.minimum.accumulate(land) - depth
    for a, b, c, d in LAKES:
        wet = np.nonzero(np.hypot((x - a) / c, (y - b) / d) < 1)[0]
        if len(wet):
            bed[:wet[-1] + 1] = np.maximum(bed[:wet[-1] + 1], land[wet[0]] - 60)
            bed[wet[-1] + 1:] = np.minimum(bed[wet[-1] + 1:], land[wet[0]] - 90)
    return x, y, np.minimum.accumulate(bed)


def draw(x, y):
    """In cm, for arrays of metres."""
    h = _dry(x, y)
    for index, (points, half, _) in enumerate(BROOKS):
        far, _ = _line(x, y, points)
        px, py, bed = _beds(index)
        here = np.nonzero(far < 16)
        if not len(here[0]):
            continue
        deep = np.zeros(np.shape(x))
        near = np.argmin(np.hypot(x[here][:, None] - px, y[here][:, None] - py), axis=1)
        deep[here] = np.maximum(h[here] - bed[near], 0)
        for a, b, c, d in LAKES:
            deep = deep * smooth(0.95, 1.5, np.hypot((x - a) / c, (y - b) / d))
        h = h - deep * (1 - smooth(half * 0.5, half + np.maximum(deep, 90) / 100 / 0.3, np.maximum(far + 0.3 * _wave(x * 1.7, y * 1.7), 0)))
    return h


def under_castle(x, y):
    """How deep inside the rock of the castle, in cm of the world, negative outside of it. Nobody walks there but on the ways of the castle."""
    a, b, (north, half) = x / 100, y / 100, MOUNT
    south = [p[:2] for p in STEPS[-1]]
    at = lambda line: float(np.interp(b, [p[1] for p in line], [p[0] for p in line]))
    return 100 * min(a - at(south), at(north) + half * 0.8 - a, b - 165, 424 - b)


def bed(index, x, y):
    """How high the bed of a brook is beside a point of the world, in cm. It goes on into a lake, where the ground stays level."""
    px, py, deep = _beds(index)
    return float(deep[np.argmin(np.hypot(px - x / 100, py - y / 100))])


def brook(x, y):
    """Distance to the edge of the nearest brook, negative in it. World, in cm."""
    return min(float(_line(np.float64(x / 100), np.float64(y / 100), points)[0]) * 100 - half * 100 for points, half, _ in BROOKS)


@functools.lru_cache(maxsize=1)
def grid():
    xs, ys = np.arange(LOW[0], HIGH[0] + 1, CELL), np.arange(LOW[1], HIGH[1] + 1, CELL)
    x, y = np.meshgrid(xs / 100, ys / 100, indexing="ij")
    return np.round(draw(x, y)).astype(np.int16)


def height(x, y):
    """At a point of the world in cm, as the game reads it between four corners."""
    g = grid()
    u = min(max((x - LOW[0]) / CELL, 0), g.shape[0] - 1.001)
    v = min(max((y - LOW[1]) / CELL, 0), g.shape[1] - 1.001)
    i, j = int(u), int(v)
    u, v = u - i, v - j
    a, b, c, d = float(g[i, j]), float(g[i + 1, j]), float(g[i, j + 1]), float(g[i + 1, j + 1])
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


@functools.lru_cache(maxsize=1)
def _steepness():
    g = grid().astype(float)
    return np.hypot(*np.gradient(g, CELL))


def steep(x, y):
    """Rise over run at a point of the world."""
    s = _steepness()
    return float(s[min(max(round((x - LOW[0]) / CELL), 0), s.shape[0] - 1), min(max(round((y - LOW[1]) / CELL), 0), s.shape[1] - 1)])


@functools.lru_cache(maxsize=1)
def _rock():
    """For each corner of the grid how far it is to rock, and in rock, negative, how far out of it."""
    wall = _steepness() > STEEPEST
    result = np.zeros(wall.shape)
    for inside, sign in ((wall, 1.0), (~wall, -1.0)):
        far = np.where(inside, 0.0, 1e6)
        for _ in range(16):
            for axis in (0, 1):
                for way in (1, -1):
                    far = np.minimum(far, np.roll(far, way, axis) + CELL)
            for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                far = np.minimum(far, np.roll(far, (a, b), (0, 1)) + CELL * 1.414)
        result += sign * np.maximum(far - CELL * 0.5, 0)
    return result


def rock(x, y):
    """Distance to what is too steep to be walked, negative in it. World, in cm."""
    g = _rock()
    u, v = min(max((x - LOW[0]) / CELL, 0), g.shape[0] - 1.001), min(max((y - LOW[1]) / CELL, 0), g.shape[1] - 1.001)
    i, j = int(u), int(v)
    u, v = u - i, v - j
    return float((g[i, j] * (1 - u) + g[i + 1, j] * u) * (1 - v) + (g[i, j + 1] * (1 - u) + g[i + 1, j + 1] * u) * v)


def main():
    g = grid()
    path = DATA / f"Terrain_{ZONE}.bin"
    path.write_bytes(struct.pack("<iiifff", MAGIC, *g.shape, CELL, *LOW) + g.astype("<i2").tobytes())
    print(f"{path.name}: {g.shape[0]} x {g.shape[1]}, {g.min()} to {g.max()} cm, {path.stat().st_size // 1024} KB")
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw
        a, b = np.gradient(g.astype(float), CELL)
        rgb = (np.array([52, 74, 50]) + (np.array([200, 186, 160]) - np.array([52, 74, 50])) * np.clip((g + 150) / 2700, 0, 1)[..., None]) * np.clip(1 + 1.1 * (a - 0.5 * b), 0.4, 1.6)[..., None]
        rgb[np.hypot(a, b) > STEEPEST] = (150, 62, 40)
        rgb[a < -0.6] = (255, 0, 255)  # Steep and turned away from the camera: this may not be
        picture = Image.fromarray(np.uint8(np.clip(rgb, 0, 255))[::-1]).resize((g.shape[1] * 4, g.shape[0] * 4), Image.BICUBIC)
        draw = ImageDraw.Draw(picture)
        for k in range(-40, 600, 20):
            draw.text(((k * 100 - LOW[1]) / CELL * 4, 2), str(k), fill="white")
            draw.text((2, (HIGH[0] - k * 100) / CELL * 4), str(k), fill="white")
        picture.save(sys.argv[1])


if __name__ == "__main__":
    main()
