"""The Summoner: body, and the room that clothes have on it. Made like the four of heroes.py. She moves in acting_summoner.py, her weapons are in bells.py.

From above: a coffin on a small bent back, a pale veil over a comb of bones, a skirt like a bell, and a lantern that the one in the coffin holds for her.
"""

import math
import random

import numpy as np

from acting import unit
from anatomy import DRESS, HEADGEAR, arm_bones, cowl, crumple, drape, face, grip, lock, reach, sheet, tube, worn
from brood import frame_at, moved, on_body, put
from figures import along, loft, share, smooth_step
from heroes import high_boot, little_skull, looked_at, mirrored, ring_on, sides, skeleton, strap, trousers, wraps, yoke
from oathbound import long_bone, rim
from rpg_mesh import ball, box

GHOST = (0.18, 0.78, 1.0)
JOINTS = dict(hip=(0, 7.5, 67), knee=(3, 8.5, 38.5), ankle=(-1, 9.5, 8), shoulder=(0, 15, 104), elbow=(-3, 23.5, 81), hand=(13, 30, 60), neck=110)


def board(y0, y1, low, high, x0, x1):
    """An upright plank between two heights, which are functions of y."""
    ys = sorted({y0, y1, *(y for y in (-11, -9, 9, 11) if y0 < y < y1)})
    line = [(y, low(y)) for y in ys] + [(y, high(y)) for y in reversed(ys)]
    n = len(line)
    verts = [(x, y, z) for x in (x0, x1) for y, z in line]
    return verts, [tuple(range(n)), tuple(reversed(range(n, 2 * n))), *((i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n))]


def bone_hand(m, at, way, front, bone, size=1.0, curl=0.9, side=1):
    """Fingers that come over an edge."""
    at, way = np.array(at, float), unit(np.array(way, float))
    front = unit(np.array(front, float) - way * (way @ np.array(front, float)))
    across = np.cross(way, front) * side
    look = dict(sub=1, share=0.45, tint=(1.05, 1.02, 0.98))
    m.add(moved(frame_at(tuple(at), tuple(way), tuple(front), size), ball(3.0, 3.0, 1.5, 10, 7)), "bone", bone=bone, **look)
    for i in range(4):
        root, line, turn = at + way * 2.2 * size + across * (2.7 - 1.8 * i) * size, [], 0.0
        for long in (0, 3.8, 3.0, 2.4):
            root = root + (way * math.cos(turn) - front * math.sin(turn)) * long * size
            line.append(tuple(root))
            turn += curl * (0.75 if long == 0 else 1)
        put(m, line, [0.95 * size, 0.72 * size, 0.85 * size, 0.35 * size], "bone", bone, count=11, sides=7, **look)
    put(m, [tuple(at + across * 2.4 * size), tuple(at + (across * 4.6 + way * 1.6) * size), tuple(at + (across * 4.8 + way * 4.2 - front * 1.6) * size)], [0.95 * size, 0.8 * size, 0.35 * size], "bone", bone, count=8, sides=7, **look)


def small_bell(m, at, size, bone, **look):
    x, y, z = at
    look = {**dict(colors="BRASSES", rust=0.25), **look}
    m.add(loft([(x, y, z + 1.3 * size, 0, 0), (x, y, z + 1.25 * size, 0.45 * size, 0.45 * size), (x, y, z + 0.7 * size, 0.72 * size, 0.72 * size), (x, y, z, 0.86 * size, 0.86 * size), (x, y, z - 0.5 * size, 1.2 * size, 1.2 * size), (x, y, z - 0.6 * size, 1.0 * size, 1.0 * size), (x, y, z - 0.4 * size, 0, 0)], 14), "plate", bone=bone, sub=1, share=0.6, **look)
    m.add(ball(0.36 * size, 0.36 * size, 0.45 * size, 8, 6), "plate", (x, y, z - 0.75 * size), bone=bone, sub=0, share=0.3, colors="WEATHERED", rust=0.6)


def summoner(m):
    """She weeps at funerals for money. One of them has not let her go since, so she carries him, and he has friends everywhere."""
    skeleton(m, open_left=True, **JOINTS)
    looked_at(m)
    for name, at, parent in (("lamp1", (4, 29, 143), "body"), ("train1", (-12, 0, 70), "hips"), ("train2", (-18, 0, 42), "train1"), ("veil1", (-9, 13, 108), "body"), ("veil2", (-9, -13, 108), "body"), ("tags1", (12, 29, 62), "fore_l")):
        m.bone(name, at, parent)
    m.chain(["lamp1"], (4, 29, 122), 0.06, 0.45)
    m.chain(["train1", "train2"], (-26, 0, 9), 0.22, 0.8, behind=5)
    m.chain(["veil1"], (-10, 17, 88), 0.5, 0.8)
    m.chain(["veil2"], (-10, -17, 88), 0.5, 0.8)
    m.chain(["tags1"], (12, 29, 44), 0.15, 0.9)
    blue, black = dict(colors="COBALTS", tint=(0.62, 0.54, 0.53)), dict(colors="SOOTS", tint=(1.25, 1.2, 1.45))
    pale = dict(colors="SILKS", tint=(0.84, 0.94, 1.06))
    skin = dict(colors="LIVID", tint=(1.18, 1.10, 1.02))
    brass, iron = dict(colors="BRASSES", rust=0.2), dict(colors="WEATHERED", rust=0.7)
    strapped = dict(colors="STRAPS", tint=(0.70, 0.60, 0.56))

    for side, s in sides():
        trousers(m, side, "wool", (6.6, 5.2, 4.2, 4.4), 22, 4 + side, 0.6, **black)
        high_boot(m, side, 27, 0.86, 5.0, tint=(0.52, 0.46, 0.52), straps=3, seed=14 + side)

    spine = along(["hips", "body"], [64, 79])
    trunk = [(0, 0, 59, 8.4, 11.0), (0, 0, 66, 9.0, 11.6), (0.3, 0, 75, 7.6, 9.4), (0.8, 0, 85, 9.6, 11.6), (0.6, 0, 95, 10.0, 13.0), (-0.8, 0, 102, 8.2, 12.2), (-0.8, 0, 107.5, 5.2, 6.0), (-0.3, 0, 111, 0, 0)]
    m.add(loft(trunk, 22), "wool", bone=spine, sub=2, share=0.5, **black)
    with worn(m, DRESS):
        # The dress. She had it made by the one who makes the bells
        m.add(drape([(-0.5, 7.0, 7.6, 109), (-0.4, 9.6, 13.2, 104), (0.8, 11.6, 14.6, 95), (0.9, 11.0, 13.2, 85), (0.4, 9.2, 11.0, 75.5)], 31, 9, 0.6, 60, 14, gathers=20, gather=0.35, early=0.3), "wool", bone=spine, sub=1, lift=(78, 106, 0.10), **blue)
        for side in (1, -1):
            for k in range(3):
                # Seams of the bodice, and it is closed with coffin nails
                put(m, [on_body([(0.4, 0, 75, 10.0, 11.8), (0.9, 0, 85, 11.8, 14.0), (0.8, 0, 95, 12.4, 15.4), (-0.2, 0, 102, 10.8, 14.4)], side * (16 + 17 * k + 5 * t), 77 + 24 * t, 0.0) for t in (0, 0.35, 0.7, 1)], [0.45, 0.75, 0.75, 0.4], "wool", spine, count=12, sides=6, sub=0, **black)
        for k in range(5):
            x, y, z = on_body([(0.4, 0, 75, 10.0, 11.8), (0.9, 0, 85, 11.8, 14.0), (0.8, 0, 95, 12.4, 15.4)], 0, 78.5 + 4.1 * k)
            put(m, [(x - 0.4, -3.6, z + 0.5), (x + 1.3, 0, z), (x - 0.4, 3.6, z - 0.5)], [0.42, 0.5, 0.42], "plate", spine, count=7, sides=6, sub=0, share=0.4, **iron)
            m.add(ball(0.9, 1.3, 1.3, 8, 6), "plate", (x + 0.2, -3.9, z + 0.5), bone=spine, sub=0, share=0.3, **iron)
        hanging = along(["hips", "train1", "train2"], [72, 54, 26])
        def bell(p):
            # So wide a skirt goes with both legs: near its middle line it belongs to neither of them
            back, t = 0.45 * smooth_step(4, -14, p[0]), 0.96 * smooth_step(72, 56, p[2])
            left, shin = smooth_step(-17, 17, p[1]), smooth_step(46, 30, p[2])
            legs_ = (("hips", 1 - t), ("leg_l", t * left * (1 - shin)), ("leg_r", t * (1 - left) * (1 - shin)), ("shin_l", t * left * shin), ("shin_r", t * (1 - left) * shin))
            return share(*[(b, w * (1 - back)) for b, w in legs_], *[(b, w * back) for b, w in hanging(p)])
        lip = lambda q: (np.abs(q[:, 2] - 12.6) < 1.6) | (np.abs(q[:, 2] - 18.2) < 0.7) | ((np.abs(q[:, 2] - 15.4) < 1.5) & (np.sin(np.arctan2(q[:, 1], q[:, 0]) * 26 + 1.2 * np.sin(q[:, 2] * 2)) > 0.35))
        m.add(drape([(0.1, 9.4, 11.4, 76.5), (0.1, 14.6, 16.4, 69), (-0.3, 18.6, 20.0, 56), (-0.8, 21.0, 22.2, 38), (-1.6, 24.4, 25.4, 22), (-2.6, 30.0, 30.4, 8.5)], 32, 11, 1.9, 92, 22, lining=1.6, gathers=26, gather=0.7, thick=1.4, early=0.15), "wool", bone=bell, sub=1, share=1.5, pattern=lip, second="BRASSES", fade=(36, 16), **blue)
        rim(m, [(-2.6 + 31.0 * math.cos(a), 31.4 * math.sin(a), 8.0) for a in (math.tau * i / 40 for i in range(40))], 1.25, bell, "plate", closed=True, count=90, share=1.0, **brass)
        # An apron of black lace, for the blood
        m.add(drape([(0.6, 10.2, 11.8, 76.5), (0.9, 15.8, 17.0, 69), (0.8, 20.2, 21.4, 56), (0.6, 22.8, 23.8, 40)], 33, 9, 1.5, 34, 14, math.radians(-38), math.radians(38), tear=7, thick=1.0), "wool", bone=bell, sub=1, **black)
        ring = [on_body([(0.1, 0, 84, 11.2, 12.8), (0.1, 0, 66, 12.2, 14.2)], a, 74.6 - 1.4 * math.cos(math.radians(a))) for a in range(0, 361, 15)]
        m.add(sheet([[(x * k, y * k, z + h) for x, y, z in ring] for h, k in ((1.9, 0.99), (0.6, 1.02), (-0.6, 1.02), (-1.9, 0.99))], 1.0), "cured", bone="hips", sub=1, **strapped)
        for a, drop, size in ((38, 7.5, 2.9), (62, 9.5, 2.3), (-34, 8.0, 2.4), (-58, 6.5, 3.0), (-82, 9.0, 2.2)):
            x, y, z = on_body([(0.1, 0, 84, 13.0, 15.0), (0.1, 0, 60, 18.6, 20.4)], a, 73)
            x, y = x * 1.12, y * 1.12
            put(m, [(x * 0.84, y * 0.84, z + 1), (x * 0.97, y * 0.97, z - drop * 0.5), (x, y, z - drop + size)], [0.45] * 3, "rope", "hips", count=5, sides=5, sub=0, thick=0.6, share=0.3)
            small_bell(m, (x, y, z - drop), size, "hips")
        # A short cape with fringes. She asked nobody whose fingers they were
        top = yoke(10, 23, 0.55)
        cloak = [(-0.8, 0, 110, 8.6, 9.4), (-1.0, 0, 106, 12.2, 16.4), (-1.0, 0, 98, 14.8, 20.4), (-1.2, 0, 89, 16.0, 21.8)]
        m.add(drape([(x, rx, ry, z) for x, _, z, rx, ry in cloak], 34, 10, 1.8, 76, 14, math.radians(16), math.radians(344), early=0.15, thick=1.3, lining=0.8), "wool", bone=top, sub=1, share=1.1, lift=(88, 110, 0.14), **black)
        for i in range(30):
            a = 20 + i * 11.0
            x, y, z = on_body(cloak, a, 89.6, 1.1)
            long = 5.2 + 1.6 * math.sin(i * 2.1)
            put(m, [(x, y, z), (x * 1.02, y * 1.02, z - 1.8)], [0.4, 0.4], "rope", top, count=3, sides=5, sub=0, thick=0.5, share=0.2)
            put(m, [(x * 1.02, y * 1.02, z - 1.5), (x * 1.03, y * 1.03, z - 1.5 - long * 0.5), (x * 1.02, y * 1.02, z - 1.5 - long)], [0.85, 0.62, 0.4], "bone", top, count=7, sides=7, sub=0, share=0.3)
        m.add(ball(1.4, 2.6, 3.2, 14, 9), "bone", (12.6, 0, 104.5), bone="body", sub=1, colors="IVORIES", share=0.6)
        m.add(ball(1.2, 1.5, 1.9, 10, 7), "eye", (13.4, 0, 104.5), bone="body", sub=1, color=GHOST, glow=0.75, share=0.5)
        # The ropes that hold him
        for side in (1, -1):
            for shift in (0.0, 2.6):
                line = [on_body(trunk, side * a, z + shift, 6.2) for a, z in ((150, 84), (112, 82), (74, 85), (48, 93))]
                put(m, [*line, (9.5, side * (11.0 + 0.4 * shift), 104), (0.0, side * (11.8 + 0.5 * shift), 110.5), (-11, side * 9.5, 109)], [1.15] * 3, "rope", spine, count=34, sides=7, sub=0, thick=1.3, share=0.7)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way, long = unit(b - a), float(np.linalg.norm(b - a))
        with worn(m, DRESS):
            shape, path = tube([f(-0.8, 9.6, 104.5), f(-0.2, 15.6, 104.5), f(-1.2, 20.0, 95), tuple(a), tuple(a + way * long * 0.45), tuple(a + way * long * 0.74)], [5.4, 7.6, 6.6, 4.6, 4.2, 4.6], crumple([(0.52, 0.10, 0.8), (0.16, 0.12, 0.7)], 41 + side, 0.3, 3.0), rows=38, columns=24, thick=1.1)
            m.add(shape, "wool", bone=arm_bones(m, s), path=path, sub=1, **blue)
            shape, path = tube([tuple(a + way * long * 0.66), tuple(a + way * long * 0.78), tuple(a + way * long * 0.92)], [4.6, 5.4, 7.4], lambda q, c, t: 1.0 * t * math.sin(9 * c), rows=10, columns=36, thick=0.9)
            m.add(shape, "wool", bone=f"fore_{s}", path=path, sub=1, share=0.7, **pale)
        put(m, [tuple(a - way * 2), tuple(a + way * long * 0.5), tuple(a + way * long * 0.9)], [3.4, 2.8, 2.1], "living", f"fore_{s}", count=8, sides=11, sub=1, **skin)
    grip(m, -1, "living", 0.98, tight=0.45, **skin)
    reach(m, 1, "living", (0.66, 0.06, -0.72), (0.7, 0, 0.7), 1.04, curl=0.5, **skin)
    # Each of them had a tag on a toe. Now she knows their names
    wraps(m, (11.6, 29.3, 62.6), (12.8, 29.9, 60.6), 2.9, 3.0, 2.2, "fore_l", 0.55, colors="HEMPS", flat=0.7)
    for i, (x, y, drop) in enumerate(((9.0, 30.5, 9), (11.0, 33.0, 13), (14.0, 32.6, 8), (8.6, 27.6, 14))):
        put(m, [(11.6, 30.0, 61), (x, y, 58), (x - 0.4, y + 0.4, 60 - drop)], [0.3] * 3, "rope", "tags1", count=6, sides=5, sub=0, thick=0.4, share=0.25)
        m.add(moved(frame_at((x - 0.4, y + 0.4, 57 - drop), (math.cos(i * 1.7), math.sin(i * 1.7), 0), (0.1, 0.1, 1), 1.0), box(0.5, 3.2, 5.4, 0.3)), "bone", bone="tags1", sub=0, bevel=0.2, colors="IVORIES", share=0.4, tint=(1.0, 0.94, 0.84))

    # The coffin, and the one who is in it
    place = frame_at((-26.0, 0, 108), (-1, 0, -0.045), (-0.045, 0, 1), 0.98)
    low, high = lambda y: -43 + max(0, abs(y) - 9) * 8.25, lambda y: 47 - max(0, abs(y) - 11) * 4.0
    wood = dict(paint="wood", bone="body", sub=0, bevel=0.4, tint=(0.92, 0.80, 0.78))
    for y0, y1 in ((-17, -8.2), (-8.0, 0.1), (0.3, 8.0), (8.2, 17)):
        m.add(moved(place, board(y0, y1, low, high, -8.6, -6.8)), path=[place((-7, 0, -40)), place((-7, 0, 40))], share=0.7, **wood)
    outline = [(-9, -43), (9, -43), (17, 23), (11, 47), (-11, 47), (-17, 23)]
    for (ya, za), (yb, zb) in zip(outline, outline[1:] + outline[:1]):
        mid = place((-2.2, (ya + yb) / 2, (za + zb) / 2))
        along_ = unit(place.axes @ np.array((0, yb - ya, zb - za)))
        m.add(moved(frame_at(mid, tuple(place.axes[:, 0]), tuple(along_), 0.98), box(12.6, 1.9, math.hypot(yb - ya, zb - za) + 1.4, 0.1)), path=[place((-2, ya, za)), place((-2, yb, zb))], share=0.8, **wood)
    inner = [(x, y * 0.90, z * 0.90 + 2) for x, y, z in board(-17, 17, low, high, 0.6, 1.4)[0]]
    m.add((([place(p) for p in inner]), board(-17, 17, low, high, 0.6, 1.4)[1]), "eye", bone="body", sub=0, color=(0.01, 0.10, 0.17), glow=0.12, share=0.5)
    # His face, in the light of something that he has with him
    little_skull(m, place((4.4, 10.4, 37)), tuple(place.axes @ np.array((0.9, 0.42, 0.10))), tuple(place.axes @ np.array((0, -0.18, 1))), 4.3, "body", "lodger", colors="IVORIES")
    peek = frame_at(place((4.4, 10.4, 37)), tuple(place.axes @ np.array((0.9, 0.42, 0.10))), tuple(place.axes @ np.array((0, -0.18, 1))), 4.3)
    for y in (0.4, -0.4):
        m.add(moved(peek, ([(a + 1.08, b + y, c - 0.12) for a, b, c in ball(0.13, 0.2, 0.2, 9, 6)[0]], ball(0.13, 0.2, 0.2, 9, 6)[1])), "eye", bone="body", sub=1, color=GHOST, glow=1.0, share=0.4)
    for z, r in ((-4, 2.6), (-20, 2.0), (14, 1.6)):
        m.add(moved(place, ([(a + 2.2, b + 8.5 + 0.12 * z, c + z) for a, b, c in ball(1.4, r, r * 1.5, 10, 8)[0]], ball(1.4, r, r * 1.5, 10, 8)[1])), "eye", bone="body", sub=1, color=GHOST, glow=0.6, share=0.3)
    tilt = math.radians(8)
    lid = lambda p: place((p[0] + 0.03 * p[1], (p[1] * math.cos(tilt) - p[2] * math.sin(tilt)) - 5.0, p[1] * math.sin(tilt) + p[2] * math.cos(tilt) - 1.5))
    for y0, y1 in ((-17.5, -6.0), (-5.8, 5.8), (6.0, 17.5)):
        m.add(([lid(p) for p in board(y0, y1, lambda y: low(y) - 1, lambda y: high(y) + 1, 5.2, 7.4)[0]], board(y0, y1, lambda y: low(y) - 1, lambda y: high(y) + 1, 5.2, 7.4)[1]), path=[lid((6, 0, -40)), lid((6, 0, 40))], share=1.1, **wood)
    for z0, z1, half in ((-28, -24.5, 12.0), (30, 33.5, 15.0)):
        m.add(([lid((x, y, z)) for x in (7.0, 8.3) for y, z in ((-half, z0), (half, z0), (half, z1), (-half, z1))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), "plate", bone="body", sub=0, bevel=0.3, share=0.5, **iron)
        for y in (-half + 2, half - 2):
            m.add(ball(1.0, 1.0, 1.0, 8, 6), "plate", lid((8.6, y, (z0 + z1) / 2)), bone="body", sub=0, share=0.3, **iron)
    # A cross of bones, because silver was not in the price
    long_bone(m, lid((9.0, 0, -18)), lid((9.0, 0, 26)), 1.9, "body")
    long_bone(m, lid((9.6, -9, 13)), lid((9.6, 9, 13)), 1.6, "body")
    for y, z in ((-14, 15), (14, 14), (-12, -12), (11, -14), (0, 42), (0, -38)):
        # Nails that he has pushed out again
        out = 3.5 + 1.5 * math.sin(y + z)
        put(m, [lid((7, y, z)), lid((7 + out, y + 0.6, z + 0.5))], [0.5, 0.5], "plate", "body", count=3, sides=6, sub=0, share=0.25, **iron)
        m.add(ball(1.0, 1.0, 1.0, 8, 6), "plate", lid((7 + out, y + 0.6, z + 0.5)), bone="body", sub=0, share=0.25, **iron)
    # He holds the lid open to see where they are going
    for z, size in ((27, 1.15), (3, 1.1)):
        edge = 13.0 - 0.09 * (27 - z)
        bone_hand(m, place((5.5, edge + 1.5, z)), (0.62, -0.75, 0.1), (0.75, 0.62, 0.1), "body", size, 0.55, 1)
    put(m, [place((1.5, 11.5, 30)), place((3.2, 10.5, 33)), place((2.0, 8.5, 35))], [2.0, 2.6, 2.0], "bone", "body", count=6, sides=9, sub=1, share=0.5)
    # And his other arm holds the lantern
    shoulder, elbow, wrist = place((1, 12, 41)), (-15, 35, 158), (1, 30, 152)
    long_bone(m, shoulder, elbow, 1.75, "body")
    for k in (0.9, -0.9):
        long_bone(m, (elbow[0] + 0.5, elbow[1] + k, elbow[2] - 0.5), (wrist[0], wrist[1] + k * 0.9, wrist[2]), 1.1, "body", (0, k * 0.5, 0.6))
    bone_hand(m, (2.5, 29.8, 151), (0.85, -0.15, -0.35), (0.3, 0, 0.95), "body", 1.1, 1.0, -1)
    put(m, [(-17, 36, 158), (-14, 37, 151), (-11, 36, 143), (-12, 34, 136)], [1.9, 2.2, 1.6, 0.3], "cloth", "body", count=9, sides=7, flat=0.35, sub=1, colors="LINEN", share=0.5)
    lx, ly = 4.5, 29.3
    rim(m, [(lx, ly + 2.2 * math.cos(a), 145.4 + 3.2 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 0.55, "lamp1", "plate", closed=True, share=0.4, **brass)
    for sections, paint, look in (([(143.5, 1.0), (142.4, 2.2), (140, 4.8), (137.6, 6.6), (137.0, 6.4), (136.8, 0)], "plate", brass), ([(137, 0), (136.8, 4.5), (132, 5.2), (127.5, 4.5), (127.2, 0)], "eye", dict(color=GHOST, glow=0.9)), ([(127.4, 0), (127.2, 6.0), (126.0, 6.3), (124.4, 4.4), (122.6, 1.4), (121.6, 0)], "plate", brass)):
        m.add(loft([(lx, ly, z, r, r) for z, r in sections], 14), paint, bone="lamp1", sub=1, share=0.8, **look)
    for i in range(5):
        c, s = 5.5 * math.cos(math.tau * i / 5), 5.5 * math.sin(math.tau * i / 5)
        put(m, [(lx + c, ly + s, 137), (lx + c * 1.08, ly + s * 1.08, 132), (lx + c, ly + s, 127)], [0.5, 0.5, 0.5], "plate", "lamp1", count=5, sides=6, sub=0, share=0.3, **brass)

    # Her face: paid in advance, one coin for each eye
    spot = frame_at((1.0, 0, 122.6), (1, 0, -0.06), (0.06, 0, 1), 0.92)
    old = dict(**skin, rosy=[(spot((12.0, 0, -6)), 3.0, 0.5), (spot((7, 5.5, -5)), 3.2, 0.25), (spot((7, -5.5, -5)), 3.2, 0.25)])
    face(m, spot, nose=-0.3, heavy=0.72, eyes=GHOST, glow=0.9, scowl=0.2, **old)
    m.add(loft([(-0.6, 0, 105, 4.2, 4.2), (0.2, 0, 110, 4.0, 4.0), (1.0, 0, 117, 4.3, 4.3)], 14), "living", bone=along(["body", "head"], [108, 115]), fuse="head", sub=1, **skin)
    hook = dict(fuse="head", sub=1, sides=9, **old)
    put(m, [spot(p) for p in ((9.6, -0.1, -0.6), (13.0, -0.3, -2.8), (15.2, -0.3, -6.2), (14.2, -0.2, -8.6))], [1.0, 1.15, 1.2, 0.7], "living", "head", count=10, **hook)
    put(m, [spot(p) for p in ((8.6, 0, -11.6), (11.6, 0, -13.4), (13.2, 0, -12.6))], [2.0, 1.7, 0.9], "living", "head", count=7, **hook)
    m.add(ball(0.75, 0.75, 0.75, 8, 6), "living", spot((11.6, 2.4, -12.2)), bone="head", sub=1, share=0.3, colors="LEECHES")
    for side in (1, -1):
        g = lambda x, y, z: spot((x, y * side, z))
        m.press(g(8.4, 5.6, -8.2), (3.4, 2.6, 4.0), 1.7, None, "head")
        eye = frame_at(g(8.2, 3.2, -1.7), (0.95, 0.20 * side, -0.02), (0, 0, 1), 1.0)
        m.add(moved(eye, ball(0.5, 2.65, 2.55, 16, 7)), "eye", bone="head", sub=1, color=GHOST, glow=1.0, share=0.6)
        m.add(moved(eye, ([(x + 0.5, y, z) for x, y, z in ball(0.55, 2.15, 2.1, 16, 7)[0]], ball(0.55, 2.15, 2.1, 16, 7)[1])), "plate", bone="head", sub=1, share=0.7, **brass)
        rim(m, [eye((0.85, 1.75 * math.cos(c), 1.7 * math.sin(c))) for c in (math.tau * k / 14 for k in range(14))], 0.28, "head", "plate", closed=True, share=0.4, **brass)
        m.add(moved(eye, ([(x + 1.0, y, z) for x, y, z in ball(0.25, 0.7, 0.9, 8, 6)[0]], ball(0.25, 0.7, 0.9, 8, 6)[1])), "plate", bone="head", sub=0, share=0.3, **brass)
        for k in range(5):
            # Grey hair that was pinned up once
            lock(m, [g(4.0 - 2.4 * k, 4.8 + 0.5 * k, 9.2 - 0.5 * k), g(3.0 - 2.6 * k, 8.4, 5.0), g(0.0 - 2.4 * k, 8.8, -2.0), g(-3.5 - 1.6 * k, 7.0, -7.0 - k)], 1.9, "locks", "head", 60 + k, 0.35, 0.6, colors="LINEN", tint=(1.15, 1.15, 1.25))
            lock(m, [g(7.6 - 1.8 * k, 0.6, 8.6 + 0.5 * k), g(5.4 - 2.2 * k, 3.6, 10.0), g(-1 - 1.6 * k, 5.6, 9.4), g(-7.0, 4.0, 5.0)], 1.9, "locks", "head", 70 + k, 0.3, 0.6, colors="LINEN", tint=(1.15, 1.15, 1.25))
        lock(m, [g(6.6, 5.6, 6.0), g(8.6, 7.0, 0.0), g(8.0, 7.6, -8.0), g(8.8, 7.2, -17.0)], 1.1, "locks", "head", 80, 0.7, 0.5, colors="LINEN", tint=(1.2, 1.2, 1.3))
    m.add(ball(4.6, 5.0, 4.4, 14, 10), "locks", spot((-11.0, 0, -1.0)), bone="head", sub=1, colors="LINEN", tint=(1.1, 1.1, 1.2), share=0.6)
    m.add(box(0.8, 1.0, 1.9, 0.3), "bone", spot((10.6, -1.2, -9.8)), bone="head", sub=1, colors="IVORIES", share=0.3, tint=(0.95, 0.85, 0.62))

    with worn(m, HEADGEAR):
        # The veil of a widow, over a comb made of somebody's ribs
        neck = along(["body", "head"], [106, 115])
        def hang(p):
            if p[2] > 104:
                return neck(p)
            t = min(1.0, (104 - p[2]) / 9) * min(1.0, abs(p[1]) / 9)
            return (("body", 1 - t), ("veil1" if p[1] > 0 else "veil2", t)) if t > 0.01 else (("body", 1.0),)
        folds = [(-1.5, 15.8, 21.6, 88, 66), (-1.4, 15.4, 20.0, 97, 62), (-1.2, 13.6, 16.0, 105, 58), (-0.6, 11.6, 11.8, 112, 56), (0.0, 11.0, 10.2, 120, 54), (0.2, 11.0, 9.9, 127, 46), (-0.8, 10.0, 8.9, 132, 32), (-2.6, 7.4, 6.6, 135.4, 8), (-3.0, 3.0, 2.6, 136.6, 1)]
        edge = cowl(m, folds, "wool", hang, 64, 1.1, 6, 1.5, share=1.5, lift=(88, 134, 0.10), **pale)
        put(m, edge[1:-1:2], [0.75, 0.85, 0.75], "wool", hang, count=54, sides=7, sub=1, share=0.8, **pale)
        for i in range(9):
            u = (i - 4) / 4
            root, tip = (-2.5 - 1.5 * abs(u), 6.2 * u, 132.5 - 2.5 * u * u), (-8.5 + 1.5 * u * u, 19.5 * u, 156 - 10 * abs(u) ** 1.7)
            mid = tuple(0.5 * (p + q) + d for p, q, d in zip(root, tip, (-1.5, 1.2 * u, 1.5)))
            put(m, [root, mid, tip], [1.25, 1.05, 0.35], "bone", "head", count=11, sides=8, sub=1, share=0.7, tint=(1.05, 1.02, 0.98))
        for t, r in ((0.45, 0.95), (0.74, 0.8)):
            bow = [tuple(p + (q - p) * t for p, q in zip((-2.5 - 1.5 * abs(u) - 1.5, 6.2 * u, 133 - 2.5 * u * u), (-8.5 + 1.5 * u * u, 19.5 * u, 156 - 10 * abs(u) ** 1.7))) for u in (k / 8 for k in range(-8, 9))]
            put(m, bow, [r] * 3, "bone", "head", count=34, sides=7, sub=1, share=0.7)
        for u in (-0.5, 0, 0.5):
            m.add(ball(1.0, 1.7, 2.1, 10, 7), "eye", (-5.0, 13.5 * u, 147.5 - 4 * abs(u)), bone="head", sub=1, color=GHOST, glow=0.7, share=0.4)
        # The veil goes over the comb as well, thin and torn
        grid = []
        for i, t in enumerate(np.linspace(0, 1, 9)):
            grid.append([(-6.0 - 13.0 * t ** 1.3 + 0.9 * math.sin(u * 9 + t * 3) * (0.3 + t), (15.5 + 2.5 * t) * u, 151 - 7 * abs(u) ** 1.7 - 32 * t ** 1.25 + (3.0 * (j % 2) if i == 8 else 0)) for j, u in enumerate(np.linspace(-1, 1, 21))])
        m.add(sheet(grid, 1.0), "wool", bone="head", sub=1, share=1.0, **pale)

    m.blood((21, 2, 46), 11, 0.75)
    m.blood((27, -8, 12), 15, 0.85)
    m.blood((-20, 14, 14), 14, 0.7)
    m.blood((13, -30, 60), 6, 0.6)
    m.blood(place((8, 8, -36)), 13, 0.8)
    m.blood(place((8, 14, 22)), 8, 0.75)
    m.mud = 9
