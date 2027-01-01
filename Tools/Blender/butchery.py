"""What is left of enemies: wet, torn and with the bone in it. armoury.py turns these into models.

Names, sizes and the pivot in the middle are those of kit.gore(), which they replace, because RPGGoreField.cpp throws them through the
air by the hundred. 150 to 500 triangles each and one small texture for all. Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from brood import put
from rpg_mesh import ball
from sculpted import fbm, ridge, step


def fitted(m, size):
    """Into the box that the old piece filled, its middle at the origin."""
    points = np.array([v for part in m.parts for v in part["verts"]])
    low, high = points.min(axis=0), points.max(axis=0)
    middle, scale = (low + high) / 2, np.array(size) / (high - low)
    move = lambda p: tuple(float(c) for c in (np.array(p) - middle) * scale)
    for part in m.parts:
        part["verts"] = [move(v) for v in part["verts"]]
        part["path"] = [move(p) for p in part["path"]] if part["path"] else None
    m.presses = [(move(p), radius, depth, way, only) for p, radius, depth, way, only in m.presses]


def lump(m, at, size, paint="raw", fuse="meat", **look):
    m.add(ball(*(size if isinstance(size, tuple) else (size,) * 3), 12, 8), paint, at, fuse=fuse, **look)


def tatters(m, roots, seed, long=7, fuse="meat", width=2.3):
    """Torn ends: blunt wet strips that hang from where something was pulled off."""
    chance = random.Random(seed)
    for at, way in roots:
        at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
        aside = np.array([chance.uniform(-1, 1) for _ in range(3)])
        length = long * chance.uniform(0.75, 1.2)
        put(m, [tuple(at - way * 2.5), tuple(at + way * length * 0.5 + aside), tuple(at + way * length * 0.85 + aside * 2.4)], [width * 1.1, width, width * 0.8], "raw", None, count=6, sides=7, flat=0.55, fuse=fuse)


BONE = dict(detail=0.4)


def skull(m):
    """Half of the face is still on it. The neck was not cut, it was torn."""
    bone = dict(fuse="head", sub=2, **BONE)
    ragged = lambda q: 3.6 * fbm(q, 6, 2, 92)
    edge = lambda q: (q[:, 2] - 13) * 0.8 + (q[:, 1] - 1) * 0.9 + ragged(q)
    scalp = lambda q: step(-0.6, 0.6, edge(q)) * (q[:, 2] > 2)
    hair = lambda q: step(2.6, 3.8, edge(q) + 1.5 * fbm(q, 2.5, 2, 86)) * (q[:, 2] > 2)
    locks = lambda q: hair(q) * step(0.35, 0.75, ridge(q * np.array([0.5, 1, 0.14], np.float32), 1.9, 85, 1))
    crack = lambda q: step(0.93, 0.985, ridge(q, 15, 84, 1)) * (1 - scalp(q)) * (q[:, 2] > 4)
    cheek = lambda q: step(-0.6, 0.6, q[:, 1] - 4.6 + 0.6 * ragged(q)) * step(5, 2, q[:, 2] + 0.5 * ragged(q)) * step(-15, -12, q[:, 0])
    holes = lambda q: np.maximum.reduce([step(4.9, 3.9, np.hypot(q[:, 1] - 5.4, q[:, 2] - 3.6)), step(4.9, 3.9, np.hypot(q[:, 1] + 5.4, q[:, 2] - 3.6)), step(2.6, 1.9, np.hypot(q[:, 1] * 1.2, q[:, 2] + 3.4))]) * (q[:, 0] < -8)
    gums = lambda q: step(1.5, 1.0, np.abs(q[:, 2] + 9.4)) * (q[:, 0] < -9) * (np.abs(q[:, 1]) < 6.4)
    torn = dict(carve=[(scalp, 0.8), (hair, 0.5), (locks, 0.35), (cheek, 0.9), (holes, -1.2), (crack, -0.8)], marks=[(holes, "SOOTS", -0.45, dict(rough=0.5)), (gums, "SOOTS", -0.4), (crack, "GORE", -0.3), (scalp, "RAWMEAT", -0.22, dict(rough=0.2)), (hair, "TIMBER", -0.26, dict(rough=0.5)), (locks, "TIMBER", -0.10, dict(rough=0.35)), (cheek, "RAWMEAT", -0.14, dict(rough=0.14))], wet=lambda q: 0.8 * step(4, -14, q[:, 2] + ragged(q)))
    m.add(ball(14.8, 12.2, 12.8, 16, 12), "bone", (2, 0, 8), **bone, **torn)
    m.add(ball(7.6, 7.6, 7.6, 12, 9), "bone", (-8.4, 0, -3.6), **bone, **torn)
    put(m, [(-3, 8.8, -5), (-10.5, 6.4, -12), (-15, 0, -13.4), (-10.5, -6.4, -12), (-3, -8.8, -5)], [2.0, 2.7, 3.1, 2.7, 2.0], "bone", None, count=11, sides=7, fuse="head", **BONE, **torn)
    for y in (5.4, -5.4):
        m.press((-13.4, y, 3.6), 5.0, 5.2, (1, 0, 0), "head")
    for y in (-4.4, -1.5, 1.4, 4.3):
        m.add(ball(1.2, 1.3, 1.7, 7, 5), "bone", (-16.0 + 0.1 * y * y, y, -8.0), sub=0, share=0.5)
    # One eye still looks
    m.add(ball(3.3, 3.3, 3.3, 12, 9), "eye", (-12.0, 5.4, 3.4), sub=1, share=0.9, color=(0.72, 0.66, 0.54), glow=0.0,
          marks=[(lambda q: step(1.9, 1.3, np.hypot(q[:, 1] - 5.8, q[:, 2] - 2.8)), "SOOTS", -0.4), (lambda q: 0.7 * step(0.6, 0.9, ridge(q, 2.2, 93)), "RAWMEAT", 0.0)])
    put(m, [(3, 0, 0), (5, 0, -12), (6, 0, -23)], [6.0, 5.2, 4.2], "raw", None, count=8, sides=9, fuse="head")
    put(m, [(6, 0, -14), (6.6, 0, -25), (7, 0, -31)], [2.8, 2.5, 3.0], "bone", None, count=7, sides=8, **BONE, wet=lambda q: 0.5 + 0 * q[:, 0])
    tatters(m, [((4, 3.4, -19), (0.1, 0.5, -1)), ((2, -3.2, -18), (-0.3, -0.6, -1)), ((8.6, 1, -20), (0.8, 0.2, -1))], 4, 7, "head")
    fitted(m, (35.1, 27.0, 48.1))


def ribs(m):
    bloody = lambda q: 0.18 + 0.5 * fbm(q, 9, 2, 91) + 0.35 * step(0, 6, q[:, 0])
    put(m, [(3, 0, -28), (6, 0, -10), (5, 0, 10), (1, 0, 30)], [3.2, 3.9, 3.7, 2.6], "bone", None, count=16, sides=8, share=1.2, carve=[(lambda q: np.sin(q[:, 2] * 0.95) > 0.3, 0.9)], wet=bloody, **BONE)
    for i in range(6):
        z, reach = -17 + i * 8, 19.5 - abs(i - 2.4) * 2.4
        for side in (-1, 1):
            broken = (i, side) in ((4, 1), (1, -1))
            path = [(4, 0, z), (4.5, side * reach * 0.8, z + 1.5), (-7, side * reach, z - 2.5), (-19, side * reach * 0.66, z - 6)][:3 if broken else 4]
            put(m, path, [2.1, 2.5, 2.3, 1.6] if not broken else [2.1, 2.3, 1.1], "bone", None, count=9 if not broken else 6, sides=6, wet=bloody, **BONE)
    # Meat that stayed on the back, and a lung nobody needs any more
    for y, z, s in ((9, -7, 1.0), (-9, 5, 1.1), (5, 17, 0.8), (-4, -21, 0.8)):
        lump(m, (3.0, y, z), (3.6 * s, 8.0 * s, 7.0 * s))
    m.add(ball(5.0, 6.4, 11.0, 12, 9), "bowel", (-4.2, 5.4, 3), fuse="lung", wet=lambda q: 0.3 + 0.5 * fbm(q, 6, 2, 90))
    lump(m, (-5.5, -5.0, -3), (4.6, 4.8, 5.8), "gore", "heart", dark=0.7)
    tatters(m, [((3, 7, -13), (0, 0.4, -1)), ((3, -6, -25), (0.1, -0.3, -1))], 6, 8)
    fitted(m, (31.0, 39.3, 58.9))


def bone(m):
    """A thigh, gnawed by nobody we know."""
    wet = lambda q: step(6, -12, q[:, 2] + 4 * fbm(q, 5, 2, 94))
    put(m, [(0, 0, -18), (0.6, 0, -8), (0.8, 0, 8), (0, 0, 20)], [3.0, 2.5, 2.5, 3.1], "bone", None, count=12, sides=9, fuse="bone", share=1.2, wet=wet, **BONE)
    for x, y, z, r in ((0, 3.0, 23, 3.9), (0, -3.0, 22.4, 3.7), (1.6, 0, 19, 3.3), (0, 2.6, -19, 3.4), (0, -2.4, -19, 3.4)):
        m.add(ball(r, r, r * 1.05, 10, 8), "bone", (x, y, z), fuse="bone", wet=wet, **BONE)
    put(m, [(0.4, 1.2, 2), (1.6, 1.4, -8), (1.0, 0.6, -18)], [1.4, 4.6, 4.2], "raw", None, count=8, sides=9, fuse="meat")
    put(m, [(-1.0, -2, -4), (-2.0, -1.6, -11), (-1.0, -0.6, -19)], [1.2, 3.8, 3.4], "raw", None, count=8, sides=9, fuse="meat")
    tatters(m, [((1, 2, -19), (0.3, 0.3, -1)), ((-1.4, -2, -18), (-0.3, -0.4, -1))], 2, 9, width=1.9)
    fitted(m, (13.1, 13.6, 56.3))


def meat(m):
    """A cut from the thigh: bundles of muscle, skin and fat on one side, the bone in the middle."""
    for i, (y, z, r, a, b) in enumerate(((-7.0, 0.4, 4.9, -11, 12), (0.4, -2.6, 5.4, -13, 10), (7.2, -0.6, 4.7, -9, 13), (-3.2, 4.2, 4.5, -12, 9), (4.4, 4.0, 4.6, -10, 11))):
        put(m, [(a, y * 0.86, z), ((a + b) / 2, y * 1.06, z + 0.8), (b, y * 0.9, z - 0.4)], [r * 0.74, r, r * 0.66], "raw", None, count=9, sides=9, fuse="meat")
    hide = lambda q: step(0.0, 1.2, q[:, 2] - 7.0 + 1.6 * fbm(q, 6, 2, 96))
    fat = lambda q: step(0.0, 1.0, q[:, 2] - 5.6 + 1.6 * fbm(q, 6, 2, 96))
    m.add(ball(9.4, 9.6, 2.8, 14, 8), "hide", (0.4, 0.8, 6.8), fuse="meat", colors="SKINS", detail=0.5, marks=[(lambda q: 1 - hide(q), "EGGS", -0.04, dict(rough=0.3)), (lambda q: 1 - fat(q), "RAWMEAT", -0.15, dict(rough=0.15))], wet=lambda q: 0.9 * step(0.1, 0.4, fbm(q, 7, 2, 89)))
    put(m, [(-15, 1, -0.4), (-4, 0.5, 0)], [3.1, 2.8], "bone", None, count=6, sides=9, share=1.1, marks=[(lambda q: step(1.9, 1.2, np.hypot(q[:, 1] - 0.9, q[:, 2] + 0.4)) * (q[:, 0] < -11), "GORE", -0.1)], **BONE)
    tatters(m, [((10, -6, 0), (1, -0.5, -0.3)), ((11, 5, -1), (1, 0.4, -0.4)), ((-8, 7, -1), (-1, 0.5, -0.4))], 9, 5.5)
    fitted(m, (28.6, 25.9, 21.4))


def guts(m):
    """One long loop over itself. Everybody has more of it than one thinks."""
    count, points = 22, []
    for i in range(count):
        t = math.tau * i / (count - 1) * 0.94 + 0.3
        points.append((12.6 * math.sin(2 * t), 10.6 * math.sin(3 * t + 0.5), 3.6 * math.sin(5 * t + 1.0)))
    points += [(points[-1][0] + 4, points[-1][1] + 5, -3.5), (points[-1][0] + 1, points[-1][1] + 9, -4.5)]
    put(m, points, [1.6] + [3.5, 2.8, 3.3, 3.5, 2.6] * 4 + [3.2, 2.3, 1.2], "bowel", None, count=64, sides=9, sub=1, share=1.5, wet=lambda q: 0.12 + 0.55 * fbm(q, 7, 2, 98) + 0.35 * step(1, -5, q[:, 2]))
    lump(m, (0, 0, -2.4), (7.0, 6.0, 3.4), "raw", "liver", tint=(0.6, 0.42, 0.5))
    fitted(m, (32.5, 29.2, 16.7))


def arm(m):
    """From above the elbow, with a bit of sleeve. The hand has not been told yet."""
    bruised = [(lambda q: 0.55 * step(0.05, 0.35, fbm(q, 9, 2, 88)), "BRUISED", 0.0), (lambda q: 0.8 * step(22, 30, q[:, 2]), "BRUISED", 0.06)]
    look = dict(fuse="arm", colors="SKINS", marks=bruised, wet=lambda q: 0.9 * step(0.12, 0.42, fbm(q, 8, 3, 87)) + 0.5 * step(8, 0, q[:, 2]))
    put(m, [(0, 0, -6), (0.4, 0, 5), (0.2, 0, 14), (1.0, 0, 24)], [5.8, 5.9, 5.0, 3.2], "hide", None, count=12, sides=10, **look)
    m.add(ball(5.0, 3.1, 5.4, 12, 9), "hide", (1.2, 0, 27.5), **look)
    for i in range(4):
        x, bend, long = -2.8 + i * 2.7, 0.7 + 0.28 * i, (8.6, 9.6, 9.0, 7.2)[i]
        put(m, [(x, 0, 30), (x * 1.25, -0.8 * bend, 30 + long * 0.55), (x * 1.3, -4.0 * bend, 30 + long * 0.9), (x * 1.25, -6.6 * bend, 30 + long * 0.72)], [1.75, 1.7, 1.55, 1.25], "hide", None, count=8, sides=7, **look)
    put(m, [(4.2, 0, 25), (7.4, -1.6, 29), (8.0, -4.0, 32)], [1.9, 1.75, 1.3], "hide", None, count=6, sides=7, **look)
    put(m, [(0, 0, -7), (0.2, 0, 0), (0.3, 0, 6)], [7.0, 7.2, 6.6], "cloth", None, count=7, sides=12, colors="SHROUDS", share=0.9, wet=lambda q: step(4, -10, q[:, 2] + 5 * fbm(q, 6, 2, 99)))
    lump(m, (0, 0, -9), (6.3, 5.9, 4.4), fuse="stump")
    put(m, [(0.4, 0, -6), (0, 0.4, -15), (0.4, 0.2, -20)], [2.7, 2.5, 2.1], "bone", None, count=8, sides=8, share=1.2, wet=lambda q: 0.25 + 0.5 * fbm(q, 4, 2, 100), **BONE)
    tatters(m, [((3, 1, -10), (0.4, 0.2, -1)), ((-3, -2, -10), (-0.4, -0.3, -1))], 5, 7, "stump")
    fitted(m, (18.0, 16.8, 61.3))


GORE = {f"SM_Gore_{name}": (builder, triangles, False) for name, (builder, triangles) in dict(Skull=(skull, 455), Ribs=(ribs, 500), Bone=(bone, 190), Meat=(meat, 260), Guts=(guts, 440), Arm=(arm, 420)).items()}
