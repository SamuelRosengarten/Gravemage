"""The other three mini bosses of the open land, see wanderer_folk.py, and the two things that they leave standing around.

Each has one colour that nobody else wears: gaslight, violet and the green of a hunter.
"""

import math
import random

import numpy as np

import wanderers_two_acting
from brood import both, by_path, face, frame_at, hand, knot, moved, on_body, put, strands
from courtiers import human_bones
from figures import along, loft, share, sheet, skirt, smooth_step
from gallows_folk import links
from gravefolk import fur_collar
from oathbound import long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cylinder
from wanderer_folk import candle, thing_bones

GAS = (0.30, 0.86, 1.0)
CORE = (0.80, 0.98, 1.0)


def grip(m, at, bone, size=1.0, paint="hide", side=-1, **look):
    """A fist around a shaft along X."""
    x, y, z = at
    f = lambda a, out, up: (x + a * size, y + side * out * size, z + up * size)
    for i in range(4):
        a = -4.6 + i * 2.9
        put(m, [f(a, 3.4, 2), f(a + 0.3, 5.0, -1.0), f(a + 0.4, 2.0, -4.0), f(a + 0.3, -2.4, -3.3), f(a + 0.2, -3.6, 0.2)], [1.7 * size, 1.8 * size, 1.6 * size, 1.5 * size, 0.9 * size], paint, bone, count=9, sides=7, sub=1, **look)
    m.add(ball(6.0 * size, 3.8 * size, 4.0 * size, 11, 8), paint, f(-0.6, 1.8, 3.2), bone=bone, sub=1, **look)
    put(m, [f(3.6, 2, 4.6), f(5.4, -2, 3.8), f(5.0, -3.6, 0.4)], [1.7 * size, 1.7 * size, 0.9 * size], paint, bone, count=7, sides=7, sub=1, **look)


def coat_tails(m, hip_z, xs, half):
    """Two chains that carry the back of a coat. xs are (x, z) of the two bones and of the tip."""
    (x1, z1), (x2, z2), (x3, z3) = xs
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"tail_{s}1", (x1, half * side, z1), "hips")
        m.bone(f"tail_{s}2", (x2, half * 1.15 * side, z2), f"tail_{s}1")
        m.chain([f"tail_{s}1", f"tail_{s}2"], (x3, half * 1.25 * side, z3), 0.10, 1.1, behind=3)

    def weigh(p):
        s = "l" if p[1] > 0 else "r"
        up, mid = smooth_step(z1 - 12, z1 + 8, p[2]), smooth_step(z2 - 14, z2 + 10, p[2])
        return share(("hips", up), (f"tail_{s}1", (1 - up) * mid), (f"tail_{s}2", (1 - up) * (1 - mid)))
    return weigh


# The Lamplighter

def gas_flame(m, at, size, bone, glow=1.0):
    x, y, z = at
    put(m, [(x, y, z - size * 0.5), (x, y, z + size * 0.2), (x + size * 0.1, y, z + size * 1.0), (x, y, z + size * 1.9)], [size * 0.45, size * 0.8, size * 0.5, 0.05], "eye", bone, count=9, sides=9, sub=0, share=0.8, color=CORE, glow=glow)


def lantern(m, place, bone, lit=True, front=True, low=14.0, high=21.0, tall=38.0):
    """Four panes, a roof and a ring. In the space of the part: middle of the floor at the origin. Without `front` the front pane is broken."""
    iron = dict(colors="IRONS", rust=0.35)
    corner = lambda x, y, t: place((x * (low + (high - low) * t), y * (low + (high - low) * t), tall * t))
    size = place.size
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        put(m, [corner(x, y, -0.06), corner(x, y, 0.5), corner(x, y, 1.05)], [1.7 * size, 1.5 * size, 1.9 * size], "metal", bone, count=6, sides=6, sub=0, **iron)
    for t, r in ((0.0, 2.0), (1.0, 2.3)):
        ring = [corner(x, y, t) for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))]
        for a, b in zip(ring, ring[1:]):
            put(m, [a, b], [r * size] * 2, "metal", bone, count=4, sides=6, sub=0, **iron)
    for (ax, ay), (bx, by) in (((1, 1), (-1, 1)), ((-1, -1), (1, -1)), ((-1, 1), (-1, -1)), *([((1, 1), (1, -1))] if front else [])):
        grid = [[tuple(np.array(corner(ax, ay, t)) * (1 - u) + np.array(corner(bx, by, t)) * u) for u in (0, 0.33, 0.67, 1)] for t in (0.02, 0.35, 0.68, 0.98)]
        if lit:
            m.add(sheet(grid, 0.8 * size), "eye", bone=bone, sub=0, share=0.5, color=GAS, glow=0.62)
        else:
            m.add(sheet(grid, 0.8 * size), "glass", bone=bone, sub=0, share=0.5, color=(0.16, 0.30, 0.36))
        for u in (0.5,):
            put(m, [tuple(np.array(corner(ax, ay, t)) * (1 - u) + np.array(corner(bx, by, t)) * u) for t in (0, 0.5, 1)], [0.9 * size] * 3, "metal", bone, count=4, sides=5, sub=0, **iron)
    roof = loft([(0, 0, tall * 0.98, high + 3.5, high + 3.5), (0, 0, tall * 1.06, high + 4.5, high + 4.5), (0, 0, tall * 1.20, high * 0.72, high * 0.72), (0, 0, tall * 1.36, high * 0.42, high * 0.42), (0, 0, tall * 1.40, high * 0.5, high * 0.5), (0, 0, tall * 1.52, high * 0.3, high * 0.3), (0, 0, tall * 1.66, 0, 0)], 8, square=0.85, phase=0.5)
    m.add(moved(place, roof), "metal", bone=bone, sub=1, bevel=0.5, colors="IRONS", rust=0.25, share=1.1)
    hook = [place((0, 4.6 * math.cos(a), tall * 1.74 + 4.6 * math.sin(a))) for a in (math.tau * i / 10 for i in range(11))]
    put(m, hook, [1.1 * size] * 3, "metal", bone, count=16, sides=6, sub=0, **iron)


def lamplighter(m):
    """The city paid him by the flame. When it stopped paying he took them back, one after the other, and found that they kept him warm.
    His head is where the light was, and the light is where his dinner goes."""
    human_bones(m, hip=(0, 9.5, 98), knee=(5, 12, 54), ankle=(-1, 13, 9), shoulder=(0, 21, 152), elbow=(-5, 33, 114), hand=(16, 36, 80), neck=160)
    m.bone("jaw", (17, 0, 177), "head")
    for name, at, parent in (("hang1", (-9, 27, 100), "hips"), ("hang2", (-9, 29, 84), "hang1")):
        m.bone(name, at, parent)
    m.chain(["hang1", "hang2"], (-9, 30, 66), 0.14, 0.9)
    weigh = coat_tails(m, 98, ((-15, 88), (-23, 54), (-30, 16)), 11)
    spine = along(["hips", "body"], [96, 114])
    coat = dict(colors="GASLIGHTS", tint=(1.05, 1.05, 1.05))
    burnt = dict(colors="LIVID")

    # A long thin trunk, and in the middle of it a stove with a door
    trunk = [(0, 0, 90, 10, 14), (0, 0, 100, 11, 15), (1, 0, 112, 12, 15.5), (1, 0, 126, 11.5, 16), (0, 0, 140, 11.5, 19), (-1, 0, 150, 10, 21), (-1, 0, 156, 7, 12), (0, 0, 161, 0, 0)]
    m.add(loft(trunk, 18), "robe", bone=spine, sub=2, colors="SOOTS", tint=(1.25, 1.2, 1.3), lift=(90, 158, 0.15))
    m.add(ball(9, 13.5, 14, 16, 11), "metal", (8, 0, 114), bone=spine, sub=1, colors="IRONS", rust=0.55)
    m.add(ball(6.5, 10.4, 10.8, 14, 10), "eye", (12.8, 0, 114), bone=spine, sub=1, share=0.9, color=GAS, glow=0.85)
    m.add(ball(4.0, 5.4, 6.4, 10, 8), "eye", (16.6, 0, 113), bone=spine, sub=1, share=0.6, color=CORE, glow=1.0)
    ring = [(14.5, 12.4 * math.cos(a), 114 + 12.9 * math.sin(a)) for a in (math.tau * k / 16 for k in range(16))]
    rim(m, ring, 2.2, spine, closed=True, rust=0.4, colors="IRONS")
    for y in (-7.5, -2.6, 2.6, 7.5):
        long = 12.5 * math.sqrt(1 - (y / 13) ** 2)
        put(m, [(15, y, 114 - long), (21.5 - abs(y) * 0.2, y, 114), (15, y, 114 + long)], [1.2, 1.35, 1.2], "metal", spine, count=9, sides=6, sub=0, rust=0.4, colors="IRONS")
    # What did not fit through the door
    for y, long in ((-5, 20), (0.5, 27), (4.5, 15)):
        put(m, [(16, y, 104), (21, y, 99), (20, y * 1.2, 92), (17, y * 1.3, 101 - long)], [1.3, 1.9, 1.5, 0.5], "gore", spine, count=11, sides=7)

    # The coat: open in front, with two capes over the shoulders, all of it the blue of a flame that is too cold
    edge = lambda q: (np.abs(np.arctan2(q[:, 1], q[:, 0] + 1)) < 0.62) & (q[:, 2] < 150) | (q[:, 2] < 20)
    m.add(skirt([(0, 12.5, 21.5, 152), (0, 14, 20.5, 138), (1, 14.5, 18, 122), (0.5, 14.5, 17.5, 106), (0, 15, 19, 94)], 5, 0, 30, 0.02, math.radians(44), math.radians(316), 2.0), "robe", bone=spine, sub=2, pattern=edge, second="SOOTS", lift=(90, 155, 0.14), share=1.2, **coat)
    for side in (1, -1):
        a0, a1 = (40, 179) if side > 0 else (181, 320)
        m.add(skirt([(0, 15, 19.4, 97), (-1.5, 19, 23, 74), (-4, 23, 27, 48), (-7, 27, 31, 24), (-9, 29, 33, 11)], 31 + side, 10, 16, 0.07, math.radians(a0), math.radians(a1), 1.9), "robe", bone=weigh, sub=2, pattern=edge, second="SOOTS", fade=(70, 8), share=1.1, **coat)
    shoulder = lambda p: share(("body", 1 - 0.55 * smooth_step(17, 32, abs(p[1]))), (f"arm_{'l' if p[1] > 0 else 'r'}", 0.55 * smooth_step(17, 32, abs(p[1]))))
    for k, (low, wide, seed) in enumerate(((118, 9, 4), (132, 5, 8))):
        m.add(skirt([(-1, 8, 10, 161 + k), (-1, 15, 21, 155 + k * 1.5), (-1.5, 18 + k, 29 + k, 146 + k * 2), (-2, 19 + wide * 0.5, 32 + wide * 0.4, low)], seed, 6, 28, 0.05, math.radians(24), math.radians(336), 1.8), "robe", bone=shoulder, sub=2, lift=(110, 160, 0.20), share=1.1, **{**coat, "tint": (1.05 + k * 0.16,) * 3})
    both(m, [(7, 5, 158), (10, 10, 161), (4, 14, 166), (-6, 11, 168), (-11, 0, 169)], [2.0, 3.4, 3.8, 3.6, 3.2], "robe", "body", count=12, flat=0.5, sub=1, **coat)

    # The head, in the place of the flame. The front pane is broken, from the inside.
    put(m, [(0, 0, 154), (2, 0, 164), (5, 0, 174)], [6.5, 4.8, 5.0], "hide", along(["body", "head"], [156, 166]), count=9, sides=12, fuse="head", sub=2, **burnt)
    box_ = frame_at((3, 0, 168), (1, 0, 0.02), (-0.02, 0, 1), 1.0)
    lantern(m, box_, "head", front=False)
    head = frame_at((9, 0, 188), (1, 0, -0.10), (0.10, 0, 1), 1.18)
    face(m, head, "head", jaw="jaw", fuse="head", gape=1.25, seed=41, colors="LIVID", eyes=CORE)
    m.add(moved(head, ([(x + 7.2, y, z - 14) for x, y, z in ball(3.2, 4.4, 6.0, 10, 8)[0]], ball(3.2, 4.4, 6.0, 10, 8)[1])), "eye", bone="jaw", sub=1, share=0.6, color=CORE, glow=0.95)
    for i, (x, y, long) in enumerate(((11, -5, 15), (12, 3, 22), (9, 7, 12))):
        put(m, [head((x, y * 0.7, -21)), head((x + 1, y * 0.8, -25)), head((x - 1, y * 0.9, -24 - long))], [1.0, 1.5, 0.4], "wax" if i % 2 else "gore", "jaw", count=9, sides=7)
    for y, z, turn in ((-13, 3, 18), (14, 5, -24), (-16, 30, 150), (15, 29, 205)):
        # Splinters that stayed in the frame
        base = np.array(box_((15.5 + z * 0.16, y, z)))
        way = np.array([0, math.sin(math.radians(turn)) * 7, math.cos(math.radians(turn)) * 9])
        put(m, [tuple(base), tuple(base + way * 0.5), tuple(base + way)], [3.0, 2.0, 0.1], "eye", "head", count=4, sides=4, flat=0.3, sub=0, share=0.5, color=GAS, glow=0.5)

    # Arms like the brackets of a street lamp
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [122, 106])
        put(m, [f(-1, 14, 152), f(-1, 22, 151), f(-3, 28, 138), f(-5, 32, 124), f(-5, 33, 114), f(1, 34.4, 104), f(8, 35.4, 93)], [8, 9, 7.6, 6.6, 6.2, 6.6, 8.2], "robe", arm, count=20, sides=12, sub=2, lift=(90, 155, 0.14), **coat)
        rim(m, [f(*p) for p in ((8.4 + 3.0 * math.cos(a), 35.4 + 8.4 * math.sin(a), 92.5 + 7.6 * math.cos(a)) for a in (math.tau * k / 12 for k in range(12)))], 1.7, f"fore_{s}", paint="robe", closed=True, colors="SOOTS")
        put(m, [f(6, 35, 96), f(12, 35.8, 87), f(16, 36, 80)], [4.0, 3.2, 3.0], "hide", f"fore_{s}", count=7, sides=9, sub=1, **burnt)
    hand(m, 1, (16, 36, 80), (0.45, 0.02, -1), paint="hide", size=1.6, seed=6, curl=0.5, bloodied=(80, 52), **burnt)

    # The pole: a hook to open the lamps, and a hat for the flame. It fits over other things as well.
    hx, hy, hz = 16, -36, 80
    grip(m, (hx, hy, hz), "weapon", 1.35, **burnt)
    put(m, [(hx - 92, hy, hz), (hx, hy, hz), (hx + 104, hy, hz)], [1.9, 2.1, 1.9], "wood", "weapon", count=14, sides=8, sub=1, tint=(1.3, 1.1, 1.0), share=1.1)
    for x in (-90, -40, 44, 86):
        rim(m, [(hx + x, hy + 2.7 * math.cos(a), hz + 2.7 * math.sin(a)) for a in (math.tau * k / 8 for k in range(8))], 1.1, "weapon", closed=True, colors="IRONS", rust=0.4)
    put(m, [(hx + 100, hy, hz), (hx + 112, hy, hz + 2), (hx + 122, hy, hz + 9), (hx + 121, hy, hz + 18), (hx + 112, hy, hz + 20)], [2.2, 2.4, 2.2, 1.7, 0.2], "metal", "weapon", count=14, sides=7, sub=0, colors="IRONS", rust=0.2)
    cone = [(0, 0.0), (2, 3.2), (9, 6.2), (20, 11), (29, 16.5), (32, 17.6), (31, 15.2), (20, 9), (8, 3), (7, 0)]
    shape = loft([(0, 0, -d, r, r) for d, r in cone], 16)
    m.add(shape, "metal", (hx + 113, hy, hz - 1), bone="weapon", sub=1, colors="IRONS", rust=0.45, share=1.5)
    rim(m, [(hx + 113 + 17.8 * math.cos(a), hy + 17.8 * math.sin(a), hz - 33) for a in (math.tau * k / 16 for k in range(16))], 1.5, "weapon", closed=True, colors="GASLIGHTS", rust=0.0)
    m.blood((hx + 113, hy, hz - 32), 20, 1.0)

    # Long legs in black, and shoes that have been up every ladder
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        leg = along([f"leg_{s}", f"shin_{s}"], [62, 46])
        put(m, [f(0, 8.5, 98), f(1.5, 10, 82), f(4, 11.4, 66), f(5.6, 12, 54), f(2.6, 12.4, 40), f(0, 12.8, 24), f(-1, 13, 12)], [9.4, 8.2, 6.6, 5.6, 5.8, 4.8, 4.4], "robe", leg, count=20, sides=12, sub=2, colors="SOOTS", tint=(1.3, 1.25, 1.35))
        put(m, [f(-7, 13, 5), f(0, 13, 6.6), f(9, 13.8, 5), f(19, 14.6, 3.8), f(25, 15, 6)], [3.8, 5.0, 4.8, 3.8, 1.2], "leather", f"foot_{s}", count=13, sides=10, sub=1, tint=(0.7, 0.62, 0.66))
    # The belt, with everything he has put out today
    m.add(skirt([(0, 15.4, 19.8, 100), (0, 15.8, 20.2, 95)], 2, 0, 26, 0.0, thick=2.0), "leather", bone="hips", sub=1, tint=(0.9, 0.75, 0.7))
    for a, lit in ((64, 0), (96, 1), (-70, 1), (-104, 0), (150, 1)):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        candle(m, (17.5 * c, 22 * v, 84), (0.05 * c, 0.05 * v, 1), 9 + lit * 3, "hips", lit=False, thick=2.2)
        put(m, [(16 * c, 20.4 * v, 95), (17.5 * c, 22 * v, 89)], [0.7, 0.7], "rope", "hips", count=3, sides=5, sub=0, thick=0.6)
    swing = along(["hang1", "hang2"], [96, 78])
    links(m, [(-9, 27, 99), (-9, 29, 84), (-9, 30, 72)], 1.8, swing, rust=0.4)
    dead = frame_at((-9, 30, 52), (1, 0, 0), (0, 0, 1), 0.36)
    lantern(m, dead, "hang2", lit=False)
    m.blood((14, 0, 152), 13, 0.9)
    m.blood((16, 0, 98), 14, 1.0)
    m.blood((18, 8, 60), 16, 0.6)
    m.blood((18, 36, 66), 13, 1.0)
    m.grain, m.palette, m.mud = 1.1, 64, 14


def lamp_post(m):
    """One of his. It burns as long as he lets it."""
    thing_bones(m, 172)
    iron = dict(colors="IRONS", rust=0.5)
    m.add(loft([(0, 0, 0, 20, 20), (0, 0, 5, 19, 19), (0, 0, 7, 13, 13), (0, 0, 13, 11, 11), (0, 0, 17, 6, 6), (0, 0, 20, 5, 5), (0, 0, 20.5, 0, 0)], 10, square=0.3), "stone", bone="body", sub=1, share=1.2)
    put(m, [(0, 0, 15), (0, 0, 60), (0, 0, 112)], [4.2, 3.0, 3.0], "metal", "body", count=10, sides=8, sub=0, **iron)
    for z, r in ((26, 5.4), (64, 4.6), (106, 5.0)):
        rim(m, ring_at(0, 0, z, r, r, steps=10), 1.5, "body", closed=True, **iron)
    for k in range(4):
        # Four hands that hold it up, and hold on
        a = math.tau * k / 4 + 0.4
        c, v = math.cos(a), math.sin(a)
        put(m, [(3 * c, 3 * v, 98), (13 * c, 13 * v, 104), (13 * c, 13 * v, 115)], [1.4, 1.5, 1.2], "metal", "body", count=8, sides=6, sub=0, **iron)
    lantern(m, frame_at((0, 0, 114), (1, 0, 0), (0, 0, 1), 1.0), "body", lit=False, low=12, high=18, tall=33)
    for k, (a, z) in enumerate(((0.3, 9), (2.3, 10), (4.4, 9))):
        skull = frame_at((17 * math.cos(a), 17 * math.sin(a), z), (math.cos(a), math.sin(a), -0.1), (0, 0, 1), 0.72)
        m.add(moved(skull, ball(9, 8, 9, 10, 8)), "bone", bone="body", sub=1, fuse=f"skull{k}")
        m.add(moved(skull, ([(x + 5, y, z - 7) for x, y, z in ball(5, 5, 5, 8, 6)[0]], ball(5, 5, 5, 8, 6)[1])), "bone", bone="body", sub=1, fuse=f"skull{k}")
        for side in (1, -1):
            m.press(skull((9, side * 3.6, 0)), 2.6, 3.0, (-math.cos(a), -math.sin(a), 0), f"skull{k}")
    m.blood((8, 0, 20), 20, 0.9)
    m.palette = 40


# The Choir

NOTES = ("EMBERS", "COBALTS", "VERDIGRIS")
HEADINGS = (0, 120, 240)
LIGHTS = ((1.0, 0.20, 0.16), (0.30, 0.52, 1.0), (0.25, 1.0, 0.45))


def ruff(m, place, inner, outer, bone, colors, waves=15, high=3.4, lean=0.0):
    """A collar in folds, as wide as a plate."""
    steps, rows = waves * 4, []
    for t in (0.0, 0.5, 1.0):
        row = []
        for i in range(steps + 1):
            a = math.tau * (i % steps) / steps
            r = inner + (outer - inner) * t
            row.append(place((r * math.cos(a), r * math.sin(a), high * (0.35 + 0.65 * t) * math.sin(a * waves) + lean * t)))
        rows.append(row)
    m.add(sheet(rows, 1.1), "robe", bone=bone, sub=1, colors=colors, tint=(1.15, 1.15, 1.15), share=1.3, detail=0.3)


def choir(m):
    """Three boys who were never allowed to go home until they sang it right. They grew up in one robe, and then into it. What was their
    breath goes through the pipes on their back, and they have only one pair of lungs."""
    human_bones(m, hip=(0, 10, 62), knee=(4, 11, 34), ankle=(-1, 11, 8), shoulder=(2, 26, 112), elbow=(8, 42, 88), hand=(32, 26, 92), neck=124, weapon=False)
    turn = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)))
    for k in (1, 2):
        c, v = turn(HEADINGS[k])
        m.bone(f"head{k + 1}", (0, 0, 124), "body")
    for k, name in enumerate(("jaw", "jaw2", "jaw3")):
        c, v = turn(HEADINGS[k])
        m.bone(name, (41 * c, 41 * v, 153), "head" if k == 0 else f"head{k + 1}")
    for i in range(6):
        c, v = turn(30 + i * 60)
        m.bone(f"hem{i}", (19 * c, 19 * v, 58), "hips")
        m.chain([f"hem{i}"], (46 * c, 46 * v, 6), 0.24, 1.0)
    m.extra = wanderers_two_acting.three_heads
    spine = along(["hips", "body"], [60, 80])
    cloth = dict(colors="VIOLETS", tint=(1.12, 1.08, 1.12))

    def hem(p):
        t = smooth_step(64, 30, p[2])
        a = math.degrees(math.atan2(p[1], p[0]))
        pairs = [("hips", 1 - t + 1e-3)]
        for i in range(6):
            away = abs((a - (30 + i * 60) + 180) % 360 - 180)
            pairs.append((f"hem{i}", t * max(0.0, 1 - away / 62)))
        return share(*pairs)

    # One robe for three, in folds like a curtain that nobody has ever seen open
    trunk = [(0, 0, 58, 21, 24), (0, 0, 74, 20, 23), (0, 0, 92, 21, 25), (0, 0, 106, 22, 27), (0, 0, 116, 18, 22), (0, 0, 124, 11, 13), (0, 0, 128, 0, 0)]
    trim = lambda q: np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0]) * 1.5 + 0.0)) < 0.10
    m.add(loft(trunk, 24), "robe", bone=spine, sub=2, lift=(60, 126, 0.18), pattern=trim, second="IVORIES", **cloth)
    low = lambda q: (q[:, 2] < 13) | (np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0]) * 1.5)) < 0.07)
    m.add(skirt([(0, 21, 24, 72), (0, 26, 28.5, 56), (0, 34, 36, 38), (0, 43, 45, 20), (0, 50, 51, 4)], 12, 6, 54, 0.075, thick=1.8), "robe", bone=hem, sub=2, fade=(50, 2), share=1.5, pattern=low, second="IVORIES", **cloth)
    # The surplice: white once, and it was the only thing that they shared gladly
    m.add(skirt([(0, 13, 15, 123), (0, 24, 28, 113), (0, 27, 32, 98), (0, 30, 34, 84), (0, 33, 36, 72)], 23, 9, 42, 0.07, thick=1.5), "robe", bone=spine, sub=2, colors="BANDAGES", tint=(1.12, 1.06, 1.12), lift=(70, 120, 0.16), share=1.2)

    # Necks, ruffs and heads, each one looking for the audience in another direction
    for k in range(3):
        c, v = turn(HEADINGS[k])
        bone, jaw = ("head", "jaw") if k == 0 else (f"head{k + 1}", f"jaw{k + 1}")
        own = f"boy{k}"
        at = lambda out, up, aside=0.0: (out * c - aside * v, out * v + aside * c, up)
        far = lambda p, c=c, v=v: p[0] * c + p[1] * v
        weight = lambda p, bone=bone, far=far: share(("body", 1 - smooth_step(8, 17, far(p))), (bone, smooth_step(8, 17, far(p))))
        put(m, [at(3, 114), at(13, 127), at(24, 142), at(34, 154)], [8, 5.8, 5.0, 5.4], "skin", weight, count=14, sides=11, fuse=own, sub=2, colors="PORCELAIN")
        for side in (1, -1):
            put(m, [at(11, 118, side * 4), at(22, 135, side * 4.6), at(34, 151, side * 4)], [1.0, 1.5, 1.0], "skin", weight, count=9, sides=6, fuse=own, sub=1, colors="PORCELAIN")
        plate = frame_at(at(24, 141), (c * 0.80, v * 0.80, -0.60), (c * 0.60, v * 0.60, 0.80), 1.0)
        ruff(m, plate, 6.0, 31.0, bone, NOTES[k], high=4.2, lean=3.0)
        head = frame_at(at(40, 165), (c, v, 0.10), (-c * 0.10, -v * 0.10, 1), 1.20)
        face(m, head, bone, jaw=jaw, fuse=own, gape=1.15, seed=51 + k, colors="PORCELAIN", eyes=LIGHTS[k])
        # A cap in the colour of his note, and what they sewed over his ears
        cap = [(-1, 0, 2.0, 10.9, 9.4), (-1, 0, 5, 10.8, 9.4), (-1.4, 0, 8.6, 8.8, 7.8), (-2, 0, 11.0, 4.6, 4.2), (-2, 0, 11.8, 0, 0)]
        m.add(moved(head, loft(cap, 16)), "robe", bone=bone, sub=1, colors=NOTES[k], tint=(1.15, 1.15, 1.15), detail=0.3)
        m.add(moved(head, ball(2.3, 2.3, 2.3, 8, 6)) if False else moved(head, ([(x - 2, y, z + 13) for x, y, z in ball(2.4, 2.4, 2.4, 8, 6)[0]], ball(2.4, 2.4, 2.4, 8, 6)[1])), "robe", bone=bone, sub=1, colors=NOTES[k], tint=(1.2, 1.2, 1.2))
        for side in (1, -1):
            put(m, [head((3, side * 8.6, 3)), head((3.4, side * 9.0, -6)), head((6.5, side * 6.2, -12))], [1.0, 1.0, 1.0], "cloth", bone, count=7, sides=6, colors="BANDAGES")
            put(m, [head((9.8, side * 3.7, -2.4)), head((10.6, side * 4.0, -7)), head((9.0, side * 4.5, -14))], [0.9, 0.8, 0.3], "gore", bone, count=7, sides=5, sub=0)
        for i, (y, long) in enumerate(((-3, 12), (1, 19), (4, 9))):
            put(m, [head((11.5, y, -20.5)), head((12.5, y, -24)), head((10.5, y, -23 - long))], [1.0, 1.4, 0.4], "gore", jaw, count=8, sides=6)
        m.blood(head((11, 0, -14)), 7, 0.9)
        m.blood(at(33, 133), 9, 0.7)

    # The organ: seven windpipes, and none of them is from the three
    for k, (x, y, r, high) in enumerate(((0, 0, 5.4, 208), (-7.5, 5.5, 4.4, 194), (-7.5, -5.5, 4.4, 198), (7.5, 5.0, 3.9, 184), (7.5, -5.0, 3.9, 180), (-1, 10.5, 3.4, 174), (-1, -10.5, 3.4, 170))):
        base = 118
        rows = [(x * 0.8, y * 0.8, base, r * 0.8, r * 0.8)]
        count = int((high - base) / 7)
        for i in range(count):
            z = base + 4 + i * 7
            swell = 1.0 + 0.10 * (i / count)
            rows += [(x * (1 + 0.012 * i), y * (1 + 0.012 * i), z, r * swell * 1.12, r * swell * 1.12), (x * (1 + 0.012 * i), y * (1 + 0.012 * i), z + 3.5, r * swell * 0.92, r * swell * 0.92)]
        tx, ty = x * (1 + 0.012 * count), y * (1 + 0.012 * count)
        rows += [(tx, ty, high, r * 1.45, r * 1.45), (tx, ty, high + 1, r * 1.5, r * 1.5), (tx, ty, high - 1, r * 1.05, r * 1.05), (tx, ty, high - 9, r * 0.8, r * 0.8), (tx, ty, high - 10, 0, 0)]
        m.add(loft(rows, 10), "bone", bone="body", sub=1, share=0.8)
        m.add(ball(r * 0.95, r * 0.95, 1.4, 9, 5), "gore", (tx, ty, high - 4), bone="body", sub=0, tint=(0.4, 0.3, 0.34), share=0.4)
        m.blood((tx, ty, high - 6), 8, 0.9)
    for z, r in ((136, 14), (160, 13)):
        put(m, [(r * math.cos(a), (r + 1.5) * math.sin(a), z + math.sin(a * 2)) for a in (math.tau * k / 14 for k in range(15))], [1.6] * 3, "rope", "body", count=32, sides=7, thick=1.6)

    # The pair of arms that conducts
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [40, 34], 1) if False else by_path([f(2, 26, 112), f(8, 42, 88), f(32, 26, 92)], [f"arm_{s}", f"fore_{s}"], [0.5])
        put(m, [f(0, 18, 113), f(3, 27, 110), f(7, 37, 97), f(10, 41, 88), f(18, 36, 88), f(25, 31, 89)], [8, 9.4, 9.0, 9.6, 11.0, 13.0], "robe", arm, count=18, sides=14, sub=2, lift=(70, 120, 0.16), **cloth)
        put(m, [f(12, 39, 89), f(24, 31, 91), f(32, 26, 92)], [3.4, 2.7, 2.5], "skin", f"fore_{s}", count=8, sides=9, sub=1, colors="PORCELAIN", fuse=f"hand{s}")
        hand(m, side, f(32, 26, 92), f(0.86, -0.2, 0.34), paint="skin", size=1.45, seed=61 + side, curl=0.3, spread_out=1.3, front=(0, 0, 1), colors="PORCELAIN", fuse=f"hand{s}")
        m.blood(f(40, 24, 95), 9, 0.9)
    # Four more, which still pray
    for a, seed in ((92, 3), (148, 5), (212, 7), (268, 9)):
        c, v = turn(a)
        put(m, [(20 * c, 22 * v, 94), (29 * c, 31 * v, 90), (35 * c, 37 * v, 97)], [6.4, 7.0, 7.6], "robe", "body", count=8, sides=10, sub=1, **cloth)
        hand(m, 1 if seed % 4 == 3 else -1, (35 * c, 37 * v, 97), (c * 0.4, v * 0.4, 1), paint="skin", size=1.15, seed=seed, curl=0.5, claws=None, fuse=None, bone="body", front=(-v, c, 0), colors="PORCELAIN")
    # Shoes, for the look of it
    for side, s in ((1, "l"), (-1, "r")):
        put(m, [(0, 10 * side, 62), (4, 11 * side, 36), (0, 11 * side, 9)], [7, 5, 4], "robe", along([f"leg_{s}", f"shin_{s}"], [40, 28]), count=8, sides=9, sub=1, colors="SOOTS")
        put(m, [(-4, 11 * side, 4), (3, 11 * side, 5), (13, 12 * side, 3.4)], [3.4, 4.4, 3.0], "leather", f"foot_{s}", count=7, sides=9, sub=1)
    m.blood((28, 6, 100), 11, 0.9)
    m.blood((40, 14, 20), 20, 0.8)
    m.blood((-20, -36, 20), 26, 0.8)
    m.blood((-16, 34, 30), 18, 0.7)
    m.palette, m.mud = 72, 9


# The Huntsman

def antler(m, side, bone):
    """Twelve points. He counts them every morning."""
    f = lambda *p: (p[0], p[1] * side, p[2])
    look = dict(tint=(1.05, 1.0, 0.95))
    beam = [f(5, 6, 170), f(-4, 15, 180), f(-12, 30, 192), f(-10, 46, 206), f(0, 56, 222), f(12, 57, 234)]
    put(m, beam, [3.6, 3.3, 3.0, 2.7, 2.2, 0.3], "bone", bone, count=20, sides=8, sub=1, share=1.3, **look)
    m.add(ball(4.6, 4.6, 3.4, 10, 7), "bone", f(4, 7, 171), bone=bone, sub=1, **look)
    for root, mid, tip, r in (((-2, 13, 178), (12, 17, 182), (24, 18, 192), 2.3), ((-10, 26, 189), (2, 32, 196), (14, 33, 208), 2.3), ((-12, 32, 194), (-24, 36, 204), (-28, 37, 218), 2.1),
                              ((-10, 46, 206), (-20, 54, 216), (-22, 58, 230), 2.0), ((-5, 51, 213), (4, 66, 220), (8, 74, 230), 1.9)):
        put(m, [f(*root), f(*mid), f(*tip)], [r, r * 0.8, 0.2], "bone", bone, count=9, sides=7, sub=1, **look)
    m.blood(f(20, 18, 190), 7, 0.9)
    m.blood(f(10, 56, 232), 9, 1.0)
    # Rags of what he has run through
    put(m, [f(-11, 40, 200), f(-12, 41, 190), f(-9, 42, 178)], [1.2, 2.0, 0.3], "gore", bone, count=8, sides=6, flat=0.5)


def huntsman(m):
    """His horse went through the ice under him and he could not bear to leave it there. He wears its head, he carries its saddle, and he
    holds his own reins. Something has to be hunted, or it was all for nothing."""
    human_bones(m, hip=(0, 11, 80), knee=(6, 14, 45), ankle=(-2, 15, 9), shoulder=(0, 25, 126), elbow=(-5, 38, 96), hand=(17, 38, 70), neck=134)
    m.bone("jaw", (16, 0, 150), "head")
    for name, at, parent in (("mane1", (-10, 0, 156), "head"), ("mane2", (-20, 0, 136), "mane1"), ("tail1", (-20, 0, 86), "hips"), ("tail2", (-34, 0, 62), "tail1"), ("iron_l", (-22, 24, 108), "body"), ("iron_r", (-22, -24, 108), "body")):
        m.bone(name, at, parent)
    m.chain(["mane1", "mane2"], (-26, 0, 112), 0.16, 1.0, behind=-3)
    m.chain(["tail1", "tail2"], (-42, 0, 22), 0.08, 1.2, behind=-2)
    m.chain(["iron_l"], (-24, 29, 76), 0.20, 0.7)
    m.chain(["iron_r"], (-24, -29, 76), 0.20, 0.7)
    weigh = coat_tails(m, 80, ((-12, 74), (-18, 52), (-22, 30)), 12)
    spine = along(["hips", "body"], [78, 96])
    green = dict(colors="HUNTERS", tint=(0.86, 0.82, 0.84))
    strap = dict(colors="STRAPS", tint=(1.15, 1.0, 0.95))

    # A chest like a barrel in a hunting coat, and a waistcoat that was white this morning
    trunk = [(0, 0, 74, 13, 17), (0, 0, 84, 13, 17), (1, 0, 96, 14.5, 18.5), (2, 0, 110, 17, 22), (0, 0, 121, 15, 24), (-1, 0, 130, 11, 17), (1, 0, 136, 0, 0)]
    m.add(loft(trunk, 20), "robe", bone=spine, sub=2, colors="BANDAGES", tint=(0.9, 0.82, 0.78), lift=(74, 132, 0.12))
    for i, z in enumerate((88, 96, 104, 112)):
        m.add(ball(1.5, 1.7, 1.7, 7, 5), "bone", on_body(trunk, 0, z, 0.8), bone=spine, sub=0)
    edge = lambda q: (np.abs(np.arctan2(q[:, 1], q[:, 0])) < 0.62) | (q[:, 2] < 34)
    m.add(skirt([(0, 13, 20, 132), (0, 17.5, 26.5, 122), (2, 19.5, 24, 109), (1, 17, 20.5, 96), (0, 15.6, 19.6, 84), (0, 16.4, 20.4, 76)], 6, 0, 30, 0.015, math.radians(33), math.radians(327), 2.1), "robe", bone=spine, sub=2, pattern=edge, second="LEATHERS", lift=(74, 132, 0.18), share=1.2, **green)
    for side in (1, -1):
        a0, a1 = (34, 178) if side > 0 else (182, 326)
        m.add(skirt([(0, 16.6, 20.6, 80), (-1, 20, 24, 66), (-3, 23, 27, 50), (-5, 25, 29, 32)], 17 + side, 8, 14, 0.06, math.radians(a0), math.radians(a1), 1.9), "robe", bone=weigh, sub=2, pattern=edge, second="LEATHERS", fade=(58, 26), share=1.0, **green)
    m.add(skirt([(0, 16.6, 20.8, 89), (0, 17, 21.2, 82)], 2, 0, 26, 0.0, thick=2.2), "leather", bone="hips", sub=1, **strap)
    m.add(box(2.2, 8, 8, 0.1), "metal", (17.4, 0, 85.5), bone="hips", sub=0, colors="IRONS", rust=0.3)

    # The head of his horse, boiled clean from the eyes down, with the hide of the neck drawn over his shoulders
    skull = frame_at((8, 0, 158), (0.84, 0, -0.54), (0.54, 0, 0.84), 1.0)
    bone = dict(fuse="horse", sub=2, tint=(1.06, 1.02, 0.98))
    m.add(moved(skull, ball(14, 10.5, 11, 16, 12)), "bone", bone="head", **bone)
    put(m, [skull(p) for p in ((5, 0, 1), (18, 0, 0), (31, 0, -1), (42, 0, -2.5), (48, 0, -4))], [9.6, 7.8, 6.0, 5.6, 4.0], "bone", "head", count=14, sides=12, **bone)
    for side in (1, -1):
        s = lambda *p: skull((p[0], p[1] * side, p[2]))
        put(m, [s(14, 6.5, 4.5), s(6, 10.0, 5.0), s(-3, 10.6, 1)], [1.8, 2.6, 1.8], "bone", "head", count=9, sides=7, **bone)
        put(m, [s(24, 6.4, -3), s(13, 9.4, -3.6), s(0, 10.8, -3)], [1.5, 2.3, 1.5], "bone", "head", count=9, sides=7, **bone)
        m.press(s(8.5, 10.4, 0.8), (4.6, 4.2, 4.2), 5.0, tuple(-side * skull.axes[:, 1]), "horse")
        m.press(s(43, 4.6, 1.5), (5.4, 3.0, 2.6), 3.2, tuple(-side * skull.axes[:, 1]), "horse")
        m.add(moved(skull, ([(x + 8.5, y + side * 7.2, z + 0.8) for x, y, z in ball(2.5, 2.2, 2.5, 10, 8)[0]], ball(2.5, 2.2, 2.5, 10, 8)[1])), "eye", bone="head", sub=1, share=0.7, color=(0.62, 1.0, 0.30), glow=0.9)
        for i in range(8):
            x = 19 + i * 3.6 + (2 if i > 5 else 0)
            put(m, [s(x, 4.6 - i * 0.22, -5.2), s(x + 0.3, 4.8 - i * 0.22, -8.6)], [1.6, 1.25], "bone", "head", count=3, sides=6, sub=0, share=0.8, tint=(0.9, 0.82, 0.66))
            put(m, [s(x - 1, 4.0 - i * 0.2, -12.6), s(x - 0.8, 4.2 - i * 0.2, -9.8)], [1.6, 1.2], "bone", "jaw", count=3, sides=6, sub=0, share=0.8, tint=(0.9, 0.82, 0.66))
        put(m, [s(-4, 8.4, -5), s(4, 7.8, -12), s(18, 5.2, -14.5), s(34, 3.2, -13.5), s(44, 1.2, -12.5)], [3.0, 3.6, 2.6, 2.2, 1.8], "bone", "jaw", count=14, sides=8, fuse="jawbone", sub=1, tint=(1.0, 0.95, 0.9))
        # The bridle is still on. The reins go to his own belt.
        for a, b in (((40, 0), (40, 7.4)), ((13, 0), (13, 10.6))):
            put(m, [s(a[0], 0, 7.6 - a[0] * 0.03), s(b[0], b[1] * 0.8, 5), s(b[0], b[1], -2), s(b[0] - 1, b[1] * 0.8, -8)], [1.3] * 3, "leather", "head", count=10, sides=6, flat=0.45, sub=0, **strap)
        put(m, [s(40, 7.6, -1), s(27, 8.4, -1), s(13, 10.8, -0.5)], [1.2] * 3, "leather", "head", count=9, sides=6, flat=0.5, sub=0, **strap)
        rim(m, [s(40 + 2.6 * math.cos(a), 7.8, -3 + 2.6 * math.sin(a)) for a in (math.tau * k / 8 for k in range(8))], 0.9, "head", closed=True, colors="IRONS", rust=0.5)
        put(m, [s(40, 8.2, -5), (33, side * 14, 118), (24, side * 17, 98), (17, side * 12, 86)], [1.0] * 3, "leather", along(["hips", "body", "head"], [84, 108, 130]), count=18, sides=6, flat=0.5, sub=0, **strap)
        # Ears that still listen
        put(m, [s(-4, 7, 8), s(-5, 9.5, 14), s(-3, 10.5, 21)], [2.6, 3.0, 0.3], "fur", "head", count=7, sides=7, flat=0.5, sub=1)
        antler(m, side, "head")
    m.add(moved(skull, ([(x + 15, y, z - 8) for x, y, z in ball(15, 4.2, 3.4, 12, 8)[0]], ball(15, 4.2, 3.4, 12, 8)[1])), "gore", bone="jaw", sub=1, tint=(0.42, 0.34, 0.38))
    neck = along(["body", "head"], [132, 148])
    put(m, [(-2, 0, 124), (-3, 0, 138), (1, 0, 152), (5, 0, 160)], [16, 12.5, 11.5, 10.5], "fur", neck, count=12, sides=14, sub=2)
    locks = []
    for i in range(13):
        t = i / 12
        locks.append(((3 - 17 * t, 3.0 * math.sin(i * 2.3), 170 - 44 * t ** 1.3), (-0.75, 0.55 * math.sin(i * 2.3), 0.5)))
    strands(m, locks, 71, along(["mane2", "mane1", "head"], [128, 146, 164]), 34, width=3.2, wild=2.2, tint=(1.35, 0.9, 0.8))
    for i in range(9):
        a = math.radians(-120 + i * 30)
        put(m, [(17 * math.cos(a) - 1, 21 * math.sin(a), 133), (21 * math.cos(a) - 1, 27 * math.sin(a), 125), (21 * math.cos(a) - 1, 28 * math.sin(a), 114 - 5 * (i % 2))], [4.0, 5.2, 0.5], "fur", "body", count=8, sides=8, flat=0.5, sub=1)

    # The saddle, where a rider would be if he could ride himself
    seat = []
    for i, (z, x, wide) in enumerate(((132, -24, 9), (127, -27, 12), (118, -23.5, 14), (106, -23, 16), (96, -25.5, 15), (91, -31, 11))):
        seat.append([(x - 4.0 * (1 - u * u) + (2 if i in (0, 5) else 0), u * wide * 1.15, z - 1.5 * u * u) for u in np.linspace(-1, 1, 9)])
    m.add(sheet(seat, 4.0), "leather", bone="body", sub=2, colors="STRAPS", tint=(1.5, 0.95, 0.75), share=1.2)
    put(m, [(-25, -8, 132), (-30, 0, 136), (-25, 8, 132)], [2.4, 3.4, 2.4], "leather", "body", count=9, sides=8, sub=1, colors="STRAPS", tint=(1.5, 0.95, 0.75))
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        m.add(sheet([[(-19 - 2 * u, side * (15 + 9 * u), z - 4 * u) for u in (0, 0.5, 1)] for z in (122, 110, 98, 88)], 2.0), "leather", bone="body", sub=1, colors="STRAPS", tint=(1.4, 0.9, 0.72))
        put(m, [f(-10, 12, 130), f(10, 19, 128), f(20, 14, 114), f(19, 5, 100)], [2.4, 2.6, 2.6, 2.2], "leather", "body", count=16, sides=7, flat=0.45, sub=1, **strap)
        put(m, [f(-22, 24, 109), f(-23, 27, 97), f(-24, 28.6, 86)], [1.7] * 3, "leather", f"iron_{s}", count=8, sides=6, flat=0.4, sub=0, **strap)
        loop = [f(-24 + 6.5 * math.cos(a), 29, 78 + 7.5 * math.sin(a)) for a in (math.radians(d) for d in range(-50, 231, 28))]
        put(m, [*loop, loop[0]], [1.3] * 3, "metal", f"iron_{s}", count=22, sides=6, sub=0, colors="STEELS", rust=0.2)
    # In one of the stirrups there is still a boot, and the boot is not empty
    put(m, [(-30, -29, 75), (-23, -29, 75.5), (-15, -29.5, 73)], [3.6, 4.4, 3.2], "leather", "iron_r", count=8, sides=9, sub=1, tint=(0.7, 0.55, 0.5))
    put(m, [(-29, -29, 76), (-29, -29, 86), (-28.5, -29, 94)], [3.8, 4.4, 5.0], "leather", "iron_r", count=8, sides=10, sub=1, tint=(0.7, 0.55, 0.5))
    m.add(ball(4.6, 4.6, 2.6, 10, 6), "gore", (-28.5, -29, 94), bone="iron_r", sub=1)
    long_bone(m, (-28.5, -29, 90), (-27, -29, 101), 1.3, "iron_r")
    m.blood((-28, -29, 92), 10, 1.0)
    # A tail. It was attached with care.
    strands(m, [((-19 - i % 3, (i - 5) * 0.9, 88 - (i % 2) * 2), (-1, 0.12 * (i - 5), 0.5)) for i in range(11)], 77, along(["tail2", "tail1"], [48, 76]), 62, width=3.6, wild=1.6, tint=(1.35, 0.9, 0.8))

    # Arms and the spear for boars, which is long enough for anything that runs at him
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        arm = along([f"arm_{s}", f"fore_{s}"], [104, 90])
        put(m, [f(-1, 17, 126), f(-1, 26, 125), f(-3, 33, 114), f(-5, 37, 102), f(-5, 38, 96), f(2, 38.4, 87), f(9, 38.2, 79)], [11, 12.4, 10.6, 8.8, 8.4, 7.8, 6.8], "robe", arm, count=20, sides=13, sub=2, lift=(74, 130, 0.16), **green)
        put(m, [f(3, 38.4, 86), f(10, 38.2, 78), f(15, 38, 72)], [8.0, 8.6, 6.6], "leather", f"fore_{s}", count=8, sides=12, sub=1, tint=(1.1, 0.9, 0.8))
    hx, hy, hz = 17, -38, 70
    grip(m, (hx, hy, hz), "weapon", 1.45, paint="leather", tint=(1.1, 0.9, 0.8))
    put(m, [(hx - 78, hy, hz), (hx, hy, hz), (hx + 76, hy, hz)], [2.2, 2.6, 2.4], "wood", "weapon", count=12, sides=8, sub=1, tint=(1.1, 0.95, 0.85))
    for k in range(5):
        x = hx + 22 + k * 4.2
        rim(m, [(x + a * 0.5, hy + 3.0 * math.cos(a), hz + 3.0 * math.sin(a)) for a in (math.tau * i / 8 for i in range(8))], 1.1, "weapon", paint="leather", closed=True, **strap)
    from figures import edge_blade
    leaf = edge_blade([(0, -2.4, 2.4), (6, -4, 4), (14, -9.5, 9.5), (24, -8.6, 8.6), (38, -5, 5), (52, 0, 0)], 3.4, 0.25, ((20, 1, 1.6), (30, -1, 1.4)))
    m.add((([(x + hx + 76, y + hy, z + hz) for x, y, z in leaf[0]]), leaf[1]), "metal", bone="weapon", sub=0, colors="STEELS", rust=0.15, share=1.8, path=[(hx + 76, hy, hz), (hx + 128, hy, hz)])
    for side in (1, -1):
        put(m, [(hx + 78, hy, hz), (hx + 79, hy, hz + side * 9), (hx + 83, hy, hz + side * 15)], [2.2, 1.9, 0.6], "metal", "weapon", count=7, sides=7, sub=0, colors="STEELS", rust=0.2)
    put(m, [(hx + 76, hy, hz - 2), (hx + 72, hy + 1, hz - 12), (hx + 73, hy, hz - 24)], [1.2, 2.2, 0.3], "gore", "weapon", count=8, sides=6, flat=0.6)
    m.blood((hx + 108, hy, hz), 22, 1.0)

    # The horn, in the other hand
    hand(m, 1, (17, 38, 70), (0.5, 0.0, -1), paint="leather", size=1.5, seed=9, curl=1.0, claws=None, fuse=None, tint=(1.1, 0.9, 0.8))
    horn = [(6, 42, 57), (18, 42, 52), (31, 42, 53), (42, 42, 61), (47, 42, 74)]
    put(m, horn, [1.5, 2.8, 4.4, 6.4, 9.6], "horn", "palm_l", count=18, sides=12, sub=1, tint=(1.5, 1.4, 1.2), share=1.3)
    m.add(ball(7.6, 7.6, 2.4, 12, 6), "gore", (48, 42, 78.6), (0, 14, 0), bone="palm_l", sub=1, tint=(0.22, 0.16, 0.2))
    for at, r in (((47.6, 42, 77), 9.6), ((24, 42, 52), 4.4)):
        rim(m, [(at[0] + r * math.cos(a) * 0.95, at[1] + r * math.sin(a), at[2] - r * math.cos(a) * 0.33) for a in (math.tau * k / 12 for k in range(12))], 1.1, "palm_l", closed=True, colors="STEELS", rust=0.1)

    # Breeches, boots to the knee, spurs for nobody
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: (p[0], p[1] * side, p[2])
        leg = along([f"leg_{s}", f"shin_{s}"], [53, 38])
        put(m, [f(0, 10, 80), f(1, 13, 70), f(4, 14.5, 58), f(6.6, 14.4, 47)], [13, 13.4, 10.6, 7.6], "robe", leg, count=12, sides=13, sub=2, colors="BANDAGES", tint=(0.78, 0.7, 0.62))
        put(m, [f(6.4, 14.2, 50), f(5, 14.2, 42), f(1.4, 14.6, 30), f(-1.6, 15, 18), f(-2, 15, 9)], [9.4, 8.2, 8.0, 6.2, 5.6], "leather", f"shin_{s}", count=14, sides=13, sub=2, tint=(0.75, 0.6, 0.55))
        rim(m, [f(*p) for p in ring_at(6.2, 14.2, 49.6, 9.6, 9.6, steps=12)], 1.7, f"shin_{s}", paint="leather", closed=True, **strap)
        put(m, [f(-8, 15, 5), f(0, 15, 7), f(9, 16, 5.4), f(19, 17, 4)], [4.4, 5.8, 5.6, 3.8], "leather", f"foot_{s}", count=10, sides=11, sub=1, tint=(0.7, 0.56, 0.52))
        put(m, [f(-7, 15, 11), f(-13, 15, 12), f(-17, 15, 13)], [1.1, 1.1, 0.9], "metal", f"foot_{s}", count=5, sides=6, sub=0, colors="STEELS", rust=0.2)
        for k in range(5):
            a = math.tau * k / 5
            put(m, [f(-17, 15, 13), f(-17 + 4.4 * math.cos(a), 15, 13 + 4.4 * math.sin(a))], [1.0, 0.1], "metal", f"foot_{s}", count=3, sides=5, sub=0, colors="STEELS", rust=0.2)
    # Today's bag, by the wrists
    for y, seed, x in ((18, 4, 9), (21, 6, 2)):
        hand(m, 1, (x + 8, y, 66), (0.1, 0.05, -1), paint="hide", size=1.1, seed=seed, curl=0.9, claws=None, fuse=None, bone="hips", colors="STRANGLED")
        put(m, [(x + 7, y * 0.96, 80), (x + 8, y, 73), (x + 8, y, 66)], [0.9, 2.7, 2.5], "gore", "hips", count=6, sides=7, sub=0)
        m.blood((x + 8, y, 70), 8, 1.0)
    m.blood(skull((40, 0, -6)), 15, 0.9)
    m.blood((18, 0, 104), 18, 1.0)
    m.blood((20, 4, 74), 13, 0.8)
    m.blood((8, 15, 24), 14, 0.7)
    m.blood((8, -15, 20), 16, 0.8)
    m.palette, m.mud = 72, 14


def jaw_trap(m):
    """Iron, patient, and not particular."""
    thing_bones(m, 18)
    m.bone("jaw_l", (0, 2, 5), "body")
    m.bone("jaw_r", (0, -2, 5), "body")
    m.extra = wanderers_two_acting.snap
    iron = dict(colors="IRONS", rust=0.75, tint=(1.15, 0.72, 0.66))
    for a in (0, 90):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(-46 * c, -46 * v, 2.4), (0, 0, 3.2), (46 * c, 46 * v, 2.4)], [2.6, 3.0, 2.6], "metal", "body", count=8, sides=6, flat=0.6, sub=0, **iron)
    m.add(loft([(0, 0, 3, 11, 11), (0, 0, 6, 12, 12), (0, 0, 7, 11, 11), (0, 0, 7.2, 0, 0)], 14), "metal", bone="body", sub=0, bevel=0.5, **iron)
    m.add(ball(6, 5, 2.4, 9, 6), "gore", (0, 0, 8), bone="body", sub=1)
    for side, name in ((1, "jaw_l"), (-1, "jaw_r")):
        arc = [(40 * math.cos(a), side * (2 + 38 * math.sin(a)), 5) for a in (math.pi * k / 14 for k in range(15))]
        put(m, arc, [2.8] * 3, "metal", name, count=34, sides=7, flat=0.9, sub=0, **iron)
        for k in range(1, 14):
            a = math.pi * k / 14
            x, y = 40 * math.cos(a), side * (2 + 38 * math.sin(a))
            # Open they stand up, and shut they meet
            put(m, [(x, y, 5), (x * 0.99, y * 0.99, 11), (x * 0.96, y * 0.96, 17.5)], [2.5, 1.9, 0.1], "metal", name, count=5, sides=5, sub=0, colors="STEELS", rust=0.15, share=1.3)
    for x in (-44, 44):
        put(m, [(x, -7, 3), (x * 1.05, 0, 11), (x, 7, 3)], [2.6, 2.8, 2.6], "metal", "body", count=8, sides=6, sub=0, **iron)
    links(m, [(-46, 0, 3), (-58, 9, 2.4), (-66, 20, 2.4)], 2.4, "body", rust=0.9)
    m.blood((20, 24, 10), 22, 0.9)
    m.blood((-26, -22, 10), 18, 0.9)
    m.palette = 40
