"""What lives at the Gallows Gate: the hanged who kept their rope, the crows that ate from them, and the one who hanged them all.

Sculpted with sculpted.py, like brood.py and oathbound.py, whose tools it uses. Everything is in the size of the game.
"""

import math
import random

import numpy as np

import gallows_acting
from brood import both, by_path, face, frame_at, hand, knot, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, around_legs, edge_blade, limb, loft, sheet, skirt
from oathbound import long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cone, cylinder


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


def hangman(m):
    """Whoever hanged him tied the knot badly. His neck gave way, he did not, and the rope was his to keep."""
    human_bones(m, hip=(0, 8.5, 68), knee=(4, 10, 38), ankle=(-1, 10.5, 8), shoulder=(0, 18, 108), elbow=(-3, 25, 80), hand=(12, 29, 55), neck=112, weapon=False)
    m.bone("skull", (3, 5, 132), "head")
    m.chain(["skull"], (7, 19, 141), 0.5, 0.7)
    for name, at, parent in (("line1", (-9, 1, 122), "head"), ("line2", (-20, 2, 98), "line1"), ("line3", (-26, 2, 66), "line2"), ("line4", (-29, 2, 34), "line3"), ("loop1", (16, -30, 52), "palm_r"), ("loop2", (17, -30, 38), "loop1"), ("board", (9, 0, 112), "body")):
        m.bone(name, at, parent)
    m.chain(["line1", "line2", "line3", "line4"], (-34, 3, 5), 0.10, 1.0, behind=-4)
    m.chain(["loop1", "loop2"], (17, -30, 14), 0.22, 0.8)
    m.chain(["board"], (17, 0, 84), 0.5, 0.8)
    look = dict(colors="LIVID")
    flesh = dict(fuse="skin", **look)

    # The trunk: starved, with the ribs showing, and a belly that the crows have opened
    trunk = [(0, 0, 58, 7.5, 9.5), (0, 0, 64, 9.6, 13), (0.5, 0, 71, 9.2, 12.6), (0.5, 0, 79, 8.2, 11.4), (0.8, 0, 88, 9.8, 13.6), (0.4, 0, 97, 11, 16), (-0.6, 0, 105, 9.6, 17), (-0.6, 0, 110, 6.8, 10), (0, 0, 114, 4, 4.6), (0, 0, 115, 0, 0)]
    spine = along(["hips", "body"], [66, 80])
    m.add(loft(trunk, 16), "skin", bone=spine, path=[(0, 0, 58), (0, 0, 115)], sub=2, **flesh)
    for i in range(6):
        z, drop = 104 - i * 4.3, 5 + i * 1.2
        both(m, [on_body(trunk, a, z - drop * (1 - abs(a) / 150) + 2, 0.1) for a in (22, 50, 80, 115, 150)], [0.9, 1.5, 1.6, 1.4, 0.8], "skin", "body", count=10, sides=6, **flesh)
    for i in range(10):
        x, _, rx, _ = outline_at(trunk, 68 + i * 4.8)
        m.add(ball(2.0, 1.8, 2.1, 8, 6), "skin", (x - rx - 0.4, 0, 68 + i * 4.8), bone=spine, sub=1, **flesh)
    both(m, [(6, 2.5, 110), (5.4, 9, 112), (0.5, 17, 111)], [1.2, 1.5, 1.7], "skin", "body", sides=6, **flesh)
    m.press((11, 5, 84), (8, 7.5, 9), 7, (-1, -0.1, 0), "skin")
    m.add(ball(6.5, 7, 9, 12, 9), "gore", (4.6, 4.5, 84), bone=spine, sub=1, tint=(0.5, 0.42, 0.46))
    for i in range(3):
        z = 92 - i * 4.4
        put(m, [on_body(trunk, a, z - (a - 4) * 0.045, 0.5) for a in (2, 18, 36, 54)], [0.7, 1.15, 1.2, 1.0], "bone", "body", count=9, sides=6)
    for i, (y, long) in enumerate(((1.5, 20), (5, 33), (8, 15), (3.4, 26))):
        put(m, [(8.5, y, 80 - i), (13.6, y * 1.1, 76 - i), (13, y * 1.2, 68), (11, y * 1.05 + 0.8 * math.sin(i * 3), 78 - long)], [1.7, 2.1, 1.7, 0.8], "gore" if i % 2 else "flesh", "hips", count=12, sides=7)

    # The neck, as long as the drop made it, with the rope still in its groove
    neck = [(0, 0, 110), (1, 0.4, 117), (2, 2, 124), (3.4, 5.4, 131), (5, 10, 136)]
    put(m, neck, [5.8, 3.9, 3.3, 3.5, 4.4], "skin", along(["body", "head"], [109, 115]), count=14, sides=10, sub=2, **flesh)
    for k in range(5):
        a = math.radians(-70 + k * 48)
        put(m, [(3.2 * math.cos(a), 3.2 * math.sin(a), 112), (1.6 + 2.6 * math.cos(a), 1.2 + 2.6 * math.sin(a), 121), (3.4 + 2.6 * math.cos(a), 5 + 2.6 * math.sin(a), 130)], [0.8, 1.1, 0.8], "skin", "head", count=8, sides=5, **flesh)
    wound = [(1.5 + 4.3 * math.cos(a), 1.5 + 4.3 * math.sin(a), 122.4 - 1.2 * math.sin(a) - 0.7 * math.cos(a)) for a in (math.tau * i / 12 for i in range(13))]
    put(m, wound, [1.5] * 3, "rope", "head", count=26, sides=8, thick=1.5)
    knot(m, (-3.4, -1.4, 124), 2.8, "rope", "head", thick=1.3)
    swing = along(["line1", "line2", "line3", "line4"], [112, 84, 50, 18])
    put(m, [(-4, -1, 125), (-9, 0, 127), (-15, 1, 116), (-20, 2, 98), (-25, 2.6, 70), (-28, 1, 42), (-31, 3, 18), (-34, 3, 5)], [1.45] * 3, "rope", swing, count=40, sides=8, thick=1.45, share=1.2)
    for k in range(5):
        a = math.tau * k / 5
        put(m, [(-33.5, 3, 9), (-35 + 2 * math.cos(a), 3 + 2 * math.sin(a), 5), (-36 + 4 * math.cos(a), 3 + 4 * math.sin(a), 1.6)], [0.8, 0.6, 0.2], "rope", "line4", count=5, sides=5, thick=0.6, sub=0)

    # The head lies on his shoulder. What was soft in it is gone.
    skull = frame_at((9, 17.5, 142), (1, 0.10, -0.16), (0.10, 0.80, 0.62), 1.0)
    face(m, skull, "skull", fuse="head", gape=0.95, seed=14, colors="STRANGLED", eyes=(1.0, 0.62, 0.22))
    put(m, [skull((7, 0, -11)), skull((13, 0.6, -14)), skull((15.5, 1.4, -20)), skull((14.5, 2, -26))], [2.6, 2.9, 2.5, 1.2], "flesh", "skull", count=12, sides=9, sub=1, tint=(0.78, 0.55, 0.82))
    for side in (1, -1):
        for k in range(3):
            put(m, [skull((9.6, side * (3.2 + k * 0.7), -2)), skull((10.6, side * (3.6 + k), -7 - 2 * k)), skull((9.4, side * (4 + k * 0.8), -12 - 3 * k))], [0.9, 0.75, 0.3], "gore", "skull", count=8, sides=5, sub=0)
    crown = [(skull((6.4 * math.cos(a) - 2, 7.2 * math.sin(a), 7.4)), tuple(skull.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(50, 311, 20))]
    strands(m, crown, 8, "skull", 27, width=2.1, wild=2.6)

    # The shirt he was given for the day, open and stained, and the board that says what for
    shirt = skirt([(0.2, 10.2, 17.8, 108), (0.6, 12.2, 18.4, 101), (0.8, 11.8, 16.4, 91), (0.6, 11.4, 15.2, 80), (0.6, 13.4, 17.0, 68), (0.8, 15.4, 18.8, 55)], 6, 13, 22, 0.022, math.radians(48), math.radians(324), 1.0)
    m.add(shirt, "cloth", bone=along(["hips", "body"], [64, 82]), sub=2, colors="LINEN", tint=(1.85, 1.78, 1.66), detail=0.4)
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        sleeve = [f(0, 14, 110), f(-0.5, 20, 104), f(-2, 23.4, 94), f(-3, 25.4, 84)] if side > 0 else [f(0, 14, 110), f(-0.5, 20, 104), f(-1.6, 22.6, 97)]
        put(m, sleeve, [6.6, 6.6, 6.2, 6.8], "cloth", f"arm_{s}", count=10, sides=14, colors="LINEN", tint=(1.85, 1.78, 1.66), sub=1, detail=0.4)
    for i in range(3):
        m.add(box(2.2, 25 - i % 2, 8.2, 0.16), "wood", (15.2, 0.4 * (i - 1), 102 - i * 8.5), (i * 2 - 2, 7, 0), bone="board", sub=0, bevel=0.5, path=[(15, -10, 94), (15, 10, 94)], tint=(1.5, 1.35, 1.15), share=1.2)
    for a, b in (((-7.5, 103.5), (7.5, 84)), ((7.5, 103.5), (-7.5, 84))):
        put(m, [(16.8 - (c[1] - 94) * 0.12, *c) for c in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b)], [1.3, 1.9, 1.2], "gore", "board", count=7, sides=6, sub=0, flat=0.5)
    both(m, [(15, 8.5, 104), (9, 7, 110), (1, 5.5, 114), (-5, 3, 113)], [0.75] * 3, "rope", lambda s: "body", count=14, sides=6, thick=0.75)

    # Arms. The left one is bone from the elbow on: it was nearest to the crows.
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [86, 74])
        line, radii = [f(-1, 12, 107), f(0, 18, 108), f(-1, 21, 99), f(-2.4, 23.6, 89), f(-3, 25, 80), f(1, 26.4, 72), f(7, 28, 63), f(12, 29, 55)], [3.8, 5.6, 4.3, 3.6, 3.6, 3.7, 2.7, 2.3]
        keep = len(line) if side < 0 else 6
        put(m, line[:keep], radii[:keep] if side < 0 else [3.8, 5.6, 4.3, 3.6, 3.4, 1.6], "skin", arm, count=22 if side < 0 else 15, sub=1, dead=(66, 50), **flesh)
        if side > 0:
            long_bone(m, (-2, 24.6, 78), (11, 27.8, 57), 1.35, "fore_l", (0, 0.4, 1.2))
            long_bone(m, (-2.6, 26.8, 78), (11.4, 30.4, 57.6), 1.1, "fore_l", (0, 0.8, -1.2))
            for k in range(5):
                a = math.tau * k / 5
                put(m, [(-0.5 + 2.6 * math.cos(a), 26 + 2.6 * math.sin(a), 77), (1.5 + 3 * math.cos(a), 26.6 + 3 * math.sin(a), 72 - 2 * (k % 2)), (3 + 2.4 * math.cos(a), 27 + 2.4 * math.sin(a), 67 - 4 * (k % 2))], [1.3, 1.1, 0.2], "flesh", "fore_l", count=6, sides=6, flat=0.6)
            hand(m, 1, f(12, 29, 55), f(0.5, 0.1, -1), paint="bone", size=1.25, fuse=None, claws=None, seed=2, curl=0.5, sub=0)
        else:
            hand(m, -1, f(12, 29, 55), f(0.42, 0.04, -1), size=1.3, seed=7, curl=0.9, dead=(66, 50), **look)
    # His own rope: a coil around the fist, and the loop
    for i in range(4):
        r, x = 10.5 + i * 0.7, 9.5 + i * 2.3
        ring = [(x + 1.2 * math.sin(a * 2 + i), -30.5 + r * 0.72 * math.cos(a), 46 + r * 1.15 * math.sin(a)) for a in (math.tau * k / 12 for k in range(13))]
        put(m, ring, [1.25] * 3, "rope", "palm_r", count=26, sides=7, thick=1.25)
    hang = along(["loop1", "loop2"], [44, 34])
    put(m, [(13, -30, 56), (16.5, -30, 53), (17, -30, 44), (17, -30, 38)], [1.35] * 3, "rope", hang, count=10, sides=7, thick=1.35)
    noose(m, (17, -30, 38), 13.5, 1.9, hang, turn=62, coils=4)

    # Breeches that end in rags, and feet that the blood sank into
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        put(m, [f(0, 7.8, 69), f(1.4, 9, 58), f(3, 9.7, 47), f(4.8, 10, 38.5), f(1.6, 10, 29), f(-1, 10.4, 18), f(-1, 10.5, 9)], [7.4, 6.8, 5.2, 4.7, 4.7, 3.6, 3.0], "skin", along([f"leg_{s}", f"shin_{s}"], [45, 32]), count=20, sub=1, dead=(40, 12), **flesh)
        m.add(ball(2.4, 3.0, 3.2, 9, 7), "skin", f(8, 10, 38), bone=f"shin_{s}", sub=1, **flesh)
        put(m, [f(-4.6, 10.5, 4), f(0, 10.5, 5.2), f(7, 11.2, 3.6), f(12.6, 11.9, 2.3)], [2.8, 3.5, 3.3, 2.4], "skin", f"foot_{s}", count=9, sub=1, dead=(40, 12), **flesh)
        for i in range(5):
            y = 8.5 + i * 1.8
            put(m, [f(10.6, y, 2.5), f(14.4, y * 1.03, 2.1), f(16.8 - abs(i - 1) * 0.9, y * 1.05, 1.2)], [1.3, 1.1, 0.6], "skin", f"foot_{s}", count=5, sides=6, sub=1, dead=(40, 12), **flesh)
        hem = 35 if side > 0 else 44
        m.add(skirt([(0.4, 9.2, 8.6, 68), (1.6, 9.0, 8.6, 58), (3.2, 8.2, 8.0, 48), (3.8, 8.6, 8.4, hem)], 3 + side, 8, 16, 0.03, thick=1.0), "cloth", (0, side * 9.2, 0), bone=along([f"leg_{s}", f"shin_{s}"], [46, 33]), sub=2, colors="TRESSES", tint=(1.25, 1.15, 1.35), detail=0.5, group=f"leg{s}", share=0.8)
    ring = [on_body(trunk, a, 69 + math.sin(math.radians(a * 2)), 2.2) for a in range(0, 361, 24)]
    put(m, ring, [1.2] * 3, "rope", "hips", count=36, sides=7, thick=1.2)
    m.blood((14, 4, 78), 17, 1.0)
    m.blood((12, 17, 126), 15, 1.0)
    m.blood((6, 26, 72), 11, 0.95)
    m.blood((16, 0, 92), 9, 0.6)
    m.blood((6, 0, 54), 12, 0.7)
    m.blood((17, -30, 24), 8, 0.6)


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


def crow_swarm(m):
    """One enemy of nine birds. They have been eating well, and some of it is still hanging out of them."""
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 92), "root")
    m.bone("body", (0, 0, 94), "hips")
    m.bone("head", (0, 0, 96), "body")
    spots = [perch(i) for i in range(CROWS)]
    size = 1.5
    places = []
    for i, (at, yaw) in enumerate(spots):
        a = math.radians(yaw)
        place = frame_at(at, (math.cos(a), math.sin(a), 0.0), (0, 0, 1), size * (1.12 if i == 0 else 0.92 + 0.05 * (i % 4)))
        places.append(place)
        m.bone(f"crow_{i}", tuple(at), "hips")
        for side, s in ((1, "l"), (-1, "r")):
            m.bone(f"wing_{i}{s}", place((1, 3.2 * side, 2.2)), f"crow_{i}")
    m.extra, m.headings = gallows_acting.flock, [yaw for _, yaw in spots]
    for i, place in enumerate(places):
        bird, k = f"crow_{i}", place.size
        rng = random.Random(i + 70)
        line = lambda points, radii, paint, bone, **options: put(m, [place(p) for p in points], [r * k for r in radii], paint, bone, **options)
        line([(-13, 0, 0.5), (-7, 0, 0.4), (0, 0, 0), (7, 0, 1.6), (11.5, 0, 4.6), (15, 0, 5.6), (18, 0, 5.0)], [1.2, 4.2, 5.8, 5.0, 3.2, 3.7, 1.8], "feather", bird, count=12, sides=8, sub=1, share=1.5)
        line([(16.5, 0, 5.4), (21.5, 0, 4.9), (26.5, 0, 2.4)], [1.7, 1.35, 0.1], "horn", bird, count=5, sides=6, sub=0, colors="IRONS", share=1.4)
        for side in (1, -1):
            m.add(ball(0.95 * k, 0.95 * k, 0.95 * k, 6, 4), "eye", place((16.4, 2.7 * side, 6.6)), bone=bird, sub=0, share=0.35, color=(1.0, 0.16, 0.05), glow=0.9)
        # Tail, a fan of three
        for t in (-1, 0, 1):
            line([(-11, t * 1.2, 0.6), (-20, t * 4.4, 0.2), (-29 + abs(t) * 2, t * 8.4, -0.6)], [2.4, 3.6, 1.6], "feather", bird, count=4, sides=5, flat=0.2, sub=0, share=0.8)
        # Wings: an arm, and the long feathers that one counts from below
        for side, s in ((1, "l"), (-1, "r")):
            f = lambda x, y, z: (x, y * side, z)
            wing = f"wing_{i}{s}"
            gone = 4 if i % 4 == 3 and side > 0 else None
            m.add(wing_plate(lambda q: place(f(*q)), rng), "feather", bone=wing, sub=0, share=1.5, path=[place(f(7, 12, 3)), place(f(-12, 16, 2))])
            line([f(3, 1.5, 2.4), f(7, 11, 4.4), f(7.5, 22, 4.6), f(7, 31, 4.0)], [2.3, 1.9, 1.5, 0.8], "feather", wing, count=5, sides=5, flat=0.6, sub=0, share=0.8)
            for n, (bx, by) in enumerate(((-13, 32), (-9, 39), (-3, 45), (4, 48))):
                if n != gone:
                    line([f(4, 26, 3.6), f((4 + bx) / 2 + 0.6, (26 + by) / 2, 3.6), f(bx, by, 2.6)], [1.8, 2.7, 0.7], "feather", wing, count=4, sides=4, flat=0.16, sub=0, share=0.8)
        # What it carries away
        if i % 3 == 0:
            line([(24, 0.4, 3.6), (25, 1, -2), (23, 1.4, -8), (23.5, 0.6, -15 - i)], [0.8, 1.3, 1.1, 0.5], "gore", bird, count=6, sides=5, sub=0, share=0.9)
        elif i % 3 == 1:
            line([(0, 1.5, -4), (-2, 2, -8), (-4, 1.6, -11)], [0.7, 0.6, 0.9], "horn", bird, count=4, sides=4, sub=0)
        if i in (2, 6):
            m.add(ball(1.9 * k, 1.9 * k, 1.9 * k, 7, 5), "eye", place((26.5, 0, 1.4)), bone=bird, sub=0, share=0.4, color=(0.93, 0.88, 0.74), glow=0.05)
        m.blood(place((17, 0, 3)), 8 * k, 1.0)
        m.blood(place((2, 0, -5)), 8 * k, 0.6)
    m.palette, m.melt = 40, 2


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


def gatekeeper(m):
    """He hanged the army that came and then the army that held, and when nobody was left he hung up himself. The rope broke. His
    gallows grew into his back, his chest is the cage in which he keeps the keys, and somewhere behind them something still beats."""
    human_bones(m, hip=(0, 54, 186), knee=(10, 64, 102), ankle=(-6, 68, 26), shoulder=(4, 108, 352), elbow=(-8, 176, 268), hand=(66, 170, 190), neck=392)
    right = (66, -170, 190)
    for side, s in ((1, "l"), (-1, "r")):
        y = 170 * side
        m.bone(f"chain_{s}1", (56, y, 180), f"fore_{s}")
        m.bone(f"chain_{s}2", (56, y, 140), f"chain_{s}1")
        m.bone(f"chain_{s}3", (56, y, 100), f"chain_{s}2")
        m.chain([f"chain_{s}1", f"chain_{s}2", f"chain_{s}3"], (56, y, 58), 0.05, 0.6)
    m.bone("keys", (104, 0, 300), "body")
    m.chain(["keys"], (106, 0, 220), 0.25, 0.6)
    m.bone("apron1", (88, 0, 196), "hips")
    m.bone("apron2", (96, 0, 130), "apron1")
    m.chain(["apron1", "apron2"], (100, 0, 62), 0.35, 1.0)
    shade = "SALLOW"
    flesh = dict(fuse="skin", colors=shade, detail=0.62)

    # A mountain of a trunk, and the belly over the belt
    trunk = [(0, 0, 168, 54, 72), (4, 0, 186, 66, 86), (12, 0, 214, 78, 94), (14, 0, 244, 80, 96), (8, 0, 276, 72, 92), (4, 0, 308, 72, 100), (0, 0, 338, 68, 108), (-6, 0, 364, 56, 96), (-6, 0, 384, 40, 60), (-2, 0, 398, 24, 30), (-2, 0, 404, 0, 0)]
    spine = along(["hips", "body"], [188, 232])
    m.add(loft(trunk, 22), "bloated", bone=spine, sub=2, path=[(0, 0, 168), (0, 0, 404)], **flesh)
    m.add(ball(56, 74, 42, 18, 12), "bloated", (34, 0, 216), bone=spine, sub=2, **flesh)
    both(m, [(40, 20, 352), (30, 64, 372), (6, 106, 366)], [12, 20, 18], "skin", "body", count=10, sides=12, sub=2, **flesh)
    both(m, [(-40, 30, 300), (-56, 44, 340), (-30, 74, 374)], [16, 30, 22], "skin", "body", count=10, sides=12, sub=2, **flesh)
    both(m, [(46, 78, 300), (54, 60, 326), (38, 88, 346)], [16, 24, 18], "skin", "body", count=9, sides=12, sub=2, **flesh)
    for i in range(10):
        z = 190 + i * 20
        x, _, rx, _ = outline_at(trunk, z)
        m.add(ball(9, 8, 9, 9, 7), "skin", (x - rx - 1, 0, z), bone=spine, sub=1, **flesh)
    for z, deep in ((262, 7), (238, 5), (190, 6)):
        for a in range(-60, 61, 24):
            m.press(on_body(trunk, a, z, 4), (20, 22, 8), deep, None, "skin")

    for side in (1, -1):
        for at, size, deep in (((34, 84 * side, 322), (30, 14, 34), 9), ((6, 140 * side, 300), (26, 26, 12), 7), ((44, 46 * side, 286), (20, 44, 9), 7), ((-52, 20 * side, 330), (26, 12, 50), 9), ((20, 176 * side, 246), (34, 9, 30), 6)):
            m.press(at, size, deep, None, "skin")

    # The chest: broken open from within, and used as a cupboard
    m.press((74, 0, 316), (52, 46, 52), 62, (-1, 0, 0), "skin")
    m.add(loft([(22, 0, 268, 0, 0), (24, 0, 272, 26, 30), (26, 0, 296, 34, 42), (24, 0, 326, 34, 44), (18, 0, 352, 24, 32), (16, 0, 360, 0, 0)], 16), "gore", bone="body", sub=1, tint=(0.42, 0.34, 0.38), share=0.8)
    rng = random.Random(24)
    for i in range(15):
        a = math.tau * i / 15
        y, z = 47 * math.sin(a), 316 + 49 * math.cos(a)
        x = outline_at(trunk, z)[0] + outline_at(trunk, z)[2] * math.sqrt(max(0.05, 1 - (y / 104) ** 2)) - 4
        put(m, [(x - 12, y * 0.86, 316 + (z - 316) * 0.86), (x + 4, y * 1.02, 316 + (z - 316) * 1.02), (x + 5, y * 1.22, 316 + (z - 316) * 1.2)], [8, 10 + 2 * (i % 2), 3], "flesh", "body", count=7, sides=9, sub=1)
    for i in range(5):
        z = 352 - i * 19
        for side in (-1, 1):
            broken = (i, side) in ((1, 1), (3, -1))
            reach = (52, 46, 26, 10) if not broken else (52, 48, 40, 34)
            x = 58 + (0, 5, 8, 7, 3)[i]
            put(m, [(x - 22, side * reach[0], z + 6), (x + 10, side * reach[1], z + 4), (x + 30, side * reach[2], z - 1), (x + 33, side * reach[3], z - 7)], [5.6, 6.6, 5.6, 4.6 if not broken else 1.2], "bone", "body", count=14, sides=9, sub=1)
    m.add(ball(21, 20, 26, 14, 10), "egg", (48, 5, 318), (14, 0, 0), bone="body", sub=2, lit=0.42, middle=(62, 5, 318), wide=30, detail=1.4)
    for a, b in (((46, 2, 338), (34, -14, 362)), ((48, 12, 336), (36, 24, 360)), ((44, 2, 296), (34, -18, 276))):
        put(m, [a, tuple((p + q) / 2 + 3 for p, q in zip(a, b)), b], [6, 5, 5], "flesh", "body", count=7, sides=8)
    for i, (y, z, size) in enumerate(((-33, 300, 62), (-16, 318, 50), (4, 284, 74), (22, 312, 54), (35, 298, 66), (-4, 334, 42), (-26, 280, 54))):
        key(m, (97 + 3 * (i % 2), y, z), size, "keys", rng.uniform(-50, 50), ("BRASSES", "IRONS", "RUSTS")[i % 3])
    for i, (y, long) in enumerate(((-18, 44), (6, 66), (20, 34))):
        put(m, [(58, y, 276), (86, y * 1.1, 262), (92, y * 1.2, 240), (90, y * 1.1 + 4, 262 - long)], [7, 8.5, 7, 3], "gore" if i % 2 else "flesh", spine, count=14, sides=10)
    m.gash([(70, 50, 262), (88, 18, 244), (92, -20, 232), (78, -58, 214)], 8, 7, stitches=12, only="skin")
    m.gash([(-52, 60, 350), (-76, 20, 318), (-74, -30, 282)], 8, 6, stitches=0, only="skin")
    m.gash([(40, 92, 268), (20, 100, 240), (0, 96, 206)], 7, 6, stitches=12, only="skin")
    m.gash([(52, -84, 330), (30, -100, 300), (20, -94, 266)], 7, 6, stitches=0, only="skin")

    # Legs like gateposts
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda x, y, z: (x, y * side, z)
        put(m, [f(0, 44, 196), f(4, 54, 164), f(9, 60, 130), f(12, 64, 102), f(2, 66, 74), f(-6, 68, 44), f(-6, 68, 24)], [46, 44, 36, 30, 32, 25, 22], "skin", along([f"leg_{s}", f"shin_{s}"], [118, 88]), count=18, sides=14, sub=2, dead=(70, 20), **flesh)
        m.add(skirt([(2, 48, 46, 190), (5, 46, 45, 160), (9, 39, 39, 126), (10, 37, 37, 92 if side > 0 else 78)], 12 + side, 20, 30, 0.05, thick=3.0), "cloth", f(0, 55, 0), bone=along([f"leg_{s}", f"shin_{s}"], [118, 88]), sub=2, colors="LEATHERS", tint=(0.8, 0.72, 0.72), detail=1.3)
        # Greaves beaten from the bars of a portcullis
        m.add(loft([(-4, 68 * side, 30, 29, 28), (-4, 68 * side, 52, 31, 30), (0, 67 * side, 76, 37, 35), (2, 66 * side, 84, 38, 36)], 18), "metal", bone=f"shin_{s}", sub=1)
        for a in (-50, 0, 50):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            put(m, [(-4 + 31 * c, 68 * side + 30 * d, 32), (-1 + 37 * c, 67.5 * side + 35 * d, 66), (4 + 42 * c, 66 * side + 39 * d, 98), (6 + 43 * c, 66 * side + 40 * d, 112)], [4.5, 5, 5, 0.3], "metal", f"shin_{s}", count=9, sides=7, sub=0, rust=1.0)
        rim(m, [(-4 + 34 * math.cos(a), 68 * side + 33 * math.sin(a), 48) for a in (math.tau * k / 12 for k in range(12))], 4.0, f"shin_{s}", closed=True, rust=1.0)
        put(m, [f(-30, 68, 14), f(-4, 69, 19), f(26, 73, 15), f(50, 78, 10)], [15, 21, 20, 15], "cloth", f"foot_{s}", count=10, sides=14, sub=2, colors="LEATHERS", tint=(0.7, 0.62, 0.62))
        for t in (0.25, 0.6):
            x = -14 + 50 * t
            rim(m, [(x + 2 * math.sin(a), (70 + 5 * t) * side + 21 * math.cos(a), 14 + 20 * math.sin(a) * (1 if math.sin(a) > 0 else 0.55)) for a in (math.tau * k / 12 for k in range(12))], 2.6, f"foot_{s}", "leather", closed=True)
        links(m, [f(-26, 84, 46), f(-44, 96, 26), f(-60, 104, 7), f(-88, 112, 5)], 9, f"shin_{s}" if side > 0 else f"foot_{s}")

    # Arms: the strength of a windlass
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda x, y, z: (x, y * side, z)
        arm = along([f"arm_{s}", f"fore_{s}"], [288, 246])
        put(m, [f(0, 82, 356), f(4, 112, 354), f(0, 134, 328), f(-6, 156, 298), f(-8, 175, 268), f(8, 180, 246), f(38, 177, 216), f(62, 171, 193)], [34, 45, 38, 33, 28, 34, 27, 18], "skin", arm, count=24, sides=14, sub=2, dead=(236, 180), **flesh)
        put(m, [f(22, 120, 340), f(20, 142, 312), f(6, 166, 280)], [16, 21, 9], "skin", f"arm_{s}", count=9, sides=10, **flesh)
        put(m, [f(-22, 130, 332), f(-30, 154, 302), f(-28, 174, 276)], [14, 18, 9], "skin", f"arm_{s}", count=9, sides=10, **flesh)
        put(m, [f(-2, 190, 262), f(18, 192, 240), f(44, 184, 212)], [12, 17, 7], "skin", f"fore_{s}", count=9, sides=10, dead=(236, 180), **flesh)
        for k in range(3):
            put(m, [f(-4 + 8 * k, 160 + 6 * k, 262 - 4 * k), f(22 + 6 * k, 164 + 5 * k, 232 - 4 * k), f(52 + 3 * k, 164 + 4 * k, 203 - 2 * k)], [1.6, 2.6, 2.0], "skin", f"fore_{s}", count=8, sides=6, dead=(236, 180), **flesh)
        # The shackle. It was made for him, and it has grown in.
        a, b = np.array(f(40, 176, 214), float), np.array(f(60, 171.6, 195), float)
        m.add(limb([tuple(a), tuple(a + (b - a) * 0.5), tuple(b)], [30, 31, 27], 16), "metal", bone=f"fore_{s}", sub=1, rust=0.9)
        across = np.cross(b - a, (0, 1, 0))
        across /= np.linalg.norm(across)
        for t in (0.1, 0.9):
            c = a + (b - a) * t
            rim(m, [tuple(c + across * 31 * math.cos(u) + np.array([0, 31 * math.sin(u), 0])) for u in (math.tau * k / 14 for k in range(14))], 3.6, f"fore_{s}", closed=True, rust=0.7)
        weigh = along([f"chain_{s}1", f"chain_{s}2", f"chain_{s}3"], [170, 122, 80])
        links(m, [f(56, 170, 176), f(56, 170, 130), f(56, 170, 58)], 13, weigh)
        if side > 0:
            hand(m, 1, f(62, 171, 193), f(0.72, -0.02, -0.70), size=3.7, seed=3, curl=0.55, dead=(236, 180), fuse="skin", colors=shade)
    # The right one never opens again
    x, y, z = right
    put(m, [(x - 12, y, z + 14), (x - 2, y + 2, z + 5), (x + 8, y + 3, z - 3)], [20, 23, 21], "skin", "weapon", count=6, sides=12, sub=1, fuse="fist", colors=shade, dead=(260, 200))
    for i in range(4):
        u = x - 15 + i * 12
        put(m, [(u, y + 14, z + 12), (u, y - 6, z + 23), (u, y - 23, z + 8), (u, y - 20, z - 12), (u, y - 4, z - 18)], [7, 7.6, 7.2, 6.8, 5], "skin", "weapon", count=14, sides=9, sub=1, fuse="fist", colors=shade, dead=(260, 200))
    put(m, [(x - 20, y + 16, z + 4), (x - 8, y + 21, z - 10), (x + 12, y + 10, z - 18)], [8, 8, 6], "skin", "weapon", count=9, sides=9, sub=1, fuse="fist", colors=shade, dead=(260, 200))

    # The axe. It was the counterweight of the drawbridge before somebody gave it an edge.
    shaft = lambda t: (x + t, y, z + 2.0 * math.sin(t * 0.02))
    put(m, [shaft(t) for t in (-118, -60, 0, 70, 140, 212)], [8.5, 7.6, 7.2, 7.4, 8.0, 9.0], "wood", "weapon", count=18, sides=12, sub=1)
    for t in (-96, -44, 64, 104):
        put(m, [shaft(t), shaft(t + 14), shaft(t + 26)], [10, 10.6, 10], "leather", "weapon", count=6, sides=12, sub=1)
    m.add(ball(15, 15, 15, 12, 9), "metal", shaft(-122), bone="weapon", sub=1, rust=0.9)
    put(m, [shaft(146), shaft(176), shaft(206)], [15, 17, 15], "metal", "weapon", count=7, sides=12, sub=1, rust=0.8)
    # Crescent in the XZ plane, edge upwards at rest
    arc = []
    for k in range(13):
        a = math.radians(-64 + k * 128 / 12)
        arc.append((178 + 132 * math.sin(a), 18 + 104 * math.cos(a)))
    inner = [(178 + 40 * math.sin(math.radians(-64 + k * 128 / 12)) * (1 + 0.9 * abs(k - 6) / 6), 14 + 24 * abs(k - 6) / 6) for k in range(13)]
    verts, faces = [], []
    for k in range(13):
        chip = (0, 0, 7, 0, 0, 0, 11, 0, 0, 5, 0, 0, 0)[k]
        (ox, oz), (ix, iz) = arc[k], inner[k]
        mx, mz = ix + (ox - ix) * 0.72, iz + (oz - iz) * 0.72
        for px, pz, half in ((ix, iz, 7.5), (mx, mz, 6.0), (ox, oz - chip, 0.5)):
            verts += [(x + px, y + half, z + pz), (x + px, y - half, z + pz)]
    for k in range(12):
        p, q = k * 6, k * 6 + 6
        faces += [(p, q, q + 2, p + 2), (p + 2, q + 2, q + 4, p + 4), (p + 1, p + 3, q + 3, q + 1), (p + 3, p + 5, q + 5, q + 3), (p, p + 1, q + 1, q), (p + 4, q + 4, q + 5, p + 5)]
    faces += [(0, 2, 3, 1), (2, 4, 5, 3), (72, 73, 75, 74), (74, 75, 77, 76)]
    m.add((verts, faces), "metal", bone="weapon", sub=0, rust=0.5, share=1.7, path=[(x + 100, y, z + 60), (x + 260, y, z + 60)])
    for side in (1, -1):
        rim(m, [(x + 178 + 116 * math.sin(a) * 0.8, y + side * 6.8, z + 16 + 74 * math.cos(a)) for a in (math.radians(-56 + k * 14) for k in range(9))], 2.6, "weapon", colors="BRASSES", rust=0.5)
        rivets(m, [(x + 158 + k * 20, y + side * 8.5, z + 28) for k in range(3)], 4, "weapon", colors="BRASSES")
    put(m, [(x + 178, y, z - 12), (x + 176, y, z - 42), (x + 158, y, z - 78)], [13, 10, 0.5], "metal", "weapon", count=9, sides=9, sub=1, rust=0.6)
    links(m, [(x + 120, y + 11, z + 4), (x + 150, y + 15, z - 16), (x + 186, y + 15, z - 20), (x + 212, y + 8, z + 6)], 9, "weapon")
    for k in range(5):
        u = x + 110 + k * 32
        put(m, [(u, y - 7, z + 62 + 8 * (k % 2)), (u + 2, y - 10, z + 40), (u, y - 9, z + 20 - 6 * (k % 3))], [2.6, 4.2, 1.2], "gore", "weapon", count=8, sides=7, sub=0)

    # The hood, sunk between the shoulders, and the rope that did not hold him
    hood = [(8, 0, 372, 58, 62), (10, 0, 388, 50, 52), (13, 0, 404, 38, 37), (16, 0, 424, 38, 36), (13, -1, 442, 36, 35), (6, -4, 456, 29, 29), (-4, -9, 464, 18, 18), (-14, -14, 464, 7, 7), (-18, -16, 463, 0, 0)]
    m.add(loft(hood, 22), "cloth", bone=along(["body", "head"], [384, 404]), sub=2, colors="LEATHERS", tint=(0.5, 0.42, 0.46), fuse="hood", detail=0.7)
    # Sewn together down the middle out of two halves, and not by a tailor
    seam = [(57, 0.5, 396), (55.5, -0.5, 412), (55, 0.6, 428), (51, -1, 444), (40, -3, 458), (22, -5, 464)]
    put(m, seam, [1.6, 2.2, 2.2, 2.2, 2.0, 1.6], "leather", "head", count=16, sides=7, sub=0)
    for (ax, _, az), (bx, _, bz) in zip(seam, seam[1:]):
        for t in (0.25, 0.75):
            x0, z0 = ax + (bx - ax) * t, az + (bz - az) * t
            put(m, [(x0 - 2.5, -8, z0 + 1), (x0 + 1.8, 0, z0), (x0 - 2.5, 8, z0 - 1)], [1.0, 1.5, 1.0], "rope", "head", count=6, sides=6, sub=0, thick=1.2)
    for side in (1, -1):
        m.press((52, side * 15, 425), (16, 11, 8.5), 13, (-1, 0, 0), "hood")
        m.add(ball(4.4, 7.2, 4.2, 10, 7), "eye", (42, side * 15, 424.5), (side * 16, 0, 0), bone="head", sub=1, share=0.8, color=(1.0, 0.30, 0.06), glow=0.95)
    for k in range(6):
        t = -15 + k * 6
        put(m, [(50 - abs(t) * 0.35, t, 406), (53 - abs(t) * 0.35, t + 1.5, 399), (48 - abs(t) * 0.3, t, 392)], [1.7, 2.1, 1.7], "rope", "head", count=6, sides=6, thick=1.6, sub=0)
    m.gash([(40, -20, 399), (47, 0, 398), (40, 20, 399)], 4.5, 5, only="hood")
    for k in range(4):
        y0 = -10 + k * 7
        put(m, [(46, y0, 397), (53, y0 * 1.1, 386), (62, y0 * 1.3, 366), (66, y0 * 1.4, 352 - 8 * (k % 3))], [2.4, 3.2, 2.6, 0.8], "gore", along(["body", "head"], [376, 396]), count=12, sides=7)
    wound = [(12 + 47 * math.cos(a), 46 * math.sin(a), 388 - 9 * math.cos(a) + 2 * math.sin(3 * a)) for a in (math.tau * i / 16 for i in range(17))]
    put(m, wound, [7.5] * 3, "rope", "body", count=48, sides=10, thick=7.5, sub=1, share=1.3)
    knot(m, (40, 34, 380), 14, "rope", "body", thick=6)
    put(m, [(44, 36, 374), (62, 44, 350), (70, 50, 312), (74, 52, 276)], [7, 6.6, 6.4, 5], "rope", "body", count=18, sides=9, thick=6.4)

    # Shoulder guard: a piece of portcullis, bent over the left shoulder, teeth upwards
    grid = [[(8 + 56 * math.sin(math.radians(u)), 108 + 30 * math.sin(math.radians(v)) + 30 * (1 - math.cos(math.radians(u))) * -0.2, 352 + 58 * math.cos(math.radians(u)) * math.cos(math.radians(v))) for u in range(-70, 71, 20)] for v in (-28, 0, 28, 56, 80)]
    for row in grid:
        put(m, row, [5.2] * 3, "metal", "arm_l", count=16, sides=8, sub=0, rust=1.0)
    for j in range(0, 8, 1):
        column = [row[j] for row in grid]
        if j % 2 == 0:
            up = np.array(column[0]) - np.array(column[1])
            tip = np.array(column[0]) + up / np.linalg.norm(up) * 10 + np.array([0, -4, 34.0])
            put(m, [tuple(tip), column[0], *column[1:]], [0.6, 6.4, 5.4, 5.2, 5.2, 5.6], "metal", "arm_l", count=18, sides=8, sub=0, rust=1.0)
    for k, (px, py, pz) in enumerate((grid[1][2], grid[1][4], grid[2][3], grid[3][4], grid[2][5])):
        m.add(ball(7, 7, 7, 9, 7), "metal", (px, py, pz), bone="arm_l", sub=0, colors="BRASSES", rust=0.5)

    # Belt, apron of skin that was somebody's, and the heads of the two commanders
    belt = [on_body(trunk, a, 190 - 10 * math.cos(math.radians(a)), 7) for a in range(0, 360, 20)]
    rim(m, belt, 9, "hips", "leather", closed=True)
    m.add(box(12, 42, 34, 0.2), "metal", (88, 0, 181), (0, 8, 0), bone="hips", sub=0, bevel=3, colors="BRASSES", rust=0.5)
    rows, columns = 9, 13
    sheet_ = [[(84 + 10 * i / (rows - 1) + 9 * math.sin(j * 1.1 + 1) * (i / (rows - 1)) - 0.012 * ((j - 6) * 11) ** 2 * (1 - 0.4 * i / rows), (j - 6) * (9.5 + 2.6 * i / (rows - 1)), 184 - 124 * i / (rows - 1) + (12 * (j % 3) - 6 if i == rows - 1 else 0)) for j in range(columns)] for i in range(rows)]
    hang = along(["hips", "apron1", "apron2"], [186, 168, 104])
    m.add(sheet(sheet_, 3.4), "skin", bone=hang, sub=2, colors="SWOLLEN", tint=(0.92, 0.78, 0.70), share=1.1)
    mask = frame_at((93, 6, 126), (1, 0.05, 0.06), (-0.05, 0.12, 1), 2.1)
    for side in (1, -1):
        put(m, [mask((1.5, 7.5 * side, 3)), mask((3.0, 4 * side, 4.5)), mask((1.8, 1.2 * side, 3))], [2.0, 2.4, 1.6], "skin", "apron1", count=7, sides=7, fuse="mask", colors="SWOLLEN", tint=(0.92, 0.78, 0.70))
        m.add(moved(mask, ([(a + 2.2, b + 4 * side, c + 0.4) for a, b, c in ball(1.4, 2.7, 2.0, 9, 6)[0]], ball(1.4, 2.7, 2.0, 9, 6)[1])), "gore", bone="apron1", sub=1, tint=(0.25, 0.2, 0.22))
    put(m, [mask((2, 0, 3)), mask((4.4, 0, -1.5)), mask((3.2, 0, -3.4))], [2.2, 2.6, 2.6], "skin", "apron1", count=6, sides=7, fuse="mask", colors="SWOLLEN", tint=(0.92, 0.78, 0.70))
    m.add(moved(mask, ([(a + 2.0, b, c - 9.5) for a, b, c in ball(1.5, 4.2, 4.6, 10, 7)[0]], ball(1.5, 4.2, 4.6, 10, 7)[1])), "gore", bone="apron1", sub=1, tint=(0.25, 0.2, 0.22))
    for side, seed in ((1, 41), (-1, 42)):
        c = frame_at((66, 66 * side, 146), (1, 0.5 * side, -0.12), (0.1, -0.16 * side, 1), 1.75)
        face(m, c, "hips", fuse=f"trophy{seed}", gape=0.9, seed=seed, colors="LIVID" if side > 0 else "DROWNED")
        strands(m, [(c((6 * math.cos(a) - 2, 7 * math.sin(a), 7.4)), tuple(c.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(60, 301, 30))], seed, "hips", 30, width=4.2)
        put(m, [c((-2, 0, 9)), (62, 66 * side, 176), (60, 66 * side, 190)], [3.6, 4.4, 3.4], "hair", "hips", count=7, sides=8)
        for k in range(4):
            put(m, [c((-3 + k, (k - 1.5) * 2.4, -9)), c((-2 + k, (k - 1.5) * 2.8, -15)), c((-2 + k, (k - 1.5) * 3, -19 - 4 * (k % 2)))], [3.2, 2.6, 0.6], "gore", "hips", count=6, sides=7)

    # What they tried against him
    for i, ((px, py, pz), way) in enumerate((((50, 84, 300), (0.7, 0.6, 0.45)), ((64, -66, 276), (0.8, -0.35, 0.5)), ((-40, -92, 350), (-0.4, -0.7, 0.7)), ((58, 70, 226), (0.85, 0.3, 0.2)))):
        way = np.array(way) / np.linalg.norm(way)
        p = np.array([px, py, pz], float)
        put(m, [tuple(p - way * 8), tuple(p + way * 26), tuple(p + way * 54)], [1.7] * 3, "wood", "body" if pz > 230 else "hips", count=5, sides=7, sub=0)
        for k in range(3):
            a = math.tau * k / 3
            side = np.cross(way, (0.3, 0.4, 0.9))
            side = side / np.linalg.norm(side) * math.cos(a) + np.cross(way, side / np.linalg.norm(side)) * math.sin(a)
            put(m, [tuple(p + way * 38 + side), tuple(p + way * 46 + side * 5), tuple(p + way * 56 + side * 4)], [0.6, 3.4, 1.2], "cloth", "body" if pz > 230 else "hips", count=5, sides=5, flat=0.2, sub=0, colors="IVORIES")
    for (px, py, pz), way, long in (((-44, 52, 352), (-0.45, 0.35, 0.82), 84), ((-58, -40, 330), (-0.6, -0.25, 0.75), 72)):
        blade = frame_at((px, py, pz), way, (0.6, 0.2, 0.3), 1.0)
        m.add(moved(blade, edge_blade([(0, -4.4, 4.4), (long * 0.5, -4.2, 4.2), (long, -4, 4)], 3.0)), "metal", bone="body", sub=0, rust=0.7)
        put(m, [blade((long, 0, -14)), blade((long + 1, 0, 0)), blade((long, 0, 14))], [3, 3.4, 3], "metal", "body", count=7, sides=8, colors="BRASSES", rust=0.4)
        put(m, [blade((long, 0, 0)), blade((long + 12, 0, 0)), blade((long + 24, 0, 0))], [2.8, 3, 3.6], "leather", "body", count=5, sides=8)

    # His gallows
    put(m, [(-58, 0, 214), (BEAM_X, 0, 300), (BEAM_X, 0, 420), (BEAM_X, 0, BEAM_Z + 20)], [11, 13, 13, 12], "wood", "body", count=14, sides=8, sub=1, share=1.2, tint=(0.74, 0.66, 0.64))
    put(m, [(BEAM_X, -196, BEAM_Z + 4), (BEAM_X, -90, BEAM_Z), (BEAM_X, 30, BEAM_Z + 1), (BEAM_X, 192, BEAM_Z - 5)], [11.5, 13, 13, 11], "wood", "body", count=18, sides=8, sub=1, share=1.3, tint=(0.74, 0.66, 0.64))
    for side in (1, -1):
        put(m, [(BEAM_X, 4 * side, BEAM_Z - 92), (BEAM_X, 44 * side, BEAM_Z - 46), (BEAM_X, 84 * side, BEAM_Z - 4)], [8, 8.4, 8], "wood", "body", count=8, sides=8, sub=1, tint=(0.74, 0.66, 0.64))
        rim(m, [(BEAM_X + 16 * math.cos(a), 190 * side + 4 * math.sin(a), BEAM_Z - 1 + 16 * math.sin(a)) for a in (math.tau * k / 10 for k in range(10))], 3.4, "body", closed=True, rust=0.9)
        # Chains that hold it on, across the chest and into the flesh
        links(m, [(BEAM_X + 8, 12 * side, 404), (-52, 50 * side, 392), (-8, 82 * side, 398), (44, 72 * side, 366), (64, 62 * side, 330), (76, 76 * side, 262), (42, 98 * side, 236), (-30, 92 * side, 240), (BEAM_X + 4, 20 * side, 262)], 11, "body", share=0.5)
    for a in range(0, 360, 36):
        t = math.radians(a)
        put(m, [(BEAM_X + 14 * math.cos(t), 14 * math.sin(t), 306), (BEAM_X + 24 * math.cos(t) + 6, 26 * math.sin(t), 290), (BEAM_X + 30 * math.cos(t) + 14, 34 * math.sin(t), 268 - 8 * (a % 5))], [5, 7, 3], "flesh", "body", count=7, sides=8, sub=1)
    for number, y0, rope, size, seed, hooded in ((1, -158, 26, 1.34, 5, True), (2, 150, 62, 1.36, 8, False), (3, -84, 74, 1.22, 7, False), (4, 80, 18, 1.24, 10, True)):
        strung_up(m, number, (BEAM_X - (4 if number > 2 else 0), y0, BEAM_Z - 10), rope, size, seed, hooded)

    m.blood((66, 0, 262), 40, 1.0)
    m.blood((84, 0, 205), 40, 0.9)
    m.blood((98, 0, 72), 40, 0.8)
    m.blood((x + 190, y, z + 100), 90, 0.95)
    m.blood((60, 0, 394), 36, 0.9)
    m.blood((66, 176, 180), 44, 0.9)
    m.blood((66, -176, 190), 44, 0.9)
    for side in (1, -1):
        m.blood((20, 72 * side, 20), 46, 0.8)
    m.blood((BEAM_X, 0, 300), 46, 0.95)
    m.palette, m.grain, m.mud = 80, 2.4, 40
