"""The anvil of the crafting screen and its hammer. armoury.py turns them into models.

The anvil stands on Z = 0 and looks towards -X, as all props do. Its face is level at FACE, runs along Y and is long enough for a greatsword.
The hammer is held like a weapon: grip at the origin, head along +X, and it strikes towards -Y. Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from arms import BRASS, DARK, RUSTY, STEEL, band, lines, nails, plate, warp
from brood import put
from heroes import candle, little_skull, wraps
from oathbound import rim
from rpg_mesh import ball, box, cylinder
from sculpted import fbm, step

# Height of the worn face
FACE = 74.0


def anvil(m):
    """Somebody has prayed on it, and something has begun to grow up around it."""
    chance = random.Random(5)
    # The stump
    for z, r, tall in ((16, 30, 34),):
        m.add(cylinder(r, tall, r * 0.92, 20, 0.05), "bark", (0, 0, z - tall / 2), fuse="stump", sub=1, share=1.0, path=[(0, 0, 0), (0, 0, 40)])
    for i in range(7):
        a = math.tau * i / 7 + 0.3
        c, s, long = math.cos(a), math.sin(a), chance.uniform(41, 52)
        put(m, [(24 * c, 24 * s, 14), (33 * c, 33 * s, 6), (long * c, long * s, 0.5)], [7, 5.6, 1.2], "bark", None, count=8, sides=8, fuse="stump", sub=1)
    for z, r in ((10.5, 31.6), (26, 30.2)):
        ring = [(r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 40 for i in range(41))]
        for up in (-2.0, 0, 2.0):
            rim(m, [(x, y, z + up) for x, y in ring[:-1]], 1.5, None, closed=True, count=64, share=0.6, **RUSTY)
        nails(m, [((r + 1.4) * math.cos(a), (r + 1.4) * math.sin(a), z) for a in (math.tau * (i + 0.5) / 10 for i in range(10))], 1.9, colors="IRONS", rust=0.3)
    # The iron: four feet like paws, a waist, and a body as long as a coffin
    black = dict(paint="metal", fuse="anvil", sub=1, colors="SOOTS", rust=0.35)
    m.add(box(40, 58, 8, 0.12), at=(0, 0, 37), **black)
    for x in (-18, 18):
        for y in (-29, 29):
            m.add(ball(8, 9, 6.5, 12, 8), at=(x, y, 37), **black)
            for k in (-1, 0, 1):
                put(m, [(x * 1.2, y * 1.1 + k * 4, 38), (x * 1.55, y * 1.18 + k * 5, 35.5), (x * 1.72, y * 1.2 + k * 5.4, 32)], [2.9, 2.4, 0.4], "bone", None, count=7, sides=7, share=0.4, tint=(0.5, 0.45, 0.45))
    m.add(box(22, 34, 20, 0.10), at=(0, 0, 49), **black)
    m.add(box(27, 76, 7, 0.10), at=(0, -2, 60), **black)
    m.add(box(33, 112, 9, 0.06), at=(0, -2, 67), share=1.4, **black)
    put(m, [(0, 50, 66), (0, 64, 66.6), (0, 78, 69.5), (0, 90, 75)], [12, 9.6, 5.6, 0.4], bone=None, count=14, sides=14, share=1.2, **black)
    # The face, worn bright, with a gutter all around and a spout in front
    gutter = lines([(-11.9, -52), (-11.9, 47), (11.9, 47), (11.9, -52), (-11.9, -52)], [(-11.9, -30), (-20, -30)], width=2.3)
    ends = lines([(-11.9, 47), (11.9, 47)], [(11.9, -52), (-11.9, -52)], [(-11.9, -30), (-20, -30)], width=2.3)
    top = lambda where: lambda q: where(q) * (q[:, 2] > FACE - 3.6)
    struck = lambda q: 0.9 * step(-0.15, 0.2, fbm(q, 12, 3, 71) + 0.35 * step(50, 15, np.abs(q[:, 1] + 2))) * (q[:, 2] > FACE - 1)
    hole = lambda q: step(3.0, 2.4, np.maximum(np.abs(q[:, 0] - 4), np.abs(q[:, 1] + 44)))
    across = [(0, 0.7), (0.03, 1), (0.06, 1), (0.085, 0.3), (0.155, 0.3), (0.18, 1), *((0.18 + 0.08 * i, 1) for i in range(1, 8)), (0.82, 1), (0.845, 0.3), (0.915, 0.3), (0.94, 1), (0.97, 1), (1, 0.7)]
    m.add(warp(plate([(-56.5, -14.6, 14.6), (-55.5, -15.8, 15.8), (51.5, -15.8, 15.8), (52.5, -14.6, 14.6)], 2.6, across, 1.5), lambda x, y, z: (y, x, FACE - 2.6 + z)), "metal", share=2.4, colors="STEELS", rust=0.2,
          carve=[(top(ends), -1.6), (top(hole), -2.6)], marks=[(struck, "STEELS", 0.20, dict(metal=0.55, rough=0.34)), (top(gutter), "GORE", 0.04, dict(rough=0.08)), (top(hole), "SOOTS", -0.5)],
          wet=lambda q: 0.75 * step(17, 5, np.hypot(q[:, 0] + 8, q[:, 1] + 28)))
    # What runs off
    put(m, [(-14, -30, FACE - 1.0), (-18.4, -30, FACE - 2.2), (-19, -30, 66), (-17.6, -30.6, 61)], [1.9, 2.1, 1.8, 1.5], "gore", None, count=12, sides=8, share=0.5)
    put(m, [(-18.6, -30, 64), (-19.2, -30.2, 54), (-19.4, -30, 44)], [1.5, 0.9, 1.7], "gore", None, count=9, sides=7, share=0.4)
    for y, low in ((-22, 62), (-38, 59), (4, 64), (30, 60)):
        put(m, [(-16.4, y, FACE - 1.4), (-17.4, y, FACE - 4), (-17.2, y, low)], [1.4, 1.3, 1.8], "gore", None, count=7, sides=7, share=0.3)
    m.blood((-22, -30, 40), 15, 1.0)
    m.blood((-30, -26, 18), 14, 0.9)
    # Teeth: a jaw below the face, and a row of them around the foot
    gums = dict(paint="flesh", fuse="gums", sub=1)
    for x in (-1, 1):
        put(m, [(x * 14.5, -40, 61), (x * 15.8, -20, 60.4), (x * 15.8, 16, 60.4), (x * 14.5, 36, 61)], [2.2, 3.1, 3.1, 2.2], bone=None, count=18, sides=8, share=0.7, **gums)
        for i in range(13):
            y = -37 + i * 5.9
            long = (11.5 if i % 3 == 1 else 7.5) * chance.uniform(0.85, 1.15)
            put(m, [(x * 15.8, y, 61), (x * 17.2, y, 58), (x * 16.2, y + chance.uniform(-0.8, 0.8), 59 - long)], [2.5, 2.3, 0.25], "bone", None, count=6, sides=7, share=0.45)
    for i in range(18):
        a = math.tau * i / 18 + chance.uniform(-0.06, 0.06)
        c, s, tall = math.cos(a), math.sin(a), chance.uniform(7, 14)
        put(m, [(28 * c, 28 * s, 30), (29.5 * c, 29.5 * s, 35), (25.5 * c, 25.5 * s, 34 + tall)], [3.1, 2.6, 0.3], "bone", None, count=6, sides=7, share=0.4, tint=(1.0, 0.92, 0.8))
        m.add(ball(3.0, 3.6, 2.4, 8, 6), at=(28 * c, 28 * s, 31.5), share=0.3, **gums)
    # Fingers that hold on to the heel, from below
    for i in range(5):
        x = -11.5 + i * 5.4
        put(m, [(x, -50, 59), (x, -60, 61), (x, -63.4, 68), (x, -61, 75.6), (x, -53 - i % 2 * 2, 76)], [1.9, 2.1, 1.9, 1.9, 1.0], "bone", None, count=16, sides=7, share=0.5)
        for p in ((x, -61, 62.4), (x, -62, 74)):
            m.add(ball(2.5, 2.5, 2.5, 8, 6), "bone", p, sub=1, share=0.25)
    # The saint of the place, in the waist
    little_skull(m, (-14, 0, 49), (-1, 0, 0.05), (0, 0, 1), 7.2, None, "saint")
    for x, y, z, tall, r in ((-24, 20, 33, 13, 3.3), (-27, 13, 32, 8, 2.8), (-22, -18, 33, 9, 3.0)):
        candle(m, (x, y, z), tall, r, None, int(tall))


def hammer(m):
    """Black iron, a molar for a head, and the hand that had it before."""
    put(m, [(-22, 0, 0), (0, 0, 0), (40, 0, 0)], [2.3, 2.2, 2.6], "wood", None, count=16, sides=10, share=0.9)
    wraps(m, (-14, 0, 0), (12, 0, 0), 2.3, 2.3, 9, None, 0.9, "robe", colors="CRIMSONS", share=0.6)
    band(m, -21, 2.9, 1.5, **DARK)
    iron = dict(paint="metal", fuse="head", sub=1, colors="SOOTS", rust=0.3)
    m.add(box(15, 20, 14, 0.14), at=(40, 0, 0), share=1.2, **iron)
    m.add(box(17, 7, 16, 0.14), at=(40, -11, 0), **iron)
    # Struck bright on one side, four roots of a tooth on the other
    m.add(box(17.5, 2.6, 16.5, 0.14), "metal", (40, -15.4, 0), sub=0, bevel=0.9, share=0.8, **{**STEEL, "rust": 0.1}, wet=lambda q: step(-0.1, 0.3, fbm(q, 6, 2, 77)) * 0.9)
    tooth = dict(paint="bone", fuse="tooth", sub=1, tint=(1.0, 0.9, 0.74))
    m.add(ball(9, 7, 8, 14, 10), at=(40, 11, 0), **tooth)
    for x in (-1, 1):
        for z in (-1, 1):
            put(m, [(40 + x * 4, 12, z * 3.6), (40 + x * 6, 20, z * 5), (40 + x * 4.4, 28 + x, z * 4)], [4.2, 3.0, 0.5], bone=None, count=8, sides=8, **tooth)
    for y in (-5, 5):
        rim(m, [(40 + 8.6 * a, y, 8.0 * b) for a, b in ((-1, -1), (0, -1.06), (1, -1), (1.06, 0), (1, 1), (0, 1.06), (-1, 1), (-1.06, 0))], 1.5, None, closed=True, count=32, share=0.7, **RUSTY)
    m.add(ball(3, 3.4, 3.4, 10, 7), "metal", (49, 0, 0), sub=1, share=0.4, **BRASS)
    for i in range(4):
        z = -4.8 + i * 3.2
        put(m, [(26, -2.4, z * 0.5), (32, -5, z), (35, -11, z + 0.4), (33, -14, z + 0.6)], [1.3, 1.5, 1.3, 0.8], "bone", None, count=10, sides=7, share=0.4)
    m.blood((40, -15, 2), 9, 1.0)


FORGE = {"SM_Forge_Anvil": (anvil, 8000, False), "SM_Forge_Hammer": (hammer, 1600, True)}
