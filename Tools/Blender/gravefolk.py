"""The first enemies of the Red Courtyard, rebuilt to the standard of sculpted.py: the Grave Archer, the Carrion Hound, the
Veteran and the Captain of the Oathbroken, and Malgrave.

Bones keep the names and the order of courtiers.py, so that the clips, the gore and the code go on working. Everybody is built in
the size of a man and brought to the height in the game by grown.scaled().
"""

import math
import random

import numpy as np

import courtiers
from brood import both, face, frame_at, hand, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, around_legs, edge_blade, limb, loft, sheet, skirt
from gallows_folk import links
from grown import arc, hanging, scaled, two_chains
from heroes import elbow, lames, little_skull, mirrored, ring_on, shell, sides, wraps, yoke
from oathbound import finger_bones, long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cone

AMBER = (1.0, 0.60, 0.10)


# The Grave Archer

def grave_archer(m):
    """Buried with his bow, in the sheet they wrapped him in. He has used up the arrows, and now he shoots what is left of the others."""
    human_bones(m, hip=(0, 8, 66), knee=(4, 9.5, 37), ankle=(-1, 10, 7), shoulder=(0, 17, 108), elbow=(-3, 26, 82), hand=(14, 28, 62), neck=113, weapon=False)
    m.bone("string", (2, 28, 62), "palm_l")
    m.bone("arrow", (-17, -9, 112), "body")
    shroud = [(-9, 113, 13), (-14, 105, 18), (-18, 90, 21), (-22, 70, 23), (-26, 48, 24), (-30, 26, 25)]
    behind = two_chains(m, shroud, 8, 0.12)
    for name, at, parent in (("hood1", (-14, 0, 138), "head"), ("hood2", (-25, 1, 133), "hood1")):
        m.bone(name, at, parent)
    m.chain(["hood1", "hood2"], (-33, 2, 118), 0.3, 0.8)
    dried = dict(fuse="skin", colors="SALLOW")
    sheet_ = dict(colors="BANDAGES", tint=(1.0, 1.02, 0.96), sub=2, detail=0.8)
    strap = dict(colors="STRAPS")

    # A trunk that has dried out, open in front
    trunk = [(0, 0, 58, 6.5, 8.6), (0, 0, 64, 8.6, 11.8), (0, 0, 71, 7.0, 10.0), (-0.5, 0, 79, 6.0, 9.2), (0.3, 0, 88, 9.2, 13.0), (0.2, 0, 97, 10.8, 15.4), (-0.6, 0, 105, 9.4, 16), (-0.6, 0, 110, 6.6, 9.6), (0, 0, 114, 4, 4.6), (0, 0, 115, 0, 0)]
    spine = along(["hips", "body"], [66, 80])
    m.add(loft(trunk, 16), "skin", bone=spine, sub=2, path=[(0, 0, 58), (0, 0, 115)], **dried)
    for i in range(10):
        x, _, rx, _ = outline_at(trunk, 66 + i * 4.8)
        m.add(ball(2.2, 1.9, 2.0, 8, 6), "skin", (x - rx - 0.6, 0, 66 + i * 4.8), bone=spine, sub=1, **dried)
    m.press((11, 0, 93), (9, 12, 15), 9, (-1, 0, 0), "skin")
    m.add(ball(6.5, 9, 12, 12, 9), "gore", (3.6, 0, 92), bone="body", sub=1, tint=(0.5, 0.42, 0.46))
    for i in range(6):
        z = 105 - i * 4.4
        for side in (1, -1):
            broken = (i, side) in ((3, 1), (4, 1), (1, -1))
            angles = (100, 76, 52, 30, 12)[:3 if broken else 5]
            put(m, [on_body(trunk, side * a, z - (100 - a) * (0.03 + 0.012 * i), 1.0) for a in angles], [1.1, 1.5, 1.45, 1.35, 1.1 if not broken else 0.4], "bone", "body", count=11, sides=7, sub=0)
    put(m, [(10.6, 0, 104), (11.8, 0, 96), (11.4, 0, 88)], [1.7, 1.9, 0.9], "bone", "body", count=7, sides=7, flat=0.8, sub=0)
    for y, long in ((-3.5, 16), (1.5, 25), (4.5, 12)):
        put(m, [(6, y, 82), (11.5, y * 1.1, 78), (10.5, y * 1.2, 80 - long)], [1.4, 1.8, 0.7], "gore", "hips", count=10, sides=7)
    both(m, [(6, 2.5, 110), (5.4, 9, 112), (0.5, 17, 111)], [1.2, 1.6, 1.8], "skin", "body", sides=6, **dried)

    # Legs: one still wrapped, one bare to the bone below the knee
    for side, s in sides():
        f, leg = mirrored(side), along([f"leg_{s}", f"shin_{s}"], [44, 31])
        line, radii = [f(0, 7.2, 68), f(1.4, 8.4, 58), f(3, 9.2, 47), f(4.6, 9.5, 38.5), f(1.6, 9.6, 29), f(-1, 10, 18), f(-1, 10, 8)], [6.4, 5.6, 4.4, 4.2, 4.0, 3.1, 2.8]
        keep = 7 if side > 0 else 5
        put(m, line[:keep], radii[:keep - 1] + [2.8 if side > 0 else 1.4], "skin", leg, count=18, sub=1, **dried)
        if side > 0:
            wraps(m, f(4, 9.5, 36), f(-1, 10, 10), 4.9, 3.8, 6.5, f"shin_{s}", 1.25, colors="BANDAGES", tint=(0.8, 0.86, 0.84))
            wraps(m, f(1, 8.2, 62), f(3.4, 9.2, 46), 6.8, 5.4, 2.6, f"leg_{s}", 1.3, colors="BANDAGES", tint=(0.8, 0.86, 0.84))
        else:
            long_bone(m, f(3.4, 9.2, 35), f(-1, 9.6, 8), 1.7, f"shin_{s}", (1.2, 0, 0))
            long_bone(m, f(1.4, 11.6, 34), f(-1.4, 11.8, 8), 1.0, f"shin_{s}", (-0.6, 0.6 * side, 0))
        m.add(ball(2.8, 3.2, 3.4, 10, 8), "bone", f(7.4, 9.5, 38), bone=f"shin_{s}", sub=1)
        m.add(ball(3.4, 2.8, 3.0, 10, 7), "bone", f(-4, 10, 3.8), bone=f"foot_{s}", sub=1)
        for i in range(5):
            y = 7.4 + i * 1.5
            put(m, [f(-1, 9 + i * 0.5, 5.6), f(5, y, 4.4), f(9.5, y * 1.02, 2.6), f(14.4 - abs(i - 1) * 0.8, y * 1.05, 1.2)], [1.2, 1.0, 1.15, 0.5], "bone", f"foot_{s}", count=9, sides=6, sub=0)

    # The sheet, torn into a skirt, and a belt with what he has collected
    m.add(skirt([(0, 10.2, 13.2, 70), (0.4, 12, 14.6, 60), (1, 14.2, 16.6, 47), (1.6, 16, 18.4, 32)], 5, 17, 30, 0.07, thick=1.0), "robe", bone=around_legs(64, 36, 0.85), share=0.9, **{**sheet_, "tint": (0.86, 0.90, 0.88), "fade": (62, 34)})
    rim(m, [on_body(trunk, a, 69 - 1.6 * math.sin(math.radians(a)), 3.8) for a in range(0, 360, 24)], 1.5, "hips", "leather", closed=True, colors="STRAPS")
    for i, a in enumerate((62, 84, 106)):
        x, y, z = on_body(trunk, a, 67, 5.2)
        long_bone(m, (x, y, z), (x + 0.6 - i * 0.6, y + 1.4, z - 13 - 2 * (i % 2)), 1.0, "leg_l")
    skull = frame_at((7.5, -13.5, 61), (0.7, -0.7, -0.15), (0, 0, 1), 0.42)
    face(m, skull, "hips", fuse="trophy", gape=0.3, seed=3, colors="BONES", teeth=False)

    # Mantle and train of the same linen, soaked where it drags
    m.add(skirt([(-1, 8.4, 9.4, 117), (-1, 13, 18.4, 112), (-1.4, 15.6, 23, 103), (-1.8, 16.6, 25, 92)], 14, 13, 30, 0.07, math.radians(38), math.radians(322), 1.2), "robe", bone=yoke(12, 27, 0.55), **sheet_)
    m.add(hanging(shroud, 18, 23, columns=22, folds=2.6), "robe", bone=behind, share=0.9, **{**sheet_, "fade": (92, 34)})
    put(m, [(10.5, -3, 113), (11, 4, 112), (5.5, 10, 114), (-5, 10.5, 117), (-10, 0, 118), (-5, -10.5, 117), (6, -10, 114.5), (10.5, -3, 113)], [2.3, 2.7, 2.6, 2.5, 2.6, 2.5, 2.5, 2.3], "robe", "body", count=26, sides=9, **{**sheet_, "sub": 1})

    # Arms. What holds a bow for three hundred years is sinew.
    for side, s in sides():
        f = mirrored(side)
        put(m, [f(-1, 11, 107), f(0, 17, 108), f(-1.4, 21.4, 97), f(-3, 26, 83)], [3.6, 5.0, 3.6, 2.8], "skin", f"arm_{s}", count=14, sub=1, **dried)
        long_bone(m, f(-2.6, 25.4, 81), f(13, 27, 63.5), 1.5, f"fore_{s}", (0, 0, 1.2))
        long_bone(m, f(-2.6, 27.4, 81), f(13, 29.2, 64), 1.2, f"fore_{s}", (0, 0, -1.4))
        put(m, [f(-1, 27, 79), f(3, 27.6, 74.5), f(8, 28, 69)], [1.5, 2.5, 0.8], "flesh", f"fore_{s}", count=8, sides=7)
        m.add(ball(3.0, 2.8, 3.0, 10, 7), "bone", f(-4, 26.4, 82), bone=f"fore_{s}", sub=1)
    a, b = (-3, 26, 82), (14, 28, 62)
    put(m, [tuple(np.array(a) * (1 - t) + np.array(b) * t) for t in (0.34, 0.6, 0.88)], [4.9, 4.7, 3.7], "leather", "fore_l", count=7, sides=12, colors="LEATHERS", sub=1)
    for t in (0.38, 0.56, 0.74, 0.87):
        rim(m, ring_on(a, b, t, 5.3 - 1.4 * max(0, t - 0.4), 12), 0.75, "fore_l", "leather", closed=True, **strap)
    wraps(m, (0, -18, 105), (-2.6, -25, 86), 5.0, 3.9, 4.5, "arm_r", 1.25, colors="BANDAGES", tint=(0.8, 0.86, 0.84))
    finger_bones(m, (13.4, 29, 62.4), (0.9, 0.2, -0.1), "palm_l", 1, 1.0)
    hand(m, -1, (12.5, -28, 63.5), (0.72, 0.08, -0.70), paint="bone", size=1.12, fuse=None, claws=None, seed=4, curl=0.75, sub=0)

    # The bow: two ribs of something that was larger than a man, tied with sinew
    x, y, z = 14, 28, 62
    for way in (1, -1):
        put(m, [(x + u, y, z + v * way) for u, v in ((2.2, 0), (3, 7), (9, 22), (9.6, 40), (0.5, 57), (-13, 66), (-17, 65))], [2.3, 2.9, 3.0, 2.7, 2.2, 1.8, 0.5], "bone", "palm_l", count=24, sides=9, flat=0.75, colors="BONES", share=1.5)
        for v in (11, 27, 30, 46):
            u = float(np.interp(v, (0, 7, 22, 40, 57, 66), (2.2, 3, 9, 9.6, 0.5, -13)))
            rim(m, [(x + u + 3.2 * math.cos(c), y + 2.7 * math.sin(c), z + way * (v + 0.8 * math.sin(2 * c))) for c in arc(10)[:-1]], 0.85, "palm_l", "rope", closed=True, thick=0.8, colors="ROPES")
        # Thorns of bone on the back of it
        for v, long in ((17, 7), (35, 8)):
            put(m, [(x + 9, y, z + way * v), (x + 13, y, z + way * (v + 2)), (x + 10 + long, y, z + way * (v + 6))], [2.0, 1.4, 0.1], "bone", "palm_l", count=5, sides=6, sub=0)
    put(m, [(x + 2.2, y, z - 8), (x + 2.2, y, z), (x + 2.2, y, z + 8)], [3.4, 3.2, 3.4], "leather", "palm_l", count=7, sides=10, sub=1, **strap)
    tips = [(x - 13, y, z + 65), (x - 12.4, y, z + 30), (x - 12, y, z), (x - 12.4, y, z - 30), (x - 13, y, z - 65)]
    nock = lambda p: (("string", 1.0),) if abs(p[2] - z) < 10 else (("palm_l", 1.0),)
    m.add(limb([tips[0], (x - 12, y, z), tips[-1]], [0.85] * 3, 6), "flesh", bone=nock, sub=0, tint=(1.1, 0.9, 0.85))

    # The arrow: a splintered shin with an iron head, and feathers that were white
    ax, ay, az = -17, -9, 112
    put(m, [(ax, ay, az), (ax + 14, ay, az), (ax + 30, ay, az), (ax + 42, ay, az)], [1.7, 1.05, 1.1, 1.7], "bone", "arrow", count=10, sides=8, sub=0, share=1.4)
    put(m, [(ax + 40, ay, az), (ax + 44, ay, az), (ax + 56, ay, az)], [1.3, 3.2, 0.1], "metal", "arrow", count=7, sides=6, flat=0.4, sub=0, rust=0.35, share=1.6)
    for turn in arc(4)[:-1]:
        c, d = math.cos(turn), math.sin(turn)
        put(m, [(ax + 1, ay + c, az + d), (ax + 5, ay + 3.6 * c, az + 3.6 * d), (ax + 13, ay + 2.0 * c, az + 2.0 * d), (ax + 16, ay + 0.8 * c, az + 0.8 * d)], [0.5, 2.2, 1.6, 0.2], "feather", "arrow", count=7, sides=5, flat=0.25, sub=0)
    m.blood((ax + 48, ay, az), 14, 1.0)

    # The quiver is somebody's chest: ribs, tied around a bag of hide, and the long bones that he has sharpened
    a, b = np.array((-19, 9, 74.0)), np.array((-17, -13, 112.0))
    way = (b - a) / np.linalg.norm(b - a)
    put(m, [tuple(a + (b - a) * t) for t in (0, 0.15, 0.5, 0.85, 1.0)], [3.6, 5.6, 6.2, 6.4, 6.8], "leather", "body", count=10, sides=14, sub=1, colors="LEATHERS", tint=(0.7, 0.62, 0.62))
    for t in (0.16, 0.34, 0.52, 0.70, 0.88):
        ring = ring_on(a, b, t, 7.6 + 0.9 * t, 14)
        put(m, [*ring[:-2]], [0.8, 1.5, 1.6, 1.5, 0.8], "bone", "body", count=22, sides=7, sub=0)
    put(m, [tuple(a + (b - a) * t + np.array((-7.4, -2, 0))) for t in (0.05, 0.35, 0.65, 0.98)], [1.7, 2.1, 2.1, 1.8], "bone", "body", count=12, sides=8, sub=0)
    chance = random.Random(6)
    for i in range(7):
        c = math.tau * i / 7
        start = b + np.array((3.2 * math.cos(c), 3.2 * math.sin(c), 0)) - way * 6
        long = chance.uniform(20, 29)
        out = way + np.array((math.cos(c) * 0.16 - 0.05, math.sin(c) * 0.16, 0))
        put(m, [tuple(start), tuple(start + out * long * 0.5), tuple(start + out * (long - 2)), tuple(start + out * long)], [1.2, 1.15, 2.1, 1.2], "bone", "body", count=9, sides=8, sub=0, share=1.2)
        if i % 2:
            for turn in arc(3, 30, 270):
                d = np.array((math.cos(turn), math.sin(turn), 0.0))
                put(m, [tuple(start + out * long * 0.52 + d), tuple(start + out * long * 0.66 + d * 3.4), tuple(start + out * long * 0.92 + d * 2.2)], [0.5, 2.3, 0.5], "robe", "body", count=5, sides=5, flat=0.25, sub=0, colors="CRIMSONS")
    put(m, [(-12, -15, 112), (0, -12, 114), (10.5, -4, 103), (11, 6, 90), (6, 13, 80), (-10, 12, 76)], [1.7] * 3, "leather", "body", count=24, sides=7, flat=0.5, **strap)

    # Skull under a hood that somebody has sewn for a taller man
    head = frame_at((3.4, 0, 126.5), (1, 0, -0.10), (0.10, 0, 1), 0.92)
    face(m, head, "head", fuse="skull", gape=0.75, eyes=AMBER, seed=11, colors="BONES", tint=(1.12, 1.1, 1.06))
    put(m, [(0, 0, 112), (1, 0, 117), (2, 0, 122)], [3.4, 2.6, 3.0], "bone", "head", count=6, sides=8)
    n, rows = 22, []
    for gap, rx, ry, x, z in ((62, 9.6, 10.6, -1.5, 113), (56, 11.6, 11.6, -0.6, 119), (50, 12.8, 11.8, 0.2, 126), (44, 13.4, 11.0, 0.6, 132), (32, 12.6, 9.0, 0, 137), (12, 9.4, 6.0, -2.6, 141), (0, 4.0, 2.6, -7, 143)):
        rows.append([(x + rx * math.cos(c), ry * math.sin(c), z + 1.6 * math.cos(c) * (z > 128)) for c in arc(n + 1, gap, 360 - gap)])
    m.add(sheet(rows, 1.5), "robe", bone="head", share=1.3, **{**sheet_, "detail": 0.3})
    m.add(ball(8.4, 6.2, 3.2, 14, 8), "robe", (-3.6, 0, 140.6), (0, -6, 0), bone="head", **{**sheet_, "sub": 1})
    edge = [row[0] for row in rows[:6]] + [row[-1] for row in rows[5::-1]]
    put(m, edge, [1.5, 1.8, 1.9, 1.9, 1.8, 1.6, 1.6, 1.8, 1.9, 1.9, 1.8, 1.5], "robe", "head", count=28, sides=8, **{**sheet_, "sub": 1, "tint": (1.0, 1.06, 1.04)})
    put(m, [(-4, 0, 138), (-12, 0, 140), (-20, 0.4, 136.5), (-27, 1, 129), (-33, 2, 118)], [7.6, 6.6, 4.2, 2.6, 0.4], "robe", along(["head", "hood1", "hood2"], [-8, -17, -28], 0), count=16, sides=12, **{**sheet_, "sub": 1})
    for t in (0.2, 0.4, 0.6, 0.8):
        # Stitches over the seam on top
        u = -t * 15
        put(m, [(u + 1, -3.4, 140.6), (u, 0, 144.4 - t), (u - 1, 3.4, 140.6)], [0.5, 0.75, 0.5], "rope", "head", count=5, sides=5, sub=0, thick=0.6)

    m.blood((12, 0, 88), 15, 0.9)
    m.blood((10, 0, 116), 9, 0.75)
    m.blood((14, 4, 36), 17, 0.8)
    m.blood((-28, 0, 30), 21, 0.85)
    m.blood((14, -28, 60), 11, 0.9)
    m.extra = courtiers.draw_bow
    m.mud = 22
    scaled(m, 0.80)


# The Carrion Hound

def beast_bones(m, hips, body, head, tail, legs, jaw, tails):
    """Names and order of every four-legged one in the game. legs: front left and hind left as (hip, knee, ankle)."""
    flip = lambda p: (p[0], -p[1], p[2])
    joints = {"fl": legs["fl"], "fr": [flip(p) for p in legs["fl"]], "bl": legs["bl"], "br": [flip(p) for p in legs["bl"]]}
    for name, at, parent in (("root", (0, 0, 0), None), ("hips", hips, "root"), ("body", body, "hips"), ("head", head, "body"), ("tail", tail, "body")):
        m.bone(name, at, parent) if parent else m.bone(name, at)
    for k, (hip, _, _) in joints.items():
        m.bone(f"leg_{k}", hip, "hips")
    for k, (_, knee, ankle) in joints.items():
        m.bone(f"shin_{k}", knee, f"leg_{k}")
        m.bone(f"foot_{k}", ankle, f"shin_{k}")
    m.bone("jaw", jaw, "head")
    m.bone("tail2", tails[0], "tail")
    m.bone("tail3", tails[1], "tail2")
    return joints


def ragged(points, out, long, seed, width=None):
    """A strip of something torn: hangs from a line of points, falls by `long` and ends in teeth. out moves it away on its way down."""
    chance, grid, rows = random.Random(seed), [], 5
    drops = [long * chance.uniform(0.45, 1.1) for _ in points]
    for i in range(rows):
        t = i / (rows - 1)
        grid.append([tuple(p[k] + out[k] * t + (chance.uniform(-0.8, 0.8) if i else 0) - (drops[j] * t if k == 2 else 0) for k in range(3)) for j, p in enumerate(points)])
    return sheet(grid, width or 1.3)


def carrion_hound(m):
    """They skinned it and it got up again. What is left of the hide drags behind it, and it has been looking for a new one since."""
    joints = beast_bones(m, (0, 0, 44), (0, 0, 46), (31, 0, 62), (-36, 0, 50), {"fl": ((22, 11, 46), (15, 15, 26), (22, 15, 6)), "bl": ((-27, 11, 44), (-20, 15, 26), (-31, 15, 6))}, (40, 0, 58), ((-52, 0, 47), (-66, 0, 46)))
    m.chain(["tail2", "tail3"], (-82, 0, 50), 0.4, 0.6)
    links_ = [(37, 5, 49), (39, 7, 41), (39, 8, 33), (39, 8, 25)]
    for i in range(3):
        m.bone(f"chain{i + 1}", links_[i], f"chain{i}" if i else "body")
    m.chain(["chain1", "chain2", "chain3"], links_[3], 0.15, 0.8)
    raw = dict(fuse="meat")
    pelt = dict(colors="TRESSES", tint=(1.15, 1.0, 1.05), sub=1)

    # Deep chest, no belly
    rows = [(-44, 48, 0, 0), (-42, 48, 5, 5.5), (-33, 50, 9.5, 10.5), (-23, 53, 7.6, 8.5), (-12, 54, 7.4, 8.6), (0, 53, 11, 14), (13, 53, 13.4, 17.5), (26, 57, 12, 15), (34, 61, 7.5, 9), (36, 62, 0, 0)]
    shape = courtiers.loft_x(rows, 16)
    m.add(shape, "flesh", bone="body", sub=2, path=[(-44, 0, 50), (0, 0, 54), (36, 0, 60)], **raw)
    wide = lambda x: [float(np.interp(x, [r[0] for r in rows], [r[k] for r in rows])) for k in (1, 2, 3)]
    for side in (1, -1):
        m.press((2, 15 * side, 51), (17, 8, 12), 7, (0, -side, 0), "meat")
        m.add(ball(14, 4.5, 10, 12, 9), "gore", (2, 6.2 * side, 50), bone="body", sub=1, tint=(0.5, 0.42, 0.46))
        # Shoulder and haunch: bundles that one could take apart
        for p, q, r, size in (((18, 8, 70), (24, 15, 58), (19, 15.5, 40), 6.4), ((28, 7, 68), (29, 13.5, 56), (20, 14, 38), 5.2), ((10, 9, 68), (16, 15.5, 56), (16, 15.5, 38), 4.6)):
            f = mirrored(side)
            put(m, [f(*p), f(*q), f(*r)], [2.2, size, 2.4], "flesh", along([f"leg_f{'l' if side > 0 else 'r'}", "body"], [46, 62]), count=12, sides=9, sub=1, **raw)
        for p, q, r, size in (((-26, 6, 60), (-30, 13.5, 50), (-22, 15, 32), 7.6), ((-36, 6, 56), (-36, 13, 44), (-24, 15, 29), 6.0), ((-16, 6, 58), (-20, 13.5, 46), (-18, 15, 32), 4.6)):
            f = mirrored(side)
            put(m, [f(*p), f(*q), f(*r)], [2.4, size, 2.2], "flesh", along([f"leg_b{'l' if side > 0 else 'r'}", "body"], [44, 60]), count=12, sides=9, sub=1, **raw)
    for i in range(8):
        x = 27 - i * 5.2
        z, ry, rz = wide(x)
        for side in (1, -1):
            short = (i, side) in ((3, 1), (6, -1), (7, 1))
            angles = (8, 34, 62, 92, 122, 150)[:3 if short else 6]
            put(m, [(x - 4.5 * math.sin(math.radians(a)) + (5 if a > 130 else 0), side * (ry + 1.7) * math.sin(math.radians(a)), z + (rz + 1.4) * math.cos(math.radians(a))) for a in angles], [1.5, 2.0, 1.9, 1.8, 1.7, 0.9], "bone", "body", count=15, sides=7, sub=0, share=1.1)
    for i in range(14):
        x = 32 - i * 5.5
        z, ry, rz = wide(x)
        high = 7.5 + 5.5 * math.exp(-((x - 17) / 14) ** 2)
        m.add(ball(2.9, 3.2, 2.6, 9, 7), "bone", (x, 0, z + rz + 0.2), bone="body", sub=1)
        put(m, [(x, 0, z + rz + 1), (x - 1.6, 0, z + rz + high * 0.6), (x - 4.2, 0, z + rz + high)], [1.9, 1.35, 0.6], "bone", "body", count=6, sides=6, flat=0.6, sub=0)
    for i, (x, y, long) in enumerate(((4, 3, 15), (-5, -3, 21), (-12, 2, 11), (10, -4, 9))):
        put(m, [(x, y, 41), (x + 1, y * 1.2, 36), (x - 1, y, 39 - long)], [1.7, 2.0, 0.7], "gore", "body", count=8, sides=7)

    # Legs. Nothing but rope and bone.
    for k, (hip, knee, ankle) in joints.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        (kx, ky, kz), (ax, ay, az) = knee, ankle
        leg = along([f"leg_{k}", f"shin_{k}"], [kz + 5, kz - 4])
        put(m, [hip, ((hip[0] + kx) / 2, (hip[1] + ky) / 2, (hip[2] + kz) / 2), (kx, ky, kz), (kx + (ax - kx) * 0.35, ky, kz + (az - kz) * 0.35)], [7, 5.4, 4.0, 1.6], "flesh", leg, count=14, sides=10, sub=1, **raw)
        long_bone(m, (kx, ky, kz + 1), (ax, ay, az), 2.0, f"shin_{k}", (-1.2 if front else 1.2, 0, 0))
        put(m, [(kx - 2.6, ky, kz - 1), ((kx + ax) / 2 - 3.4, ky, (kz + az) / 2), (ax - 3.6, ay, az)], [1.0, 1.3, 0.9], "flesh", f"shin_{k}", count=8, sides=6, sub=0)
        m.add(ball(3.2, 3.0, 3.2, 10, 7), "bone", (kx + (1.4 if front else 1.8), ky, kz), bone=f"shin_{k}", sub=1)
        put(m, [(ax - 2, ay, az + 2), (ax + 3, ay, 4.6), (ax + 10, ay, 3.2)], [3.0, 4.2, 3.4], "fur" if k in ("fl", "br") else "flesh", f"foot_{k}", count=7, sides=10, flat=1.0, **(pelt if k in ("fl", "br") else {}))
        for i in range(4):
            y = ay + (i - 1.5) * 2.9
            put(m, [(ax + 6, y, 3.6), (ax + 11, y + (i - 1.5) * 0.5, 4.4), (ax + 14, y + (i - 1.5) * 0.7, 3.0)], [1.8, 1.9, 1.5], "flesh", f"foot_{k}", count=6, sides=7, sub=0)
            put(m, [(ax + 13, y + (i - 1.5) * 0.7, 3.6), (ax + 17, y + (i - 1.5) * 0.8, 3.4), (ax + 20.5, y + (i - 1.5) * 0.9, 0.4)], [1.4, 1.1, 0.1], "horn", f"foot_{k}", count=6, sides=6, sub=0)
        m.blood((ax + 10, ay, 2), 11, 0.8 if front else 0.5)

    # The hide: a cloak over the haunches that is still sewn to the tail, and rags along the flanks
    saddle = []
    for i, (x, lift) in enumerate(((-8, 1.0), (-15, 1.8), (-22, 2.2), (-30, 2.2), (-38, 2.0), (-45, 1.2))):
        z, ry, rz = wide(max(-41, x))
        row = []
        for j in range(13):
            a = math.radians(-118 + 236 * j / 12)
            edge_ = (3.5 if j % 2 else -3.5) if j in (0, 1, 11, 12) else 0
            hip = 5.5 * math.exp(-((x + 29) / 10) ** 2) * abs(math.sin(a)) ** 2
            row.append((x + (5 if j % 2 and i == 0 else 0) + 0.7 * math.sin(j * 2.1), (ry + lift + 1.2 + hip) * math.sin(a), z + (rz + lift + 1.6) * math.cos(a) + edge_))
        saddle.append(row)
    m.add(sheet(saddle, 1.5), "fur", bone="body", **{**pelt, "sub": 2}, path=[(0, 0, 60), (-45, 0, 50)], share=1.2)
    for side, seed in ((1, 3), (-1, 8)):
        m.add(ragged([(x, side * (13.5 + 0.06 * (x + 30)), 46 + 0.1 * x) for x in (-14, -19, -24, -29, -34, -39)], (-7, side * 3.5, 0), 24, seed), "fur", bone="body", **pelt, path=[(-25, 14 * side, 46), (-32, 17 * side, 20)])
        m.add(ragged([(x, side * 14.8, 60) for x in (12, 7, 2, -3)], (-6, side * 3, 0), 20 if side > 0 else 12, seed + 1), "fur", bone="body", **pelt, path=[(5, 14 * side, 60), (-2, 17 * side, 36)])
    for i in range(6):
        # Somebody has tried to put it back on
        x = -10 - 0.6 * i
        y = -12 + i * 4.8
        z, ry, rz = wide(-9)
        h = z + (rz + 2.6) * math.sqrt(max(0, 1 - (y / (ry + 4)) ** 2))
        put(m, [(x - 5, y, h - 0.6), (x + 1, y + 0.6, h + 1.6), (x + 7, y, h - 1.2)], [0.55, 0.75, 0.55], "rope", "body", count=7, sides=5, sub=0, thick=0.7)

    # Neck: cords from the shoulders to the skull
    neck = along(["body", "head"], [25, 38], 0)
    put(m, [(22, 0, 59), (31, 0, 63), (40, 0, 67)], [10.5, 8.0, 6.4], "flesh", neck, count=9, sides=12, sub=2, **raw)
    for i, a in enumerate((20, 62, 105, 150, 210, 255, 298, 340)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(20, 12.5 * d, 58 + 12 * c), (31, 8.8 * d, 63 + 8.6 * c), (41, 6.6 * d, 67 + 6.4 * c)], [1.6, 2.5, 1.5], "flesh", neck, count=10, sides=7, sub=1, **raw)
    # The collar, and what it was tied to
    place = frame_at((30.5, 0, 62.5), (1, 0, 0.36), (-0.36, 0, 1), 1.0)
    for dx, radius in ((-3.2, 1.3), (3.2, 1.3)):
        rim(m, [place((dx, 12.0 * math.cos(c), 12.4 * math.sin(c))) for c in arc(19)[:-1]], radius, "body", closed=True, rust=0.7)
    band = [[place((dx, 11.6 * math.cos(c), 12 * math.sin(c))) for c in arc(25)] for dx in (-3.4, 0, 3.4)]
    m.add(sheet(band, 1.5), "metal", bone="body", sub=1, rust=0.55)
    for c in arc(10)[:-1]:
        d, e = math.cos(c), math.sin(c)
        put(m, [place((0, 11.5 * d, 12 * e)), place((0.8, 15 * d, 15.5 * e)), place((-0.5, 22 * d, 22.5 * e))], [2.6, 1.9, 0.1], "metal", "body", count=5, sides=7, sub=0, rust=0.3)
    for i in range(3):
        a, b = np.array(links_[i], float), np.array(links_[i + 1], float)
        for n in range(2):
            p, q = a + (b - a) * (n * 0.5), a + (b - a) * (n * 0.5 + 0.5)
            way = (q - p) / np.linalg.norm(q - p)
            across = np.array((0.0, 1.0, 0.0)) if n else np.array((1.0, 0.0, 0.0))
            put(m, [tuple((p + q) / 2 + way * 3.3 * math.cos(c) + across * 2.0 * math.sin(c)) for c in arc(9)], [0.8] * 3, "metal", f"chain{i + 1}", count=13, sides=6, sub=0, rust=0.8, share=0.7)

    # A skull with more teeth than it was born with
    bone_ = dict(fuse="skull", colors="BONES", tint=(1.1, 1.06, 1.0))
    top = lambda points, radii, bone="head", fuse="skull", **more: put(m, points, radii, "bone", bone, **{**bone_, "fuse": fuse, "sub": 1, **more})
    m.add(ball(11, 8.8, 8.4, 16, 12), "bone", (44, 0, 70), (0, 10, 0), bone="head", sub=2, **bone_)
    top([(49, 0, 70.5), (58, 0, 68), (68, 0, 65), (77, 0, 62.5)], [7.4, 5.6, 4.6, 3.9], count=12, sides=12, flat=0.92)
    top([(33, 0, 74), (40, 0, 80), (49, 0, 77.5), (57, 0, 71)], [1.0, 1.9, 1.8, 0.8], sides=7, flat=0.6)
    for side in (1, -1):
        f = mirrored(side)
        top([f(37, 7.5, 67), f(44, 11.6, 65), f(52, 10.4, 65.5), f(59, 5.5, 65.5)], [1.8, 1.9, 2.1, 1.8], sides=7)
        top([f(57, 2.4, 73), f(52, 6.6, 75.4), f(47, 9.2, 74)], [1.3, 1.9, 1.2], sides=7)
        m.press(f(54.5, 8.6, 70.5), (5.4, 4.2, 4.0), 5.5, (-0.55, -0.8 * side, -0.1), "skull")
        m.press(f(41, 10.5, 72), (6, 4, 5), 2.6, (0, -side, 0), "skull")
        m.press(f(79, 1.9, 65), (3.2, 1.7, 2.4), 2.6, (-1, 0, -0.3), "skull")
        m.add(ball(2.5, 2.2, 2.3, 10, 8), "eye", f(51.8, 6.5, 70.8), bone="head", sub=1, share=0.7, color=(1.0, 0.72, 0.10), glow=0.9)
        # Cheek that holds the jaw, and an ear that nobody wanted
        put(m, [f(44, 9.4, 66), f(46, 9.0, 60), f(44, 7.4, 54)], [2.0, 2.8, 1.8], "flesh", along(["head", "jaw"], [63, 56]), count=8, sides=8)
        put(m, [f(50, 8.6, 64), f(54, 7.6, 59), f(53, 6.6, 54)], [0.8, 0.6, 0.8], "flesh", along(["head", "jaw"], [62, 56]), count=6, sides=5, sub=0)
        put(m, [f(39, 7.2, 76), f(33, 11.5, 83), f(25, 14, 85), f(20, 14.5, 82 if side > 0 else 84)], [2.6, 4.4, 2.8, 0.3] if side > 0 else [2.6, 3.4, 0.9, 0.2], "fur", "head", count=10, sides=8, flat=0.4, **pelt)
        for i, (x, y, long, r) in enumerate(((76.5, 2.0, 5, 1.0), (73.5, 3.4, 13, 1.75), (69, 4.0, 5.5, 1.3), (65, 4.5, 7, 1.5), (60.5, 5.1, 8, 1.7), (56, 5.7, 6.5, 1.7))):
            put(m, [f(x, y, 62.6 - (76 - x) * 0.02), f(x + 0.8, y * 1.12, 62 - long * 0.5), f(x - 0.8, y * 1.08, 62 - long)], [r, r * 0.8, 0.12], "bone", "head", count=5, sides=6, sub=0, colors="IVORIES", share=1.7)
        for i, (x, y, long, r) in enumerate(((75, 1.6, 5, 0.9), (71.5, 3.0, 11.5, 1.6), (67, 3.6, 5, 1.2), (62.5, 4.1, 6.5, 1.4), (58, 4.7, 6, 1.5))):
            put(m, [f(x, y, 52.5), f(x + 0.6, y * 1.15, 52.5 + long * 0.5), f(x - 0.6, y * 1.1, 52.5 + long)], [r, r * 0.8, 0.12], "bone", "jaw", count=5, sides=6, sub=0, colors="IVORIES", share=1.7)
        top([f(40, 7, 61), f(45, 6.8, 54.5), f(56, 5.0, 51.5), f(68, 3.4, 50.6), f(76, 1.6, 51.6)], [2.2, 3.0, 2.5, 2.2, 2.0], "jaw", "jaw", count=14, sides=9)
    top([(74, 2.2, 51.2), (77, 0, 51.4), (74, -2.2, 51.2)], [2.0, 2.2, 2.0], "jaw", "jaw", count=5, sides=8)
    m.add(ball(13, 4.2, 2.2, 12, 8), "gore", (57, 0, 60.5), (0, 6, 0), bone="head", sub=1, tint=(0.6, 0.5, 0.55))
    put(m, [(46, 0, 56), (58, 0, 54.5), (69, 1, 55.5), (77, 4, 52), (80, 7.5, 44), (79, 8, 37)], [2.6, 3.1, 2.9, 2.6, 2.2, 0.8], "flesh", "jaw", count=16, sides=9, flat=0.6, tint=(1.0, 0.62, 0.78))
    for x, y, long in ((74, -2.5, 14), (67, 3.6, 9), (70, -3.4, 7)):
        put(m, [(x, y, 51), (x + 0.5, y, 51 - long * 0.5), (x, y, 50 - long)], [0.6, 0.45, 0.8], "gore", "jaw", count=6, sides=5, sub=0)

    # Tail: a string of bones
    tail_ = along(["body", "tail", "tail2", "tail3"], [-35, -42, -58, -72], 0)
    put(m, [(-38, 0, 51), (-46, 0, 49), (-56, 0, 47.4)], [4.4, 3.0, 0.9], "flesh", tail_, count=8, sides=8)
    for i in range(11):
        x = -46 - i * 3.6
        z = float(np.interp(-x, (46, 56, 68, 82), (49, 47, 46.3, 50)))
        m.add(ball(2.3, 2.3 - 0.1 * i, 2.3 - 0.1 * i, 8, 6), "bone", (x, 0, z), bone="tail" if x > -52 else "tail2" if x > -66 else "tail3", sub=0)
        if i < 8:
            put(m, [(x, 0, z + 1), (x - 1.4, 0, z + 5 - 0.35 * i)], [1.1, 0.25], "bone", "tail" if x > -52 else "tail2" if x > -66 else "tail3", count=3, sides=5, sub=0)

    m.blood((74, 0, 56), 15, 1.0)
    m.blood((2, 0, 40), 17, 0.8)
    m.blood((40, 6, 76), 7, 0.7)
    m.mud = 9
    scaled(m, 1.136, 1.0)


# The Oathbroken of rank

OATH = (0.06, 0.62, 1.0)
BRASS = dict(colors="BRASSES", rust=0.15)


def iron_leg(m, side, size, iron, trim):
    """Cuisse, knee with its wing, greave and a shoe of plates with a point."""
    f, s = mirrored(side), "l" if side > 0 else "r"
    (hx, hy, hz), (kx, ky, kz), (ax, ay, az) = (m.joints[k] for k in ("hip", "knee", "ankle"))
    m.add(loft([(hx + 0.5, side * hy, hz + 2, 9.2 * size, 8.6 * size), (hx + 1.5, side * (hy + 0.6), (hz * 2 + kz) / 3, 9.2 * size, 8.6 * size), (kx - 1, side * (ky - 0.3), kz + 9, 7.8 * size, 7.6 * size), (kx - 0.4, side * ky, kz + 4, 6.8 * size, 6.8 * size)], 14), "metal", bone=f"leg_{s}", sub=1, **iron)
    rim(m, [f(*p) for p in ring_at(kx - 1, ky - 0.3, kz + 8.5, 8.2 * size, 8.0 * size, steps=12)][:-1], 1.0, f"leg_{s}", closed=True, **trim)
    m.add(ball(7.6 * size, 7.2 * size, 7.2 * size, 14, 10), "metal", f(kx + 1.4, ky, kz + 1), bone=f"shin_{s}", sub=1, **iron)
    m.add(ball(3.4 * size, 2.4, 6.4 * size, 10, 7), "metal", f(kx, ky + 7 * size, kz + 1.5), bone=f"shin_{s}", sub=1, **trim)
    put(m, [f(kx + 8 * size, ky, kz + 1), f(kx + 11 * size, ky, kz + 2), f(kx + 15 * size, ky, kz + 7)], [3.0 * size, 1.9 * size, 0.1], "metal", f"shin_{s}", count=6, sides=7, sub=0, **iron)
    m.add(loft([(kx - 0.6, side * ky, kz - 3, 7.2 * size, 7.0 * size), ((kx + ax) / 2 - 0.5, side * (ky + ay) / 2, kz - 10, 8.0 * size, 7.6 * size), (ax + 0.4, side * ay, az + 9, 6.4 * size, 6.2 * size), (ax, side * ay, az, 6.2 * size, 6.0 * size)], 14), "metal", bone=f"shin_{s}", sub=1, **iron)
    put(m, [f(kx + 7 * size, ky, kz - 4), f((kx + ax) / 2 + 7.6 * size, (ky + ay) / 2, kz - 11), f(ax + 6.4 * size, ay, az + 8), f(ax + 6 * size, ay, az + 1)], [0.5, 1.3, 1.0, 0.5], "metal", f"shin_{s}", count=8, sides=6, sub=0, **iron)
    rim(m, [f(*p) for p in ring_at(ax, ay, az + 1.5, 6.8 * size, 6.5 * size, steps=12)][:-1], 0.95, f"shin_{s}", closed=True, **trim)
    for x, z, r in ((-3, 5.4, 5.6), (2.8, 5.2, 5.4), (8.4, 4.4, 4.8), (13.4, 3.6, 3.8)):
        m.add(limb([f(ax + x - 2, ay + 0.1 * x, z), f(ax + x + 4.4, ay + 0.2 + 0.1 * x, z - 0.6)], [r * size, r * 0.9 * size], 12, 0.95), "metal", bone=f"foot_{s}", sub=1, **iron)
    put(m, [f(ax + 15, ay + 1.6, 3.2), f(ax + 21, ay + 2, 2.4), f(ax + 27, ay + 2.2, 3.6)], [3.4 * size, 2.0 * size, 0.2], "metal", f"foot_{s}", count=7, sides=9, sub=1, **iron)


def iron_grip(m, side, size, iron, bone):
    """Fingers of plates, shut around a shaft along X."""
    x, y, z = m.joints["hand"]
    f = lambda a, out, up: (x + a * size, side * (y + out * size), z + up * size)
    for i in range(4):
        put(m, [f(-5 + i * 2.9, 3.2, 2), f(-4.6 + i * 2.9, 5.0, -1.0), f(-4.4 + i * 2.9, 2.0, -4.2), f(-4.5 + i * 2.9, -2.6, -3.4), f(-4.6 + i * 2.9, -3.6, 0.4)], [1.9 * size, 2.0 * size, 1.9 * size, 1.7 * size, 1.3 * size], "metal", bone, count=10, sides=8, sub=1, **iron)
    m.add(ball(6.2 * size, 4.2 * size, 4.4 * size, 12, 8), "metal", f(-1, 1.8, 3.4), bone=bone, sub=1, **iron)
    put(m, [f(4, 2, 5), f(5.6, -2, 4), f(5.0, -3.8, 0.6)], [1.9 * size, 1.9 * size, 1.2 * size], "metal", bone, count=7, sides=7, sub=1, **iron)


def iron_arm(m, side, size, iron, trim, bone):
    f, s = mirrored(side), "l" if side > 0 else "r"
    a, b, c = (np.array(f(*m.joints[k]), float) for k in ("shoulder", "elbow", "hand"))
    at = lambda p, q, t: tuple(p + (q - p) * t)
    put(m, [at(a, b, 0), at(a, b, 0.5), tuple(b), at(b, c, 0.5), at(b, c, 0.9)], [7.4 * size, 6.4 * size, 5.6 * size, 5.4 * size, 4.2 * size], "mail", elbow(m, s), count=16, sides=12, share=0.6)
    m.add(limb([at(a, b, 0.48), at(a, b, 0.84)], [7.4 * size, 6.8 * size], 14), "metal", bone=f"arm_{s}", sub=1, **iron)
    m.add(ball(7.2 * size, 6.6 * size, 6.8 * size, 14, 9), "metal", tuple(b + (-0.6, 0.4 * side, 0)), bone=f"fore_{s}", sub=1, **iron)
    put(m, [tuple(b + (-5 * size, 2 * side, 0)), tuple(b + (-10 * size, 4 * side, 2)), tuple(b + (-17 * size, 5 * side, 7))], [3.6 * size, 2.3 * size, 0.1], "metal", f"fore_{s}", count=6, sides=8, sub=0, **trim)
    put(m, [at(b, c, 0.18), at(b, c, 0.5), at(b, c, 0.82)], [6.2 * size, 6.6 * size, 6.2 * size], "metal", f"fore_{s}", count=8, sides=14, **iron)
    for t in (0.24, 0.80):
        rim(m, ring_on(a * 0 + b, c, t, 6.7 * size, 14), 1.0, f"fore_{s}", closed=True, **trim)
    iron_grip(m, side, 1.12 * size, iron, bone)


def crescent(m, at, radius, spread, middle, chips=(), thick=2.6, bone="weapon", **look):
    """A blade that stands on a shaft along X with its edge upwards. radius is that of the edge as (along, up)."""
    x, y, z = at
    count, verts, faces = 13, [], []
    for k in range(count):
        a = math.radians(-spread + 2 * spread * k / (count - 1))
        out = abs(k - 6) / 6
        ox, oz = radius[0] * math.sin(a), middle + radius[1] * math.cos(a) - dict(chips).get(k, 0)
        ix, iz = radius[0] * 0.30 * math.sin(a) * (1 + 0.9 * out), 2 + middle * 0.9 * out
        mx, mz = ix + (ox - ix) * 0.74, iz + (oz - iz) * 0.74
        for px, pz, half in ((ix, iz, thick), (mx, mz, thick * 0.8), (ox, oz, thick * 0.08)):
            verts += [(x + px, y + half, z + pz), (x + px, y - half, z + pz)]
    for k in range(count - 1):
        p, q = k * 6, k * 6 + 6
        faces += [(p, q, q + 2, p + 2), (p + 2, q + 2, q + 4, p + 4), (p + 1, p + 3, q + 3, q + 1), (p + 3, p + 5, q + 5, q + 3), (p, p + 1, q + 1, q), (p + 4, q + 4, q + 5, p + 5)]
    last = (count - 1) * 6
    faces += [(0, 2, 3, 1), (2, 4, 5, 3), (last, last + 1, last + 3, last + 2), (last + 2, last + 3, last + 5, last + 4)]
    m.add((verts, faces), "metal", bone=bone, sub=0, share=1.7, path=[(x - radius[0], y, z + middle), (x + radius[0], y, z + middle)], **look)


def fur_collar(m, rows, seed, bone, gap=0, **look):
    """Rows of tufts around the shoulders. rows are (radius x, radius y, z, out, fall, width, number). gap: degrees left open on both sides of the front."""
    chance = random.Random(seed)
    for row, (rx, ry, z, out, long, width, number) in enumerate(rows):
        for i in range(number):
            a = math.radians((i + 0.5 * (row % 2)) * 360 / number + chance.uniform(-5, 5))
            if gap and math.cos(a) > math.cos(math.radians(gap + 9 * row)):
                continue
            c, v, k = math.cos(a), math.sin(a), chance.uniform(0.75, 1.25)
            put(m, [(-2 + rx * c * 0.84, ry * v * 0.84, z + 1), (-2 + (rx + out * 0.55) * c, (ry + out * 0.55) * v, z + 1.8), (-2 + (rx + out) * c, (ry + out) * v, z - long * 0.5 * k), (-2 + (rx + out * 0.9) * c, (ry + out * 0.9) * v, z - long * k)],
                [width * 0.9, width, width * 0.75, 0.3], "fur", bone, count=8, sides=7, fuse="collar", sub=1, **look)


def veteran(m):
    """He has buried every man he ever led, and then led them again. Carries the door of the chapel where they took the oath."""
    human_bones(m, hip=(0, 11.5, 63), knee=(4, 14.5, 36), ankle=(-1, 15.5, 8), shoulder=(0, 27, 107), elbow=(-4, 39, 82), hand=(17, 38, 62), neck=113)
    drape = [(-15, 110, 21), (-21, 98, 27), (-26, 78, 31), (-30, 54, 33), (-34, 30, 35), (-37, 12, 36)]
    behind = two_chains(m, drape, 13)
    iron = dict(colors="IRONS", rust=0.5, tint=(0.62, 0.60, 0.68))
    wine = dict(colors="CRIMSONS", tint=(0.60, 0.50, 0.66), sub=2)
    for side, _ in sides():
        iron_leg(m, side, 1.16, iron, BRASS)

    spine = along(["hips", "body"], [62, 78])
    trunk = [(0, 0, 56, 13, 17), (0, 0, 64, 15, 19.5), (1, 0, 73, 15.5, 19.5), (1, 0, 84, 16, 21), (0, 0, 98, 16, 23), (-1, 0, 108, 13, 21), (-1, 0, 114, 9, 11), (-1, 0, 117, 0, 0)]
    m.add(loft(trunk, 20), "mail", bone=spine, sub=1, share=0.7)
    # A barrel of a breastplate. Something has gone in below it and has not come out again.
    plate = [(1.4, 0, 76, 17, 21), (2.2, 0, 84, 19, 23), (2.8, 0, 94, 20.5, 25), (1.4, 0, 104, 18, 24.5), (-0.5, 0, 111, 13.5, 19)]
    shell(m, plate, 76, 110, 0, 360, "body", ridge=2.4, rows=14, columns=45, gone=lambda a, z: ((a if a < 180 else a - 360) - 24) ** 2 / 300 + (z - 77) ** 2 / 70 < 1 + 0.3 * math.sin(a * 0.7 + z), share=1.1, **iron)
    for a in (-62, -34, 50, 72):
        put(m, [on_body(plate, a, z, 0.8) for z in (79, 90, 101, 108)], [0.6, 1.2, 1.2, 0.5], "metal", "body", count=9, sides=6, sub=0, **iron)
    rim(m, [on_body(plate, a, 110.4, 0.4) for a in range(0, 360, 20)], 1.3, "body", closed=True, **BRASS)
    rivets(m, [on_body(plate, a, 104, 1.0) for a in range(-80, 81, 20)], 1.1, "body", **BRASS)
    m.add(ball(8, 13, 9, 14, 10), "gore", (12.5, 7, 73), bone="hips", sub=1, tint=(0.6, 0.5, 0.52))
    for i, (y, long) in enumerate(((1, 24), (5, 38), (9, 30), (13, 17), (3, 30))):
        put(m, [(15, y, 76 - i), (22.5, y * 1.05, 71 - i), (24, y * 1.1 + 2 * math.sin(i * 2), 62), (22.5, y * 1.1, 77 - long)], [2.3, 2.9, 2.6, 1.2], "flesh" if i % 2 else "gore", "hips", count=14, sides=8, sub=1)
    # Broken spear, left where it went in
    put(m, [(12, 12, 82), (28, 17, 88), (41, 21, 93)], [1.5, 1.5, 1.7], "wood", "body", count=7, sides=8, sub=0)

    m.add(skirt([(0.5, 17.4, 21.5, 68), (1, 19.5, 23.5, 58), (1.5, 22.5, 25.5, 42), (2, 24, 26.5, 24)], 6, 14, 34, 0.06, thick=1.1), "robe", bone=around_legs(64, 34, 0.85), pattern=lambda q: np.abs(q[:, 1] + 1.5) < 4.2, second="IVORIES", fade=(50, 24), **wine)
    for side in (1, -1):
        for i in range(3):
            z = 71 - i * 7
            m.add(skirt([(0.5, 18.2 + i * 1.2, 22.4 + i * 1.3, z), (0.6, 20 + i * 1.2, 24.6 + i * 1.3, z - 8.6)], i, 0, 16, 0.0, math.radians(side * 88 - 46), math.radians(side * 88 + 46), 1.4), "metal", bone=around_legs(70, 46, 0.5), sub=1, **iron)
            rim(m, [(0.6 + (20.4 + i * 1.2) * math.cos(a), (25.0 + i * 1.3) * math.sin(a), z - 8.4) for a in arc(9, side * 88 - 46, side * 88 + 46)], 0.9, around_legs(70, 46, 0.5), **BRASS)
    for drop in (0, 4.2):
        rim(m, [on_body(trunk, a, 70.5 - drop, 4.2) for a in range(0, 360, 20)], 2.2, "hips", "leather", closed=True, colors="STRAPS")
    # The hands of those who ran, on a string
    for i, a in enumerate((-36, -58, -80)):
        x, y, z = on_body(trunk, a, 64, 8)
        hand(m, -1, (x, y, z), (0.16, -0.1 + 0.12 * i, -1), size=0.95, bone="hips", fuse=f"kept{i}", colors=("LIVID", "STRANGLED", "DROWNED")[i], claws=None, seed=i, curl=0.5)
        put(m, [(x, y, z + 1), (x * 0.94, y * 0.94, z + 7)], [1.5, 1.2], "gore", "hips", count=4, sides=7)

    iron_arm(m, 1, 1.16, iron, BRASS, "palm_l")
    iron_arm(m, -1, 1.16, iron, BRASS, "weapon")
    for side in (1, -1):
        lames(m, side, 4, 16.4, (-0.5, 29, 111), (-0.3, 2.6, -5.6), 18, **iron)

    # Fur of a bear that was not quick enough
    m.add(skirt([(-2, 11, 13, 118), (-2, 17, 22, 116), (-3, 20, 30, 110), (-3, 20, 32, 104)], 6, 0, 30, 0.0, 0.0, math.tau, 5.0), "fur", bone=yoke(18, 36, 0.5), fuse="collar", colors="SHROUDS", tint=(1.18, 1.12, 1.06), sub=1)
    fur_collar(m, ((12, 15, 118.5, 7, 8, 3.8, 15), (16, 23, 117, 8, 11, 4.4, 19), (20, 31, 111, 8, 14, 4.8, 23), (21, 33, 104, 6, 16, 4.6, 25)), 5, yoke(18, 36, 0.5), colors="SHROUDS", tint=(1.18, 1.12, 1.06))
    m.add(hanging(drape, 5, 20, 24, 3.0), "robe", bone=behind, fade=(84, 22), share=0.9, **wine)

    # Great helm with the horns of a bull. One of them stayed in somebody.
    m.add(loft([(-1, 0, 108, 14, 16), (0, 0, 114, 12, 13), (1, 0, 121, 10, 10), (1, 0, 123, 0, 0)], 18), "mail", bone=along(["body", "head"], [110, 118]), sub=1, share=0.5)
    helm = [(2.6, 0, 112.5, 12.6, 11.0), (2.0, 0, 118, 13.2, 11.8), (1.4, 0, 127, 13.2, 12.2), (0.8, 0, 134, 12.4, 11.6), (0.6, 0, 136.4, 11.4, 10.6), (0.6, 0, 137.4, 0, 0)]
    m.add(loft(helm, 24), "metal", bone="head", sub=1, share=1.4, **iron)
    for z, r in ((113, 1.3), (135, 1.2)):
        rim(m, [on_body(helm, a, z, 0.6) for a in range(0, 360, 20)], r, "head", closed=True, **BRASS)
    put(m, [on_body(helm, 0, z, 1.0) for z in (112.5, 120, 127, 134.4)], [2.0, 1.6, 1.8, 1.5], "metal", "head", count=10, sides=7, sub=0, **BRASS)
    for side in (1, -1):
        for dz in (2.9, -2.9):
            put(m, [on_body(helm, side * a, 127 + dz, 0.7) for a in (2, 24, 44, 64)], [1.5, 1.5, 1.4, 0.8], "metal", "head", count=8, sides=6, sub=0, **BRASS)
        put(m, [on_body(helm, side * a, 127, 0.4) for a in (7, 22, 38, 52)], [1.2, 1.7, 1.7, 0.7], "eye", "head", count=8, sides=7, sub=0, color=OATH, glow=0.9)
        for k in range(6):
            m.add(ball(0.85, 0.85, 0.85, 7, 5), "gore", on_body(helm, side * (18 + 12 * (k % 3)), 120.4 - 3.2 * (k // 3), 0.1), bone="head", sub=0, tint=(0.1, 0.08, 0.12), share=0.5)
        rim(m, ring_on((1, side * 11, 131), (1, side * 16, 132.5), 0.5, 4.9, 12), 1.1, "head", closed=True, **BRASS)
    put(m, [(1, 9, 130.5), (0, 19, 133), (-1, 29, 138), (2, 35, 149), (8, 34, 161)], [5.0, 5.2, 4.3, 2.9, 0.2], "horn", "head", count=22, sides=12, sub=1, colors="IVORIES", share=1.5)
    put(m, [(1, -9, 130.5), (0, -17, 132.4), (-0.5, -21.5, 134)], [5.0, 5.2, 4.5], "horn", "head", count=8, sides=12, sub=1, colors="IVORIES")
    for i in range(6):
        a = math.tau * i / 6
        put(m, [(-0.5 + 2.6 * math.cos(a), -21, 134 + 2.6 * math.sin(a)), (-0.5 + 3.1 * math.cos(a), -24.5 - 2.4 * (i % 2), 135 + 3.1 * math.sin(a))], [1.5, 0.2], "horn", "head", count=4, sides=5, sub=0, colors="IVORIES")
    for t in (16, 21, 26):
        rim(m, [(0.4 - 0.05 * t + 5.5 * (1.1 - 0.012 * t) * math.cos(a), t, 126.4 + 0.33 * t + 5.5 * (1.1 - 0.012 * t) * math.sin(a)) for a in arc(11)[:-1]], 0.55, "head", closed=True, colors="RUSTS") if t == 16 else None
    m.gash([(6, -11.6, 133), (10, -8.4, 124), (11.5, -6.4, 117)], 1.3, 2.0)

    # The axe
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 30, y, z), (x, y, z + 0.5), (x + 34, y, z), (x + 66, y, z)], [2.5, 2.3, 2.4, 2.7], "wood", "weapon", count=12, sides=10, sub=1)
    for t in (-26, -18, 12, 20):
        rim(m, [(x + t + 0.5 * math.sin(a), y + 2.7 * math.cos(a), z + 2.7 * math.sin(a)) for a in arc(10)[:-1]], 1.0, "weapon", "leather", closed=True, colors="STRAPS")
    m.add(ball(4, 4, 4, 10, 8), "metal", (x - 32, y, z), bone="weapon", sub=1, **BRASS)
    put(m, [(x + 42, y, z), (x + 54, y, z), (x + 66, y, z)], [4.4, 5.2, 4.4], "metal", "weapon", count=7, sides=10, sub=1, **iron)
    crescent(m, (x + 54, y, z), (29, 27), 66, 7, {2: 2.4, 6: 3.4, 9: 2.0}, 2.4, colors="IRONS", rust=0.35)
    put(m, [(x + 54, y, z - 3), (x + 53, y, z - 12), (x + 46, y, z - 23)], [4.2, 3.0, 0.1], "metal", "weapon", count=8, sides=8, sub=1, **iron)
    put(m, [(x + 66, y, z), (x + 72, y, z), (x + 84, y, z)], [2.8, 2.2, 0.1], "metal", "weapon", count=6, sides=8, sub=0, **iron)
    m.blood((x + 54, y, z + 34), 20, 1.0)

    # The door
    x, y, z = m.joints["hand"]
    bend = lambda u: x + 8.5 - 0.012 * u * u
    for i in range(5):
        u = -19 + i * 9.5
        top = (33, 38, 40, 38, 33)[i]
        m.add(box(3.0, 9.1, top + 32 + (2, 0, 1, 0, 3)[i], 0.12), "wood", (bend(u), y + u, z + (top - 32) / 2 - (1, 0, 0.5, 0, 1.5)[i]), (0, 0, -u * 0.7), bone="palm_l", sub=0, bevel=0.6, path=[(x, y, z - 30), (x, y, z + 30)], share=1.2,
              pattern=lambda q: np.abs(q[:, 1] - 38) < 5.2, second="IVORIES", base="CRIMSONS", tint=(1.12, 1.0, 1.0))
    for v in (-22, 3, 25):
        put(m, [(bend(u) + 2.2, y + u, z + v + 0.4 * math.sin(u)) for u in (-24.5, -12, 0, 12, 24.5)], [2.2, 2.0, 2.2, 2.0, 2.2], "metal", "palm_l", count=14, sides=7, flat=0.55, sub=0, **iron)
        rivets(m, [(bend(u) + 3.6, y + u, z + v) for u in (-20, -10, 10, 20)], 1.3, "palm_l", **BRASS)
    edge = [(-24, -31), (-24, 0), (-24, 33), (-14, 39), (0, 41.5), (14, 39), (24, 33), (24, 0), (24, -33), (0, -33)]
    rim(m, [(bend(u) + 0.3, y + u, z + v) for u, v in edge], 1.7, "palm_l", closed=True, count=44, **iron)
    rim(m, [(bend(-14) + 5, y - 14 + 4 * math.sin(a), z - 9 + 4.4 * math.cos(a)) for a in arc(11)[:-1]], 1.0, "palm_l", closed=True, **BRASS)
    for k, (u, v, lean) in enumerate(((15, -12, 0.3), (-16, 16, -0.4))):
        put(m, [(bend(u) + 1, y + u, z + v), (bend(u) + 13, y + u + 5 * lean, z + v + 4), (bend(u) + 22, y + u + 9 * lean, z + v + 7)], [0.7] * 3, "wood", "palm_l", count=5, sides=6, sub=0)
        put(m, [(bend(u) + 16, y + u + 6.5 * lean, z + v + 5), (bend(u) + 19, y + u + 8 * lean, z + v + 9), (bend(u) + 24, y + u + 10 * lean, z + v + 9)], [0.4, 1.6, 0.4], "cloth", "palm_l", count=5, sides=5, flat=0.3, sub=0, colors="IVORIES")
    # The priest is still on it
    priest = frame_at((bend(2) + 5.5, y + 2, z + 14), (1, 0, -0.12), (0.1, 0.16, 1), 0.92)
    face(m, priest, "palm_l", fuse="priest", gape=0.95, seed=21, colors="STRANGLED")
    for p in ((8, 5.6, 6.2), (8, -5.6, 6.2), (6, 0, 9)):
        a = np.array(priest(p))
        put(m, [tuple(a - (3, 0, 0)), tuple(a + (3, 0, 0.5)), tuple(a + (3.8, 0, 0.5))], [0.7, 0.7, 1.7], "metal", "palm_l", count=5, sides=7, sub=0, rust=1.0)
    for dy, long in ((-3, 15), (0, 23), (4, 12)):
        put(m, [(bend(dy) + 6, y + dy, z + 2), (bend(dy) + 5, y + dy * 1.2, z - 4), (bend(dy) + 3.4, y + dy * 1.3, z + 2 - long)], [1.8, 1.5, 0.5], "gore", "palm_l", count=8, sides=7)
    m.blood((x + 11, y + 2, z), 21, 0.9)
    m.blood((20, 6, 64), 20, 1.0)
    m.blood((22, 4, 32), 19, 0.9)
    m.blood((8, 32, 108), 12, 0.7)
    m.blood((13, -4, 118), 8, 0.7)
    m.mud = 20
    scaled(m, 1.124)


def flip_y(p):
    return p[0], -p[1], p[2]


def captain(m):
    """Gilded, because he wanted to be seen from the last rank. He still waits for the order to stand down, and wears the heads of those who brought it."""
    human_bones(m, hip=(0, 10.5, 68), knee=(4, 12, 38), ankle=(-1, 12.5, 8), shoulder=(0, 25, 112), elbow=(-4, 35, 86), hand=(16, 34, 65), neck=117)
    drape = [(-14, 116, 20), (-21, 104, 26), (-26, 84, 31), (-31, 58, 35), (-36, 32, 38), (-40, 11, 40)]
    behind = two_chains(m, drape, 14)
    gilt = dict(colors="BRASSES", rust=0.55, tint=(0.92, 0.86, 0.84))
    steel = dict(colors="IRONS", rust=0.3)
    ivory = dict(colors="IVORIES", sub=2)
    for side, _ in sides():
        iron_leg(m, side, 1.02, gilt, steel)

    spine = along(["hips", "body"], [66, 82])
    trunk = [(0, 0, 60, 10.5, 13.5), (0, 0, 68, 12, 15), (0, 0, 78, 11.4, 14), (0, 0, 92, 13, 18), (0, 0, 104, 13, 20), (-1, 0, 113, 11, 18), (-1, 0, 118, 7, 8), (-1, 0, 120, 0, 0)]
    m.add(loft(trunk, 20), "mail", bone=spine, sub=1, share=0.6)
    plate = [(0.8, 0, 76, 13, 16), (1.4, 0, 85, 15, 18.4), (2.4, 0, 97, 17.6, 22), (1.6, 0, 106, 16.6, 23), (-0.4, 0, 114, 12, 17.5)]
    shell(m, plate, 76, 113.5, 0, 360, "body", ridge=2.4, rows=15, columns=45, share=1.1, gone=lambda a, z: ((a if a < 180 else a - 360) + 32) ** 2 / 90 + (z - 95) ** 2 / 60 < 1 + 0.35 * math.sin(a + z * 1.3), **gilt)
    # A sun in relief, with a sword that went through its middle and was never pulled out
    for i in range(12):
        a = math.tau * i / 12
        long = 7.5 if i % 2 else 11
        centre = np.array((8.0, 99.0))
        put(m, [on_body(plate, centre[0] + d * 2.6 * math.cos(a), centre[1] + d * math.sin(a), 1.1) for d in (3.6, long * 0.6, long)], [1.6, 1.2, 0.2], "metal", "body", count=6, sides=6, sub=0, flat=0.7, **steel)
    rim(m, [on_body(plate, a, 113.6, 0.3) for a in range(0, 360, 20)], 1.4, "body", closed=True, **steel)
    rim(m, [on_body(plate, a, 76.6, 0.6) for a in range(0, 360, 20)], 1.2, "body", closed=True, **steel)
    hole = np.array(on_body(plate, -32, 95, -3))
    m.add(ball(6, 7, 8, 12, 9), "gore", tuple(hole), bone="body", sub=1, tint=(0.6, 0.5, 0.52))
    for i in range(3):
        put(m, [on_body(trunk, a, 100 - i * 4.4, 1.4) for a in (-10, -28, -46, -62)], [0.9, 1.4, 1.4, 0.9], "bone", "body", count=8, sides=7, sub=0)
    place = frame_at(on_body(plate, 8, 99, -9), (0.92, 0.22, 0.28), (0, 0, 1), 1.0)
    m.add(moved(place, edge_blade([(0, -2.6, 2.6), (20, -2.5, 2.5), (38, -2.4, 2.4)], 1.5)), "metal", bone="body", sub=0, colors="STEELS", rust=0.35)
    put(m, [place((38, 0, -8)), place((38.6, 0, 0)), place((38, 0, 8))], [1.7, 1.9, 1.7], "metal", "body", count=7, sides=7, sub=0, **steel)
    put(m, [place((38, 0, 0)), place((45, 0, 0)), place((51, 0, 0))], [1.4, 1.4, 2.2], "leather", "body", count=6, sides=8, colors="STRAPS")
    for y, long in ((1, 20), (4, 12), (-9, 17)):
        put(m, [(19, y, 97), (20, y * 1.1, 91), (18.6, y * 1.2, 97 - long)], [1.2, 1.5, 0.5], "gore", "body", count=8, sides=7)

    # Skirts of mail, hoops of gold, and the white of a house that had no stain on it
    m.add(skirt([(0, 13.6, 17, 72), (0.4, 16, 19, 60), (1, 19, 21.6, 44), (1.4, 20, 22.6, 34)], 8, 8, 34, 0.04, thick=1.0), "mail", bone=around_legs(68, 42, 0.85), sub=2, share=0.7)
    for start, end, seed in ((-34, 34, 3), (146, 214, 7)):
        m.add(skirt([(0.8, 17, 19.4, 73), (1, 19, 21.6, 60), (1.6, 22, 24, 42), (2, 23.6, 25, 20)], seed, 15, 14, 0.05, math.radians(start), math.radians(end), 1.1), "robe", bone=around_legs(68, 38, 0.75), fade=(54, 20), pattern=lambda q: np.abs(q[:, 1]) < 3.6, second="CRIMSONS", share=1.1, **ivory)
    for side in (1, -1):
        for i in range(3):
            z = 74 - i * 8
            m.add(skirt([(0.5, 16 + i * 1.6, 19.4 + i * 1.6, z), (0.6, 18 + i * 1.6, 21.6 + i * 1.6, z - 9.6)], i, 0, 14, 0.0, math.radians(side * 90 - 48), math.radians(side * 90 + 48), 1.3), "metal", bone=around_legs(74, 46, 0.55), sub=1, **gilt)
            rim(m, [(0.6 + (18.4 + i * 1.6) * math.cos(a), (22 + i * 1.6) * math.sin(a), z - 9.4) for a in arc(9, side * 90 - 48, side * 90 + 48)], 0.9, around_legs(74, 46, 0.55), **steel)
    rim(m, [on_body(trunk, a, 74, 4.6) for a in range(0, 360, 20)], 2.0, "hips", "leather", closed=True, colors="STRAPS")
    for k, (px, py, turn) in enumerate(((15.5, 15, 0.7), (17, -14, -0.6), (3, 25.5, 1.6))):
        # The messengers
        own = frame_at((px, py, 58), (math.cos(turn), math.sin(turn), -0.1), (0.05, 0.14 * (-1) ** k, 1), 0.80)
        face(m, own, "hips", fuse=f"messenger{k}", gape=0.9, seed=31 + k, colors=("LIVID", "STRANGLED", "DROWNED")[k])
        strands(m, [(own((6 * math.cos(a) - 2, 7 * math.sin(a), 7.4)), tuple(own.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(60, 301, 40))], 31 + k, "hips", 12, width=2.0)
        put(m, [own((-1, 0, 8)), (px * 0.96, py * 0.96, 70), (px * 0.9, py * 0.9, 74)], [2.0, 2.2, 1.6], "hair", "hips", count=6, sides=7)
        for j in range(3):
            put(m, [own((-2 + j, (j - 1) * 2.4, -9)), own((-1 + j, (j - 1) * 2.8, -15)), own((-1 + j, (j - 1) * 3, -20 - 5 * (j % 2)))], [2.3, 1.9, 0.5], "gore", "hips", count=6, sides=7)

    iron_arm(m, 1, 1.0, gilt, steel, "palm_l")
    iron_arm(m, -1, 1.0, gilt, steel, "weapon")
    for side in (1, -1):
        lames(m, side, 4, 15.2, (-0.5, 27.5, 116), (-0.3, 2.3, -5.4), 15, trim="IRONS", **gilt)
    for px, py, pz, long in ((-4, 29, 126, 17), (3, 34, 124, 20), (-3, 40, 119, 16)):
        put(m, [(px, -py, pz - 3), (px - 0.5, -py - 2.5 - long * 0.10, pz + long * 0.45), (px - 2, -py - 6 - long * 0.3, pz + long)], [3.2, 2.1, 0.1], "metal", "arm_r", count=7, sides=8, sub=0, **steel)

    # The cape of a commander. The hem has been through everything that he ordered.
    m.add(hanging(drape, 12, 24, 26, 3.4), "robe", bone=behind, share=1.0, pattern=lambda q: q[:, 2] + 5 * np.sin(q[:, 1] * 0.45) + 3 * np.sin(q[:, 1] * 1.1) < 40, second="CRIMSONS", lift=(60, 112, 0.10), **ivory)
    put(m, [(-10, -20, 117), (3, -16, 120), (12.5, -5, 116), (12.5, 5, 116), (3, 16, 120), (-10, 20, 117)], [3.8, 4.4, 4.0, 4.0, 4.4, 3.8], "robe", "body", count=24, sides=10, **{**ivory, "sub": 1})
    m.add(ball(2.4, 4.6, 4.6, 12, 8), "metal", (16.4, 0, 115.6), bone="body", sub=1, **gilt)

    # A face of brass that smiles, half of it gone, and under it the one that does not
    skull = frame_at((4.5, 0, 131.5), (1, 0, -0.06), (0.06, 0, 1), 0.94)
    face(m, skull, "head", fuse="skull", gape=0.5, eyes=OATH, seed=9, colors="BONES")
    m.add(loft([(-1, 0, 110, 13, 15.5), (0, 0, 115, 11, 12), (1.5, 0, 121, 9, 9.2), (2, 0, 126, 8.4, 8.6), (2, 0, 127, 0, 0)], 20), "mail", bone=along(["body", "head"], [113, 121]), sub=1, share=0.5)
    helm = [(-0.4, 0, 131, 13.4, 11.8), (0, 0, 136, 13.2, 11.6), (-0.6, 0, 142, 11, 9.8), (-1.2, 0, 147, 6.4, 5.8), (-1.4, 0, 149, 0, 0)]
    m.add(loft(helm, 24), "metal", bone="head", sub=2, share=1.2, **gilt)
    m.add(skirt([(0, 13.6, 12, 134), (-1.4, 15.4, 13.4, 128), (-3, 18.5, 15.6, 122)], 2, 0, 24, 0.0, math.radians(64), math.radians(296), 1.2), "metal", bone="head", sub=1, **gilt)
    rim(m, [(-3 + 18.6 * math.cos(a), 15.7 * math.sin(a), 122) for a in arc(14, 66, 294)], 0.95, "head", **steel)
    rim(m, [(0.2 + 14.4 * math.cos(a), 12.7 * math.sin(a), 134.6 + 0.8 * math.cos(a)) for a in arc(12, -76, 76)], 1.5, "head", **steel)
    mask = [[(5.2 + (10.6 - 0.10 * abs(z - 127)) * math.cos(a), -(9.6 - 0.16 * max(0, 125 - z)) * math.sin(a), z) for a in arc(7, 2, 84)] for z in (133.4, 130, 126.6, 123, 119.4, 116.4)]
    m.add(sheet(mask, 1.4), "metal", bone="head", sub=1, share=1.3, **gilt)
    put(m, [(16.4, -2.4, 130.6), (15.8, -4.8, 131.2), (13.6, -7.2, 130.2)], [0.8, 1.5, 0.7], "eye", "head", count=7, sides=7, sub=0, color=OATH, glow=0.9)
    put(m, [(15.6, -1, 121.2), (14.6, -5, 121.8), (12.4, -7.8, 124)], [0.6, 0.9, 0.5], "gore", "head", count=7, sides=6, sub=0, tint=(0.14, 0.1, 0.12))

    # The crest: a wheel of red horsehair across the helm
    rng = random.Random(4)
    put(m, [(-1, 15 * math.sin(a), 133 + 17 * math.cos(a)) for a in arc(9, -88, 88)], [1.8, 2.2, 2.4, 2.4, 2.4, 2.4, 2.4, 2.2, 1.8], "metal", "head", count=20, sides=8, **steel)
    for i in range(37):
        a = math.radians(-96 + 192 * i / 36 + rng.uniform(-1.5, 1.5))
        r = 36 + rng.uniform(-4, 2.5) - (9 if i in (24, 25, 26) else 0)
        s, c = math.sin(a), math.cos(a)
        put(m, [(-1, 15.5 * s, 133 + 17 * c), (-1.5 + rng.uniform(-0.8, 0.8), 24 * s, 133 + 25.5 * c), (-4 - rng.uniform(0, 2), r * s, 133 + r * 0.98 * c)], [1.9, 2.9, 1.9], "hair", "head", count=8, sides=6, flat=0.9, sub=0, colors="CRIMSONS", tint=(1.0, 0.55, 0.55))
    m.add(sheet([[(-2.2 + 0.4 * math.sin(j * 2), r * math.sin(a), 133 + r * 1.05 * math.cos(a)) for j, a in enumerate(arc(19, -94, 94))] for r in (16, 22, 28)], 2.6), "hair", bone="head", sub=1, colors="CRIMSONS", tint=(1.0, 0.55, 0.55), path=[(-2, 0, 150), (-2, 0, 166)])

    # The halberd
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 62, y, z), (x, y, z + 0.4), (x + 40, y, z), (x + 74, y, z)], [2.2, 2.3, 2.3, 2.4], "wood", "weapon", count=16, sides=10, sub=1, tint=(0.8, 0.6, 0.6))
    put(m, [(x - 60, y, z), (x - 66, y, z), (x - 76, y, z)], [3.0, 2.4, 0.2], "metal", "weapon", count=6, sides=8, sub=0, **steel)
    for t in (-34, -30, 22, 26, 44, 48):
        rim(m, [(x + t, y + 2.8 * math.cos(a), z + 2.8 * math.sin(a)) for a in arc(10)[:-1]], 1.0, "weapon", closed=True, **gilt)
    put(m, [(x + 52, y, z), (x + 62, y, z), (x + 74, y, z)], [3.6, 4.4, 3.4], "metal", "weapon", count=7, sides=10, sub=1, **gilt)
    crescent(m, (x + 63, y, z), (22, 21), 70, 8, {3: 2.2, 7: 3.0, 10: 1.6}, 2.0, colors="STEELS", rust=0.35)
    put(m, [(x + 63, y, z - 3), (x + 65, y, z - 11), (x + 56, y, z - 22)], [3.6, 2.6, 0.1], "metal", "weapon", count=8, sides=8, sub=1, colors="STEELS", rust=0.35)
    m.add(edge_blade([(0, -2.8, 2.8), (6, -3.8, 3.8), (16, -3.0, 3.0), (38, 0, 0)], 2.6), "metal", (x + 74, y, z), bone="weapon", sub=0, colors="STEELS", rust=0.3, share=1.3)
    for i in range(7):
        a = math.tau * i / 7
        put(m, [(x + 50, y + 2 * math.cos(a), z + 2 * math.sin(a)), (x + 45, y + 4.4 * math.cos(a), z - 4 + 3 * math.sin(a)), (x + 41, y + 3.6 * math.cos(a), z - 15 - 3 * (i % 3))], [1.0, 1.7, 0.4], "hair", "weapon", count=7, sides=6, sub=0, colors="CRIMSONS")
    m.blood((x + 63, y, z + 28), 18, 1.0)
    m.blood((x + 104, y, z), 20, 1.0)
    m.blood((22, 2, 88), 15, 0.9)
    m.blood((23, 0, 30), 20, 0.9)
    m.blood((16, -34, 66), 11, 0.8)
    m.blood((15, 2, 122), 7, 0.6)
    m.mud = 14
    scaled(m, 1.285)


# The lord of the court

def malgrave(m):
    """Lord Malgrave drank to the health of his guests until there were none, and has not been able to stop. It runs out of him
    faster than he can pour. His last five knights tried to cork the vessel, and their swords are still in it."""
    human_bones(m, hip=(0, 13.5, 70), knee=(5, 16, 40), ankle=(-1, 16.5, 9), shoulder=(0, 33, 118), elbow=(-5, 47, 92), hand=(18, 43, 70), neck=124)
    m.bone("jaw", (7, 0, 133), "head")
    drape = [(-20, 121, 30), (-29, 106, 36), (-36, 84, 41), (-42, 58, 46), (-49, 32, 50), (-57, 14, 53), (-72, 5, 54)]
    behind = two_chains(m, drape, 18, 0.12)
    red = dict(colors="CRIMSONS", rust=0.42, tint=(0.92, 0.66, 0.68))
    gold = dict(colors="BRASSES", rust=0.12)
    black = dict(colors="IRONS", rust=0.3, tint=(0.55, 0.52, 0.6))
    velvet = dict(colors="CRIMSONS", sub=2, tint=(0.92, 0.72, 0.80))
    fire = dict(color=(1.0, 0.10, 0.03), glow=0.9)
    for side, s in sides():
        f = mirrored(side)
        iron_leg(m, side, 1.42, red, gold)
        # Flutes over the thigh, as it was the fashion
        for a in (-38, 0, 38):
            c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            put(m, [f(1 + 13 * c, 14 + 12 * v, 68), f(2.4 + 13 * c, 14.8 + 12 * v, 60), f(4 + 11 * c, 15.6 + 10.6 * v, 51)], [0.5, 1.3, 0.6], "metal", f"leg_{s}", count=7, sides=6, sub=0, **gold)

    # The vessel. It has been filled far beyond its measure.
    spine = along(["hips", "body"], [68, 86])
    trunk = [(0, 0, 60, 15, 18.5), (0, 0, 69, 18, 22), (3, 0, 80, 21, 23.5), (3, 0, 92, 21, 25), (1, 0, 105, 19.5, 29), (-1, 0, 115, 15.5, 28), (-2, 0, 121, 10, 13), (-2, 0, 124, 0, 0)]
    m.add(loft(trunk, 24), "bloated", bone=spine, sub=2, fuse="skin", colors="STRANGLED", path=[(0, 0, 60), (0, 0, 124)])
    m.press((24, 0, 94), (16, 15, 26), 13, (-1, 0, 0), "skin")
    m.add(ball(13, 12.5, 19, 16, 12), "egg", (13.5, 0, 93), bone="body", sub=2, lit=0.5, middle=(26, 0, 93), wide=22, tint=(1.0, 0.34, 0.30), detail=1.3)
    for i in range(7):
        a = math.tau * i / 7 + 0.3
        put(m, [(22, 13 * math.sin(a), 93 + 22 * math.cos(a)), (24.5, 8 * math.sin(a + 0.25), 93 + 14 * math.cos(a + 0.25)), (24.4, 3 * math.sin(a + 0.7), 93 + 5 * math.cos(a + 0.7))], [2.8, 2.0, 1.0], "flesh", "body", count=10, sides=8, sub=1)
    plate = [(1.5, 0, 76, 21.5, 24.5), (3.4, 0, 86, 24, 27), (3.4, 0, 98, 25, 31), (1.6, 0, 109, 22, 32), (-1, 0, 118, 16, 25)]
    torn = lambda a, z: abs(a if a < 180 else a - 360) < 33 - 0.45 * abs(z - 92) + 3.5 * math.sin(z * 0.7)
    shell(m, plate, 76, 117, 0, 360, "body", rows=18, columns=56, thick=1.8, gone=torn, share=1.0, **red)
    for side in (1, -1):
        # The breastplate has opened like a pair of doors
        door = []
        for i, z in enumerate((79, 86, 93, 100, 107)):
            edge = 33 - 0.45 * abs(z - 92)
            x, y, _ = on_body(plate, side * (edge + 1), z, 0.4)
            wide = (5, 10, 12, 11, 6)[i]
            door.append([(x + wide * t * 0.80 + 0.8 * math.sin(i * 2 + t * 5), y + side * wide * t * (0.32 + 0.4 * t), z + 1.5 * t * (i - 2)) for t in (0, 0.33, 0.66, 1.0)])
        m.add(sheet(door, 1.7), "metal", bone="body", sub=1, share=1.5, **red)
        rim(m, [row[-1] for row in door], 1.1, "body", **gold)
        for a, z0, z1 in ((50, 80, 112), (74, 80, 114), (100, 80, 114), (135, 82, 114)):
            put(m, [on_body(plate, side * a, z0 + (z1 - z0) * t, 1.0) for t in (0, 0.33, 0.66, 1)], [0.6, 1.4, 1.4, 0.6], "metal", "body", count=10, sides=6, sub=0, **gold)
    rim(m, [on_body(plate, a, 117.6, 0.5) for a in range(0, 360, 18)], 1.8, "body", closed=True, **gold)
    rim(m, [on_body(plate, a, 76.4, 0.8) for a in range(0, 360, 18)], 1.6, "body", closed=True, **gold)
    for k, (y, long) in enumerate(((-7, 26), (-3, 45), (1, 34), (5, 52), (8, 22))):
        put(m, [(22, y, 80), (28, y * 1.1, 76), (29, y * 1.2, 66), (28.4, y * 1.25 + math.sin(k * 2), 80 - long)], [2.2, 3.0, 2.6, 0.9], "gore" if k % 2 else "flesh", spine, count=14, sides=9, sub=1)

    # Skirts: mail, velvet with a golden hem, and plates
    m.add(skirt([(0.5, 20, 24, 74), (1, 23, 27, 60), (1.5, 26, 30, 42), (2, 27.5, 32, 28)], 9, 7, 44, 0.04, thick=1.2), "mail", bone=around_legs(70, 40, 0.85), sub=2, share=0.5)
    hem = lambda q: (np.abs(np.abs(q[:, 1]) - 12.0 - (74 - q[:, 2]) * 0.04) < 1.5) | (np.abs(q[:, 1]) < 1.6)
    for start, end, seed in ((-40, 40, 3), (150, 210, 7)):
        m.add(skirt([(1.5, 23.5, 27, 75), (2, 26, 29.5, 60), (2.5, 29.5, 32.5, 40), (3, 31.5, 34.5, 13)], seed, 17, 18, 0.05, math.radians(start), math.radians(end), 1.3), "robe", bone=around_legs(70, 38, 0.72), fade=(52, 14), pattern=hem, second="GILDED", share=1.1, **velvet)
    for side in (1, -1):
        for i in range(3):
            z = 77 - i * 9.5
            m.add(skirt([(0.5, 22.5 + i * 1.9, 27 + i * 1.8, z), (0.6, 24.8 + i * 1.9, 29.4 + i * 1.8, z - 11.5)], i, 0, 16, 0.0, math.radians(side * 90 - 46), math.radians(side * 90 + 46), 1.8), "metal", bone=around_legs(76, 46, 0.55), sub=1, **red)
            rim(m, [(0.6 + (25.3 + i * 1.9) * math.cos(a), (29.9 + i * 1.8) * math.sin(a), z - 11.2) for a in arc(10, side * 90 - 46, side * 90 + 46)], 1.1, around_legs(76, 46, 0.55), **gold)
    rim(m, [on_body(trunk, a, 74, 6) for a in range(0, 360, 18)], 2.6, "hips", "leather", closed=True, colors="STRAPS")
    links(m, [on_body(trunk, a, 71 - 5 * math.cos(math.radians(a * 2.2)), 9) for a in range(-100, 101, 20)], 2.8, "hips", colors="BRASSES", rust=0.15)
    # His cup was his brother's
    cup = (20, 29, 56)
    little_skull(m, cup, (0.7, 0.7, 0), (0.1, 0, 1), 6.2, "hips", "cup", colors="BONES")
    rim(m, [(cup[0] - 0.5 + 6.6 * math.cos(a), cup[1] - 0.5 + 6.6 * math.sin(a), cup[2] + 4.2) for a in arc(13)[:-1]], 1.5, "hips", closed=True, **gold)
    put(m, [(cup[0], cup[1], cup[2] - 7), (cup[0], cup[1], cup[2] - 12), (cup[0], cup[1], cup[2] - 15)], [2.2, 1.5, 4.2], "metal", "hips", count=7, sides=10, **gold)
    links(m, [(cup[0] - 2, cup[1] - 1, cup[2] + 6), (17, 25, 74)], 2.0, "hips", colors="BRASSES", rust=0.15)

    # Arms and shoulders like the prow of a ship
    for side, s in sides():
        f = mirrored(side)
        iron_arm(m, side, 1.38, red, gold, "palm_l" if side > 0 else "weapon")
        lames(m, side, 5, 20.5, (-1, 37, 121), (-0.3, 3.0, -6.4), 16, trim="BRASSES", squash=0.78, **red)
        for k, (base, lift, out, wide) in enumerate(((31, 30, 9, 1.0), (40, 22, 14, 0.86), (49, 13, 17, 0.72))):
            # Three rising plates, one behind the other, and a thorn in the middle of each
            fan = [[(-1 + 17 * wide * math.sin(a) * (1 - 0.25 * t), side * (base + out * t + 2 * math.cos(a)), 124 - (base - 31) * 0.75 + (lift * t) * (0.55 + 0.45 * math.cos(a)) - 7 * (1 - math.cos(a))) for a in arc(9, -78, 78)] for t in (0, 0.5, 1.0)]
            m.add(sheet(fan, 1.9), "metal", bone=f"arm_{s}", sub=1, share=1.2, **red)
            rim(m, fan[-1], 1.25, f"arm_{s}", **gold)
            put(m, [fan[0][4], fan[2][4], tuple(np.array(fan[2][4]) + (-2, side * out * 0.5, lift * 0.55))], [2.4, 2.2, 0.1], "metal", f"arm_{s}", count=8, sides=8, sub=0, **gold)
        for i in range(4):
            # Fingers end in claws
            put(m, [f(24 - i * 5, 39, 66), f(27 - i * 5, 37, 62), f(29 - i * 5, 35, 55)] if side > 0 else [f(24 - i * 5, 49, 72), f(25 - i * 5, 53, 73), f(24 - i * 5, 57, 76)], [1.9, 1.5, 0.1], "metal", "palm_l" if side > 0 else "weapon", count=6, sides=7, sub=0, **gold)

    # Black sable, stiff with what he has spilled, and the teeth of its owners
    m.add(skirt([(-3, 12, 15, 129), (-3, 20, 25, 127), (-4, 24, 35, 121), (-4, 25, 39, 113)], 6, 0, 36, 0.0, math.radians(62), math.radians(298), 5.0), "fur", bone=yoke(20, 42, 0.45), fuse="collar", colors="SOOTS", tint=(1.15, 1.0, 1.1), sub=1)
    fur_collar(m, ((14, 18, 129.5, 8, 9, 4.4, 17), (20, 27, 127, 9, 12, 5.0, 23), (24, 36, 121, 9, 16, 5.4, 27), (25, 39, 113, 7, 18, 5.2, 29)), 5, yoke(20, 42, 0.45), gap=48, colors="SOOTS", tint=(1.25, 1.08, 1.18))
    for i in range(11):
        a = math.radians(70 + i * 22)
        c, v = math.cos(a), math.sin(a)
        put(m, [(-4 + 29 * c, 43 * v, 119), (-4 + 35 * c, 49 * v, 113), (-4 + 35.5 * c, 50 * v, 104)], [2.3, 1.8, 0.1], "bone", yoke(20, 42, 0.45), count=6, sides=7, colors="IVORIES", sub=0)
    border = lambda q: np.abs(np.abs(q[:, 1]) - (32 + (121 - q[:, 2]) * 0.14)) < 2.2
    m.add(hanging(drape, 21, 15, 30, 4.4, 0.26, 1.4), "robe", bone=behind, pattern=border, second="GILDED", fade=(110, 20), share=0.8, **velvet)

    # Five swords
    for i, (angle, long, lean) in enumerate(((-64, 52, -30), (-35, 62, -24), (-5, 70, -20), (24, 60, -24), (56, 54, -30))):
        a, back = math.radians(angle), math.radians(lean)
        way = np.array((math.sin(back), math.sin(a) * math.cos(back), math.cos(a) * math.cos(back)))
        blade = frame_at((-15, math.sin(a) * 17, 116 + math.cos(a) * 4), way, (0, math.cos(a), -math.sin(a)), 1.0)
        look = (dict(colors="STEELS", rust=0.3), gold, dict(colors="STEELS", rust=0.15), gold, dict(colors="RUSTS", rust=0.6))[i]
        m.add(moved(blade, edge_blade([(-6, -4.6, 4.6), (long * 0.3, -4.5, 4.5), (long * 0.62, -4.4, 4.4)], 2.4)), "metal", bone="body", sub=0, colors="STEELS", rust=0.4, share=1.2)
        put(m, [blade((long * 0.62 + 2, 0, -12)), blade((long * 0.62, 0, -6)), blade((long * 0.63, 0, 0)), blade((long * 0.62, 0, 6)), blade((long * 0.62 + 2, 0, 12))], [2.4, 1.7, 2.3, 1.7, 2.4], "metal", "body", count=12, sides=8, **look)
        put(m, [blade((long * 0.64, 0, 0)), blade((long * 0.78, 0, 0)), blade((long * 0.90, 0, 0))], [1.7, 1.9, 1.6], "leather", "body", count=7, sides=8, colors="STRAPS", sub=1)
        m.add(ball(3.4, 3.4, 3.4, 10, 8), "metal", blade((long * 0.94, 0, 0)), bone="body", sub=1, **look)
        m.blood(blade((6, 0, 0)), 13, 1.0)

    # A face that has been drowned from within
    put(m, [(-1, 0, 120), (1.5, 0, 127), (3.5, 0, 133)], [9, 7.2, 7.0], "skin", along(["body", "head"], [121, 128]), count=8, sides=12, fuse="face", colors="LIVID", sub=2)
    head = frame_at((6.5, 0, 142), (1, 0, -0.10), (0.10, 0, 1), 1.26)
    face(m, head, "head", jaw="jaw", fuse="face", gape=0.9, eyes=(1.0, 0.16, 0.05), seed=17, colors="LIVID", tint=(1.12, 1.06, 1.0))
    for side in (1, -1):
        for k in range(3):
            put(m, [head((9.8, side * (3.2 + k * 0.7), -1.6)), head((11.0, side * (3.6 + k), -7 - 2 * k)), head((9.6, side * (4 + k * 0.8), -13 - 2 * k))], [1.2, 1.0, 0.4], "gore", "head", count=8, sides=6, sub=0)
    for k, (y, long, r) in enumerate(((-4.4, 20, 1.5), (-1.6, 31, 2.2), (1.8, 27, 2.1), (4.6, 17, 1.4))):
        put(m, [(19, y, 126), (23.5, y * 1.05, 122), (25, y * 1.15, 112), (25.5, y * 1.2, 126 - long)], [r, r * 1.3, r, r * 0.4], "gore", along(["jaw", "body"], [122, 112]), count=14, sides=8, sub=1)
    roots = [(head((7.6 * math.cos(a) - 1.5, 8.2 * math.sin(a), 6.0)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(58, 303, 11))]
    strands(m, roots, 27, "head", 36, width=3.0, wild=1.6, tint=(1.1, 1.0, 1.05))
    # The crown. It was too small, and they used nails.
    place = frame_at((5.4, 0, 150.5), (1, 0, -0.12), (0.12, 0, 1), 1.0)
    band = [[place((r * math.cos(a), r * 0.94 * math.sin(a), z)) for a in arc(33)] for z, r in ((-1, 13.4), (2.6, 13.8), (6, 14.2))]
    m.add(sheet(band, 2.0), "metal", bone="head", sub=1, share=1.5, **gold)
    for z, r in ((-1.2, 14.0), (6.2, 14.8)):
        rim(m, [place((r * math.cos(a), r * 0.94 * math.sin(a), z)) for a in arc(21)[:-1]], 1.0, "head", closed=True, **gold)
    for i in range(12):
        a = math.tau * i / 12
        long = (31, 15, 24, 15, 24, 6, 24, 15, 24, 15, 10, 15)[i]
        c, v = math.cos(a), math.sin(a)
        put(m, [place((13.4 * c, 12.6 * v, 5)), place((14.6 * c, 13.8 * v, 6 + long * 0.45)), place(((15 + long * 0.22) * c, (14.2 + long * 0.22) * v, 6 + long))], [3.1, 2.3, 0.1 if long not in (6, 10) else 1.6], "metal", "head", count=8, sides=8, flat=0.55, sub=0, share=1.3, **gold)
        if i % 2 == 0:
            m.add(ball(1.9, 1.9, 2.3, 9, 7), "eye", place((14.4 * c, 13.6 * v, 2.6)), bone="head", sub=0, share=0.6, color=(0.75, 0.02, 0.05), glow=0.35)
        if i % 3 == 1:
            put(m, [place((11 * c, 10.4 * v, 1)), place((16.5 * c, 15.6 * v, 2)), place((17.4 * c, 16.4 * v, 2.2))], [1.0, 1.0, 2.2], "metal", "head", count=5, sides=7, sub=0, **black)
    for a, long in ((12, 13), (-20, 17), (48, 12), (-62, 15), (110, 14), (-120, 16)):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [place((13 * c, 12.4 * v, -1)), place((13 * c, 12 * v, -1 - long * 0.5)), place((11.4 * c, 11 * v, -1 - long))], [1.2, 1.1, 0.4], "gore", "head", count=7, sides=6, sub=0)

    # The sword that he had made for the feast
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 30, y, z), (x - 12, y, z), (x + 9, y, z)], [2.7, 3.1, 2.8], "leather", "weapon", count=10, sides=10, sub=1, colors="CRIMSONS", tint=(0.5, 0.4, 0.45))
    for t in range(-28, 8, 5):
        rim(m, [(x + t + 1.2 * math.sin(a), y + 3.2 * math.cos(a), z + 3.2 * math.sin(a)) for a in arc(10)[:-1]], 0.6, "weapon", closed=True, **gold)
    m.add(ball(5.2, 5.2, 5.2, 12, 9), "metal", (x - 34, y, z), bone="weapon", sub=1, **gold)
    m.add(ball(3.0, 6.0, 3.0, 9, 7), "eye", (x - 34, y, z), bone="weapon", sub=0, color=(0.75, 0.02, 0.05), glow=0.35)
    for way in (1, -1):
        put(m, [(x + 11, y, z), (x + 10, y, z + 11 * way), (x + 15, y, z + 20 * way), (x + 25, y, z + 25 * way)], [4.6, 3.4, 2.7, 0.2], "metal", "weapon", count=12, sides=9, sub=1, **gold)
    little_skull(m, (x + 12, y - 2.5, z), (0.1, -1, 0), (1, 0, 0), 4.6, "weapon", "guard", colors="BONES")
    long = 104
    waves = [(long * t, -(w + 1.3 * math.sin(t * 27)), w + 1.3 * math.sin(t * 27 + 1.2)) for t, w in ((0, 7.5), (0.07, 9.5), (0.14, 9.0), (0.21, 8.8), (0.28, 8.7), (0.35, 8.7), (0.42, 8.8), (0.49, 9.0), (0.56, 9.4), (0.63, 10.0), (0.70, 11.0), (0.77, 12.2), (0.83, 12.6), (0.89, 10.6), (0.95, 6.0))]
    m.add(edge_blade([*waves, (long, 0, 0)], 4.2, 0.3, notches=((long * 0.18, 1, 3), (long * 0.45, -1, 3.6), (long * 0.66, 1, 3.2))), "metal", (x + 13, y, z), bone="weapon", sub=0, share=1.6, colors="STEELS", rust=0.35, tint=(0.66, 0.62, 0.70))
    for side in (1, -1):
        # A groove for it to run down to his hands
        put(m, [(x + 18, y + 2.0 * side, z), (x + 45, y + 2.0 * side, z + 0.8), (x + 72, y + 2.0 * side, z - 0.6), (x + 92, y + 1.8 * side, z)], [0.5, 0.9, 0.9, 0.3], "eye", "weapon", count=18, sides=6, sub=0, share=0.8, **fire)
        for i in range(6):
            u = 24 + i * 11
            put(m, [(x + u, y + 2.1 * side, z), (x + u + 3, y + 1.8 * side, z + 3.4 * (-1) ** i), (x + u + 1, y + 1.3 * side, z + 6.0 * (-1) ** i)], [1.0, 1.0, 0.2], "eye", "weapon", count=6, sides=5, sub=0, share=0.6, **fire)
    m.blood((x + 102, y, z), 34, 1.0)
    for i in range(5):
        u = x + 60 + 12 * i
        put(m, [(u, y, z - 9), (u + 1, y, z - 15), (u, y, z - 20 - 5 * (i % 2))], [1.5, 1.0, 1.4], "gore", "weapon", count=6, sides=6, sub=0)

    m.blood((22, 0, 118), 21, 1.0)
    m.blood((27, 0, 72), 22, 1.0)
    m.blood((33, 0, 22), 26, 0.95)
    m.blood((-60, 0, 10), 34, 0.9)
    m.blood((20, 42, 66), 15, 1.0)
    m.blood((20, -42, 68), 15, 1.0)
    m.blood((6, 0, 155), 13, 0.7)
    m.palette, m.mud = 80, 16
    scaled(m, 1.8, 1.6)
