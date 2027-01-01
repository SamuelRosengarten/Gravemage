"""The enemies of the Red Ford: those who were thrown into the river with a stone around the neck, and what nests in them.

Sculpted with sculpted.py. Everything is in the size of the game. People have the proportions of people here.
"""

import math
import random

import numpy as np

import brood_acting
from courtiers import human_bones
from figures import along, limb, loft, share, skirt, slab, smooth_step
from rpg_mesh import ball, cylinder, rock
from sculpted import path_points, spread

PALE, DROWNED_GREEN, BRUISE = (1.0, 1.0, 1.0), (0.82, 1.0, 0.94), (0.86, 0.74, 0.92)


def curve(points, radii, count=10, sides=8, flat=1.0):
    """A smooth limb. Returns the shape and its path, for the fibres."""
    path = path_points(points, count)
    return limb(path, spread(radii, count), sides, flat), path


def mirror(points):
    return [(x, -y, z) for x, y, z in points]


def put(m, points, radii, paint, bone, count=10, sides=8, flat=1.0, **options):
    shape, path = curve(points, radii, count, sides, flat)
    m.add(shape, paint, bone=bone, path=path, **options)
    return path


def both(m, points, radii, paint, bone, **options):
    """The same on both sides. '{}' in the names of bones becomes l or r. bone may be a function from a side to weights."""
    for side, name in ((1, "l"), (-1, "r")):
        line = points if side > 0 else mirror(points)
        put(m, line, radii, paint, bone(name) if callable(bone) else bone.format(name), **options)


def hand(m, side, at, way, paint="skin", size=1.0, spread_out=1.0, claws="horn", fuse="skin", bone=None, curl=0.35, seed=0, front=(1.0, 0, 0), **options):
    """Palm and five long fingers. way is where the fingers point."""
    rng = random.Random(seed)
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    bone = bone or f"palm_{'l' if side > 0 else 'r'}"
    # Back of the hand looks outwards, the thumb forwards
    front = np.array(front, float) - way * (way @ np.array(front, float))
    front /= max(np.linalg.norm(front), 1e-6)
    inward = np.cross(way, front) * -side
    knuckle = at + way * 8.5 * size
    put(m, [at - way * 1, at + way * 4 * size, knuckle], [2.3 * size, 3.5 * size, 3.3 * size], paint, bone, count=5, fuse=fuse, **options)
    put(m, [at + way * 4 * size + front * 2.6 * size, knuckle + front * 2.6 * size], [2.2 * size, 1.9 * size], paint, bone, count=3, fuse=fuse, **options)
    for i in range(5):
        thumb = i == 4
        offset = front * size * (3.6 - i * 2.35) if not thumb else front * 3.4 * size - way * 4.5 * size
        long = size * (8.5, 10, 9.4, 7.4, 6.6)[i] * rng.uniform(0.92, 1.1)
        out = way + front * spread_out * (0.34 - i * 0.2 if not thumb else 0.95) + inward * curl * 0.5
        out /= np.linalg.norm(out)
        bend = out + inward * curl * 1.6
        bend /= np.linalg.norm(bend)
        a = knuckle + offset
        b, c = a + out * long * 0.45, a + out * long * 0.45 + bend * long * 0.35
        tip = c + (bend + inward * curl) / np.linalg.norm(bend + inward * curl) * long * 0.32
        put(m, [a - out * 1.5 * size, a, (a + b) / 2, b, (b + c) / 2, c, tip], [1.35 * size, 1.45 * size, 1.1 * size, 1.35 * size, 0.98 * size, 1.1 * size, 0.7 * size], paint, bone, count=9, sides=6, fuse=fuse, **options)
        if claws:
            nail = tip + (tip - c) * 0.9
            put(m, [tip - (tip - c) * 0.25, tip + (tip - c) * 0.35, nail], [0.72 * size, 0.55 * size, 0], claws, bone, count=5, sides=6, sub=0)


def strands(m, roots, seed, bones, long, paint="hair", width=1.9, flat=0.35, drop=(0, 0, -1), wild=2.0, tint=(1, 1, 1), sub=1):
    """Wet hair: flat locks that fall from their roots and stick together. roots are (point, direction)."""
    rng = random.Random(seed)
    for start, out in roots:
        start, out = np.array(start, float), np.array(out, float)
        points, way = [start], out / max(np.linalg.norm(out), 1e-6)
        length = long * rng.uniform(0.6, 1.15)
        for k in range(5):
            way = way * 0.45 + np.array(drop) * 0.75 + np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), 0]) * 0.09 * wild
            way /= np.linalg.norm(way)
            points.append(points[-1] + way * length / 5)
        put(m, points, [width * 0.5, width, width * 1.05, width * 0.8, width * 0.55, 0], paint, bones, count=12, sides=6, flat=flat, sub=sub, tint=tint)


def knot(m, at, size, paint, bone, **options):
    m.add(ball(size, size * 1.1, size, 8, 6), paint, at, bone=bone, path=[(at[0], at[1] - size, at[2]), (at[0], at[1] + size, at[2])], **options)


def outline_at(sections, z):
    """Middle and radii of a loft at one height."""
    rows = sorted(sections, key=lambda s: s[2])
    levels = [s[2] for s in rows]
    return [float(np.interp(z, levels, [s[k] for s in rows])) for k in (0, 1, 3, 4)]


def on_body(sections, angle, z, out=0.0):
    """A point on a loft. Angle 0 is in front, 90 degrees on the left."""
    x, y, rx, ry = outline_at(sections, z)
    a = math.radians(angle)
    return (x + (rx + out) * math.cos(a), y + (ry + out) * math.sin(a), z)


def drowned(m):
    """A fisher who went into the river tied to a stone. The water gave back the belly of a toad and the patience of an eel."""
    human_bones(m, hip=(0, 9.5, 69), knee=(4, 11, 38), ankle=(-1, 11.5, 8), shoulder=(1, 19, 112), elbow=(-3, 27, 84), hand=(8, 30, 58), neck=117, weapon=False)
    m.bone("jaw", (9, 0, 127), "head")
    for name, x, y in (("lock_l", 6, 8), ("lock_r", 6, -8), ("lock_b", -6, 0)):
        m.bone(f"{name}1", (x, y, 134), "head")
        m.bone(f"{name}2", (x * 1.5, y * 1.3, 119), f"{name}1")
        m.chain([f"{name}1", f"{name}2"], (x * 1.5, y * 1.35, 100), 0.16, 0.8, behind=None)
    m.bone("stone", (-12, 2, 104), "body")
    m.chain(["stone"], (-19, 2, 80), 0.35, 1.0, behind=-6)

    # The trunk: narrow chest, a belly full of river
    trunk = [(0, 0, 58, 8, 10), (0, 0, 64, 11, 15), (3, 0, 70, 17, 19.5), (7, 0, 78, 21.5, 23), (7, 0, 87, 20, 21.5), (2.5, 0, 96, 14.5, 17.5), (0, 0, 104, 12.5, 18.5), (-1, 0, 111, 10.5, 18), (-0.5, 0, 115, 7, 10), (1, 0, 119, 4, 5), (1, 0, 120, 0, 0)]
    spine = along(["hips", "body"], [67, 82])
    m.add(loft(trunk, 16), "bloated", bone=spine, fuse="skin", path=[(0, 0, 58), (0, 0, 120)], sub=2)
    for i in range(5):
        z, drop = 107 - i * 4.6, 5 + i * 1.3
        line = [on_body(trunk, a, z - drop * (1 - abs(a) / 150) + 2, 0.1) for a in (24, 50, 80, 115, 150)]
        both(m, line, [1.0, 1.7, 1.8, 1.6, 0.9], "skin", lambda s: "body", count=10, sides=6, fuse="skin")
    for i in range(9):
        z = 72 + i * 5.2
        x, _, rx, _ = outline_at(trunk, z)
        m.add(ball(2.4, 2.0, 2.3, 8, 6), "skin", (x - rx - 0.3, 0, z), bone=spine, fuse="skin", sub=1)
    both(m, [(7, 2.5, 113), (6, 10, 115), (1, 18, 115)], [1.3, 1.6, 1.8], "skin", "body", fuse="skin", sides=6)
    both(m, [(-9.5, 6, 112), (-10.5, 10, 106), (-10, 8, 98)], [2.2, 4.2, 1.6], "skin", "body", fuse="skin", flat=0.9)
    # The seam that somebody sewed with net twine, and what comes out of it
    m.gash([(25, -6, 93), (29, -2, 82), (23, 3, 70)], 2.9, 2.6, stitches=3.6, only="skin")
    for i, (dy, long) in enumerate(((-2.5, 17), (0.5, 25), (2.2, 12))):
        put(m, [(24, dy, 79 - i), (29.5, dy * 1.4, 75 - i), (28 - i, dy * 1.9, 66), (25, dy * 1.5, 76 - long)], [1.8, 2.3, 1.9, 0.9], "gore", "hips", count=12, sides=7)

    # Neck and head, which hangs forward
    put(m, [(0, 0, 113), (4, 0, 119), (9, 0, 127)], [7, 5, 5.2], "skin", along(["body", "head"], [113, 121]), fuse="skin", sub=2)
    both(m, [(5, 1.5, 113), (8, 3.2, 119), (7, 5, 126)], [0.9, 1.3, 1.0], "skin", lambda s: along(["body", "head"], [113, 121]), fuse="skin", sides=6)
    m.add(ball(10, 8.2, 9.4, 16, 12), "skin", (9.5, 0, 135.5), bone="head", fuse="skin", sub=2)
    m.add(ball(6, 6.4, 6.5, 12, 9), "skin", (15, 0, 131.5), bone="head", fuse="skin", sub=2)
    both(m, [(18.3, 1.5, 138), (17.8, 5, 138.4), (13, 7.9, 136)], [1.5, 1.7, 1.2], "skin", "head", fuse="skin", sides=6)
    both(m, [(19.5, 3, 130.6), (17, 6.6, 131.5), (11, 8.2, 132)], [1.2, 1.9, 1.1], "skin", "head", fuse="skin", sides=6)
    put(m, [(19, 0, 138), (22, 0, 134), (21.6, 0, 131.6)], [1.1, 1.3, 1.6], "skin", "head", count=6, sides=6, fuse="skin")
    for side in (1, -1):
        m.press((20.5, side * 3.7, 134.9), (4.5, 3.0, 2.7), 4.2, (-1, 0, 0), "skin")
        m.press((14, side * 8.6, 128), (5, 3, 4.5), 2.2, (0, -side, 0), "skin")
        m.add(ball(1.75, 1.75, 1.75, 10, 8), "eye", (17.3, side * 3.7, 134.8), bone="head", sub=1, share=0.6)
        m.add(ball(1.4, 2.6, 3.0, 9, 7), "skin", (7.5, side * 8.6, 134), bone="head", fuse="skin", sub=1)
    # The jaw has come off its hinge
    lower = [(9, 7.2, 127.5), (14.5, 6.6, 120), (19.5, 3.6, 115.6), (21, 0, 114.8), (19.5, -3.6, 115.6), (14.5, -6.6, 120), (9, -7.2, 127.5)]
    put(m, lower, [1.7, 2.1, 2.1, 2.3, 2.1, 2.1, 1.7], "skin", "jaw", count=17, fuse="skin", sub=1)
    m.add(ball(6.5, 5.6, 7.5, 12, 9), "gore", (12.5, 0, 122.8), bone="jaw", sub=1, tint=(0.34, 0.3, 0.34))
    both(m, [(18.5, 5.3, 129), (18.2, 5.6, 124), (18, 4.8, 118)], [0.7, 0.42, 0.7], "flesh", lambda s: along(["head", "jaw"], [126, 120]), count=6, sides=5)
    rng = random.Random(3)
    for i in range(9):
        a = math.radians(-62 + i * 15.5)
        if i not in (2, 7):
            x, y = 13.6 + 6.7 * math.cos(a), 5.4 * math.sin(a)
            put(m, [(x, y, 127.6), (x + 0.3, y, 125.8), (x + 0.1, y, 123.6 + rng.uniform(-0.5, 0.9))], [0.95, 0.8, 0.3], "bone", "head", count=4, sides=5, sub=0, share=1.5)
        if i not in (0, 4, 5):
            x, y = 13.6 + 6.4 * math.cos(a), 5.2 * math.sin(a)
            put(m, [(x, y, 115.8), (x + 0.2, y, 117.6), (x, y, 119.4 + rng.uniform(-0.8, 0.6))], [0.9, 0.75, 0.3], "bone", "jaw", count=4, sides=5, sub=0, share=1.5)
    # River blood never stops running out of it
    for i, (y, long, r) in enumerate(((-2.6, 20, 1.2), (0.3, 33, 1.7), (2.8, 15, 1.0))):
        put(m, [(18, y, 119), (22.4, y, 116), (21.5, y * 1.2, 108), (19.5, y * 1.5, 114 - long)], [r, r * 1.15, r * 0.9, r * 0.5], "gore", along(["jaw", "body"], [113, 104]), count=14, sides=7)

    # Arms: skin over bone, hands that have grown
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [90, 78])
        put(m, [f(p) for p in ((-1, 13, 111), (1, 19, 112), (0, 22.5, 103), (-2, 25.5, 94), (-3, 27, 85), (0, 28, 77), (4.5, 29, 67), (8, 30, 58))], [4, 6.2, 5.0, 4.1, 3.9, 4.2, 3.1, 2.5], "skin", arm, count=22, fuse="skin", sub=1, dead=(66, 48))
        m.add(ball(3.2, 3.0, 3.4, 8, 6), "skin", f((-5, 27, 84)), bone=f"fore_{s}", fuse="skin", sub=1)
        put(m, [f(p) for p in ((2.2, 21, 106), (2, 24, 98), (-0.4, 26.4, 90))], [2.2, 2.9, 1.2], "skin", f"arm_{s}", count=7, fuse="skin", sub=1)
        for k in (-1, 0, 1):
            put(m, [f(p) for p in ((3.2 + k, 30 + k, 73), (6.4 + k, 30.4 + k * 0.8, 65), (9.6 + k, 31 + k * 0.7, 56))], [0.5, 0.75, 0.6], "skin", f"fore_{s}", count=6, sides=5, fuse="skin", sub=1)
        hand(m, side, f((8.5, 30, 57)), f((0.42, 0.06, -1)), size=1.3, seed=5 + side, curl=0.42, dead=(66, 48))
    # Legs
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda p: (p[0], p[1] * side, p[2])
        leg = along(["hips", f"leg_{s}", f"shin_{s}"], [72, 62, 34]) if False else along([f"leg_{s}", f"shin_{s}"], [45, 32])
        put(m, [f(p) for p in ((0, 8.5, 70), (1.5, 10, 60), (3, 10.6, 48), (5, 11, 39), (1.5, 11, 30), (-1, 11.4, 19), (-1, 11.5, 9))], [8.6, 8.2, 6.2, 5.5, 5.6, 4.2, 3.4], "skin", leg, count=20, fuse="skin", sub=1, dead=(30, 4))
        m.add(ball(2.6, 3.4, 3.6, 9, 7), "skin", f((8.8, 11, 38.5)), bone=f"shin_{s}", fuse="skin", sub=1)
        foot = [f(p) for p in ((-5, 11.5, 4), (0, 11.5, 5.5), (7, 12.4, 3.8), (13, 13.2, 2.4))]
        put(m, foot, [3.0, 3.8, 3.6, 2.6], "skin", f"foot_{s}", dead=(30, 4), count=9, fuse="skin", sub=1, flat=1.0)
        for i in range(5):
            y = 9.4 + i * 1.95
            put(m, [f((11, y, 2.6)), f((15, y * 1.03, 2.2)), f((17.6 - abs(i - 1) * 0.9, y * 1.05, 1.2))], [1.4, 1.2, 0.7], "skin", f"foot_{s}", dead=(30, 4), count=5, sides=6, fuse="skin", sub=1)

    # Trousers, torn off below the knee, and a belt of rope
    for side, s, hem, seed in ((1, "l", 27, 2), (-1, "r", 41, 7)):
        rows = [(0.5, 10.2, 9.4, 69), (2, 10, 9.6, 60), (3.4, 9.2, 9.0, 50), (4.4, 8.8, 8.7, 41 if hem < 35 else 46), (3, 9.6, 9.4, hem)]
        m.add(skirt(rows, seed, 9, 22, 0.05, thick=1.1), "cloth", (0, side * 10, 0), bone=along([f"leg_{s}", f"shin_{s}"], [46, 32]), sub=2, tint=(0.62, 0.66, 0.72), group=f"leg{s}", share=0.8, cuts=True)
    m.add(skirt([(1.2, 15.2, 18.2, 74), (1, 14.4, 18.4, 69), (0.5, 13.6, 18, 62), (0.5, 12.8, 17.4, 56)], 4, 3, 26, 0.03, thick=1.2), "cloth", bone=along(["hips", "hips"], [70, 60]), sub=2, tint=(0.62, 0.66, 0.72), share=0.7)
    ring = [on_body(trunk, a, 72.5 + 1.2 * math.sin(math.radians(a * 2)), 1.0) for a in range(0, 361, 24)]
    put(m, ring, [1.25] * 3, "rope", "hips", count=40, sides=8, thick=1.25, sub=1)

    # The stone that they gave him, and the rope that held
    at = (-20.5, 2, 84)
    m.add(rock(7.2, 13.5, 14.5, 8, 0.07, 14, 10), "stone", at, (0, 10, 12), bone="stone", sub=2, share=1.1)
    for a, b in ((0, 1), (1, 0)):
        loop = [(at[0] + 8.8 * math.cos(t) + 0.5, at[1] + 14.8 * math.sin(t) * a, at[2] + 15.6 * math.sin(t) * b) for t in (math.tau * i / 12 for i in range(13))]
        put(m, loop, [1.2] * 3, "rope", "stone", count=34, sides=7, thick=1.2)
    noose = [(-9, 4, 117), (-3, 9, 117.5), (4, 7.4, 115.5), (8, 0, 113.4), (4, -7.4, 115.5), (-3, -9, 117.5), (-9, -4, 117), (-11, 0, 115), (-9, 4, 117)]
    put(m, noose, [1.35] * 3, "rope", "body", count=34, sides=8, thick=1.35)
    put(m, [(-10, 0, 116), (-14, 1, 108), (-19, 2, 101), (-20, 2, 98)], [1.3] * 3, "rope", along(["body", "stone"], [112, 104]), count=14, sides=8, thick=1.3)
    knot(m, (-11.4, 0.4, 115), 2.3, "rope", "body", thick=1.2)

    # A net over one shoulder, with its corks
    over = lambda u, v: on_body(trunk, 22 - u * 165, 115 - v * 52 * (0.55 + 0.45 * u) - 3 * math.sin(u * math.pi), 1.4 + 1.8 * abs(math.sin(u * 9 + v * 5)))
    for i in range(9):
        for way in (1, -1):
            line = [(u, v) for u, v in ((i / 6 - 0.17 + way * k * 0.06, k / 9) for k in range(10)) if -0.02 <= u <= 1.02]
            if len(line) > 2:
                put(m, [over(u, v) for u, v in line], [0.6] * 3, "rope", spine, count=len(line) * 2, sides=4, thick=0.6, tint=(0.8, 0.84, 0.66), sub=0, detail=0.4, share=0.8)
    for u in (0.05, 0.3, 0.55, 0.8):
        x, y, z = over(u, 1)
        m.add(cylinder(2.1, 3.6, sides=10), "wood", (x, y, z - 2), (18, 20, u * 200), bone="hips", sub=1, tint=(1.5, 1.1, 0.8))

    # Hair, and weeds in it
    roots = [((9.5 + 7.5 * math.cos(a), 7.0 * math.sin(a), 142.5 - 0.8 * (i % 2)), (math.cos(a), math.sin(a), 0.15)) for i, a in enumerate(math.radians(38 + 17.5 * k) for k in range(17))]
    for name, chosen in (("lock_l", [r for r in roots if r[0][1] > 1.5 and r[0][0] > 4]), ("lock_r", [r for r in roots if r[0][1] < -1.5 and r[0][0] > 4]), ("lock_b", [r for r in roots if r[0][0] <= 4 or abs(r[0][1]) <= 1.5])):
        strands(m, chosen, len(name) + len(chosen), along(["head", f"{name}1", f"{name}2"], [140, 130, 114]), 36, width=2.5)
    m.add(ball(10.6, 8.9, 7.4, 14, 9), "hair", (8.2, 0, 138.6), (0, -14, 0), bone="head", sub=1, path=[(20, 0, 144), (6, 0, 146), (-3, 0, 138)])
    strands(m, [((3, 16, 116), (0.3, 1, 0.1)), ((-4, 15, 116), (-0.3, 1, 0.1)), ((8, -14, 114), (1, -0.5, 0)), ((16, 4, 92), (1, 0.3, 0))], 31, "body", 30, "weed", 1.5, 0.3)
    # Leeches and mussels that have settled on him
    for angle, z in ((-38, 88), (50, 80), (-75, 98), (115, 90), (28, 99)):
        x, y, z = on_body(trunk, angle, z, 0.5)
        put(m, [(x, y, z + 3), (x * 1.03 + 0.8, y * 1.05, z), (x, y * 1.02, z - 4)], [0.8, 1.5, 0.6], "leech", spine, count=7, sides=7)

    m.blood((20, 0, 112), 13, 1.0)
    m.blood((22, 0, 80), 11, 0.9)
    m.blood((14, 31, 48), 12, 0.95)
    m.blood((14, -31, 48), 13, 1.0)
    m.blood((6, -10, 42), 9, 0.7)


# What nests in the drowned

def frame_at(origin, forward, up, size):
    """A function from the space of a part, +X forward and +Z up, into that of the character."""
    x = np.array(forward, float) / np.linalg.norm(forward)
    z = np.array(up, float) - x * (x @ np.array(up, float))
    z /= np.linalg.norm(z)
    axes, origin = np.stack([x, np.cross(z, x), z], axis=1), np.array(origin, float)
    place = lambda p: tuple(origin + axes @ (np.array(p, float) * size))
    place.axes, place.size = axes, size
    return place


def moved(place, shape):
    return [place(v) for v in shape[0]], shape[1]


def by_path(path, bones, stops, soft=0.06):
    """Weights along a path: bones[i] rules from stops[i - 1] to stops[i], as shares of its length."""
    path = np.array(path, float)
    span = np.diff(path, axis=0)
    length = np.linalg.norm(span, axis=1)
    start = np.concatenate([[0], np.cumsum(length)])

    def weigh(p):
        t = np.clip(np.einsum("ij,ij->i", np.array(p) - path[:-1], span) / length ** 2, 0, 1)
        k = int(np.linalg.norm(path[:-1] + span * t[:, None] - p, axis=1).argmin())
        at = (start[k] + t[k] * length[k]) / start[-1]
        left, pairs = 1.0, []
        for name, stop in zip(bones, [*stops, 9]):
            part = left * (1 - smooth_step(stop - soft, stop + soft, at))
            pairs.append((name, part))
            left -= part
        return share(*pairs)
    return weigh


def face(m, place, bone, jaw=None, fuse="skin", gape=1.0, eyes=None, seed=1, tint=(1, 1, 1), colors="DROWNED", teeth=True, **more):
    """A head about 20 wide in its own space, with the mouth open. eyes is a glow, or nothing for empty sockets."""
    s, jaw = place.size, jaw or bone
    look = dict(fuse=fuse, tint=tint, colors=colors, **more)
    line = lambda points, radii, where=bone, **options: put(m, [place(p) for p in points], [r * s for r in radii], "skin", where, **{**look, **options})
    m.add(moved(place, ball(10, 8.2, 9.8, 16, 12)), "skin", bone=bone, sub=2, **look)
    m.add(moved(place, tuple([[(x + 5.5, y, z - 4) for x, y, z in ball(6, 6.2, 6.5, 12, 9)[0]], ball(6, 6.2, 6.5, 12, 9)[1]])), "skin", bone=bone, sub=2, **look)
    for side in (1, -1):
        f = lambda *p: (p[0], p[1] * side, p[2])
        line([f(9, 1.5, 2.6), f(8.4, 5, 3.0), f(3.5, 7.9, 0.6)], [1.5, 1.7, 1.2], sides=6)
        line([f(10, 3, -4.8), f(7.6, 6.6, -4), f(1.5, 8.2, -3.4)], [1.1, 1.9, 1.1], sides=6)
        m.press(place(f(11, 3.7, -0.5)), 3.5 * s, 4.6 * s, tuple(-place.axes[:, 0]), fuse)
        m.press(place(f(5, 8.8, -7.5)), 4.4 * s, 2.0 * s, tuple(-side * place.axes[:, 1]), fuse)
        if eyes:
            m.add(moved(place, ([(x + 7.9, y + side * 3.7, z - 0.6) for x, y, z in ball(1.8, 1.8, 1.8, 10, 8)[0]], ball(1.8, 1.8, 1.8, 10, 8)[1])), "eye", bone=bone, sub=1, share=0.6, color=eyes, glow=0.75)
    line([(9.5, 0, 2.5), (12.4, 0, -1.5), (12, 0, -3.9)], [1.0, 1.2, 1.5], count=6, sides=6)
    low = -7.5 - 11.5 * gape
    line([(0, 7.2, -8), (5.5, 6.6, low * 0.72 - 1.5), (10.5, 3.6, low - 1), (12, 0, low - 1.8), (10.5, -3.6, low - 1), (5.5, -6.6, low * 0.72 - 1.5), (0, -7.2, -8)], [1.7, 2.0, 2.0, 2.3, 2.0, 2.0, 1.7], jaw, count=17)
    throat = ball(6.3, 5.5, 2.5 + 5.2 * gape, 12, 9)
    m.add(moved(place, ([(x + 3.4, y, z - 8 - 5 * gape) for x, y, z in throat[0]], throat[1])), "gore", bone=jaw, sub=1, tint=(0.34, 0.3, 0.34))
    rng = random.Random(seed)
    for i in range(9 if teeth else 0):
        a = math.radians(-62 + i * 15.5)
        for top in (True, False):
            if rng.random() < 0.82:
                x, y = 4.4 + 6.6 * math.cos(a), 5.3 * math.sin(a)
                z, way = (-7.4, -1) if top else (low + 0.4, 1)
                long = rng.uniform(2.6, 4.4)
                put(m, [place((x, y, z)), place((x + 0.3, y, z + way * long * 0.5)), place((x, y, z + way * long))], [0.95 * s, 0.8 * s, 0.25 * s], "bone", bone if top else jaw, count=4, sides=5, sub=0, share=1.5)


def sunk(m, at, out, up, size, bone, seed, arms=(1, -1), lean=0.5, colors="DROWNED"):
    """One of the drowned women, grown into the body up to her ribs. She looks along `out` and reaches for help."""
    # A skin of her own: one that touched a leg would be torn along with it
    own = f"sunk{seed}"
    place, rng = frame_at(at, out, up, size), random.Random(seed)
    line = lambda points, radii, **options: put(m, [place(p) for p in points], [r * size for r in radii], "skin", bone, fuse=own, colors=colors, **options)
    m.add(moved(place, loft([(-4, 0, -14, 10, 15), (-2, 0, 0, 10, 15), (0, 0, 10, 10, 16), (1, 0, 18, 8.5, 15), (2, 0, 23, 5, 8), (3, 0, 26, 0, 0)], 14)), "skin", bone=bone, fuse=own, sub=2, colors=colors)
    for i in range(4):
        for side in (1, -1):
            z = 15 - i * 4.6
            line([(10 + lean, side * 2, z - 2), (8, side * 9, z), (0, side * 14.6, z + 2)], [1.0, 1.7, 1.2], count=8, sides=6)
    line([(2, 0, 20), (6 + lean * 4, 0, 27), (9 + lean * 6, 0, 33)], [6, 4.6, 5], count=8)
    neck = place((10 + lean * 8, 0, 41))
    way = place.axes @ np.array([1.0, rng.uniform(-0.25, 0.25), -0.05])
    head = frame_at(neck, way, place.axes @ np.array([0.1, rng.uniform(-0.3, 0.3), 1.0]), size)
    face(m, head, bone, fuse=own, gape=rng.uniform(0.7, 1.15), seed=seed, colors=colors)
    for side in arms:
        reach = [(1, side * 14, 18), (4, side * 20, 15), (13, side * 27, rng.uniform(6, 14)), (25, side * 26, rng.uniform(14, 24)), (37, side * 20, rng.uniform(22, 34))]
        line(reach, [5.0, 5.2, 3.7, 3.6, 2.4], count=20)
        a, b = np.array(place(reach[-2])), np.array(place(reach[-1]))
        hand(m, side, b - (b - a) * 0.03, b - a + np.array([0, 0, 2.0]), size=1.2 * size, seed=seed + side, bone=bone, fuse=own, curl=0.2, spread_out=1.5, front=tuple(place.axes[:, 2]), colors=colors)
    roots = [(head((6.5 * math.cos(a), 6.5 * math.sin(a), 7.8)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.2]))) for a in (math.radians(d) for d in range(60, 301, 24))]
    strands(m, roots, seed, bone, 30 * size, width=2.5 * size)
    m.add(moved(head, ([(x - 1.2, y, z + 2.6) for x, y, z in ball(10.4, 8.8, 7.8, 14, 9)[0]], ball(10.4, 8.8, 7.8, 14, 9)[1])), "hair", bone=bone, sub=1, path=[head((10, 0, 8)), head((-3, 0, 11)), head((-12, 0, 2))])


def crawler_bones(m, legs, parent="hips"):
    """legs: name to (root, knee, tip). The tip is no bone: acting only needs to know where it stands."""
    m.tips, m.curled = {}, {}
    for name, (root, knee, tip) in legs.items():
        m.bone(f"leg_{name}", root, parent)
        m.bone(f"shin_{name}", knee, f"leg_{name}")
        m.tips[name] = tip
    m.extra = brood_acting.many_legs


def broodling(m):
    """What hatches: a swollen sac with the face of a child that never was, running on eight long fingers."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 21), "root")
    m.bone("body", (2, 0, 21), "hips")
    m.bone("head", (9, 0, 22), "body")
    m.bone("jaw", (11, 0, 18), "head")
    m.bone("tail", (-5, 0, 24), "hips")
    m.chain(["tail"], (-27, 0, 29), 0.5, 0.6)
    legs, rng = {}, random.Random(4)
    for k, angle in enumerate((26, 62, 104, 146), 1):
        for side, s in ((1, "l"), (-1, "r")):
            a = math.radians(angle)
            way = lambda r, z: (r * math.cos(a) + 1, side * r * math.sin(a), z)
            legs[f"{k}{s}"] = (way(7, 19), way(21 + (k == 1) * 3, 37 - 2 * abs(k - 2)), way(37 + (k in (1, 4)) * 4, 0))
    crawler_bones(m, legs)
    m.add(ball(11, 9.5, 8, 14, 10), "skin", (2, 0, 20), bone="hips", fuse="skin", sub=2, colors="SWOLLEN")
    m.add(ball(16, 14, 13, 18, 12), "egg", (-16, 0, 27), (0, 14, 0), bone="tail", fuse="skin", sub=2, detail=1.3)
    m.press((-5, 0, 32), 9, 2.5, (0, 0, -1), "skin")
    place = frame_at((15.5, 0, 24), (1, 0, -0.12), (0.1, 0, 1), 0.82)
    face(m, place, "head", "jaw", gape=0.75, eyes=(1.0, 0.55, 0.30), seed=9, colors="SWOLLEN")
    for y, z, r in ((1.6, 30.5, 1.15), (-1.6, 30.5, 1.15), (4.6, 29.6, 0.9), (-4.6, 29.6, 0.9)):
        m.add(ball(r, r, r, 9, 7), "eye", (21.2 - abs(y) * 0.5, y, z), bone="head", sub=1, share=0.5, color=(1.0, 0.55, 0.30), glow=0.75)
    for name, (root, knee, tip) in legs.items():
        root, knee, tip = (np.array(p, float) for p in (root, knee, tip))
        half, low = knee + (tip - knee) * 0.5 + np.array([0, 0, 2.5]), knee + (tip - knee) * 0.86
        line = [tuple(p) for p in (root * 0.8 + np.array([0, 0, 4]), root + (knee - root) * 0.5 + np.array([0, 0, 2]), knee, (knee + half) / 2, half, low)]
        path = path_points(line, 16)
        bone = by_path(path, [f"leg_{name}", f"shin_{name}"], [0.47])
        put(m, line, [3.4, 2.1, 2.9, 1.9, 2.3, 1.5], "skin", bone, count=16, fuse="skin", sub=1, colors="DROWNED", dead=(14, 2))
        put(m, [low - (tip - low) * 0.5, low + (tip - low) * 0.4, tip], [1.25, 1.1, 0.0], "horn", f"shin_{name}", count=6, sides=7, sub=1)
    m.gash([(-28, -3, 33), (-17, 0, 41.5), (-7, 2, 35)], 1.6, 1.5, only="skin")
    strands(m, [(place((-2, y, 9)), (-0.4, y, 0.6)) for y in (-6, -3, 0, 3, 6)], 5, "head", 15, width=1.5)
    for i in range(7):
        a = rng.uniform(0, math.tau)
        x, y = -16 + 15 * math.cos(a), 13 * math.sin(a)
        put(m, [(x, y, 24), (x * 1.05 - 1, y * 1.12, 17), (x * 1.06, y * 1.1, 17 - rng.uniform(4, 9))], [1.0, 0.8, 0.3], "silk", "tail", count=8, sides=5)
    m.blood((20, 0, 12), 9, 1.0)
    m.blood((-14, 2, 42), 8, 0.7)


def brood_egg(m):
    """One of her eggs on its own, where she dropped it. Something looks out of it."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 2), "root")
    m.bone("body", (0, 0, 14), "hips")
    m.bone("head", (0, 0, 34), "body")
    weigh = along(["hips", "head"], [16, 44])
    m.add(loft([(0, 0, 0, 0, 0), (0, 0, 0.5, 20, 21), (0, 0, 8, 29, 31), (0, 0, 22, 33, 34), (1, 0, 38, 29, 30), (1, 0, 52, 19, 20), (0, 0, 61, 8, 8), (0, 0, 64, 0, 0)], 18), "egg", bone=weigh, fuse="skin", sub=2, detail=1.0)
    place = frame_at((23, 3, 33), (1, 0.12, 0.25), (-0.25, 0.1, 1), 1.15)
    face(m, place, weigh, gape=0.8, colors="SWOLLEN", seed=12, eyes=(1.0, 0.55, 0.30))
    hand(m, 1, (21, -14, 27), (0.5, -0.4, 1.0), size=0.9, bone="hips", curl=0.1, spread_out=1.4, front=(0.2, -1, 0), colors="SWOLLEN", claws=None)
    m.gash([(8, 12, 60), (15, 17, 48), (20, 21, 34)], 2.6, 2.4, only="skin")
    for i in range(12):
        a = math.tau * i / 12 + 0.2 * math.sin(i * 5)
        x, y = math.cos(a), math.sin(a)
        put(m, [(x * 27, y * 28, 40 + 8 * math.sin(i * 3)), (x * 32, y * 33, 24), (x * 31.5, y * 32.5, 9), (x * 40, y * 41, 2.5), (x * (54 + 8 * math.sin(i * 7)), y * (54 + 8 * math.cos(i * 4)), 0.6)], [1.0, 2.0, 2.4, 2.0, 0.6], "silk", "hips", count=12, sides=6)
    m.blood((24, 14, 30), 16, 0.9)
    m.blood((14, 0, 2), 24, 0.7)


SACS = (((-96, 6, 288), 33), ((-142, -44, 284), 28), ((-150, 42, 276), 30), ((-64, -52, 270), 25), ((-192, -6, 262), 27), ((-70, 62, 262), 23))


def broodmother(m):
    """The women who were given to the river, grown together around what they carried. One of them still stands upright in front
    and does the looking. Behind her hangs a belly full of eggs."""
    shade = "SWOLLEN"
    place = frame_at((44, 0, 158), (1, 0, -0.16), (0.16, 0, 1), 1.9)
    body = lambda x, y, z: place((x, y, z - 76))
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 138), "root")
    m.bone("body", body(0, 0, 80), "hips")
    m.bone("head", body(1, 0, 119), "body")
    skull = frame_at(body(13, 0, 136), (1, 0, -0.18), (0.18, 0, 1), 2.15)
    m.bone("jaw", skull((1, 0, -8)), "head")
    m.bone("tail", (-34, 0, 168), "hips")
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"arm_{s}", body(1, 18 * side, 112), "body")
        m.bone(f"fore_{s}", body(5, 31 * side, 88), f"arm_{s}")
        m.bone(f"palm_{s}", body(27, 30 * side, 68), f"fore_{s}")
        m.bone(f"fang_{s}", skull((3, 6.4 * side, -7)), "head")
    for name, x, y in (("lock_l", 5, 8.5), ("lock_r", 5, -8.5), ("lock_b", -9, 0)):
        m.bone(f"{name}1", skull((x, y, 5)), "head")
        m.bone(f"{name}2", skull((x * 1.4, y * 1.35, -12)), f"{name}1")
        m.bone(f"{name}3", skull((x * 1.5, y * 1.45, -28)), f"{name}2")
        m.chain([f"{name}1", f"{name}2", f"{name}3"], skull((x * 1.5, y * 1.5, -44)), 0.10, 0.7)
    for i, (at, size) in enumerate(SACS, 1):
        m.bone(f"sac_{i}", (at[0], at[1], at[2] - size * 0.75), "tail")
    legs = {}
    for k, (angle, root, knee, tip) in enumerate(((34, 52, 158, 232), (68, 56, 168, 214), (106, 54, 172, 222), (142, 50, 168, 246)), 1):
        for side, s in ((1, "l"), (-1, "r")):
            a = math.radians(angle)
            way = lambda r, z, x=10: (r * math.cos(a) + x, side * r * math.sin(a), z)
            legs[f"{k}{s}"] = (way(root, 138), way(knee, (262, 274, 280, 268)[k - 1]), way(tip, 0))
    crawler_bones(m, legs)

    # The trunk that all of them share, and the belly
    m.add(ball(70, 60, 46, 20, 14), "bloated", (8, 0, 140), bone="hips", fuse="skin", sub=2, colors=shade)
    put(m, [(-10, 0, 146), (-45, 0, 166), (-80, 0, 178)], [40, 32, 46], "bloated", along(["hips", "tail"], [-16, -52], 0), count=8, sides=16, fuse="skin", sub=2, colors=shade)
    m.add(ball(116, 104, 98, 24, 16), "bloated", (-126, 0, 186), (0, 10, 0), bone="tail", fuse="skin", sub=2, colors=shade)
    m.add(ball(70, 76, 58, 18, 12), "bloated", (-112, 4, 128), bone="tail", fuse="skin", sub=2, colors=shade)
    m.add(ball(46, 42, 40, 16, 10), "bloated", (-216, 0, 158), bone="tail", fuse="skin", sub=2, colors=shade)
    for y, z in ((-15, 148), (15, 148), (0, 168), (0, 136)):
        put(m, [(-238, y * 0.8, z), (-262, y * 1.2, z - 4), (-280, y * 1.7, z - 14)], [15, 10, 2], "chitin", "tail", count=8, sides=10, sub=1)
    # Folds where the belly hangs from the trunk, and scars that it has outgrown
    for i in range(9):
        a = math.radians(-120 + i * 30)
        m.press((-50, 48 * math.sin(a), 168 + 44 * math.cos(a)), 17, 5, None, "skin")
    m.gash([(-60, 88, 190), (-112, 104, 176), (-170, 92, 196)], 8, 6, stitches=11, only="skin")
    m.gash([(-90, -96, 150), (-140, -106, 186), (-176, -84, 226)], 7, 6, stitches=10, only="skin")
    m.gash([(36, 30, 176), (4, 52, 166), (-24, 46, 158)], 6, 5, stitches=9, only="skin")

    # Sacs that will burst. What they leave behind lies under them: a torn crater.
    rng = random.Random(21)
    for i, (at, size) in enumerate(SACS, 1):
        out = np.array(at) - np.array([-126, 0, 176.0])
        out /= np.linalg.norm(out)
        low = np.array(at) - out * size * 0.55
        m.press(tuple(low), size * 1.25, size * 0.55, tuple(-out), "skin")
        up = frame_at(low, np.cross(out, [0.3, 1, 0.1]), out, size)
        m.add(moved(up, loft([(0, 0, -0.5, 0, 0), (0, 0, -0.44, 0.62, 0.62), (0, 0, -0.1, 0.74, 0.74), (0, 0, 0.02, 0.6, 0.6), (0, 0, -0.14, 0.5, 0.5), (0, 0, -0.3, 0, 0)], 14)), "flesh", bone="tail", sub=1)
        for j in range(9):
            a = math.tau * j / 9 + rng.uniform(-0.2, 0.2)
            x, y = math.cos(a), math.sin(a)
            put(m, [up((x * 0.7, y * 0.7, -0.2)), up((x * 0.88, y * 0.88, 0.12)), up((x * 1.1, y * 1.1, 0.16 + rng.uniform(-0.05, 0.2)))], [size * 0.17, size * 0.13, size * 0.02], "flesh", "tail", count=7, sides=7, flat=0.5)
        m.add(moved(up, loft([(0, 0, -0.16, 0, 0), (0, 0, -0.12, 0.52, 0.52), (0, 0, 0.2, 0.86, 0.9), (0.03, 0, 0.62, 1.0, 1.0), (0.06, 0.02, 1.04, 0.86, 0.84), (0.08, 0.03, 1.36, 0.48, 0.48), (0.08, 0.03, 1.5, 0, 0)], 16)), "egg", bone=f"sac_{i}", sub=2, share=1.1, lit=0.30, middle=up((0.35, 0.1, 0.62)), wide=size * 1.25)

    # Legs: what was thighs and shins once, pulled out to twice their length, with the bone coming through at the end
    for name, (root, knee, tip) in legs.items():
        side = 1 if name[1] == "l" else -1
        root, knee, tip = (np.array(p, float) for p in (root, knee, tip))
        inner = root * np.array([0.72, 0.72, 1])
        out = knee - root
        out[2] = 0
        out /= np.linalg.norm(out)
        half, low = knee + (tip - knee) * 0.42 + out * 9, knee + (tip - knee) * 0.74
        line = [tuple(p) for p in (inner, root + np.array([0, 0, 8]), root + (knee - root) * 0.52 + np.array([0, 0, 5]), knee - (knee - root) * 0.1, knee, (knee + half) / 2 + out * 3, half, low)]
        path = path_points(line, 22)
        bones = by_path(path, [f"leg_{name}", f"shin_{name}"], [0.47])
        dead = dict(colors="DROWNED", dead=(170, 70), flush=(np.array([0, 0, 140.0]), 95, 190))
        put(m, line, [24, 22, 18, 9.5, 12.5, 7.5, 11.5, 5], "skin", bones, count=24, sides=12, fuse="skin", sub=2, **dead)
        # Muscle and kneecap
        mid = root + (knee - root) * 0.45
        put(m, [tuple(root + np.array([0, 0, 16])), tuple(mid + np.array([0, 0, 13])), tuple(knee + np.array([0, 0, 3]))], [6, 11.5, 4], "skin", f"leg_{name}", count=10, sides=9, fuse="skin", **dead)
        m.add(ball(8.5, 8.5, 8, 10, 8), "skin", tuple(knee + out * 7 + np.array([0, 0, 2])), bone=f"shin_{name}", fuse="skin", sub=1, **dead)
        put(m, [tuple((knee + half) / 2 - out * 5), tuple(half - out * 7), tuple(low - out * 2)], [3, 9, 3], "skin", f"shin_{name}", count=9, sides=9, fuse="skin", **dead)
        for j in (-1, 1):
            across = np.array([-out[1], out[0], 0]) * j
            put(m, [tuple(half + across * 7), tuple((half + low) / 2 + across * 7), tuple(low + across * 4)], [1.2, 1.8, 1.4], "skin", f"shin_{name}", count=8, sides=6, fuse="skin", **dead)
        spike = [low - (tip - low) * 0.5, low, low + (tip - low) * 0.45 + out * 3, tip]
        put(m, [tuple(p) for p in spike], [5.6, 5.8, 4.3, 0], "bone", f"shin_{name}", count=14, sides=10, sub=1, share=1.2)
        for j in range(7):
            a = math.tau * j / 7
            c = np.array([math.cos(a), math.sin(a), 0])
            put(m, [tuple(low + c * 6 + np.array([0, 0, 6])), tuple(low + c * 7.6 - np.array([0, 0, 3])), tuple(low + c * 7 - np.array([0, 0, rng.uniform(9, 17)]))], [2.6, 2.3, 0.3], "flesh", f"shin_{name}", count=7, sides=6, flat=0.5)
        m.blood(tuple(low - np.array([0, 0, 8])), 24, 0.95)
        # The skin did not stretch as far as the bone did
        if name in ("1r", "2l", "3r", "4l", "1l"):
            a, b = (half, low) if name in ("1l", "3r") else (mid, root + (knee - root) * 0.86)
            up = out * 9 if name in ("1l", "3r") else np.array([0, 0, 13.0])
            shift = np.array([-out[1], out[0], 0]) * side * -5
            m.gash([tuple(a + (b - a) * u + up * (1 - 0.35 * u) + shift) for u in (-0.1, 0.3, 0.7, 1.0)], 7, 5, stitches=0 if name != "2l" else 9, only="skin")
        # Barbs, and silk that stuck
        for j in range(3):
            p = root + (knee - root) * (0.45 + 0.2 * j) + np.array([0, 0, 10.0])
            put(m, [tuple(p), tuple(p + np.array([0, 0, 9]) + out * 2), tuple(p + np.array([0, 0, 17]) + out * 7)], [3.2, 2.0, 0], "horn", f"leg_{name}", count=6, sides=7)
        if name[0] in "24":
            a, b = root + (knee - root) * 0.3, root + (knee - root) * 0.85
            grid = [[tuple(a + (b - a) * u - np.array([0, 0, 6 + (30 + 26 * math.sin(u * 7 + side)) * v * (1 - 0.35 * abs(u - 0.5))]) + out * 3 * math.sin(v * 5 + u * 8)) for u in (0, 0.12, 0.25, 0.37, 0.5, 0.62, 0.75, 0.87, 1)] for v in (0, 0.25, 0.5, 0.75, 1)]
            for u in range(9):
                put(m, [row[u] for row in grid], [1.5, 1.1, 0.9, 0.3], "silk", f"leg_{name}", count=9, sides=5)
            for v in (1, 2, 3):
                put(m, grid[v], [0.9] * 3, "silk", f"leg_{name}", count=12, sides=5)

    # The one in front
    trunk = [(-4, 0, 66, 15, 19), (-1, 0, 76, 10.5, 13), (0, 0, 84, 8, 11), (0, 0, 92, 9, 13), (0, 0, 101, 11.5, 16), (-1, 0, 109, 10.5, 17.5), (-0.5, 0, 114, 7, 10), (1, 0, 118, 4.5, 5), (1, 0, 119, 0, 0)]
    bend = lambda p: along(["hips", "body"], [156, 186])(p)
    look = dict(fuse="woman", colors="DROWNED")
    line = lambda points, radii, bone, **options: put(m, [body(*p) for p in points], [r * 1.9 for r in radii], options.pop("paint", "skin"), bone, **{**look, **options})
    m.add(([body(*v) for v in loft(trunk, 18)[0]], loft(trunk, 18)[1]), "skin", bone=bend, sub=2, path=[body(0, 0, 66), body(0, 0, 119)], **look)
    for i in range(6):
        z, drop = 107 - i * 4.3, 5 + i * 1.3
        for side in (1, -1):
            line([on_body(trunk, a * side, z - drop * (1 - abs(a) / 150) + 2, 0.1) for a in (20, 48, 80, 115, 150)], [0.9, 1.5, 1.6, 1.4, 0.8], "body", count=12, sides=7)
    for i in range(9):
        x, _, rx, _ = outline_at(trunk, 74 + i * 5)
        line([(x - rx + 1, 0, 74 + i * 5), (x - rx - 2.6, 0, 73.4 + i * 5)], [2.0, 1.2], bend, count=3, sides=7)
    for side in (1, -1):
        line([(7, 2.5 * side, 112), (6, 10 * side, 114), (1, 18 * side, 114)], [1.2, 1.5, 1.7], "body", sides=7)
        line([(-9, 6 * side, 111), (-10.5, 10 * side, 105), (-9.5, 8 * side, 97)], [2.0, 3.8, 1.5], "body", flat=0.9)
    m.gash([body(10, 2, 84), body(11, -1, 76), (74, -4, 148), (62, -2, 112)], 9, 8, stitches=0)
    for i, (y, long) in enumerate(((-8, 46), (1, 66), (9, 38), (-3, 54))):
        put(m, [(70, y, 146), (84, y * 1.3, 138 - i * 3), (84, y * 1.7, 118), (76, y * 1.5, 138 - long)], [4, 5.4, 4.6, 2], "gore", "hips", count=14, sides=9)
    # What is left of the white dress she was given for it
    hem = skirt([(0.4, 12.9, 19.0, 109), (0.4, 13.0, 18.0, 103), (0.2, 11.2, 15.6, 96), (0, 11.0, 14.6, 89)], 8, 7, 30, 0.05, thick=0.9)
    m.add(([body(*v) for v in hem[0]], hem[1]), "cloth", bone="body", sub=2, colors="LINEN", tint=(1.5, 1.35, 1.25))
    gown = skirt([(-3, 14.5, 17.5, 83), (-4, 19, 24, 75), (-8, 26, 31, 64), (-12, 31, 36, 52)], 5, 15, 40, 0.07, math.radians(38), math.radians(322), thick=0.9)
    m.add(([body(*v) for v in gown[0]], gown[1]), "cloth", bone=along(["hips", "body"], [156, 178]), sub=2, colors="LINEN", tint=(1.5, 1.35, 1.25))

    # Neck, head, and a mouth that opens further than a mouth should
    line([(0, 0, 112), (4, 0, 119), (9, 0, 128)], [6, 4.2, 4.6], along(["body", "head"], [224, 240]), sub=2)
    for side in (1, -1):
        line([(5, 1.5 * side, 112), (8, 3 * side, 119), (8, 4.6 * side, 127)], [0.9, 1.2, 1.0], along(["body", "head"], [224, 240]), sides=6)
    glow = (1.0, 0.30, 0.12)
    face(m, skull, "head", "jaw", fuse="woman", gape=1.45, eyes=glow, seed=33, teeth=True)
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: skull((p[0], p[1] * side, p[2]))
        for x, y, z, r in ((9.0, 1.9, 4.6, 1.15), (7.6, 4.8, 5.0, 1.0), (6.4, 6.6, 2.4, 0.8)):
            m.add(ball(r * 2.15, r * 2.15, r * 2.15, 10, 8), "eye", f(x, y, z), bone="head", sub=1, share=0.6, color=glow, glow=0.85)
        put(m, [f(2, 6.6, -5), f(6, 9.6, -8), f(11, 9.2, -14), f(14.5, 5.0, -19)], [3.2, 4.6, 3.6, 0], "chitin", f"fang_{s}", count=14, sides=10, sub=1)
        put(m, [f(4, 8.4, -7), f(7.5, 10.4, -12), f(8.5, 8.6, -18)], [2.0, 2.2, 0], "horn", f"fang_{s}", count=9, sides=8, sub=1)
    for i, (y, long, r) in enumerate(((-3.4, 24, 1.3), (0.4, 38, 1.9), (3.2, 18, 1.2))):
        low = -26.0
        put(m, [skull((6, y, low + 2)), skull((12.5, y, low)), skull((12, y * 1.2, low - 8)), skull((10.5, y * 1.5, low - long))], [r * 2, r * 2.3, r * 1.8, r * 0.9], "gore", "jaw", count=14, sides=8)

    # Arms of the front one: too long, and the hands have learned to dig
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        points = [f(-1, 12, 110), f(1, 18.5, 112), f(2, 23, 104), f(4, 27.5, 96), f(5, 31, 87.5), f(12, 32, 81), f(20, 31.4, 74.5), f(27, 30, 68)]
        arm = by_path(path_points([body(*p) for p in points], 24), [f"arm_{s}", f"fore_{s}"], [0.50])
        line(points, [4, 5.6, 4.2, 3.3, 3.4, 3.6, 2.7, 2.2], arm, count=26, sides=10, sub=1, dead=(176, 138))
        line([f(3, 31.5, 89), f(4, 32.6, 86)], [2.6, 2.4], f"fore_{s}", count=3)
        a, b = np.array(body(*points[-2])), np.array(body(*points[-1]))
        hand(m, side, b, b - a + np.array([2, 0, -10.0]), size=2.5, fuse="woman", seed=40 + side, curl=0.35, spread_out=1.3, front=(0.5, 0, 1), dead=(176, 138))
        m.blood(tuple(b + np.array([16, 0, -14.0])), 30, 1.0)

    # Hair, down to the trunk
    roots = [(skull((9.6 * math.cos(a) - 1, 8.4 * math.sin(a), 7.6 - 0.9 * (i % 2))), tuple(skull.axes @ np.array([math.cos(a), math.sin(a), 0.2]))) for i, a in enumerate(math.radians(42 + 12.0 * k) for k in range(24))]
    middle = skull((0, 0, 0))
    for name, chosen in (("lock_l", [r for r in roots if r[0][1] > 5 and r[0][0] > middle[0] - 10]), ("lock_r", [r for r in roots if r[0][1] < -5 and r[0][0] > middle[0] - 10]), ("lock_b", [r for r in roots if r[0][0] <= middle[0] - 10 or abs(r[0][1]) <= 5])):
        high = skull((0, 0, 0))[2]
        strands(m, chosen, 50 + len(name) + len(chosen), along(["head", f"{name}1", f"{name}2", f"{name}3"], [high + 16, high + 2, high - 28, high - 62]), 104, width=5.2, wild=2.6)
    cap = ball(10.9, 9.3, 8.4, 16, 10)
    m.add(moved(skull, ([(x - 1.6, y, z + 2.8) for x, y, z in cap[0]], cap[1])), "hair", bone="head", sub=2, path=[skull((10, 0, 8)), skull((-3, 0, 12)), skull((-13, 0, 2))])

    # The others
    sunk(m, (-104, 92, 196), (0.35, 1, 0.1), (-0.1, 0.75, 1), 1.45, "tail", 61, lean=0.8)
    sunk(m, (-150, -88, 176), (-0.25, -1, 0.15), (-0.2, -0.9, 0.9), 1.4, "tail", 62, arms=(1, -1), lean=0.9)
    sunk(m, (20, -44, 158), (0.7, -0.8, 0.1), (0.25, -0.6, 1), 1.05, "hips", 63, arms=(1,), lean=0.5)
    sunk(m, (-212, 12, 196), (-1, 0.2, 0.3), (-0.7, 0.1, 1), 1.25, "tail", 64, arms=(1, -1), lean=0.6)

    # Silk over the belly
    def skin_at(a, t, out=0.0):
        """Around the belly: a from below over the left side, t from front to back."""
        x = -44 - 176 * t
        r = math.sqrt(max(0.05, 1 - ((x + 126) / 117) ** 2))
        return (x, (105 * r + out) * math.sin(a), 182 + (98 * r + out) * -math.cos(a))
    for i in range(20):
        a, t = rng.uniform(0.7, 5.5), rng.uniform(0.12, 0.5)
        turn = rng.uniform(-1.4, 1.4)
        put(m, [skin_at(a + turn * u, t + 0.42 * u, 1.5) for u in (0, 0.2, 0.4, 0.6, 0.8, 1)], [0.8, 1.7, 1.5, 0.6], "silk", "tail", count=16, sides=6)
    for i in range(16):
        x, y = rng.uniform(-190, -60), rng.uniform(-62, 62)
        z = 128 - 54 * math.sqrt(max(0.1, 1 - ((x + 112) / 84) ** 2 - (y / 84) ** 2))
        put(m, [(x, y, z + 12), (x + 1, y, z - 4), (x + 3, y * 1.02, z - rng.uniform(16, 44))], [3.2, 2.0, 0.5], "silk" if i % 2 else "gore", "tail", count=10, sides=6)
    m.blood((66, 0, 168), 46, 1.0)
    m.blood(body(10, 0, 100), 30, 0.95)
    for at, size in SACS:
        m.blood((at[0], at[1], at[2] - size * 0.7), size * 1.7, 0.85)
    m.blood((-118, 104, 168), 34, 0.9)
    m.blood((-140, -100, 176), 32, 0.9)
    m.blood((-120, 10, 84), 60, 0.8)
    m.palette, m.grain = 72, 2.2
