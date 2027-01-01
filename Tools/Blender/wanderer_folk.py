"""The mini bosses of the open land. Each is one joke that stopped being funny long ago, and each can be told from every other by its
outline alone.

Sculpted with sculpted.py, like gallows_folk.py, whose tools it uses. Everything is in the size of the game.
"""

import math
import random

import numpy as np

import wanderer_acting
from brood import both, by_path, face, frame_at, hand, knot, moved, on_body, put, strands
from courtiers import human_bones
from figures import along, loft, share, skirt, smooth_step
from gallows_folk import links
from oathbound import rim, ring_at, rivets
from rpg_mesh import ball, box, cylinder


def candle(m, at, way, long, bone, lit=True, thick=1.5):
    """A stub of wax with a flame that gives light of its own."""
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    top = at + way * long
    put(m, [tuple(at), tuple(at + way * long * 0.5), tuple(top)], [thick * 1.1, thick, thick * 0.9], "wax", bone, count=6, sides=8, sub=1)
    for k in range(3):
        a = math.tau * k / 3 + long
        side = np.array([math.cos(a), math.sin(a), 0]) * thick
        put(m, [tuple(top + side * 0.8), tuple(top + side * 1.15 - (0, 0, long * 0.35)), tuple(top + side * 1.1 - (0, 0, long * (0.5 + 0.12 * k)))], [0.5, 0.6, 0.35], "wax", bone, count=5, sides=5, sub=0)
    if lit:
        put(m, [tuple(top), tuple(top + (0, 0, 1.9)), tuple(top + (0, 0, 5.6))], [0.5, 1.45, 0.1], "eye", bone, count=7, sides=7, sub=0, share=0.8, color=(1.0, 0.62, 0.18), glow=1.0)


# The Bellringer

BELL = (-35, 0, 197)


def bell_shape(x, y, top, size):
    """Cast iron and bronze: outside down to the lip and up again inside, so that one can look into it."""
    outside = [(0.0, 0), (9, 0), (15, 2), (19, 7), (22, 16), (25, 30), (28.5, 46), (34, 62), (41, 74), (46, 82), (47.5, 88)]
    inside = [(43.5, 88.5), (38, 78), (31, 64), (25.5, 46), (21, 24), (12, 9), (0.0, 7)]
    return loft([(x, y, top - down * size, r * size, r * size) for r, down in outside + inside], 24)


def bellringer(m):
    """They hung the bell on him when the tower fell, until somebody would build a new one. He rang for the dead so long that they began to
    answer. He cannot hear them: he has put candles into his ears."""
    human_bones(m, hip=(-4, 13, 62), knee=(6, 20, 36), ankle=(-3, 19, 8), shoulder=(18, 28, 124), elbow=(20, 45, 86), hand=(32, 42, 46), neck=128, weapon=False)
    m.bone("bell", BELL, "body")
    m.bone("clapper", (BELL[0], 0, 178), "bell")
    m.bone("jaw", (40, 0, 120), "head")
    for name, at, parent in (("rope1", (-30, -48, 196), "body"), ("rope2", (-30, -50, 168), "rope1"), ("rope3", (-29, -51, 140), "rope2")):
        m.bone(name, at, parent)
    m.chain(["rope1", "rope2", "rope3"], (-28, -52, 108), 0.10, 1.0)
    m.extra = wanderer_acting.ring
    look = dict(colors="SALLOW")
    flesh = dict(fuse="skin", **look)
    spine = by_path([(-4, 0, 62), (-12, 0, 84), (-8, 0, 108), (10, 0, 126), (26, 0, 130)], ["hips", "body", "head"], [0.20, 0.82])

    # The trunk: a bow under its load, with the hump where the beam has been lying all these years
    put(m, [(-4, 0, 58), (-9, 0, 72), (-12, 0, 88), (-8, 0, 106), (4, 0, 120), (16, 0, 126)], [16, 19, 22, 26, 24, 14], "hide", spine, count=18, sides=16, sub=2, **flesh)
    m.add(ball(19, 23, 17, 14, 10), "hide", (-15, 0, 116), (0, -24, 0), bone="body", sub=2, **flesh)
    m.add(ball(15, 18, 15, 14, 10), "hide", (7, 0, 84), bone=along(["hips", "body"], [72, 92]), sub=2, **flesh)
    for i in range(7):
        t = i / 6
        p = (-31 + 20 * t ** 2 - 2 * math.sin(math.pi * t), 0, 90 + 42 * t)
        m.add(ball(3.0, 2.8, 3.2, 8, 6), "hide", p, bone="body", sub=1, **flesh)
    both(m, [(14, 6, 126), (18, 17, 128), (17, 28, 126)], [3, 4, 5], "hide", "body", count=8, **flesh)
    for i in range(4):
        z = 108 - i * 6
        both(m, [(20 - i * 1.5, 5, z), (17 - i * 1.5, 14, z + 2), (6, 22, z + 5)], [1.4, 2.0, 1.4], "hide", "body", count=8, sides=6, **flesh)

    # Neck and head, pushed forward and down by the beam
    put(m, [(12, 0, 124), (24, 0, 129), (36, 0, 128)], [13, 9.5, 8.5], "hide", along(["body", "head"], [16, 28], 0), count=9, sides=12, sub=2, **flesh)
    skull = frame_at((45, 0, 128), (1, 0, -0.16), (0.16, 0, 1), 1.16)
    face(m, skull, "head", jaw="jaw", fuse="head", gape=0.42, seed=5, colors="SALLOW", eyes=(1.0, 0.72, 0.25))
    for side in (1, -1):
        # Brows like shutters, a broken nose, and the ears with their candles
        put(m, [skull((10.4, side * 1.4, 3.0)), skull((10.6, side * 4.8, 4.8)), skull((6.0, side * 8.4, 3.4))], [1.7, 2.2, 1.3], "hide", "head", count=7, fuse="head", **look)
        m.add(moved(skull, ([(x - 0.5, y + side * 10.4, z - 1) for x, y, z in ball(3.4, 1.6, 4.8, 9, 7)[0]], ball(3.4, 1.6, 4.8, 9, 7)[1])), "hide", bone="head", fuse="head", sub=1, **look)
        candle(m, skull((0.4, side * 10.2, 0)), (-0.12, side * 1.0, 0.50), 8.5, "head", thick=2.1)
        m.blood(skull((0, side * 10, -4)), 6, 0.8)
    for k in range(6):
        a = math.radians(95 + k * 34)
        root = skull((7.5 * math.cos(a) - 2, 7.6 * math.sin(a), 3.5))
        strands(m, [(root, tuple(skull.axes @ np.array([math.cos(a), math.sin(a), 0.2])))], 40 + k, "head", 19, width=1.9, wild=2.5)

    # The beam over his shoulders, the straps, and what hangs on it
    put(m, [(-32, -58, 199), (-33, -20, 203), (-33, 20, 203), (-32, 58, 199)], [5.6, 6.6, 6.6, 5.6], "wood", "body", count=10, sides=8, sub=1, tint=(1.15, 1.0, 0.9), share=1.2)
    for side in (1, -1):
        # Two posts from the hump to the beam, like the headstock of a tower
        put(m, [(-20, side * 15, 118), (-28, side * 34, 156), (-32, side * 52, 198)], [5.2, 4.8, 4.8], "wood", "body", count=8, sides=7, sub=1, tint=(1.15, 1.0, 0.9))
        rim(m, ring_at(-32.4, side * 48, 200.5, 7.4, 0.1, steps=8), 1.3, "body", closed=True, colors="IRONS")
        ring = [(-32.5 + 7.6 * math.cos(a), side * 47, 200.5 + 7.6 * math.sin(a)) for a in (math.tau * k / 10 for k in range(11))]
        put(m, ring, [1.7] * 3, "metal", "body", count=20, sides=6, sub=0, rust=0.9)
        for i in range(3):
            turn = [(-21 - i * 1.6 + 7 * math.cos(a), side * (17 + i * 4.2) + 4 * math.sin(a), 123 + i * 8 + 5.5 * math.sin(a)) for a in (math.tau * k / 9 for k in range(10))]
            put(m, turn, [1.5] * 3, "rope", "body", count=18, sides=6, thick=1.5)
        strap = [(-22, side * 15, 122), (-6, side * 21, 132), (12, side * 20, 130), (25, side * 13, 114), (23, side * 5, 97), (14, 0, 72)]
        put(m, strap, [3.3, 3.6, 3.6, 3.4, 3.2, 3.0], "leather", along(["hips", "body"], [74, 92]), count=20, sides=8, flat=0.45, sub=1, tint=(1.25, 1.1, 1.0))
        rivets(m, [(23.5, side * 15.5, 118), (26, side * 10, 106), (22.5, side * 4.5, 90)], 1.6, "body", colors="BRASSES", rust=0.2)
    # The rope he pulls, with a loop worn smooth
    swing = along(["rope1", "rope2", "rope3"], [184, 154, 124])
    put(m, [(-31, -48, 200), (-30, -49, 186), (-30, -50, 164), (-29, -51, 140), (-28, -52, 112)], [1.9] * 3, "rope", swing, count=24, sides=8, thick=1.9)
    knot(m, (-28, -52, 113), 4.0, "rope", "rope3", thick=1.6)
    for k in range(5):
        a = math.tau * k / 5
        put(m, [(-28, -52, 111), (-28 + 2.6 * math.cos(a), -52 + 2.6 * math.sin(a), 104), (-28 + 3.4 * math.cos(a), -52 + 3.4 * math.sin(a), 97)], [1.2, 1.0, 0.3], "rope", "rope3", count=5, sides=5, thick=0.8, sub=0)

    # The bell, green where the rain stood and gold where a thousand hands have touched it
    x, y, top = BELL
    size = 1.0
    m.add(bell_shape(x, y, top - 7, size), "metal", bone="bell", sub=1, share=2.0, colors="BRASSES", rust=0.0, path=None, detail=1.2)
    for down, r, thick in ((18, 23.4, 1.1), (23, 24.6, 0.8), (61, 34.6, 1.0), (66, 37.0, 1.3), (82.5, 46.8, 1.5)):
        rim(m, ring_at(x, y, top - 7 - down * size, r * size, r * size, steps=22), thick, "bell", closed=True, colors="GILDED" if down > 80 else "BRASSES", rust=0.0, share=0.7)
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        put(m, [(x + 8 * math.cos(a), y + 8 * math.sin(a), top - 8), (x + 9 * math.cos(a), y + 9 * math.sin(a), top + 2), (x, y, top + 7)], [2.3, 2.1, 2.4], "metal", "bell", count=8, sides=7, colors="BRASSES", rust=0.0)
    # A row of the faithful around it, in relief: skulls, one of them missing
    for k in range(9):
        a = math.radians(k * 40 + 12)
        if k == 6:
            continue
        r, z = 27.6, top - 46
        place = frame_at((x + r * math.cos(a), y + r * math.sin(a), z), (math.cos(a), math.sin(a), 0.12), (0, 0, 1), 0.98)
        m.add(moved(place, ball(3.2, 6.2, 7.2, 10, 8)), "metal", bone="bell", sub=1, colors="BRASSES", rust=0.0, share=0.8)
        for side in (1, -1):
            m.add(moved(place, ([(a0 + 2.1, b0 + side * 2.5, c0 + 1.0) for a0, b0, c0 in ball(1.5, 1.8, 2.1, 7, 5)[0]], ball(1.5, 1.8, 2.1, 7, 5)[1])), "gore", bone="bell", sub=0, tint=(0.2, 0.16, 0.2), share=0.5)
        m.add(moved(place, ([(a0 + 2.0, b0, c0 - 3.9) for a0, b0, c0 in ball(1.4, 2.6, 0.9, 7, 5)[0]], ball(1.4, 2.6, 0.9, 7, 5)[1])), "gore", bone="bell", sub=0, tint=(0.2, 0.16, 0.2), share=0.5)
    # The crack, and what has run out of it
    crack = [(x + r * math.cos(a), y + r * math.sin(a), z) for r, a, z in ((48, 0.95, top - 94), (43, 1.02, top - 84), (37, 0.92, top - 74), (33, 1.03, top - 62), (30.4, 0.95, top - 52))]
    put(m, crack, [2.2, 1.7, 1.5, 1.1, 0.3], "gore", "bell", count=14, sides=6, sub=0, tint=(0.35, 0.28, 0.32))
    # The clapper fell out long ago. A head on an iron does as well, and it agrees with everything.
    put(m, [(x, 0, top - 16), (x, 0, top - 50), (x, 0, top - 84)], [1.6, 1.6, 2.0], "metal", "clapper", count=8, sides=7, colors="IRONS")
    head = frame_at((x, 0, top - 98), (1, 0, -0.1), (0, 0, 1), 1.12)
    face(m, head, "clapper", fuse="clap", gape=0.6, seed=9, colors="LIVID")
    m.blood(head((8, 0, 4)), 12, 1.0)

    # Arms that carried it up the stairs: they reach almost to the ground
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [95, 79])
        put(m, [f(10, 20, 124), f(18, 29, 124), f(20, 36, 112), f(20, 42, 98), f(20, 45, 86), f(24, 46, 74), f(29, 44, 60), f(32, 42, 47)], [11, 13, 11.5, 9.6, 8.0, 9.4, 7.2, 5.2], "hide", arm, count=22, sides=12, sub=2, bloodied=(62, 40), **flesh)
        m.add(ball(7.5, 6, 9, 10, 8), "hide", f(25, 39, 106), bone=f"arm_{s}", sub=1, **flesh)
        hand(m, side, f(32, 42, 46), f(0.32, -0.05, -1), paint="hide", size=1.75, seed=3 + side, curl=0.7, bloodied=(62, 30), **look)
        rim(m, [f(*p) for p in ring_at(30, 43.4, 55, 7.0, 6.8, steps=12)], 2.0, f"fore_{s}", closed=True, rust=0.9)
        links(m, [f(33, 48, 55), f(36, 52, 47), f(34, 53, 38)], 2.0, f"fore_{s}", rust=0.9)

    # Bow legs, sackcloth, and the apron of whoever had to oil the bell
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        put(m, [f(-4, 10, 64), f(0, 15, 54), f(5, 19.6, 42), f(6, 20.4, 35), f(2, 21, 25), f(-2, 19.6, 15), f(-3, 19, 8)], [13, 12, 9.4, 8.4, 8.6, 6.0, 5.0], "hide", along([f"leg_{s}", f"shin_{s}"], [43, 29]), count=18, sides=12, sub=2, **flesh)
        put(m, [f(-10, 19, 5), f(-3, 19, 7), f(7, 20.6, 5), f(15, 22, 3)], [4.4, 5.6, 5.4, 3.8], "hide", f"foot_{s}", count=9, sub=1, **flesh)
        for i in range(5):
            y = 16.6 + i * 2.7
            put(m, [f(13, y, 3.4), f(18.4, y * 1.03, 3.0), f(21.4 - abs(i - 1) * 1.1, y * 1.05, 1.8)], [2.0, 1.8, 1.0], "hide", f"foot_{s}", count=5, sides=6, sub=1, **flesh)
        for i in range(3):
            wrap = [f(1.5 - i * 1.6 + (9.4 - i) * math.cos(a), 20.6 - 0.4 * i + (9.2 - i) * math.sin(a), 28 - i * 6 + 1.4 * math.sin(a)) for a in (math.tau * k / 10 for k in range(11))]
            put(m, wrap, [1.9] * 3, "cloth", f"shin_{s}", count=18, sides=6, flat=0.7, colors="BANDAGES", sub=0)

    def hem(p):
        t = smooth_step(62, 40, p[2]) * 0.8
        left = smooth_step(-9, 9, p[1])
        return share(("hips", 1 - t), ("leg_l", t * left), ("leg_r", t * (1 - left)))
    sack = [(-5, 20, 23, 78), (-5, 21.5, 25, 68), (-3, 22, 28, 56), (-1, 24, 31, 42), (1, 25, 32, 30)]
    m.add(skirt(sack, 21, 10, 26, 0.05, thick=1.5), "robe", bone=hem, sub=2, colors="SHROUDS", tint=(1.1, 0.95, 0.92), lift=(30, 78, 0.10))
    m.add(skirt([(-4, 22.4, 24.5, 80), (-4, 23.4, 26, 66), (-1, 25, 28.5, 50), (2, 26.5, 31, 33)], 8, 7, 12, 0.03, math.radians(-46), math.radians(46), 1.6), "robe", bone=hem, sub=2, colors="LEATHERS", tint=(1.15, 1.0, 0.95), lift=(33, 80, 0.12))
    ring = [(-5 + 23.5 * math.cos(a), 26 * math.sin(a), 78 + 1.5 * math.sin(a * 2)) for a in (math.tau * k / 16 for k in range(17))]
    put(m, ring, [2.1] * 3, "rope", "hips", count=40, sides=7, thick=2.1)
    for side, y, kind in ((1, 20, 0), (-1, 22, 1), (1, 9, 2)):
        a = math.atan2(y * side, 20)
        at = (-5 + 25.5 * math.cos(a), 28 * math.sin(a), 74)
        if kind == 0:
            # Small bells for small funerals
            m.add(loft([(at[0], at[1], z, r, r) for z, r in ((73, 0), (72.5, 2.4), (69, 3.6), (64, 4.6), (61, 6.4), (60.5, 5.4), (64, 3.0), (66, 0))], 12), "metal", bone="hips", sub=1, colors="BRASSES", rust=0.1)
        elif kind == 1:
            m.add(cylinder(3.0, 8, sides=10), "wax", (at[0], at[1], 63), (6, 8, 0), bone="hips", sub=1)
            m.add(cylinder(2.4, 9, sides=10), "wax", (at[0] + 2, at[1] + 5, 62), (-5, 6, 0), bone="hips", sub=1)
        else:
            put(m, [(at[0], at[1], 76), (at[0] + 2, at[1], 68), (at[0] + 1, at[1], 60)], [0.9, 0.8, 0.9], "metal", "hips", count=5, sides=6, rust=0.3)
    m.blood((27, 0, 99), 9, 0.9)
    m.blood((24, 6, 52), 18, 0.9)
    m.blood((26, -4, 72), 11, 0.7)
    m.blood((32, 42, 36), 12, 0.9)
    m.blood((32, -42, 36), 12, 1.0)
    m.blood((x + 24, 36, top - 97), 8, 0.7)
    m.grain, m.palette, m.mud = 1.15, 60, 12


# The Tax Collector

def coin(m, at, way, radius, bone, **options):
    """A coin that faces `way`."""
    place = frame_at(at, way, (0.1, 0.2, 1), 1.0)
    flat = cylinder(radius, 0.9, sides=12)
    m.add(moved(place, ([(z - 0.45, x, y) for x, y, z in flat[0]], flat[1])), "metal", bone=bone, sub=0, colors="GILDED", rust=0.0, share=0.45, **options)


def strongbox(m, place, bone):
    """Iron bands, a lid that does not quite close, and what shines out of it. The hinges have learned to bite."""
    k = place.size
    at = lambda shape, x, y, z: moved(place, ([(a + x, b + y, c + z) for a, b, c in shape[0]], shape[1]))
    m.add(at(box(25, 19, 13, 0.06), 0, 0, -9), "wood", bone=bone, sub=0, bevel=0.7, tint=(0.75, 0.6, 0.55), share=1.3)
    lid = loft([(-12.5, 0, 0, 0, 0)], 4) if False else box(26, 20, 6, 0.10)
    m.add(at(lid, 0, 0, 2.5), "wood", bone=bone, sub=0, bevel=0.9, tint=(0.75, 0.6, 0.55), share=1.1)
    m.add(at(box(23, 17, 2.2, 0.05), 0.6, 0, -1.6), "eye", bone=bone, sub=0, share=0.7, color=(1.0, 0.74, 0.22), glow=0.95)
    for y in (-7, 7):
        m.add(at(box(27.4, 2.8, 20, 0.08), 0, y, -5), "metal", bone=bone, sub=0, rust=0.5, share=0.8)
    for x in (-12.4, 12.4):
        m.add(at(box(2.4, 21, 19.4, 0.08), x, 0, -5), "metal", bone=bone, sub=0, rust=0.5, share=0.6)
    for side in (1, -1):
        for i in range(5):
            # Teeth, from above and below
            y = side * (1.6 + i * 1.5) if i < 3 else side * (9.2 - (i - 3) * 1.2)
            put(m, [place((13.2, y, 0.4)), place((14.4, y, -1.4)), place((13.8, y, -3.4))], [0.8 * k, 0.7 * k, 0.1 * k], "bone", bone, count=4, sides=5, sub=0, share=0.9)
    m.add(at(box(2.6, 6.5, 7, 0.1), 13.6, 0, -8), "metal", bone=bone, sub=0, colors="BRASSES", rust=0.1)
    put(m, [place((15.0, 0, -6.8)), place((15.3, 0, -9.6))], [1.0 * k, 0.6 * k], "gore", bone, count=3, sides=6, sub=0, tint=(0.15, 0.12, 0.15))
    ring = [place((0, 3.6 * math.cos(a), 8.0 + 3.6 * math.sin(a))) for a in (math.tau * i / 10 for i in range(11))]
    put(m, ring, [1.1 * k] * 3, "metal", bone, count=16, sides=6, sub=0, rust=0.6)


def tax_collector(m):
    """He collected from the living until there were none left. The dead pay as well: everyone is buried with two coins. He has kept his own,
    where they were put, and sees nothing else through them."""
    human_bones(m, hip=(0, 9, 52), knee=(4, 11, 30), ankle=(-1, 11, 7), shoulder=(0, 24, 102), elbow=(-4, 39, 80), hand=(18, 36, 62), neck=112, weapon=False)
    m.bone("jaw", (9, 0, 120), "head")
    m.bone("hat", (1, 0, 136), "head")
    m.bone("sack", (-20, 0, 104), "body")
    for name, at, parent in (("link1", (20, -36, 54), "palm_r"), ("link2", (20, -36, 42), "link1"), ("box", (20, -36, 30), "link2")):
        m.bone(name, at, parent)
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"tail_{s}1", (-18, 10 * side, 62), "hips")
        m.bone(f"tail_{s}2", (-22, 11 * side, 40), f"tail_{s}1")
        m.chain([f"tail_{s}1", f"tail_{s}2"], (-25, 12 * side, 16), 0.10, 1.1, behind=3)
    m.chain(["sack"], (-36, 0, 74), 0.5, 0.6, behind=2)
    m.extra = wanderer_acting.carry
    spine = along(["hips", "body"], [56, 84])
    skin = dict(colors="SALLOW")

    # An egg in a waistcoat. One button has given up, and what is behind it follows.
    egg = [(0, 0, 44, 11, 12), (2, 0, 50, 20, 21), (6, 0, 60, 28, 29), (8.5, 0, 72, 32, 33), (7, 0, 84, 30, 32), (3, 0, 95, 23, 27), (0, 0, 104, 16, 22), (0, 0, 110, 10, 12), (0, 0, 114, 0, 0)]
    trim = lambda q: (np.abs(q[:, 1]) < 1.3) | (np.abs(np.sin(q[:, 2] * 0.42)) < 0.14)
    m.add(loft(egg, 20), "robe", bone=spine, sub=2, colors="OCHRES", tint=(0.72, 0.66, 0.6), pattern=trim, second="GILDED", lift=(50, 105, 0.12), detail=0.22)
    for i, z in enumerate((54, 62, 70, 78, 86, 94)):
        x, _, rx = np.interp(z, [s[2] for s in egg], [s[0] for s in egg]), 0, np.interp(z, [s[2] for s in egg], [s[3] for s in egg])
        if i != 2:
            coin(m, (x + rx + 0.3, 0, z), (1, 0, (72 - z) * -0.02), 1.9, spine)
    m.add(ball(3.2, 5.0, 4.6, 12, 9), "hide", (39.2, 0, 70), bone=spine, sub=2, **skin)
    m.add(ball(1.0, 0.9, 0.9, 6, 5), "gore", (42.3, 0, 69.6), bone=spine, sub=0, tint=(0.3, 0.25, 0.3))

    # The coat, cut for somebody who was thinner, with coins sewn to its edges
    edge = lambda q: (np.abs(np.arctan2(q[:, 1], q[:, 0] - 4)) < 0.86) | (q[:, 2] < 24) | ((q[:, 2] > 104) & (q[:, 0] > -4))
    coat_bone = lambda p: share(("body", smooth_step(58, 84, p[2])), ("hips", 1 - smooth_step(58, 84, p[2]))) if p[2] > 56 else \
        share(("hips", smooth_step(40, 56, p[2])), (f"tail_{'l' if p[1] > 0 else 'r'}1", (1 - smooth_step(40, 56, p[2])) * smooth_step(20, 42, p[2])), (f"tail_{'l' if p[1] > 0 else 'r'}2", 1 - smooth_step(20, 42, p[2])))
    m.add(skirt([(-1, 13, 17, 111), (0, 19, 25, 104), (3, 27, 31, 94), (5, 33, 36, 82), (5.5, 35, 37.5, 70), (3, 33, 35, 58)], 5, 0, 30, 0.01, math.radians(44), math.radians(316), 2.2), "robe", bone=spine, sub=2, colors="CRIMSONS", pattern=edge, second="GILDED", lift=(50, 112, 0.12), share=1.2)
    for side in (1, -1):
        a0, a1 = (100, 178) if side > 0 else (182, 260)
        m.add(skirt([(3, 33.6, 35.6, 60), (-1, 31, 32, 44), (-5, 27, 29, 28), (-7, 23, 26, 13)], 7 + side, 6, 12, 0.05, math.radians(a0), math.radians(a1), 1.8), "robe", bone=coat_bone, sub=2, colors="CRIMSONS", pattern=edge, second="GILDED", fade=(60, 10), share=0.9)
    rng = random.Random(8)
    for i in range(9):
        for side in (1, -1):
            z = 104 - i * 5.4
            x, rx, ry = (float(np.interp(z, [58, 70, 82, 94, 104, 111], v)) for v in ([3, 5.5, 5, 3, 0, -1], [33, 35, 33, 27, 19, 13], [35, 37.5, 36, 31, 25, 17]))
            a = math.radians(47 * side)
            coin(m, (x + (rx + 1.6) * math.cos(a), (ry + 1.6) * math.sin(a), z), (math.cos(a), math.sin(a), rng.uniform(-0.3, 0.3)), 2.3, spine)
    # A cravat that was white before lunch
    for i, (y, long) in enumerate(((-3, 15), (2.6, 20), (0, 9))):
        put(m, [(10, y * 0.4, 110), (17 + i, y, 104), (24, y * 1.4, 109 - long)], [3.0, 4.2, 3.2], "cloth", "body", count=7, sides=8, flat=0.5, sub=1, colors="BANDAGES")

    # A head that has come to rest in its own chins
    head = frame_at((8, 0, 126), (1, 0, -0.06), (0.06, 0, 1), 1.10)
    face(m, head, "head", jaw="jaw", gape=0.55, seed=12, fuse="head", **skin)
    for z, r, x in ((-11, 9.0, 1.5), (-15, 11.5, -0.5), (-18.5, 13.0, -2.5)):
        put(m, [head((x + r * math.cos(a), r * 1.0 * math.sin(a), z)) for a in (math.radians(d) for d in range(-110, 111, 22))], [2.4, 3.9, 2.4], "hide", along(["body", "head"], [108, 116]), count=18, sides=8, fuse="head", sub=1, **skin)
    for side in (1, -1):
        m.add(moved(head, ([(x + 5.0, y + side * 6.6, z - 5.4) for x, y, z in ball(5.0, 4.4, 5.0, 10, 8)[0]], ball(5.0, 4.4, 5.0, 10, 8)[1])), "hide", bone="head", fuse="head", sub=1, **skin)
        # The coins on his eyes
        flat = cylinder(3.7, 1.3, sides=14)
        place = frame_at(head((9.4, side * 4.1, 0.2)), (1, side * 0.22, 0.02), (0, 0, 1), 1.1)
        m.add(moved(place, ([(z - 0.6, x, y) for x, y, z in flat[0]], flat[1])), "eye", bone="head", sub=0, share=0.8, color=(1.0, 0.72, 0.20), glow=0.72)
        rim(m, [place((0.8, 3.5 * math.cos(a), 3.5 * math.sin(a))) for a in (math.tau * i / 12 for i in range(12))], 0.55, "head", closed=True, colors="GILDED", rust=0.0)
        # A wig in rolls, as they wore them at court
        for i in range(3):
            z = 2.5 - i * 5.0
            put(m, [head((4 - i * 0.5, side * (9.8 + i * 0.5), z)), head((-5, side * (10.8 + i * 0.5), z - 0.4)), head((-12, side * (8 + i * 0.3), z - 1))], [2.3, 2.9, 2.2], "hair", "head", count=9, sides=8, sub=1, colors="LINEN", tint=(1.35, 1.3, 1.25))
    m.add(moved(head, ([(x - 3.5, y, z + 3.5) for x, y, z in ball(9.8, 10.2, 8.4, 14, 9)[0]], ball(9.8, 10.2, 8.4, 14, 9)[1])), "hair", bone="head", sub=1, colors="LINEN", tint=(1.35, 1.3, 1.25))
    put(m, [head((-11, 0, 0)), head((-16, 0, -8)), head((-17, 1, -20)), head((-15, 2, -29))], [3.8, 4.2, 3.2, 0.8], "hair", "head", count=12, sides=8, sub=1, colors="LINEN", tint=(1.35, 1.3, 1.25))
    # A bulbous nose, and a quill behind the ear with fresh ink on it. It is not ink.
    m.add(moved(head, ([(x + 12.6, y, z - 3.4) for x, y, z in ball(2.9, 2.7, 2.6, 9, 7)[0]], ball(2.9, 2.7, 2.6, 9, 7)[1])), "hide", bone="head", fuse="head", sub=1, **skin)
    put(m, [head((9, -11.5, 1)), head((-2, -12.6, 6)), head((-14, -14, 14)), head((-22, -15, 23))], [0.4, 0.8, 3.0, 0.4], "feather", "head", count=12, sides=6, flat=0.25, sub=0, tint=(4.0, 3.8, 3.6))

    # The hat: as tall as his office. A bill is tucked into the band, and it is for you.
    tall = [(0, 0, 133, 11.5, 11.5), (-0.5, 0, 140, 10.8, 10.8), (-2, 0, 150, 10.2, 10.2), (-4.5, 0, 160, 10.6, 10.6), (-7, 0, 170, 12.0, 12.0), (-7.6, 0, 172, 11, 11), (-7.6, 0, 171, 0, 0)]
    m.add(loft(tall, 16), "robe", bone="hat", sub=1, colors="SOOTS", tint=(0.85, 0.72, 0.84), detail=0.12)
    brim = [(1, 0, 134, 11, 11), (1, 0, 133.2, 19, 20), (1, 0, 134.6, 20.5, 21.5), (1, 0, 135.8, 19, 20), (1, 0, 136.2, 11, 11)]
    m.add(loft(brim, 20), "robe", bone="hat", sub=1, colors="SOOTS", tint=(0.9, 0.78, 0.9), detail=0.12)
    band = [(-0.6 + 11.6 * math.cos(a), 11.6 * math.sin(a), 139.5) for a in (math.tau * i / 16 for i in range(17))]
    put(m, band, [1.7] * 3, "metal", "hat", count=32, sides=6, sub=0, colors="GILDED", rust=0.0)
    m.add(box(0.5, 10, 14, 0.05), "cloth", (11.5, 4.5, 146), (8, -12, 14), bone="hat", sub=0, colors="BANDAGES", tint=(1.1, 1.05, 0.95))
    m.add(box(0.5, 6, 1.4, 0.05), "gore", (12.0, 4.5, 148), (8, -12, 14), bone="hat", sub=0)
    m.add(box(0.5, 5, 1.4, 0.05), "gore", (12.3, 4.7, 144), (8, -12, 14), bone="hat", sub=0)

    # Arms with cuffs. The rings are from those who could not pay otherwise, and so are some of the fingers.
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [88, 76])
        put(m, [f(-1, 17, 105), f(-1, 25, 103), f(-2.6, 32, 94), f(-4, 38.6, 82), f(0, 39.4, 76), f(8, 38, 70), f(13, 37, 66)], [10, 11, 9.6, 8.0, 7.8, 7.2, 8.0], "robe", arm, count=18, sides=12, sub=2, colors="CRIMSONS", lift=(60, 105, 0.12))
        cuff = ring_at(0, 0, 0, 1, 1, steps=14)
        place = frame_at(f(13.5, 37, 65.7), (1, -0.18 * side, -0.72), (0, 0, 1), 1)
        put(m, [place((1, 8.6 * math.cos(a), 8.6 * math.sin(a))) for a in (math.tau * i / 14 for i in range(15))], [1.9] * 3, "metal", f"fore_{s}", count=28, sides=6, sub=0, colors="GILDED", rust=0.0)
        put(m, [f(13, 37, 66), f(19, 36, 60.5)], [6.6, 5.6], "cloth", f"fore_{s}", count=4, sides=10, sub=1, colors="BANDAGES")
        hand(m, side, f(18, 36, 62), f(0.72, -0.1, -0.7), paint="hide", size=1.12, seed=14 + side, curl=0.8, claws=None, **skin)
        for i in range(3):
            a = place((13.5 - i * 0.4, -side * 1 + 2.6 * (i - 1), 3))
            m.add(ball(1.6, 1.6, 1.6, 7, 5), "eye", a, bone=f"palm_{s}", sub=0, share=0.4, color=((0.9, 0.08, 0.10), (0.15, 0.75, 0.35), (1.0, 0.72, 0.2))[i], glow=0.35)

    # The strongbox on its chain
    hang = along(["link1", "link2", "box"], [50, 40, 31])
    links(m, [(20, -36, 60), (20, -36, 46), (20, -36, 33)], 2.3, hang, rust=0.5)
    strongbox(m, frame_at((20, -36, 23), (1, 0, 0), (0, 0, 1), 1.0), "box")

    # The ledger, chained to him so that nobody can lose it
    book = frame_at((24, 30, 69), (0.55, -0.55, 0.62), (-0.5, 0.35, 0.79), 1.0)
    for shape, x, paint, more in ((box(1.5, 25, 31, 0.05), 3.3, "leather", dict(tint=(1.5, 0.75, 0.65))), (box(1.5, 25, 31, 0.05), -3.3, "leather", dict(tint=(1.5, 0.75, 0.65))), (box(5.4, 23.4, 29, 0.03), 0, "cloth", dict(colors="BANDAGES"))):
        m.add(moved(book, ([(a + x, b, c) for a, b, c in shape[0]], shape[1])), paint, bone="palm_l", sub=0, bevel=0.4, **more)
    for y in (-9.5, 9.5):
        for z in (-12.5, 12.5):
            m.add(moved(book, ([(a + 3.6, b + y, c + z) for a, b, c in box(2.0, 5.4, 5.4, 0.1)[0]], box(2.0, 5.4, 5.4, 0.1)[1])), "metal", bone="palm_l", sub=0, colors="GILDED", rust=0.0, share=0.6)
    coin(m, book((4.6, 0, 0)), tuple(book.axes[:, 0]), 4.4, "palm_l")
    links(m, [book((0, 11, -14)), (22, 34, 50), (16, 31, 46), (8, 33, 56)], 1.5, "hips", rust=0.2, colors="BRASSES")

    # Stilts in silk stockings under all that
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        leg = along([f"leg_{s}", f"shin_{s}"], [37, 25])
        put(m, [f(0, 8, 54), f(1, 9.4, 46), f(3, 10.6, 37), f(4.4, 11, 30)], [10.5, 9.4, 7.4, 6.0], "robe", leg, count=10, sides=12, sub=1, colors="SOOTS", tint=(1.3, 1.15, 1.2))
        put(m, [f(4.2, 11, 31), f(2.0, 11.2, 23), f(-0.6, 11, 15), f(-1, 11, 7)], [4.9, 4.9, 3.5, 3.1], "cloth", f"shin_{s}", count=12, sides=10, sub=1, colors="BANDAGES")
        knot(m, f(4, 17, 30), 1.9, "cloth", f"shin_{s}", colors="CRIMSONS")
        put(m, [f(-5, 11, 4.4), f(0, 11.2, 5.4), f(7, 11.8, 4.2), f(13, 12.3, 3.4), f(18, 12.6, 5.6)], [3.6, 4.4, 4.2, 3.4, 1.2], "leather", f"foot_{s}", count=13, sides=10, sub=1, tint=(0.75, 0.62, 0.62))
        m.add(box(3.2, 3.6, 4.6, 0.1), "leather", f(-5, 11, 1.8), bone=f"foot_{s}", sub=0, tint=(0.7, 0.35, 0.35))
        m.add(box(1.4, 6, 5, 0.1), "metal", f(6.6, 11.8, 8.2), (0, -62, 0), bone=f"foot_{s}", sub=0, colors="GILDED", rust=0.0)

    # The sack. It has a hole, and what it loses he has already counted.
    m.add(ball(21, 25, 27, 16, 12), "robe", (-37, 0, 84), (0, 12, 0), bone="sack", sub=2, colors="STRAPS", tint=(0.95, 0.85, 0.75), detail=0.7, path=[(-28, 0, 112), (-42, 0, 58)])
    put(m, [(-33, 0, 106), (-27, 0, 114), (-25, 0, 121)], [10, 5, 9], "cloth", "sack", count=8, sides=12, sub=1, colors="STRAPS", tint=(0.95, 0.85, 0.75))
    put(m, [(-28 + 6 * math.cos(a), 6.4 * math.sin(a), 113) for a in (math.tau * i / 10 for i in range(11))], [1.3] * 3, "rope", "sack", count=18, sides=6, thick=1.3)
    for i in range(20):
        a, b = rng.uniform(0, math.tau), rng.uniform(0.15, 1.1)
        coin(m, (-25 + 8 * b * math.cos(a), 8 * b * math.sin(a), 122.5 + rng.uniform(-1, 2)), (rng.uniform(-1, 1), rng.uniform(-1, 1), 1.3), 2.5, "sack")
    for i in range(7):
        coin(m, (-40 - 4 * math.sin(i), 16 + 5 * math.cos(i * 2.2), 62 - i * 1.2), (rng.uniform(-1, 1), 1, rng.uniform(-1, 1)), 2.4, "sack")
    hand(m, 1, (-31, 9, 119), (0.1, 0.9, 0.5), paint="hide", size=1.05, seed=3, curl=0.9, claws=None, fuse=None, bone="sack", colors="LIVID")
    # Two who did not want to let go of theirs
    for y, z, seed in ((24, 52, 4), (-27, 54, 9)):
        hand(m, 1 if y > 0 else -1, (21, y, z), (0.25, 0.1 if y > 0 else -0.1, -1), paint="hide", size=1.0, seed=seed, curl=1.0, claws=None, fuse=None, bone="hips", colors="STRANGLED")
        put(m, [(18, y * 0.96, z + 9), (21, y, z + 3), (21, y, z)], [0.8, 2.6, 2.5], "gore", "hips", count=6, sides=7, sub=0)
        m.blood((22, y, z + 2), 7, 1.0)
    m.blood((26, 0, 104), 10, 0.8)
    m.blood(head((11, 0, -12)), 7, 0.9)
    m.blood((20, -36, 18), 12, 0.7)
    m.palette = 64


def thing_bones(m, high):
    """The first bones that every character needs, for things that have none."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, high * 0.3), "root")
    m.bone("body", (0, 0, high * 0.35), "hips")
    m.bone("head", (0, 0, high * 0.8), "body")


def thrown_box(m):
    """The strongbox of the Tax Collector while it is not in his hand."""
    thing_bones(m, 30)
    strongbox(m, frame_at((0, 0, 17), (1, 0, 0), (0, 0, 1), 1.0), "body")
    m.blood((12, 0, 6), 12, 0.8)
    m.palette = 40


# The Newlyweds

def noosed(m, neck, bone, thick=1.7):
    """The rope that did it, still in its groove, and the knot behind the ear from which it goes on to the other one."""
    x, y, z = neck
    put(m, [(x + 6.2 * math.cos(a), y + 6.2 * math.sin(a), z + 1.0 * math.cos(a)) for a in (math.tau * k / 12 for k in range(13))], [thick] * 3, "rope", bone, count=26, sides=8, thick=thick)
    knot(m, (x - 5.6, y + 3.4, z + 1), 3.2, "rope", bone, thick=1.4)
    for k in range(4):
        a = math.tau * k / 4
        put(m, [(x - 6, y + 4, z), (x - 9 + 1.6 * math.cos(a), y + 5 + 1.6 * math.sin(a), z - 7), (x - 9 + 2.6 * math.cos(a), y + 5 + 2.6 * math.sin(a), z - 13)], [0.9, 0.7, 0.25], "rope", bone, count=6, sides=5, thick=0.6, sub=0)


def rose(m, at, size, bone, colors="EMBERS"):
    """Petals around a heart. They have kept longer than she has."""
    for i in range(7):
        a, r = i * 2.4, size * (0.15 + 0.11 * i)
        m.add(ball(size * 0.42, size * 0.5, size * 0.34, 7, 5), "robe", (at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + size * 0.25 - r * 0.3), (i * 20, i * 30, i * 50), bone=bone, sub=0, colors=colors, share=0.6)


def bride(m):
    """It was to be forever, and the judge took them at their word. The dress was borrowed. She has not given it back, and by now it would
    not come off in one piece."""
    human_bones(m, hip=(0, 8, 70), knee=(4, 9, 38), ankle=(-1, 9, 8), shoulder=(0, 14, 110), elbow=(-3, 22, 84), hand=(12, 27, 60), neck=116, weapon=False)
    m.bone("jaw", (8, 0, 125), "head")
    chains = {"veil": ((-9, 0, 136), (-17, 0, 108), (-24, 0, 78), (-30, 0, 46)), "train": ((-16, 0, 66), (-26, 0, 42), (-44, 0, 16))}
    for name, points in chains.items():
        for i, at in enumerate(points):
            m.bone(f"{name}{i + 1}", at, ("head" if name == "veil" else "hips") if i == 0 else f"{name}{i}")
    m.chain([f"veil{i + 1}" for i in range(4)], (-35, 0, 16), 0.07, 1.5, behind=-3)
    m.chain([f"train{i + 1}" for i in range(3)], (-68, 0, 5), 0.14, 1.0, behind=2)
    for i in range(6):
        a = math.radians(-125 + i * 50)
        m.bone(f"hem{i}", (11 * math.cos(a), 12 * math.sin(a), 58), "hips")
        m.chain([f"hem{i}"], (29 * math.cos(a), 30 * math.sin(a), 8), 0.22, 1.0)
    look = dict(colors="PORCELAIN")
    skin = dict(fuse="skin", **look)
    spine = along(["hips", "body"], [68, 82])
    gown = dict(colors="IVORIES", tint=(1.12, 1.08, 1.05))

    # The bodice, laced too tightly for somebody who still had to breathe
    trunk = [(0, 0, 62, 11, 14), (0, 0, 70, 10.5, 13.5), (0.4, 0, 78, 7.6, 9.6), (1.0, 0, 88, 8.6, 11.2), (1.4, 0, 97, 9.6, 13), (0.2, 0, 104, 8.2, 13.4), (0, 0, 109, 5.6, 9), (0.4, 0, 113, 3.8, 4.2), (0.4, 0, 114, 0, 0)]
    m.add(loft([row for row in trunk if row[2] <= 104] + [(0.2, 0, 105, 0, 0)], 18), "robe", bone=spine, sub=2, lift=(62, 106, 0.12), detail=0.35, **gown)
    m.add(loft([(0.2, 0, 98, 8.6, 12.6), (0, 0, 104, 7.8, 13), (0, 0, 109, 5.4, 9), (0.4, 0, 113, 3.7, 4.2), (0.4, 0, 114, 0, 0)], 16), "skin", bone="body", sub=2, **skin)
    for side in (1, -1):
        m.add(ball(4.6, 4.8, 4.4, 10, 8), "robe", (8.0, side * 5.0, 96), bone="body", sub=1, **gown)
    for i in range(6):
        z = 74 + i * 4.2
        put(m, [on_body(trunk, -24 + i, z, 0.6), on_body(trunk, 0, z + 2.2, 1.0), on_body(trunk, 24 - i, z, 0.6)], [0.6] * 3, "rope", spine, count=6, sides=5, thick=0.5, sub=0)
    put(m, [on_body(trunk, a, 102.6, 0.8) for a in range(-90, 91, 20)], [1.5] * 3, "cloth", "body", count=22, sides=6, sub=0, colors="BANDAGES")
    # What was sewn into her chest afterwards: the other half of a locket, and a cut that nobody had asked for
    m.gash([(9, -7, 103), (10, -1, 99), (9.6, 4, 94)], 1.4, 1.2, stitches=2.4, only="skin")

    # The skirt: wide, torn and stiff with mud, with a hem that has soaked up every road from the gallows
    def hem(p):
        t = smooth_step(60, 30, p[2])
        a = math.degrees(math.atan2(p[1], p[0]))
        pairs = [("hips", 1 - t)]
        for i in range(6):
            away = abs((a - (-125 + i * 50) + 180) % 360 - 180)
            pairs.append((f"hem{i}", t * max(0.0, 1 - away / 62)))
        if sum(w for _, w in pairs[1:]) < 1e-3:
            pairs.append(("hips", t + 1e-3))
        return share(*pairs)
    bell = [(0, 10.6, 13.6, 71), (0, 15, 17.5, 63), (0, 20, 22, 50), (0, 25, 27, 35), (0, 30, 32, 19), (0, 33, 35, 5)]
    m.add(skirt(bell, 31, 9, 44, 0.085, thick=1.6), "robe", bone=hem, sub=2, fade=(40, 2), share=1.5, **gown)
    over = [(0, 12, 15, 72), (0, 17, 19.6, 62), (0, 22.5, 25, 48), (0, 27, 30, 33)]
    m.add(skirt(over, 12, 13, 30, 0.07, math.radians(38), math.radians(322), 1.4), "robe", bone=hem, sub=2, colors="CRIMSONS", tint=(0.9, 0.85, 0.9), share=0.9)
    sash = [on_body(trunk, a, 71 + 1.2 * math.sin(math.radians(a)), 1.4) for a in range(0, 361, 24)]
    put(m, sash, [2.4] * 3, "robe", "hips", count=36, sides=7, colors="CRIMSONS", sub=1)
    # The train, which the dogs have been at
    rows = [[(x, y * wide, z + 1.5 * math.sin(y * 2.2 + k)) for y in np.linspace(-1, 1, 11)] for k, (x, z, wide) in enumerate(((-14, 64, 9), (-24, 44, 15), (-36, 24, 19), (-50, 10, 23), (-64, 5, 25), (-76, 4, 22)))]
    from figures import sheet
    m.add(sheet(rows, 1.3), "robe", bone=by_path([(-14, 0, 64), (-26, 0, 42), (-44, 0, 16), (-68, 0, 5)], ["train1", "train2", "train3"], [0.33, 0.68]), sub=2, fade=(50, 2), **gown)

    # A neck that is longer than it was, and a head that does not know where to lie
    neck = [(0.2, 0, 109), (0.8, -0.4, 116), (2, -1.6, 122), (4, -4, 128), (5.5, -6, 132)]
    put(m, neck, [5.2, 3.5, 3.0, 3.1, 3.8], "skin", along(["body", "head"], [110, 117]), count=12, sides=10, sub=2, **skin)
    noosed(m, (1.6, -1.0, 119), "head")
    head = frame_at((9, -11, 139), (1, -0.06, -0.12), (0.10, -0.50, 0.86), 0.96)
    face(m, head, "head", jaw="jaw", fuse="head", gape=0.5, seed=23, colors="PORCELAIN", eyes=(1.0, 0.16, 0.14))
    # The rouge was put on by the undertaker, who was paid by weight
    for side in (1, -1):
        m.blood(head((8, side * 6.2, -4)), 3.6, 0.7)
        put(m, [head((9.6, side * 3.7, -1.6)), head((10.4, side * 4.0, -6)), head((9.4, side * 4.3, -12))], [0.9, 0.7, 0.3], "gore", "head", count=7, sides=5, sub=0)
    crown = []
    for d in range(64, 297, 15):
        a = math.radians(d)
        crown.append((head((6.6 * math.cos(a) - 2, 7.4 * math.sin(a), 7.0)), tuple(head.axes @ np.array([math.cos(a), math.sin(a), 0.1]))))
    strands(m, crown, 33, "head", 34, width=2.4, wild=1.6, tint=(1.2, 0.85, 0.8))
    m.add(moved(head, ([(x - 2, y, z + 3.4) for x, y, z in ball(10, 9.0, 8.0, 14, 9)[0]], ball(10, 9.0, 8.0, 14, 9)[1])), "hair", bone="head", sub=1, tint=(1.2, 0.85, 0.8))
    # A wreath of roses, and the veil that it holds
    for i in range(9):
        a = math.radians(-76 + i * 19)
        rose(m, head((9.2 * math.cos(a) - 0.5, 9.0 * math.sin(a), 8.0)), 4.0, "head")
    put(m, [head((9 * math.cos(a) - 1, 9 * math.sin(a), 6.6)) for a in (math.tau * k / 14 for k in range(15))], [1.1] * 3, "bark", "head", count=26, sides=5, sub=0)
    veil_bone = by_path([(-9, 0, 136), (-17, 0, 108), (-24, 0, 78), (-30, 0, 46), (-35, 0, 16)], ["veil1", "veil2", "veil3", "veil4"], [0.25, 0.5, 0.75])
    rows = []
    rng = random.Random(5)
    for k, (x, z, wide, deep) in enumerate(((4, 149, 7, 3), (-8, 143, 12, 9), (-14, 128, 17, 13), (-20, 106, 21, 12), (-26, 80, 24, 10), (-31, 52, 27, 9), (-36, 26, 29, 8), (-38, 14, 29, 8))):
        row = []
        for y in np.linspace(-1, 1, 13):
            drop = (rng.uniform(-9, 5) if k == 7 else 0)
            row.append((x + deep * y * y + 1.6 * math.sin(y * 9 + k * 0.6), y * wide - 8 * max(0, 1 - k / 3), z + drop))
        rows.append(row)
    m.add(sheet(rows, 0.9), "robe", bone=veil_bone, sub=2, colors="SILKS", tint=(1.05, 1.05, 1.1), share=1.2)

    # Arms in torn lace, and a bouquet that has gone to seed and then somewhere else
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [90, 78])
        put(m, [f(0, 9, 107), f(0, 14, 109), f(-1, 17.4, 102), f(-2.4, 20.6, 92), f(-3, 22, 84), f(1, 23.6, 75), f(7, 25.4, 67), f(12, 27, 60)], [3.4, 4.6, 3.6, 3.1, 2.9, 3.0, 2.4, 2.0], "skin", arm, count=20, sub=1, dead=(64, 52), **skin)
        m.add(ball(6.4, 6.8, 6.0, 12, 8), "robe", f(-0.4, 16, 107), bone=f"arm_{s}", sub=2, **gown)
        put(m, [f(3, 24, 72), f(8, 25.6, 65.5), f(12.5, 27.4, 59)], [3.4, 3.8, 5.0], "cloth", f"fore_{s}", count=7, sides=12, sub=1, colors="BANDAGES")
        hand(m, side, f(12, 27, 60), f(0.45, 0.02, -1), size=1.08, seed=31 + side, curl=0.55, dead=(64, 48), **look)
    for i in range(6):
        a = i * 1.05
        rose(m, (19 + 5 * math.cos(a), -28 + 5 * math.sin(a), 55 + 2.4 * math.sin(i * 2)), 4.4, "palm_r", "EMBERS" if i % 3 else "IVORIES")
    for i in range(7):
        a = i * 0.9
        put(m, [(18 + 2 * math.cos(a), -28 + 2 * math.sin(a), 53), (16, -28, 46), (15 + 3 * math.cos(a), -28 + 3 * math.sin(a), 36)], [0.8, 0.9, 0.3], "bark", "palm_r", count=6, sides=5, sub=0)
    # Small feet, one of them in a shoe
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        put(m, [f(0, 7.4, 70), f(1.6, 8.4, 56), f(4, 9, 39), f(1, 9, 26), f(-1, 9, 9)], [7.4, 6.2, 4.4, 4.0, 2.7], "skin", along([f"leg_{s}", f"shin_{s}"], [46, 32]), count=16, sub=1, dead=(40, 8), **skin)
        put(m, [f(-4, 9, 4), f(0, 9, 5), f(7, 9.6, 3.4), f(13, 10, 2.2)], [2.5, 3.1, 2.9, 1.5], "leather" if side > 0 else "skin", f"foot_{s}", count=9, sub=1, **(dict(tint=(1.6, 1.3, 1.3)) if side > 0 else dict(dead=(40, 8), **skin)))
    m.blood((12, -2, 92), 13, 0.95)
    m.blood((20, 4, 44), 22, 0.9)
    m.blood((-60, 0, 6), 24, 0.9)
    m.blood((24, -14, 12), 22, 0.95)
    m.blood((16, -28, 46), 12, 1.0)
    m.blood(head((11, 0, -12)), 7, 0.9)
    m.palette, m.mud = 64, 10


def groom(m):
    """He promised to carry her over the threshold. The gallows had none, so he is still looking for it. The top hat is not his, and the
    left arm is a memory."""
    human_bones(m, hip=(0, 9, 76), knee=(4, 10.5, 42), ankle=(-1, 11, 9), shoulder=(0, 20, 120), elbow=(-3, 27, 90), hand=(12, 31, 63), neck=126, weapon=False)
    m.bone("jaw", (9, 0, 135), "head")
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"tail_{s}1", (-12, 7 * side, 72), "hips")
        m.bone(f"tail_{s}2", (-16, 8 * side, 50), f"tail_{s}1")
        m.chain([f"tail_{s}1", f"tail_{s}2"], (-19, 9 * side, 24), 0.10, 1.1, behind=2)
    look = dict(colors="LIVID")
    skin = dict(fuse="skin", **look)
    spine = along(["hips", "body"], [74, 90])
    black = dict(colors="SOOTS", tint=(1.0, 0.9, 1.08))

    # A tailcoat on a hanger. The shirt front has a hole in it, and one can see the lining of its owner.
    trunk = [(0, 0, 66, 9.6, 12.4), (0, 0, 74, 9.8, 13), (0.4, 0, 84, 8.6, 12), (0.8, 0, 96, 10, 14.6), (0.4, 0, 107, 11, 17.4), (-0.4, 0, 116, 9.4, 18), (-0.4, 0, 121, 6.4, 10), (0, 0, 125, 4, 4.6), (0, 0, 126, 0, 0)]
    m.add(loft(trunk, 18), "cloth", bone=spine, sub=2, colors="BANDAGES", detail=0.7)
    m.press((11, 5, 92), (7, 7, 9), 5, (-1, 0, 0), None)
    m.add(ball(4.4, 6.4, 8.6, 12, 9), "gore", (8.6, 4.5, 93), bone=spine, sub=1, tint=(0.5, 0.42, 0.46))
    for i in range(3):
        put(m, [on_body(trunk, a, 100 - i * 5 - a * 0.05, 1.0) for a in (4, 18, 34, 48)], [0.7, 1.1, 1.1, 0.8], "bone", "body", count=8, sides=6)
    coat = skirt([(-0.6, 10.6, 19.4, 121), (0.2, 13.2, 21, 112), (0.8, 13.4, 19, 99), (0.6, 12, 15.6, 86), (0.4, 13, 16.6, 74), (0, 13.6, 17.4, 66)], 9, 0, 26, 0.012, math.radians(40), math.radians(320), 1.8)
    m.add(coat, "robe", bone=spine, sub=2, lift=(66, 122, 0.20), share=1.2, **black)
    for side in (1, -1):
        # Lapels, and two tails that end in rags
        put(m, [(8, side * 11, 118), (13.6, side * 9, 108), (14, side * 7.6, 97), (12.4, side * 9, 86)], [2.0, 4.2, 3.2, 1.2], "robe", "body", count=12, sides=8, flat=0.5, sub=1, colors="SHROUDS", tint=(1.2, 1.05, 1.3))
        s = "l" if side > 0 else "r"
        a0, a1 = (104, 178) if side > 0 else (182, 256)
        weigh = lambda p, s=s: share(("hips", smooth_step(58, 70, p[2])), (f"tail_{s}1", (1 - smooth_step(58, 70, p[2])) * smooth_step(34, 54, p[2])), (f"tail_{s}2", 1 - smooth_step(34, 54, p[2])))
        m.add(skirt([(0, 13.4, 17.2, 70), (-2, 13.4, 16, 54), (-5, 12, 14, 38), (-7, 10.6, 12, 20)], 40 + side, 12, 9, 0.05, math.radians(a0), math.radians(a1), 1.5), "robe", bone=weigh, sub=2, share=0.9, **black)
    for z in (100, 92, 84):
        coin(m, (15.0, -8.6, z), (1, -0.4, 0), 1.5, "body")
    # A flower in the buttonhole, a red bow, and the other half of the rope around both
    rose(m, (14.4, 12, 110), 4.4, "body")
    for side in (1, -1):
        put(m, [(9.6, side * 0.8, 121.4), (11, side * 5, 122.6), (10, side * 8.4, 121.6)], [1.1, 3.0, 2.4], "robe", "body", count=7, sides=7, flat=0.6, sub=1, colors="CRIMSONS")
    knot(m, (10.6, 0, 121.4), 1.9, "robe", "body", colors="CRIMSONS")

    neck = [(0, 0, 121), (0.8, 0.4, 128), (2, 1.8, 134), (3.6, 4.6, 140), (5.4, 7.4, 145)]
    put(m, neck, [5.6, 3.9, 3.3, 3.4, 4.2], "skin", along(["body", "head"], [121, 128]), count=12, sides=10, sub=2, **skin)
    noosed(m, (1.6, 1.2, 131), "head")
    head = frame_at((9, 13.5, 151), (1, 0.06, -0.16), (0.12, 0.56, 0.80), 1.02)
    face(m, head, "head", jaw="jaw", fuse="head", gape=0.85, seed=37, colors="LIVID", eyes=(1.0, 0.16, 0.14))
    # A moustache that somebody has waxed since
    for side in (1, -1):
        put(m, [head((12.4, side * 0.6, -5.2)), head((12.2, side * 4.4, -6.6)), head((9.6, side * 8.4, -5.0)), head((8.4, side * 10.6, -1.6))], [1.3, 1.7, 1.0, 0.3], "hair", "head", count=12, sides=7, sub=1)
        for i in range(3):
            put(m, [head((3 - i * 3, side * 8.2, 4)), head((2 - i * 3, side * 9.8, -3)), head((1 - i * 3, side * 9.2, -10 - i))], [1.2, 1.9, 0.6], "hair", "head", count=8, sides=6, sub=1)
    tall = [(-1, 0, 6.6, 10.4, 9.8), (-1, 0, 12, 10.0, 9.5), (-1.4, 0, 19, 9.8, 9.4), (-1.0, 0, 25, 11.0, 10.4), (-1.0, 0, 26, 10.4, 9.8), (-1.0, 0, 24.8, 0, 0)]
    m.add(moved(head, loft(tall, 16)), "robe", bone="head", sub=1, detail=0.12, colors="SOOTS", tint=(0.95, 0.85, 1.05))
    m.add(moved(head, loft([(-1, 0, 7.4, 10, 9.6), (-1, 0, 6.4, 16.5, 14.4), (-1, 0, 7.6, 17.6, 15.4), (-1, 0, 8.6, 16.5, 14.4), (-1, 0, 8.8, 10, 9.6)], 18)), "robe", bone="head", sub=1, detail=0.12, **black)
    put(m, [head((-1 + 10.6 * math.cos(a), 10.2 * math.sin(a), 10.4)) for a in (math.tau * k / 14 for k in range(15))], [1.8] * 3, "robe", "head", count=28, sides=6, sub=0, colors="CRIMSONS")
    # The lid of the hat has come off, and something has moved in
    m.add(moved(head, ([(x - 6, y - 2, z + 27) for x, y, z in ball(8, 8, 1.0, 12, 5)[0]], ball(8, 8, 1.0, 12, 5)[1])), "robe", bone="head", sub=0, **black)

    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [97, 84])
        line, radii = [f(-0.5, 13, 118), f(0, 20, 119), f(-1, 23, 110), f(-2.4, 25.8, 99), f(-3, 27, 90), f(1, 28.6, 80), f(6, 30, 71)], [7, 7.6, 6.2, 5.4, 5.0, 5.2, 5.0]
        if side > 0:
            # The sleeve ends at the elbow, and the rest is bone
            put(m, line[:5], radii[:5], "robe", arm, count=14, sides=12, sub=2, lift=(66, 122, 0.20), **black)
            from oathbound import long_bone
            long_bone(m, (-3, 27, 88), (11, 30.4, 65), 1.4, "fore_l", (0, 0.5, 1.2))
            long_bone(m, (-3.4, 29, 87), (11, 32.8, 65.4), 1.1, "fore_l", (0, 1.0, -1.2))
            hand(m, 1, f(12, 31, 63), f(0.5, 0.05, -1), paint="bone", size=1.25, fuse=None, claws=None, seed=6, curl=0.5, sub=0)
            m.blood((-2, 27, 90), 8, 1.0)
        else:
            put(m, line, radii, "robe", arm, count=18, sides=12, sub=2, lift=(66, 122, 0.20), **black)
            put(m, [f(5, 29.6, 72.5), f(8.4, 30.4, 67.6)], [4.6, 4.4], "cloth", f"fore_{s}", count=4, sides=10, sub=1, colors="BANDAGES")
            put(m, [f(6, 29.9, 71.5), f(9, 30.4, 67), f(12, 31, 62)], [3.0, 2.7, 2.6], "skin", f"fore_{s}", count=6, sub=1, **skin)
            hand(m, side, f(12, 31, 63), f(0.45, 0.03, -1), size=1.25, seed=8, curl=0.6, **look)
        # The rings. His is on the hand that is left of it.
    m.add(loft([(18.5, 31, 52.6, 1.7, 1.7), (18.5, 31, 54.2, 1.8, 1.8), (18.5, 31, 54.4, 0, 0)], 8), "metal", bone="palm_l", sub=0, colors="GILDED", rust=0.0)

    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        leg = along([f"leg_{s}", f"shin_{s}"], [50, 35])
        put(m, [f(0, 7.6, 76), f(1, 9, 64), f(3, 10, 52), f(4.6, 10.5, 42), f(2, 10.8, 31), f(0, 11, 18 if side > 0 else 25)], [9.4, 8.2, 6.6, 5.8, 5.6, 6.2], "robe", leg, count=18, sides=12, sub=2, colors="SHROUDS", tint=(0.95, 0.85, 1.0))
        put(m, [f(1, 10.8, 27), f(-1, 11, 18), f(-1, 11, 9)], [3.9, 3.3, 2.9], "skin", f"shin_{s}", count=8, sub=1, dead=(40, 8), **skin)
        put(m, [f(-5, 11, 4.2), f(0, 11, 5.6), f(7, 11.6, 4.2), f(14, 12.2, 3.2)], [3.3, 4.2, 4.0, 2.6], "leather", f"foot_{s}", count=10, sub=1, tint=(0.65, 0.55, 0.6))
    m.blood((13, 5, 84), 15, 1.0)
    m.blood(head((11, 0, -14)), 9, 1.0)
    m.blood((8, 10, 50), 14, 0.8)
    m.blood((12, -31, 54), 9, 0.9)
    m.palette = 60


# What the procession carries, and where to

def coffin_sides(rows, thick=0.0):
    """Six corners per row, feet first: (z, grow)."""
    shape = [(-58, 11), (28, 24), (60, 13)]
    verts = []
    for z, grow in rows:
        line = [(x + grow * (1 if x > 0 else -1) * (0.6 if abs(x) < 40 else 1), y + grow) for x, y in shape]
        verts += [(x, y, z) for x, y in line] + [(x, -y, z) for x, y in reversed(line)]
    faces = [(k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i) for k in range(len(rows) - 1) for i in range(6)]
    last = len(rows) * 6 - 6
    return verts, faces + [tuple(reversed(range(6))), tuple(range(last, last + 6))]


def coffin(m):
    """Oak, paid for in advance. Nailed shut from the outside by people who knew him."""
    thing_bones(m, 46)
    m.bone("lid", (0, 0, 28), "body")
    m.extra = wanderer_acting.lid
    m.add(coffin_sides([(2, -2.0), (4, 0), (26, 2.4), (27, 1.4), (20, -1.4), (8, -3.0)]), "wood", bone="body", sub=0, bevel=0.6, tint=(0.95, 0.74, 0.66), path=[(-58, 0, 14), (60, 0, 14)], share=1.3)
    # Inside: velvet, and the marks of ten fingers
    m.add(coffin_sides([(8.4, -3.2), (11, -3.4)]), "robe", bone="body", sub=1, colors="CRIMSONS", share=0.8)
    m.add(coffin_sides([(27, 3.4), (30, 4.0), (32.5, 1.0), (37, -5.0), (38.5, -7.0)]), "wood", bone="lid", sub=0, bevel=0.6, tint=(1.05, 0.82, 0.72), path=[(-58, 0, 34), (60, 0, 34)], share=1.3)
    for x, half in ((-36, 15.5), (4, 24.5), (40, 22)):
        put(m, [(x, -half - 3, 29), (x, -half * 0.62, 36.4), (x, 0, 39.4), (x, half * 0.62, 36.4), (x, half + 3, 29)], [1.5, 1.7, 1.7, 1.7, 1.5], "metal", "lid", count=18, sides=6, flat=0.8, sub=0, rust=0.55)
        for side in (1, -1):
            # Handles that one could carry a house by
            ring = [(x + 6.5 * math.cos(a), side * (half + 5.4), 15 - 5.2 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))]
            put(m, ring, [1.2] * 3, "metal", "body", count=16, sides=6, sub=0, colors="BRASSES", rust=0.2)
            rivets(m, [(x - 6.5, side * (half + 3.8), 15.6), (x + 6.5, side * (half + 3.8), 15.6)], 2.0, "body", colors="BRASSES", rust=0.2)
    # A crucified sun where a cross should be, a wreath, and candles that were lit too early
    put(m, [(-22, 0, 39.6), (10, 0, 40.4), (46, 0, 39.8)], [1.5, 1.7, 1.5], "metal", "lid", count=12, sides=6, sub=0, colors="GILDED", rust=0.0)
    put(m, [(26, -12, 38.4), (26, 0, 40.8), (26, 12, 38.4)], [1.5, 1.7, 1.5], "metal", "lid", count=8, sides=6, sub=0, colors="GILDED", rust=0.0)
    for i in range(14):
        a = math.tau * i / 14
        rose(m, (-12 + 10.5 * math.cos(a), 10.0 * math.sin(a), 40.2 - 0.10 * abs(10 * math.sin(a))), 3.6, "lid", "EMBERS" if i % 3 else "IVORIES")
    for x, y, long in ((-48, 7, 9), (-47, -8, 6), (54, 8, 8), (52, -9, 11), (40, 0, 7)):
        candle(m, (x, y, 35 if abs(x) < 50 or x < 0 else 34.5), (0.02, 0.03, 1), long, "lid", thick=1.9)
    rng = random.Random(3)
    for side in (1, -1):
        for i in range(7):
            x = -50 + i * 16.5
            m.add(cylinder(0.9, 7 + rng.uniform(-2, 2), sides=6), "metal", (x, side * (12 + 14 * (1 - abs(x - 24) / 82)), 30), (side * rng.uniform(-35, -10), rng.uniform(-20, 20), 0), bone="lid", sub=0, rust=0.9, share=0.5)
    # Somebody is not ready yet
    hand(m, 1, (18, 24.5, 27.6), (0.1, 1.0, -0.35), paint="hide", size=1.25, seed=12, curl=0.9, claws="horn", fuse=None, bone="lid", colors="LIVID")
    m.blood((18, 30, 20), 18, 1.0)
    m.blood((-50, 0, 20), 16, 0.7)
    m.palette = 56


def open_grave(m):
    """Dug by somebody in a hurry, for somebody in none."""
    thing_bones(m, 40)
    rng = random.Random(17)
    # A black floor just above the ground, and what was there before piled up around it
    m.add(ball(72, 37, 2.4, 20, 8), "robe", (0, 0, 1.2), bone="body", sub=1, colors="SOOTS", tint=(0.16, 0.12, 0.16), detail=0.1, share=0.5)
    for i in range(30):
        a = math.tau * i / 30
        x, y = 74 * math.cos(a), 40 * math.sin(a)
        size = rng.uniform(9, 14) * (1.5 if y > 18 else 0.85)
        from rpg_mesh import rock
        m.add(rock(size * 1.2, size, size * 0.62, i + 5, 0.16, 9, 6), "bark", (x + rng.uniform(-3, 3), y + (10 if y > 18 else 0), size * 0.42), (0, 0, rng.uniform(0, 360)), bone="body", sub=1, colors="MUDS", tint=(0.5, 0.42, 0.42), share=0.7)
    for i in range(9):
        from rpg_mesh import rock
        m.add(rock(13, 12, 9 + i % 3 * 3, i + 60, 0.18, 9, 6), "bark", (-48 + i * 12, 57 + 5 * math.sin(i * 2), 5.5 + i % 3 * 3), bone="body", sub=1, colors="MUDS", tint=(0.5, 0.42, 0.42), share=0.7)
    # The stone is ready. Only the name is missing.
    slab_ = loft([(84, 0, 0, 6, 25), (84, 0, 46, 5.4, 24), (84, 0, 62, 5.2, 19), (84, 0, 70, 4.6, 9), (84, 0, 71, 0, 0)], 14, square=0.8)
    m.add(slab_, "stone", rot=(4, 0, 0), bone="body", sub=1, share=1.4)
    put(m, [(78.4, -9, 48), (78.0, 0, 48), (78.4, 9, 48)], [1.3] * 3, "gore", "body", count=6, sides=5, sub=0)
    put(m, [(78.2, 0, 58), (77.8, 0, 46), (77.6, 0, 30)], [1.3] * 3, "gore", "body", count=8, sides=5, sub=0)
    # The spade, left where it was dropped
    put(m, [(-20, 62, 12), (-34, 68, 40), (-46, 73, 66)], [1.6, 1.7, 1.6], "wood", "body", count=10, sides=7, sub=1)
    m.add(box(16, 3, 20, 0.1), "metal", (-15, 60, 9), (0, 26, 20), bone="body", sub=0, rust=0.7)
    for x, y in ((66, 20), (68, -22), (-70, 10)):
        candle(m, (x, y, 7), (0, 0.05, 1), 9, "body", thick=2.2)
    m.blood((20, -34, 4), 18, 0.8)
    m.palette = 44
