"""What lies on the wall of the forge: the pieces of monsters, the hearts, the kinds of grips and the ten reactions of docs/FORGE.md.

Drawn like trophies.py, each around (x, y) in a cell of CELL and not wider than 48. hud_forge.py renders them as pictures for the interface,
and Tools/Blender/spoils.py makes the models SM_Piece_<Id> and SM_Heart_<Id> out of the same drawings. Each has to be known by its outline alone.
"""

import math
import random
import types

import numpy as np

import trophies
from brood import put
from rpg_mesh import ball, gem
from sculpted import Sculpted

CELL = 60
BRASS, IRON, STEEL = dict(colors="BRASSES", rust=0.12), dict(colors="IRONS", rust=0.5), dict(colors="STEELS", rust=0.2)
RUSTY = dict(colors="IRONS", rust=1.3)


def P(x, y, d=0.0):
    """A place in the picture: right, down and towards the eye."""
    return (d, x, -y)


def sheet_of(outline, low, high):
    """Cut from a sheet, its outline in the picture."""
    n = len(outline)
    verts = [P(x, y, low) for x, y in outline] + [P(x, y, high) for x, y in outline]
    return verts, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


class Drawing(Sculpted):
    """A Sculpted that thinks in places of the picture. Every plate is a skin of its own, so that its edges melt like those of old iron."""

    def __init__(self, name):
        super().__init__(name)
        self.count = 0

    def plate(self, outline, low, high, paint="metal", **look):
        self.count += 1
        self.add(sheet_of(outline, low, high), paint, fuse=look.pop("fuse", f"plate{self.count}"), sub=0, **look)

    def rod(self, points, radii, paint="metal", count=None, sides=10, sub=1, **look):
        return put(self, [P(*p) for p in points], radii if isinstance(radii, (list, tuple)) else [radii] * 2, paint, None, count=count or max(6, len(points) * 4), sides=sides, sub=sub, **look)

    def hoop(self, x, y, r, thick, d=0.0, start=0, end=360, paint="metal", flat=1.0, **look):
        steps = max(10, int(abs(end - start) / 9))
        points = [(x + r * math.cos(a), y + r * math.sin(a), d) for a in (math.radians(start + (end - start) * i / steps) for i in range(steps + 1))]
        return self.rod(points, [thick] * 3, paint, count=steps * 2, flat=flat, sub=0, **look)

    def bone(self, a, b, radius, bend=0.0, **look):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + bend, (a[2] + b[2]) / 2)
        way = [(1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(mid) + t * t * np.array(b) for t in (0, 0.07, 0.18, 0.5, 0.82, 0.93, 1)]
        self.rod([tuple(p) for p in way], [radius * k for k in (1.35, 1.8, 1.05, 0.86, 1.05, 1.75, 1.3)], "bone", count=18, sides=10, **look)

    def studs(self, places, size, **look):
        for x, y, d in places:
            self.add(ball(size, size, size, 9, 7), "metal", P(x, y, d), sub=1, **look)

    def spike(self, x, y, angle, long, thick, d=0.0, paint="metal", **look):
        """angle in degrees: 0 points right, 90 down."""
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        self.rod([(x - c * 2, y - s * 2, d), (x + c * long * 0.5, y + s * long * 0.5, d + 0.4), (x + c * long, y + s * long, d)], [thick, thick * 0.68, 0.12], paint, count=8, **look)

    def chain(self, points, size, thick, **look):
        """Links that lie flat and stand on edge in turn."""
        path = np.array(points, float)
        span = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        count = max(2, int(span[-1] / (size * 1.25)))
        for i in range(count):
            at = [np.array([np.interp(t * span[-1], span, path[:, k]) for k in range(3)]) for t in ((i + 0.5) / count - 0.01, (i + 0.5) / count + 0.01)]
            way, mid = (at[1] - at[0]) / np.linalg.norm(at[1] - at[0]), (at[0] + at[1]) / 2
            side = np.array([-way[1], way[0], 0.0]) if i % 2 == 0 else np.array([0.0, 0.0, 1.0])
            loop = [tuple(mid + way * math.cos(a) * size + side * math.sin(a) * size * 0.58) for a in (math.tau * k / 12 for k in range(13))]
            self.rod(loop, [thick] * 3, count=26, sides=7, sub=0, **look)


# --- what many of them have -----------------------------------------------------------------------------------------

def lump(m, x, y, d, size, paint="flesh", fuse=None, **look):
    """size: one radius, or right, down and towards the eye."""
    a, b, c = size if isinstance(size, tuple) else (size,) * 3
    m.add(ball(c, a, b, 14, 10), paint, P(x, y, d), sub=1, fuse=fuse, **look)


def nail(m, a, b, thick=1.5, head=3.0):
    """Hammered in from a to b, with its head at a."""
    m.rod([a, b], [thick, thick * 0.6], count=5, sides=7, **RUSTY)
    way = np.array(b, float) - np.array(a, float)
    way /= np.linalg.norm(way)
    a = np.array(a, float)
    m.rod([tuple(a - way * 1.1), tuple(a - way * 0.5), tuple(a + way * 0.9)], [head * 0.7, head, head * 0.8], count=5, sides=8, sub=0, **RUSTY)


def drip(m, x, y, d, long, radius=1.5, paint="gore", **look):
    m.rod([(x, y, d), (x + 0.3, y + long * 0.55, d + 0.5), (x, y + long * 0.85, d + 0.5), (x, y + long, d + 0.2)], [radius, radius * 0.6, radius * 1.05, radius * 0.3], paint, count=9, sides=7, **look)


def shred(m, points, radius, paint="raw", **look):
    m.rod(points, [radius, radius * 0.7, radius * 0.15], paint, count=len(points) * 4, sides=7, **look)


def bolt(m, points, radius=1.0, color=(0.62, 0.86, 1.0), glow=0.6):
    """Lightning: straight pieces with corners."""
    for i, (a, b) in enumerate(zip(points, points[1:])):
        t = 1 - i / len(points)
        m.rod([a, b], [radius * (0.35 + 0.65 * t), radius * (0.35 + 0.65 * (t - 1 / len(points)))], "eye", count=4, sides=6, sub=0, color=color, glow=glow)


def shard(m, a, b, radius, **look):
    a, b = np.array(a, float), np.array(b, float)
    m.rod([tuple(a), tuple(a + (b - a) * 0.45), tuple(b)], [radius, radius * 0.9, 0.1], "ice", count=7, sides=6, sub=0, **{"glow": 0.14, **look})


def flame(m, x, y, d, size, colors="HOTS", lean=0.0):
    m.rod([(x, y, d), (x - lean * 2, y - 0.25 * size, d), (x + lean * 3, y - 0.62 * size, d + 0.5), (x + lean * 8, y - size, d)], [0.14 * size, 0.27 * size, 0.15 * size, 0.1], "lit", count=14, sides=12, colors=colors, glow=0.9, light=lambda q: 0.15)


# --- pieces ---------------------------------------------------------------------------------------------------------

def fang(m, x, y, tools):
    """It came out with the root, and with some of the wolf."""
    m.rod([(x - 11, y + 15, 1), (x - 11, y + 5, 4), (x - 5, y - 7, 6), (x + 5, y - 17, 5), (x + 16, y - 22, 3)], [6.0, 8.2, 6.9, 4.0, 0.2], "bone", count=26, sides=14, wet=lambda q: np.clip((q[:, 2] + y - 12) / 5, 0, 1))
    m.rod([(x + 4, y + 15, 2), (x + 9, y + 8, 4), (x + 15, y + 2, 4), (x + 21, y - 1, 3)], [4.2, 4.0, 2.4, 0.2], "bone", count=14, sides=10)
    for dx, dy, d, r in ((-14, 15, 3, 7), (-5, 17, 6, 7.5), (4, 18, 4, 6.5), (11, 16, 2, 4.5), (-10, 10, 8.6, 3.2), (-16, 9, 2, 3.6)):
        lump(m, x + dx, y + dy, d, (r, r * 0.8, r * 0.9), "flesh", "gum")
    for points in ([(-16, 18, 2), (-20, 21, 3), (-21, 25, 2)], [(-2, 20, 4), (0, 23, 5), (-2, 26, 4)], [(8, 18, 3), (14, 21, 3), (17, 19, 2)]):
        shred(m, [(x + a, y + b, d) for a, b, d in points], 2.2)
    drip(m, x + 9.5, y - 15, 6, 11, 1.4)
    drip(m, x + 14, y + 5, 5, 8, 1.1)
    nail(m, (x - 6, y + 14, 16), (x - 7, y + 15, 4), 1.4, 2.8)


def jelly(m, x, y, tools):
    """It is still digesting."""
    slime = dict(fuse="jelly", colors="SAPS", glow=0.30)
    for dx, dy, d, r in ((0, 5, 2, 15), (-9, 9, 2, 10), (10, 9, 2, 10), (-4, -5, 3, 11), (6, -3, 3, 9), (-2, -14, 2, 6)):
        lump(m, x + dx, y + dy, d, (r, r * 0.86, r * 0.75), "lit", **slime)
    for dx, low, r in ((-15, 23, 2.6), (-7, 25, 3.0), (4, 23, 2.4), (14, 25, 2.9)):
        m.rod([(x + dx * 0.9, y + 12, 3), (x + dx, y + low - 5, 3), (x + dx, y + low, 3)], [5, r * 0.75, r], "lit", count=9, sides=10, **slime)
    for dx, dy, d, r in ((-12, -8, 7, 2.6), (13, -2, 6, 2.1), (2, -21, 3, 2.3), (9, -14, 4, 1.6)):
        lump(m, x + dx, y + dy, d, r, "lit", colors="SAPS", glow=0.5)
    # Whoever was in it last
    lump(m, x - 4, y + 2, 11, (5.6, 5.6, 4.4), "eye", color=(0.95, 0.94, 0.74), glow=0.05)
    lump(m, x - 3.2, y + 2.6, 14.3, (2.6, 2.6, 1.5), "eye", color=(0.50, 0.10, 0.06), glow=0.0)
    lump(m, x - 3.0, y + 2.8, 15.4, (1.2, 1.3, 0.7), "gore", tint=(0.1, 0.05, 0.05))
    m.bone((x + 6, y + 6, 9), (x + 20, y - 15, 7), 1.9)
    for k in range(3):
        m.bone((x + 3 + 3.4 * k, y + 10 + k, 11.6 - k * 0.8), (x + 6 + 3.6 * k, y + 16 + k, 10 - k), 0.95)


def cap(m, x, y, tools):
    """Mind the cloud."""
    teal = dict(colors="GASLIGHTS", glow=0.42)
    m.rod([(x + 2, y + 23, 0), (x, y + 14, 1), (x + 1, y + 2, 1)], [6.2, 4.2, 5.0], "silk", count=12, sides=12, tint=(0.86, 1.0, 0.98))
    m.rod([(x - 1, y - 21, 1), (x - 1, y - 19, 1), (x, y - 12, 1), (x, y - 4, 1), (x, y + 2, 1), (x, y + 3.5, 1)], [3, 10, 18.5, 22.4, 21.5, 14], "lit", count=18, sides=26, light=lambda q: 0.10, **teal)
    for dx, dy, r in ((-9, -12, 3.0), (3, -15, 2.5), (11, -8, 3.3), (-15, -3, 2.3), (-2, -5, 3.9), (18, -2, 1.9), (6, 0, 1.9), (-9, 0, 1.6)):
        d = 1 + math.sqrt(max(0.0, np.interp(dy, [-20, -12, -4, 2], [5, 18.5, 22.4, 21.5]) ** 2 - dx * dx))
        lump(m, x + dx, y + dy, d * 0.97, (r, r, r * 0.5), "silk", tint=(1.0, 1.05, 1.0))
    for i in range(13):  # gills
        a = math.pi * (i + 0.5) / 13
        m.rod([(x + 5 * math.cos(a), y + 5, 1 + 5 * math.sin(a)), (x + 19 * math.cos(a), y + 4.4, 1 + 19 * math.sin(a))], [0.8, 1.1], "lit", count=5, sides=6, sub=0, colors="GASLIGHTS", glow=0.6)
    m.rod([(x + 12, y + 23, 3), (x + 13, y + 17, 5)], [1.9, 2.0], "silk", count=6, sides=8)
    m.rod([(x + 13, y + 10.5, 5), (x + 13, y + 12.5, 5), (x + 13, y + 16, 5), (x + 13, y + 18, 5)], [1.5, 4.6, 6.8, 4.5], "lit", count=9, sides=14, **teal)
    for points in ([(-3, 21, 2), (-10, 24, 3), (-16, 22, 2)], [(0, 23, 4), (-3, 26, 4), (-7, 27, 3)], [(5, 23, 2), (10, 26, 3), (18, 25, 1)]):
        shred(m, [(x + a, y + b, d) for a, b, d in points], 1.9, "bowel")


def nailed_jaw(m, x, y, tools):
    """He swore. Somebody made sure that he would keep it to himself."""
    arch = [(-18, -17, -3), (-18.5, -5, 0), (-15, 7, 4), (-8, 15, 8), (0, 17.5, 10), (8, 15, 8), (15, 7, 4), (18.5, -5, 0), (18, -17, -3)]
    m.rod([(x + a, y + b, d) for a, b, d in arch], [3.0, 4.4, 4.6, 5.0, 5.6, 5.0, 4.6, 4.4, 3.0], "bone", count=34, sides=11, fuse="jaw")
    for s in (-1, 1):
        lump(m, x + s * 18, y - 19, -3, (3.6, 3.2, 4), "bone", "jaw")
        m.rod([(x + s * 18, y - 8, 0), (x + s * 13.5, y - 17, 0)], [3, 1.3], "bone", count=5, sides=8, fuse="jaw")
    for i in range(12):
        if i in (3, 8):
            continue
        a = math.radians(24 + 132 * i / 11)
        tx, ty, d = x + 14.6 * math.cos(a), y - 1 + 15.0 * math.sin(a), 3 + 6.5 * math.sin(a) ** 2
        tall = 7.6 if i in (4, 7) else 5.6
        m.rod([(tx, ty, d), (tx * 0.96 + x * 0.04, ty - tall * 0.6, d + 1), (tx * 0.94 + x * 0.06, ty - tall, d + 1)], [1.9, 2.0, 1.2], "bone", count=6, sides=8, tint=(1.0, 0.92, 0.72))
    nail(m, (x - 22, y + 15, 15), (x - 12, y + 10, 7), 1.7, 3.4)
    nail(m, (x + 10, y + 25, 19), (x + 5, y + 15, 9), 1.7, 3.4)
    nail(m, (x + 9, y - 13, 12), (x + 18, y - 4, 2), 1.7, 3.4)
    for dx, dy, r in ((-17, -11, 3.4), (-18, -4, 3.0), (15, 6, 2.8)):
        lump(m, x + dx, y + dy, 3, (r, r * 1.4, r), "flesh", "rest")
    shred(m, [(x - 18, y - 4, 4), (x - 21, y + 4, 4), (x - 20, y + 11, 3)], 1.8)
    drip(m, x + 2, y + 20, 11, 7, 1.5)
    drip(m, x - 9, y + 17, 9, 8, 1.3)


def rib(m, x, y, tools):
    """The arrow is still in it. It wants to go on."""
    for i, v in enumerate((-15, -2, 11)):
        m.rod([(x - 15, y + v - 5, 0), (x - 15, y + v - 3, 0), (x - 15, y + v + 3, 0), (x - 15, y + v + 5, 0)], [5.4, 4.4, 4.4, 5.4], "bone", count=8, sides=12)
        m.rod([(x - 17, y + v, 0), (x - 23, y + v + 2, 1)], [2.4, 1.2], "bone", count=5, sides=8)
        long = (1.0, 1.08, 0.72)[i]
        m.rod([(x - 13, y + v, 2), (x - 3, y + v - 6, 9), (x + 11 * long, y + v - 3, 11), (x + 19 * long, y + v + 5, 6), (x + 20 * long, y + v + 12, 1)], [2.7, 2.6, 2.5, 2.1, 1.0 if i < 2 else 1.9], "bone", count=22, sides=10)
    m.rod([(x - 15, y - 22, 0), (x - 15, y + 20, 0)], [2.2, 2.0], "raw", count=12, sides=9)
    for points in ([(-10, -12, 6), (-4, -5, 9), (-8, 0, 6)], [(4, -18, 10), (7, -11, 10), (5, -6, 9)], [(-8, 3, 6), (-3, 8, 8), (-5, 14, 6)]):
        shred(m, [(x + a, y + b, d) for a, b, d in points], 2.0)
    m.rod([(x - 21, y + 21, 8), (x + 13, y - 13, 13)], [1.15, 1.15], "wood", count=10, sides=8)
    m.rod([(x + 11, y - 11, 13), (x + 14, y - 14, 13), (x + 16, y - 16, 13), (x + 22, y - 22, 12)], [0.8, 3.6, 3.0, 0.1], count=10, sides=4, sub=0, **STEEL)
    for a, b in ((-1, 0.2), (0.2, -1)):
        m.rod([(x - 22, y + 22, 8), (x - 19 + a * 2.5, y + 19 - b * 2.5, 9), (x - 14, y + 14, 9)], [0.5, 2.2, 0.4], "feather", count=8, sides=6, flat=0.4)
    drip(m, x + 15, y - 9, 13, 8, 1.3)


def maw(m, x, y, tools):
    """Only the mouth was worth keeping. It goes on without the hound."""
    for i in range(16):
        a = math.tau * i / 16
        r = 13.5 + (i % 3) * 0.7
        lump(m, x + r * math.cos(a), y + r * 0.95 * math.sin(a), 1 + (i % 2), (5.2, 5.2, 5.4), "flesh", "maw")
    for i in range(15):  # pelt that came with it
        a = math.tau * (i + 0.4) / 15
        c, s = math.cos(a), math.sin(a)
        m.rod([(x + 15 * c, y + 14.5 * s, -2), (x + 20 * c, y + 19 * s, -1), (x + (23 + i % 3) * c, y + (22 + i % 3) * s + 1, -2)], [3.4, 2.4, 0.2], "fur", count=7, sides=7, colors="PELTS")
    lump(m, x, y, -3, (13, 12, 4), "gore", tint=(0.30, 0.18, 0.2))
    for ring, (count, r, tall, thick) in enumerate(((13, 11.5, 11, 2.2), (9, 8.0, 7, 1.6))):
        for i in range(count):
            a = math.tau * (i + 0.5 * ring) / count
            c, s, k = math.cos(a), math.sin(a), 1.25 if i % 3 == 0 and ring == 0 else 1.0
            m.rod([(x + r * c, y + r * 0.95 * s, 2 - ring * 3), (x + r * 0.84 * c, y + r * 0.8 * s, 2 + tall * 0.55 * k), (x + r * 0.5 * c, y + r * 0.47 * s, 2 + tall * k)], [thick, thick * 0.75, 0.1], "bone", count=8, sides=8, tint=(1.0, 0.92, 0.76))
    m.rod([(x, y + 1, -1), (x + 1, y + 6, 8), (x + 2, y + 14, 12), (x - 1, y + 22, 9), (x - 3, y + 26, 7)], [4, 4.8, 4.8, 3.8, 1.2], "bowel", count=18, sides=11, flat=0.6, fuse="tongue")
    drip(m, x + 12, y + 14, 6, 10, 1.3, "wax", tint=(0.9, 0.95, 0.8))
    drip(m, x - 10, y + 15, 6, 9, 1.4)


def eel(m, x, y, tools):
    """It lived in somebody. Then that somebody drowned."""
    line = [(-21, 15, 0), (-10, 22, 2), (6, 21, 4), (17, 12, 5), (11, 2, 8), (-3, 4, 10), (-15, 0, 7), (-15, -11, 6), (-4, -17, 8), (7, -15, 10)]
    m.rod([(x + a, y + b, d) for a, b, d in line], [0.5, 2.8, 4.6, 5.4, 5.7, 5.8, 5.6, 5.3, 5.0, 5.2], "leech", count=64, sides=14, fuse="eel", tint=(0.55, 0.92, 1.0))
    lump(m, x + 9, y - 15, 10, (7, 5.6, 5.6), "leech", "eel", tint=(0.55, 0.92, 1.0))
    m.rod([(x + 9, y - 17, 11), (x + 16, y - 21, 11), (x + 23, y - 22, 9)], [5, 3.9, 1.6], "leech", count=10, sides=11, fuse="eel", tint=(0.55, 0.92, 1.0))
    m.rod([(x + 9, y - 12, 10), (x + 16, y - 9, 10), (x + 22, y - 5, 8)], [4, 2.9, 1.2], "leech", count=10, sides=10, fuse="eel", tint=(0.55, 0.92, 1.0))
    lump(m, x + 15, y - 14.5, 10, (6, 3.2, 3.2), "gore", tint=(0.6, 0.4, 0.4))
    for dx, up, low in ((13, -17.4, -11.4), (16, -18, -11), (19, -19.4, -9.6), (21.6, -20.6, -8)):
        m.rod([(x + dx, y + up, 13), (x + dx + 0.6, y + up + 4.0, 13)], [1.0, 0.1], "bone", count=5, sides=6)
        m.rod([(x + dx - 0.6, y + low + 1, 13), (x + dx, y + low - 2.6, 13)], [0.9, 0.1], "bone", count=5, sides=6)
    lump(m, x + 11, y - 19.5, 14, (2.1, 2.1, 1.6), "eye", color=(0.78, 1.0, 0.92), glow=0.45)
    for i in range(11):  # the fin
        t = 0.12 + 0.07 * i
        k = t * (len(line) - 1)
        a, b = np.array(line[int(k)], float), np.array(line[int(k) + 1], float)
        p, way = a + (b - a) * (k % 1), (b - a) / np.linalg.norm(b - a)
        side = np.array([way[1], -way[0], 0.3])
        m.rod([(x + p[0], y + p[1], p[2]), tuple(np.array([x, y, 0]) + p + side * 6 - way * 1), tuple(np.array([x, y, 0]) + p + side * 9.0 - way * 3)], [3.0, 2.6, 0.3], "weed", count=7, sides=7, flat=0.4)
    shred(m, [(x - 8, y + 21, 5), (x - 13, y + 25, 5), (x - 19, y + 23, 4)], 1.7)
    drip(m, x + 15, y - 8, 11, 8, 1.1)


def door(m, x, y, tools):
    """He carried it for eleven years. It was not his."""
    planks = ([(-15, -13), (-12.5, -18), (-8.4, -21.6), (-8, 23), (-14.6, 21)], [(-7.6, -22), (-0.4, -24), (-0.3, 22), (-4, 24), (-7.4, 21)], [(0.3, -24), (7.4, -22), (7.5, 2), (5.4, 6), (6.2, 12), (3, 14), (4.6, 23), (0.4, 21)], [(8, -21.6), (12.5, -18), (15, -13), (15, 1), (12, 5), (11, -1), (8.4, 3)])
    for i, outline in enumerate(planks):
        m.plate([(x + a, y + b) for a, b in outline], -2.5, 2.6 + 0.5 * (i % 2), "wood", tint=(0.92 + 0.12 * (i % 2), 0.9, 0.86))
    lump(m, x + 9, y + 11, -2.2, (7, 10, 1.6), "gore", tint=(0.22, 0.14, 0.18))
    for v, end in ((-12, 14), (9, 1)):
        m.plate([(x - 16, y + v - 2.6), (x + end - 6, y + v - 2), (x + end - 4, y + v - 4), (x + end, y + v), (x + end - 4, y + v + 4), (x + end - 6, y + v + 2), (x - 16, y + v + 2.6)], 2, 5.2, **RUSTY)
        m.studs([(x - 12, y + v, 5.6), (x - 5, y + v, 5.4)], 1.5, **IRON)
        m.rod([(x - 16.6, y + v - 5, 2), (x - 16.6, y + v + 5, 2)], [2.5, 2.5], count=6, sides=10, **IRON)
    m.hoop(x + 1, y - 1, 4.6, 1.25, 6.4, **BRASS)
    m.studs([(x + 1, y - 5.6, 5)], 2.4, **BRASS)
    # Somebody is behind it
    for i, (a, b) in enumerate(((6, 6), (7.5, 10), (7.3, 14), (5.5, 17.6))):
        m.rod([(x + 14, y + b + 1.5, -1), (x + a + 3, y + b, 4), (x + a - 1.5, y + b + 0.4, 6.4), (x + a - 6, y + b + 1.4, 5)], [1.7, 1.8, 1.7, 0.9], "skin", count=12, sides=8, colors="LIVID")
        m.rod([(x + a - 4, y + b + 1, 6.6), (x + a - 7.4, y + b + 1.8, 5)], [1.1, 0.4], "horn", count=4, sides=6)
    for dx, dy, long in ((-3, 2, 11), (3.6, 17, 7)):
        drip(m, x + dx, y + dy, 4, long, 1.4)
    for a, b in (((7, 2), (9.6, 8)), ((12, 4), (11, 9.5)), ((4, 14), (8.5, 15))):
        m.rod([(x + a[0], y + a[1], 0), (x + b[0], y + b[1], 2)], [1.2, 0.1], "wood", count=5, sides=5, sub=0)


def tongue(m, x, y, tools):
    """It gave the orders. Now it only tolls."""
    look = dict(fuse="tongue", tint=(1.28, 1.0, 1.02))
    m.rod([(x - 7, y - 20, 0), (x - 8, y - 10, 5), (x - 4, y + 1, 9), (x + 3, y + 10, 9), (x + 12, y + 12, 6), (x + 17, y + 7, 4)], [8.5, 8.4, 8.0, 7.2, 5.4, 1.6], "bowel", count=30, sides=14, flat=0.62, **look)
    m.rod([(x - 8, y - 15, 9), (x - 6, y - 3, 13.2), (x + 2, y + 7, 13.2), (x + 10, y + 10.5, 9.6)], [0.5, 0.9, 0.9, 0.3], "gore", count=20, sides=6, sub=0)
    for dx, dy, d, r in ((-13, -19, 2, 4.6), (-6, -22, 4, 5.2), (1, -19, 2, 4.8), (-3, -24, 0, 4)):
        lump(m, x + dx, y + dy, d, r, "raw", "root")
    for points in ([(-14, -18, 3), (-19, -12, 4), (-20, -5, 3)], [(3, -19, 3), (10, -17, 4), (14, -11, 3)], [(-4, -24, 3), (4, -26, 3), (10, -25, 2)]):
        shred(m, [(x + a, y + b, d) for a, b, d in points], 2.3)
    for i in range(14):  # what it is rough with
        t = (i % 7) / 6
        lump(m, x - 11 + 13 * t + (3.8 if i > 6 else -1), y - 12 + 18 * t - (3.5 if i > 6 else -2), 10.8 + 1.6 * math.sin(math.pi * t), 0.95, "bowel", tint=(1.2, 0.95, 0.95))
    # The ring, and what hangs on it
    m.hoop(x + 11, y + 17, 5.0, 1.3, 9, **BRASS)
    m.rod([(x + 11, y + 20.0, 9), (x + 11, y + 20.6, 9), (x + 11, y + 23, 9), (x + 11, y + 26, 9), (x + 11, y + 26.6, 9)], [0.8, 2.6, 3.6, 5.0, 3.8], count=12, sides=14, **BRASS)
    drip(m, x - 2, y + 8, 9, 13, 1.6)


def knot(m, x, y, tools):
    """It does not come undone. Ask whoever this thumb belongs to."""
    hemp = dict(thick=4.2, tint=(1.0, 0.88, 0.72))
    loop = [(x + 6.2 * (math.sin(t) + 2 * math.sin(2 * t)), y - 1 - 6.2 * (math.cos(t) - 2 * math.cos(2 * t)), 4 - 5.5 * math.sin(3 * t)) for t in (math.tau * i / 48 for i in range(49))]
    m.rod(loop, [4.2] * 3, "rope", count=110, sides=11, sub=0, **hemp)
    m.rod([(x - 1, y + 3, 1), (x - 4, y + 15, 3), (x - 8, y + 24, 3)], [3.8, 3.7, 3.9], "rope", count=12, sides=10, sub=0, **hemp)
    for i in range(7):
        m.rod([(x - 7.6, y + 22.5, 3), (x - 12 + i * 1.5, y + 26.5 + (i % 2), 1 + i % 3 * 2)], [1.2, 0.3], "rope", count=4, sides=5, sub=0, thick=0.8)
    # The thumb
    m.rod([(x + 1, y + 1, 5), (x + 7, y + 8, 10), (x + 12, y + 16, 9), (x + 14, y + 21, 7)], [4.0, 4.2, 4.0, 2.4], "skin", count=14, sides=12, colors="STRANGLED", fuse="thumb")
    m.rod([(x + 13.4, y + 17, 12), (x + 15.2, y + 22.4, 9.4)], [2.3, 1.5], "horn", count=5, sides=8, flat=0.6)
    for dx, dy in ((-10, -9), (8, -12)):
        m.rod([(x + dx, y + dy, 9), (x + dx + 1.5, y + dy + 5, 9)], [2.0, 0.6], "gore", count=6, sides=7)
    drip(m, x + 6, y + 12, 9, 10, 1.3)


def finger(m, x, y, tools):
    """One joint too many. It tells you to come closer."""
    skin = dict(colors="SALLOW", fuse="finger", tint=(0.94, 1.0, 0.94))
    line = [(-11, 20, 2), (-11, 7, 4), (-8, -6, 6), (0, -17, 6), (12, -18, 5), (18, -8, 5)]
    m.rod([(x + a, y + b, d) for a, b, d in line], [5.6, 4.9, 4.7, 4.3, 3.7, 2.8], "skin", count=36, sides=13, **skin)
    for (a, b, d), r in zip(line[1:5], (5.9, 5.7, 5.3, 4.6)):
        lump(m, x + a, y + b, d, r, "skin", **skin)
    m.rod([(x + 17, y - 11, 6), (x + 20, y - 3, 6), (x + 17, y + 7, 5)], [3.0, 2.1, 0.1], "chitin", count=12, sides=9, colors="SOOTS")
    # Where it was
    for dx, dy, d, r in ((-14, 21, 3, 4.4), (-8, 22, 4, 4.4), (-11, 24, 2, 3.4)):
        lump(m, x + dx, y + dy, d, r, "raw", "stump")
    m.bone((x - 11, y + 19, 4), (x - 10, y + 27, 5), 2.0)
    for points in ([(-15, 22, 3), (-20, 21, 4), (-22, 25, 3)], [(-7, 23, 4), (-1, 25, 4), (4, 23, 3)]):
        shred(m, [(x + a, y + b, d) for a, b, d in points], 1.8)
    # Silk, ready for the next one
    for a, b, tilt in ((-11, 11, 1.5), (-10.6, 8.6, -1.0), (-10, 5.6, 1.6), (-9, -1.5, 1.2), (5.0, -18, 0)):
        if b < -10:
            m.rod([(x + a + 1.2 * math.cos(t), y + b + 5.0 * math.cos(t), 6 + 5.0 * math.sin(t)) for t in (math.tau * k / 14 for k in range(15))], [0.75] * 3, "silk", count=24, sides=6, sub=0)
        else:
            m.rod([(x + a + 6.0 * math.cos(t), y + b + tilt * math.cos(t), 4.6 + 6.0 * math.sin(t)) for t in (math.tau * k / 14 for k in range(15))], [0.8] * 3, "silk", count=24, sides=6, sub=0)
    m.rod([(x - 5, y + 9, 8), (x + 4, y + 13, 7), (x + 9, y + 6, 6), (x + 15, y + 14, 5), (x + 13, y + 23, 4)], [0.8, 0.75, 0.6], "silk", count=26, sides=6, sub=0)
    for i, (a, b) in enumerate(((-16, 3), (-15, -3), (-13, -11), (-5, -21), (4, -23), (11, -23))):
        m.rod([(x + a * 0.8, y + b * 0.85, 5), (x + a * 1.25 - 1, y + b * 1.1 - 1, 6)], [0.9, 0.1], "chitin", count=4, sides=5, colors="SOOTS")


def thread(m, x, y, tools):
    """Two of them on one string, and the string is long."""
    wood = dict(tint=(0.95, 0.84, 0.74))
    for v, s in ((-19, 1), (17, -1)):
        m.rod([(x - 2, y + v - 2.6, 0), (x - 2, y + v - 1.4, 0), (x - 2, y + v + 1.4, 0), (x - 2, y + v + 2.6, 0)], [12, 14.5, 14.5, 12], "wood", count=8, sides=24, **wood)
    m.rod([(x - 2, y - 17, 0), (x - 2, y - 11, 0), (x - 2, y + 9, 0), (x - 2, y + 15, 0)], [7.4, 9.0, 10.2, 7.6], "cloth", count=12, sides=18, colors="BANDAGES")
    for i in range(13):
        v = -15.5 + i * 2.35
        r = np.interp(v, [-17, -11, 9, 15], [8.0, 9.6, 10.8, 8.4])
        m.rod([(x - 2 + r * math.cos(t), y + v + 1.3 * math.cos(t + i), r * math.sin(t)) for t in (math.pi * k / 12 - 0.1 for k in range(13))], [1.15] * 3, "cloth", count=24, sides=6, sub=0, colors="BANDAGES", tint=(1.35, 1.3, 1.2), wet=lambda q: np.clip(0.9 - np.hypot(q[:, 1] - x + 7, q[:, 2] + y + 1) / 9, 0, 1))
    m.rod([(x - 24, y + 11, 9), (x + 2, y - 4, 14), (x + 22, y - 17, 10)], [0.1, 1.3, 1.6], count=18, sides=8, **STEEL)
    m.hoop(x + 22.4, y - 17.4, 2.0, 0.8, 10, **STEEL)
    m.rod([(x + 22, y - 16, 10), (x + 19, y - 6, 9), (x + 21, y + 2, 8), (x + 17, y + 8, 8)], [0.8, 0.8, 0.8], "cloth", count=18, sides=6, sub=0, colors="BANDAGES")
    # The hand of the puppet hangs on it
    m.rod([(x + 17, y + 6, 8), (x + 17, y + 10, 8)], [1.8, 2.1], "wood", count=5, sides=9, **wood)
    lump(m, x + 17, y + 13.4, 8, (4.2, 4.4, 2.6), "wood", **wood)
    for dx, long in ((-3.6, 7), (-1.2, 9), (1.2, 9), (3.6, 7.5)):
        m.rod([(x + 17 + dx, y + 16, 8), (x + 17 + dx * 1.25, y + 16 + long * 0.55, 9), (x + 17 + dx * 1.2, y + 16 + long, 8)], [1.3, 1.2, 0.7], "wood", count=7, sides=8, **wood)


def feather(m, x, y, tools):
    """The swarm counts itself. It is three short."""
    root = (x - 1, y + 9, 3)
    for turn, long, d in ((-40, 29, 1), (36, 28, 2), (-4, 34, 5)):
        c, s = math.sin(math.radians(turn)), -math.cos(math.radians(turn))
        at = lambda t, side=0.0, up=0.0: (root[0] + c * long * t - s * side + 3.0 * c * t * t, root[1] + s * long * t + c * side, d + up + 2 * math.sin(math.pi * t))
        for side in (1, -1):
            m.rod([at(0.12, side * 1.0), at(0.35, side * 3.6), at(0.68, side * 3.9), at(1.0, side * 0.5)], [1.2, 4.8, 4.8, 0.3], "feather", count=16, sides=9, flat=0.32, tint=(1.7, 1.7, 1.75), fuse=f"vane{turn}{side}")
            for t in (0.42, 0.62, 0.78):  # where it is split
                m.rod([at(t, side * 4.0), at(t + 0.06, side * 7.6), at(t + 0.15, side * 9.0)], [1.9, 1.3, 0.1], "feather", count=7, sides=6, flat=0.4, tint=(1.7, 1.7, 1.75))
        m.rod([at(-0.12, 0, 1.5), at(0.5, 0, 2.4), at(0.97, 0, 1)], [1.5, 1.0, 0.3], "bone", count=14, sides=7)
    # And the head of the one that was asked
    look = dict(fuse="crow", tint=(1.0, 0.97, 0.9))
    lump(m, x - 2, y + 15, 7, (7.6, 6.8, 6.8), "bone", **look)
    m.rod([(x + 2, y + 14.5, 8), (x + 10, y + 15.5, 8), (x + 18, y + 18.5, 7), (x + 23, y + 23.5, 6)], [5.0, 4.0, 2.6, 0.2], "bone", count=14, sides=11, colors="HORNS", fuse="beak", tint=(0.5, 0.46, 0.46))
    m.rod([(x + 2, y + 19, 7), (x + 10, y + 21, 7), (x + 16, y + 23.5, 6)], [3.0, 2.0, 0.3], "bone", count=9, sides=9, fuse="low", tint=(0.5, 0.46, 0.46))
    lump(m, x + 0.5, y + 13.4, 12.6, (3.1, 3.1, 1.9), "gore", tint=(0.14, 0.1, 0.12))
    lump(m, x + 1.0, y + 13.4, 14.2, 1.2, "eye", color=(1.0, 0.16, 0.10), glow=0.5)
    for v in (8.0, 10.2):
        m.rod([(x - 7, y + v, 4), (x - 1, y + v + 1.0, 9.6), (x + 5.5, y + v, 4)], [1.1] * 3, "rope", count=12, sides=7, sub=0, thick=1.1)
    shred(m, [(x - 7, y + 18, 7), (x - 12, y + 22, 7), (x - 18, y + 22, 5)], 2.2)
    drip(m, x - 4, y + 20, 9, 7, 1.5)


PIECES = {"Fang": fang, "Jelly": jelly, "Cap": cap, "NailedJaw": nailed_jaw, "Rib": rib, "Maw": maw, "Eel": eel, "Door": door, "Tongue": tongue, "Knot": knot, "Finger": finger, "Thread": thread, "Feather": feather}
TROPHIES = dict(zip(trophies.ORDER, (trophies.heartwood, trophies.spinneret, trophies.last_noose, trophies.iron_ember, trophies.red_thread, trophies.clapper, trophies.dead_mans_purse, trophies.wedding_rope, trophies.cold_wick,
                                     trophies.third_voice, trophies.jaw)))


# --- hearts ---------------------------------------------------------------------------------------------------------

def body(m, x, y, paint, stumps=True, **look):
    look = {"fuse": "heart", **look}
    m.rod([(x + 1, y - 7, 0), (x - 2, y + 2, 1), (x - 1, y + 10, 1), (x + 3, y + 16, 1)], [8, 11.5, 8, 1.8], paint, count=14, sides=18, **look)
    lump(m, x + 6.5, y - 5, 1, (7.4, 7.6, 7.6), paint, **look)
    lump(m, x - 7, y - 4, 0, (6.8, 7.4, 7.0), paint, **look)
    if stumps:
        for points, r in (([(0, -9, 2), (1, -16, 3), (-4, -19, 3)], 3.4), ([(7, -9, 0), (9, -16, 1)], 2.5), ([(-7, -9, 0), (-10, -15, 0)], 2.2)):
            m.rod([(x + a, y + b, d) for a, b, d in points], [r * 1.15, r, r * 0.95], paint, count=8, sides=11, **look)


def skin_at(a, b):
    """How far in front the heart is there."""
    return 1 + 11.2 * math.sqrt(max(0.05, 1 - (a / 14) ** 2 - ((b - 1) / 17) ** 2))


def veins(m, x, y, colors, glow=0.8, paint="lit", size=1.0):
    for line in ([(3, -12), (2, -6), (-1, 0), (-1, 7), (2, 14)], [(1, -4), (-5, -3), (-9, 1), (-9, 6)], [(-1, 2), (-5, 6), (-5, 10)], [(1, -2), (6, 0), (9, 4)], [(0, 5), (4, 8), (5, 12)], [(2, -7), (7, -8), (11, -4)]):
        m.rod([(x + a, y + b, skin_at(a, b) - 0.1) for a, b in line], [1.05 * size, 0.85 * size, 0.25 * size], paint, count=len(line) * 5, sides=7, sub=0, colors=colors, glow=glow, light=lambda q: 0.2)


def cage(m, x, y, look, gone=()):
    """Six ribs of iron, two rings, and something to hang it on."""
    for i in range(6):
        a = math.radians(30 + 60 * i)
        c, s = math.sin(a), math.cos(a)
        line = [(0.16, -21.5), (0.72, -16), (1.0, -5), (0.96, 7), (0.62, 17), (0.16, 21.5)]
        if i in gone:
            line = line[:2] + [(1.25, -12)]
        m.rod([(x + 17.6 * k * c, y + v, 17.0 * k * s) for k, v in line], [1.5, 1.45, 1.35, 1.35, 1.45, 1.5] if i not in gone else [1.5, 1.4, 0.8], count=24 if i not in gone else 10, sides=8, sub=0, **look)
    for v, r in ((-21.5, 4.4), (21, 4.6)):
        m.rod([(x, y + v - 1.8, 0), (x, y + v - 1, 0), (x, y + v + 1, 0), (x, y + v + 1.8, 0)], [r * 0.7, r, r, r * 0.7], count=6, sides=12, **look)
    m.rod([(x + 17.4 * math.cos(t), y + 7.5, 16.8 * math.sin(t)) for t in (math.tau * k / 24 for k in range(25))], [1.25] * 3, count=44, sides=7, sub=0, **look)
    m.studs([(x + 17.0 * math.sin(a), y + 7.5, 17.6 * math.cos(a)) for a in (math.radians(30 + 60 * i) for i in range(6) if i not in gone)], 1.7, **look)
    m.hoop(x, y - 25, 2.9, 1.1, 0, **look)


def heart_ember(m, x, y, tools):
    body(m, x, y, "lit", colors="HOTS", glow=0.75, heat=lambda q: 0.62)
    veins(m, x, y, "HOTS", 1.0)
    for dx, size, lean in ((1, 15, 0.3), (-8, 10, -0.5), (9, 11, 0.5)):
        flame(m, x + dx, y - 12, 2, size, lean=lean)
    cage(m, x, y, dict(colors="SOOTS", rust=0.35))


def heart_rime(m, x, y, tools):
    body(m, x, y, "ice", glow=0.16)
    veins(m, x, y, "ICES", 0.85)
    for a, b, r in (((-6, -8, 4), (-21, -18, 9), 3.4), ((7, -7, 5), (20, -20, 8), 3.0), ((8, 4, 5), (23, 1, 10), 3.0), ((-7, 7, 5), (-20, 15, 11), 2.8), ((2, 2, 8), (4, -3, 23), 3.2), ((3, 12, 3), (8, 25, 8), 2.6)):
        shard(m, (x + a[0], y + a[1], a[2]), (x + b[0], y + b[1], b[2]), r, glow=0.2)
    cage(m, x, y, dict(colors="STEELS", rust=0.1))
    for dx, v in ((-9, 21), (0, 24), (8, 21)):
        shard(m, (x + dx * 0.5, y + 20, 3), (x + dx, y + v + 3, 3), 1.6)


def heart_spark(m, x, y, tools):
    body(m, x, y, "raw", tint=(0.55, 0.62, 1.0))
    for i in range(5):  # wound with wire
        v = -8 + i * 4.6
        r = np.interp(v, [-8, 2, 12], [13.6, 13.6, 8.8])
        m.rod([(x - 0.6 + r * math.cos(t), y + v + 2.0 * math.cos(t), 1 + r * 0.92 * math.sin(t)) for t in (math.tau * k / 20 for k in range(21))], [0.95] * 3, count=34, sides=7, sub=0, colors="COPPERS", rust=0.1)
    light = dict(color=(0.55, 0.80, 1.0), glow=0.7)
    bolt(m, [(x - 3, y - 15, 3), (x - 9, y - 12, 12), (x - 4, y - 6, 14), (x - 10, y - 1, 15), (x - 5, y + 5, 14), (x - 9, y + 12, 13)], 1.5, **light)
    bolt(m, [(x + 7, y - 14, 3), (x + 12, y - 9, 11), (x + 7, y - 4, 14), (x + 13, y + 1, 12), (x + 8, y + 6, 13), (x + 9, y + 15, 9)], 1.4, **light)
    bolt(m, [(x + 13, y + 1, 12), (x + 21, y - 4, 9), (x + 24, y + 3, 7)], 1.0, **light)
    bolt(m, [(x - 10, y - 1, 15), (x - 19, y - 7, 8), (x - 24, y - 2, 6)], 1.0, **light)
    bolt(m, [(x, y + 2, 13.5), (x + 3, y - 3, 14), (x - 1, y - 7, 13.4)], 1.0, **light)
    cage(m, x, y, dict(colors="COPPERS", rust=0.45))


def heart_hollow(m, x, y, tools):
    body(m, x, y, "chitin", colors="SOOTS", tint=(0.7, 0.62, 0.86))
    # There is nothing in it, and the nothing looks out
    lump(m, x - 1, y + 1, 7.5, (7.6, 9.0, 6.0), "lit", colors="DUSKLIGHT", glow=0.9, heat=lambda q: 0.45 + 0.8 * np.clip(np.hypot((q[:, 1] - x + 1) / 7.6, (q[:, 2] + y + 1) / 9.0) - 0.15, 0, 1))
    lump(m, x - 1, y + 1, 11.6, (4.2, 5.4, 2.6), "gore", tint=(0.05, 0.02, 0.10))
    for i in range(9):
        a = math.tau * (i + 0.3) / 9
        c, s = math.cos(a), math.sin(a)
        m.rod([(x - 1 + 9.0 * c, y + 1 + 10.4 * s, 8.4), (x - 1 + 5.2 * c, y + 1 + 6.4 * s, 13.4)], [2.3, 0.1], "chitin", count=6, sides=6, colors="SOOTS")
    for dx, dy, d, r in ((-17, -11, 9, 2.0), (18, -8, 9, 1.6), (15, 14, 11, 1.9), (-15, 13, 10, 1.4), (4, -19, 12, 1.3)):
        m.add(gem(r, r * 2.6, 5), "lit", P(x + dx, y + dy, d), (20 * dx, 0, 15 * dy), sub=0, colors="DUSKLIGHT", glow=0.8)
    veins(m, x, y, "DUSKLIGHT", 0.6, size=0.7)
    cage(m, x, y, dict(colors="SOOTS", rust=0.1))


def heart_sap(m, x, y, tools):
    body(m, x, y, "bark", tint=(1.2, 1.1, 0.95))
    veins(m, x, y, "SAPS", 0.9, size=1.35)
    for dx, dy, r in ((-6, -2, 3.0), (5, 3, 2.6), (-1, 9, 2.2)):
        lump(m, x + dx, y + dy, skin_at(dx, dy), (r, r * 1.2, r * 0.7), "lit", colors="SAPS", glow=0.6)
    for points in ([(3, -16, 3), (10, -22, 6), (19, -22, 7)], [(-9, -14, 2), (-16, -19, 6), (-22, -15, 8)], [(2, 15, 2), (8, 21, 6), (16, 22, 7)], [(0, 15, 2), (-6, 22, 5), (-13, 23, 5)]):
        m.rod([(x + a, y + b, d) for a, b, d in points], [2.2, 1.5, 0.3], "bark", count=10, sides=8, tint=(1.2, 1.1, 0.95))
    for dx, dy, turn in ((20, -23, 30), (-23, -15, -40), (12, -24, 80)):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        m.rod([(x + dx - 3 * c, y + dy + 3 * s, 7), (x + dx, y + dy, 8), (x + dx + 4 * c, y + dy - 4 * s, 7)], [0.4, 2.7, 0.2], "weed", count=7, sides=8, flat=0.3)
    drip(m, x + 3, y + 15, 2, 10, 1.9, "lit", colors="SAPS", glow=0.6)
    cage(m, x, y, dict(colors="IRONS", rust=1.0))


def heart_moon(m, x, y, tools):
    body(m, x, y, "metal", colors="STEELS", rust=0.0, tint=(0.82, 0.88, 1.06))
    # A crescent that shines out of it
    pale = dict(colors="PORCELAIN", tint=(0.74, 0.88, 1.25), glow=1.0, heat=lambda q: 1.6, light=lambda q: 0.3)
    arc = [(x - 1 + 8.4 * math.cos(a), y + 0.5 + 8.4 * math.sin(a), 12.2) for a in (math.radians(50 + 260 * k / 20) for k in range(21))]
    m.rod(arc, [0.2, 2.2, 3.3, 3.7, 3.3, 2.2, 0.2], "lit", count=36, sides=10, sub=0, **pale)
    for dx, dy, r in ((5, 1, 1.5), (9, -7, 1.0), (4, 9, 0.9)):
        lump(m, x + dx, y + dy, skin_at(dx, dy) + 0.4, r, "lit", **pale)
    for i in range(7):  # tides
        v = -12 + i * 4
        m.rod([(x - 24, y + v + 2, 2), (x - 20.5, y + v, 4)], [0.1, 0.8], "lit", count=4, sides=6, sub=0, **pale) if i % 2 else m.rod([(x + 20.5, y + v, 4), (x + 24, y + v + 2, 2)], [0.8, 0.1], "lit", count=4, sides=6, sub=0, **pale)
    cage(m, x, y, dict(colors="STEELS", rust=0.0))


def heart_blood(m, x, y, tools):
    body(m, x, y, "raw", tint=(1.15, 0.9, 0.9))
    veins(m, x, y, "BLOODLIGHT", 0.85, size=1.2)
    for points in ([(-9, -2), (-5, 6), (-6, 11)], [(9, -7), (11, -1), (7, 4)]):
        m.rod([(x + a, y + b, skin_at(a, b)) for a, b in points], [1.6, 1.2, 0.5], "bowel", count=12, sides=7)
    lump(m, x + 3, y - 7, 9, (3.6, 3.2, 2.4), "wax", tint=(1.0, 0.84, 0.62))
    for dx, dy, long in ((3, 15, 12), (-5, 11, 12), (-4, -18, 6), (10, -15, 8)):
        drip(m, x + dx, y + dy, 6 if dy > 0 else 4, long, 1.9)
    cage(m, x, y, dict(colors="IRONS", rust=0.9), gone=(0,))
    for a in (90, 210, 330):
        m.rod([(x + 17.2 * math.sin(math.radians(a)), y + 7, 16.8 * math.cos(math.radians(a))), (x + 17.2 * math.sin(math.radians(a)), y + 13, 16.8 * math.cos(math.radians(a)))], [1.9, 0.5], "gore", count=6, sides=7)


HEARTS = {"Ember": heart_ember, "Rime": heart_rime, "Spark": heart_spark, "Hollow": heart_hollow, "Sap": heart_sap, "Moon": heart_moon, "Blood": heart_blood}


# --- grips: only pictures, the models are the lower halves of the weapons -------------------------------------------

LEAN = math.radians(38)


def along(x, y):
    """Places on a handle that leans to the right: how far up it, to its right side, towards the eye."""
    c, s = math.sin(LEAN), math.cos(LEAN)
    return lambda t, side=0.0, d=0.0: (x + c * t + s * side, y - s * t + c * side, d)


def around(m, at, t, r, wide, paint="metal", lean=0.0, **look):
    m.rod([at(t + lean * math.cos(a), r * math.cos(a), r * math.sin(a)) for a in (math.tau * k / 16 for k in range(17))], [wide] * 3, paint, count=28, sides=7, sub=0, **look)


def finish(m, at, look, pommel=True):
    """The ring at the upper end, where the head goes on, and the pommel."""
    m.rod([at(19), at(20), at(23), at(24)], [5.4, 6.6, 6.6, 5.6], count=7, sides=16, **look)
    m.rod([at(23), at(28)], [3.0, 2.4], count=5, sides=10, **look)
    if pommel:
        m.rod([at(-27), at(-25), at(-22), at(-20)], [3.0, 6.2, 6.2, 3.6], count=9, sides=14, **look)


def grip_bone(m, x, y, tools):
    at = along(x, y)
    m.rod([at(-26), at(-22), at(-15), at(0), at(13), at(19)], [5.5, 6.6, 4.2, 3.6, 4.2, 5.6], "bone", count=24, sides=14, fuse="femur")
    for side in (4.4, -4.4):
        m.add(ball(5.4, 5.4, 5.4, 12, 9), "bone", P(*at(-24, side)), fuse="femur")
    for t in (-11, -7, 7, 11):
        around(m, at, t, 4.6, 0.9, "raw")
    for k in range(4):  # small bones along it
        m.bone(at(-5 + 0.5 * k, -4.0 + 2.6 * k, 4.2), at(5.5 - 0.5 * k, -4.0 + 2.6 * k, 4.2), 1.1)
    finish(m, at, dict(colors="IRONS", rust=0.7), False)


def grip_iron(m, x, y, tools):
    at = along(x, y)
    twist = lambda a: [at(-20 + 39 * k / 30, 2.7 * math.cos(a + k * 0.42), 2.7 * math.sin(a + k * 0.42)) for k in range(31)]
    for a in (0, math.pi / 2, math.pi, math.pi * 1.5):
        m.rod(twist(a), [2.5] * 3, count=46, sides=9, sub=0, **RUSTY)
    for t in (-18, 0, 17):
        m.rod([at(t - 2.4), at(t - 1.6), at(t + 1.6), at(t + 2.4)], [4.8, 6.0, 6.0, 4.8], count=7, sides=8, sub=0, **IRON)
    finish(m, at, IRON)
    m.studs([at(-23.6, side, d) for side, d in ((-5, 4), (0, 6.4), (5, 4))], 1.5, **RUSTY)


def grip_rope(m, x, y, tools):
    at = along(x, y)
    m.rod([at(-22), at(20)], [3.4, 3.4], "wood", count=10, sides=12)
    for i in range(13):
        around(m, at, -17.5 + i * 2.85, 4.4, 1.6, "rope", 0.8, thick=1.6)
    m.rod([at(-18, 4, 3), at(-21, 10, 4), at(-16, 16, 4), at(-9, 14, 4), at(-12, 8, 6)], [1.6] * 3, "rope", count=26, sides=8, sub=0, thick=1.6)
    m.rod([at(14, -4, 4), at(10, -11, 5), at(2, -15, 4), at(-3, -19, 3)], [1.6, 1.6, 1.7], "rope", count=20, sides=8, sub=0, thick=1.6)
    for i in range(5):
        m.rod([at(-3, -19, 3), at(-7 - i % 2, -23 + i * 1.7, 2 + i % 3)], [0.8, 0.2], "rope", count=4, sides=5, sub=0, thick=0.6)
    finish(m, at, dict(colors="IRONS", rust=0.9))


def grip_thorn(m, x, y, tools):
    at = along(x, y)
    bark = dict(tint=(0.95, 0.78, 0.8), fuse="briar")
    for turn in (0, 2.1, 4.2):
        m.rod([at(-25 + 44 * k / 24, 2.9 * math.cos(turn + k * 0.33), 2.9 * math.sin(turn + k * 0.33)) for k in range(25)], [1.4, 2.5, 2.6, 2.7], "bark", count=40, sides=9, **bark)
    chance = random.Random(3)
    for i in range(15):
        t, a = -21 + i * 2.7, chance.uniform(-0.5, 0.5) + (0.2 if i % 2 else 2.9)
        c, s = math.cos(a), math.sin(a)
        m.rod([at(t, 3.6 * c, 3.0 + 3 * s), at(t + 1.2, 7.0 * c, 3.6 + 5 * s), at(t + 4.4, 10.5 * c, 3.6 + 6 * s)], [1.8, 1.15, 0.05], "horn", count=8, sides=7, wet=lambda q: q[:, 0] * 0 + 0.55)
    for t, side in ((-6, 2), (6, -2), (-15, 0)):
        p = at(t, side, 6)
        drip(m, *p, 9, 1.4)
    finish(m, at, dict(colors="IRONS", rust=0.8), False)


def grip_wax(m, x, y, tools):
    at = along(x, y)
    wax = dict(fuse="wax", tint=(1.0, 0.94, 0.82))
    m.rod([at(-20), at(-8), at(6), at(19)], [5.0, 4.5, 4.8, 5.2], "wax", count=16, sides=14, **wax)
    for t, side, long in ((15, -3.6, 15), (13, 0.5, 20), (16, 3.8, 13), (1, -3, 11), (-3, 3.6, 12)):
        px, py, d = at(t, side, 4.2)
        m.rod([(px, py, d), (px - 0.4, py + long * 0.6, d + 0.5), (px, py + long, d)], [1.7, 1.5, 2.5], "wax", count=10, sides=9, **wax)
    px, py, _ = at(-20)
    m.rod([at(-20), at(-24)], [6.6, 4.6], "wax", count=6, sides=14, **wax)
    around(m, at, 4, 5.4, 0.9, "robe", colors="CRIMSONS")
    lump(m, *at(3.5, 0, 6.4), (3.9, 3.9, 1.5), "wax", tint=(0.92, 0.16, 0.16))
    finish(m, at, BRASS, False)
    bx, by, _ = at(-25)
    m.rod([(bx, by, 0), (bx - 3, by - 1, 1)], [0.9, 0.7], "leather", count=4, sides=6, sub=0, tint=(0.3, 0.3, 0.3))
    flame(m, bx - 4, by + 2, 2, 14, lean=-0.2)


def grip_root(m, x, y, tools):
    at = along(x, y)
    bark = dict(fuse="root", tint=(1.25, 1.12, 0.95))
    for turn, r in ((0, 3.0), (2.2, 2.7), (4.3, 2.8)):
        m.rod([at(-20 + 40 * k / 20, 3.0 * math.cos(turn + k * 0.24), 2.6 * math.sin(turn + k * 0.24)) for k in range(21)], [r, r * 1.1, r * 1.25], "bark", count=34, sides=10, **bark)
    for points in ([(-18, 1, 1), (-25, 6, 3), (-27, 13, 2)], [(-18, -2, 1), (-26, -5, 3), (-25, -12, 2)], [(-19, 0, 2), (-27, 0, 4), (-33, 3, 3)], [(4, 3, 3), (8, 9, 5), (3, 14, 4)], [(-4, -3, 3), (-1, -10, 5), (5, -13, 4)]):
        m.rod([at(*p) for p in points], [2.4, 1.6, 0.2], "bark", count=11, sides=8, **bark)
    for t, side in ((8, -1), (-3, 1.5), (-13, -0.5)):
        lump(m, *at(t, side, 5.4), (1.9, 2.4, 1.3), "lit", colors="SAPS", glow=0.7)
    finish(m, at, dict(colors="IRONS", rust=1.1), False)


def grip_silver(m, x, y, tools):
    at = along(x, y)
    silver = dict(colors="STEELS", rust=0.0, tint=(1.04, 1.06, 1.12))
    m.rod([at(-20), at(-10), at(0), at(10), at(19)], [3.4, 4.5, 3.9, 4.5, 3.7], "leather", count=20, sides=14, tint=(0.34, 0.34, 0.5))
    for s in (1, -1):
        m.rod([at(-18 + 36 * k / 28, 5.0 * math.cos(s * k * 0.5), 5.0 * math.sin(s * k * 0.5)) for k in range(29)], [0.95] * 3, count=56, sides=7, sub=0, **silver)
    finish(m, at, silver, False)
    m.rod([at(-23), at(-21), at(-19)], [3, 5, 4], count=6, sides=14, **silver)
    m.rod([at(-28 + 7.2 * math.cos(a), 7.2 * math.sin(a), 1) for a in (math.radians(35 + 290 * k / 18) for k in range(19))], [0.2, 2.1, 2.9, 2.1, 0.2], count=34, sides=9, sub=0, **silver)
    lump(m, *at(-27.4, 0, 2), 2.5, "eye", color=(0.62, 0.76, 1.0), glow=0.45)


def grip_hair(m, x, y, tools):
    at = along(x, y)
    dark = dict(colors="PELTS", tint=(1.25, 0.95, 0.85))
    for k in range(3):  # a braid
        a = math.tau * k / 3
        m.rod([at(-18 + 37 * i / 30, 3.4 * math.sin(i * 0.62 + a), 2.2 + 2.3 * math.sin(2 * (i * 0.62 + a))) for i in range(31)], [3.0] * 3, "hair", count=56, sides=9, sub=0, **dark)
    chance = random.Random(6)
    for i in range(16):
        side = (i - 7.5) * 0.85
        m.rod([at(-16, side * 0.5, 2), at(-22, side * 1.3 + 2, 3 + i % 3), at(-31 + abs(side), side * 2.1 + 5 + chance.uniform(-1, 1), 2)], [1.4, 1.2, 0.1], "hair", count=10, sides=6, sub=0, **dark)
    for t, colors in ((-17, "CRIMSONS"), (-15, "CRIMSONS"), (16, "CRIMSONS"), (18, "CRIMSONS")):
        around(m, at, t, 5.0, 1.0, "robe", colors=colors)
    lump(m, *at(-1, 0.4, 7.0), (2.4, 2.4, 1.2), "skin", colors="SALLOW")
    for s in (-4, 3.4, 6.4):
        m.rod([at(6, s, 5), at(1, s * 2.0, 6), at(-3, s * 2.3 + 2, 4)], [0.7, 0.5, 0.1], "hair", count=8, sides=5, sub=0, **dark)
    finish(m, at, dict(colors="IRONS", rust=0.5), False)


GRIPS = {"Bone": grip_bone, "Iron": grip_iron, "Rope": grip_rope, "Thorn": grip_thorn, "Wax": grip_wax, "Root": grip_root, "Silver": grip_silver, "Hair": grip_hair}


# --- reactions: pages of the book -----------------------------------------------------------------------------------

def shatter(m, x, y, tools):
    """The frozen burst."""
    tools.skull(m, P(x - 3, y + 1, 4), (1, 0.10, 0.05), (0.02, 0.15, 1), 10.5, None, "frozen", eye=((0.5, 0.9, 1.0), 0.6), paint="ice", glow=0.12)
    for i, (a, far, r) in enumerate(((-100, 24, 3.4), (-64, 26, 4.0), (-28, 24, 3.4), (4, 26, 3.8), (38, 24, 3.2), (70, 23, 3.0), (118, 24, 3.4), (152, 23, 3.8), (186, 24, 3.2), (222, 25, 4.0))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        shard(m, (x - 2 + 11 * c, y + 1 + 11 * s, 1 + i % 3 * 3), (x + far * c, y + far * s, 5 + i % 2 * 6), r, glow=0.16)
    for line in ([(4, -12, 12), (0, -6, 15), (3, -1, 15.4), (-1, 4, 15)], [(0, -6, 15), (-7, -9, 13), (-10, -14, 9)]):
        m.rod([(x + a, y + b, d) for a, b, d in line], [0.9, 0.8, 0.5], "eye", count=12, sides=5, sub=0, color=(0.75, 0.96, 1.0), glow=0.65)


def firedamp(m, x, y, tools):
    """The cloud, when somebody brings a light."""
    for dx, dy, d, r in ((-13, 12, -5, 8), (13, 13, -5, 8), (-19, 3, -6, 6), (19, 4, -6, 6), (0, 17, -3, 8), (-9, 20, 0, 5), (10, 21, 0, 5)):
        lump(m, x + dx, y + dy, d, r, "lit", "cloud", colors="SAPS", glow=0.20, heat=lambda q: 0.72)
    lump(m, x, y + 3, 1, (13, 11, 8), "lit", "fire", colors="HOTS", glow=0.7, heat=lambda q: 0.9)
    for dx, dy, size, lean in ((-15, 8, 22, -0.9), (-9, 2, 27, -0.5), (0, 0, 26, 0.15), (9, 2, 28, 0.5), (15, 8, 22, 0.9), (-5, 12, 20, -0.2), (6, 12, 21, 0.3)):
        flame(m, x + dx, y + dy, 6, size, lean=lean)
    for dx, dy, d in ((-22, -12, 4), (21, -14, 4), (-13, -22, 5), (16, -22, 3), (23, -2, 5), (-23, 14, 4), (22, 17, 4)):
        lump(m, x + dx, y + dy, d, 1.5, "lit", colors="SAPS", glow=0.9, light=lambda q: 0.2)


def live_water(m, x, y, tools):
    """Nobody should stand in it."""
    edge = [(x + (23 + 2.4 * math.sin(3 * t + 1)) * math.cos(t), y + 15 + (9 + 1.2 * math.sin(5 * t)) * math.sin(t)) for t in (math.tau * k / 30 for k in range(30))]
    m.plate(edge, -3, 1.5, "lit", colors="COBALTS", glow=0.22, heat=lambda q: 0.7)
    for r, v in ((9, 12.6), (15, 13)):
        m.rod([(x + r * math.cos(t), y + v + 1 + 0.36 * r * math.sin(t), 2) for t in (math.tau * k / 24 for k in range(25))], [0.8] * 3, "lit", count=44, sides=6, sub=0, colors="ICES", glow=0.5)
    # The hand of somebody who did
    m.rod([(x + 1, y + 13, 3), (x, y + 2, 4), (x - 1, y - 4, 5)], [2.9, 2.3, 2.9], "bone", count=10, sides=10)
    for dx, tip, bend in ((-7, -14, -3), (-3.4, -19, -1), (0.6, -20, 1), (4.4, -16, 3)):
        m.rod([(x + dx * 0.5, y - 4, 5), (x + dx, y + tip * 0.55, 6), (x + dx * 1.2 + bend * 0.3, y + tip * 0.8, 7), (x + dx * 1.3 + bend, y + tip, 10)], [1.5, 1.5, 1.3, 0.7], "bone", count=12, sides=8)
    m.rod([(x + 2, y - 1, 5), (x + 8, y - 4, 7), (x + 10, y - 9, 9)], [1.5, 1.3, 0.6], "bone", count=8, sides=8)
    light = dict(color=(0.95, 0.95, 0.55), glow=0.75)
    bolt(m, [(x - 19, y - 24, 4), (x - 12, y - 15, 7), (x - 17, y - 9, 8), (x - 9, y + 0, 9), (x - 15, y + 5, 10), (x - 9, y + 13, 12)], 2.0, **light)
    bolt(m, [(x + 20, y - 24, 3), (x + 13, y - 14, 6), (x + 19, y - 7, 8), (x + 11, y + 2, 9), (x + 16, y + 7, 9), (x + 11, y + 14, 12)], 2.0, **light)
    bolt(m, [(x - 9, y, 9), (x - 3, y - 2, 11), (x + 1, y + 4, 11), (x + 5, y + 1, 11)], 1.0, **light)


def black_ice(m, x, y, tools):
    """The boot is still standing. He is not."""
    m.plate([(x + a, y + b) for a, b in ((-24, 12), (-15, 7), (4, 5), (20, 8), (25, 14), (17, 21), (-1, 24), (-18, 20))], -4, 2, "ice", tint=(0.34, 0.36, 0.52))
    for line in ([(-14, 9), (-4, 13), (2, 20)], [(-4, 13), (8, 11), (19, 15)], [(8, 11), (11, 6)]):
        m.rod([(x + a, y + b, 2.4) for a, b in line], [0.9, 0.8, 0.3], "lit", count=10, sides=6, sub=0, colors="ICES", glow=0.5)
    boot = dict(fuse="boot", tint=(1.1, 0.86, 0.74))
    m.rod([(x - 8, y - 22, 4), (x - 6, y - 10, 5), (x - 3, y - 1, 6)], [7.0, 6.2, 6.4], "leather", count=12, sides=14, **boot)
    m.rod([(x - 6, y + 1, 6), (x + 5, y - 2, 7), (x + 15, y - 9, 7), (x + 20, y - 14, 6)], [6.0, 5.4, 5.0, 3.0], "leather", count=14, sides=12, **boot)
    m.rod([(x - 8, y + 7, 6), (x + 6, y + 4, 7), (x + 17, y - 4, 7), (x + 23, y - 11, 6)], [2.2, 1.9, 1.9, 1.5], "wood", count=14, sides=8, tint=(0.5, 0.42, 0.4))
    for v in (-17, -6):
        m.rod([(x - 14 + (v + 17) * 0.25, y + v, 5), (x - 7 + (v + 17) * 0.25, y + v + 1, 12), (x - 0.5 + (v + 17) * 0.25, y + v, 5)], [1.3] * 3, count=12, sides=7, sub=0, **RUSTY)
    lump(m, x - 8.5, y - 23, 5, (5.6, 2.4, 5.2), "raw")
    m.bone((x - 8, y - 20, 5), (x - 11, y - 27, 6), 2.2)
    for a, b, r in (((-18, 14, 0), (-22, 0, 3), 3.4), ((-22, 15, 0), (-26, 6, 2), 2.4), ((19, 16, 0), (24, 3, 4), 3.0), ((14, 19, 1), (17, 9, 6), 2.2)):
        shard(m, (x + a[0], y + a[1], a[2]), (x + b[0], y + b[1], b[2]), r, tint=(0.6, 0.66, 0.9))


def feast(m, x, y, tools):
    """Bleeding things taste better."""
    for dx, dy, d, r in ((-4, 0, 2, 9), (5, 1, 2, 8.5), (0, 6, 3, 8), (1, -5, 2, 7)):
        lump(m, x + dx, y + dy, d, r, "raw", "meat")
    m.rod([(x - 2, y - 8, 4), (x + 1, y + 1, 11), (x + 5, y + 9, 9)], [1.3, 1.5, 0.5], "lit", count=14, sides=7, colors="BLOODLIGHT", glow=0.9)
    for s in (-1, 1):
        arch = [(x + 21 * math.cos(t), y + s * (4 + 15 * math.sin(t)), 1 + 5 * math.sin(t)) for t in (math.pi * k / 16 for k in range(17))]
        m.rod(arch, [3.0, 4.4, 5.0, 4.4, 3.0], "flesh", count=32, sides=11, fuse=f"gum{s}")
        for k in range(1, 9):
            t = math.pi * k / 9
            a, b = x + 19 * math.cos(t), y + s * (2.5 + 14 * math.sin(t))
            tall = (7, 9, 15, 9.5, 9.5, 15, 9, 7)[k - 1]
            m.rod([(a, b, 7), (a * 0.96 + x * 0.04, b - s * tall * 0.55, 11), (a * 0.90 + x * 0.10, b - s * tall, 11)], [2.5, 1.9, 0.1], "bone", count=9, sides=9)
    for dx, dy, long in ((-6, 9, 13), (3, 12, 13), (9, 7, 11)):
        drip(m, x + dx, y + dy, 11, long, 1.9)


def quartered(m, x, y, tools):
    """Each of them wanted a part."""
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        m.rod([(x + a * 6, y + b * 6, 3), (x + a * 12, y + b * 11, 4), (x + a * 16, y + b * 16, 3)], [5.0, 4.2, 3.2], "skin", count=10, sides=11, colors="SALLOW", fuse=f"limb{i}")
        lump(m, x + a * 5.4, y + b * 5.4, 4, (3.8, 3.8, 3.6), "raw")
        m.bone((x + a * 8, y + b * 8, 5), (x + a * 2.6, y + b * 2.9, 6.5), 1.8)
        lump(m, x + a * 18, y + b * 18, 3, (3.6, 3.6, 2.6), "skin", f"limb{i}", colors="SALLOW")
        for k in (-1, 0, 1):
            m.rod([(x + a * 18, y + b * 18, 3), (x + a * (22 + 0.8 * k), y + b * (22 - 1.6 * k), 4)], [1.3, 0.8], "skin", count=5, sides=7, colors="SALLOW", fuse=f"limb{i}")
        for k in (0, 1):
            t = 14.4 + k * 1.9
            m.rod([(x + a * t + 3.9 * math.cos(u) * 0.72 * a, y + b * t - 3.9 * math.cos(u) * 0.72 * b, 3 + 4.2 * math.sin(u)) for u in (math.tau * n / 12 for n in range(13))], [1.15] * 3, "rope", count=20, sides=7, sub=0, thick=1.15)
        m.rod([(x + a * 16, y + b * 15, 7), (x + a * 20, y + b * 11, 7), (x + a * 26, y + b * 12, 4)], [1.2] * 3, "rope", count=14, sides=7, sub=0, thick=1.2)
    lump(m, x, y, 0, (8, 8, 2.4), "gore")
    for a, b in ((0, -12), (12, 1), (1, 12), (-12, 0), (-8, -4), (7, 5)):
        m.rod([(x + a * 0.2, y + b * 0.2, 4), (x + a * 0.7, y + b * 0.7, 6), (x + a, y + b, 6)], [1.7, 1.0, 1.3], "gore", count=8, sides=7)


def gathered_harvest(m, x, y, tools):
    """Cut, bound, and not yet counted."""
    for i, (top, low) in enumerate(((-15, 9), (-9, 5), (-3, 2), (3, -2), (9, -5), (15, -9))):
        m.bone((x + top * 0.95 - 2, y - 16 - (i % 2) * 3, 2 + i % 3 * 2), (x + low * 0.9 - 2, y + 20 + (i % 2) * 2, 3 + (i + 1) % 3 * 2), 2.5, tint=(1.0, 0.96, 0.86))
    for dx, dy, size in ((-12, -15, 5.0), (7, -16, 5.4), (-3, -18, 5.8)):
        tools.skull(m, P(x + dx - 1, y + dy, 9), (1, dx * 0.03, 0.05), (0.02, dx * 0.02, 1), size, None, f"head{dx}", eye=((1.0, 0.25, 0.12), 0.5))
    for v in (1, 3.8, 6.6):
        m.rod([(x - 9, y + v, 3), (x - 2, y + v + 0.8, 11.4), (x + 5, y + v, 3)], [1.6] * 3, "rope", count=16, sides=8, sub=0, thick=1.6)
    # The sickle goes around all of it
    blade = [(x + 1 + 20 * math.cos(a), y - 1 + 20 * math.sin(a), 13) for a in (math.radians(100 - 215 * k / 22) for k in range(23))]
    m.rod(blade, [2.0, 3.0, 3.1, 2.6, 0.1], count=44, sides=8, flat=0.5, wet=lambda q: np.clip((q[:, 2] + y + 4) / 12, 0, 1), **STEEL)
    m.rod([(x - 2, y + 19, 13), (x - 10, y + 22, 13), (x - 20, y + 24, 12)], [2.0, 2.4, 2.8], "wood", count=9, sides=10)


def last_bell(m, x, y, tools):
    """Everything that was held back, at once."""
    m.hoop(x, y - 19, 4.0, 1.5, 0, **IRON)
    m.rod([(x, y - 16, 0), (x, y - 14, 0), (x, y - 6, 0), (x, y + 4, 0), (x, y + 10, 0), (x, y + 13, 0), (x, y + 14, 0)], [3, 7, 9.2, 10.8, 13.4, 16.0, 14], count=24, sides=26, colors="BRASSES", rust=0.3)
    for v, r in ((-11, 8.6), (8, 13)):
        m.rod([(x + r * math.cos(t), y + v, r * math.sin(t)) for t in (math.tau * k / 24 for k in range(25))], [0.9] * 3, count=40, sides=7, sub=0, **BRASS)
    m.rod([(x, y + 12, 2), (x + 1, y + 20, 3)], [1.8, 1.8], count=6, sides=9, **IRON)
    lump(m, x + 1, y + 20.5, 3, 4.0, "metal", **IRON)
    crack = [(2, 14, 14.6), (4, 7, 12), (0, 2, 11.4), (3, -4, 10.4), (1, -10, 9)]
    m.rod([(x + a, y + b, d) for a, b, d in crack], [1.7, 1.4, 1.3, 0.9, 0.2], "lit", count=20, sides=7, sub=0, colors="HOTS", glow=1.0, light=lambda q: 0.3)
    gold = dict(color=(1.0, 0.72, 0.24))
    for r, glow, thick in ((20, 0.6, 1.5), (25, 0.45, 1.1)):
        for start in (-38, 142):
            m.hoop(x, y + 2, r, thick, -1, start, start + 76, "eye", glow=glow, **gold)


def pinned(m, x, y, tools):
    """It stays where it is."""
    skin = dict(colors="LIVID", fuse="hand")
    m.rod([(x - 20, y + 20, 0), (x - 11, y + 11, 2), (x - 3, y + 3, 3)], [5.0, 4.6, 6.0], "skin", count=12, sides=12, **skin)
    lump(m, x + 1, y - 1, 3, (8.2, 8.2, 3.6), "skin", **skin)
    for p, q, r in (((-3, -8, 4), (-9, -15, 6), (-10, -22, 2)), ((2, -9, 4), (2, -18, 7), (4, -24, 2)), ((7, -6, 4), (13, -13, 7), (17, -18, 2)), ((8, 0, 4), (16, -3, 7), (22, -4, 2)), ((2, 7, 3), (9, 12, 6), (16, 11, 2))):
        m.rod([(x + a, y + b, d) for a, b, d in (p, q, r)], [2.9, 2.4, 1.4], "skin", count=11, sides=10, **skin)
        lump(m, x + r[0], y + r[1], r[2] + 1, 1.4, "horn")
    lump(m, x + 1, y - 1, 6.4, (3.4, 3.4, 1.4), "raw")
    m.rod([(x + 1, y - 1, 5), (x - 5, y - 6, 19), (x - 15, y - 15, 42)], [1.6, 1.6, 1.6], "wood", count=14, sides=9)
    for turn in (0, 1, 2):
        a = math.tau * turn / 3
        m.rod([(x - 9 + 2.4 * math.cos(a), y - 9 + 2.4 * math.sin(a), 28), (x - 12 + 5.4 * math.cos(a), y - 12 + 5.4 * math.sin(a), 35), (x - 15 + 4 * math.cos(a), y - 15 + 4 * math.sin(a), 42)], [0.8, 3.0, 1.0], "feather", count=9, sides=7, flat=0.45)
    # And a feather through the wrist
    m.rod([(x - 12, y + 12, 7), (x - 4, y + 19, 12), (x + 8, y + 22, 13)], [1.0, 4.4, 0.3], "feather", count=14, sides=9, flat=0.3)
    m.rod([(x - 14, y + 10, 5), (x - 4, y + 19, 13.6), (x + 7, y + 22, 13.6)], [1.1, 0.9, 0.3], "bone", count=12, sides=6, sub=0)
    for dx, dy, long in ((1, 2, 12), (-11, 13, 10), (5, 0, 8)):
        drip(m, x + dx, y + dy, 7, long, 1.6)


def obsession(m, x, y, tools):
    """Again. Again. AGAIN."""
    for dx, size, d in ((-17, 0.52, 0), (-4, 0.78, 3)):
        m.rod([(x + dx - 2 * size, y + 20, d), (x + dx - 4 * size, y + 8 - 4 * size, d + 2), (x + dx + 2 * size, y + 2 - 14 * size, d + 3), (x + dx + 9 * size, y + 4 - 24 * size, d + 2)], [5.6 * size, 7.0 * size, 4.6 * size, 0.1], "bone", count=18, sides=12)
        lump(m, x + dx - 1, y + 20, d + 1, (6.6 * size, 4, 6 * size), "flesh", "gum")
    m.rod([(x + 9, y + 20, 5), (x + 7, y + 4, 8), (x + 12, y - 12, 9), (x + 22, y - 25, 7)], [7.4, 9.4, 6.4, 0.1], "lit", count=24, sides=14, colors="BLOODLIGHT", glow=0.85, light=lambda q: 0.10)
    lump(m, x + 9, y + 20, 6, (9, 4.6, 7.6), "flesh", "gum")
    for line in ([(4, 14), (7, 4), (6, -4)], [(13, 12), (11, 2), (15, -8)]):
        m.rod([(x + a, y + b, 17.4 - abs(b - 4) * 0.22) for a, b in line], [1.1, 0.9, 0.2], "lit", count=14, sides=6, sub=0, colors="HOTS", glow=1.0, light=lambda q: 0.3)
    for dx, long in ((-16, 5), (-3, 6), (6, 6), (13, 5)):
        drip(m, x + dx, y + 21, 7, long, 1.6)


REACTIONS = {"Shatter": shatter, "Firedamp": firedamp, "LiveWater": live_water, "BlackIce": black_ice, "Feast": feast, "Quartered": quartered, "GatheredHarvest": gathered_harvest, "LastBell": last_bell, "Pinned": pinned, "Obsession": obsession}

# Name of the scene and how its sprites begin: the drawings in their order. The trophies get a large picture beside the small one.
SCENES = {"Pieces": ("piece_", PIECES), "Spoils": ("piece_", TROPHIES), "Hearts": ("heart_", HEARTS), "Grips": ("grip_", GRIPS), "Reactions": ("reaction_", REACTIONS)}


def tools_with(little_skull):
    """What the builders of trophies.py ask for. little_skull comes from heroes.py."""
    def skull(m, at, forward, up, size, bone, fuse, eye=None, paint=None, **look):
        first = len(m.parts)
        little_skull(m, at, forward, up, size, bone, fuse, **look)
        for part in m.parts[first:]:
            if paint and part["paint"] == "bone":
                part["paint"] = paint
        if eye:
            for side in (-1, 1):
                m.add(ball(size * 0.17, size * 0.17, size * 0.17, 8, 6), "eye", (at[0] + size * 0.86, at[1] + side * size * 0.34, at[2] - size * 0.04), sub=0, color=eye[0], glow=eye[1])
    return types.SimpleNamespace(P=P, gem=gem, skull=skull)
