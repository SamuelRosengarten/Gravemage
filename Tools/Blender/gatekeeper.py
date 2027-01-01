"""The Gatekeeper of the Gallows Gate. In centimetres of the game. Ropes, chains and the other hanged are in gallows_folk.py."""

import math
import random

import numpy as np

from acting import unit
from bossworks import giant
from brood import both, by_path, face, frame_at, hand, knot, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, edge_blade, limb, loft, sheet, skirt
from gallows_folk import BEAM_X, BEAM_Z, key, links, noose, small_crow, strung_up
from oathbound import rim, rivets
from rpg_mesh import ball
from sculpted import path_points


def gatekeeper(m):
    """He hanged the army that came and then the army that held, and when nobody was left he hung up himself. The beam broke and came
    down with him. His orders were to let nobody out, so he tore the portcullis from the gate and wears it over his belly, and those
    who were still inside are still inside."""
    human_bones(m, hip=(0, 54, 186), knee=(10, 64, 102), ankle=(-6, 68, 26), shoulder=(4, 108, 352), elbow=(-8, 176, 268), hand=(66, 170, 190), neck=392)
    x, y, z = right = (66, -170, 190)
    for side, s in ((1, "l"), (-1, "r")):
        for k, (high, parent) in enumerate(((180, f"fore_{s}"), (140, f"chain_{s}1"), (100, f"chain_{s}2")), 1):
            m.bone(f"chain_{s}{k}", (56, 170 * side, high), parent)
        m.chain([f"chain_{s}1", f"chain_{s}2", f"chain_{s}3"], (56, 170 * side, 58), 0.05, 0.6)
    m.bone("keys", (52, -92, 178), "hips")
    m.chain(["keys"], (54, -94, 100), 0.25, 0.6)
    m.bone("apron1", (88, 0, 168), "hips")
    m.bone("apron2", (94, 0, 112), "apron1")
    m.chain(["apron1", "apron2"], (96, 0, 50), 0.35, 1.0)
    m.bone("noose1", (36, 40, 376), "body")
    m.bone("noose2", (70, 50, 332), "noose1")
    m.chain(["noose1", "noose2"], (80, 56, 262), 0.10, 0.6)
    flesh = dict(fuse="skin", colors="SALLOW", detail=0.55)
    iron, bright = dict(colors="IRONS", rust=0.55, tint=(0.62, 0.62, 0.70)), dict(colors="STEELS", rust=0.10)

    # A mountain with a cave in it
    trunk = [(0, 0, 160, 54, 74), (6, 0, 180, 72, 92), (16, 0, 208, 88, 104), (18, 0, 240, 92, 106), (10, 0, 276, 80, 100), (2, 0, 308, 72, 104), (-4, 0, 338, 68, 110), (-12, 0, 364, 56, 98), (-12, 0, 384, 42, 64), (-6, 0, 398, 26, 32), (-6, 0, 404, 0, 0)]
    spine = along(["hips", "body"], [180, 236])
    m.add(loft(trunk, 22), "bloated", bone=spine, sub=2, path=[(0, 0, 160), (0, 0, 404)], **flesh)
    both(m, [(52, 16, 346), (38, 62, 366), (6, 108, 364)], [15, 23, 20], "skin", "body", count=10, sides=12, sub=2, **flesh)
    both(m, [(-46, 30, 292), (-64, 46, 336), (-34, 80, 374)], [20, 36, 26], "skin", "body", count=10, sides=12, sub=2, **flesh)
    both(m, [(44, 82, 300), (56, 56, 322), (34, 94, 346)], [18, 27, 20], "skin", "body", count=9, sides=12, sub=2, **flesh)
    m.press((104, 0, 250), (64, 72, 84), 84, (-1, 0, 0), "skin")
    for side in (1, -1):
        for at, size, deep in (((-60, 20 * side, 330), (26, 12, 54), 9), ((8, 140 * side, 300), (26, 26, 12), 7), ((20, 176 * side, 246), (34, 9, 30), 6)):
            m.press(at, size, deep, None, "skin")
    # It healed around the iron
    edge = [(outline_at(trunk, 250 + 80 * math.cos(a))[0] + outline_at(trunk, 250 + 80 * math.cos(a))[2] * math.sqrt(max(0.1, 1 - (68 * math.sin(a) / 112) ** 2)) - 6, 68 * math.sin(a), 250 + 80 * math.cos(a)) for a in (math.tau * k / 16 for k in range(17))]
    put(m, edge, [13, 15, 13], "flesh", spine, count=44, sides=10, sub=1, share=0.9)
    put(m, [(px - 4, py * 1.12, 250 + (pz - 250) * 1.12) for px, py, pz in edge], [10, 12, 10], "skin", spine, count=40, sides=9, sub=1, **flesh)

    # Who is in there. There is a lantern too, because he likes to count them
    m.add(loft([(14, 0, 184, 0, 0), (16, 0, 188, 26, 46), (12, 0, 214, 30, 62), (10, 0, 280, 30, 62), (8, 0, 314, 22, 44), (8, 0, 322, 0, 0)], 16), "void", bone=spine, sub=1, dull=True, share=0.5)
    m.add(ball(13, 13, 17, 12, 9), "egg", (48, 0, 256), bone=spine, sub=2, lit=1.0, middle=(50, 0, 256), wide=36, tint=(1.0, 0.72, 0.42), share=0.8)
    for (px, py, pz), turn, size, seed, colors in (((58, -26, 284), 0.18, 1.9, 51, "LIVID"), ((66, 30, 228), -0.2, 2.0, 52, "DROWNED"), ((54, 30, 288), -0.1, 1.5, 53, "SWOLLEN"), ((62, -36, 222), 0.25, 1.7, 54, "SWOLLEN")):
        face(m, frame_at((px, py, pz), (1, turn, 0.05), (0, turn * 2, 1), size), "body" if pz > 236 else "hips", fuse=f"kept{seed}", gape=1.0, seed=seed, colors=colors, tint=(1.1, 1.08, 1.05))
    for i, (start, elbow, wrist, way, side, size) in enumerate((((50, -40, 262), (106, -42, 282), (150, -34, 306), (0.6, 0.2, 0.8), -1, 2.7), ((50, 40, 250), (112, 42, 242), (158, 48, 262), (0.8, 0.1, 0.5), 1, 2.7),
                                                                 ((46, 12, 292), (88, 13, 312), (116, 16, 340), (0.4, 0.1, 0.9), 1, 2.4), ((56, -14, 226), (118, -14, 212), (158, -20, 206), (0.9, -0.15, -0.2), -1, 2.6), ((56, 14, 206), (110, 13, 196), (138, 14, 170), (0.5, 0.1, -0.9), 1, 2.3))):
        look = dict(fuse=f"reach{i}", colors=("LIVID", "SWOLLEN", "DROWNED")[i % 3], tint=(1.12, 1.08, 1.04))
        bone = "body" if start[2] > 236 else "hips"
        put(m, [start, elbow, wrist], [9, 7.8, 5.4], "skin", bone, count=12, sides=9, sub=1, **look)
        hand(m, side, wrist, way, size=size, bone=bone, claws=None, seed=60 + i, curl=0.25, spread_out=1.6, front=(0, 0.3 * side, 1.0), **look)

    # The portcullis, teeth down
    bulge = lambda py, pz: 24 + 96 * math.sqrt(max(0.05, 1 - (py / 116) ** 2)) * (1 - 0.17 * ((pz - 236) / 74) ** 2)
    for k, py in enumerate((-54, -27, 0, 27, 54)):
        tall = 332 - 0.012 * py * py
        rod = [(bulge(py, pz), py + (3 * math.sin(pz * 0.05) if k == 3 else 0), pz) for pz in (tall, 300, 262, 222, 186, 160)]
        put(m, rod, [6.4, 6.2, 6.2, 6.2, 6.6, 7.4], "metal", spine, count=22, sides=6, sub=0, share=1.5, **iron)
        px, _, pz = rod[-1]
        put(m, [(px, py, 166), (px + 1, py, 154), (px - 1, py, 130)], [7.4, 9.5, 0.4], "metal", "hips", count=7, sides=4, sub=0, share=1.4, **iron)
    for pz, wide in ((308, 50), (244, 69), (180, 64)):
        put(m, [(bulge(py, pz) + 4, py, pz) for py in np.linspace(-wide, wide, 9)], [6.6] * 3, "metal", spine, count=20, sides=6, sub=0, share=1.4, flat=0.8, **iron)
        rivets(m, [(bulge(py, pz) + 10, py, pz) for py in (-54, -27, 0, 27, 54) if abs(py) < wide], 5.0, "body" if pz > 210 else "hips", **{**iron, "tint": (1.0, 0.98, 1.0)})

    # Legs like gateposts
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda a, b, c: (a, b * side, c)
        put(m, [f(0, 46, 196), f(4, 56, 164), f(9, 62, 130), f(12, 65, 102), f(2, 67, 74), f(-6, 68, 44), f(-6, 68, 24)], [50, 48, 39, 31, 33, 26, 22], "skin", along([f"leg_{s}", f"shin_{s}"], [118, 88]), count=18, sides=14, sub=2, dead=(70, 20), **flesh)
        m.add(skirt([(2, 50, 50, 184), (5, 50, 49, 156), (9, 44, 44, 122), (10, 42, 42, 84 if side > 0 else 74)], 12 + side, 16, 24, 0.06, thick=3.4), "wool", f(0, 57, 0), bone=along([f"leg_{s}", f"shin_{s}"], [118, 88]), sub=2, colors="SOOTS", tint=(1.1, 1.0, 1.06))
        m.add(loft([(-4, 68 * side, 28, 30, 29), (-4, 68 * side, 52, 32, 31), (0, 67 * side, 76, 38, 36), (3, 66 * side, 90, 41, 39)], 18), "metal", bone=f"shin_{s}", sub=1, share=1.1, **iron)
        for level, r in ((34, 34), (60, 37), (86, 43)):
            rim(m, [(-2 + r * math.cos(a), 67 * side + (r - 1) * math.sin(a), level) for a in (math.tau * k / 12 for k in range(12))], 3.6, f"shin_{s}", closed=True, count=18, **{**iron, "tint": (0.95, 0.93, 1.0)})
        put(m, [f(-30, 68, 14), f(-4, 69, 19), f(26, 73, 15), f(52, 78, 10)], [16, 22, 21, 16], "cured", f"foot_{s}", count=10, sides=14, sub=2, colors="STRAPS")
        links(m, [f(-26, 84, 42), f(-44, 96, 24), f(-60, 104, 7), f(-92, 112, 5)], 11, f"shin_{s}" if side > 0 else f"foot_{s}", share=0.7)

    # Arms: the strength of a windlass
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda a, b, c: (a, b * side, c)
        arm = along([f"arm_{s}", f"fore_{s}"], [288, 246])
        put(m, [f(0, 82, 356), f(4, 114, 356), f(0, 137, 328), f(-6, 158, 298), f(-8, 175, 268), f(8, 180, 246), f(38, 177, 216), f(62, 171, 193)], [36, 50, 42, 36, 29, 37, 29, 19], "skin", arm, count=24, sides=14, sub=2, dead=(226, 186), **flesh)
        put(m, [f(24, 120, 342), f(22, 144, 312), f(6, 166, 280)], [18, 24, 9], "skin", f"arm_{s}", count=9, sides=10, **flesh)
        put(m, [f(-24, 132, 334), f(-32, 156, 302), f(-28, 174, 276)], [16, 21, 9], "skin", f"arm_{s}", count=9, sides=10, **flesh)
        put(m, [f(-2, 192, 262), f(18, 194, 240), f(44, 185, 212)], [13, 19, 7], "skin", f"fore_{s}", count=9, sides=10, dead=(226, 186), **flesh)
        for k in range(3):
            put(m, [f(-4 + 8 * k, 162 + 6 * k, 264 - 4 * k), f(22 + 6 * k, 166 + 5 * k, 234 - 4 * k), f(52 + 3 * k, 165 + 4 * k, 204 - 2 * k)], [1.8, 3.0, 2.2], "skin", f"fore_{s}", count=8, sides=6, dead=(226, 186), **flesh)
        # The shackle. It was made for him, and it has grown in
        a, b = np.array(f(40, 176, 214), float), np.array(f(60, 171.6, 195), float)
        m.add(limb([tuple(a), tuple(a + (b - a) * 0.5), tuple(b)], [32, 33, 29], 16), "metal", bone=f"fore_{s}", sub=1, **iron)
        across = unit(np.cross(b - a, (0, 1, 0)))
        for t in (0.05, 0.95):
            c = a + (b - a) * t
            rim(m, [tuple(c + across * 33 * math.cos(u) + np.array([0, 33 * math.sin(u), 0])) for u in (math.tau * k / 14 for k in range(14))], 4.4, f"fore_{s}", closed=True, count=22, **{**iron, "tint": (1.0, 0.98, 1.05)})
        links(m, [f(56, 170, 176), f(56, 170, 130), f(56, 170, 58)], 14, along([f"chain_{s}1", f"chain_{s}2", f"chain_{s}3"], [170, 122, 80]), share=0.8)
        if side > 0:
            hand(m, 1, f(62, 171, 193), f(0.72, -0.02, -0.70), size=3.9, seed=3, curl=0.55, dead=(226, 186), fuse="skin", colors="SALLOW")
    put(m, [(x - 12, y, z + 14), (x - 2, y + 2, z + 5), (x + 8, y + 3, z - 3)], [21, 24, 22], "skin", "weapon", count=6, sides=12, sub=1, fuse="fist", colors="SALLOW", dead=(250, 200))
    for i in range(4):
        u = x - 15 + i * 12
        put(m, [(u, y + 14, z + 12), (u, y - 6, z + 23), (u, y - 23, z + 8), (u, y - 20, z - 12), (u, y - 4, z - 18)], [7.4, 8, 7.6, 7, 5], "skin", "weapon", count=14, sides=9, sub=1, fuse="fist", colors="SALLOW", dead=(250, 200))
    put(m, [(x - 20, y + 16, z + 4), (x - 8, y + 21, z - 10), (x + 12, y + 10, z - 18)], [8, 8, 6], "skin", "weapon", count=9, sides=9, sub=1, fuse="fist", colors="SALLOW", dead=(250, 200))
    for k in range(4):
        # He does not trust his own hand
        u = x - 20 + k * 13
        put(m, [(u + 3 * math.sin(a), y + 27 * math.cos(a), z + 3 + 25 * math.sin(a)) for a in (math.tau * i / 9 for i in range(10))], [3.2] * 3, "rope", "weapon", count=16, sides=6, thick=3.2, sub=0)

    # The axe. It was the counterweight of the drawbridge before somebody gave it an edge, and the edge is the only thing he keeps clean
    shaft = lambda t: (x + t, y, z + 2.0 * math.sin(t * 0.02))
    put(m, [shaft(t) for t in (-118, -60, 0, 70, 140, 216)], [9.5, 8.6, 8.2, 8.4, 9.0, 10.0], "wood", "weapon", count=18, sides=12, sub=1, tint=(0.72, 0.62, 0.58))
    for t in (-96, 60):
        put(m, [shaft(t), shaft(t + 18), shaft(t + 36)], [11.4, 12, 11.4], "metal", "weapon", count=6, sides=12, sub=1, **iron)
    m.add(ball(17, 17, 17, 12, 9), "metal", shaft(-124), bone="weapon", sub=1, **iron)
    put(m, [shaft(140), shaft(176), shaft(212)], [18, 21, 18], "metal", "weapon", count=7, sides=10, sub=1, **iron)
    bend = lambda k, n, out, drop=0: (176 + out * 1.12 * math.sin(math.radians(-62 + k * 124 / n)), 16 + out * 0.98 * math.cos(math.radians(-62 + k * 124 / n)) - drop)
    rows, chips = 17, {3: 8, 7: 5, 11: 13, 14: 6}
    for paint_, rings, look in (("plate", ((lambda k: (176 + (bend(k, rows - 1, 60)[0] - 176) * 0.62, 12 + 16 * abs(k - 8) / 8), 9), (lambda k: bend(k, rows - 1, 62), 7.5), (lambda k: bend(k, rows - 1, 96), 6.5)), dict(colors="WEATHERED", rust=0.22, tint=(0.62, 0.60, 0.70))),
                                ("honed", ((lambda k: bend(k, rows - 1, 92), 7.0), (lambda k: bend(k, rows - 1, 121 - chips.get(k, 0)), 0.5)), bright)):
        verts, faces, n = [], [], len(rings)
        for k in range(rows):
            for place, half in rings:
                px, pz = place(k)
                verts += [(x + px, y + half, z + pz), (x + px, y - half, z + pz)]
        for k in range(rows - 1):
            p, q = k * n * 2, (k + 1) * n * 2
            for r in range(n - 1):
                faces += [(p + 2 * r, q + 2 * r, q + 2 * r + 2, p + 2 * r + 2), (p + 2 * r + 1, p + 2 * r + 3, q + 2 * r + 3, q + 2 * r + 1)]
            faces += [(p, p + 1, q + 1, q), (p + 2 * n - 2, q + 2 * n - 2, q + 2 * n - 1, p + 2 * n - 1)]
        for base, flip in ((0, False), ((rows - 1) * n * 2, True)):
            for r in range(n - 1):
                quad = (base + 2 * r, base + 2 * r + 2, base + 2 * r + 3, base + 2 * r + 1)
                faces.append(quad[::-1] if flip else quad)
        m.add((verts, faces), paint_, bone="weapon", sub=0, share=1.8, **look)
    for side in (1, -1):
        rim(m, [(x + px, y + side * 7.6, z + pz) for px, pz in (bend(k, 10, 80) for k in range(11))], 3.0, "weapon", count=26, colors="BRASSES", rust=0.4)
        noose_mark = [(x + 176 + 14 * math.sin(a), y + side * 9, z + 44 + 15 * math.cos(a)) for a in (math.tau * k / 10 for k in range(11))]
        rim(m, [*noose_mark, (x + 176, y + side * 8, z + 74)], 2.8, "weapon", count=26, colors="BRASSES", rust=0.4)
    put(m, [(x + 176, y, z - 12), (x + 174, y, z - 46), (x + 152, y, z - 86)], [15, 12, 0.5], "metal", "weapon", count=9, sides=9, sub=1, **iron)
    for k in range(6):
        u = x + 100 + k * 30
        put(m, [(u, y - 8, z + 66 + 9 * (k % 2)), (u + 2, y - 11, z + 44), (u, y - 10, z + 22 - 8 * (k % 3))], [3, 4.6, 1.2], "gore", "weapon", count=8, sides=7, sub=0)

    # A sack like those he gave to everybody else. He has cut only one hole in it
    pale = dict(colors="BANDAGES", tint=(1.14, 1.08, 1.0), detail=0.8)
    hood = [(6, 0, 372, 52, 58), (12, 0, 386, 46, 48), (15, 0, 400, 37, 36), (20, 0, 416, 41, 42), (20, 0, 434, 40, 43), (13, 0, 452, 36, 41), (4, 0, 466, 27, 36), (-2, 0, 474, 15, 26), (-3, 0, 477, 0, 0)]
    m.add(loft(hood, 22), "wool", bone=along(["body", "head"], [384, 404]), sub=2, fuse="hood", **pale)
    for a, deep in ((40, 6), (75, 7), (-50, 6), (-85, 7), (130, 7), (-140, 7), (180, 6)):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.press((15 + 40 * c, 38 * v, 404), (14, 14, 26), deep, None, "hood")
    for side in (1, -1):
        # The corners of the sack
        put(m, [(0, 20 * side, 458), (-4, 36 * side, 472), (-10, 49 * side, 484 - 12 * (side < 0)), (-18, 56 * side, 486 - 26 * (side < 0))], [18, 14, 9, 1.5], "wool", "head", count=10, sides=10, sub=1, fuse="hood", **pale)
    for a, r, low, high in ((30, 41, 396, 424), (58, 42, 398, 446), (-28, 41, 396, 420), (-60, 42, 398, 450), (105, 42, 398, 452), (-110, 42, 398, 448), (150, 40, 398, 440), (-155, 40, 398, 444)):
        # Pulled together by the rope
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(15 + (r - 2) * c, (r - 1) * v, low), (19 + (r + 2) * c, (r + 3) * v, (low + high) / 2), (17 + (r - 4) * c, (r - 3) * v, high)], [3.5, 4.5, 1.0], "wool", "head", count=8, sides=7, sub=1, fuse="hood", **pale)
    m.press((60, 15, 432), (22, 15, 13), 20, (-1, 0, 0), "hood")
    m.add(ball(9, 12.5, 10.5, 12, 9), "void", (45, 15, 432), bone="head", sub=1, share=0.6, dull=True)
    m.add(ball(5.4, 6.4, 5.6, 12, 8), "eye", (52.5, 15, 432), bone="head", sub=1, share=0.9, color=(1.0, 0.46, 0.10), glow=0.95)
    rim(m, [(60 - 0.018 * (14.5 * math.cos(a)) ** 2 - 2.5 * abs(math.cos(a)), 15 + 14.5 * math.cos(a), 432 + 12.5 * math.sin(a)) for a in (math.tau * k / 11 for k in range(11))], 2.0, "head", "wool", closed=True, **{k: v for k, v in pale.items() if k != "detail"})
    # The other eye is sewn to, and so is the mouth
    for (ax, ay, az), (bx, by, bz), count, tall_ in (((57, -6, 432), (48, -27, 436), 4, 7), ((56, -17, 405), (56, 17, 403), 7, 7.5)):
        put(m, [(ax, ay, az), ((ax + bx) / 2 + 2, (ay + by) / 2, (az + bz) / 2 - 3), (bx, by, bz)], [1.8, 2.4, 1.8], "void", "head", count=8, sides=6, sub=0)
        for k in range(count):
            t = (k + 0.5) / count
            px, py, pz = ax + (bx - ax) * t + 2.5 * math.sin(math.pi * t) + 1, ay + (by - ay) * t, az + (bz - az) * t - 2.5 * math.sin(math.pi * t)
            put(m, [(px - 1, py - 1, pz + tall_), (px + 2.6, py, pz), (px - 1, py + 1, pz - tall_)], [1.6, 2.1, 1.6], "rope", "head", count=6, sides=6, sub=0, thick=1.8, tint=(0.62, 0.45, 0.42))
    for k in range(5):
        y0 = -13 + k * 6.5
        put(m, [(57, y0, 402), (60, y0, 394), (59 + k % 2, y0 * 1.1, 380), (66, y0 * 1.2, 366 - 10 * (k % 3))], [2.6, 3.6, 3.0, 0.8], "gore", along(["body", "head"], [376, 396]), count=12, sides=7, sub=0)

    # His own rope. It is still tied to the beam
    wound = [(14 + 50 * math.cos(a), 49 * math.sin(a), 388 - 9 * math.cos(a) + 2 * math.sin(3 * a)) for a in (math.tau * i / 16 for i in range(17))]
    for lift, scale in ((0, 1.0), (13, 0.90)):
        put(m, [(14 + (px - 14) * scale, py * scale, pz + lift) for px, py, pz in wound], [7.6] * 3, "rope", "body", count=44, sides=9, thick=7.6, sub=0, share=1.3)
    knot(m, (34, 40, 384), 15, "rope", "body", thick=6, sub=1)
    put(m, [(28, 44, 390), (-8, 46, 440), (-50, 30, 490), (BEAM_X, 20, BEAM_Z - 4)], [6.4] * 4, "rope", "body", count=20, sides=8, thick=6.4, sub=0)
    hang = along(["body", "noose1", "noose2"], [392, 366, 326])
    put(m, [(38, 42, 384), (62, 48, 358), (74, 52, 320), (78, 55, 292)], [6.2] * 4, "rope", hang, count=16, sides=8, thick=6.2, sub=0)
    noose(m, (78, 55, 296), 19, 5.0, "noose2", coils=3, turn=12)

    # A piece of the gate, bent over his left shoulder
    grid = [[(8 + 60 * math.sin(math.radians(u)), 112 + 32 * math.sin(math.radians(v)) - 6 * (1 - math.cos(math.radians(u))), 354 + 62 * math.cos(math.radians(u)) * math.cos(math.radians(v))) for u in range(-75, 76, 25)] for v in (-24, 6, 36, 66)]
    m.add(sheet([[tuple(np.array(p) - unit(np.array(p) - (8, 110, 340)) * 3) for p in row] for row in grid], 5.0), "plate", bone="arm_l", sub=1, share=1.2, colors="IRONS", rust=0.7, tint=(0.66, 0.62, 0.70))
    for row in grid:
        put(m, row, [5.4] * 3, "metal", "arm_l", count=14, sides=6, sub=0, **iron)
    for j in (1, 3, 5):
        column = [row[j] for row in grid]
        up = unit(np.array(column[0]) - (8, 120, 330))
        put(m, [tuple(np.array(column[0]) + up * 46 + (0, -14, 8)), tuple(np.array(column[0]) + up * 6), *column[1:]], [0.6, 9.0, 6.0, 5.6, 5.6], "metal", "arm_l", count=14, sides=6, sub=0, share=1.3, **iron)
    rivets(m, [grid[i][j] for i in (1, 2) for j in (1, 3, 5)], 8, "arm_l", colors="BRASSES", rust=0.35)

    # Belt, a butcher's apron, the keys, and one more rope than he needs
    belt = [on_body(trunk, a, 172 - 8 * math.cos(math.radians(a)), 6) for a in range(0, 360, 20)]
    rim(m, belt, 10, "hips", "cured", closed=True, count=40, colors="STRAPS")
    grid = [[(92 + 8 * i / 8 + 9 * math.sin(j * 1.1 + 1) * (i / 8) - 0.012 * ((j - 6) * 11) ** 2 * (1 - 0.4 * i / 9), (j - 6) * (9.0 + 2.8 * i / 8), 168 - 124 * i / 8 + (14 * (j % 3) - 7 if i == 8 else 0)) for j in range(13)] for i in range(9)]
    m.add(sheet(grid, 3.6), "cured", bone=along(["hips", "apron1", "apron2"], [170, 150, 92]), sub=2, colors="STRAPS", tint=(0.85, 0.62, 0.62), share=1.1)
    for side in (1, -1):
        rivets(m, [(90 + k, side * (50 + 3 * k), 160 - 22 * k) for k in range(5)], 3.6, "apron1", colors="BRASSES", rust=0.3)
    ring = [(54, -94 + 22 * math.sin(a), 150 + 24 * math.cos(a)) for a in (math.tau * k / 12 for k in range(13))]
    put(m, ring, [3.4] * 3, "metal", "keys", count=24, sides=7, sub=0, colors="BRASSES", rust=0.25)
    for k, (turn, long) in enumerate(((-34, 56), (-10, 70), (16, 62), (40, 48))):
        a = math.radians(180 + turn * 0.9)
        key(m, (56 + 2 * (k % 2), -94 - 22 * math.sin(a), 152 + 24 * math.cos(a)), long, "keys", turn * 1.4, ("BRASSES", "IRONS", "BRASSES", "RUSTS")[k])
    for k in range(4):
        put(m, [(40 + 2.5 * k, 98 + 22 * math.sin(a) + k, 142 + 34 * math.cos(a)) for a in (math.tau * i / 12 for i in range(13))], [4.4] * 3, "rope", "hips", count=22, sides=6, thick=4.4, sub=0)
    noose(m, (52, 104, 118), 15, 4.0, "hips", coils=3, turn=-10)

    # His gallows. Four more hang from it: they fall off one by one
    dark = dict(tint=(0.78, 0.68, 0.66))
    put(m, [(-58, 0, 206), (BEAM_X, 0, 300), (BEAM_X, 0, 420), (BEAM_X, 0, BEAM_Z + 22)], [14, 16, 16, 15], "wood", "body", count=14, sides=6, sub=0, share=1.3, **dark)
    put(m, [(BEAM_X, -198, BEAM_Z + 4), (BEAM_X, -90, BEAM_Z), (BEAM_X, 30, BEAM_Z + 1), (BEAM_X, 194, BEAM_Z - 5)], [14.5, 16, 16, 14], "wood", "body", count=18, sides=6, sub=0, share=1.4, **dark)
    for side in (1, -1):
        put(m, [(BEAM_X, 4 * side, BEAM_Z - 96), (BEAM_X, 46 * side, BEAM_Z - 48), (BEAM_X, 90 * side, BEAM_Z - 4)], [10, 10.4, 10], "wood", "body", count=8, sides=6, sub=0, **dark)
        for py in (186, 30):
            rim(m, [(BEAM_X + 19 * math.cos(a), py * side + 4 * math.sin(a), BEAM_Z - 1 + 19 * math.sin(a)) for a in (math.tau * k / 10 for k in range(10))], 4.2, "body", closed=True, count=16, **iron)
        links(m, [(BEAM_X + 6, 14 * side, 402), (-46, 56 * side, 396), (-4, 92 * side, 400), (40, 84 * side, 368), (30, 104 * side, 322), (-30, 104 * side, 300), (BEAM_X - 4, 20 * side, 290)], 13, "body", share=0.7)
    for a in range(0, 360, 45):
        t = math.radians(a)
        put(m, [(BEAM_X + 16 * math.cos(t), 16 * math.sin(t), 312), (BEAM_X + 26 * math.cos(t) + 6, 30 * math.sin(t), 292), (BEAM_X + 32 * math.cos(t) + 14, 38 * math.sin(t), 266 - 8 * (a % 5))], [6, 9, 3], "flesh", "body", count=7, sides=8, sub=1)
    for number, y0, rope, size, seed, hooded in ((1, -158, 26, 1.34, 5, True), (2, 150, 62, 1.36, 8, False), (3, -84, 74, 1.22, 7, False), (4, 80, 18, 1.24, 10, True)):
        strung_up(m, number, (BEAM_X - (4 if number > 2 else 0), y0, BEAM_Z - 10), rope, size, seed, hooded)
    for py, way, size in ((-112, (0.9, 0.3, 0), 2.1), (34, (0.7, -0.6, 0), 1.9)):
        small_crow(m, (BEAM_X, py, BEAM_Z + 15), way, size, "body")

    m.blood((96, 0, 182), 46, 0.9)
    m.blood((98, 0, 62), 44, 0.9)
    m.blood((x + 176, y, z + 24), 40, 0.8)
    m.blood((60, 0, 400), 27, 1.0)
    m.blood((20, 30, 470), 20, 0.7)
    m.blood((66, 176, 172), 40, 0.9)
    m.blood((66, -176, 186), 34, 0.8)
    giant(m, 112, mud=40)
    m.grain = 2.0
