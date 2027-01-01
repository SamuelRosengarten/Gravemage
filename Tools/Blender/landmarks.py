"""What the player walks up to in the open world: the watchfire, the chest and the shrine. armoury.py turns these into models.

RPGLandmarkComponent.cpp puts them up and adds flames and light. They look towards -X, where the camera is, and stand on Z = 0.
Each has to be known at a glance from 20 m above: a bowl on three claws, a mouth full of gold, somebody in stone who holds something out.
Centimetres. No bpy here.
"""

import math
import random

import numpy as np

import butchery
from brood import hand, put
from heroes import candle
from rpg_mesh import ball, box, cylinder, lathe, rock
from sculpted import Sculpted, fbm, ridge, step
from wanderer_folk import coin, loft

IRON = dict(sub=1, rust=0.6)
MARBLE = (0.50, 0.52, 0.64)


def head(m, at, name):
    """One of the skulls of butchery.py, with what is still on it."""
    import armoury  # here, because it reads this file too
    one = Sculpted(name)
    butchery.skull(one)
    for part in one.parts:
        part = armoury.shifted(part, at)
        part["fuse"] = part["fuse"] and f"{name} {part['fuse']}"
        m.parts.append(part)


def watchfire(m):
    """Somebody hung it with those who let it go out."""
    rng = random.Random(5)
    for i in range(3):
        a = math.radians(120 * i + 180)
        c, s = math.cos(a), math.sin(a)
        put(m, [(c * 47, s * 47, 1), (c * 40, s * 40, 9), (c * 20, s * 20, 30), (c * 24, s * 24, 52), (c * 47, s * 47, 78), (c * 55, s * 55, 104), (c * 46, s * 46, 122)], [1.6, 4.6, 4.4, 4.4, 4.0, 3.0, 0.4], "metal", None, count=20, sides=8, share=1.2, **IRON)
        for turn in (-0.5, 0.5):  # claws
            d = a + turn
            put(m, [(c * 41, s * 41, 7), (c * 41 + math.cos(d) * 9, s * 41 + math.sin(d) * 9, 6), (c * 41 + math.cos(d) * 15, s * 41 + math.sin(d) * 15, 0.5)], [3.0, 2.4, 0.4], "metal", None, count=6, sides=6, **IRON)
    m.add(lathe([(0, 52), (16, 53), (33, 62), (43, 76), (46, 88), (49, 89), (49, 93), (43, 93), (38, 80), (28, 70), (0, 66)], 26), "metal", sub=1, rust=0.75, share=1.5)
    put(m, [(48.5 * math.cos(a), 48.5 * math.sin(a), 92) for a in (math.tau * k / 24 for k in range(25))], [3.6] * 3, "metal", None, count=40, sides=8, sub=0, rust=0.25, colors="BRASSES")
    for i in range(12):
        a = math.radians(30 * i + 15)
        c, s = math.cos(a), math.sin(a)
        put(m, [(c * 50, s * 50, 90), (c * 55, s * 55, 98), (c * 53, s * 53, 109 + 4 * (i % 2))], [2.6, 1.9, 0.3], "metal", None, count=6, sides=6, **IRON)
    # Ash, and what did not burn
    m.add(ball(41, 41, 12, 20, 8), "bark", (0, 0, 79), sub=2, colors="SOOTS", tint=(0.62, 0.56, 0.58), share=0.9)
    for i in range(7):
        a = math.tau * i / 7 + rng.uniform(-0.2, 0.2)
        c, s = math.cos(a), math.sin(a)
        put(m, [(c * 35, s * 35, 86), (c * 16, s * 16, 100 + rng.uniform(-2, 3)), (-c * 6, -s * 6, 114 + rng.uniform(-4, 8))], [6.0, 5.6, 4.4], "bark", None, count=10, sides=8, sub=1, colors="BARKS", tint=(0.34, 0.29, 0.30), share=1.1)
    for i in range(5):
        a = math.tau * i / 5 + 0.5
        put(m, [(math.cos(a) * 30, math.sin(a) * 30, 88), (math.cos(a + 0.25) * 25, math.sin(a + 0.25) * 25, 101), (math.cos(a + 0.5) * 12, math.sin(a + 0.5) * 12, 106)], [1.9, 1.6, 1.3], "bone", None, count=9, sides=6, sub=1, tint=(0.72, 0.64, 0.58))
    for i in range(7):  # It sleeps. It is not dead.
        a, d = rng.uniform(0, math.tau), rng.uniform(12, 33)
        m.add(rock(4.6, 4.0, 3.0, i, 0.25, 7, 5), "eye", (math.cos(a) * d, math.sin(a) * d, 89.5), sub=0, color=(1.0, 0.24, 0.05), glow=0.42, share=0.6)
    head(m, (-24, 7, 97), "sleeper")
    # Those who let it go out
    for i, a in enumerate((math.radians(215), math.radians(150), math.radians(265))):
        c, s = math.cos(a), math.sin(a)
        for k in range(3 + i % 2):
            z = 86 - k * 6.4
            ring = [(c * 53 + 2.1 * math.cos(t) * (-s if k % 2 else c), s * 53 + 2.1 * math.cos(t) * (c if k % 2 else s), z + 4.0 * math.sin(t)) for t in (math.tau * j / 10 for j in range(11))]
            put(m, ring, [0.95] * 3, "metal", None, count=12, sides=5, sub=0, rust=0.7)
        head(m, (c * 54, s * 54, 51 - 6.4 * (i % 2)), f"hung{i}")
    m.blood((-30, 0, 88), 26, 0.8)
    m.blood((-44, -20, 60), 20, 0.9)


def coffer(m, open_):
    """It was hungry once. Now it is only full."""
    wood = dict(sub=0, bevel=0.8, tint=(0.86, 0.58, 0.50))
    for i, z in enumerate((15, 27, 39)):  # boards
        for x in (-23, 23):
            m.add(box(5, 82, 11.4, 0.08), "wood", (x, 0, z), path=[(x, -40, z), (x, 40, z)], share=1.1, **wood)
        for y in (-40, 40):
            m.add(box(46, 5, 11.4, 0.08), "wood", (0, y, z), path=[(-20, y, z), (20, y, z)], share=0.9, **wood)
    m.add(box(44, 78, 4, 0.05), "wood", (0, 0, 11), **wood)
    for y in (-40, -14, 14, 40):
        m.add(box(51, 6.5, 40, 0.10), "metal", (0, y, 26), sub=0, rust=0.55) if abs(y) > 30 else [m.add(box(3.4, 6.5, 40, 0.12), "metal", (x, y, 26), sub=0, rust=0.55) for x in (-25.6, 25.6)]
    for x in (-24, 24):
        for y in (-41, 41):  # it stands on its own fingers
            c, s = math.copysign(1, x), math.copysign(1, y)
            for turn in (-0.6, 0.0, 0.6):
                a = math.atan2(s, c) + turn
                put(m, [(x, y, 11), (x + 8 * math.cos(a), y + 8 * math.sin(a), 8.5), (x + 13 * math.cos(a), y + 13 * math.sin(a), 0.6)], [4.0, 2.7, 0.5], "metal", None, count=7, sides=6, sub=1, colors="BRASSES", rust=0.25)
    # The lid: a barrel of staves, and teeth along its edge
    hinge = np.array((24.0, 0.0, 46.0))
    tilt = math.radians(-96 if open_ else -7)
    c, s = math.cos(tilt), math.sin(tilt)

    def up(p):
        x, y, z = np.array(p, float) - hinge
        return tuple(hinge + np.array((x * c - z * s, y, x * s + z * c)))

    def lid(shape, paint, at=(0, 0, 0), **rules):
        m.add(([up(tuple(a + b for a, b in zip(v, at))) for v in shape[0]], shape[1]), paint, **rules)

    for i in range(6):
        a0, a1 = math.pi * i / 6 + 0.015, math.pi * (i + 1) / 6 - 0.015
        for_stave = [(r * math.cos(a) * 26, r * math.sin(a) * 17 + 46) for r, a in ((1, a0), (1, a1), (0.84, a1), (0.84, a0))]
        verts = [(x, y, z) for y in (-41.5, 41.5) for x, z in for_stave]
        faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(k, (k + 1) % 4 + 0, (k + 1) % 4 + 4, k + 4) for k in range(4)]
        middle = up((26 * math.cos((a0 + a1) / 2), 0, 46 + 17 * math.sin((a0 + a1) / 2)))
        lid((verts, faces), "wood", path=[(middle[0], -40, middle[2]), (middle[0], 40, middle[2])], share=1.1, **wood)
    for y in (-40, -14, 14, 40):
        put(m, [up((27.2 * math.cos(math.pi * k / 8), y, 46 + 18.2 * math.sin(math.pi * k / 8))) for k in range(9)], [3.0] * 3, "metal", None, count=18, sides=8, flat=0.7, sub=0, rust=0.55)
    for y in (-40, 40):
        half = [(25 * math.cos(math.pi * k / 10), y + d, 46 + 16 * math.sin(math.pi * k / 10)) for d in (-1.8, 1.8) for k in range(11)]
        faces = [tuple(range(11)), tuple(reversed(range(11, 22)))] + [(k, (k + 1) % 11, (k + 1) % 11 + 11, k + 11) for k in range(11)]
        lid((half, faces), "wood", **wood)
    for i in range(11):
        y = -35 + i * 7
        long = 7.5 if i % 3 else 10.5
        put(m, [up((-25.6, y, 48.5)), up((-27.2, y, 45.0)), up((-26.2, y, 47 - long))], [2.5, 2.2, 0.3], "bone", None, count=6, sides=6, sub=1, tint=(1.0, 0.92, 0.78))
        if i % 2:
            put(m, [(-25.4, y + 3.4, 41), (-27.4, y + 3.4, 45), (-26.4, y + 3.4, 50)], [2.3, 2.0, 0.3], "bone", None, count=6, sides=6, sub=1, tint=(1.0, 0.92, 0.78))
    # A tongue was the lock, a skull keeps the key
    head(m, (-33, 0, 27), "keeper")
    for side in (1, -1):
        ring = [(-2 + 9 * math.cos(a), side * 45.5, 30 - 8 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))]
        put(m, ring, [1.9] * 3, "metal", None, count=14, sides=7, sub=0, colors="BRASSES", rust=0.2)
    rng = random.Random(2)
    if open_:
        m.add(box(42, 76, 3, 0.05), "robe", (0, 0, 24), sub=1, colors="CRIMSONS", tint=(0.55, 0.45, 0.5))
        for i in range(9):  # what was left
            coin(m, (rng.uniform(-14, 14), rng.uniform(-30, 30), 27), (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 1), 2.9, None)
    else:
        m.add(box(44, 76, 5, 0.1), "eye", (-3.5, 0, 46.5), sub=0, color=(1.0, 0.70, 0.18), glow=0.8, share=0.5)
        for i in range(10):
            coin(m, (-31 - rng.uniform(0, 15), rng.uniform(-36, 36), 1.2), (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1), 2.9, None)
    m.blood((-30, -18, 42), 15, 1.0)
    m.blood((-30, 26, 34), 13, 0.8)


def chest(m):
    coffer(m, False)


def chest_open(m):
    coffer(m, True)


def shrine(m):
    """A saint without a face. Pilgrims have cut it out, one after the other, to take it home."""
    stone = dict(sub=2, fuse="saint", share=1.0, detail=0.35, colors="IVORIES")
    grime = lambda q: step(0.15, 0.6, fbm(q, 16, 3, 31)) * 0.8
    cut = lambda q: step(0.90, 0.97, ridge(q, 26, 71, 1))
    for z, r in ((5, 52), (14, 44), (22, 36)):  # worn steps
        m.add(cylinder(r, 9, sides=8, bevel=0.12), "stone", (0, 0, z - 4.5), (0, 0, 22.5 + z), sub=0, bevel=1.2, share=0.9, tint=(0.82, 0.80, 0.90))
    folds = lambda q: np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0]) * 9 + 0.9 * fbm(q, 24, 2, 12))) * step(120, 60, q[:, 2])
    robe = [(2, 0, 20, 31, 33), (2, 0, 34, 27, 30), (3, 0, 60, 22, 26), (4, 0, 86, 20, 25), (4, 0, 108, 19, 27), (2, 0, 122, 15, 23), (0, 0, 132, 9, 12), (0, 0, 138, 7, 8)]
    m.add(loft(robe, 26), "bone", carve=[(folds, -3.0), (cut, -1.0)], marks=[(cut, "SOOTS", -0.35), (grime, "SOOTS", 0.1, dict(alpha=0.3))], tint=MARBLE, **stone)
    # The hood, and the hole in it
    m.add(ball(18, 16.5, 20, 18, 14), "bone", (0, 0, 148), carve=[(cut, -1.0)], marks=[(cut, "SOOTS", -0.35)], tint=MARBLE, **stone)
    m.add(ball(13, 13.5, 11, 14, 10), "bone", (6, 0, 160), tint=MARBLE, **stone)
    m.press((-17, 0, 146), (13, 10.5, 14), 15, (1, 0, 0), "saint")
    m.add(ball(6, 9.0, 12.5, 12, 9), "gore", (-6.5, 0, 146), sub=1, tint=(0.24, 0.16, 0.22))
    for y, z in ((3.6, 149), (-3.6, 149)):
        m.add(ball(1.4, 1.7, 2.0, 8, 6), "eye", (-12.2, y, z), sub=1, color=(0.78, 0.40, 1.0), glow=0.9)
    for side in (1, -1):  # sleeves, hands, and the bowl they hold out
        put(m, [(0, side * 22, 116), (-10, side * 27, 98), (-25, side * 19, 90)], [10, 11, 12.5], "bone", None, count=10, sides=12, tint=MARBLE, **stone)
        hand(m, side, (-31, side * 15, 90), (-0.9, -0.35 * side, 0.28), paint="bone", size=1.25, seed=4 + side, curl=0.45, claws="bone", fuse=None, colors="IVORIES", tint=MARBLE)
    m.add(lathe([(0, 89), (9, 90), (18, 96), (22, 104), (24, 105), (24, 108), (20, 108), (15, 100), (0, 98)], 20), "metal", (-46, 0, 0), sub=1, colors="BRASSES", rust=0.35, share=1.4)
    m.add(ball(20, 20, 3.2, 18, 6), "eye", (-46, 0, 104.5), sub=1, color=(0.50, 0.14, 0.95), glow=0.26)
    for i in range(6):  # it runs over
        a = math.radians(180 + (i - 2.5) * 34)
        x, y = -46 + 24 * math.cos(a), 24 * math.sin(a)
        put(m, [(x, y, 108), (x - 1.2, y * 1.02, 103 - i * 5 % 3 * 2), (x - 0.6, y, 99 - i * 5 % 3 * 7)], [2.2, 1.3, 2.1], "eye", None, count=6, sides=6, sub=0, color=(0.46, 0.10, 0.85), glow=0.2)
    # Wings that someone broke off, and what the pilgrims have left
    for side in (1, -1):
        for k in range(5):  # feathers as broad as a hand, the upper ones knocked off
            long = (0.45, 1.0, 0.95, 0.62, 0.7)[k] if side > 0 else (0.8, 0.5, 1.0, 0.9, 0.55)[k]
            tip = (20, side * (13 + 42 * long), 132 - k * 15 + 34 * long - k * 4 * long)
            put(m, [(13, side * 9, 120 - k * 9), (20, side * (13 + 20 * long), 133 - k * 12), tip], [6.5, 9.0, 6.0 if long < 0.9 else 2.5], "bone", None, count=9, sides=10, flat=0.34, tint=MARBLE, **stone)
    rng = random.Random(9)
    for i, (x, y, z) in enumerate(((-38, 18, 10), (-42, -14, 10), (-31, -27, 10), (-28, 30, 10), (-52, 8, 1), (-50, -24, 1), (-36, 40, 1), (-33, 4, 19), (-20, -40, 1))):
        candle(m, (x, y, z), rng.uniform(8, 17), rng.uniform(2.6, 3.6), None, i + 30)
    head(m, (-47, 34, 12), "pilgrim")
    m.blood((-20, 0, 128), 20, 1.0)
    m.blood((-30, 20, 24), 20, 0.7)


THINGS = {"SM_Landmark_Watchfire": (watchfire, 9000, False), "SM_Landmark_Chest": (chest, 7000, False), "SM_Landmark_ChestOpen": (chest_open, 7000, False),
          "SM_Landmark_Shrine": (shrine, 10000, False)}
