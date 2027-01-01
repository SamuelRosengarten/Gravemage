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
    """A fisher who went into the river tied to a stone. Nothing down there wasted him. The eels have moved in through the mouth, and it is they who are hungry."""
    from acting import unit
    from anatomy import crumple, lock, tube
    from anatomy import face as living_face
    from monstrous import drip, near_to, tooth

    human_bones(m, hip=(0, 9.5, 69), knee=(4, 11, 38), ankle=(-1, 11.5, 8), shoulder=(1, 19, 112), elbow=(-3, 27, 84), hand=(8, 30, 58), neck=117, weapon=False)
    m.bone("jaw", (9, 0, 127), "head")
    for name, x, y in (("lock_l", 6, 8), ("lock_r", 6, -8), ("lock_b", -6, 0)):
        m.bone(f"{name}1", (x, y, 134), "head")
        m.bone(f"{name}2", (x * 1.5, y * 1.3, 119), f"{name}1")
        m.chain([f"{name}1", f"{name}2"], (x * 1.5, y * 1.35, 100), 0.16, 0.8, behind=None)
    m.bone("stone", (-12, 2, 104), "body")
    m.chain(["stone"], (-19, 2, 80), 0.35, 1.0, behind=-6)
    for i, (at, parent) in enumerate((((21, 1, 119), "jaw"), ((23, 2, 108), "eel1"), ((23, 3, 97), "eel2"))):
        m.bone(f"eel{i + 1}", at, parent)
    m.chain(["eel1", "eel2", "eel3"], (26, 5, 86), 0.22, 0.7)
    wet = dict(fuse="skin", colors="DROWNED", tint=(1.04, 0.96, 1.06), sub=1)
    full = dict(fuse="skin", colors="SWOLLEN", tint=(0.92, 0.98, 0.92), sub=1)
    eel = dict(colors="PLUMES", tint=(1.25, 1.1, 1.1), sub=1)
    spine = along(["hips", "body"], [67, 82])

    # A narrow chest, and a belly full of river
    trunk = [(0, 0, 58, 8, 10), (0, 0, 64, 11, 15), (3, 0, 70, 17, 19.5), (7.5, 0, 78, 22, 23.5), (7.5, 0, 87, 20.5, 22), (2.5, 0, 96, 14.5, 17.5), (0, 0, 104, 12.0, 18.0), (-1, 0, 111, 10.0, 17.5), (-0.5, 0, 115, 7, 10), (1, 0, 119, 4, 5), (1, 0, 120, 0, 0)]
    m.add(loft(trunk, 22), "living", bone=spine, path=[(0, 0, 58), (0, 0, 120)], **{**wet, "sub": 2})
    m.add(ball(18.6, 21.0, 17.0, 18, 13), "living", (12.0, 0, 80.5), bone=spine, **{**full, "sub": 2})
    for i in range(6):
        z, drop = 109 - i * 4.0, 5 + i * 1.4
        both(m, [on_body(trunk, a, z - drop * (1 - abs(a) / 150) + 2, 0.1) for a in (22, 50, 80, 115, 150)], [0.8, 1.5, 1.65, 1.5, 0.8], "living", lambda s: "body", count=12, sides=7, **wet)
    for i in range(10):
        z = 70 + i * 4.9
        x, _, rx, _ = outline_at(trunk, z)
        m.add(ball(2.3, 2.0, 2.3, 8, 6), "living", (x - rx - 0.4, 0, z), bone=spine, **wet)
    both(m, [(7, 2.5, 113), (6, 10, 115), (1, 18, 115)], [1.3, 1.7, 1.9], "living", "body", count=9, sides=7, **wet)
    both(m, [(-8.5, 5, 113), (-11, 10.5, 106), (-9.5, 8, 96)], [2.0, 4.4, 1.4], "living", "body", count=9, sides=9, **wet)
    both(m, [(10, 2, 105), (10.5, 8, 103), (5, 15.5, 107)], [1.8, 3.4, 2.6], "living", "body", count=8, sides=9, **wet)
    # Veins where the skin is thinnest
    for k, line in enumerate((((60, 92), (48, 86), (40, 78), (52, 71)), ((48, 86), (30, 84), (22, 78)), ((-62, 93), (-46, 87), (-42, 79), (-56, 72)), ((-46, 87), (-34, 90), (-26, 88)), ((95, 88), (84, 80), (90, 72)), ((-98, 87), (-88, 79), (-80, 73)))):
        put(m, [tuple(np.array(on_body(trunk, a, z)) + (np.array(on_body(trunk, a, z)) - (12, 0, 80)) * (0.035 if abs(a) < 70 else 0.0)) for a, z in line], [0.5, 0.95, 0.8, 0.35], "living", spine, count=14, sides=6, **{**wet, "colors": "BRUISED"})

    # Somebody cut him open to see what moved in there, and sewed him up again in a hurry
    seam = [(24.5, -8, 95), (30.3, -3.5, 86), (30.8, 1.0, 76), (25.4, 5.0, 66.5)]
    m.press((29.5, -1.6, 82), (7, 4.8, 9.5), 6.5, (-1, 0, 0), "skin")
    m.add(ball(4.5, 4.2, 9.0, 10, 8), "gore", (21.5, -1.4, 81.5), (0, 0, 0), bone=spine, sub=1, dark=0.35)
    for i, (dx, dy, dz, size) in enumerate(((0, -2.6, 5, 1.9), (0.8, 0.8, 0.5, 2.1), (0, -1.6, -4.5, 1.9))):
        put(m, [(22 + dx, dy - 3.4, 81 + dz - 1.5), (25 + dx, dy - 1.4, 81 + dz + 1.6), (25.6 + dx, dy + 1.4, 81 + dz + 0.8), (22 + dx, dy + 3.4, 81 + dz - 1.8)], [size * 0.8, size, size, size * 0.8], "horn", spine, count=12, sides=9, **eel)
    for side in (1, -1):
        edge = [(x - 0.5, y + side * w, z) for (x, y, z), w in zip(seam, (0.6, 3.4, 3.4, 0.6))]
        put(m, edge, [0.9, 1.7, 1.7, 0.8], "flesh", spine, count=16, sides=8, sub=1, fuse="seam")
    for t in (0.14, 0.34, 0.54, 0.74, 0.9):
        x, y, z = path_points(seam, 21)[int(t * 20)]
        w = 2.4 + 2.8 * math.sin(math.pi * t)
        put(m, [(x - 1.2, y - w - 1, z + 1.3), (x + 1.3, y - w * 0.4, z + 0.5), (x + 1.3, y + w * 0.4, z - 0.4), (x - 1.2, y + w + 1, z - 1.2)], [0.6, 0.6, 0.6, 0.6], "rope", spine, count=9, sides=6, sub=0, thick=0.7)
    put(m, [(23, 0, 74), (28, 2.5, 69.5), (29.5, 5, 61), (27, 7, 53), (29, 6, 47)], [2.2, 2.3, 2.0, 1.6, 0.3], "horn", spine, count=18, sides=9, **eel)
    for y, long in ((-3.5, 19), (4.0, 12), (0.5, 27)):
        drip(m, (26.5, y, 71), long, 1.3, "hips", long)

    # The neck gave way under the rope. So did the face
    put(m, [(0, 0, 113), (4, 0, 119), (8, 0, 127)], [6.8, 4.9, 5.2], "living", along(["body", "head"], [113, 121]), count=8, sides=12, **wet)
    both(m, [(5, 1.5, 113), (8, 3.2, 119), (6, 5, 126)], [0.9, 1.35, 1.0], "living", lambda s: along(["body", "head"], [113, 121]), count=8, sides=7, **wet)
    place = frame_at((11.5, 0, 137.5), (1, 0, -0.20), (0.20, 0, 1), 0.95)
    living_face(m, place, bone="head", fuse="face", nose=-0.3, heavy=0.9, eyes=(0.86, 1.0, 0.94), glow=0.62, scowl=-0.9, ears=False, **{k: v for k, v in wet.items() if k in ("colors", "tint")})
    m.press(place((10.8, 0, -10.0)), (5.0, 3.6, 4.6), 6.6, tuple(-place.axes[:, 0]), "face")
    chin = [(3.0, 5.8, -8), (6.6, 5.0, -16.5), (9.6, 2.4, -21), (10.0, 0, -21.6), (9.6, -2.4, -21), (6.6, -5.0, -16.5), (3.0, -5.8, -8)]
    put(m, [place(p) for p in chin], [1.5, 1.7, 1.8, 2.0, 1.8, 1.7, 1.5], "living", "jaw", count=21, sides=9, **{**wet, "fuse": "chin"})
    m.add(moved(place, ([(x + 5.0, y, z - 14.0) for x, y, z in ball(4.8, 4.4, 6.6, 12, 9)[0]], ball(4.8, 4.4, 6.6, 12, 9)[1])), "gore", bone="jaw", sub=1, dark=0.32)
    for side in (1, -1):
        put(m, [place((8.2, 4.4 * side, -7.2)), place((8.4, 4.9 * side, -12)), place((8.6, 4.0 * side, -18))], [0.9, 0.7, 0.9], "flesh", along(["head", "jaw"], [127, 121]), count=8, sides=6, sub=0)
        # Hooks that he has bitten on, one after the other
        put(m, [place((9.0, 3.6 * side, -7.4)), place((11.6, 4.8 * side, -8.0)), place((11.8, 5.6 * side, -5.2)), place((10.2, 6.0 * side, -4.4))], [0.35, 0.45, 0.4, 0.1], "plate", "head", count=9, sides=6, sub=0, colors="IRONS", rust=0.5, share=0.7)
        put(m, [place((9.0, 3.6 * side, -7.4)), place((7, 8.6 * side, -12)), place((1, 11 * side, -24)), place((-4, 12 * side, -33))], [0.28] * 3, "rope", along(["body", "head"], [113, 124]), count=14, sides=4, sub=0, thick=0.4, share=0.6)
    for i in range(7):
        a = math.radians(-60 + i * 20)
        if i != 2:
            tooth(m, place((4.8 + 5.4 * math.cos(a), 4.0 * math.sin(a), -8.6)), tuple(-place.axes[:, 2]), 2.9, 0.75, "head")
        if i not in (0, 4):
            tooth(m, place((5.0 + 4.8 * math.cos(a), 3.9 * math.sin(a), -19.6)), tuple(place.axes[:, 2]), 2.6, 0.7, "jaw")
    worm = along(["head", "jaw", "eel1", "eel2", "eel3"], [127, 121, 110, 99])
    put(m, [(12, 0, 129), (17, 0.5, 124.5), (21.5, 1, 119), (23, 2, 109), (22, 3, 99), (24.5, 4, 91), (29, 5, 87.5)], [2.6, 2.9, 3.1, 3.0, 2.7, 2.6, 1.3], "horn", worm, count=30, sides=11, **eel)
    put(m, [(15, 0.5, 127.4), (23.5, 1.2, 120), (26.2, 2.2, 109), (24.8, 3.2, 99), (26.6, 4.2, 93.4)], [0.3, 0.9, 1.1, 0.8, 0.2], "horn", worm, count=20, sides=6, flat=0.4, **eel)
    put(m, [(24.4, 4.0, 89.6), (28.2, 4.8, 85.0)], [1.5, 0.8], "flesh", "eel3", count=4, sides=8, sub=1)
    for side in (1, -1):
        m.add(ball(0.75, 0.75, 0.75, 8, 6), "eye", (27.0, 4.6 + 1.9 * side, 90.0), bone="eel3", sub=0, color=(0.86, 1.0, 0.94), glow=0.62, share=0.5)
        for k in range(3):
            tooth(m, (29.4 - 1.5 * k, 4.9 + (0.8 + 0.25 * k) * side, 86.9 + 0.8 * k), (0.1, 0.1 * side, -1), 1.5, 0.35, "eel3", share=0.8)
    for y, long in ((-3, 24), (3.2, 17)):
        drip(m, (19.5, y, 117), long, 1.25, along(["jaw", "body"], [112, 104]), long)

    # Arms that the water has made longer, and hands that have grown
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [90, 78])
        line = lambda points, radii, bone=arm, **more: put(m, [f(*p) for p in points], radii, "living", bone, **{**dict(count=8, sides=9), **wet, **more})
        line([(-1, 13, 111), (1, 19, 112), (0, 22.5, 103), (-2, 25.5, 94), (-3, 27, 85), (0, 28, 77), (4.5, 29, 67), (8, 30, 58)], [4, 6.0, 4.8, 4.0, 3.8, 4.3, 3.1, 2.5], count=26, sides=12)
        line([(-5.4, 26.6, 88), (-5.8, 27, 84), (-3.6, 27.6, 80)], [1.5, 2.6, 1.5])
        line([(3.0, 20.5, 107), (2.8, 24, 99), (-0.2, 26.4, 90)], [1.8, 2.8, 1.0])
        line([(-3.4, 21, 106), (-4.6, 25.2, 97), (-4.4, 27, 89)], [1.4, 2.4, 1.0])
        for k in (-1, 0, 1):
            line([(3.2 + k, 30 + k, 73), (6.4 + k, 30.4 + k * 0.8, 65), (9.6 + k, 31 + k * 0.7, 56)], [0.4, 0.65, 0.5], f"fore_{s}", sides=6)
        hand(m, side, f(8.5, 30, 57), (0.42, 0.06 * side, -1), paint="living", size=1.34, seed=5 + side, curl=0.42, fuse=f"hand_{s}", colors="DROWNED", tint=(0.52, 0.58, 0.60))
        for t in range(3):
            put(m, [f(7.4 + 0.3 * math.cos(c) + 3.5 * math.cos(c), 29.8 + 3.5 * math.sin(c), 61.5 + 1.3 * t + 0.6 * math.sin(2 * c)) for c in (math.tau * k / 9 for k in range(10))], [0.8] * 3, "rope", f"fore_{s}", count=18, sides=6, sub=0, thick=0.8, share=0.6)
        # Legs
        leg = along([f"leg_{s}", f"shin_{s}"], [45, 32])
        line([(0, 8.5, 70), (1.5, 10, 60), (3, 10.6, 48), (5, 11, 39), (1.0, 11, 30), (-1, 11.4, 19), (-1, 11.5, 9)], [8.4, 8.0, 6.2, 5.2, 5.4, 3.9, 3.2], leg, count=22, sides=12)
        line([(-1.5, 11, 36), (-3.8, 11, 29), (-3.0, 11.4, 20)], [1.8, 3.4, 1.0], f"shin_{s}")
        m.add(ball(2.6, 3.3, 3.6, 9, 7), "living", f(8.4, 11, 38.5), bone=f"shin_{s}", **wet)
        line([(-5, 11.5, 4), (0, 11.5, 5.7), (7, 12.4, 3.9), (13, 13.2, 2.4)], [3.0, 3.9, 3.7, 2.6], f"foot_{s}", count=10, sides=11)
        for i in range(5):
            y = 9.4 + i * 1.95
            line([(11, y, 2.7), (15, y * 1.03, 2.3), (17.8 - abs(i - 1) * 0.9, y * 1.05, 1.3)], [1.45, 1.3, 0.7], f"foot_{s}", count=6, sides=7)

    # Fisher's breeches, as far as the pike have left them
    for side, s, hem, seed in ((1, "l", 26, 2), (-1, "r", 40, 7)):
        f = lambda *p: (p[0], p[1] * side, p[2])
        low = (4.0, 11, 40) if hem > 35 else (1.0, 11.2, 26)
        shape, path = tube([f(0, 8.4, 72), f(1.0, 9.8, 62), f(3, 10.6, 50), *([f(4.4, 11, 41)] if hem < 35 else []), f(*low)], [9.6, 9.9, 8.6, *([8.0] if hem < 35 else []), 8.8], crumple([(0.75, 0.12, 0.8), (0.1, 0.1, 0.5)], seed, 0.45, 3.6), rows=26, columns=26, thick=1.1)
        rag = lambda x, y, z: z + (max(0.0, math.sin(3 * math.atan2(y - 11 * side, x - 3) + seed)) * 5 + max(0.0, math.sin(8 * math.atan2(y - 11 * side, x - 3))) * 2.2) * smooth_step(hem + 7, hem, z)
        m.add(([(x, y, rag(x, y, z)) for x, y, z in shape[0]], shape[1]), "wool", bone=along([f"leg_{s}", f"shin_{s}"], [46, 32]), path=path, sub=1, colors="SHROUDS", tint=(0.52, 0.58, 0.60), share=0.8)
    m.add(skirt([(2.0, 15.6, 18.6, 73), (1, 14.8, 18.8, 68), (0.5, 13.6, 18.2, 62), (0.5, 12.8, 17.4, 57)], 4, 3, 30, 0.03, thick=1.2), "wool", bone=along(["hips", "hips"], [70, 60]), sub=1, colors="SHROUDS", tint=(0.52, 0.58, 0.60), share=0.6)
    put(m, [on_body(trunk, a, 71.5 + 1.2 * math.sin(math.radians(a * 2)), 1.0) for a in range(0, 361, 24)], [1.35] * 3, "rope", "hips", count=42, sides=8, thick=1.35, sub=1)

    # The stone that they gave him, and the rope that held
    at = (-21.0, 2, 85)
    m.add(rock(8.0, 14.0, 16.0, 8, 0.08, 14, 10), "stone", at, (0, 10, 12), bone="stone", sub=2, share=1.1, detail=0.45, tint=(0.62, 0.62, 0.66))
    for a, b in ((0, 1), (1, 0)):
        put(m, [(at[0] + 9.8 * math.cos(t) + 0.5, at[1] + 15.4 * math.sin(t) * a, at[2] + 17.2 * math.sin(t) * b) for t in (math.tau * i / 12 for i in range(13))], [1.4] * 3, "rope", "stone", count=36, sides=7, thick=1.4)
    noose = [(-9, 4, 117), (-3, 9, 117.5), (4, 7.4, 115.5), (8, 0, 113.4), (4, -7.4, 115.5), (-3, -9, 117.5), (-9, -4, 117), (-11, 0, 115), (-9, 4, 117)]
    put(m, noose, [1.6] * 3, "rope", "body", count=34, sides=8, thick=1.6)
    put(m, [(-10, 0, 116), (-14, 1, 109), (-19, 2, 103), (-21, 2, 100)], [1.5] * 3, "rope", along(["body", "stone"], [112, 104]), count=14, sides=8, thick=1.5)
    knot(m, (-11.4, 0.4, 115), 2.6, "rope", "body", thick=1.4)

    # His own net over one shoulder
    over = lambda u, v: on_body(trunk, 30 - u * 170, 116 - v * 50 * (0.55 + 0.45 * u) - 3 * math.sin(u * math.pi), 1.5 + 1.6 * abs(math.sin(u * 9 + v * 5)))
    for i in range(6):
        for way in (1, -1):
            line = [(u, v) for u, v in ((i / 4 - 0.17 + way * k * 0.06, k / 9) for k in range(10)) if -0.02 <= u <= 1.02]
            if len(line) > 2:
                put(m, [over(u, v) for u, v in line], [0.75] * 3, "rope", spine, count=len(line) * 2, sides=5, thick=0.8, tint=(0.66, 0.72, 0.58), sub=0, detail=0.4, share=0.9)
    put(m, [over(u / 12, 1) for u in range(13)], [0.95] * 3, "rope", spine, count=26, sides=6, thick=1.0, tint=(0.66, 0.72, 0.58), sub=0)
    for u in (0.08, 0.36, 0.64, 0.9):
        x, y, z = over(u, 1)
        m.add(cylinder(2.3, 3.8, sides=10), "wood", (x, y, z - 2.5), (18, 20, u * 200), bone="hips", sub=1, tint=(1.5, 1.1, 0.8))

    # Hair like something that grows on a mooring post
    rng = random.Random(6)
    for i in range(17):
        a = math.radians(68 + 14 * i)
        c, v = math.cos(a), math.sin(a)
        root = np.array(place((-2.0 + 7.5 * c, 6.6 * v, 10.0 - 1.2 * (i % 2))))
        name = "lock_b" if c < -0.45 else "lock_l" if v > 0 else "lock_r"
        long, out = rng.uniform(30, 41), np.array((c, v, 0))
        points = [root, root + out * 3.6 + (0, 0, 0.6), root + out * 6.4 + (0, 0, -long * 0.28), root + out * 6.0 + (rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), -long * 0.64), root + out * 5.0 + (rng.uniform(-2, 2), rng.uniform(-2, 2), -long)]
        lock(m, [tuple(p) for p in points], rng.uniform(2.2, 3.1), "locks", along(["head", f"{name}1", f"{name}2"], [140, 130, 114]), seed=i, curl=0.6, fuse="hair", colors="WEEDS" if i % 6 == 2 else "TRESSES", tint=(0.62, 0.66, 0.6) if i % 6 == 2 else (1.0, 1.05, 1.0))
    m.add(moved(place, ([(x - 2.4, y, z + 5.0) for x, y, z in ball(10.6, 8.6, 8.2, 16, 11)[0]], ball(10.6, 8.6, 8.2, 16, 11)[1])), "locks", bone="head", sub=1, fuse="hair", path=[place((8, 0, 9)), place((-3, 0, 13)), place((-12, 0, 2))], tint=(1.0, 1.05, 1.0))
    for (x, y, z), way, long, bone in (((3, 16, 116), (0.3, 1, 0.1), 34, "body"), ((-4, 15, 116), (-0.3, 1, 0.1), 42, "body"), ((8, -13, 114), (1, -0.5, 0), 26, "body"), ((-6, -15, 114), (-0.5, -1, 0.1), 38, "body"), ((0, 21, 110), (0.1, 1, 0.1), 27, "arm_l"), ((-2, -28, 82), (-0.5, -1, 0), 20, "fore_r")):
        p, out = np.array((x, y, z), float), unit(np.array(way, float))
        put(m, [tuple(p - out), tuple(p + out * 3.5), tuple(p + out * 4.5 + (0, 0, -long * 0.5)), tuple(p + out * 3.0 + (1, 1, -long))], [1.2, 2.2, 2.0, 0.3], "weed", bone, count=12, sides=7, flat=0.3, sub=0, tint=(0.86, 0.92, 0.82))
    # Mussels
    for x0, angle, z in ((0, 62, 100), (0, 74, 97), (0, 68, 93), (0, -118, 90), (0, -108, 85), (0, 128, 78), (0, 140, 83)):
        x, y, zz = on_body(trunk, angle, z, 0.4)
        c, v = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        m.add(moved(frame_at((x, y, zz), (c, v, 0.3), (0.2 * v, -0.3 * c, 1), 1.0), ball(1.6, 1.7, 3.2, 9, 7)), "horn", bone=spine, sub=1, colors="PLUMES", tint=(1.3, 1.3, 1.4), share=0.8)

    m.blood((20, 0, 114), 13, 1.0)
    m.blood((27, -1, 74), 13, 0.95)
    m.blood((14, 31, 48), 12, 0.95)
    m.blood((14, -31, 48), 13, 1.0)
    m.blood((6, -10, 40), 9, 0.7)
    near_to(m, 0.58, 112)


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
    """What hatches: the head of a child that never was, on eight fingers of somebody else, and behind it the sac in which the next one is
    already looking for the way out."""
    from monstrous import drip, drowned_face, near_to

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
    pale = dict(colors="PORCELAIN", tint=(0.90, 0.84, 0.86), detail=0.6)
    m.add(ball(10.5, 8.5, 7.4, 14, 10), "skin", (1, 0, 20), bone="hips", fuse="skin", sub=2, **pale)

    # The sac: veins outside, and somebody inside
    full = dict(tint=(0.68, 0.31, 0.31), detail=0.9, lit=0.35, middle=(-17, 0, 23), wide=15)
    m.add(ball(16, 13.5, 12.5, 20, 14), "egg", (-17, 0, 26.5), (0, 14, 0), bone="tail", fuse="sac", sub=2, **full)
    put(m, [(2, 0, 21), (-5, 0, 22.5), (-10, 0, 24)], [6.2, 5.0, 7.5], "egg", "tail", count=7, sides=12, fuse="sac", sub=1, **full)
    drowned_face(m, frame_at((-20.5, 0.5, 33.2), (-0.52, 0.10, 0.85), (0.85, 0, 0.52), 0.98), "tail", "sac", paint="egg", gape=0.8, **full)
    for side in (1, -1):
        hand(m, side, (-17, 10.5 * side, 29.5), (0.45, 0.10 * side, 0.9), paint="egg", size=0.62, bone="tail", fuse="sac", front=(-1, 0, 0.2), claws=None, curl=-0.1, seed=side + 4, spread_out=1.3, **full)
    for i in range(7):
        a = math.tau * i / 7 + 0.3
        line = [(-6 - 3 * abs(math.cos(a)), 6.5 * math.cos(a), 24 + 5.5 * math.sin(a)), (-14, 12.9 * math.cos(a + 0.2), 26.5 + 12.0 * math.sin(a + 0.2)), (-22, 12.6 * math.cos(a + 0.1), 27.5 + 11.6 * math.sin(a + 0.1)), (-30, 6.5 * math.cos(a + 0.4), 28.6 + 6.2 * math.sin(a + 0.4))]
        put(m, line, [0.9, 0.8, 0.6, 0.2], "gore", "tail", count=14, sides=6, sub=0, fuse="sac", dark=0.6)

    # A large soft skull over a small face, and a mouth that it has not grown into
    place = frame_at((15.5, 0, 23.2), (1, 0, -0.10), (0.1, 0, 1), 0.80)
    face(m, place, "head", "jaw", fuse="face", gape=0.80, seed=9, **pale)
    m.add(moved(place, ([(x - 3.5, y, z + 6.4) for x, y, z in ball(12.4, 11.0, 10.4, 18, 13)[0]], ball(12.4, 11.0, 10.4, 18, 13)[1])), "skin", bone="head", fuse="face", sub=2, **pale)
    for side in (1, -1):
        m.add(moved(place, ([(x + 6.4, y + 5.4 * side, z - 6.0) for x, y, z in ball(3.4, 3.0, 3.2, 11, 8)[0]], ball(3.4, 3.0, 3.2, 11, 8)[1])), "skin", bone="head", fuse="face", sub=1, **pale)
        m.add(moved(place, ([(x + 7.9, y + 3.9 * side, z - 0.4) for x, y, z in ball(2.1, 2.7, 2.7, 11, 8)[0]], ball(2.1, 2.7, 2.7, 11, 8)[1])), "void", bone="head", sub=1, share=0.7)
        m.add(moved(place, ([(x + 9.9, y + 3.8 * side, z - 0.3) for x, y, z in ball(0.5, 1.15, 1.15, 9, 6)[0]], ball(0.5, 1.15, 1.15, 9, 6)[1])), "eye", bone="head", sub=1, share=0.5, color=(1.0, 0.46, 0.16), glow=0.95)
        for y, z, r in ((2.0, 7.6, 1.25), (5.2, 6.6, 1.0), (7.9, 4.6, 0.8)):
            p = place((9.4 - 0.10 * y * y, y * side, z))
            m.add(ball(r, r, r, 9, 7), "void", p, bone="head", sub=1, share=0.5)
            m.add(ball(r * 0.34, r * 0.5, r * 0.5, 7, 5), "eye", (p[0] + r * 0.88, p[1] + 0.1 * side, p[2]), bone="head", sub=0, share=0.3, color=(1.0, 0.46, 0.16), glow=0.9)
        drip(m, place((9.4, 3.4 * side, -2.6)), 7, 0.55, "head", side)
    # Never closed
    seam = [place((-3.5 + 11.9 * math.cos(a), 0.8 * math.sin(a * 5), 6.4 + 10.0 * math.sin(a))) for a in (math.radians(d) for d in (40, 70, 100, 130, 160))]
    m.gash(seam, 1.3, 1.5, only="face")
    strands(m, [(place((-6 + 1.5 * i, 7.5 * math.sin(i * 2.1), 14 - 0.1 * i * i)), (-0.5, 0.5 * math.sin(i * 2.1), 0.5)) for i in range(7)], 5, "head", 13, paint="locks", width=1.3)

    # Long fingers: bones, knuckles that are too thick, wrinkles over them, nails
    for name, (root, knee, tip) in legs.items():
        root, knee, tip = (np.array(p, float) for p in (root, knee, tip))
        half, low = knee + (tip - knee) * 0.48 + np.array([0, 0, 2.5]), knee + (tip - knee) * 0.84
        outward = (tip - root) * (1, 1, 0)
        outward /= np.linalg.norm(outward)
        line = [root * 0.8 + np.array([0, 0, 4]), root + (knee - root) * 0.5 + np.array([0, 0, 2]), knee - (knee - root) * 0.10, knee, knee + (half - knee) * 0.45, half, half + (low - half) * 0.5, low]
        path = path_points(line, 20)
        bone = by_path(path, [f"leg_{name}", f"shin_{name}"], [0.47])
        put(m, [tuple(p) for p in line], [3.0, 1.75, 2.1, 2.45, 1.45, 1.95, 1.25, 1.45], "skin", bone, count=22, sides=10, fuse="skin", sub=1, dead=(13, 1), **pale)
        m.add(ball(2.5, 2.5, 2.2, 10, 8), "skin", tuple(knee + (0, 0, 0.7)), bone=f"shin_{name}", fuse="skin", sub=1, **pale)
        m.add(ball(1.95, 1.95, 1.8, 9, 7), "skin", tuple(half + outward * 0.4), bone=f"shin_{name}", fuse="skin", sub=1, **pale)
        put(m, [tuple(low), tuple(low + (tip - low) * 0.55), tuple(tip + (0, 0, 0.7))], [1.45, 1.25, 0.6], "skin", f"shin_{name}", count=6, sides=9, fuse="skin", sub=1, dead=(13, 1), **pale)
        put(m, [tuple(low + (tip - low) * 0.15 + outward * 1.1), tuple(low + (tip - low) * 0.6 + outward * 1.0), tuple(tip + outward * 1.2)], [0.9, 0.85, 0.05], "horn", f"shin_{name}", count=6, sides=7, flat=0.5, sub=1, colors="SOOTS")
        put(m, [tuple(root + (knee - root) * 0.35 + (0, 0, 3.2)), tuple(knee + (0, 0, 3.0)), tuple(half + outward * 2.0)], [0.35, 0.5, 0.3], "skin", bone, count=9, sides=6, fuse="skin", sub=0, **pale)
    for i in range(6):
        a = math.tau * i / 6 + 0.5
        x, y = -17 + 14 * math.cos(a), 12 * math.sin(a)
        put(m, [(x, y, 22), (x * 1.03, y * 1.05, 16), (x * 1.04, y * 1.06, 15 - rng.uniform(4, 9))], [1.1, 0.75, 0.25], "gore", "tail", count=8, sides=6, sub=1)
    # The cord has not been cut
    put(m, [(-2, 2, 15), (-8, 5, 9), (-17, 2, 5), (-27, -4, 5.5), (-36, -2, 3)], [1.5, 1.35, 1.3, 1.1, 0.5], "flesh", "tail", count=18, sides=8, sub=1, tint=(0.95, 0.66, 0.74))
    m.blood((21, 0, 10), 8, 1.0)
    m.blood((1, 0, 27), 7, 0.7)
    near_to(m, 0.30, 88)
    m.grain = 1.25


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
