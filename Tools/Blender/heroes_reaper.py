"""The Reaper: body, and the room that clothes have on it. Made like the four of heroes.py. He moves in acting_reaper.py, his weapons are in scythes.py.

From above: a straw hat as wide as a cartwheel with a bite out of it, and a sheaf of red wheat that grows out of his back.
"""

import math
import random

import numpy as np

from acting import unit
from anatomy import DRESS, HEADGEAR, arm_bones, crumple, drape, grip, leg_bones, lock, sheet, skirt_bones, tube, worn
from brood import frame_at, moved, on_body, put
from figures import along, loft, share, smooth_step
from heroes import looked_at, mirrored, ring_on, sides, skeleton, sole, strap, trousers, wraps, yoke
from oathbound import rim
from rpg_mesh import _skin, ball, box
from sculpted import path_points

HEART = (1.0, 0.05, 0.16)
JOINTS = dict(hip=(0, 8, 74), knee=(3.5, 9.2, 42), ankle=(-1, 10.2, 8), shoulder=(0, 16.5, 113.5), elbow=(-4, 25, 88), hand=(14, 31, 62), neck=119)
STRAW, RIPE = dict(colors="OCHRES", tint=(0.80, 0.70, 0.60)), dict(colors="CRIMSONS", tint=(1.12, 0.92, 0.92))


def wheat(m, points, bone, seed, size=1.0, long=15.0, awns=5, **look):
    """One stalk with its ear: grains like a plait, and the beard that stands out of them."""
    look = {**RIPE, **look}
    line = path_points(points, 40)
    length = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(line, line[1:])])])
    first = int(np.searchsorted(length, length[-1] - long))
    put(m, line[:first + 2:max(1, first // 6)] + [line[first + 1]], [0.95 * size, 0.7 * size, 0.6 * size], "locks", bone, count=12, sides=6, sub=0, share=0.5, **look)
    head, rings, count = path_points(line[first:], 13), [], 8
    for i, p in enumerate(head):
        way = unit(np.array(head[min(12, i + 1)]) - np.array(head[max(0, i - 1)]))
        side = unit(np.cross(way, (0.2, 1.0, 0.1)))
        up = np.cross(way, side)
        t = i / 12
        wide = size * 2.25 * math.sin(math.pi * (0.16 + 0.80 * t)) ** 0.7
        rings.append([tuple(np.array(p) + way * (0.9 * size if (i + j) % 2 else 0) + wide * (1.18 if (i + j) % 2 else 0.62) * (side * math.cos(a) + up * math.sin(a))) for j, a in enumerate(math.tau * j / count for j in range(count))])
    m.add(_skin(rings), "locks", bone=bone, path=head, sub=1, share=0.85, **look)
    chance = random.Random(seed)
    for k in range(awns):
        i = 3 + int(8 * k / max(1, awns - 1))
        a, p = k * 2.4 + chance.uniform(0, 1), np.array(head[min(11, i)])
        way = unit(np.array(head[min(12, i + 1)]) - np.array(head[max(0, i - 1)]))
        side = unit(np.cross(way, (0.2, 1.0, 0.1)))
        out = side * math.cos(a) + np.cross(way, side) * math.sin(a)
        q = p + out * 1.6 * size
        put(m, [tuple(q), tuple(q + (way * 4.5 + out * 1.6) * size), tuple(q + (way * 9.0 + out * 4.2) * size)], [0.5 * size, 0.42 * size, 0.06], "locks", bone, count=5, sides=5, sub=0, share=0.3, **look)


def straw(m, root, way, long, bone, seed, width=0.75, **look):
    """One that sticks out of a seam."""
    chance = random.Random(seed)
    root, way = np.array(root, float), unit(np.array(way, float))
    aside = np.array([chance.uniform(-0.3, 0.3) for _ in range(3)])
    put(m, [tuple(root - way * 1.5), tuple(root + way * long * 0.5), tuple(root + (way + aside) * long)], [width, width, width * 0.7], "locks", bone, count=5, sides=5, sub=0, share=0.3, flat=0.6, **{**STRAW, **look})


def human_ear(m, at, out, size, bone, colors):
    """Nobody had told him which kind."""
    place = frame_at(at, out, (0, 0, 1), size)
    look = dict(bone=bone, colors=colors)
    put(m, [place(p) for p in ((0, -0.4, 1.3), (0.5, 0.5, 1.6), (0.7, 1.15, 0.7), (0.5, 0.9, -0.5), (0.2, 0.2, -1.4), (0, -0.3, -1.7))], [0.36 * size, 0.42 * size, 0.42 * size, 0.38 * size, 0.5 * size, 0.3 * size], "living", count=12, sides=7, sub=1, share=0.5, **look)
    m.add(moved(place, ball(0.34, 0.85, 1.25, 10, 7)), "living", sub=1, share=0.5, **look)
    m.add(moved(place, ([(a + 0.34, b - 0.15, c) for a, b, c in ball(0.12, 0.35, 0.5, 8, 6)[0]], ball(0.12, 0.35, 0.5, 8, 6)[1])), "gore", sub=0, share=0.25, bone=bone, tint=(0.5, 0.4, 0.4))


def clog(m, side):
    """Cut out of one piece of a gallows, and too large."""
    s, f, (ax, ay, _) = ("l" if side > 0 else "r"), mirrored(side), m.joints["ankle"]
    bone = f"foot_{s}"
    wood = dict(bone=bone, fuse=f"clog_{s}", sub=1, tint=(1.18, 1.08, 1.0))
    put(m, [f(ax - 6.5, ay, 4.6), f(ax - 1, ay, 4.8), f(ax + 5.5, ay + 0.6, 5.2), f(ax + 11, ay + 1.2, 4.8), f(ax + 15.5, ay + 1.3, 5.0), f(ax + 19.5, ay + 1.0, 8.6)], [3.4, 4.7, 5.5, 5.1, 3.3, 0.5], "wood", count=18, sides=12, **wood)
    sole(m, [(ax + x, side * (ay + y)) for x, y in ((-10, 0), (-8.6, 3.4), (-3, 4.5), (4, 5.4), (10, 5.8), (15, 4.2), (17.6, 1.2), (15, -2.0), (9, -3.8), (2, -4.4), (-4, -4.2), (-8.8, -3.0))], 0.0, 2.2, "wood", bone, tint=(0.7, 0.62, 0.6))
    m.press(f(ax - 0.6, ay, 12.0), (5.4, 4.4, 7.5), 5.5, (0, 0, -1), f"clog_{s}")
    for k in range(7):
        a = math.tau * k / 7 + side
        straw(m, f(ax - 1 + 3.6 * math.cos(a), ay + 3.2 * math.sin(a), 8.0), (math.cos(a), side * math.sin(a), 0.9), 4.2, bone, k + 3)


def reaper(m):
    """He sowed himself one bad year, and something came up. What he harvests he has to feed to it, and when there is nobody else it takes him."""
    skeleton(m, **JOINTS)
    looked_at(m)
    m.elbows = (-0.80, 0.42, -0.42)
    for name, at, parent in (("wheat_l1", (-15, 6, 110), "body"), ("wheat_l2", (-25, 20, 134), "wheat_l1"), ("wheat_r1", (-15, -6, 110), "body"), ("wheat_r2", (-25, -20, 134), "wheat_r1"),
                             ("smock1", (-11, 0, 78), "hips"), ("smock2", (-16, 0, 54), "smock1"), ("ears1", (7, 14, 77), "hips")):
        m.bone(name, at, parent)
    m.chain(["wheat_l1", "wheat_l2"], (-36, 34, 158), 1.5, 0.35)
    m.chain(["wheat_r1", "wheat_r2"], (-36, -34, 158), 1.5, 0.35)
    m.chain(["smock1", "smock2"], (-20, 0, 30), 0.22, 0.9, behind=5)
    m.chain(["ears1"], (8, 17, 54), 0.35, 0.8)
    linen = dict(colors="BANDAGES", tint=(0.98, 0.96, 0.96))
    skin = dict(colors="SALLOW", tint=(1.12, 1.02, 1.0))
    red, black = dict(colors="CRIMSONS", tint=(0.86, 0.72, 0.76)), dict(colors="SOOTS", tint=(1.25, 1.1, 1.2))
    strapped = dict(colors="STRAPS", tint=(0.72, 0.62, 0.58))

    for side, s in sides():
        f = mirrored(side)
        trousers(m, side, "wool", (7.6, 6.4, 5.0, 5.4), 19, 5 + side, 1.0, **black)
        (kx, ky, kz), (ax, ay, _) = m.joints["knee"], m.joints["ankle"]
        put(m, [f(ax - 0.4, ay, 24), f(ax - 0.6, ay, 14), f(ax - 0.2, ay, 6)], [3.4, 2.7, 3.2], "living", f"shin_{s}", count=7, sides=11, sub=1, **skin)
        wraps(m, f(ax - 0.5, ay, 19.5), f(ax - 0.5, ay, 11), 3.6, 3.2, 3.4, f"shin_{s}", 0.8, colors="HEMPS", flat=0.6)
        for k in range(3):
            # Straw rope below the knee keeps the mice out
            rim(m, [f(kx - 1.4 + 6.2 * math.cos(a), ky + 6.0 * math.sin(a), 33.5 + 1.5 * k + 0.5 * math.sin(a + k)) for a in (math.tau * i / 14 for i in range(14))], 0.95, f"shin_{s}", "rope", closed=True, count=26, thick=1.1, share=0.6)
        put(m, [f(kx + 4.6, ky + 2, 35), f(kx + 6.0, ky + 3.2, 31), f(kx + 5.6, ky + 3.6, 26)], [0.95, 0.9, 1.3], "rope", f"shin_{s}", count=6, sides=6, sub=0, thick=1.1, share=0.5)
        clog(m, side)

    # What is left of him: ribs, sinews, and an open door where the heart was
    spine = along(["hips", "body"], [70, 86])
    trunk = [(0, 0, 64, 8.6, 11.0), (0, 0, 72, 9.0, 11.4), (0.6, 0, 82, 7.0, 9.4), (0.8, 0, 92, 9.2, 12.4), (0.4, 0, 102, 10.6, 14.8), (-0.8, 0, 110, 9.0, 13.8), (-1, 0, 116, 5.6, 6.6), (-0.5, 0, 120, 0, 0)]
    flesh = dict(fuse="skin", sub=1, **skin)
    m.add(loft(trunk, 24), "living", bone=spine, **{**flesh, "sub": 2})
    put(m, [(-1, 0, 114), (-0.2, 0, 120), (0.8, 0, 127)], [5.6, 4.8, 4.8], "living", along(["body", "head"], [117, 125]), count=6, sides=12, **flesh)
    for side, s in sides():
        f = mirrored(side)
        for i in range(6):
            z = 109.5 - 4.1 * i
            put(m, [on_body(trunk, side * a, z - 5.0 * (1 - a / 150) + 2, 0.15) for a in (8, 30, 60, 100, 140)], [0.7, 1.15, 1.25, 1.1, 0.5], "living", spine, count=14, sides=7, **flesh)
        put(m, [f(8.0, 1.8, 114.5), f(7.2, 9, 116.4), f(1.0, 16.5, 116.0)], [1.0, 1.1, 1.3], "living", yoke(12, 24, 0.5), count=8, sides=8, **flesh)
        put(m, [f(3.4, 4.6, 127), f(5.0, 3.2, 121.5), f(7.2, 1.2, 115)], [0.9, 1.1, 0.8], "living", along(["body", "head"], [115, 126]), count=7, sides=7, **flesh)
    place = frame_at((10.3, 4.6, 101.5), (0.93, 0.36, 0.05), (0, 0, 1), 1.0)
    m.press(place((1, 0, 0)), (6.0, 5.2, 7.4), 8.0, tuple(-place.axes[:, 0]), "skin")
    m.add(moved(place, ([(x - 5.2, y, z) for x, y, z in ball(1.4, 4.0, 5.6, 14, 10)[0]], ball(1.4, 4.0, 5.6, 14, 10)[1])), "gore", bone="body", sub=1, tint=(0.35, 0.25, 0.28), share=0.7)
    m.add(moved(place, ([(x - 3.2, y + 0.2 * z, z - 0.5) for x, y, z in ball(1.9, 2.2, 2.9, 14, 10)[0]], ball(1.9, 2.2, 2.9, 14, 10)[1])), "eye", bone="body", sub=1, color=HEART, glow=0.9, share=0.8)
    for z in (3.6, 0.2, -3.4):
        # Ribs that were bent open from inside
        for way in (1, -1):
            put(m, [place((-0.4, way * 5.2, z + 0.6)), place((1.8, way * 3.9, z + 0.2)), place((3.3, way * 2.2, z - 0.4))], [0.9, 0.85, 0.12], "bone", "body", count=7, sides=7, sub=1, share=0.6)
    wheat(m, [place((-2, 0.5, -1)), place((4, 1.4, 2)), place((8.5, 2.6, 8)), place((10.5, 3.6, 17))], "body", 40, 0.68, 8.5, 3)
    wheat(m, [place((-2, -0.8, 0)), place((4, -1.6, 0)), place((9.0, -2.6, 2.5)), place((11.5, -3.0, 10))], "body", 41, 0.60, 7.5, 3)

    with worn(m, DRESS):
        # A mower's smock. It was white for the first hour
        gap = math.radians(26)
        m.add(drape([(-1.0, 8.4, 11.4, 115.5), (-0.6, 11.4, 16.6, 110), (0.4, 12.4, 16.8, 101), (0.6, 11.4, 14.0, 91), (0.3, 10.4, 12.6, 80)], 21, 9, 1.0, 64, 15, gap, math.tau - gap, gathers=22, gather=0.5, early=0.35), "wool", bone=spine, sub=1, share=0.9, **linen)
        tails, legs = along(["hips", "smock1", "smock2"], [78, 64, 42]), skirt_bones(m.joints)
        def hem(p):
            back = 0.45 * smooth_step(-2, -12, p[0])
            return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in tails(p)])
        m.add(drape([(0.2, 10.6, 12.8, 81), (0.4, 12.8, 15.4, 68), (0.2, 15.4, 18.0, 50), (-1.0, 18.0, 20.4, 29)], 22, 10, 2.7, 76, 18, math.radians(9), math.radians(351), lining=1.6, gathers=24, gather=0.7, tear=10, thick=1.3), "wool", bone=hem, sub=1, share=1.2, fade=(44, 26), **linen)
        for k, (a, z) in enumerate(((64, 62), (-52, 48), (150, 56))):
            # Patches, and the thread was never cut
            x, y, zz = on_body([(0.2, 0, 81, 13.0, 15.2), (0.2, 0, 50, 18.0, 20.6), (-1, 0, 29, 20.8, 23.0)], a, z)
            patch = frame_at((x, y, zz), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.12), (0.1 * k, 0.15, 1), 1.0)
            m.add(moved(patch, box(1.0, 8.0, 9.0, 0.12)), "wool", bone=hem, sub=1, share=0.6, **(red if k != 1 else black))
            for i in range(6):
                u, v = (-3.0 + 3.0 * (i % 3)), 4.6 * (1 if i < 3 else -1)
                put(m, [patch((0.5, u, v - 1.2)), patch((1.1, u + 0.3, v)), patch((0.3, u, v + 1.2))], [0.34] * 3, "rope", hem, count=4, sides=5, sub=0, share=0.3, thick=0.5)
        # The shawl of somebody's widow, torn at both ends
        top = yoke(11, 24, 0.55)
        cloak = [(-1.0, 9.4, 11.0, 118.5), (-1.2, 12.8, 18.2, 114), (-1.8, 15.4, 22.0, 106), (-2.4, 16.8, 23.4, 95)]
        m.add(drape(cloak, 23, 9, 2.3, 72, 14, math.radians(34), math.radians(326), early=0.25, tear=9, thick=1.4, lining=1.0), "wool", bone=top, sub=1, lift=(92, 118, 0.12), share=1.2, **red)
        put(m, [(12.0, 8.6, 113.5), (14.2, 2.0, 109.0), (12.6, -7.6, 113.0)], [1.7, 2.1, 1.7], "wool", "body", count=12, sides=9, sub=1, **red)
        m.add(ball(2.3, 2.7, 2.6, 12, 9), "wool", (14.8, 1.6, 108.8), bone="body", sub=1, share=0.6, **red)
        for y, low in ((3.0, 94), (-0.6, 97)):
            put(m, [(14.8, 1.4, 108), (15.6, y, 102), (14.9, y * 1.5, low)], [1.5, 2.0, 0.5], "wool", "body", count=9, sides=7, flat=0.45, sub=1, **red)
        # Rope for a belt, twice around
        for k, (z, out) in enumerate(((80.5, 2.0), (77.8, 2.3))):
            rim(m, [on_body(trunk, a, z + 1.0 * math.sin(math.radians(a * 2 + 90 * k)), out + 2.0) for a in range(0, 360, 20)], 1.35, "hips", "rope", closed=True, count=46, thick=1.5, share=0.9)
        for y, low in ((-2.6, 60), (-5.4, 64)):
            put(m, [(12.6, -3, 78.5), (15.2, y, 73), (16.6, y * 1.1, low)], [1.3, 1.2, 1.6], "rope", legs, count=10, sides=7, sub=0, thick=1.4, share=0.6)
        # A cow's horn with the whetstone in it, as every mower has one
        put(m, [(5.5, -16.0, 81), (6.2, -17.6, 73), (4.6, -18.4, 65), (0.6, -18.0, 59)], [3.5, 3.3, 2.3, 0.4], "horn", "hips", count=14, sides=12, sub=1, share=0.9)
        rim(m, [(5.5 + 3.5 * math.cos(a), -16.0 + 3.5 * math.sin(a), 81.2) for a in (math.tau * i / 12 for i in range(12))], 0.75, "hips", "plate", closed=True, colors="BRASSES", rust=0.2)
        put(m, [(5.6, -16.0, 78), (6.8, -16.0, 89)], [1.7, 1.3], "stone", "hips", count=5, sides=6, flat=0.6, sub=1, share=0.6)
        # His string of ears
        cord = [(4.5, 15.2, 79), (8.4, 16.4, 72), (9.6, 17.2, 64), (8.6, 17.6, 56)]
        put(m, cord, [0.55] * 3, "rope", along(["hips", "ears1"], [79, 74]), count=12, sides=6, sub=0, thick=0.7, share=0.5)
        for i, p in enumerate(path_points(cord, 7)[1:]):
            human_ear(m, (p[0] + 0.7, p[1] + (1.5 if i % 2 else 0.6), p[2] - 0.5), (0.72, 0.66 if i % 2 else 0.35, 0.1), 2.25, "ears1", ("LIVID", "SALLOW", "SWOLLEN")[i % 3])
        # Straps that hold the sheaf, or the other way round
        for side in (1, -1):
            line = [on_body(trunk, side * a, z, 4.0) for a, z in ((158, 88), (120, 86), (84, 88), (58, 96), (44, 105))]
            put(m, [*line, (1.5, side * 12.4, 117.8), (-9, side * 8, 117.0), (-14.6, side * 4, 110)], [1.6] * 3, "cured", spine, count=32, sides=6, flat=0.4, sub=0, **strapped)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way = unit(b - a)
        arm = arm_bones(m, s)
        line = lambda points, radii, **more: put(m, [f(*p) for p in points], radii, "living", arm, **{**dict(count=12, sides=10), **flesh, **more})
        line([(0, 14, 113.5), (-0.4, 18.6, 110.5), (-2.4, 21.6, 99), (-4, 25, 88), (-1.0, 26.2, 82), (6.0, 28.4, 72.5), (11.8, 30.2, 65)], [5.0, 4.7, 3.5, 3.5, 3.9, 3.2, 2.5], count=26)
        line([(1.0, 20.0, 106), (0.8, 22.6, 99), (-2.0, 24.6, 91)], [1.2, 2.3, 1.0])
        line([(-2.6, 26.4, 87), (1.0, 28.0, 80), (8.0, 29.4, 70)], [1.2, 1.9, 0.8])
        line([(-4.6, 24.0, 88.5), (-5.8, 25.2, 87.2)], [1.9, 1.6], count=4)
        for k in range(3):
            put(m, [f(2.0 + k * 1.2, 26.0 + 1.2 * k, 80 - k), f(6.6 + k, 27.0 + 1.3 * k, 73), f(11.0 + 0.6 * k, 28.6 + 1.2 * k, 67)], [0.3, 0.55, 0.45], "living", arm, count=9, sides=6, **flesh)
        with worn(m, DRESS):
            shape, path = tube([f(-0.8, 10.5, 112.5), f(-0.2, 16.6, 111.5), f(-2.2, 21.4, 101), tuple(a + (0.4, 0, 3)), tuple(a + way * 4)], [5.8, 7.0, 6.2, 6.6, 7.2], crumple([(0.80, 0.14, 0.9), (0.3, 0.12, 0.5)], 31 + side, 0.4, 3.0), rows=32, columns=24, thick=1.2)
            m.add(shape, "wool", bone=arm, path=path, sub=1, **linen)
            for k in range(2):
                # Rolled up
                rim(m, ring_on(tuple(a + way * (2.2 - 2.4 * k)), tuple(a + way * 6), 0.0, 7.5 - 0.2 * k, 14), 1.5, arm, "wool", closed=True, count=28, share=0.6, **linen)
        # A cut for every debt. Some were paid twice
        out = unit(np.cross(way, (0.3, 0, 1)) * side)
        for k in range(4):
            at = a + way * (9 + 3.1 * k) + (2.6, side * 0.6, 1.6)
            m.gash([tuple(at - out * 2.6), tuple(at + (0.5, 0, 0.2)), tuple(at + out * 2.6)], 0.55, 0.5, stitches=1.6 if k % 2 else 0, only="skin")
        wraps(m, tuple(a + way * 20.5), tuple(a + way * 26), 3.3, 3.0, 2.6, f"fore_{s}", 0.75, colors="HEMPS", tint=(0.9, 0.72, 0.7), flat=0.6)
        grip(m, side, "living", 1.12, tight=0.5, **skin)

    # The sheaf. It is not tied to him, it has roots
    for i in range(7):
        a = math.tau * i / 7
        put(m, [(-9.4, 4.4 * math.cos(a), 106 + 6 * math.sin(a)), (-13.4, 3.4 * math.cos(a), 107.5 + 4.5 * math.sin(a)), (-16.4, 2.4 * math.cos(a + 0.5), 110 + 2.4 * math.sin(a + 0.5))], [0.5, 1.5, 1.6], "locks", "body", count=8, sides=7, sub=1, share=0.6, **RIPE)
    for z, r in ((108.5, 4.4), (111.0, 4.5)):
        rim(m, [(-15.6 - 0.35 * (z - 108) + 0.9 * r * math.cos(a), 1.15 * r * math.sin(a), z - 0.5 * r * math.cos(a)) for a in (math.tau * i / 14 for i in range(14))], 1.2, "body", "rope", closed=True, count=26, thick=1.3, share=0.6)
    chance = random.Random(17)
    for i in range(17):
        u = -1 + 2 * i / 16
        layer = i % 3
        y, s = u * (33 + 7 * (layer == 1)), "l" if u > 0 or i == 8 else "r"
        high = 47 + 9 * (1 - abs(u)) + (7, -3, 2)[layer] + chance.uniform(-3, 3)
        base = np.array((-15.5, u * 3.6, 108.0))
        mid = np.array((-20.5 - 3.5 * layer, u * 11.5, 108 + high * 0.50))
        top_ = np.array((-27.0 - 5.0 * layer, y * 0.66, 108 + high * 0.86))
        tip = np.array((-38.0 - 4.5 * layer - 3 * (1 - abs(u)), y, 108 + high * (0.92 - 0.10 * abs(u)) - 2.5 * layer))
        bones = along(["body", f"wheat_{s}1", f"wheat_{s}2"], [106, 117, 136])
        wheat(m, [tuple(p) for p in (base, mid, top_, tip)], bones, i, 1.25 + 0.15 * (layer == 0), 17.5, 5)
        if i % 3 == 1:
            # A leaf, dry and sharp
            put(m, [tuple(base), tuple(mid * 0.9 + top_ * 0.1 + (-2, u * 4, 0)), tuple(mid + (-11, u * 13, 6)), tuple(mid + (-15, u * 21, -6))], [0.9, 1.9, 1.5, 0.1], "locks", bones, count=12, sides=6, flat=0.25, sub=1, share=0.5, colors="CRIMSONS", tint=(0.7, 0.6, 0.62))

    # His head, or what he lets people see of it: a flour sack that was filled in a hurry
    sack = [(0.2, 0, 114.5, 6.4, 7.0), (0.6, 0, 117, 6.0, 6.2), (0.8, 0, 119.5, 5.3, 5.3), (1.8, 0, 122, 8.0, 7.0), (2.2, 0, 126, 9.8, 8.4), (1.6, 0, 131, 10.0, 8.7), (0.8, 0, 136, 9.4, 8.3), (-0.4, 0, 140.5, 7.2, 6.6), (-1.2, 0, 143.5, 3.6, 3.4), (-1.4, 0, 144.4, 0, 0)]
    neck = along(["body", "head"], [114, 120])
    burlap = dict(colors="BANDAGES", tint=(0.98, 0.84, 0.66), fuse="sack", lift=(150, 112, 0.22))
    m.fine = {**getattr(m, "fine", {}), "sack": 0.6}
    grid = []
    for i, (x, y, z, rx, ry) in enumerate(zip(*[np.interp(np.linspace(0, 1, 30), np.linspace(0, 1, len(sack)), [q[k] for q in sack]) for k in range(5)])):
        tight = math.exp(-((z - 119.5) / 3.2) ** 2)
        ring = [(a, 0.55 * tight * math.cos(13 * a) + 0.35 * (1 - tight) * math.sin(3 * a + 0.35 * z) + 0.25 * math.sin(5 * a - 0.5 * z)) for a in (math.tau * j / 40 for j in range(40))]
        grid.append([(x + max(0.02, rx + out * min(1, rx / 4)) * math.cos(a), y + max(0.02, ry + out * min(1, rx / 4)) * math.sin(a), z) for a, out in ring])
    m.add(_skin(grid), "wool", bone=neck, sub=1, share=1.6, **burlap)
    put(m, [(10.8, 0, 131.8), (13.4, 0.3, 128.0), (11.4, 0, 126.4)], [1.1, 1.9, 1.4], "wool", "head", count=8, sides=9, sub=1, **burlap)
    for side in (1, -1):
        # A corner of the sack on each side, like the ears of an animal
        put(m, [(0.4, side * 7.4, 138), (-0.6, side * 10.6, 140.6), (-1.6, side * 13.0, 139.4)], [3.4, 2.2, 0.5], "wool", "head", count=8, sides=10, sub=1, **burlap)
        big = 1.25 if side > 0 else 0.9
        at = frame_at((9.9, side * 4.1, 131.4 + 0.5 * side), (0.94, side * 0.34, 0.05), (0, 0.12 * side, 1), big)
        m.press(at((0.8, 0, 0)), (3.4 * big, 2.6 * big, 2.4 * big), 2.6, tuple(-at.axes[:, 0]), "sack")
        m.add(moved(at, ([(x - 2.0, y, z) for x, y, z in ball(0.9, 2.1, 1.9, 14, 9)[0]], ball(0.9, 2.1, 1.9, 14, 9)[1])), "void", bone="head", sub=1, dull=1, share=0.5)
        m.add(moved(at, ([(x - 1.0, y, z) for x, y, z in ball(0.75, 1.15, 1.05, 12, 8)[0]], ball(0.75, 1.15, 1.05, 12, 8)[1])), "eye", bone="head", sub=1, color=HEART, glow=1.0, share=0.8)
        for k in range(7):
            # Threads around the holes
            c = math.tau * k / 7 + 0.3
            put(m, [at((0.1, 2.0 * math.cos(c), 1.9 * math.sin(c))), at((0.35, 2.9 * math.cos(c), 2.8 * math.sin(c)))], [0.28, 0.26], "rope", "head", count=3, sides=5, sub=0, thick=0.4, share=0.25)
    # Somebody has sewn a smile on it. Underneath is another one, and it is wider
    grin = [on_body(sack, a, 122.9 + 3.6 * (abs(a) / 62) ** 1.7 + 0.012 * a, 0.25) for a in range(-62, 63, 8)]
    m.gash(grin, 1.15, 1.3, only="sack")
    for i, p in enumerate(grin[1:-1]):
        if i % 3 != 1:
            x, y, z = p
            put(m, [(x * 1.005, y, z + 1.9), (x * 1.05, y * 1.05, z), (x * 1.005, y, z - 1.9)], [0.3, 0.38, 0.3], "rope", "head", count=5, sides=5, sub=0, thick=0.5, share=0.3)
    for i in range(9):
        x, y, z = on_body(sack, 6 + i * 5.4, 123.2 + 3.6 * ((6 + i * 5.4) / 62) ** 1.7, -0.35)
        m.add(ball(0.62, 0.72, 1.05 + 0.3 * (i % 2), 8, 6), "bone", (x, y, z), (0, 0, 6 + i * 5.4), bone="head", sub=1, colors="IVORIES", share=0.35)
    put(m, [on_body(sack, a, z, 0.4) for a, z in ((-24, 139.5), (-34, 134), (-46, 129))], [0.3] * 3, "rope", "head", count=9, sides=5, sub=0, thick=0.5, share=0.3)
    for k in range(6):
        a, z = -26 - 3.6 * k, 138.6 - 1.8 * k
        x, y, _ = on_body(sack, a, z, 0.45)
        put(m, [(x, y - 1.0, z + 0.5), (x * 1.02, y, z), (x, y + 1.0, z - 0.5)], [0.3] * 3, "rope", "head", count=4, sides=5, sub=0, thick=0.5, share=0.25)
    for k in range(2):
        rim(m, [on_body(sack, a, 119.2 + 1.5 * k + 0.4 * math.sin(math.radians(a)), 0.9) for a in range(0, 360, 20)], 0.85, neck, "rope", closed=True, count=34, thick=1.0, share=0.6)
    put(m, [(6.6, 2, 119.5), (9.0, 3.2, 115.5), (9.4, 3.8, 110)], [0.8, 0.75, 1.1], "rope", "body", count=7, sides=6, sub=0, thick=1.0, share=0.4)
    for k in range(13):
        a = math.tau * k / 13 + 0.2
        straw(m, (0.6 + 5.6 * math.cos(a), 5.8 * math.sin(a), 117.2), (math.cos(a), math.sin(a), -0.35 + 0.3 * math.sin(k * 2.3)), 5.5 + 2.2 * math.sin(k * 1.7), "body", k + 20)

    with worn(m, HEADGEAR):
        # A hat for a field without a tree. Something has taken a bite out of it, and something has come up through it
        tilt, rows, columns, chance = math.radians(-7), 27, 84, random.Random(9)
        edge = [chance.uniform(-1.0, 0.8) for _ in range(columns)]
        place = lambda x, y, z: (x * math.cos(tilt) + z * math.sin(tilt) - 0.6, y, 138.6 + z * math.cos(tilt) - x * math.sin(tilt))
        grid = []
        for i in range(rows):
            t, line = i / (rows - 1), []
            for j in range(columns):
                a = math.tau * j / columns
                off = math.degrees((a + math.radians(52) + math.pi) % math.tau - math.pi)
                bite = max(0.0, 1 - (off / 17) ** 2) ** 0.5 * (10.5 + 1.8 * math.sin(off * 0.9))
                wide = 30.5 + 1.1 * math.sin(2 * a + 1) + (edge[j] if t > 0.97 else 0) - bite
                r = 9.8 + (wide - 9.8) * t
                droop = -3.6 * t * t + 2.0 * t * t * math.sin(2 * a + 0.6) + 1.2 * t * math.sin(3 * a + 2) + 5.0 * t ** 2 * max(0, math.cos(a)) ** 2
                line.append(place(r * math.cos(a), r * math.sin(a), droop + 0.34 * math.cos(math.pi * (r - 9.8) / 0.92)))
            grid.append([*line, line[0]])
        m.add(sheet(grid, lambda i, j: 1.2 + (0.7 if i == rows - 1 else 0)), "wool", bone="head", sub=1, share=2.0, path=None, **STRAW)
        crown = []
        for i in range(12):
            t, line = i / 11, []
            for j in range(40):
                a = math.tau * j / 40
                r = 10.6 - 1.6 * t ** 2 + 0.28 * math.cos(math.pi * i)
                top_ = 10.5 + 1.6 * math.sin(a * 2 + 0.5) + (2.2 if j % 3 == 0 else 0) * (t > 0.95)
                line.append(place(r * math.cos(a) - 1.2 * t, r * 0.95 * math.sin(a), t * top_ - 0.6))
            crown.append([*line, line[0]])
        m.add(sheet(crown, 1.2), "wool", bone="head", sub=1, share=1.2, **STRAW)
        m.add(([place(x - 1.0, y, z + 8.2) for x, y, z in ball(8.6, 8.2, 1.6, 20, 8)[0]], ball(8.6, 8.2, 1.6, 20, 8)[1]), "wool", bone="head", sub=1, share=0.7, colors="HEMPS", tint=(0.55, 0.45, 0.42))
        for z, r in ((1.6, 11.3), (3.9, 11.1)):
            rim(m, [place(r * math.cos(a), r * 0.95 * math.sin(a), z) for a in (math.tau * i / 22 for i in range(22))], 1.55, "head", "wool", closed=True, **red)
        put(m, [place(-10.6, 3.0, 2.6), place(-16.5, 6.0, 1.6), place(-24, 9.5, -0.4), place(-31, 10.5, -7)], [1.5, 2.4, 2.2, 0.4], "wool", "head", count=12, sides=7, flat=0.35, sub=1, **red)
        for i, (x, y, lean, high) in enumerate(((-2, 2.5, 0.5, 17), (1.5, -2.5, -0.7, 14), (-4.5, -1.0, -0.1, 20))):
            wheat(m, [place(x, y, 6), place(x - 1, y * 1.3, 6 + high * 0.5), place(x - 4, y * 1.3 + lean * 5, 6 + high), place(x - 11, y + lean * 13, 8 + high * 1.15)], "head", 50 + i, 1.05, 13.0, 4)
        for j in range(30):
            # The ends of the plait
            a = math.tau * j / 30 + chance.uniform(-0.08, 0.08)
            row = grid[-1][round(a / math.tau * columns) % columns]
            straw(m, row, (math.cos(a), math.sin(a), chance.uniform(-0.35, 0.3)), chance.uniform(2.5, 6.0), "head", j + 60, 0.7)
        for k, (y, long) in enumerate(((8.4, 17), (10.0, 13))):
            put(m, [place(2 + 3 * k, y, 2.5), place(-3 + 3 * k, y + 3.4, 2.5 + long * 0.55), place(-11 + 3 * k, y + 6.0, 2.5 + long)], [0.5, 2.1, 0.3], "locks", "head", count=10, sides=8, flat=0.22, sub=1, colors="PLUMES", share=0.6)

    m.blood((17, 2, 50), 15, 0.9)
    for a in range(0, 360, 45):
        # The hem has been through it all
        m.blood((19 * math.cos(math.radians(a)), 21 * math.sin(math.radians(a)), 31), 10.5, 0.8)
    m.blood((12, 6, 92), 11, 0.95)
    m.blood((-14, -8, 40), 15, 0.75)
    m.blood((14, 31, 62), 8, 0.7)
    m.blood((14, -31, 62), 8, 0.75)
    m.blood((10, 5, 121), 6, 0.9)
    m.blood((18, -12, 34), 12, 0.7)
    m.mud = 15
