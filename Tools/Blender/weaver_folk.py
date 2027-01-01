"""The last of the blood forest: Seraphine, who was the seamstress of the castle, the dead that hang on her threads, and her needles.

Sculpted with sculpted.py, like brood.py and gallows_folk.py, whose tools it uses. Everything is in the size of the game.
"""

import math
import random

import numpy as np

import weaver_acting
from acting import unit
from brood import both, face, frame_at, hand, moved, on_body, put, strands
from courtiers import human_bones
from figures import along, around_legs, loft, share, sheet, smooth_step
from oathbound import long_bone, rim
from rpg_mesh import ball, box
from sculpted import path_points

# As eyes are painted: no stain takes their colour, and they give a little light
THREAD = dict(color=(1.0, 0.06, 0.06), glow=0.28)


# Those who hang on her threads

def ribbon(m, points, wide, out, paint, bone, twist=0.0, count=None, thick=0.9, **look):
    """A strip along points. out(i, point): the way its outer side looks there."""
    count = count or len(points) * 3
    line, grid = np.array(path_points(points, count)), []
    for i, p in enumerate(line):
        way = unit(line[min(count - 1, i + 1)] - line[max(0, i - 1)])
        normal = np.array(out(i / (count - 1), p), float)
        side = unit(np.cross(way, normal))
        w = (wide(i / (count - 1)) if callable(wide) else wide) / 2
        normal = unit(np.cross(side, way))
        grid.append([tuple(p + side * w * k - normal * 0.25 * w * k * k) for k in (-1, -0.33, 0.33, 1)])
    m.add(sheet(grid, thick), paint, bone=bone, path=[tuple(p) for p in line], **{**dict(sub=1, share=0.9), **look})


def peel(m, a, b, low, high, turns, bone, tail=None, wide=4.2, phase=0.0, **look):
    """Skin that has been unwound from the limb between a and b, and still hangs on it with its last turns."""
    a, b = np.array(a, float), np.array(b, float)
    way = unit(b - a)
    u = unit(np.cross(way, (0.3, 0.9, 0.2)))
    w, count = np.cross(way, u), max(6, int(turns * 9))
    line = []
    for i in range(count + 1):
        t = i / count
        c, r = math.tau * turns * t + phase, low + (high - low) * t
        line.append(a + (b - a) * t + r * (u * math.cos(c) + w * math.sin(c)))
    core = (a, way)
    points = [tuple(p) for p in line]
    if tail:
        points += [tuple(line[-1] + np.array(p)) for p in tail]
    hold = len(line) / len(points)
    outside = lambda t, p: (lambda d: d - way * (d @ way))(p - core[0]) if t < hold else (0.9, 0.3 * math.sin(t * 20), 0.2)
    ribbon(m, points, lambda t: wide * (1 if t < hold else max(0.25, 1 - 0.8 * (t - hold) / (1.001 - hold))), outside, "skin", bone, count=len(points) * 2, **look)


def spool_puppet(m):
    """One of the bodies over the altar. She has unwound the skin from him in one long strip and put a spool where his heart was. What is left does
    what the threads tell it."""
    from anatomy import drape
    from monstrous import drip, near_to

    human_bones(m, hip=(0, 8.5, 68), knee=(4, 10, 38), ankle=(-1, 10.5, 8), shoulder=(0, 18, 108), elbow=(-3, 25, 80), hand=(12, 29, 55), neck=114, weapon=False)
    # Above him, where the game ties the thread that leads to her
    m.bone("strings", (-2, 0, 236), "root")
    m.extra = weaver_acting.strings
    meat = dict(fuse="meat", tint=(0.80, 0.58, 0.60))
    hide = dict(colors="LIVID", tint=(1.30, 1.20, 1.12))
    bones = dict(tint=(0.92, 0.66, 0.58))
    spine = along(["hips", "body"], [66, 80])

    # A spine, a cage of ribs, and daylight between them
    core = [(-4, 0, 60, 5.0, 8.0), (-4, 0, 68, 5.6, 9.0), (-4.6, 0, 76, 3.8, 5.6), (-5.2, 0, 88, 3.6, 5.6), (-5.0, 0, 100, 4.4, 9.5), (-3.4, 0, 108, 5.6, 14), (-1.6, 0, 113, 4.8, 7), (-1, 0, 116, 0, 0)]
    m.add(loft(core, 16), "flesh", bone=spine, path=[(-4, 0, 60), (-4, 0, 115)], sub=2, **meat)
    cage = [(0, 0, 76, 9.0, 11.0), (0.4, 0, 84, 10.6, 13.6), (0.6, 0, 94, 11.4, 15.2), (0, 0, 102, 10.6, 15.6), (-0.6, 0, 110, 7.0, 11.0)]
    for i in range(7):
        z = 108 - i * 4.7
        for side in (1, -1):
            if (i, side) == (4, 1):
                continue
            front = 16 if i < 5 else 40
            broken = 74 if (i, side) in ((3, 1), (5, 1)) else front
            put(m, [on_body(cage, side * a, z - (6 + i * 0.8) * (1 - a / 178), 0) for a in (broken, (broken + 100) / 2, 100, 140, 174)], [0.8, 1.15, 1.25, 1.2, 1.1], "bone", "body", count=14, sides=7, sub=0, **bones)
            if i < 6:
                put(m, [on_body(cage, side * a, z - 2.6 - (6 + i * 0.8) * (1 - a / 178), -0.9) for a in (86, 120, 168)], [0.5, 1.5, 1.6], "flesh", "body", count=8, sides=7, flat=0.5, sub=0, tint=(0.72, 0.50, 0.54))
    put(m, [(10.4, 0, 104), (11.8, 0, 96), (11.6, 0, 86), (9.6, 0, 80)], [1.8, 2.0, 1.7, 0.6], "bone", "body", count=10, sides=8, sub=1, flat=0.7, **bones)
    for i in range(9):
        m.add(ball(1.8, 1.6, 1.7, 8, 6), "bone", (-8.6 - 0.5 * math.sin(i), 0, 66 + i * 5), bone=spine, sub=1, **bones)
        put(m, [(-9.5, 0, 66 + i * 5), (-12.0, 0, 64.6 + i * 5)], [0.9, 0.5], "bone", spine, count=3, sides=6, sub=0, **bones)
    both(m, [(8.4, 2, 109), (6, 9, 112), (0, 17.5, 110.5)], [1.0, 1.25, 1.5], "bone", "body", sides=7, count=9, sub=1, **bones)
    both(m, [(7.4, 4, 62), (6.4, 9, 68), (0, 11.6, 71), (-6, 7, 69)], [1.2, 1.6, 2.0, 1.5], "bone", "hips", sides=8, count=12, sub=1, **bones)

    # The spool
    for z in (82.5, 100.5):
        m.add(loft([(1.6, 0, z - 1.2, 6.0, 6.0), (1.6, 0, z + 1.2, 6.0, 6.0)], 18), "wood", bone="body", sub=0, bevel=0.4, tint=(0.82, 0.66, 0.60))
    coil = [(1.6 + (4.2 + 0.5 * math.sin(i * 0.37)) * math.cos(i * 0.9), (4.2 + 0.5 * math.sin(i * 0.37)) * math.sin(i * 0.9), 84.4 + 14.6 * i / 110) for i in range(111)]
    m.add(loft([(1.6, 0, 83.6, 3.9, 3.9), (1.6, 0, 99.4, 3.9, 3.9)], 14), "eye", bone="body", sub=0, color=(0.42, 0.02, 0.03), glow=0.10)
    put(m, coil, [0.85] * 3, "eye", "body", count=170, sides=5, sub=0, share=0.9, **THREAD)
    put(m, [(5.6, 2, 90), (13, 5, 88), (16.5, 9, 80), (15, 12, 66), (17, 13, 52)], [0.7] * 3, "eye", spine, count=16, sides=5, sub=0, **THREAD)

    # The neck is all strings already, and the face is a mask that was sewn on again
    for k in range(7):
        a = math.tau * k / 7
        put(m, [(-1 + 4.6 * math.cos(a), 5.4 * math.sin(a), 109), (1.0 + 2.5 * math.cos(a), 0.6 + 2.6 * math.sin(a), 118), (4.2 + 3.4 * math.cos(a), 2 + 3.4 * math.sin(a), 127)], [1.6, 1.35, 1.5], "flesh", along(["body", "head"], [110, 118]), count=9, sides=7, sub=1, fuse="neck", tint=(0.80, 0.58, 0.60))
    head = frame_at((8, 2.5, 134), (1, 0.1, -0.20), (0.2, 0.18, 1), 1.0)
    m.add(moved(head, ([(a - 2.2, b, c + 2.0) for a, b, c in ball(8.8, 7.6, 9.0, 16, 12)[0]], ball(8.8, 7.6, 9.0, 16, 12)[1])), "flesh", bone="head", sub=2, fuse="scalp", tint=(0.84, 0.60, 0.62))
    face(m, head, "head", fuse="head", gape=1.05, seed=61, **hide)
    rim_ = [(9.4, 3.4, 8.2), (3.6, 7.6, 6.4), (0.4, 8.8, 0.6), (0.6, 8.0, -8.4), (3.8, 6.0, -15.6)]
    for side in (1, -1):
        put(m, [head((x, y * side, z)) for x, y, z in rim_], [0.5, 1.0, 1.1, 1.0, 0.5], "skin", "head", count=14, sides=7, sub=1, fuse="head", **hide)
        for (x, y, z), (x2, y2, z2) in zip(rim_, rim_[1:]):
            for t in (0.15, 0.6):
                p = np.array((x + (x2 - x) * t, (y + (y2 - y) * t) * side, z + (z2 - z) * t))
                put(m, [head(p + (1.5, 0, 0.4)), head(p + (0, 1.3 * side, 0)), head(p + (-1.8, 0.3 * side, -0.4))], [0.4, 0.45, 0.4], "eye", "head", count=5, sides=5, sub=0, share=0.7, **THREAD)
        for k in range(4):
            put(m, [head((10.2, side * (1.9 + k * 1.15), 1.7 - 0.2 * k)), head((11.2, side * (2.2 + k * 1.15), -0.6)), head((10.0, side * (1.9 + k * 1.15), -3.0))], [0.45, 0.55, 0.45], "eye", "head", count=5, sides=5, sub=0, **THREAD)
        drip(m, head((10.2, 3.6 * side, -3.0)), 12 + 3 * side, 0.8, "head", side)
    strands(m, [(head((6.4 * math.cos(a) - 3, 7.0 * math.sin(a), 7.0)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.0]))) for a in (math.radians(d) for d in range(110, 251, 28))], 18, "head", 26, paint="locks", width=2.4, wild=2.0)

    # The strip itself: it still goes twice around him, and then over his shoulder and away
    turns = [(15.8 * math.cos(a) - 0.6, 19.0 * math.sin(a), 76 + 27 * t) for t, a in ((i / 16, math.radians(200 + 620 * i / 16)) for i in range(17))]
    away = [(-4, 21.5, 108), (-13, 18, 106), (-18, 14, 92), (-20, 12, 74), (-24, 13, 56), (-23, 10, 38), (-28, 12, 20)]
    ribbon(m, turns + away, lambda t: 7.0 if t < 0.8 else 7.0 * max(0.35, 1 - 2.6 * (t - 0.8)), lambda t, p: (p[0] + 0.6, p[1], 0.0) if t < 0.70 else (-1.0, 0.15 * math.sin(t * 40), 0.15), "skin", "body", count=64, share=1.5, **hide)

    # Limbs: bone at the joints, meat between them, and the last turns of the strip
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda x, y, z: (x, y * side, z)
        arm, leg = along([f"arm_{s}", f"fore_{s}"], [86, 74]), along([f"leg_{s}", f"shin_{s}"], [45, 32])
        long_bone(m, f(0, 18.5, 108), f(-3, 25, 81), 1.7, f"arm_{s}")
        long_bone(m, f(-3, 24.6, 79), f(11, 28.4, 57), 1.3, f"fore_{s}", (0, 0.4, 1.0))
        for line, radii in (([f(1, 13, 110), f(1.5, 19.5, 108), f(0.6, 22.6, 100)], [1.6, 3.6, 0.9]), ([f(2.0, 19.4, 104), f(1.6, 22.4, 95), f(-0.6, 24.6, 84)], [1.0, 2.6, 0.8]), ([f(-2.6, 19.6, 105), f(-4.4, 22.8, 94), f(-4.6, 25, 82)], [1.0, 2.4, 0.9])):
            put(m, line, radii, "flesh", f"arm_{s}", count=10, sides=9, sub=1, fuse=f"arm{s}", tint=meat["tint"])
        for line, radii in (([f(-2.6, 23.4, 79), f(2.6, 25.6, 70), f(10.4, 28.2, 58)], [1.3, 2.3, 0.7]), ([f(-3.4, 26.6, 80), f(1.0, 28.6, 72), f(9.0, 30.0, 59)], [1.1, 2.1, 0.6])):
            put(m, line, radii, "flesh", f"fore_{s}", count=10, sides=9, sub=1, fuse=f"arm{s}", tint=meat["tint"])
        hand(m, side, f(12, 29, 55), f(0.5, 0.05, -1), size=1.35, seed=21 + side, curl=0.6, dead=(62, 40), **hide)
        long_bone(m, f(0, 8.5, 68), f(4, 10, 40), 2.1, f"leg_{s}", (1.2, 0, 0))
        long_bone(m, f(4, 10, 36.5), f(-1, 10.5, 9), 1.8, f"shin_{s}", (1.2, 0, 0))
        m.add(ball(2.6, 2.6, 3.0, 10, 8), "bone", f(7.4, 10, 38.6), bone=f"shin_{s}", sub=1, **bones)
        for line, radii in (([f(3.6, 8.4, 66), f(5.6, 9.6, 54), f(6.2, 10, 42)], [2.0, 3.6, 1.0]), ([f(-2.6, 8.6, 66), f(-3.0, 10, 54), f(0.4, 10.4, 41)], [2.2, 3.4, 1.0]), ([f(1, 5.6, 64), f(2, 6.6, 54), f(3.4, 8.2, 43)], [1.6, 2.4, 0.7]), ([f(1, 11.6, 66), f(2, 12.8, 54), f(3.6, 12.0, 43)], [1.4, 2.3, 0.7])):
            put(m, line, radii, "flesh", f"leg_{s}", count=11, sides=9, sub=1, fuse=f"leg{s}", tint=meat["tint"])
        for line, radii in (([f(0.6, 8.8, 36), f(-3.0, 9.2, 28), f(-3.4, 10.4, 10)], [1.0, 2.7, 0.7]), ([f(0.8, 11.6, 36), f(-2.6, 12.0, 27), f(-3.4, 10.8, 10)], [1.0, 2.4, 0.6]), ([f(5.4, 11, 35), f(3.4, 11.6, 25), f(1.4, 11, 11)], [0.9, 1.7, 0.6])):
            put(m, line, radii, "flesh", f"shin_{s}", count=10, sides=9, sub=1, fuse=f"leg{s}", tint=meat["tint"])
        put(m, [f(-4.6, 10.5, 4), f(0, 10.5, 5.2), f(7, 11.2, 3.6), f(11.6, 11.8, 2.4)], [2.7, 3.3, 3.0, 2.1], "skin", f"foot_{s}", count=9, sub=1, fuse=f"foot{s}", dead=(14, 2), **hide)
        for i in range(5):
            y = 8.5 + i * 1.8
            put(m, [f(10.0, y, 2.5), f(14.0, y * 1.03, 2.1), f(16.4 - abs(i - 1) * 0.9, y * 1.05, 1.2)], [1.3, 1.1, 0.6], "skin", f"foot_{s}", count=5, sides=6, sub=1, fuse=f"foot{s}", dead=(14, 2), **hide)
        peel(m, f(-1.6, 21.8, 98), f(-3.0, 25, 83), 4.0, 3.9, 1.5, f"arm_{s}", [(-1, 2 * side, -7), (-3, 3 * side, -17), (-1, 2 * side, -30)], 5.8, 0.6 * side, **hide)
        peel(m, f(8.6, 28.2, 61), f(0.4, 26, 72), 3.2, 3.9, 1.6, f"fore_{s}", [(-1, 0, -8), (1, side, -18), (-2, side, -29), (1, 0, -42)], 5.6, 1.4, **hide)
        peel(m, f(0.4, 8.8, 64), f(3.4, 9.8, 47), 7.0, 5.4, 1.4, f"leg_{s}", [(1, 3 * side, -5), (-1, 4 * side, -14), (1, 3 * side, -25)] if side > 0 else None, 6.6, 2.2, **hide)
        peel(m, f(-0.6, 10.4, 13), f(1.8, 10.2, 29), 3.6, 5.0, 1.8, f"shin_{s}", [(-3, 2 * side, -4), (-4, 2 * side, -12), (-6, 1 * side, -22)], 5.2, 0.4, **hide)
        # Rings of thread, and what goes up from them to the one who pulls
        for a, b, r, bone in ((f(6.4, 27.6, 64), f(9.4, 28.4, 59), 3.5, f"fore_{s}"), (f(3.9, 10, 43), f(4.1, 10, 38), 6.0, f"leg_{s}")):
            a, b = np.array(a), np.array(b)
            way = unit(b - a)
            u = unit(np.cross(way, (0.3, 0.9, 0.2)))
            w = np.cross(way, u)
            put(m, [tuple(a + (b - a) * i / 30 + r * (u * math.cos(i * 0.84) + w * math.sin(i * 0.84))) for i in range(31)], [0.85] * 3, "eye", bone, count=44, sides=5, sub=0, share=0.8, **THREAD)
        for at, bone in ((f(9, 28.6, 62), f"fore_{s}"), (f(8.6, 10, 42), f"leg_{s}")):
            pull = lambda p, bone=bone, low=at[2]: share((bone, 1 - min(1.0, max(0.0, (p[2] - low) / (232 - low)))), ("strings", min(1.0, max(0.0, (p[2] - low) / (232 - low)))))
            top = (-2, (10 if "fore" in bone else 4) * side, 235)
            put(m, [at, tuple((p * 2 + q) / 3 for p, q in zip(at, top)), tuple((p + q * 2) / 3 for p, q in zip(at, top)), top], [0.85, 0.75, 0.75, 0.75], "eye", pull, count=12, sides=5, sub=0, share=1.2, **THREAD)
    crown = head((-1, 0, 10))
    lift = lambda p: share(("head", 1 - min(1.0, max(0.0, (p[2] - 144) / 88))), ("strings", min(1.0, max(0.0, (p[2] - 144) / 88))))
    put(m, [crown, (3, 0, 172), (0, 0, 204), (-2, 0, 236)], [1.3, 0.95, 0.95, 1.1], "eye", lift, count=12, sides=6, sub=0, share=1.4, **THREAD)
    # One of her needles holds them all
    put(m, [(-2, -17, 236), (-2, -8, 236), (-2, 8, 236), (-2, 17, 236)], [0.3, 1.8, 2.0, 1.2], "bone", "strings", count=12, sides=8, sub=1, share=1.2)

    # A loincloth of her own red
    m.add(drape([(-1, 9.6, 13.0, 72), (-0.6, 11.6, 14.6, 62), (-0.4, 13.0, 15.8, 50), (-0.6, 13.6, 16.6, 38)], 9, 9, 1.8, 44, 13, tear=15, thick=1.0, lining=0.7, early=0.3), "wool", bone=around_legs(66, 40, 0.8), sub=1, share=0.9, colors="CRIMSONS", tint=(0.86, 0.66, 0.70), fade=(56, 34))
    for i in range(3):
        put(m, [on_body([(-1, 0, 60, 11, 14.4), (-1, 0, 80, 10.0, 13.2)], a, 71 - 2.2 * i + 1.2 * math.sin(math.radians(a + 120 * i)), 1.0) for a in range(0, 361, 24)], [0.95] * 3, "eye", "hips", count=30, sides=5, sub=0, share=0.8, **THREAD)
    m.blood((12, 2, 120), 9, 1.0)
    m.blood((8, 0, 60), 12, 0.9)
    m.blood((14, 29, 46), 8, 0.9)
    m.blood((14, -29, 46), 8, 0.9)
    near_to(m, 0.52, 120)


def bone_needle(m):
    """As long as a man. It was one, or the best part of him. Stands with its point in the ground."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 60), "root")
    m.bone("body", (0, 0, 64), "hips")
    m.bone("head", (0, 0, 150), "body")
    shaft = [(0, 0, 0), (0, 0, 22), (0.6, 0.3, 62), (0.4, -0.5, 110), (0, 0, 162)]
    put(m, shaft, [0.2, 3.4, 6.6, 7.8, 7.4], "bone", "body", count=26, sides=12, sub=1, fuse="needle", tint=(1.14, 1.08, 1.0))
    for side in (1, -1):
        put(m, [(0, 1.5 * side, 158), (0, 7.6 * side, 172), (0, 7.8 * side, 190), (0, 1.0 * side, 206)], [6.4, 4.6, 4.4, 4.6], "bone", "body", count=14, sides=10, sub=1, fuse="needle", tint=(1.14, 1.08, 1.0))
    put(m, [(7.5 * math.cos(i * 0.9), 7.5 * math.sin(i * 0.9), 128 + i * 1.05) for i in range(32)], [1.5] * 3, "eye", "body", count=60, sides=6, sub=0, **THREAD)
    put(m, [(6, 2, 160), (5, 0, 180), (-6, 0, 183), (-12, -3, 160), (-14, -4, 122)], [1.7, 1.8, 1.8, 1.5, 0.6], "eye", "body", count=18, sides=6, sub=0, **THREAD)
    m.blood((0, 0, 14), 50, 1.0)
    m.palette = 40
