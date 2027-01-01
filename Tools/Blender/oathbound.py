"""The Oathbroken, rebuilt to the standard of sculpted.py: real armour on a body that is half a skeleton by now.

The bones keep the names and the order of courtiers.oathbroken, so that its clips, the gore and the weapons go on working.
"""

import math
import random

import numpy as np

from brood import both, curve, face, frame_at, moved, on_body, put
from courtiers import human_bones
from figures import along, around_legs, cape, edge_blade, limb, loft, sheet, skirt
from rpg_mesh import ball, box, cone, cylinder

GLOW = (0.06, 0.62, 1.0)


def rim(m, points, radius, bone, paint="metal", closed=False, count=None, **options):
    """A rolled edge, which is what the light catches on armour."""
    line = [*points, points[0]] if closed else points
    put(m, line, [radius] * 3, paint, bone, count=count or len(line) * 3, sides=6, sub=0, **options)


def ring_at(x, y, z, rx, ry, start=0, end=360, steps=14, tilt=0.0):
    return [(x + rx * math.cos(a), y + ry * math.sin(a), z + tilt * math.cos(a)) for a in (math.radians(start + (end - start) * i / steps) for i in range(steps + 1))]


def rivets(m, points, size, bone, **options):
    for p in points:
        m.add(ball(size, size, size, 7, 5), "metal", p, bone=bone, sub=0, share=0.5, **options)


def long_bone(m, a, b, radius, bone, bend=(0, 0, 0)):
    a, b, bend = (np.array(p, float) for p in (a, b, bend))
    way = lambda t: tuple(a + (b - a) * t + bend * math.sin(math.pi * t))
    put(m, [way(t) for t in (0, 0.08, 0.2, 0.5, 0.8, 0.92, 1)], [radius * k for k in (1.3, 1.75, 1.0, 0.82, 1.0, 1.65, 1.2)], "bone", bone, count=16, sides=9, sub=1)


def finger_bones(m, at, way, bone, side, size=1.0):
    """A hand of bones, closed around something."""
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    across = np.array([-way[1], way[0], 0.0])
    for i in range(4):
        start = at + np.array([0, 0, 3.0 - i * 2.0]) * size
        points = [start, start + way * 4 * size, start + way * 7 * size - across * side * 1.5, start + way * 7.5 * size - across * side * 4.5, start + way * 5 * size - across * side * 6.5]
        put(m, [tuple(p) for p in points], [0.9 * size, 1.15 * size, 0.85 * size, 1.0 * size, 0.6 * size], "bone", bone, count=12, sides=6, sub=0)


def oathbroken(m):
    """Foot soldier: sallet and one armoured side, and on the other what the crows left. The oath still holds him upright."""
    human_bones(m, hip=(0, 9.5, 66), knee=(4, 11, 37), ankle=(-1, 11.5, 8), shoulder=(0, 20, 110), elbow=(-3, 28, 84), hand=(14, 32, 64), neck=115)
    hand_r = (14, -32, 64)
    for name, at, parent in (("cape1", (-14, 0, 110), "body"), ("cape2", (-20, 0, 86), "cape1"), ("cape3", (-24, 0, 62), "cape2"), ("plume1", (-4, 0, 146), "head"), ("plume2", (-18, 0, 146), "plume1")):
        m.bone(name, at, parent)
    m.chain(["cape1", "cape2", "cape3"], (-27, 0, 36), 0.16, 1.0, behind=5)
    m.chain(["plume1", "plume2"], (-31, 0, 132), 0.4, 0.8)

    # Right leg: cuisse, knee with its wing, greave, pointed shoe of plates
    r = lambda x, y, z: (x, -y, z)
    m.add(loft([(0.5, -9.8, 66, 8, 7.6), (1.5, -10.2, 56, 8.2, 7.8), (3, -10.6, 46, 7, 6.8), (3.6, -11, 41, 6.2, 6.2)], 14), "metal", bone="leg_r", sub=1)
    m.add(ball(6.8, 6.4, 6.6, 14, 10), "metal", r(5.2, 11, 37.5), bone="shin_r", sub=1)
    m.add(ball(3.2, 2.0, 5.2, 10, 7), "metal", r(4.0, 17, 38), bone="shin_r", sub=1, colors="BRASSES", rust=0.25)
    m.add(loft([(3.4, -11, 33.5, 6.2, 6.0), (1, -11.2, 28, 6.9, 6.4), (-0.6, -11.4, 18, 5.2, 5.0), (-1, -11.5, 9, 4.9, 4.7)], 14), "metal", bone="shin_r", sub=1)
    rim(m, [r(*p) for p in ring_at(3.4, 11, 33.8, 6.5, 6.3, steps=10)][:-1], 0.8, "shin_r", closed=True, colors="BRASSES", rust=0.2)
    rim(m, [r(*p) for p in ring_at(3.0, 10.7, 45.5, 7.2, 7.0, steps=10)][:-1], 0.8, "leg_r", closed=True, colors="BRASSES", rust=0.2)
    put(m, [r(*p) for p in ((9.2, 11, 32), (7.9, 11.2, 26), (4.9, 11.4, 16), (4.2, 11.5, 10))], [0.5, 1.0, 0.8, 0.5], "metal", "shin_r", count=8, sides=6, sub=0)
    for i, (x, z, rr) in enumerate(((-3, 5.2, 4.9), (2.5, 4.9, 4.7), (7.5, 4.1, 4.2), (12, 3.3, 3.3))):
        m.add(loft([(-3.2, 0, 0, 0, 0), (-3, 0, 0, rr * 0.9, rr * 0.9), (0, 0, 0, rr, rr), (3.4, 0, 0, rr * 0.86, rr * 0.86), (3.6, 0, 0, 0, 0)], 12) if False else limb([(x - 3, -11.5 - 0.1 * x, z), (x + 3.4, -11.7 - 0.1 * x, z - 0.6)], [rr, rr * 0.9], 12, 0.95), "metal", bone="foot_r", sub=1)
    put(m, [r(13, 12.9, 3.0), r(18, 13.4, 2.2), r(22, 13.6, 1.4)], [3.0, 1.8, 0.2], "metal", "foot_r", count=7, sides=9)

    # Left leg: bone, a strip of meat that held, and the rag of his hose
    f = lambda x, y, z: (x, y, z)
    long_bone(m, (0, 9.5, 65), (4, 11, 39.5), 2.4, "leg_l", (1.5, 0.5, 0))
    m.add(ball(2.9, 2.5, 3.2, 10, 8), "bone", (7.2, 11, 38), bone="shin_l", sub=1)
    long_bone(m, (4, 10.2, 36), (-0.6, 10.6, 9), 2.1, "shin_l", (1.8, 0, 0))
    long_bone(m, (2.6, 13.4, 35), (-1.2, 13.4, 9), 1.1, "shin_l", (-0.6, 1.0, 0))
    put(m, [(-1.5, 11, 60), (-3.2, 11.6, 50), (-1, 11.4, 41)], [1.2, 2.9, 0.9], "flesh", "leg_l", count=10, sides=8)
    put(m, [(0, 12, 33), (-3.4, 12, 25), (-2.6, 11.8, 14)], [0.8, 2.2, 0.6], "flesh", "shin_l", count=9, sides=7)
    m.add(ball(4, 3, 3, 10, 7), "bone", (-3.4, 11.5, 4), bone="foot_l", sub=1)
    for i in range(5):
        y = 8.8 + i * 1.5
        put(m, [(0, 10.3 + i * 0.5, 6), (6, y, 4.6), (10.5, y * 1.02, 2.6), (14.6 - abs(i - 1) * 0.8, y * 1.04, 1.3)], [1.1, 0.95, 1.1, 0.6], "bone", "foot_l", count=9, sides=6, sub=0)
    hose = skirt([(0.5, 8.4, 8.0, 67), (1.5, 8.2, 7.8, 58), (3, 7.4, 7.2, 47)], 6, 9, 20, 0.06, thick=0.9)
    m.add(hose, "cloth", (0, 9.8, 0), bone="leg_l", sub=2, colors="LINEN", share=0.7)

    # Body: quilted coat, mail over it, a breastplate with a hole that went all the way
    spine = along(["hips", "body"], [62, 78])
    trunk = [(0, 0, 58, 10.5, 13.5), (0, 0, 64, 12, 15), (0, 0, 72, 11.4, 14), (0, 0, 80, 11, 13.6), (0, 0, 90, 12.4, 16), (0, 0, 100, 12.8, 17.6), (-1, 0, 108, 11, 17.4), (-1, 0, 113, 7.6, 10), (-0.5, 0, 117, 6, 6.4), (-0.5, 0, 118, 0, 0)]
    m.add(loft(trunk, 20), "cloth", bone=spine, sub=2, colors="LEATHERS", detail=0.6)
    for i in range(14):
        a = i * 360 / 14
        if not 20 < a < 75:
            put(m, [on_body(trunk, a, z, 0.3) for z in (62, 72, 82, 92, 102)], [0.9] * 3, "cloth", spine, count=12, sides=6, sub=0, colors="LEATHERS", share=0.7)
    m.add(skirt([(0, 13.4, 16.6, 68), (0, 14.2, 17.4, 62), (0.5, 15.2, 18.6, 55), (1, 15.6, 19.4, 48)], 3, 5, 34, 0.03, thick=1.0), "mail", bone=around_legs(66, 46, 0.6), sub=2)
    plate = [(1.2, 0, 74, 12.2, 14.8), (1.6, 0, 80, 12.4, 14.9), (2.4, 0, 90, 14.6, 17.0), (2.0, 0, 99, 14.8, 18.4), (0.8, 0, 106, 12.8, 17.6), (-0.4, 0, 110, 10.4, 13)]
    hole = lambda a, z: 24 < a < 74 and 79 < z < 97
    rows, columns = 15, 46
    grid = []
    for i in range(rows):
        z = 74 + 36 * i / (rows - 1)
        row = []
        for j in range(columns):
            a = -128 + 256 * j / (columns - 1)
            x, y, zz = on_body(plate, a, z)
            # A ridge down the middle turns the points of spears aside
            row.append((x + 1.9 * math.exp(-(a / 13) ** 2) * math.sin(math.pi * min(1, i / (rows - 2))), y, zz))
        grid.append(row)
    chance = random.Random(12)
    shell = lambda i, j: grid[i][j]
    verts, faces = [], []
    normal = lambda i, j: np.array([grid[i][j][0] - 0.5, grid[i][j][1], 0.0]) / max(1e-6, math.hypot(grid[i][j][0] - 0.5, grid[i][j][1]))
    for side in (0.9, -0.7):
        verts += [tuple(np.array(grid[i][j]) + normal(i, j) * side) for i in range(rows) for j in range(columns)]
    total = rows * columns
    angle = lambda j: -128 + 256 * j / (columns - 1)
    solid = lambda i, j: 0 <= i < rows - 1 and 0 <= j < columns - 1 and not (abs((angle(j) - 48) / 23) ** 1.6 + abs((74 + 36 * (i + 0.5) / (rows - 1) - 88) / 8.5) ** 1.6 < 1.0 + 0.35 * math.sin(i * 5 + j * 3))
    for i in range(rows - 1):
        for j in range(columns - 1):
            if not solid(i, j):
                continue
            a, b, c, d = i * columns + j, i * columns + j + 1, (i + 1) * columns + j + 1, (i + 1) * columns + j
            faces += [(a, b, c, d), (a + total, d + total, c + total, b + total)]
            for (p, q), (k, l) in (((a, b), (i - 1, j)), ((b, c), (i, j + 1)), ((c, d), (i + 1, j)), ((d, a), (i, j - 1))):
                if not solid(k, l):
                    faces.append((p, p + total, q + total, q))
    m.add((verts, faces), "metal", bone="body", sub=1, share=1.3)
    rim(m, [on_body(plate, a, 110, 0.3) for a in range(-100, 101, 20)], 1.0, "body", colors="BRASSES", rust=0.2)
    rim(m, [on_body(plate, a, 74.4, 0.6) for a in range(-126, 127, 21)], 0.9, "body", colors="BRASSES", rust=0.2)
    rivets(m, [on_body(plate, a, 77.4, 1.0) for a in range(-120, 121, 24)], 0.75, "body", colors="BRASSES", rust=0.1)
    for p in ((68, 96.5), (28, 97), (20, 82), (74, 80)):
        x, y, z = on_body(plate, *p, 0.6)
        put(m, [(x, y, z), tuple(np.array((x, y, z)) * (1.1, 1.1, 1) + (0, 0, chance.uniform(-2, 2))), tuple(np.array((x, y, z)) * (1.22, 1.16, 1) + (0, 0, chance.uniform(-3, 3)))], [2.2, 1.5, 0.1], "metal", "body", count=5, sides=5, flat=0.35)
    # What one sees through it
    m.add(ball(8, 8.4, 11, 14, 10), "flesh", (4.5, 7.2, 88), bone="body", sub=1)
    for i in range(4):
        put(m, [on_body(trunk, a, 95 - i * 4.4 - (a - 10) * 0.04, 0.8) for a in (10, 28, 48, 68, 88)], [0.9, 1.35, 1.4, 1.3, 1.0], "bone", "body", count=12, sides=7)
    for y, long in ((8, 15), (11, 22)):
        put(m, [(11, y, 82), (15.6, y * 1.1, 78), (15, y * 1.1, 82 - long)], [1.3, 1.5, 0.5], "gore", spine, count=10, sides=7)
    # Three hoops over the hips, belt, pouch and the torn surcoat with the white stripe of the order
    for i in range(3):
        z = 73 - i * 4.2
        m.add(skirt([(0.8, 13.4 + i * 0.9, 16.4 + i * 1.1, z), (0.8, 14.2 + i * 0.9, 17.4 + i * 1.1, z - 2.6), (0.8, 14.7 + i * 0.9, 18.0 + i * 1.1, z - 5)], i, 0, 30, 0.0, math.radians(-130), math.radians(130), 1.0), "metal", bone=spine, sub=1)
    stripe = lambda q: np.abs(q[:, 1] + 1.5) < 3.0
    for start, end, seed, tear in ((-62, 55, 4, 12), (118, 242, 8, 9)):
        m.add(skirt([(0.6, 17.0, 20.2, 70), (0.8, 18.2, 21.2, 60), (1.5, 20, 22.4, 46), (2, 21, 23.4, 33), (2, 21, 24, 26)], seed, tear, 26, 0.055, math.radians(start), math.radians(end), 0.8), "cloth",
              bone=around_legs(66, 34, 0.85), sub=2, colors="CRIMSONS", pattern=stripe, second="IVORIES")
    belt = [on_body(trunk, a, 71 - 2.2 * math.sin(math.radians(a)), 4.2) for a in range(0, 360, 24)]
    rim(m, belt, 1.5, "hips", "leather", closed=True)
    m.add(box(3, 6.4, 6, 0.3), "metal", (17, -2, 71), bone="hips", sub=0, bevel=0.5, colors="BRASSES", rust=0.15)
    m.add(box(5, 7, 7.5, 0.35), "leather", (8, 16.6, 65), (8, 0, 62), bone="hips", sub=1)

    # Right shoulder and arm in steel
    for i in range(4):
        size = 11.8 - i * 0.9
        dome = ball(size, size * 0.98, size * (0.82 - 0.06 * i), 18, 12)
        verts = [(x, y, max(z, -size * 0.18)) for x, y, z in dome[0]]
        m.add((verts, dome[1]), "metal", (-0.6 - i * 0.4, -21.5 - i * 1.7, 110.5 - i * 4.4), (18 + i * 5, 0, 0), bone="arm_r", sub=1, share=0.9)
    rim(m, ring_at(-0.6, -21.5, 108.4, 12.2, 11.4, steps=14, tilt=0)[:-1], 0.85, "arm_r", closed=True, colors="BRASSES", rust=0.2)
    for i, (x, y, z) in enumerate(((-4, -25, 119), (3, -25, 119.5))):
        put(m, [(x, y, z - 2), (x - 0.5, y - 4, z + 4), (x - 1.5, y - 6.5, z + 10)], [2.3, 1.5, 0.1], "metal", "arm_r", count=6, sides=8)
    arm = along(["arm_r", "fore_r"], [90, 78])
    put(m, [(0, -20, 110), (-1, -24, 98), (-3, -28, 85), (4, -30, 75), (12, -31.6, 66)], [6, 5.4, 4.8, 4.6, 3.6], "mail", arm, count=18, sides=12)
    m.add(limb([(-1.2, -25.2, 97), (-2.6, -27.4, 88.5)], [6.0, 5.4], 14), "metal", bone="arm_r", sub=1)
    m.add(ball(6.0, 5.6, 5.8, 14, 9), "metal", (-3.6, -28.6, 83.6), bone="fore_r", sub=1)
    m.add(cone(3.0, 8, 9), "metal", (-7.5, -29.6, 83.6), (0, -100, 0), bone="fore_r", sub=1, colors="BRASSES", rust=0.2)
    put(m, [(0, -29.2, 79.5), (5.5, -30.4, 73), (10.5, -31.4, 67.5)], [5.3, 5.2, 4.2], "metal", "fore_r", count=8, sides=14)
    rim(m, [tuple(np.array((10.2, -31.3, 67.8)) + np.array((c * 2.9 + 0, 4.4 * s, c * 3.4))) for c, s in ((math.cos(a), math.sin(a)) for a in (math.tau * i / 10 for i in range(10)))], 0.7, "fore_r", closed=True, colors="BRASSES", rust=0.2)
    x, y, z = hand_r
    for i in range(4):
        # Fingers of plates, shut around the grip
        put(m, [(x - 5 + i * 2.9, y + 3.2, z + 2), (x - 4.6 + i * 2.9, y - 1.5, z + 4), (x - 4.4 + i * 2.9, y - 4.2, z + 0.4), (x - 4.6 + i * 2.9, y - 1.6, z - 3.6)], [1.7, 1.9, 1.8, 1.3], "metal", "weapon", count=9, sides=8, sub=1)
    m.add(ball(4.6, 3.6, 4.2, 12, 8), "metal", (x - 2, y + 2.6, z + 2.4), bone="weapon", sub=1)

    # The sword: notched, and wet to the middle
    m.add(limb([(x - 10, y, z), (x + 8, y, z)], [1.7, 1.7], 10), "leather", bone="weapon", sub=1)
    m.add(ball(3.4, 3.4, 3.4, 12, 8), "metal", (x - 12.4, y, z), bone="weapon", sub=1, colors="BRASSES", rust=0.2)
    put(m, [(x + 11, y, z - 14), (x + 8.6, y, z - 7), (x + 8.4, y, z), (x + 8.6, y, z + 7), (x + 11, y, z + 14)], [2.2, 1.5, 2.0, 1.5, 2.2], "metal", "weapon", count=14, sides=8, colors="BRASSES", rust=0.25)
    w, long = 5.6, 82
    profile = [(0, -w, w), (long * 0.12, -w * 0.98, w * 0.98), (long * 0.3, -w * 0.93, w * 0.93), (long * 0.5, -w * 0.88, w * 0.88), (long * 0.7, -w * 0.82, w * 0.82), (long * 0.88, -w * 0.7, w * 0.7), (long, 0, 0)]
    m.add(edge_blade(profile, 2.6, notches=((long * 0.2, 1, 1.5), (long * 0.42, -1, 2.2), (long * 0.6, 1, 1.9), (long * 0.78, -1, 1.4))), "metal", (x + 9, y, z), bone="weapon", sub=0, rust=0.45, share=1.2)
    m.add(limb([(x + 9, y, z), (x + 9 + long * 0.62, y, z)], [1.5, 0.7], 6, 1.05), "metal", bone="weapon", sub=0, rust=1.0, tint=(0.5, 0.46, 0.5))
    m.blood((x + 9 + long * 0.8, y, z), 30, 0.85)

    # Left arm: bare bone under a shred of sleeve, and the shield it was strapped to
    long_bone(m, (0, 20, 109), (-3, 28, 86), 2.2, "arm_l", (-0.8, 1, 0))
    long_bone(m, (-3, 27.4, 83), (12, 31, 65.5), 1.5, "fore_l", (0, 0.8, 1.2))
    long_bone(m, (-3, 29.6, 83), (12, 33.2, 66), 1.2, "fore_l", (0, 0.8, -1.4))
    m.add(ball(6.4, 6, 5.8, 12, 9), "flesh", (-0.6, 19.6, 108.4), bone="arm_l", sub=1)
    m.add(loft([(-1.4, 24.6, 97, 5.4, 5.2), (-0.8, 22.4, 103, 6.8, 6.6), (-0.6, 20, 110, 7.6, 7.2), (-0.6, 18, 114, 4, 4)], 12), "cloth", bone="arm_l", sub=2, colors="LEATHERS")
    finger_bones(m, (13, 32, 65), (0.9, 0.2, -0.3), "palm_l", 1, 1.0)
    x, y, z = 14, 32, 64
    edge = []
    for i in range(28):
        a = math.tau * i / 28
        bite = 1 - 0.30 * math.exp(-((a - 0.75) / 0.22) ** 2) - 0.12 * math.exp(-((a - 1.15) / 0.12) ** 2)
        edge.append((22.5 * bite * math.cos(a), 22.5 * bite * math.sin(a)))
    for i in range(6):
        # Planks, cut to the round
        low, high = -22.5 + i * 7.5 + 0.25, -15 + i * 7.5 - 0.25
        inside = [(min(max(u, low), high), v) for u, v in edge]
        reach = lambda u, sign: max([sign * v for (p, v) in edge if abs(p - u) < 4.5 and sign * v > 0] or [1.0]) * sign
        m.add(box(2.6, high - low, 0.97 * (reach((low + high) / 2, 1) - reach((low + high) / 2, -1)) * (0.95 if i in (0, 5) else 1.0), 0.15), "wood", (x + 6.4 - 0.008 * ((low + high) / 2) ** 2, y + (low + high) / 2, z + 0.5 * (reach((low + high) / 2, 1) + reach((low + high) / 2, -1))),
              (0, 0, -(low + high) * 0.16), bone="palm_l", sub=0, bevel=0.5, path=[(x, y, z - 20), (x, y, z + 20)],
              pattern=lambda q: (q[:, 1] - 32) * 0.8 - (q[:, 2] - 64) * 0.6 < 0, second="CRIMSONS", base="IVORIES")
    rim(m, [(x + 7.0 - 0.006 * (u * u + v * v), y + u, z + v) for u, v in edge], 1.45, "palm_l", closed=True, count=56)
    rivets(m, [(x + 8.4 - 0.006 * (u * u + v * v), y + u * 0.93, z + v * 0.93) for u, v in edge[::3]], 0.9, "palm_l")
    m.add(ball(5.6, 7, 7, 16, 10), "metal", (x + 7.2, y, z), bone="palm_l", sub=1, colors="BRASSES", rust=0.25)
    m.add(cone(2.2, 6.5, 9), "metal", (x + 11.5, y, z), (0, 90, 0), bone="palm_l", sub=1)
    for a, long in ((0.35, 1.0), (2.6, 0.8), (4.2, 0.9)):
        c, s = math.cos(a), math.sin(a)
        put(m, [(x + 8.8 - t * 3, y + 22 * c * t * long, z + 22 * s * t * long) for t in (0.35, 0.6, 0.85, 1.0)], [1.0, 1.1, 1.0, 0.9], "metal", "palm_l", count=7, sides=6, sub=0)
    for (dy, dz, tilt) in ((-9, 8, 14), (6, -11, -10)):
        # Arrows that were meant for him
        put(m, [(x + 5, y + dy, z + dz), (x + 20, y + dy + tilt * 0.3, z + dz + 4), (x + 29, y + dy + tilt * 0.5, z + dz + 6)], [0.55] * 3, "wood", "palm_l", count=6, sides=6, sub=0)
        for k in range(3):
            a = math.tau * k / 3
            put(m, [(x + 23, y + dy + tilt * 0.36, z + dz + 4.6), (x + 26, y + dy + tilt * 0.42 + 2 * math.cos(a), z + dz + 5.4 + 2 * math.sin(a)), (x + 30, y + dy + tilt * 0.5 + 1.6 * math.cos(a), z + dz + 6.4 + 1.6 * math.sin(a))], [0.3, 1.3, 0.5], "cloth", "palm_l", count=5, sides=5, flat=0.25, sub=0, colors="IVORIES")

    # Neck guard of mail, and the skull in its sallet
    m.add(loft([(-1, 0, 108, 13, 15.5), (0, 0, 113, 11.4, 12.4), (1.5, 0, 119, 9, 9.2), (2, 0, 125, 8.6, 8.8), (2, 0, 126, 0, 0)], 20), "mail", bone=along(["body", "head"], [110, 119]), sub=1)
    skull = frame_at((5.5, 0, 129.5), (1, 0, -0.06), (0.06, 0, 1), 0.94)
    face(m, skull, "head", fuse="skull", gape=0.35, eyes=GLOW, seed=5, colors="BONES")
    helm = [(0, 0, 130, 13.4, 11.6), (0.4, 0, 133, 13.2, 11.4), (0.2, 0, 138, 12.4, 10.8), (-0.6, 0, 143, 9.8, 8.6), (-1.2, 0, 146.5, 5.6, 5.0), (-1.4, 0, 148, 0, 0)]
    m.add(loft(helm, 24), "metal", bone="head", sub=2, share=1.2)
    put(m, [(13.4, 0, 135), (12, 0, 142), (5, 0, 147.6), (-4, 0, 148.2), (-11, 0, 143), (-13.6, 0, 135)], [0.9, 1.3, 1.5, 1.5, 1.3, 0.9], "metal", "head", count=20, sides=8, sub=1)
    # The tail over the neck, and a visor pushed up and torn on one side
    m.add(skirt([(0, 13.4, 11.8, 132.5), (-1.4, 15.6, 13.4, 128.5), (-3, 19, 15.2, 125)], 2, 0, 24, 0.0, math.radians(70), math.radians(290), 1.0), "metal", bone="head", sub=1)
    rim(m, [(-3 + 19 * math.cos(a), 15.2 * math.sin(a), 125) for a in (math.radians(d) for d in range(72, 290, 18))], 0.8, "head", colors="BRASSES", rust=0.2)
    brow = [(0.4 + 14.4 * math.cos(a), 12.6 * math.sin(a), 132.6 + 0.8 * math.cos(a)) for a in (math.radians(d) for d in range(-72, 73, 16))]
    rim(m, brow, 1.5, "head", colors="BRASSES", rust=0.2)
    put(m, [(15, 0, 133.6), (15.8, 0, 129.5), (15.2, 0, 125.5)], [1.4, 1.2, 1.5], "metal", "head", count=7, sides=7, colors="BRASSES", rust=0.2)
    for side in (1, -1):
        cheek = [[(4 + 9.4 * math.cos(a) + 0.5, side * 11.6 * math.sin(a), z) for a in (math.radians(d) for d in (34, 50, 68, 86))] for z in ((129, 125, 121, 117) if side < 0 else (129, 126.5, 124))]

        m.add(sheet(cheek, 1.3), "metal", bone="head", sub=1)
    m.gash([(4, 10.6, 139), (2, 8.4, 144), (0, 5, 147)], 1.5, 2.2)
    rivets(m, [(0.4 + 14.2 * math.cos(a), 12.4 * math.sin(a), 135.4) for a in (math.radians(d) for d in range(-165, 180, 30))], 0.7, "head", colors="BRASSES", rust=0.1)

    # Plume and cape, both of the red that his order wore
    rng = random.Random(9)
    for i in range(16):
        y = rng.uniform(-1.8, 1.8)
        high = rng.uniform(0, 1)
        put(m, [(-1, y * 0.4, 146), (-5, y, 151 + 5 * high), (-16, y * 1.6, 153 + 6 * high), (-26, y * 2, 147 + 5 * high), (-31 - 4 * high, y * 2.4, 136 + 3 * high)], [1.0, 1.9, 2.1, 1.6, 0.1], "hair", along(["head", "plume1", "plume2"], [-2, -10, -24], 0), count=13, sides=6, flat=0.5, colors="CRIMSONS")
    chains = along(["body", "cape1", "cape2", "cape3"], [113, 102, 78, 50])
    m.add(cape([(-10, 113, 15), (-15, 106, 18), (-18, 94, 20), (-21, 80, 22), (-24, 64, 24), (-26, 48, 25), (-27, 38, 25)], 9, 19, columns=22, folds=1.9, wrap=0.28, thick=0.9), "cloth", bone=chains, sub=2, colors="CRIMSONS", detail=1.2, share=0.9)
    put(m, [(-10, -17, 113), (1, -14, 116), (9, -4, 113.5), (9, 6, 113), (1, 14, 116), (-10, 17, 113)], [3.0, 3.6, 3.4, 3.2, 3.6, 3.0], "cloth", "body", count=22, sides=10, colors="CRIMSONS", sub=1)
    m.add(ball(1.6, 3, 3, 10, 7), "metal", (12.6, 1, 112.6), bone="body", sub=1, colors="BRASSES", rust=0.1)

    m.blood((16, 9, 82), 15, 1.0)
    m.blood((20, -2, 34), 20, 0.85)
    m.blood((20, 30, 52), 13, 0.8)
    m.blood((2, 20, 106), 10, 0.8)
    m.blood((-22, 4, 44), 16, 0.7)
    m.mud = 26
