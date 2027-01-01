"""The first enemies of the Red Courtyard, rebuilt to the standard of sculpted.py: the Grave Archer, the Carrion Hound and
the armour of Malgrave, who is in revenant.py. The Veteran and the Captain of the Oathbroken are in oathranks.py.

Bones keep the names and the order of courtiers.py, so that the clips, the gore and the code go on working. Everybody is built in
the size of a man and brought to the height in the game by grown.scaled().
"""

import math
import random

import numpy as np

import courtiers
from acting import unit
from anatomy import cowl, crumple, drape, tube
from brood import both, face, frame_at, hand, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, around_legs, edge_blade, limb, loft, sheet, skirt
from gallows_folk import links
from grown import arc, hanging, scaled, two_chains
from heroes import elbow, lames, little_skull, mirrored, ring_on, shell, sides, wraps, yoke
from monstrous import clump, drip, near_to, prick, skull
from oathbound import finger_bones, long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cone
from sculpted import path_points

AMBER = (1.0, 0.60, 0.10)


# The Grave Archer

def grave_archer(m):
    """Buried with his bow and with one sheet. He ran out of arrows long ago, so he has been using what was in him: his quiver is his own chest, and
    the bow is the backbone of the friend who was buried next to him."""
    human_bones(m, hip=(0, 8, 66), knee=(4, 9.5, 37), ankle=(-1, 10, 7), shoulder=(0, 17, 108), elbow=(-3, 26, 82), hand=(14, 28, 62), neck=113, weapon=False)
    m.bone("string", (2, 28, 62), "palm_l")
    m.bone("arrow", (-17, -9, 112), "body")
    shroud = [(-9, 113, 13), (-14, 105, 18), (-18, 90, 21), (-22, 70, 23), (-26, 48, 24), (-30, 26, 25)]
    behind = two_chains(m, shroud, 8, 0.12)
    for name, at, parent in (("hood1", (-14, 0, 138), "head"), ("hood2", (-25, 1, 133), "hood1")):
        m.bone(name, at, parent)
    m.chain(["hood1", "hood2"], (-33, 2, 118), 0.3, 0.8)
    dried = dict(fuse="skin", colors="SALLOW", tint=(0.86, 0.76, 0.72), sub=1)
    linen = dict(colors="HEMPS", tint=(1.16, 1.12, 1.08))
    strap = dict(colors="STRAPS", tint=(0.66, 0.58, 0.56))

    # What the worms and he himself have left of his trunk
    trunk = [(0, 0, 58, 6.5, 9.6), (0, 0, 64, 8.0, 12.0), (-0.5, 0, 71, 5.6, 8.0), (-1.5, 0, 79, 4.8, 7.0), (-1.0, 0, 88, 7.4, 11.4), (-0.6, 0, 97, 9.2, 14.2), (-0.6, 0, 105, 8.4, 15), (-0.6, 0, 110, 6.0, 9.0), (0, 0, 114, 3.6, 4.2), (0, 0, 115, 0, 0)]
    cage = [(0.2, 0, 76, 8.2, 10.4), (0.6, 0, 88, 10.6, 14.2), (0.2, 0, 98, 10.4, 15.0), (-0.6, 0, 107, 8.0, 12.0), (-0.6, 0, 112, 5, 7)]
    spine = along(["hips", "body"], [66, 80])
    m.add(loft(trunk, 18), "living", bone=spine, path=[(0, 0, 58), (0, 0, 115)], **{**dried, "sub": 2})
    for i in range(11):
        x, _, rx, _ = outline_at(trunk, 64 + i * 4.6)
        m.add(ball(2.2, 1.9, 2.0, 8, 6), "living", (x - rx - 0.8, 0, 64 + i * 4.6), bone=spine, **dried)
    m.press((9, -2, 92), (11, 13, 15), 9, (-1, 0, 0), "skin")
    m.add(ball(5.0, 8.4, 12, 12, 9), "gore", (0.6, 0, 92), bone="body", sub=1, dark=0.40)
    for i in range(7):
        z = 107 - i * 4.3
        for side in (1, -1):
            # On his right he has already been at work
            broken = side < 0 and i in (1, 2, 3, 5) or (i, side) == (4, 1)
            angles = (150, 118, 88, 58, 32, 12)[:(3, 2, 2, 3)[i % 4] if broken else 6]
            put(m, [on_body(cage, side * a, z - (100 - a) * (0.03 + 0.012 * i), 0.3) for a in angles], [1.0, 1.6, 1.55, 1.45, 1.35, 1.1][:len(angles) - 1] + [0.35 if broken else 1.1], "bone", "body", count=12 if not broken else 7, sides=7, sub=0)
    put(m, [(10.4, 0, 105), (11.6, 0, 97), (11.2, 0, 89)], [1.8, 2.0, 0.9], "bone", "body", count=7, sides=7, flat=0.8, sub=0)
    for y, long in ((-3.5, 18), (1.5, 27), (4.5, 12)):
        drip(m, (7.5, y, 80), long, 1.4, spine, long)
    both(m, [(6, 2.5, 110), (5.4, 9, 112.6), (0.5, 17, 111.4)], [1.2, 1.6, 1.9], "bone", "body", count=9, sides=7, sub=0)
    both(m, [(-8, 4, 108), (-9.6, 9.5, 104), (-8.4, 8, 95)], [1.4, 3.6, 1.2], "living", "body", count=8, sides=8, **dried)

    # Arrows stand in him as in a quiver. They were ribs, and shins, and other people's arms
    chance = random.Random(6)
    for i in range(8):
        c = math.tau * i / 8
        foot = np.array((-2 + 2.5 * math.cos(c), -4 + 4.5 * math.sin(c), 88))
        way = unit(np.array((-0.34 + 0.10 * math.cos(c), -0.26 + 0.17 * math.sin(c), 0.90)))
        long = chance.uniform(42, 52)
        put(m, [tuple(foot), tuple(foot + way * long * 0.5 + (0.6, 0, 0)), tuple(foot + way * (long - 3)), tuple(foot + way * long)], [1.3, 1.1, 1.9, 1.3], "bone", "body", count=10, sides=7, sub=0, share=1.1)
        for turn in arc(4)[:-1] if i % 2 else ():
            d = np.array((math.cos(turn), math.sin(turn), 0.0))
            put(m, [tuple(foot + way * long * 0.66 + d), tuple(foot + way * long * 0.76 + d * 3.6), tuple(foot + way * long * 0.97 + d * 2.0)], [0.5, 2.5, 0.5], "feather", "body", count=5, sides=5, flat=0.25, sub=0)
    wound = [(-6.5 + 6.4 * math.cos(c), -6.5 + 7.0 * math.sin(c), 111.5 + 1.4 * math.sin(2 * c)) for c in arc(15)]
    put(m, wound, [1.5, 2.1, 1.5, 1.9], "flesh", "body", count=26, sides=8, sub=1)
    m.blood((-7, -7, 111), 13, 1.0)

    # Legs: one still wrapped, one bare to the bone below the knee
    for side, s in sides():
        f, leg = mirrored(side), along([f"leg_{s}", f"shin_{s}"], [43, 32])
        if side > 0:
            put(m, [f(0, 7.2, 68), f(1.4, 8.4, 58), f(3, 9.2, 47), f(4.6, 9.5, 38.5), f(1.6, 9.6, 29), f(-1, 10, 18), f(-1, 10, 8)], [6.0, 5.2, 4.0, 3.9, 3.7, 2.8, 2.5], "living", leg, count=20, sides=11, **dried)
            wraps(m, f(4, 9.5, 36), f(-1, 10, 10), 4.5, 3.4, 5.4, f"shin_{s}", 1.35, "wool", **linen)
            wraps(m, f(1, 8.2, 62), f(3.4, 9.2, 46), 6.2, 5.0, 2.6, f"leg_{s}", 1.4, "wool", **linen)
            put(m, [f(-4.0, 11, 20), f(-7.5, 13, 16), f(-8, 14, 8), f(-10, 14, 3)], [1.3, 2.0, 1.8, 0.5], "wool", f"shin_{s}", count=10, sides=7, flat=0.35, sub=0, **linen)
        else:
            put(m, [f(0, 7.2, 68), f(1.4, 8.4, 58), f(3, 9.2, 47), f(3.8, 9.4, 40)], [6.0, 5.0, 3.6, 1.6], "living", leg, count=13, sides=11, **dried)
            long_bone(m, f(2.6, 9.0, 52), f(4, 9.5, 39), 2.1, f"leg_{s}", (0.2, 0, 0))
            long_bone(m, f(3.4, 9.2, 35.5), f(-1, 9.6, 8), 1.9, f"shin_{s}", (1.2, 0, 0))
            long_bone(m, f(1.4, 11.6, 34.5), f(-1.4, 11.8, 8), 1.1, f"shin_{s}", (-0.6, 0.6 * side, 0))
            put(m, [f(0, 10, 47), f(-2.4, 10.4, 37), f(-3.2, 10.4, 26), f(-2.4, 10.6, 14)], [1.0, 1.6, 2.2, 0.6], "flesh", leg, count=10, sides=8, sub=1)
        m.add(ball(2.8, 3.0, 3.3, 10, 8), "bone", f(7.0, 9.5, 37.6), bone=f"shin_{s}", sub=1)
        m.add(ball(3.4, 2.8, 3.0, 10, 7), "bone", f(-4, 10, 3.8), bone=f"foot_{s}", sub=1)
        for i in range(5):
            y = 7.4 + i * 1.5
            put(m, [f(-1, 9 + i * 0.5, 5.6), f(5, y, 4.4), f(9.5, y * 1.02, 2.6), f(14.4 - abs(i - 1) * 0.8, y * 1.05, 1.2)], [1.2, 1.0, 1.15, 0.5], "bone", f"foot_{s}", count=9, sides=6, sub=0)

    # The sheet: a skirt, a mantle and a train, and it was white
    m.add(drape([(0, 8.8, 12.4, 71), (0.6, 11.4, 14.6, 60), (1.2, 14.0, 17.2, 46), (1.8, 16.4, 19.6, 30)], 5, 9, 2.2, 64, 15, tear=15, thick=1.1, gathers=20, gather=0.5, lining=1.2), "wool", bone=around_legs(64, 36, 0.85), sub=1, share=0.9, fade=(56, 30), **linen)
    rim(m, [on_body(trunk, a, 69 - 1.6 * math.sin(math.radians(a)), 3.4) for a in range(0, 360, 24)], 1.5, "hips", "cured", closed=True, **strap)
    for i, a in enumerate((58, 80, 102)):
        x, y, z = on_body(trunk, a, 67, 5.6)
        long_bone(m, (x, y, z), (x + 0.6 - i * 0.6, y + 1.8, z - 14 - 2 * (i % 2)), 1.15, "leg_l")
    skull(m, frame_at((9.5, -12.5, 61), (0.78, -0.62, -0.10), (0, 0, 1), 0.40), "hips", fuse="trophy", seed=3, teeth=False, lower=False)
    m.add(drape([(-0.6, 7.8, 9.6, 116.5), (-0.6, 11.6, 17.6, 112), (-1.0, 14.6, 23.0, 103), (-1.4, 16.0, 25.4, 90)], 14, 10, 1.7, 60, 14, math.radians(46), math.radians(300), tear=13, thick=1.2, early=0.3, lining=0.8), "wool", bone=yoke(12, 27, 0.55), sub=1, lift=(92, 114, 0.08), **linen)
    m.add(drape([(-3, 8, 12, 113), (-4, 11, 17.5, 105), (-6, 13, 20.5, 90), (-8, 15, 22, 70), (-10, 17, 23.5, 48), (-12, 19.5, 24.5, 24)], 18, 10, 2.9, 50, 20, math.radians(104), math.radians(250), tear=24, thick=1.1, early=0.2, lining=1.0), "wool", bone=behind, sub=1, share=0.9, fade=(84, 28), **linen)
    shape, path = tube([(10.5, -3, 112), (10.6, 4, 111.5), (5.5, 10, 113.6), (-5, 10.5, 117), (-10, 0, 118), (-5, -10.5, 117), (6, -10, 114)], [2.4, 2.7, 2.6, 2.6, 2.8, 2.6, 2.5], crumple([(0.5, 0.5, 0.7)], 4, 0.5, 3.2), rows=32, columns=12)
    m.add(shape, "wool", bone="body", path=path, sub=1, share=0.7, **linen)

    # Arms. What holds a bow for three hundred years is sinew
    for side, s in sides():
        f = mirrored(side)
        put(m, [f(-1, 11, 108), f(0, 17, 108), f(-1.4, 21.4, 97), f(-3, 26, 83)], [3.6, 4.8, 3.4, 2.7], "living", f"arm_{s}", count=14, sides=10, **dried)
        long_bone(m, f(-2.6, 25.4, 81), f(13, 27, 63.5), 1.6, f"fore_{s}", (0, 0, 1.2))
        long_bone(m, f(-2.6, 27.4, 81), f(13, 29.2, 64), 1.3, f"fore_{s}", (0, 0, -1.4))
        put(m, [f(-1, 27, 79), f(3, 27.6, 74.5), f(8, 28, 69)], [1.5, 2.6, 0.8], "flesh", f"fore_{s}", count=8, sides=7, sub=1)
        m.add(ball(3.0, 2.8, 3.0, 10, 7), "bone", f(-4, 26.4, 82), bone=f"fore_{s}", sub=1)
    a, b = np.array((-3.0, 26, 82)), np.array((14.0, 28, 62))
    put(m, [tuple(a + (b - a) * t) for t in (0.34, 0.6, 0.88)], [4.8, 4.6, 3.6], "cured", "fore_l", count=7, sides=14, sub=1, colors="LEATHERS", tint=(0.72, 0.64, 0.62))
    for t in (0.40, 0.60, 0.80):
        rim(m, ring_on(tuple(a), tuple(b), t, 5.2 - 1.4 * max(0, t - 0.4), 12), 0.8, "fore_l", "cured", closed=True, **strap)
    wraps(m, (0, -18, 105), (-2.6, -25, 86), 4.9, 3.7, 4.0, "arm_r", 1.3, "wool", **linen)
    put(m, [(-3, -22, 92), (-7, -24, 86), (-8, -25, 76), (-10, -26, 68)], [1.3, 2.1, 1.8, 0.4], "wool", "arm_r", count=10, sides=7, flat=0.35, sub=0, **linen)
    finger_bones(m, (13.4, 29, 62.4), (0.9, 0.2, -0.1), "palm_l", 1, 1.05)
    hand(m, -1, (12.5, -28, 63.5), (0.72, 0.08, -0.70), paint="bone", size=1.18, fuse=None, claws=None, seed=4, curl=0.75, sub=0)

    # The bow: a backbone, bent the wrong way, with the stumps of its ribs still on it
    x, y, z = 14, 28, 62
    line = lambda way: [(x + u, y, z + v * way) for u, v in ((2.6, 2), (4.4, 9), (9.4, 23), (9.8, 40), (0.8, 57), (-13, 66))]
    for way in (1, -1):
        path = path_points(line(way), 15)
        put(m, line(way), [1.4, 1.5, 1.4, 1.1, 0.9], "flesh", "palm_l", count=18, sides=7, sub=0)
        for i, p in enumerate(path[1:], 1):
            p, before = np.array(p), np.array(path[i - 1])
            step, big = unit(p - before), 1.22 - 0.045 * i
            out = unit(np.array((step[2] * way, 0, -step[0] * way)))
            near = frame_at(tuple(p), tuple(step), tuple(out), big)
            m.add(moved(near, ball(2.0, 2.7, 2.4, 9, 7)), "bone", bone="palm_l", sub=1, share=0.9)
            put(m, [tuple(p), tuple(p + out * 3.6 * big - step * 0.8), tuple(p + out * 6.2 * big - step * 2.4)], [1.5 * big, 1.1 * big, 0.3], "bone", "palm_l", count=5, sides=6, flat=0.6, sub=0)
            if i in (4, 6, 8):
                for side in (1, -1):
                    put(m, [tuple(p), tuple(p + np.array((0, side * 4.0, 0)) + out * 1.5), tuple(p + np.array((0, side * 6.0, 0)) + out * (5 - 0.3 * i) * (1 if side > 0 else 0.4))], [1.1, 0.95, 0.3], "bone", "palm_l", count=6, sides=6, sub=0)
        put(m, [path[-1], (x - 15.5, y, z + way * 67.5), (x - 18.5, y, z + way * 66)], [1.7, 1.5, 0.4], "horn", "palm_l", count=5, sides=7, sub=0)
        for v in (13, 31, 50):
            u = float(np.interp(v, (2, 9, 23, 40, 57, 66), (2.6, 4.4, 9.4, 9.8, 0.8, -13)))
            rim(m, [(x + u + 3.2 * math.cos(c), y + 3.0 * math.sin(c), z + way * (v + 0.8 * math.sin(2 * c))) for c in arc(10)[:-1]], 0.85, "palm_l", "rope", closed=True, thick=0.8)
    put(m, [(x + 2.4, y, z - 9), (x + 2.0, y, z), (x + 2.4, y, z + 9)], [3.2, 3.0, 3.2], "cured", "palm_l", count=7, sides=10, sub=1, **strap)
    tips = [(x - 13, y, z + 65), (x - 13, y, z - 65)]
    nock = lambda p: (("string", 1.0),) if abs(p[2] - z) < 10 else (("palm_l", 1.0),)
    m.add(limb([tips[0], (x - 12, y, z), tips[-1]], [0.9] * 3, 6), "flesh", bone=nock, sub=0, tint=(1.1, 0.9, 0.85))

    # The next one. Somebody's shin, split and whetted on a gravestone
    ax, ay, az = -17, -9, 112
    put(m, [(ax, ay, az), (ax + 3, ay, az), (ax + 14, ay, az), (ax + 30, ay, az), (ax + 42, ay, az)], [1.5, 1.9, 1.15, 1.15, 1.8], "bone", "arrow", count=12, sides=8, sub=0, share=1.4)
    put(m, [(ax + 38, ay, az), (ax + 43, ay, az), (ax + 57, ay, az)], [1.4, 3.0, 0.1], "bone", "arrow", count=8, sides=6, flat=0.45, sub=0, colors="IVORIES", share=1.6)
    rim(m, [(ax + 40 + 0.4 * math.sin(2 * c), ay + 2.1 * math.cos(c), az + 2.1 * math.sin(c)) for c in arc(9)[:-1]], 0.7, "arrow", "rope", closed=True, thick=0.7)
    for turn in arc(4)[:-1]:
        c, d = math.cos(turn), math.sin(turn)
        put(m, [(ax + 3, ay + c, az + d), (ax + 6, ay + 3.8 * c, az + 3.8 * d), (ax + 13, ay + 2.2 * c, az + 2.2 * d), (ax + 17, ay + 0.8 * c, az + 0.8 * d)], [0.5, 2.4, 1.7, 0.2], "feather", "arrow", count=7, sides=5, flat=0.25, sub=0)
    m.blood((ax + 48, ay, az), 15, 1.0)

    # The skull, its jaw still tied up as they do it for the dead, and the hood
    put(m, [(0, 0, 111), (1, 0, 117), (2, 0, 122)], [3.2, 2.7, 3.0], "bone", along(["body", "head"], [110, 115]), count=6, sides=8, sub=0)
    head = frame_at((4.6, 0, 130), (1, 0, -0.10), (0.10, 0, 1), 0.92)
    skull(m, head, "head", gape=0.18, eyes=AMBER, glow=0.95, seed=11, tint=(1.06, 1.02, 0.96))
    for dx in (-2.2, 0.6):
        put(m, [head((3.4 + dx + 1.4 * math.cos(c), 8.4 * math.sin(c), -3.6 + 12.9 * math.cos(c))) for c in arc(17)], [1.5] * 3, "wool", "head", count=30, sides=7, flat=0.4, sub=0, **linen)
    edge = cowl(m, [(-1.5, 10.4, 11.0, 113, 52), (-0.8, 12.0, 11.8, 119, 50), (0.2, 13.4, 12.2, 127, 46), (0.6, 14.4, 11.8, 134, 40), (-0.4, 13.0, 9.6, 140, 30), (-4.0, 8.6, 6.2, 144.5, 12), (-8.0, 3.2, 2.6, 146.5, 0)], "wool", "head", seed=5, wrinkle=0.8, fuse="hood", lift=(118, 142, 0.10), **linen)
    put(m, edge, [1.5] * 4, "wool", "head", count=46, sides=8, sub=1, fuse="hood", **linen)
    put(m, [(-6, 0, 141), (-13, 0, 142), (-21, 0.4, 137.5), (-28, 1, 130), (-34, 2, 117)], [6.4, 5.8, 4.2, 2.8, 0.4], "wool", along(["head", "hood1", "hood2"], [-8, -17, -28], 0), count=18, sides=12, sub=1, fuse="hood", **linen)

    m.blood((10, -2, 90), 14, 1.0)
    m.blood((14, 4, 36), 17, 0.85)
    m.blood((-28, 0, 30), 19, 0.85)
    m.blood((14, -28, 60), 11, 1.0)
    m.extra = courtiers.draw_bow
    m.mud = 11
    near_to(m, 0.56, 112)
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
    """They skinned it and it got up again. It has swallowed the man who held the knife, and he has not come to an end either."""
    joints = beast_bones(m, (0, 0, 44), (0, 0, 46), (31, 0, 62), (-36, 0, 52), {"fl": ((22, 12, 50), (13, 15, 30), (23, 15.5, 6)), "bl": ((-28, 10, 48), (-17, 14, 30), (-33, 14, 6))}, (40, 0, 58), ((-52, 0, 48), (-66, 0, 47)))
    m.chain(["tail2", "tail3"], (-82, 0, 50), 0.4, 0.6)
    links_ = [(37, 5, 49), (39, 7, 41), (39, 8, 33), (39, 8, 25)]
    for i in range(3):
        m.bone(f"chain{i + 1}", links_[i], f"chain{i}" if i else "body")
    m.chain(["chain1", "chain2", "chain3"], links_[3], 0.15, 0.8)
    raw = dict(fuse="meat", tint=(0.92, 0.80, 0.80))
    sinew = dict(fuse="meat", colors="EGGS", tint=(1.0, 0.86, 0.78))
    pelt = dict(colors="PELTS", tint=(0.74, 0.66, 0.68), sub=1)
    chance = random.Random(15)

    # A bull's shoulders on a dog's legs, and hardly anything behind them
    rows = [(-45, 51, 0, 0), (-42, 52, 4.5, 5), (-34, 54, 8.0, 9), (-24, 55, 5.6, 7), (-12, 56.5, 6.4, 8.5), (0, 55, 11, 14.5), (12, 55, 13.2, 17.5), (24, 59, 12.4, 16), (33, 63, 8.0, 10), (37, 65, 0, 0)]
    wide = lambda x: [float(np.interp(x, [r[0] for r in rows], [r[k] for r in rows])) for k in (1, 2, 3)]
    def flank(x, angle, out=0.0):
        """0 is the spine, 90 the left side."""
        z, ry, rz = wide(x)
        a = math.radians(angle)
        return x, (ry + out) * math.sin(a), z + (rz + out) * math.cos(a)
    m.add(courtiers.loft_x(rows, 18), "flesh", bone="body", sub=2, path=[(-44, 0, 52), (36, 0, 60)], **raw)
    for side in (1, -1):
        f, s = mirrored(side), "l" if side > 0 else "r"
        m.press(f(0, 15, 53), (17, 11, 14), 12, (0, -side, 0), "meat")
        # Muscle by muscle, each with the white string that it pulls
        bundle = lambda points, radii, bone, **more: put(m, [f(*p) for p in points], radii, "flesh", bone, **{**dict(count=14, sides=10, sub=1), **raw, **more})
        front, rear = along([f"leg_f{s}", "body"], [48, 62]), along([f"leg_b{s}", "body"], [46, 58])
        bundle([(14, 5, 75), (20, 13.0, 64), (20, 15.6, 52), (14, 15, 34)], [1.8, 5.4, 5.6, 2.0], front)
        bundle([(26, 5, 74), (29, 12.5, 63), (26, 14.5, 51), (15, 14.6, 34)], [1.8, 4.8, 5.0, 1.8], front)
        bundle([(6, 7, 72), (10, 14.5, 62), (11, 16.4, 50), (12, 15.5, 34)], [1.4, 4.0, 4.2, 1.6], front)
        bundle([(34, 4, 62), (34, 9.5, 54), (27, 12, 46)], [1.8, 4.2, 2.0], "body")
        bundle([(-26, 4.5, 62), (-31, 11.5, 55), (-27, 14.5, 44), (-18, 14, 31)], [1.8, 6.2, 5.8, 2.0], rear)
        bundle([(-37, 4.5, 58), (-38, 10.5, 50), (-33, 13.5, 40), (-21, 14, 30)], [1.8, 5.2, 4.8, 1.6], rear)
        bundle([(-16, 5, 61), (-21, 12, 52), (-20, 14, 42), (-16, 14, 33)], [1.4, 4.2, 4.2, 1.6], rear)
        for points, bone in ((((17, 11, 70), (22.5, 16.4, 57), (19, 17.2, 46)), front), (((10, 15, 64), (14.5, 18, 54), (13.5, 17.4, 42)), front), (((-29, 10, 60), (-24, 15.5, 50), (-20, 16, 39)), rear)):
            put(m, [f(*p) for p in points], [0.4, 0.9, 0.5], "flesh", bone, count=10, sides=6, sub=0, **sinew)
    m.add(ball(13, 4.5, 11.5, 12, 9), "gore", (1, 0, 53), bone="body", sub=1, dark=0.32)
    for i in range(8):
        x = 15 - i * 4.3
        for side in (1, -1):
            short = (i, side) in ((4, 1), (6, -1))
            angles = (6, 32, 62, 94, 126, 152)[:4 if short else 6]
            put(m, [(p[0] - 3.5 * math.sin(math.radians(a)) + (4 if a > 130 else 0), p[1], p[2]) for a in angles for p in [flank(x, a * side, 1.2)]], [1.5, 2.0, 1.9, 1.8, 1.6, 0.9][:len(angles) - 1] + [0.35 if short else 0.9], "bone", "body", count=15, sides=7, sub=0, share=1.1)
    for i in range(15):
        x = 31 - i * 5.2
        z, ry, rz = wide(x)
        high = 6.0 + 8.0 * math.exp(-((x - 17) / 13) ** 2)
        m.add(ball(2.8, 3.1, 2.5, 9, 7), "bone", (x, 0, z + rz + 0.2), bone="body", sub=1)
        put(m, [(x, 0, z + rz + 1), (x - 1.8, 0, z + rz + high * 0.6), (x - 4.6, 0, z + rz + high)], [2.0, 1.4, 0.45], "bone", "body", count=6, sides=6, flat=0.6, sub=0)

    # He looks out on one side, and holds on to the ribs on the other
    inside = frame_at((0.5, 5.0, 53.5), (0.22, 0.95, 0.10), (0.35, -0.05, 1), 0.68)
    face(m, inside, "body", fuse="eaten", gape=1.0, seed=17, colors="LIVID", tint=(1.05, 0.92, 0.88))
    for dx in (2.2, -2.4):
        m.add(ball(1.0, 1.0, 1.0, 8, 6), "white", tuple(np.array(inside((7.2, dx * 1.6, -0.4)))), bone="body", sub=1, share=0.5)
    put(m, [(5, -3, 50), (2, -9, 47), (-3, -13.5, 47.5)], [2.9, 2.3, 1.9], "living", "body", count=8, sides=9, sub=1, fuse="reach", colors="LIVID")
    hand(m, -1, (-3, -13.5, 47.5), (-0.55, -0.60, 0.58), paint="living", size=1.0, bone="body", fuse="reach", seed=9, curl=0.75, spread_out=1.5, claws=None, front=(0.4, 0.3, 0.8), colors="LIVID", tint=(0.9, 0.74, 0.74))
    m.blood((-9, -18, 55), 7, 0.9)
    for i, (x, y, long) in enumerate(((8, 3, 17), (-1, -3, 25), (-8, 2, 13))):
        put(m, [(x, y, 42), (x + 1.5, y * 1.2, 35), (x - 1.5, y, 31), (x, y, 40 - long)], [2.0, 1.7, 2.1, 0.6], "flesh" if i == 1 else "gore", "body", count=11, sides=8, sub=0)

    # Legs. Nothing but rope and bone
    for k, (hip, knee, ankle) in joints.items():
        front, side = k[0] == "f", 1 if k[1] == "l" else -1
        (hx, hy, hz), (kx, ky, kz), (ax, ay, az) = hip, knee, ankle
        leg = along([f"leg_{k}", f"shin_{k}"], [kz + 4, kz - 4])
        hock = (ax - 5.5, ay, az + 14)
        put(m, [(hx, hy, hz), ((hx + kx) / 2, (hy + ky) / 2, (hz + kz) / 2), (kx, ky, kz + 1)], [5.5, 4.6, 3.4], "flesh", leg, count=10, sides=10, sub=1, **raw)
        if front:
            long_bone(m, (kx, ky, kz + 1), (ax, ay, az), 2.2, f"shin_{k}", (-1.2, 0, 0))
            put(m, [(kx + 2.5, ky, kz + 2), (kx + 4.6, ky + side, kz - 7), (ax - 1.4, ay, az + 7)], [1.6, 2.5, 0.6], "flesh", leg, count=9, sides=8, sub=1, fuse=f"calf_{k}")
            put(m, [(kx - 2.6, ky, kz), (kx + 0.5, ky, kz - 9), (ax - 3.0, ay, az + 4)], [1.2, 1.9, 0.6], "flesh", leg, count=9, sides=8, sub=1, fuse=f"calf_{k}")
        else:
            long_bone(m, (kx, ky, kz + 1), hock, 2.3, f"shin_{k}", (-0.8, 0, 0))
            long_bone(m, hock, (ax, ay, az), 1.9, f"shin_{k}", (-0.6, 0, 0))
            put(m, [(kx - 3.6, ky, kz + 3), (kx - 9, ky + side, kz - 6), (hock[0] - 1.0, ay, hock[2] + 1.5)], [1.8, 2.9, 0.7], "flesh", leg, count=9, sides=8, sub=1, fuse=f"calf_{k}")
            m.add(ball(2.6, 2.2, 2.6, 9, 7), "bone", (hock[0] - 1.0, hock[1], hock[2]), bone=f"shin_{k}", sub=1)
        m.add(ball(3.1, 2.9, 3.1, 10, 7), "bone", (kx + 1.0, ky, kz), bone=f"shin_{k}", sub=1)
        skin_ = k in ("fl", "br")
        put(m, [(ax - 2.5, ay, 4.4), (ax + 2, ay, 5.4), (ax + 6.5, ay, 4.4)], [3.1, 4.2, 3.8], "fur" if skin_ else "flesh", f"foot_{k}", count=7, sides=10, **({**pelt, "fuse": f"paw_{k}"} if skin_ else dict(fuse=f"paw_{k}", sub=1)))
        for i in range(4):
            y, far = ay + (i - 1.5) * 3.0 * side, 1.5 - abs(i - 1.5)
            put(m, [(ax + 5, y, 4.2), (ax + 8.5 + far, y + (i - 1.5) * 0.5 * side, 4.8), (ax + 11.5 + far, y + (i - 1.5) * 0.7 * side, 2.6)], [2.0, 2.2, 1.8], "fur" if skin_ else "flesh", f"foot_{k}", count=6, sides=8, **({**pelt, "fuse": f"paw_{k}"} if skin_ else dict(fuse=f"paw_{k}", sub=1)))
            prick(m, (ax + 12.5 + far, y + (i - 1.5) * 0.8 * side, 3.0), (1, 0, -0.1), 6.2, 1.4, f"foot_{k}", (0.5, 0, -2.6), colors="HORNS", share=1.1)
        m.blood((ax + 9, ay, 2), 10, 0.85 if front else 0.5)

    # The hide. It is still fast at the tail, and drags behind him like a train
    saddle = []
    for i, (x, lift) in enumerate(((-13, 1.6), (-20, 2.8), (-28, 3.4), (-36, 3.2), (-43, 2.6), (-48, 2.0))):
        row = []
        for j in range(15):
            a = -126 + 252 * j / 14
            px, py, pz = flank(max(-41, x), a, lift + 1.2)
            hip = 5.0 * math.exp(-((x + 30) / 9) ** 2) * abs(math.sin(math.radians(a))) ** 2
            rag = (4.0 if j % 2 else -5.0) if j in (0, 1, 13, 14) else 0
            row.append((x + (6 if j % 2 and i == 0 else 0) + 0.8 * math.sin(j * 2.1), py + math.copysign(hip, py), pz + rag))
        saddle.append(row)
    m.add(sheet(saddle, 1.6), "fur", bone="body", **{**pelt, "sub": 2}, path=[(0, 0, 60), (-48, 0, 50)], share=1.4, detail=0.45)
    for i in range(12):
        x, a = -15 - 30 * chance.random(), chance.uniform(-100, 100)
        p = np.array(flank(x, a, 4.4 + 4.5 * math.exp(-((x + 30) / 9) ** 2) * abs(math.sin(math.radians(a)))))
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        clump(m, p, (0, v, c), (-1, v * 0.3, -0.45 + 0.2 * c), chance.uniform(10, 15), 3.0, "body", flat=0.5, fuse="coat", **pelt)
    for side, seed in ((1, 3), (-1, 8)):
        m.add(ragged([(x, side * (15.0 + 0.05 * (x + 30)), 47 + 0.1 * x) for x in (-14, -19, -24, -29, -34, -39)], (-9, side * 4, 0), 27, seed), "fur", bone="body", **pelt, path=[(-25, 14 * side, 46), (-34, 18 * side, 18)])
        rim(m, [(x + 0.5 * math.sin(x), side * (15.2 + 0.05 * (x + 30)), 47.6 + 0.1 * x) for x in (-13, -19, -24, -29, -34, -40)], 1.2, "body", "flesh")
    train = along(["body", "tail", "tail2", "tail3"], [-38, -46, -60, -72], 0)
    grid = []
    for i, (x, z, half) in enumerate(((-40, 57, 9), (-48, 53, 10), (-57, 47, 9.5), (-66, 40, 9), (-75, 32, 8), (-84, 24, 6))):
        grid.append([(x - (5.0 * ((j * 3) % 4) / 3 if i == 5 else 0), u * half, z - 7 * abs(u) ** 1.6 + 1.2 * math.sin(3 * u + i)) for j, u in enumerate(np.linspace(-1, 1, 9))])
    m.add(sheet(grid, 1.3), "fur", bone=train, **pelt, path=[(-40, 0, 57), (-84, 0, 24)], detail=0.45, share=1.4)
    for i in range(7):
        # Somebody has tried to put it back on
        y = -13 + i * 4.3
        z, ry, rz = wide(-12)
        h = z + (rz + 2.8) * math.sqrt(max(0, 1 - (y / (ry + 8)) ** 2))
        put(m, [(-20, y, h - 0.2), (-13, y + 0.6, h + 2.2), (-6, y, h - 1.6)], [0.6, 0.85, 0.6], "rope", "body", count=7, sides=5, sub=0, thick=0.8)

    # Neck: cords from the shoulders to the skull
    neck = along(["body", "head"], [25, 38], 0)
    put(m, [(22, 0, 59), (31, 0, 63), (40, 0, 67)], [11.5, 9.2, 7.4], "flesh", neck, count=9, sides=12, sub=2, **raw)
    for i, a in enumerate((20, 62, 105, 150, 210, 255, 298, 340)):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(20, 13.0 * d, 59 + 13 * c), (31, 10.0 * d, 63.5 + 9.8 * c), (41, 6.6 * d, 67 + 6.4 * c)], [1.6, 3.1, 1.6], "flesh", neck, count=10, sides=7, sub=1, **raw)
    # The collar, and what it was tied to
    place = frame_at((30.5, 0, 62.5), (1, 0, 0.36), (-0.36, 0, 1), 1.0)
    for dx, radius in ((-3.2, 1.3), (3.2, 1.3)):
        rim(m, [place((dx, 12.0 * math.cos(c), 12.4 * math.sin(c))) for c in arc(19)[:-1]], radius, "body", closed=True, rust=0.7)
    band = [[place((dx, 11.6 * math.cos(c), 12 * math.sin(c))) for c in arc(25)] for dx in (-3.4, 0, 3.4)]
    m.add(sheet(band, 1.5), "plate", bone="body", sub=1, rust=0.55)
    for c in arc(10)[:-1]:
        d, e = math.cos(c), math.sin(c)
        put(m, [place((0, 11.5 * d, 12 * e)), place((0.8, 15 * d, 15.5 * e)), place((-0.5, 22 * d, 22.5 * e))], [2.6, 1.9, 0.1], "plate", "body", count=5, sides=7, sub=0, rust=0.3)
    for i in range(3):
        a, b = np.array(links_[i], float), np.array(links_[i + 1], float)
        for n in range(2):
            p, q = a + (b - a) * (n * 0.5), a + (b - a) * (n * 0.5 + 0.5)
            way = (q - p) / np.linalg.norm(q - p)
            across = np.array((0.0, 1.0, 0.0)) if n else np.array((1.0, 0.0, 0.0))
            put(m, [tuple((p + q) / 2 + way * 3.3 * math.cos(c) + across * 2.0 * math.sin(c)) for c in arc(9)], [0.8] * 3, "plate", f"chain{i + 1}", count=13, sides=6, sub=0, rust=0.8, share=0.7)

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
        m.add(ball(2.5, 2.2, 2.3, 10, 8), "eye", f(51.8, 6.5, 70.8), bone="head", sub=1, share=0.7, color=(1.0, 0.72, 0.10), glow=0.95)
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
    m.blood((-20, 0, 66), 13, 0.8)
    m.melt, m.mud = 4, 8
    near_to(m, 0.58)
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


def flip_y(p):
    return p[0], -p[1], p[2]
