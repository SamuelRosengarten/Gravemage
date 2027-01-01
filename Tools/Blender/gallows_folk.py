"""What lives at the Gallows Gate: the hanged who kept their rope, the crows that ate from them, and the one who hanged them all.

Sculpted with sculpted.py, like brood.py and oathbound.py, whose tools it uses. Everything is in the size of the game.
"""

import math
import random

import numpy as np

import gallows_acting
from brood import both, by_path, face, frame_at, hand, knot, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, around_legs, edge_blade, limb, loft, share, sheet, skirt, smooth_step
from oathbound import long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cone, cylinder
from sculpted import path_points


def links(m, points, size, bone, paint="metal", every=2.3, **options):
    """A chain along a line. bone may be a function from a point to weights; every link follows one place only."""
    points = [np.array(p, float) for p in points]
    spans = [np.linalg.norm(b - a) for a, b in zip(points, points[1:])]
    count = max(2, round(sum(spans) / (size * every)))

    def at(t):
        d = t * sum(spans)
        for a, b, long in zip(points, points[1:], spans):
            if d <= long or b is points[-1]:
                return a + (b - a) * min(1.0, d / max(long, 1e-6))
            d -= long
    for i in range(count):
        p, q = at(i / count), at((i + 1) / count)
        way = (q - p) / max(np.linalg.norm(q - p), 1e-6)
        side = np.cross(way, (0.0, 1.0, 0.0) if abs(way[1]) < 0.8 else (1.0, 0.0, 0.0))
        side /= np.linalg.norm(side)
        if i % 2:
            side = np.cross(way, side)
        middle, reach = (p + q) / 2, np.linalg.norm(q - p) * 0.72
        ring = [tuple(middle + way * reach * c + side * size * 0.62 * s) for c, s in ((1, 0), (0.6, 0.95), (-0.6, 0.95), (-1, 0), (-0.6, -0.95), (0.6, -0.95), (1, 0))]
        held = bone(tuple(middle)) if callable(bone) else bone
        put(m, ring, [size * 0.25] * 3, paint, (lambda w: lambda p: w)(held) if callable(bone) else held, count=13, sides=6, sub=0, rust=options.get("rust", 0.9), share=options.get("share", 0.55), colors=options.get("colors", "IRONS"))


def noose(m, at, radius, thick, bone, tilt=0.0, turn=0.0, coils=5, **options):
    """A loop that hangs from its knot at `at`, in a plane that faces +X before it is turned."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    place = lambda y, z: (at[0] + y * s + tilt * z, at[1] + y * c, at[2] + z)
    top = -thick * 1.6 * coils
    line = [place(radius * 0.92 * math.sin(a), top - radius * 1.12 + radius * 1.12 * math.cos(a)) for a in (math.tau * i / 14 for i in range(15))]
    put(m, line, [thick] * 3, "rope", bone, count=32, sides=8, thick=thick, **options)
    for i in range(coils):
        z = -thick * 1.6 * (i + 0.5)
        ring = [(place(0, z)[0] + thick * 1.5 * math.cos(a), place(0, z)[1] + thick * 1.5 * math.sin(a), at[2] + z) for a in (math.tau * k / 6 for k in range(7))]
        put(m, ring, [thick * 0.85] * 3, "rope", bone, count=10, sides=6, thick=thick, share=0.7, **options)


def small_crow(m, at, way, size, bone):
    """It has found its place, and is not afraid of him."""
    place = frame_at(at, way, (0, 0, 1), size)
    line = lambda points, radii, paint="feather", **more: put(m, [place(p) for p in points], [r * size for r in radii], paint, bone, **{**dict(count=8, sides=8, sub=1, fuse=None), **more})
    line([(-5, 0, 3.6), (0, 0, 5.4), (4.4, 0, 8.6), (5.8, 0, 12.0)], [2.6, 4.2, 3.4, 2.3])
    m.add(moved(place, ([(x + 6.8, y, z + 13.2) for x, y, z in ball(2.9, 2.4, 2.5, 10, 7)[0]], ball(2.9, 2.4, 2.5, 10, 7)[1])), "feather", bone=bone, sub=1)
    line([(8.8, 0, 13.3), (11.6, 0, 12.8), (14.6, 0, 11.0)], [1.3, 1.0, 0.1], "horn", count=5, sides=6, colors="SOOTS")
    for side in (1, -1):
        line([(4, 2.6 * side, 8.6), (-2, 4.4 * side, 6.6), (-8, 3.2 * side, 2.6), (-13, 1.4 * side, -1.0)], [1.0, 2.6, 2.0, 0.3], flat=0.4)
        m.add(ball(0.55 * size, 0.55 * size, 0.55 * size, 6, 5), "eye", place((8.2, 2.0 * side, 13.9)), bone=bone, sub=0, share=0.4, color=(1.0, 0.20, 0.06), glow=0.8)
        line([(1, 1.6 * side, 2), (1.4, 1.8 * side, -1)], [0.6, 0.5], "horn", count=3, sides=5, sub=0, colors="SOOTS")
    line([(-4, 0, 3), (-11, 0, -0.5), (-18, 0, -4.5)], [2.0, 2.3, 1.4], flat=0.35)


def hangman(m):
    """Whoever hanged him tied the knot badly. His neck gave way, he did not. He has pulled the gallows out of the ground and carries it with
    him, rope and all, because he has never been taken down."""
    from monstrous import drip, near_to, tooth
    from anatomy import crumple, drape, sheet as cloth_sheet, tube

    human_bones(m, hip=(0, 8.5, 68), knee=(4, 10, 38), ankle=(-1, 10.5, 8), shoulder=(0, 18, 108), elbow=(-3, 25, 80), hand=(12, 29, 55), neck=112, weapon=False)
    m.bone("skull", (3, 5, 132), "head")
    m.chain(["skull"], (7, 19, 141), 0.5, 0.7)
    for name, at, parent in (("line1", (-9, -3, 122), "head"), ("line2", (-20, -5, 98), "line1"), ("line3", (-26, -6, 66), "line2"), ("line4", (-29, -6, 34), "line3"), ("loop1", (16, -30, 52), "palm_r"), ("loop2", (17, -30, 38), "loop1"), ("board", (10, 0, 103), "body")):
        m.bone(name, at, parent)
    m.chain(["line1", "line2", "line3", "line4"], (-34, -6, 5), 0.10, 1.0, behind=-4)
    m.chain(["loop1", "loop2"], (17, -30, 14), 0.22, 0.8)
    m.chain(["board"], (14, 0, 84), 0.5, 0.8)
    flesh = dict(fuse="skin", colors="LIVID", tint=(1.14, 1.10, 1.05))
    sack = dict(colors="HEMPS", tint=(1.22, 1.16, 1.06))
    old_wood = dict(colors="TIMBER", tint=(0.86, 0.80, 0.80))
    spine = along(["hips", "body"], [66, 80])

    # Starved: every rib, the breastbone, the edge of the hips, and a belly that the crows have opened
    trunk = [(0, 0, 58, 7.5, 9.8), (0, 0, 64, 9.4, 12.8), (0.3, 0, 71, 8.2, 11.4), (0.3, 0, 79, 7.0, 10.0), (1.0, 0, 88, 9.4, 13.2), (0.8, 0, 97, 11, 15.8), (-0.4, 0, 105, 9.6, 16.8), (-0.6, 0, 110, 6.6, 10), (0, 0, 114, 4, 4.6), (0, 0, 115, 0, 0)]
    m.add(loft(trunk, 18), "skin", bone=spine, path=[(0, 0, 58), (0, 0, 115)], sub=2, **flesh)
    for i in range(7):
        z, drop = 104.5 - i * 3.9, 4.6 + i * 1.3
        both(m, [on_body(trunk, a, z - drop * (1 - abs(a) / 150) + 2, 0.2) for a in (16, 44, 76, 112, 150)], [0.8, 1.25, 1.35, 1.2, 0.7], "skin", "body", count=11, sides=7, **flesh)
    put(m, [(12.0, 0, 103), (12.6, 0, 96), (10.8, 0, 88)], [1.5, 1.7, 1.0], "skin", "body", count=7, sides=7, **flesh)
    for i in range(11):
        x, _, rx, _ = outline_at(trunk, 66 + i * 4.5)
        m.add(ball(1.9, 1.7, 1.9, 8, 6), "skin", (x - rx - 0.3, 0, 66 + i * 4.5), bone=spine, sub=1, **flesh)
    both(m, [(7, 2.2, 109.6), (6.0, 9, 111.6), (0.5, 17, 111)], [1.3, 1.5, 1.8], "skin", "body", sides=7, **flesh)
    both(m, [(9.0, 3.5, 105), (8.4, 10, 103), (3.0, 16.5, 104)], [1.2, 2.6, 2.4], "skin", "body", sides=8, flat=0.7, **flesh)
    both(m, [(-8.5, 5, 104), (-9.5, 9, 98), (-8.6, 7, 91)], [1.5, 2.6, 1.0], "skin", "body", sides=8, flat=0.6, **flesh)
    both(m, [(7.6, 4.5, 64), (6.2, 9.8, 69), (0, 12.6, 71)], [1.0, 1.9, 1.5], "skin", "hips", sides=7, **flesh)
    m.press((9.5, 3.5, 78), (7, 6.2, 7.5), 6, (-1, -0.1, 0), "skin")
    m.add(ball(5.4, 5.8, 7.6, 12, 9), "gore", (3.6, 3.2, 78), bone=spine, sub=1, dark=0.55)
    for i, (y, long) in enumerate(((0.5, 16), (3.6, 29), (6.4, 12), (2.2, 22))):
        put(m, [(6.6, y, 76 - i), (12.0, y * 1.1, 72 - i), (12.6, y * 1.2, 65), (11.4, y * 1.05 + 0.8 * math.sin(i * 3), 75 - long)], [1.8, 2.2, 1.9, 0.9], "flesh" if i % 2 else "gore", "hips", count=13, sides=8, sub=1)

    # The neck, as long as the drop made it, and the rope still in it
    put(m, [(0, 0, 110), (1, 0.4, 117), (2, 2, 124), (3.4, 5.4, 131), (5, 10, 136)], [5.8, 3.7, 2.9, 3.3, 4.4], "skin", along(["body", "head"], [109, 115]), count=14, sides=10, sub=2, **flesh)
    for k in range(6):
        a = math.radians(-80 + k * 44)
        put(m, [(3.2 * math.cos(a), 3.2 * math.sin(a), 111), (1.6 + 2.4 * math.cos(a), 1.2 + 2.4 * math.sin(a), 121), (3.4 + 2.6 * math.cos(a), 5 + 2.6 * math.sin(a), 130)], [0.9, 0.95, 0.7], "skin", "head", count=8, sides=6, **flesh)
    for dz, r in ((0, 4.2), (2.6, 4.0)):
        put(m, [(1.5 + r * math.cos(a), 1.5 + r * math.sin(a), 121.4 + dz - 1.2 * math.sin(a) - 0.7 * math.cos(a)) for a in (math.tau * i / 12 for i in range(13))], [1.4] * 3, "rope", "head", count=24, sides=8, thick=1.4)
    knot(m, (-2.6, -2.4, 124), 3.0, "rope", "head", thick=1.3)
    for side in (1, -1):
        drip(m, (4.6, 1.5 + 2.4 * side, 120), 10 + 3 * side, 0.9, along(["body", "head"], [109, 115]), side)

    # A sack over what is left of his face. One eye has worked its way out of it, and the tongue
    head = frame_at((9, 17.5, 142), (1, 0.10, -0.16), (0.10, 0.80, 0.62), 1.0)
    fold = lambda a, t: 0.55 * math.sin(a * 5 + 2 * t) * (0.25 + 1.2 * abs(t - 0.55)) + 0.4 * math.sin(a * 9 + 1 + 3 * t) * max(0.0, t - 0.55)
    rows = []
    for i, (x, rx, ry, z) in enumerate(path_points([(-1.4, 0.15, 0.15, 12.4), (-1.3, 5.2, 6.4, 11.4), (-1.2, 9.0, 8.0, 8.0), (-0.6, 11.2, 9.0, 1.5), (0.6, 10.9, 8.8, -5), (0.2, 9.6, 7.8, -11), (-2.0, 6.0, 5.6, -15), (-3.2, 6.6, 6.4, -19)], 18)):
        t = i / 17
        line = []
        for j in range(33):
            a = math.tau * (j % 32) / 32
            nose = 1.9 * math.exp(-(math.remainder(a, math.tau) / 0.22) ** 2) * math.exp(-((z + 3.2) / 2.8) ** 2)
            brow = 1.0 * math.exp(-(math.remainder(a, math.tau) / 0.9) ** 2) * math.exp(-((z - 2.0) / 1.5) ** 2)
            out = fold(a, t) + nose + brow
            rag = 2.5 * (j % 3 == 0) if i == 17 else 0
            line.append(head((x + (rx + out) * math.cos(a), (ry + out) * math.sin(a), z + rag)))
        rows.append(line)
    m.add(cloth_sheet(rows, 1.0), "wool", bone="skull", sub=1, fuse="sack", share=1.3, **sack)
    # The corners of the sack stand up like ears
    for side in (1, -1):
        put(m, [head((-1.2, 3.2 * side, 9.6)), head((-1.6, 8.0 * side, 12.4)), head((-3.4, 11.6 * side, 14.2 - 2.6 * (side > 0)))], [3.6, 2.5, 0.9], "wool", "skull", count=8, sides=9, flat=0.5, fuse="sack", sub=1, **sack)
    put(m, [head((9.6 * math.cos(a) - 1.2, 8.2 * math.sin(a), -12.2 + 0.8 * math.sin(a * 2))) for a in (math.tau * k / 12 for k in range(13))], [1.15] * 3, "rope", "skull", count=24, sides=7, thick=1.15)
    m.add(moved(head, ball(8.6, 7.0, 10.4, 12, 9)), "skin", bone="skull", sub=1, fuse=None, share=0.3, colors="STRANGLED")
    m.press(head((11.6, -3.9, -0.6)), (4.0, 2.7, 2.4), 3.0, tuple(-head.axes[:, 0]), "sack")
    m.press(head((11.4, 3.9, -0.6)), (4.0, 2.2, 1.8), 1.6, tuple(-head.axes[:, 0]), "sack")
    m.press(head((11.4, 0.4, -8.2)), (4.4, 3.6, 2.9), 4.0, tuple(-head.axes[:, 0]), "sack")
    from anatomy import eyeball
    m.add(moved(head, ([(x + 8.6, y - 3.9, z - 0.6) for x, y, z in ball(1.2, 2.5, 2.2, 10, 7)[0]], ball(1.2, 2.5, 2.2, 10, 7)[1])), "void", bone="skull", sub=1, dull=True, share=0.5)
    eyeball(m, head((9.6, -3.9, -0.6)), tuple(head.axes @ np.array((1.0, -0.1, -0.1))), 1.95, (1.0, 0.56, 0.12), 0.9, "skull")
    m.add(moved(head, ([(x + 7.2, y + 0.4, z - 8.2) for x, y, z in ball(1.8, 3.2, 2.6, 10, 7)[0]], ball(1.8, 3.2, 2.6, 10, 7)[1])), "void", bone="skull", sub=1, dull=True, share=0.5)
    for i in range(5):
        y = -2.0 + i * 1.2
        tooth(m, head((9.2 - 0.12 * y * y, y, -6.0)), tuple(-head.axes[:, 2]), 2.2, 0.75, "skull")
    put(m, [head((7, 0.3, -9.0)), head((11.5, 0.6, -10.4)), head((13.6, 1.2, -15)), head((13.2, 1.8, -21)), head((13.8, 2.2, -25))], [2.0, 2.5, 2.4, 2.1, 0.7], "flesh", "skull", count=14, sides=9, flat=0.6, sub=1, tint=(0.72, 0.46, 0.66))
    drip(m, head((11.2, 4.0, -1.2)), 9, 0.9, "skull", 3)
    for side in (1, -1):
        put(m, [head((9.2, 2.4 * side + 0.4, -6)), head((10.3, 3.4 * side + 0.4, -9)), head((8.8, 2.4 * side + 0.4, -11.4))], [0.35, 0.5, 0.35], "rope", "skull", count=6, sides=5, sub=0, thick=0.5)

    # His gallows: the post on his back, the arm over his head, the brace, and the rope that goes up to it
    top, tip = np.array((-15.0, 7.0, 147.0)), np.array((13.0, -14.0, 151.0))
    foot = np.array((-13.5, 8.0, 50.0))
    def beam(a, b, wide, bone="body"):
        a, b = np.array(a, float), np.array(b, float)
        mid = frame_at(tuple((a + b) / 2), tuple(b - a), (0, 0, 1) if abs((b - a)[2]) < 60 else (1, 0, 0), 1.0)
        m.add(moved(mid, box(float(np.linalg.norm(b - a)), wide, wide * 0.92, 0.10)), "wood", bone=bone, sub=0, bevel=0.6, path=[tuple(a), tuple(b)], share=1.2, **old_wood)
    beam(foot, top + (0, 0, 8), 7.2)
    beam(top + (tip - top) * -0.16, tip, 6.6)
    beam(top + (0.2, 0, -19), top + (tip - top) * 0.47 + (0, 0, -1), 4.4)
    for k in range(5):
        a = math.tau * k / 5
        put(m, [tuple(foot + (1.8 * math.cos(a), 1.8 * math.sin(a), 3)), tuple(foot + (2.2 * math.cos(a), 2.2 * math.sin(a), -3 - 3.5 * (k % 2)))], [1.5, 0.2], "wood", "body", count=4, sides=5, sub=0, **old_wood)
    hook = top + (tip - top) * 0.74
    for dz in (-3.2, 0, 3.2):
        place = frame_at(tuple(hook), tuple(tip - top), (0, 0, 1), 1.0)
        put(m, [place((dz * 0.55, 5.0 * math.cos(a), 5.0 * math.sin(a))) for a in (math.tau * k / 10 for k in range(11))], [1.2] * 3, "rope", "body", count=16, sides=6, sub=0, thick=1.2)
    taut = lambda p: share(("body", smooth_step(126, 144, p[2])), ("head", 1 - smooth_step(126, 144, p[2])))
    put(m, [(-2.0, -2.6, 125), (0.5, -4.6, 138), tuple(hook - (0, 0, 2))], [1.45] * 3, "rope", taut, count=14, sides=8, thick=1.45)
    small_crow(m, tuple(tip + (-3.4, 2.4, 3.9)), (0.5, 0.86, 0), 0.72, "body")
    # What holds it on him
    for lean in (1, -1):
        loop = [on_body(trunk, a, 95 + lean * 9 * math.sin(math.radians(a)) - 2, 1.7 if a < 130 or a > 230 else 2.0) for a in range(0, 361, 24)]
        put(m, loop, [1.25] * 3, "rope", "body", count=36, sides=7, thick=1.25)
    for z in (72, 104):
        put(m, [(-13 + 6.2 * math.cos(a), 8 + 6.2 * math.sin(a), z + 1.5 * math.sin(a)) for a in (math.tau * k / 10 for k in range(11))], [1.25] * 3, "rope", "body", count=18, sides=6, sub=0, thick=1.25)
    swing = along(["line1", "line2", "line3", "line4"], [112, 84, 50, 18])
    put(m, [(-4, -3, 124), (-9, -3, 125), (-15, -4, 115), (-20, -5, 98), (-25, -5.6, 70), (-28, -6, 42), (-31, -6, 18), (-34, -6, 5)], [1.45] * 3, "rope", swing, count=40, sides=8, thick=1.45, share=1.1)
    for k in range(5):
        a = math.tau * k / 5
        put(m, [(-33.5, -6, 9), (-35 + 2 * math.cos(a), -6 + 2 * math.sin(a), 5), (-36 + 4 * math.cos(a), -6 + 4 * math.sin(a), 1.6)], [0.8, 0.6, 0.2], "rope", "line4", count=5, sides=5, thick=0.6, sub=0)

    # The board says how many it has been since
    m.add(box(2.0, 21, 8.6, 0.14), "wood", (12.9, 0, 89), (2, 8, 0), bone="board", sub=0, bevel=0.6, path=[(13, -10, 89), (13, 10, 89)], colors="TIMBER", tint=(1.25, 1.10, 1.0), share=1.1)
    for i in range(8):
        y = -8 + 2.1 * (i + i // 5)
        slash = i == 4
        put(m, [(14.9, y - (8.4 if slash else 0), 91.6 - (slash * 1.0)), (15.1, y - (4 if slash else 0), 89), (15.4, y + (0.6 if slash else 0), 86.4)], [0.5, 0.75, 0.35], "gore", "board", count=5, sides=6, sub=0, flat=0.6, dark=0.7)
    both(m, [(13.4, 9, 93), (10, 8, 103), (1, 6, 113), (-4, 3, 113)], [0.75] * 3, "rope", lambda s: along(["board", "body"], [95, 105]), count=14, sides=6, thick=0.75)

    # Arms. The left one is bone from the elbow on: it was nearest to the crows
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [86, 74])
        line, radii = [f(-1, 12, 107), f(0, 18, 108), f(-1, 21, 99), f(-2.4, 23.6, 89), f(-3, 25, 80), f(1, 26.4, 72), f(7, 28, 63), f(12, 29, 55)], [3.6, 5.2, 3.9, 3.1, 3.3, 3.4, 2.5, 2.2]
        keep = len(line) if side < 0 else 6
        put(m, line[:keep], radii[:keep] if side < 0 else [3.6, 5.2, 3.9, 3.1, 3.2, 1.5], "skin", arm, count=24 if side < 0 else 16, sides=10, sub=1, dead=(66, 50), **flesh)
        put(m, [f(1.4, 18.6, 104), f(2.2, 22, 95), f(0.0, 24.4, 86)], [1.4, 2.3, 0.9], "skin", f"arm_{s}", count=8, sides=7, **flesh)
        put(m, [f(-3.4, 20, 104), f(-4.6, 22.6, 95), f(-5.0, 24.6, 85)], [1.2, 2.0, 0.9], "skin", f"arm_{s}", count=8, sides=7, **flesh)
        m.add(ball(2.5, 2.3, 2.6, 9, 7), "skin", f(-4.4, 25.4, 80), bone=f"fore_{s}", sub=1, **flesh)
        if side > 0:
            long_bone(m, (-2, 24.6, 78), (11, 27.8, 57), 1.5, "fore_l", (0, 0.4, 1.2))
            long_bone(m, (-2.6, 26.8, 78), (11.4, 30.4, 57.6), 1.2, "fore_l", (0, 0.8, -1.2))
            for k in range(6):
                a = math.tau * k / 6
                put(m, [(-0.5 + 2.6 * math.cos(a), 26 + 2.6 * math.sin(a), 78), (1.5 + 3 * math.cos(a), 26.6 + 3 * math.sin(a), 72 - 2 * (k % 2)), (3 + 2.4 * math.cos(a), 27 + 2.4 * math.sin(a), 66 - 5 * (k % 2))], [1.4, 1.2, 0.2], "flesh", "fore_l", count=6, sides=6, flat=0.6)
            hand(m, 1, f(12, 29, 55), f(0.5, 0.1, -1), paint="bone", size=1.25, fuse=None, claws=None, seed=2, curl=0.5, sub=0)
        else:
            put(m, [f(-1.0, 26.6, 80), f(2.4, 28.4, 72), f(8, 29.4, 62)], [1.0, 1.9, 0.7], "skin", "fore_r", count=8, sides=7, **flesh)
            hand(m, -1, f(12, 29, 55), f(0.42, 0.04, -1), size=1.3, seed=7, curl=0.9, dead=(66, 50), **flesh)
    for i in range(5):
        r, x = 10.5 + i * 0.7, 8.6 + i * 2.2
        ring = [(x + 1.2 * math.sin(a * 2 + i), -30.5 + r * 0.72 * math.cos(a), 46 + r * 1.15 * math.sin(a)) for a in (math.tau * k / 12 for k in range(13))]
        put(m, ring, [1.3] * 3, "rope", "palm_r", count=24, sides=7, thick=1.3)
    hang = along(["loop1", "loop2"], [44, 34])
    put(m, [(13, -30, 56), (16.5, -30, 53), (17, -30, 44), (17, -30, 38)], [1.5] * 3, "rope", hang, count=10, sides=7, thick=1.5)
    noose(m, (17, -30, 38), 13, 2.1, hang, turn=62, coils=4)

    # Breeches torn off at the knee, and feet that the blood sank into
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        put(m, [f(0, 7.8, 69), f(1.4, 9, 58), f(3, 9.7, 47), f(4.8, 10, 38.5), f(1.6, 10, 29), f(-1, 10.4, 18), f(-1, 10.5, 9)], [7.0, 6.0, 4.5, 4.2, 3.7, 3.1, 2.8], "skin", along([f"leg_{s}", f"shin_{s}"], [45, 32]), count=22, sides=10, sub=1, dead=(40, 12), **flesh)
        m.add(ball(2.5, 3.1, 3.3, 10, 8), "skin", f(7.6, 10, 38), bone=f"shin_{s}", sub=1, **flesh)
        put(m, [f(-0.4, 9.4, 35), f(-3.4, 10.4, 28), f(-3.6, 10.6, 18), f(-4.2, 10.5, 8)], [1.2, 2.7, 1.3, 0.9], "skin", f"shin_{s}", count=10, sides=8, dead=(40, 12), **flesh)
        put(m, [f(5.8, 10, 34), f(2.6, 10, 22), f(1.4, 10.4, 11)], [0.7, 0.9, 0.7], "skin", f"shin_{s}", count=8, sides=6, dead=(40, 12), **flesh)
        put(m, [f(-4.6, 10.5, 4), f(0, 10.5, 5.2), f(7, 11.2, 3.6), f(12.6, 11.9, 2.3)], [2.8, 3.4, 3.1, 2.2], "skin", f"foot_{s}", count=9, sub=1, dead=(40, 12), **flesh)
        for i in range(5):
            y = 8.5 + i * 1.8
            put(m, [f(10.6, y, 2.5), f(14.4, y * 1.03, 2.1), f(16.8 - abs(i - 1) * 0.9, y * 1.05, 1.2)], [1.3, 1.1, 0.6], "skin", f"foot_{s}", count=5, sides=6, sub=1, dead=(40, 12), **flesh)
        low = 34 if side > 0 else 43
        shape, path = tube([f(0, 7.6, 70), f(1.0, 9, 60), f(2.8, 9.8, 49), f(4.0, 10, low)], [7.8, 7.8, 6.8, 7.4], crumple([(0.3, 0.15, 0.7), (0.9, 0.1, 0.5)], 7 + side, 0.4, 3.2), rows=18, columns=20, thick=1.0)
        ragged = [(x, y, z + (5 * max(0.0, math.sin(math.atan2(y - 10 * side, x - 4) * 3 + side)) + 2.5 * max(0.0, math.sin(math.atan2(y - 10 * side, x - 4) * 7)) if z < low + 4 else 0)) for x, y, z in shape[0]]
        m.add((ragged, shape[1]), "wool", bone=along([f"leg_{s}", f"shin_{s}"], [46, 33]), path=path, sub=1, colors="SOOTS", tint=(1.35, 1.15, 1.20), share=0.7)
    # The shirt that he was given for the day has come down around his hips
    m.add(drape([(0, 10.4, 14.2, 73), (0.2, 12.2, 15.8, 64), (0.4, 13.8, 17.4, 52), (0, 15.0, 18.6, 35)], 6, 10, 1.9, 44, 14, math.radians(34), math.radians(326), tear=12, thick=1.0, lining=0.7, early=0.3), "wool", bone=around_legs(68, 40, 0.8), sub=1, share=0.9, fade=(52, 32), **sack)
    for k in range(2):
        put(m, [on_body(trunk, a, 71.5 + 1.8 * k + math.sin(math.radians(a * 2)), 3.0) for a in range(0, 361, 24)], [1.2] * 3, "rope", "hips", count=34, sides=7, thick=1.2)
    m.blood((12, 3, 73), 13, 1.0)
    m.blood((20, 17, 128), 8, 1.0)
    m.blood((6, 26, 72), 10, 0.95)
    m.blood((14, 2, 52), 11, 0.8)
    m.blood((14, 4, 110), 7, 0.6)
    m.blood((17, -30, 20), 9, 0.7)
    near_to(m, 0.52, 120)


# Crows

CROWS = 9


def perch(i):
    """Where a crow of the flock flies at rest: place, heading in degrees."""
    a = math.tau * (i * 0.382) + 0.4
    r = (34, 84, 112)[i % 3]
    return np.array([r * math.cos(a), r * 0.95 * math.sin(a), 92 + 46 * math.sin(i * 2.4) + 8 * (i % 2)]), math.degrees(a) + 100


def wing_plate(place, rng):
    """The closed part of a wing, from the shoulder to the hand, with the ends of its feathers along the back."""
    rows = []
    for k, (y, front, back) in enumerate(((1, 4, -7), (6, 6.2, -12), (9, 7, -9.5), (13, 7.4, -14), (16, 7.4, -10.5), (20, 7.4, -14.5), (23, 7.2, -10), (27, 6.8, -12), (31, 5.6, -4))):
        back += rng.uniform(-1, 1)
        rows.append([place((front, y, 3.4)), place(((front + back) / 2, y, 4.6)), place((back, y, 2.0)), place(((front + back) / 2, y, 2.9))])
    verts = [q for row in rows for q in row]
    faces = [(k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j) for k in range(len(rows) - 1) for j in range(4)]
    last = len(rows) * 4 - 4
    return verts, faces + [(3, 2, 1, 0), (last, last + 1, last + 2, last + 3)]


def crow(m, i, place):
    """One bird. Body, hackles, an open beak, a fan of a tail, feet, and wings of which one can count the feathers."""
    bird, k = f"crow_{i}", place.size
    chance = random.Random(i + 70)
    line = lambda points, radii, paint, bone, **options: put(m, [place(p) for p in points], [r * k for r in radii], paint, bone, **options)
    line([(-14, 0, 0.8), (-7, 0, 0.2), (0, 0, -0.4), (7, 0, 1.2), (12, 0, 4.0), (15.5, 0, 5.2)], [1.4, 4.4, 6.0, 5.4, 3.8, 3.2], "feather", bird, count=13, sides=10, sub=1, share=1.6)
    m.add(moved(place, ([(a + 16.2, b, c + 5.8) for a, b, c in ball(3.9, 3.2, 3.4, 10, 8)[0]], ball(3.9, 3.2, 3.4, 10, 8)[1])), "feather", bone=bird, sub=1, share=1.5)
    for j in range(5):
        a = math.radians(-120 + 60 * j - 60)
        line([(11, 3.2 * math.cos(a), 4 + 3.2 * math.sin(a)), (7.4, 5.0 * math.cos(a), 2.4 + 5.0 * math.sin(a)), (3.6, 6.9 * math.cos(a), 1.2 + 6.9 * math.sin(a))], [1.7, 2.3, 0.3], "feather", bird, count=4, sides=5, flat=0.4, sub=0, share=0.7)
    # It is always saying something
    line([(18.6, 0, 6.8), (23.5, 0, 6.6), (28.5, 0, 4.2)], [1.9, 1.5, 0.1], "horn", bird, count=5, sides=6, sub=0, colors="SOOTS", tint=(1.5, 1.5, 1.6), share=1.5)
    line([(18.0, 0, 4.4), (22.4, 0, 2.4), (26.0, 0, 1.0)], [1.4, 1.1, 0.1], "horn", bird, count=4, sides=6, sub=0, colors="SOOTS", tint=(1.5, 1.5, 1.6), share=1.2)
    for side in (1, -1):
        m.add(ball(1.15 * k, 1.0 * k, 1.15 * k, 7, 5), "eye", place((17.8, 2.7 * side, 7.0)), bone=bird, sub=0, share=0.5, color=(1.0, 0.14, 0.05), glow=0.95)
        line([(-4, 2.2 * side, -4), (-9, 2.4 * side, -6.4), (-14, 2.2 * side, -5.6)], [1.1, 0.7, 0.9], "horn", bird, count=4, sides=5, sub=0, colors="SOOTS", tint=(1.3, 1.3, 1.3))
    for t in (-2, -1, 0, 1, 2):
        line([(-11, t * 0.8, 0.8), (-20, t * 3.4, 0.4), (-31 + abs(t) * 2.2, t * 6.0, -0.8 - 0.3 * abs(t))], [1.8, 3.0, 1.2], "feather", bird, count=4, sides=4, flat=0.22, sub=0, share=0.75)
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda x, y, z: (x, y * side, z)
        wing, gone = f"wing_{i}{s}", 2 if i % 4 == 3 and side > 0 else None
        m.add(wing_plate(lambda q: place(f(*q)), chance), "feather", bone=wing, sub=0, share=1.4, path=[place(f(7, 12, 3)), place(f(-12, 16, 2))])
        line([f(3, 1.5, 2.4), f(7.6, 11, 4.6), f(8.4, 22, 4.9), f(7.4, 31, 4.2)], [2.7, 2.3, 1.8, 0.9], "feather", wing, count=6, sides=6, flat=0.7, sub=0, share=0.9)
        for n, y in enumerate((5, 11, 17, 23)):
            line([f(2, y, 3.2), f(-8, y + 1.0, 2.6), f(-16.5 + 1.2 * n + chance.uniform(-1, 1), y + 2.2, 1.6)], [2.0, 2.9, 0.6], "feather", wing, count=4, sides=4, flat=0.16, sub=0, share=0.6)
        for n, (bx, by) in enumerate(((-15, 29), (-13, 37), (-8.5, 44), (-2.5, 49), (4.5, 51))):
            if n != gone:
                line([f(4, 25 + n, 3.6), f((4 + bx) / 2 + 0.8, (26 + by) / 2, 3.8), f(bx, by, 2.4)], [1.8, 2.5, 0.6], "feather", wing, count=4, sides=4, flat=0.18, sub=0, share=0.8)
    m.blood(place((20, 0, 4)), 7 * k, 1.0)
    return line


def crow_swarm(m):
    """One enemy of nine birds. Between them they have nearly all of somebody, and they are looking for the rest."""
    from monstrous import near_to

    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 92), "root")
    m.bone("body", (0, 0, 94), "hips")
    m.bone("head", (0, 0, 96), "body")
    spots, places = [perch(i) for i in range(CROWS)], []
    for i, (at, yaw) in enumerate(spots):
        a = math.radians(yaw)
        place = frame_at(at, (math.cos(a), math.sin(a), 0.0), (0, 0, 1), 1.5 * (1.16 if i == 0 else 0.92 + 0.05 * (i % 4)))
        places.append(place)
        m.bone(f"crow_{i}", tuple(at), "hips")
        for side, s in ((1, "l"), (-1, "r")):
            m.bone(f"wing_{i}{s}", place((1, 3.2 * side, 2.2)), f"crow_{i}")
    m.extra, m.headings = gallows_acting.flock, [yaw for _, yaw in spots]
    dead = dict(colors="LIVID", tint=(1.25, 1.12, 1.06))
    for i, place in enumerate(places):
        line, bird, k = crow(m, i, place), f"crow_{i}", place.size
        gut = lambda points, radii, paint="gore", **more: line(points, radii, paint, bird, **{**dict(count=7, sides=6, sub=0, share=1.1), **more})
        if i in (0, 5):
            # An arm, by the wrist
            far = -36 if i == 0 else -27
            gut([(-8, 0, -6), (-9, 0, -12), (-11, 1, far * 0.7), (-14, 2, far)], [2.1, 2.3, 3.0, 2.6], "skin", count=8, sides=8, fuse=f"arm{i}", **dead)
            hand(m, 1, place((-8, 0, -8)), tuple(place.axes @ np.array((0.55, 0.0, 0.75))), size=0.72 * k, bone=bird, fuse=f"arm{i}", front=tuple(place.axes @ np.array((0.3, 1.0, 0.0))), claws=None, seed=i, curl=0.5, **dead)
            gut([(-14, 2, far + 1), (-14.6, 2, far - 4), (-14, 2.4, far - 9)], [1.3, 1.1, 0.2], "bone")
            gut([(-13, 1, far + 2), (-12, 0.6, far - 6), (-13, 0, far - 14)], [1.9, 1.3, 0.3])
        elif i in (1, 7):
            # As much of the gut as it can lift
            gut([(25, 0, 3.4), (26, 2, -4), (19, 4, -13), (8, 2, -17), (-4, -3, -16), (-16, -2, -22), (-25, 1, -33)], [1.1, 1.6, 1.7, 1.8, 1.7, 1.5, 0.7], "flesh", count=18, sides=7)
        elif i in (2, 6):
            m.add(ball(2.6 * k, 2.6 * k, 2.6 * k, 10, 7), "white", place((28, 0, 2.6)), bone=bird, sub=1, share=0.8)
            m.add(moved(frame_at(place((29.9, 0.6, 2.6)), tuple(place.axes[:, 0]), (0, 0, 1), k), ball(0.9, 1.4, 1.4, 8, 5)), "void", bone=bird, sub=0, share=0.6)
            gut([(26, 0, 2), (23, 1, -4), (24, 1.6, -12)], [0.8, 0.7, 0.3])
        elif i == 3:
            # His scalp
            gut([(27, 0, 3), (26, 0, -2), (25, 0, -6)], [1.6, 3.6, 1.8], "flesh", flat=0.5)
            strands(m, [(place((26 + 1.5 * math.cos(a), 2.6 * math.sin(a), -4)), (0.2 * math.cos(a), 0.5 * math.sin(a), -0.4)) for a in (math.tau * j / 5 for j in range(5))], 3, bird, 32, paint="locks", width=2.6)
        elif i == 4:
            jaw = [(24, 5, -1), (29, 4.4, -2.6), (32, 0, -3.4), (29, -4.4, -2.6), (24, -5, -1)]
            gut(jaw, [1.3, 1.6, 1.8, 1.6, 1.3], "bone", count=12, sides=7)
            gut([(31, 0, -4), (30, 0.6, -10), (31, 0, -15)], [1.5, 1.0, 0.3])
        else:
            gut([(25, 0, 3.6), (26, 1, -3), (23.6, 1.4, -9), (24.6, 0.6, -18 - i)], [1.0, 1.7, 1.4, 0.4], "flesh")
    near_to(m, 0.62, 72)


# The one who hanged them

def key(m, at, size, bone, turn=0.0, colors="BRASSES"):
    """Hangs from `at` with its teeth down."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    place = lambda y, z: (at[0] + y * s * size, at[1] + y * c * size, at[2] + z * size)
    look = dict(colors=colors, rust=0.35, sub=0)
    put(m, [place(0.17 * math.cos(a), -0.18 + 0.17 * math.sin(a)) for a in (math.tau * i / 8 for i in range(9))], [0.05 * size] * 3, "metal", bone, count=12, sides=6, **look)
    put(m, [place(0, -0.32), place(0, -0.66), place(0, -1.0)], [0.055 * size, 0.05 * size, 0.055 * size], "metal", bone, count=4, sides=7, **look)
    for z, wide in ((-0.95, 0.24), (-0.80, 0.16)):
        put(m, [place(0, z), place(wide, z)], [0.05 * size, 0.05 * size], "metal", bone, count=3, sides=5, **look)


def strung_up(m, number, beam, rope, size, seed, hooded):
    """One of the thousands, on a beam above him. The bones sac_<n> and what follows them let go of the whole body."""
    rng, own = random.Random(seed), f"hanged{number}"
    top, body = f"sac_{number}", f"corpse_{number}"
    x, y, high = beam
    neck = high - rope
    m.bone(top, beam, "body")
    m.bone(body, (x, y, neck), top)
    m.chain([top, body], (x, y, neck - 88 * size), 0.16, 0.9, behind=-26)
    p = lambda a, b, c: (x + a * size, y + b * size, neck + c * size)
    weigh = along([top, body], [neck + rope * 0.45, neck + 2])
    lean = rng.choice((-1, 1))
    look = dict(fuse=own, colors="LIVID" if seed % 2 else "DROWNED")
    line = lambda points, radii, paint="skin", **options: put(m, [p(*q) for q in points], [r * size for r in radii], paint, body, **options)
    put(m, [(x, y, high + 8), (x, y, high - rope * 0.5), p(-3, 0, 4)], [2.6, 2.4, 2.4], "rope", weigh, count=10, sides=7, thick=2.4)
    put(m, [(x + 9 * math.cos(a), y + 15 * math.sin(a), high + 2 + 15 * math.cos(a)) for a in (math.tau * k / 8 for k in range(9))], [2.5] * 3, "rope", top, count=14, sides=6, thick=2.4)
    m.add(loft([(*p(0, 0, -64)[:3], 9 * size, 10 * size), (*p(0, 0, -54)[:3], 12 * size, 14 * size), (*p(0.5, 0, -38)[:3], 9.6 * size, 12 * size), (*p(0, 0, -20)[:3], 11.5 * size, 16 * size), (*p(-1, 0, -8)[:3], 9 * size, 16 * size), (*p(0, 0, -2)[:3], 4.6 * size, 6 * size), (*p(1, lean * 2, 7)[:3], 4 * size, 4 * size), (*p(1, lean * 2, 8)[:3], 0, 0)], 12), "skin", bone=body, sub=2, **look)
    for side in (1, -1):
        line([(-1, 14 * side, -8), (-1, 18 * side, -20), (1, 17.5 * side, -38), (4, 16.5 * side, -56), (5, 15.5 * side, -66)], [5.4, 4.4, 3.5, 2.7, 3.4], count=14, sub=1, dead=(neck - 30, neck - 70), **look)
        line([(0, 6 * side, -58), (3, 7 * side, -78), (0, 7 * side, -98), (0, 6.6 * side, -112), (6, 7 * side, -121), (10, 7.4 * side, -127)], [7.6, 6.0, 5.0, 3.4, 3.2, 2.0], count=18, sub=1, dead=(neck - 70, neck - 110), **look)
    head = frame_at(p(6, lean * 7, 13), (1, lean * 0.15, -0.42), (0.35, lean * 0.62, 0.8), size * 1.02)
    if hooded:
        m.add(moved(head, loft([(0, 0, -13, 7, 7), (1, 0, -8, 10.6, 9.6), (0, 0, 0, 11.6, 10.4), (-1, 0, 7, 10, 9.4), (-1.5, 0, 12, 5, 5), (-1.5, 0, 13, 0, 0)], 14)), "cloth", bone=body, sub=2, colors="LINEN", tint=(1.3, 1.16, 1.0), detail=1.4)
        m.blood(head((11, 0, -4)), 11 * size, 1.0)
    else:
        face(m, head, body, gape=0.9, seed=seed, **look)
        strands(m, [(head((6 * math.cos(a) - 2, 7 * math.sin(a), 7.4)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(60, 301, 30))], seed, body, 22 * size, width=2.3 * size)
    put(m, [(p(0, 0, 0)[0] + 5.4 * size * math.cos(a), y + lean * 1.4 * size + 5.4 * size * math.sin(a), neck + (1.6 + 1.2 * math.cos(a)) * size) for a in (math.tau * k / 10 for k in range(11))], [1.9 * size] * 3, "rope", body, count=18, sides=7, thick=1.9 * size)
    cloth = dict(colors=("CRIMSONS", "LINEN", "LEATHERS")[seed % 3], sub=2, detail=1.1, share=0.7)
    m.add(([(a + x, b + y, c + neck) for a, b, c in skirt([tuple(v * size for v in row) for row in ((0.4, 12.6, 17, -12), (0.4, 12, 14.4, -30), (0.4, 13, 15, -48), (1, 14.5, 16.5, -74 - 8 * (seed % 2)))], seed, 14 * size, 20, 0.07, thick=1.5)[0]], skirt([(0.4, 12.6, 17, -12), (0.4, 12, 14.4, -30), (0.4, 13, 15, -48), (1, 14.5, 16.5, -74)], seed, 14, 20, 0.07, thick=1.5)[1]), "cloth", bone=body, **cloth)
    if seed % 2 == 0:
        for k, (dy, long) in enumerate(((-3, 24), (2, 38), (5, 18))):
            line([(10, dy, -44), (15, dy * 1.2, -50), (14, dy * 1.4, -46 - long)], [2, 2.6, 0.9], "gore", count=9, sides=7)
    m.blood(p(12, 0, -42), 24 * size, 0.95)
    m.blood(p(6, 0, -116), 16 * size, 0.9)


BEAM_X, BEAM_Z = -72, 524
