"""What the player can wear: the hats, robes and rings of Items.json that drop in the first biome. Parts for sculpted.py, no Blender here.

Hats and rings have no bones. A hat sits on its origin, which lies inside it at the height of the brow, +X forward. A ring lies around
the Z axis, its ornament towards +Y. Robes are written once and built for the body of each hero in BODIES: the same parts with the same
number of corners, so that one sculpture and one painting fit all four. wardrobe.py does that.

The shapes and colours are those of the things on the ground (loot.py) and of their pictures in the bag (Tools/UI/loot_icons.py).
"""

import math
import random

import numpy as np

import heroes_two_fit

from acting import unit
from anatomy import crumple, lined, pleats, sheet, skirt_bones, tube
from brood import frame_at, moved, on_body, put
from figures import along, loft, share, skirt, smooth_step
from heroes import VENOM, elbow, ring_on, sides, mirrored, yoke
from oathbound import rim, rivets
from rpg_mesh import ball, box, cylinder
from sculpted import cells, fbm, path_points, ridge, step

AMBER, LILAC, RED = (1.0, 0.55, 0.13), (0.43, 0.17, 1.0), (1.0, 0.10, 0.07)
HEAD = "root"


# Hats

def brim(m, paint, inner, wide, seed, wave=1.6, droop=2.6, front=0.0, thick=1.5, at=(0, 0, 0), tilt=-3, **look):
    """A soft brim that has been sat on. front bends it up over the eyes."""
    chance, n, grid, fold = random.Random(seed), 56, [], pleats(7, seed, 0.7, 0.9)
    worn_edge = [chance.uniform(-0.8, 0.5) for _ in range(n)]
    for t in (0.0, 0.2, 0.42, 0.64, 0.84, 1.0):
        line = []
        for i in range(n):
            a = math.tau * i / n
            r = inner + t * (wide - inner + wave * math.sin(3 * a + seed) + (worn_edge[i] if t == 1 else 0))
            c = math.cos(a)
            line.append((r * c, r * math.sin(a), front * t * t * max(0, c) ** 2 - droop * t * t * (0.55 + 0.45 * abs(math.sin(a))) + 0.7 * wave * t * math.sin(2 * a + seed) + 0.75 * t * t * fold(a)))
        grid.append([*line, line[0]])
    m.add(sheet(grid, lambda i, j: thick + (0.8 if i == 5 else 0)), paint, at, (0, tilt, 0), bone=HEAD, sub=1, **look)


def pointed(m, paint, path, radii, seed=3, **look):
    """The cone of a hat, which has given up half way: it creases where it bends."""
    shape, line = tube(path, radii, crumple([(0.52, 0.09, 1.1), (0.72, 0.07, 0.8)], seed, 0.07, 3.4), rows=44, columns=28, thick=1.3)
    m.add(shape, paint, bone=HEAD, path=line, sub=1, **look)


def band(m, paint, z, radius, thick, tilt=0.0, **look):
    rim(m, [(radius * math.cos(a), radius * math.sin(a), z + tilt * math.cos(a)) for a in (math.tau * i / 20 for i in range(20))], thick, HEAD, paint, closed=True, **look)


def eyeball(m, at, out, size, color, glow=0.5, lid=None):
    """Looks along out."""
    place = frame_at(at, out, (0.1, 0.05, 1) if abs(unit(out)[2]) < 0.9 else (1, 0, 0), size)
    shift = lambda shape, x: ([(a + x, b, c) for a, b, c in shape[0]], shape[1])
    m.add(moved(place, ball(1, 1, 1, 12, 9)), "ball", bone=HEAD, sub=1, colors="IVORIES", share=0.8)
    m.add(moved(place, shift(ball(0.34, 0.56, 0.56, 12, 7), 0.78)), "eye", bone=HEAD, sub=1, color=color, glow=glow, share=0.6)
    m.add(moved(place, shift(ball(0.2, 0.26, 0.30, 8, 6), 1.0)), "gore", bone=HEAD, sub=0, tint=(0.14, 0.1, 0.16), share=0.5)
    if lid:
        m.add(moved(place, ([(a, b, max(c, 0.28 - 0.12 * a)) for a, b, c in ball(1.16, 1.18, 1.16, 12, 9)[0]], ball(1.16, 1.18, 1.16, 12, 9)[1])), "wool", bone=HEAD, sub=1, colors=lid, share=0.7)


def hat_felt(m):
    """Pointy enough for the guild, floppy enough for the rain."""
    look = dict(colors="FELTS", detail=0.5)
    brim(m, "wool", 9.4, 20.5, 3, 1.7, 3.2, 3.4, **look)
    pointed(m, "wool", [(0.2, 0, -1.5), (0, 0, 5), (-0.8, 0.4, 12), (-2.4, 1.6, 19), (-6, 3.5, 24.5), (-12, 5.5, 26), (-17.5, 7, 21)], [11.2, 10.6, 9.0, 7.0, 5.0, 3.0, 0.5], lift=(0, 24, 0.12), **look)
    # A scarlet band that is wound twice, a buckle as large as a hand, and a patch for where the rain came in
    for z, r in ((1.8, 11.2), (4.6, 10.9)):
        band(m, "wool", z, r, 1.9, colors="CRIMSONS", detail=0.5, lift=(0, 4, 0.16))
    put(m, [(-10, 4.5, 2), (-15, 7.5, 0), (-20.5, 9, -6)], [1.9, 2.2, 0.5], "wool", HEAD, count=8, sides=7, flat=0.35, colors="CRIMSONS", sub=1)
    frame = [(12.6, y, z) for y, z in ((-4, -0.6), (4, -0.6), (4, 7), (-4, 7))]
    for a, b in zip(frame, frame[1:] + frame[:1]):
        put(m, [a, b], [1.25, 1.25], "plate", HEAD, count=3, sides=6, sub=0, colors="BRASSES", rust=0.08, share=1.3)
    put(m, [(13, 0, 3.2), (13, 4, 3.2)], [0.8, 0.8], "plate", HEAD, count=3, sides=6, sub=0, colors="BRASSES", rust=0.05)
    place = frame_at((6.9, -5.2, 12), (0.80, -0.56, 0.20), (0.1, 0.3, 1), 1.0)
    m.add(moved(place, box(1.5, 7, 7.5, 0.1)), "wool", bone=HEAD, sub=1, colors="GILDED", detail=0.4, tint=(0.8, 0.7, 0.62))
    for i in range(8):
        y, z = ((-3.4 + 2.2 * (i % 4), 3.7 * (1 if i < 4 else -1)))
        put(m, [place((0.9, y, z - 1.1)), place((1.3, y + 0.3, z)), place((0.9, y, z + 1.1))], [0.36] * 3, "bone", HEAD, count=4, sides=5, sub=0, colors="IVORIES", share=0.6)


def hat_bucket(m):
    """It is a bucket. It was not rinsed."""
    steel = dict(colors="STEELS", rust=0.55)
    rings = [(0, 0, -5.5, 14.2, 13.6), (0, 0, -4.6, 14.6, 14.0), (0, 0, 2, 13.8, 13.2), (0, 0, 10, 12.7, 12.2), (-0.2, 0, 18.5, 11.5, 11.1), (-0.2, 0, 19.8, 11.1, 10.7)]
    inner = [(0, 0, 17.5, 10.2, 9.8), (0, 0, 8, 11.8, 11.3), (0, 0, -5.0, 13.2, 12.6)]
    m.add(loft([*rings, (-0.2, 0, 19.2, 10.2, 9.8), (-0.2, 0, 18.6, 0, 0)], 26), "plate", (0, 0, 0), (2, -3, 0), bone=HEAD, sub=1, share=1.5, **steel)
    for z, r in ((-5.2, 14.5), (1.6, 14.1), (14.6, 12.4), (19.4, 11.4)):
        band(m, "plate", z, r, 1.05 if abs(z) > 4 else 0.85, colors="IRONS" if z in (1.6, 14.6) else "STEELS", rust=0.5)
    # One dent where the previous wearer stopped
    m.press((12.5, -5, 8), 6.5, 2.6, (-1, 0.3, 0))
    # The handle hangs behind the neck, its wooden grip with it
    arc = [math.pi * i / 10 for i in range(11)]
    put(m, [(-2 - 17.5 * math.sin(a), 15.2 * math.cos(a), -3 - 9 * math.sin(a)) for a in arc], [0.75] * 3, "plate", HEAD, count=20, sides=6, sub=0, colors="IRONS", rust=0.7)
    put(m, [(-19.3, -4.2, -11.6), (-19.6, 0, -12), (-19.3, 4.2, -11.6)], [1.7, 2.0, 1.7], "wood", HEAD, count=6, sides=9, sub=1)
    for side in (1, -1):
        m.add(ball(2.4, 1.6, 2.6, 10, 7), "plate", (-1.5, side * 14.6, -2.6), bone=HEAD, sub=1, colors="IRONS", rust=0.5)
    # What was in it has run down
    chance = random.Random(4)
    for i, a in enumerate((-58, -28, -12, 9, 34, 64, 118, 165, 214)):
        c, s, long = math.cos(math.radians(a)), math.sin(math.radians(a)), chance.uniform(6, 17)
        line = [(r * c, r * s * 0.97, z) for r, z in ((11.9, 19.4), (12.6, 16.5), (12.5 + long * 0.11, 17.5 - long * 0.6), (12.7 + long * 0.15, 17.5 - long))]
        put(m, line, [1.3, 1.5, 0.9, 1.45], "gore", HEAD, count=8, sides=7, flat=0.7, sub=1, share=0.8)
    put(m, [(12.0 * math.cos(a), 11.6 * math.sin(a), 19.9) for a in (math.radians(d) for d in range(-75, 80, 14))], [0.9, 1.5, 0.9], "gore", HEAD, count=14, sides=7, sub=1)


def hat_mushroom(m):
    """It whispers fashion advice."""
    dome = [(0, 0, -1.2, 19.6, 19.6), (0, 0, 1.2, 21.8, 21.6), (-0.3, 0.2, 5.5, 20.8, 20.6), (-0.8, 0.4, 10.5, 16.8, 16.6), (-1.2, 0.5, 14.8, 10.8, 10.6), (-1.4, 0.5, 17.4, 4.6, 4.5), (-1.4, 0.5, 18, 0, 0)]
    m.add(loft([(0, 0, 0.6, 0, 0), (0, 0, 0.2, 9, 9), *dome], 26), "cap", (0, 0, 2.5), (3, -4, 0), bone=HEAD, sub=2, share=1.6)
    # Gills, and the pale skirt that every poisonous one has
    for i in range(30):
        a = math.tau * i / 30
        c, s = math.cos(a), math.sin(a)
        put(m, [(9.6 * c, 9.6 * s, 2.4), (14.5 * c, 14.5 * s, 1.0), (19.2 * c, 19.2 * s, 2.0)], [1.0, 1.3, 0.8], "wax", HEAD, count=4, sides=5, flat=2.0, sub=0, colors="IVORIES", tint=(0.86, 0.7, 0.58), share=0.45)
    m.add(skirt([(9.2, 9.0, 3.5), (10.6, 10.2, 0), (12.8, 12.2, -3.6), (14.2, 13.4, -6.2)], 6, 3.4, 26, 0.09, thick=1.0), "hide", (0, 0, 0.5), bone=HEAD, sub=1, colors="BANDAGES", detail=0.5)
    # Warts
    shell = [(x, y, z + 2.5, rx, ry) for x, y, z, rx, ry in dome[1:]]
    chance = random.Random(12)
    for i, (a, z, r) in enumerate(((10, 8.5, 4.6), (-38, 10, 3.6), (48, 7, 3.8), (88, 10.5, 4.4), (130, 7, 3.6), (172, 11, 4.6), (215, 7.5, 4.0), (262, 11, 4.2), (305, 6, 3.4), (20, 15.4, 3.8), (140, 16, 3.4), (250, 16.4, 3.0), (-70, 6.6, 2.4), (65, 13.6, 2.4), (195, 15.2, 2.2))):
        x, y, zz = on_body(shell, a, z, -0.3)
        flat = np.array([x, y, max(2.0, z - 1) * 1.5])
        place = frame_at((x, y, zz), flat, (0, 0, 1) if z < 15 else (1, 0, 0.2), r)
        m.add(moved(place, ball(0.42, 1.0, 0.92 + 0.1 * chance.random(), 12, 8)), "wart", bone=HEAD, sub=1)
    # Spores that are already awake, on threads
    for i, a in enumerate((200, 155, 245, 20, 68, -48, 112, 318)):
        c, s, long = math.cos(math.radians(a)), math.sin(math.radians(a)), 4.5 + 3 * chance.random()
        put(m, [(18.5 * c, 18.5 * s, 2), (19.4 * c, 19.4 * s, 1 - long * 0.5), (19.0 * c, 19.0 * s, 1 - long)], [0.5, 0.4, 0.4], "wax", HEAD, count=5, sides=5, sub=0, colors="IVORIES", share=0.5)
        m.add(ball(1.55, 1.55, 1.9, 9, 7), "eye", (19.0 * c, 19.0 * s, 0 - long), bone=HEAD, sub=1, color=VENOM, glow=0.75)


def hat_skull(m):
    """One size fits all, after some filing. The hat of its first owner is still on it."""
    bone = dict(fuse="skull", tint=(1.02, 1.0, 0.95))
    m.add(loft([(-1.5, 0, -4.5, 13.0, 11.8), (-1.2, 0, 1, 14.4, 12.6), (-1.2, 0, 8, 14.2, 12.2), (-1.6, 0, 13.5, 11, 9.6), (-1.8, 0, 16.5, 5, 4.4), (-1.8, 0, 17, 0, 0)], 20), "bone", bone=HEAD, sub=2, share=1.5, **bone)
    for side in (1, -1):
        f = lambda *p: (p[0], p[1] * side, p[2])
        put(m, [f(12.4, 1.2, 6.4), f(12.2, 5.2, 7.0), f(8.6, 9.6, 5.0)], [1.3, 1.6, 1.2], "bone", HEAD, count=7, sides=9, sub=1, **bone)
        put(m, [f(11.6, 6.0, -4.2), f(8.8, 10.0, -3.4), f(2, 12.0, -2.2), f(-4, 11.8, -1.6)], [1.4, 1.5, 1.0, 0.8], "bone", HEAD, count=9, sides=8, sub=1, **bone)
        m.press(f(13.6, 4.9, 1.4), (6.5, 4.4, 4.6), 5.5, (-1, 0, 0), "skull")
        m.press(f(3, 14, 2.5), (7, 4, 6), 2.2, (0, -side, 0), "skull")
        # Two holes, and somebody still in them
        m.add(ball(1.8, 3.3, 3.4, 14, 9), "gore", f(9.9, 4.9, 1.4), (0, 0, side * 12), bone=HEAD, sub=1, tint=(0.10, 0.07, 0.12), share=0.8)
        m.add(ball(1.0, 1.25, 1.25, 10, 7), "eye", f(11.5, 4.8, 1.2), bone=HEAD, sub=1, color=LILAC, glow=0.85)
    m.add(ball(1.4, 1.5, 2.3, 10, 7), "gore", (11.9, 0, -2.4), bone=HEAD, sub=1, tint=(0.10, 0.07, 0.12), share=0.6)
    put(m, [(10.8, -6.0, -5.8), (13.2, 0, -5.6), (10.8, 6.0, -5.8)], [1.5, 1.8, 1.5], "bone", HEAD, count=9, sides=8, sub=1, **bone)
    for i in range(8):
        a = math.radians(-38 + i * 10.9)
        long = 2.9 if i in (1, 6) else 2.2
        if i != 5:
            m.add(ball(1.0, 1.15, long, 8, 7), "bone", (12.9 * math.cos(a) + 0.9, 11.0 * math.sin(a), -8.2), (0, 0, math.degrees(a)), bone=HEAD, sub=1, colors="IVORIES", share=0.8)
    m.add(ball(1.05, 1.2, 2.4, 8, 7), "plate", (12.9 * math.cos(0.29) + 0.9, 11.0 * math.sin(0.29), -8.1), bone=HEAD, sub=1, colors="BRASSES", rust=0.0)
    # Cracked, and mended with wire
    m.gash([(6, 9, 13.5), (9, 7.5, 9), (11.5, 8.5, 5.5)], 0.7, 0.9, stitches=2.2, only="skull")
    # His hat: too small by now
    look = dict(colors="DUSKS", detail=0.5)
    brim(m, "wool", 7.0, 15.5, 5, 1.2, 2.2, 1.4, 1.3, at=(-2.6, 1.0, 14.6), tilt=7, **look)
    pointed(m, "wool", [(-2.4, 1.0, 13.4), (-3.0, 1.2, 19), (-4.6, 1.8, 25), (-8.6, 2.6, 29.4), (-14, 3.2, 28.5), (-17.5, 3.6, 24)], [8.6, 7.4, 5.4, 3.6, 2.0, 0.4], lift=(13, 30, 0.14), **look)
    rim(m, [(-2.8 + 8.3 * math.cos(a), 1.1 + 8.3 * math.sin(a), 16.6 - 1.0 * math.cos(a)) for a in (math.tau * i / 18 for i in range(18))], 1.3, HEAD, "plate", closed=True, colors="BRASSES", rust=0.05)
    # Its sockets lie over the eyes of whoever wears it
    lowered(m, 6.0)


def lowered(m, by):
    """Everything so far, further down."""
    move = lambda p: (p[0], p[1], p[2] - by)
    for part in m.parts:
        part["verts"] = [move(p) for p in part["verts"]]
        part["path"] = part["path"] and [move(p) for p in part["path"]]
    m.presses = [(move(at), *rest) for at, *rest in m.presses]
    for cut in m.gashes:
        cut["points"] = [move(p) for p in cut["points"]]


def hat_eyes(m):
    """None of them blink at the same time."""
    look = dict(colors="DUSKS", detail=0.5)
    brim(m, "wool", 9.6, 21.5, 7, 1.5, 2.4, 3.6, pattern=lambda q: np.hypot(q[:, 0], q[:, 1]) > 19.4, second="GILDED", **look)
    pointed(m, "wool", [(0.2, 0, -1.5), (0, 0, 6), (-0.6, 0, 14), (-2.0, -1.2, 21), (-5, -4.5, 27), (-10, -9.5, 29), (-14, -13.5, 25)], [11.4, 11.0, 9.6, 7.6, 5.4, 3.4, 1.8], lift=(0, 26, 0.12), **look)
    band(m, "plate", 2.0, 11.6, 1.7, colors="BRASSES", rust=0.05)
    amber, green, red, blue = (1.0, 0.55, 0.08), (0.25, 0.95, 0.30), (1.0, 0.10, 0.06), (0.20, 0.50, 1.0)
    body = [(0, 0, 0, 11.4, 11.4), (0, 0, 6, 11.0, 11.0), (-0.6, 0, 14, 9.6, 9.6), (-2, -1.2, 21, 7.6, 7.6), (-5, -4.5, 27, 5, 5)]
    chosen = ((2, 8.2, 5.4, amber, 0), (48, 7.0, 3.9, green, 1), (-44, 8.0, 4.2, red, 1), (92, 9.4, 4.8, blue, 0), (-88, 8.4, 3.8, amber, 1), (135, 7.4, 4.0, red, 1), (180, 9.5, 5.2, green, 0), (-134, 8.0, 4.3, blue, 1),
              (24, 15.6, 3.5, red, 1), (-26, 16.8, 3.9, blue, 0), (72, 16.8, 3.2, amber, 1), (155, 17, 3.6, amber, 1), (-112, 16.4, 3.5, green, 0), (4, 22.6, 2.8, green, 1), (120, 22.5, 2.6, red, 0))
    for a, z, size, color, lid in chosen:
        x, y, zz = on_body(body, a, z, -size * 0.30)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        eyeball(m, (x, y, zz), (c, s, 0.10), size, color, 0.55, "DUSKS" if lid else None)
    eyeball(m, (-14.5, -14.2, 23.5), (0.35, -0.6, -0.35), 3.6, red, 0.6)


# Rings

def ring_band(m, paint, radius=2.3, thick=0.72, **look):
    line = [(radius * math.cos(a), radius * math.sin(a), 0) for a in (math.tau * i / 16 for i in range(17))]
    put(m, line, [thick] * 3, paint, HEAD, count=22, sides=8, sub=1, **look)


def ring_copper(m):
    ring_band(m, "plate", 2.3, 0.85, colors="COPPERS", rust=0.0)
    for a in (40, 120, 200, 330):
        m.add(ball(0.75, 0.75, 0.6, 8, 6), "leech", (2.75 * math.cos(math.radians(a)), 2.75 * math.sin(math.radians(a)), 0.3), bone=HEAD, sub=1, tint=(0.5, 2.2, 1.6))


def ring_tooth(m):
    ring_band(m, "plate", colors="STEELS", rust=0.2)
    for x in (-0.7, 0.7):
        put(m, [(x, 2.9, 0), (x * 0.9, 4.9, 0.4), (x * 1.5, 6.3, -0.2)], [1.1, 1.0, 0.35], "bone", HEAD, count=6, sides=8, sub=1, colors="IVORIES")


def ring_worm(m):
    line = [(2.4 * math.cos(a), 2.4 * math.sin(a), 0.8 * math.sin(a * 1.5)) for a in (math.radians(d) for d in range(100, 470, 20))]
    put(m, [*line, (-0.6, 4.6, 1.4)], [0.5, 0.9, 1.0, 1.15], "hide", HEAD, count=34, sides=9, sub=1, colors="BLUSHED")
    m.add(ball(0.4, 0.4, 0.4, 6, 5), "gore", (-0.2, 5.4, 1.9), bone=HEAD, sub=0)


def ring_finger(m):
    ring_band(m, "plate", 2.3, 0.7, colors="BRASSES", rust=0.05)
    put(m, [(0.4, 2.6, -1.6), (0.2, 3.6, 0.2), (0, 3.9, 2.8), (-0.3, 3.4, 5.2)], [1.0, 1.1, 0.95, 0.6], "hide", HEAD, count=9, sides=9, sub=1, colors="LIVID")
    m.add(ball(0.9, 0.9, 0.5, 8, 6), "gore", (0.4, 2.7, -2.1), bone=HEAD, sub=1)


def ring_hourglass(m):
    ring_band(m, "plate", 2.3, 0.75, colors="BRASSES", rust=0.0)
    for z, r in ((-1.5, 1.35), (1.5, 1.35), (0, 0.5)):
        m.add(ball(r, r, r * 0.95, 10, 8), "eye", (0, 4.0, z), bone=HEAD, sub=1, color=LILAC, glow=0.45)
    for z in (-2.9, 2.9):
        m.add(cylinder(1.5, 0.6, 1.5, 10), "plate", (0, 4.0, z - 0.3), bone=HEAD, sub=0, colors="BRASSES", rust=0.0)


def ring_knuckle(m):
    ring_band(m, "bone", 2.3, 0.9)
    m.add(ball(1.9, 1.5, 1.6, 10, 8), "bone", (0, 3.4, 0), bone=HEAD, sub=1)
    for x in (-1.0, 1.0):
        m.add(ball(0.5, 0.4, 0.5, 7, 5), "eye", (x, 4.7, 0.2), bone=HEAD, sub=0, color=RED, glow=0.8)


# Name of the mesh: (builder, triangles). One atlas for all.
SMALL = {
    "SM_Worn_HatFelt": (hat_felt, 3800), "SM_Worn_HatBucket": (hat_bucket, 3600), "SM_Worn_HatMushroom": (hat_mushroom, 4000), "SM_Worn_HatSkull": (hat_skull, 4000), "SM_Worn_HatEyes": (hat_eyes, 4000),
    "SM_Worn_RingCopper": (ring_copper, 300), "SM_Worn_RingTooth": (ring_tooth, 300), "SM_Worn_RingWorm": (ring_worm, 300), "SM_Worn_RingFinger": (ring_finger, 300), "SM_Worn_RingHourglass": (ring_hourglass, 400),
    "SM_Worn_RingRevenantKnuckle": (ring_knuckle, 300),
}


# The bodies under the robes

class Body:
    """What a robe has to go around: outlines (x, rx, ry) at heights from the neck to the shins, sleeves, and the bones that carry a train."""

    def __init__(self, joints, outline, sleeve, waist, tail=None):
        self.joints, self.sleeve, self.waist, self.tail = joints, sleeve, waist, tail
        self.rows = sorted(outline)
        # How far the folds of the robe stand out at a height. gown() sets it, and what lies on the cloth goes over them
        self.folds = lambda z: 0.0

    def at(self, z, out=0.0):
        zs = [r[0] for r in self.rows]
        x, rx, ry = (float(np.interp(z, zs, [r[k] for r in self.rows])) for k in (1, 2, 3))
        return x, rx + out, ry + out

    def ring(self, angle, z, out=0.0):
        """A point on the cloth. 0 is in front, 90 on the left."""
        x, rx, ry = self.at(z, out + self.folds(z))
        a = math.radians(angle)
        return x + rx * math.cos(a), ry * math.sin(a), z


# Height, x, half depth and half width. sleeve: radii at the shoulder, half way, at the elbow and at the cuff. tail: two bones and where they rule.
BODIES = {
    "Mage": Body(dict(hip=(0, 7.5, 71), knee=(3, 8.5, 40.5), ankle=(-1, 9.5, 8), shoulder=(0, 15.5, 110.5), elbow=(-3, 24, 87), hand=(13, 31, 65), neck=117),
                 [(117.5, -0.5, 8.4, 9.0), (113.5, -0.6, 11.4, 14.8), (108, -0.6, 12.4, 17.6), (97, 0.2, 11.8, 15.0), (87, 0.3, 11.2, 13.6), (79, 0.2, 11.0, 13.2), (68, 0.4, 12.8, 16.4), (48, 0.5, 15.0, 18.0), (30, 0, 17.0, 19.4), (10, -1.5, 19.5, 21.4)],
                 (6.8, 5.9, 5.8, 7.0), 79, ("train1", "train2", 78, 54, 28)),
    "Warrior": Body(dict(hip=(0, 10, 70), knee=(4, 12.5, 39.5), ankle=(-1, 13.5, 8), shoulder=(0, 20.5, 114), elbow=(-4, 31, 88), hand=(14, 38, 63), neck=119),
                    [(121, 0, 9.4, 10.0), (117, -0.4, 12.8, 19.6), (111, 1.0, 17.2, 24.0), (103, 2.4, 17.6, 23.4), (94, 1.8, 15.6, 21.4), (84, 1.0, 14.4, 18.0), (77, 0.6, 14.0, 17.8), (67, 0.4, 15.0, 22.2), (48, 1.0, 17.0, 24.4), (30, 0.6, 19.0, 26.4), (10, 0, 21.4, 28.2)],
                    (9.6, 8.5, 7.6, 8.2), 76),
    "Guardian": Body(dict(hip=(0, 9.5, 70), knee=(4, 11.5, 39.5), ankle=(-1, 12.5, 8), shoulder=(0, 20, 114), elbow=(-3, 29.5, 88.5), hand=(15, 35, 65), neck=119),
                     [(119.5, -0.6, 12.6, 14.6), (115, -0.4, 14.0, 20.6), (109, 0.2, 15.0, 23.2), (98, 0.3, 14.8, 21.0), (87, 0.3, 13.8, 17.4), (77.5, 0.3, 13.6, 17.2), (67, 0.6, 14.8, 21.8), (48, 1.2, 16.8, 23.6), (30, 0.6, 18.8, 25.0), (10, 0, 20.8, 26.8)],
                     (9.0, 8.3, 8.6, 8.6), 77, ("back1", "back2", 72, 48, 24)),
    "Assassin": Body(dict(hip=(0, 7.5, 72), knee=(3.5, 8.8, 41), ankle=(-1, 9.5, 8), shoulder=(0, 14.5, 110.5), elbow=(-3.5, 22.5, 88), hand=(13, 28, 66), neck=117),
                     [(117.5, -0.8, 8.8, 9.4), (113, -0.8, 11.6, 14.4), (108, -0.6, 12.2, 17.0), (97, 0.4, 11.8, 15.0), (88, 0.4, 10.8, 13.0), (80, 0.2, 10.6, 12.8), (68, 0.2, 12.8, 18.0), (48, 0.2, 15.0, 18.8), (30, -0.2, 17.0, 20.2), (10, -0.8, 19.2, 22.0)],
                     (6.6, 5.7, 5.6, 6.4), 80, ("tail1", "tail2", 77, 54, 28)),
}
BODIES.update(heroes_two_fit.bodies(Body))


# The Reaper, as in heroes_reaper.py
BODIES["Reaper"] = Body(dict(hip=(0, 8, 74), knee=(3.5, 9.2, 42), ankle=(-1, 10.2, 8), shoulder=(0, 16.5, 113.5), elbow=(-4, 25, 88), hand=(14, 31, 62), neck=119),
                        [(119.5, -0.6, 8.6, 9.2), (115, -0.8, 11.6, 15.6), (110, -0.6, 12.6, 18.6), (99, 0.4, 12.4, 16.4), (89, 0.5, 11.2, 13.8), (81, 0.3, 10.6, 13.0), (69, 0.4, 12.8, 18.0), (49, 0.5, 15.2, 19.4), (30, 0, 17.4, 21.0), (10, -0.8, 19.6, 23.0)],
                        (7.0, 6.0, 5.8, 6.6), 80, ("smock1", "smock2", 78, 54, 30))
# The Summoner, as in heroes_summoner.py
BODIES["Summoner"] = Body(dict(hip=(0, 7.5, 67), knee=(3, 8.5, 38.5), ankle=(-1, 9.5, 8), shoulder=(0, 15, 104), elbow=(-3, 23.5, 81), hand=(13, 30, 60), neck=110),
                          [(110.5, -0.5, 8.0, 8.8), (107, -0.6, 10.8, 14.2), (101.5, -0.4, 11.8, 17.0), (91, 0.4, 11.6, 14.8), (82, 0.4, 11.0, 13.4), (74.5, 0.2, 10.8, 13.0), (64, 0.4, 12.8, 16.6), (46, 0.5, 15.0, 18.2), (29, 0, 17.2, 19.8), (10, -1.2, 19.6, 21.8)],
                          (6.6, 5.8, 5.6, 6.6), 74.5, ("train1", "train2", 73, 51, 26))


# Parts of robes

def carried(body):
    """Shoulders give way to the arms, the waist is that of the body, the hem goes with the legs, and its back with the train."""
    spine, legs, top = along(["hips", "body"], [body.waist - 3, body.waist + 9]), skirt_bones(body.joints), yoke(body.joints["shoulder"][1] * 0.72, body.joints["shoulder"][1] * 1.5, 0.5)
    def weigh(p):
        if p[2] > 92:
            return top(p)
        if p[2] > body.waist - 3:
            return spine(p)
        if not body.tail:
            return legs(p)
        back = 0.25 * smooth_step(-4, -15, p[0]) * smooth_step(body.waist - 8, 48, p[2])
        first, second, high, middle, low = body.tail
        return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in along(["hips", first, second], [high, middle, low])(p)])
    return weigh


def gown(m, body, hem, seed, paint="wool", count=11, deep=2.6, flare=1.0, tear=0.0, gathers=26, gather=0.7, out=0.0, top=None, thick=1.35, columns=80, rows=20, blouse=1.1, lining=0.0, **look):
    """One piece from the neck to the hem. The belt pulls it together: it hangs over the belt a little, is gathered below it, and the gathers open into folds.

    All folds stand out from the outline of the body and never go below it, or a knee would come through.
    """
    chance, high, waist = random.Random(seed), top or body.rows[-1][0], body.waist
    large, small, pulls = pleats(count, seed), pleats(gathers, seed + 1, 0.4, 0.9), pleats(8, seed + 2, 0.6)
    notch, grid = [chance.uniform(0.0, 1.0) for _ in range(columns + 1)], []
    opened = lambda z: smooth_step(waist - 1, hem + 0.25 * (waist - hem), z)
    body.folds = lambda z: 0.0
    for i in range(rows):
        # More rows at the shoulders, where it is round
        t = i / (rows - 1)
        z = high - (high - hem) * (0.55 * t + 0.45 * t * t)
        x, rx, ry = body.at(z, out)
        low, tight = opened(z), smooth_step(waist + 20, waist, z) * smooth_step(waist - 26, waist, z)
        wide, line = 1 + (flare - 1) * low, []
        over = blouse * math.exp(-((z - waist - 5.5) / 4.0) ** 2)
        for j in range(columns + 1):
            a = math.tau * j / columns
            fold = deep * low * (large(a) + 1.0) * 0.72 + gather * tight * (small(a) + 1.0) + 0.45 * (1 - low) * (1 - tight) * (pulls(a + 0.02 * z) + 1.0)
            ragged = tear * (0.3 * notch[j] + 0.7 * notch[j] * (j % 3 == 1)) if i == rows - 1 else 0
            line.append((x + (rx * wide + fold + over) * math.cos(a), (ry * wide + fold + over) * math.sin(a), z + ragged + 0.3 * fold * (i == rows - 1)))
        line[-1] = line[0]
        grid.append(line)
    m.add(lined(sheet(grid, lambda i, j: thick + (0.7 if i == rows - 1 else 0)), rows, lining), paint, bone=carried(body), sub=1, **look)
    # What is laid on it from now on lies on the backs of the folds
    body.folds = lambda z: 1.25 * deep * opened(z) + over_belt(z)
    over_belt = lambda z: 0.9 * blouse * math.exp(-((z - waist - 5.5) / 4.0) ** 2)


def sleeves(m, body, reach=0.25, paint="wool", cuff=None, out=0.0, flare=1.0, deep=0.9, **look):
    """Down to a little below the elbow, where the cloth piles up. reach: how far along the forearm."""
    for side, s in sides():
        f = mirrored(side)
        shoulder, bend, wrist = (np.array(body.joints[k], float) for k in ("shoulder", "elbow", "hand"))
        r = [v + out for v in body.sleeve]
        end = bend + (wrist - bend) * reach
        points = [shoulder + (-0.5, -6, 1.5), shoulder + (0, 0.6, 0), shoulder * 0.5 + bend * 0.5 + (0.3, 0.6, 0), bend, end]
        bend_at = 1 - float(np.linalg.norm(end - bend)) / float(np.linalg.norm(end - bend) + np.linalg.norm(bend - shoulder) + 6.3)
        shape, path = tube([f(*p) for p in points], [r[0] * 0.8, r[0], r[1], r[2] + 0.3 * deep, r[3] * flare], crumple([(bend_at, 0.13, deep), (0.30, 0.12, 0.45 * deep)], 7 + side, 0.3 * deep, 3.2), rows=34, columns=24, thick=1.3)
        m.add(shape, paint, bone=elbow(m, s), path=path, sub=1, **look)
        if cuff:
            a, b = (f(*p) for p in (bend, wrist))
            rim(m, ring_on(a, b, reach + 0.02, r[3] * flare + 0.3, 14), 1.35, f"fore_{s}", closed=True, **cuff)


def belt(m, body, z, paint, radius=1.7, out=1.6, sag=1.5, **look):
    rim(m, [(x, y, zz - sag * math.cos(math.radians(a))) for a in range(0, 360, 20) for x, y, zz in [body.ring(a, z, out)]], radius, "hips", paint, closed=True, **look)


def strip(m, body, turns, paint="cloth", wide=3.0, out=1.4, **look):
    """A flat band that lies on the cloth along points of (angle, height, and how much further out). It lies flat whichever way it runs."""
    points = path_points([(t[0], t[1], t[2] if len(t) > 2 else 0.0) for t in turns], max(8, len(turns) * 3))
    grid = []
    for i, (angle, z, more) in enumerate(points):
        before, after = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        # Across the way it runs, measured on the cloth
        girth = math.radians(1) * (body.at(z)[1] + body.at(z)[2]) / 2
        u, v = (after[0] - before[0]) * girth, after[1] - before[1]
        size = math.hypot(u, v) or 1.0
        end = 0.75 if i in (0, len(points) - 1) else 1.0
        grid.append([body.ring(angle - v / size * k * wide * end / girth, z + u / size * k * wide * end, out + more + (0.35 if k == 0 else 0)) for k in (-1, -0.4, 0.4, 1)])
    m.add(sheet(grid, 0.9), paint, bone=carried(body), sub=1, path=[g[1] for g in grid], **look)


# The robes

def robe_apprentice(m, body):
    """The stains are older than you are: a brown smock, a pale apron over it, and red strings in a bow that is seen from behind."""
    high, waist = body.rows[-1][0], body.waist
    gown(m, body, 34, 3, lining=2.4, deep=1.5, gather=0.4, flare=1.0, colors="PELTS", tint=(0.70, 0.60, 0.58), fade=(66, 26), share=0.9)
    sleeves(m, body, 0.20, cuff=dict(paint="wool", colors="BANDAGES", detail=0.5), colors="PELTS", tint=(0.70, 0.60, 0.58))
    # Apron: a bib, and below the waist all the way round to the hips
    linen = dict(colors="BANDAGES", tint=(0.86, 0.82, 0.78), lift=(40, 104, 0.10))
    legs = carried(body)
    def sheet_at(low, high, half, rows, out, seed, tear=0.0):
        chance, grid, fold, rows = random.Random(seed), [], pleats(9, seed + 20, 0.6), rows * 2
        for i in range(rows):
            z = high + (low - high) * i / (rows - 1)
            wide, loose, line = half(z), smooth_step(waist + 2, 34, z), []
            for j in range(49):
                u = -1 + j / 24
                x, y, zz = body.ring(wide * u, z, out + 0.8 * loose + (0.25 + 1.5 * loose) * (fold(math.radians(wide * u)) + 1))
                line.append((x, y, zz + (tear * chance.random() ** 2 if i == rows - 1 else 0)))
            grid.append(line)
        return lined(sheet(grid, lambda i, j: 1.0 + (0.6 if j in (0, 48) or i == rows - 1 else 0)), rows, 1.8)
    m.add(sheet_at(waist - 1, high - 12, lambda z: 42 + (high - 12 - z) * 0.35, 5, 2.2, 1), "wool", bone=legs, sub=1, share=1.4, **linen)
    m.add(sheet_at(20, waist, lambda z: 96 - 0.10 * (waist - z), 8, 2.6, 2, 5.0), "wool", bone=legs, sub=1, share=1.4, pattern=lambda q: (np.abs(q[:, 2] - 33.5) < 1.5) | (np.abs(q[:, 2] - 38) < 0.8), second="CRIMSONS", **linen)
    # The pocket, with what an apprentice is never without
    grid = [[body.ring(a, z, 4.2) for a in (-26, -13, 0, 13, 26)] for z in (64, 57, 49)]
    m.add(sheet(grid, 1.4), "wool", bone=legs, sub=1, **{**linen, "tint": (0.84, 0.76, 0.66)})
    x, y, z = body.ring(-10, 60, 4.4)
    put(m, [(x, y, z - 4), (x + 0.5, y, z + 5), (x + 0.3, y - 1, z + 10)], [0.9, 0.8, 0.8], "wood", "hips", count=6, sides=7, sub=0)
    m.add(ball(1.4, 2.4, 3.0, 10, 7), "wood", (x + 0.3, y - 1.3, z + 12), bone="hips", sub=1)
    x, y, z = body.ring(12, 60, 4.4)
    put(m, [(x, y, z - 3), (x + 0.4, y, z + 4)], [1.8, 1.7], "glass", "hips", count=4, sides=9, sub=1, color=VENOM)
    m.add(ball(1.2, 1.2, 1.3, 8, 6), "wood", (x + 0.4, y, z + 6), bone="hips", sub=0)
    # Strings: round the neck, round the waist, and the bow
    red = dict(colors="CRIMSONS", detail=0.5)
    for side in (1, -1):
        a = [body.ring(side * 42, high - 12.5, 1.8), body.ring(side * 60, high - 5.5, 1.6), body.ring(side * 115, high - 1.5, 1.4), body.ring(side * 178, high - 3.5, 1.4)]
        put(m, a, [1.3] * 3, "wool", carried(body), count=14, sides=6, flat=0.5, sub=0, **red)
        x, y, z = body.ring(180, waist - 1.5, 2.4)
        put(m, [(x, 0, z), (x - 3.5, side * 7, z + 5), (x - 2.5, side * 14, z + 2), (x - 2.5, side * 9, z - 3), (x, 0, z)], [1.5, 2.6, 2.8, 2.4, 1.4], "wool", "hips", count=16, sides=7, flat=0.5, sub=1, share=1.3, **red)
        put(m, [(x, side * 1, z), (x - 3.5, side * 4, z - 12), (x - 4.5, side * 6.5, z - 27)], [1.8, 2.6, 2.0], "wool", carried(body), count=10, sides=7, flat=0.3, sub=1, share=1.2, **red)
    m.add(ball(2.6, 3.2, 3.0, 10, 7), "wool", (x - 1.4, 0, z), bone="hips", sub=1, **red)
    belt(m, body, body.waist - 1, "wool", 1.5, 1.6, **red)
    m.blood((*body.ring(-30, 48, 3)[:2], 50), 15, 1.0)
    m.blood((*body.ring(36, 88, 3)[:2], 90), 9, 0.9)


def robe_quilt(m, body):
    """Knitted with love and a suspicious amount of hair."""
    gown(m, body, 14, 6, "quilt", count=9, deep=2.8, flare=1.06, out=0.8, thick=2.4, share=1.5)
    sleeves(m, body, 0.30, "quilt", cuff=dict(paint="fur", colors="IVORIES", detail=0.9), out=0.9, flare=1.06)
    # A collar like a bolster, and bobbles along the hem
    top = yoke(14, 30, 0.45)
    x, rx, ry = body.at(body.rows[-1][0] - 2, 1.6)
    z = body.rows[-1][0] - 2.0
    line = [(x + rx * math.cos(a), ry * 1.06 * math.sin(a), z - 2.2 * math.cos(a) - (3 if abs(a) < 0.5 else 0)) for a in (math.radians(d) for d in range(-170, 191, 20))]
    put(m, line, [3.9, 4.2, 3.9], "fur", top, count=30, sides=10, sub=1, colors="IVORIES", tint=(0.96, 0.88, 0.76), detail=0.8, share=1.2)
    for i in range(18):
        a = 360 * i / 18 + 10
        x, rx, ry = body.at(15, 2.6)
        m.add(ball(2.4, 2.4, 2.4, 9, 7), "locks", (x + rx * 1.06 * math.cos(math.radians(a)), ry * 1.06 * math.sin(math.radians(a)), 13.0), bone=carried(body), sub=1, colors="IVORIES", share=0.6)
    # Large buttons, none of them from the same coat
    for i, (z, colors) in enumerate(((102, "BRASSES"), (90, "STEELS"), (78, "BRASSES"), (66, "COPPERS"))):
        x, y, zz = body.ring(4, z, 2.2)
        m.add(ball(1.1, 2.3, 2.3, 12, 7), "plate", (x, y, zz), bone=carried(body), sub=1, colors=colors, rust=0.1, share=0.8)
    belt(m, body, body.waist - 1, "rope", 1.5, 1.8, thick=1.5)
    for y in (2.5, -1.5):
        x, _, z = body.ring(0, body.waist - 2, 3.0)
        put(m, [(x, y, z), (x + 1.2, y * 1.6, z - 9), (x + 1.4, y * 2, z - 17 - y)], [1.3, 1.2, 1.9], "rope", carried(body), count=8, sides=7, sub=0, thick=1.2)


def robe_bandage(m, body):
    """Previously worn by nine people. Briefly."""
    gown(m, body, 40, 8, "wool", flare=0.98, tear=11, deep=2.0, colors="HEMPS", tint=(0.52, 0.46, 0.45), share=0.7)
    sleeves(m, body, 0.42, "wool", out=-0.6, colors="HEMPS", tint=(0.52, 0.46, 0.45))
    chance = random.Random(3)
    pale = lambda: dict(colors="HEMPS", tint=tuple(chance.uniform(0.82, 1.12) * c for c in (1.0, 0.96, 0.90)), detail=0.45, lift=(50, 112, 0.10))
    # Wound around and around, never twice the same way
    for i in range(11):
        z, lean, a = 109 - i * 5.2, chance.uniform(-7, 7), chance.uniform(0, 360)
        strip(m, body, [(a + k * 31, z + lean * math.cos(math.radians(k * 31 + 40 * i))) for k in range(13)], wide=2.9, out=1.2 + 0.7 * (i % 2), share=0.9, **pale())
    for side in (1, -1):
        strip(m, body, [(side * -50, 72), (side * -28, 85), (side * 4, 97), (side * 42, 106), (side * 95, 108), (side * 150, 101), (side * 190, 84)], wide=3.3, out=3.0 + 0.5 * side, share=1.2, **pale())
    for side, s in sides():
        f = mirrored(side)
        shoulder, bend, wrist = (np.array(body.joints[k], float) for k in ("shoulder", "elbow", "hand"))
        for a, b, low, high, n, bone in ((shoulder + (0, 2, -1), bend + (0, 0, 3), body.sleeve[0], body.sleeve[2], 4.0, f"arm_{s}"), (bend + (0.5, 0, -1), bend + (wrist - bend) * 0.5, body.sleeve[2], body.sleeve[3] * 0.84, 2.4, f"fore_{s}")):
            axis = unit(b - a)
            u = unit(np.cross(axis, (1.0, 0.2, 0.1)))
            v = np.cross(axis, u)
            count, grid = int(n * 10), []
            for k in range(count + 1):
                t, c = k / count, k * math.tau / 10
                r = low + (high - low) * t + 0.9 + 0.3 * math.sin(k * 0.7)
                grid.append([tuple(f(*(a + (b - a) * t + axis * w + r * (u * math.cos(c) + v * math.sin(c))))) for w in (-2.3, 0, 2.3)])
            m.add(sheet(grid, 0.8), "cloth", bone=bone, sub=1, share=0.8, path=[g[1] for g in grid], **pale())
    # Ends that have come loose
    for i in range(13):
        a = 360 * i / 13 + chance.uniform(-8, 8)
        z, long = chance.uniform(62, 74), chance.uniform(26, 46)
        strip(m, body, [(a, z), (a + 3, z - long * 0.35, 1.2), (a + 6, z - long * 0.7, 2.6), (a + chance.uniform(-6, 12), z - long, 2.2)], wide=3.0, out=1.8, share=1.0, **pale())
    for a, z, long in ((100, 106, 30), (-120, 104, 36), (168, 102, 42)):
        strip(m, body, [(a, z), (a + 4, z - long * 0.4, 1.8), (a + 2, z - long * 0.75, 4.0), (a - 4, z - long, 5.0)], wide=2.8, out=2.4, **pale())
    # Pins that hold it, and why it was needed
    for a, z in ((12, 92), (-34, 80), (28, 104)):
        x, y, zz = body.ring(a, z, 3.4)
        put(m, [(x, y - 3, zz - 0.6), (x + 0.9, y, zz), (x, y + 3, zz + 0.8)], [0.5] * 3, "plate", carried(body), count=5, sides=5, sub=0, colors="STEELS", rust=0.2, share=0.7)
    m.blood(body.ring(-25, 92, 2), 15, 1.05)
    m.blood(body.ring(150, 84, 2), 14, 0.95)
    m.blood(body.ring(60, 62, 2), 12, 0.9)


def robe_hide(m, body):
    """The beast disagrees with the word 'was'."""
    gown(m, body, 30, 11, "cured", deep=2.2, flare=1.0, tear=9, tint=(0.84, 0.72, 0.68), share=0.8)
    sleeves(m, body, 0.16, "cured", out=-0.2, tint=(0.84, 0.72, 0.68))
    belt(m, body, body.waist - 0.5, "cured", 2.0, 1.4, colors="STRAPS", tint=(0.66, 0.58, 0.56))
    chance, top, wide = random.Random(2), yoke(14, 34, 0.55), body.joints["shoulder"][1]
    pelt = dict(colors="PELTS", fuse="pelt", sub=1)
    # The skin itself: over the shoulders to the elbows, and down the back to the knees
    high = body.rows[-1][0]
    x, rx, ry = body.at(high - 2, 1.0)
    m.add(skirt([(x, rx, ry, high + 0.5), (x - 0.5, *(v + 4.2 for v in body.at(high - 7)[1:]), high - 5), (x - 1, *(v + 5.6 for v in body.at(high - 16)[1:]), high - 15), (x - 1.5, *(v + 7.2 for v in body.at(high - 26)[1:]), high - 27)], 6, 4, 34, 0.0, math.radians(20), math.radians(340), 3.6), "locks", bone=top, **pelt)
    for row, (drop, out, long, size) in enumerate(((4, 3.5, 10, 3.6), (11, 5.5, 12, 4.0), (19, 7.0, 13, 4.2), (27, 8.0, 14, 4.0))):
        number = 15 + row * 3
        for i in range(number):
            a = 26 + (i + 0.5 * (row % 2)) * 308 / (number - 1) + chance.uniform(-4, 4)
            if a > 336:
                continue
            k = chance.uniform(0.75, 1.2)
            p = [body.ring(a, high - drop + 2, out - 3), body.ring(a, high - drop + 1, out + 0.8), body.ring(a, high - drop - long * 0.5 * k, out + 3.0), body.ring(a, high - drop - long * k, out + 2.4)]
            put(m, p, [size * 0.8, size, size * 0.75, 0.3], "locks", top, count=8, sides=7, **pelt)
    hang = carried(body)
    for row in range(6):
        for i in range(7 - (row > 2) - (row > 4)):
            z = high - 32 - row * 8.5
            a = 180 + (i - 3 + 0.5 * (row % 2)) * (17 - row) + chance.uniform(-3, 3)
            p = [body.ring(a, z + 4, 0.6), body.ring(a, z, 4.2), body.ring(a, z - 7, 5.0), body.ring(a, z - 14 - chance.uniform(0, 4), 3.0)]
            put(m, p, [3.2, 4.2, 3.2, 0.3], "locks", hang, count=8, sides=7, **pelt)
    # Its head lies on the right of the chest and looks at whoever comes
    at = np.array(body.ring(-36, high - 15, 8.0))
    place = frame_at(at, (0.90, -0.26, -0.20), (0.25, 0.1, 1), 1.12 if wide > 20 else 1.0)
    hide = dict(colors="PELTS", fuse="beast", sub=1)
    add = lambda shape, move, paint="locks", **more: m.add(moved(place, ([tuple(p + q for p, q in zip(v, move)) for v in shape[0]], shape[1])), paint, bone="body", **{**hide, **more})
    line = lambda points, radii, paint="locks", **more: put(m, [place(p) for p in points], [r * place.size for r in radii], paint, "body", **{**dict(count=8, sides=8), **hide, **more})
    add(ball(9.0, 8.4, 7.4, 14, 10), (-2, 0, 0))
    line([(3, 0, 1.5), (9, 0, -1.2), (13.5, 0, -2.6)], [5.6, 4.6, 3.6], tint=(1.25, 1.2, 1.1))
    line([(3, 0, -5.0), (8, 0, -7.0), (11.5, 0, -7.2)], [4.0, 3.0, 2.0], tint=(1.1, 1.0, 0.95))
    add(ball(2.0, 2.6, 1.8, 10, 7), (15.6, 0, -0.8), "cured", fuse=None, tint=(0.35, 0.3, 0.32))
    add(ball(5.0, 2.6, 1.0, 10, 6), (9, 0, -4.9), "gore", fuse=None, tint=(0.6, 0.5, 0.5))
    for side in (1, -1):
        g = lambda *p: (p[0], p[1] * side, p[2])
        line([g(6.5, 1.8, 4.4), g(6.0, 5.4, 4.8), g(1.5, 7.8, 3.6)], [1.5, 1.9, 1.2])
        m.press(place(g(8.2, 4.5, 2.2)), 3.0 * place.size, 2.0 * place.size, tuple(-place.axes[:, 0]), "beast")
        add(ball(1.5, 1.6, 1.5, 9, 7), g(6.4, 4.5, 2.4), "eye", fuse=None, color=AMBER, glow=0.9)
        line([g(-3, 5.5, 5.5), g(-4.5, 8.4, 10), g(-5, 9.6, 13.5)], [3.2, 2.4, 0.4])
        for x_, y_, long in ((13.0, 2.6, 5.2), (10.0, 3.6, 3.0), (7.4, 4.0, 2.6)):
            line([g(x_, y_, -3.6), g(x_ + 0.3, y_ * 1.03, -3.6 - long * 0.6), g(x_ - 0.3, y_, -3.6 - long)], [0.95, 0.75, 0.1], "bone", fuse=None, colors="IVORIES", count=5, sides=6, sub=0)
    for i in range(14):
        # Its mane
        a = math.radians(30 + i * 300 / 13)
        line([(-4, 6 * math.sin(a), 6 * math.cos(a)), (-5, 11 * math.sin(a), 10.5 * math.cos(a)), (-9, 14 * math.sin(a), 13 * math.cos(a) - 2)], [3.2, 2.8, 0.3], sides=7)
    # The paws are knotted over the other shoulder
    for dy in (0, 5):
        a = body.ring(30 + dy * 2, high - 14 - dy, 8.5)
        put(m, [body.ring(62, high - 8 - dy, 7), a, body.ring(4 + dy, high - 22 - dy * 2, 7.5)], [3.6, 3.2, 3.9], "locks", "body", count=9, sides=8, colors="PELTS", sub=1)
        x, y, z = body.ring(4 + dy, high - 22 - dy * 2, 9.5)
        for k in (-1, 0, 1):
            put(m, [(x, y + k * 2, z - 2), (x + 1.8, y + k * 2.3, z - 4.5), (x + 1.2, y + k * 2.5, z - 7)], [0.95, 0.8, 0.1], "horn", "body", count=5, sides=6, sub=0)
    m.blood(tuple(place((11, 0, -8))), 9, 1.0)
    m.blood(body.ring(180, 70, 4), 13, 0.8)


def robe_executioner(m, body):
    """Pyjamas, technically: striped, with slippers left at home. The hood has the day off as well and hangs at the back, looking around."""
    stripes = lambda q: (np.abs((np.degrees(np.arctan2(q[:, 1], q[:, 0])) / 15.0) % 1 - 0.5) < 0.11) | (q[:, 2] < 17.5)
    gown(m, body, 10, 15, lining=2.4, count=10, deep=3.2, flare=1.06, colors="SOOTS", pattern=stripes, second="CRIMSONS", share=1.5)
    sleeves(m, body, 0.36, cuff=dict(paint="wool", colors="CRIMSONS", detail=0.4), flare=1.14, colors="SOOTS", detail=0.6)
    # Leather over the shoulders, riveted, with a red edge
    top, high = yoke(14, 34, 0.55), body.rows[-1][0]
    rows = [(body.at(high)[0], *body.at(high, 1.6)[1:], high + 0.5), (-0.6, *body.at(high - 6, 3.0)[1:], high - 4), (-0.6, *body.at(high - 13, 3.4)[1:], high - 13), (-0.8, *body.at(high - 21, 4.4)[1:], high - 23)]
    m.add(skirt(rows, 4, 5, 48, 0.05, thick=1.6), "cured", bone=top, sub=2, colors="SOOTS", tint=(0.52, 0.49, 0.56), share=1.3)
    edge = [body.ring(a, high - 21.5 + (2 if (a // 15) % 2 else 0), 5.0) for a in range(0, 360, 15)]
    rim(m, edge, 1.1, top, "wool", closed=True, colors="CRIMSONS", detail=0.4)
    rivets(m, [body.ring(a, high - 15, 5.0) for a in range(0, 360, 30)], 1.1, top, colors="BRASSES")
    # Collar and clasp
    x, rx, ry = body.at(high, 1.4)
    rim(m, [(x + rx * math.cos(a), ry * math.sin(a), high + 0.5 - 1.5 * math.cos(a)) for a in (math.tau * i / 18 for i in range(18))], 2.5, top, "wool", closed=True, colors="CRIMSONS", detail=0.5)
    x, y, z = body.ring(0, high - 8, 4.4)
    m.add(moved(frame_at((x, y, z), (1, 0, 0.25), (0, 0.7, 0.7), 1.0), box(2.2, 6.6, 6.6, 0.25)), "plate", bone="body", sub=0, bevel=0.5, colors="BRASSES", rust=0.0)
    m.add(ball(1.2, 1.9, 1.9, 10, 7), "eye", (x + 1.2, y, z), bone="body", sub=1, color=RED, glow=0.6)
    for z in (90, 82, 66, 54):
        x, y, zz = body.ring(0, z, 1.8)
        m.add(ball(1.0, 1.8, 1.8, 10, 7), "plate", (x, y, zz), bone=carried(body), sub=1, colors="BRASSES", rust=0.0, share=0.8)
    # The cord of a dressing gown. He had one at hand.
    belt(m, body, body.waist - 1, "rope", 1.7, 1.8, thick=1.7)
    x, y, z = body.ring(-30, body.waist - 2, 3.0)
    for k in range(4):
        rim(m, [(x + 0.4, y + 2.4 * math.cos(a), z - 2 - k * 2.0 + 0.6 * math.sin(a)) for a in (math.tau * i / 8 for i in range(8))], 1.1, "hips", "rope", closed=True, thick=1.1)
    loop = [(x + 1.5, y + 5.6 * math.sin(a), z - 20 + 9 * math.cos(a)) for a in (math.tau * i / 14 for i in range(15))]
    put(m, loop, [1.15] * 3, "rope", carried(body), count=26, sides=7, sub=0, thick=1.15)
    # The hood at the back: empty, and still awake
    x, _, z = body.ring(180, high - 12, 3.5)
    place = frame_at((x - 4.5, 0, high - 15), (-1, 0, 0.10), (-0.10, 0, 1), 1.0)
    line = lambda points, radii, **more: put(m, [place(p) for p in points], radii, "wool", "body", count=14, sides=14, sub=1, colors="SOOTS", tint=(0.8, 0.76, 0.86), detail=0.7, **more)
    line([(-3, 0, 9.5), (0.5, 0, 4), (1.5, 0, -4), (0.5, 0, -12), (-1, 0, -19), (-2, 0, -24)], [5.5, 9.6, 10.4, 8.0, 4.2, 0.4], fuse="hood")
    for side in (1, -1):
        m.press(place((11, side * 4.0, -1.5)), (5, 3.0, 2.4), 2.6, tuple(-place.axes[:, 0]), "hood")
        m.add(moved(place, ([(a + 9.0, b + side * 4.0, c - 1.5 - 0.35 * side * b) for a, b, c in ball(1.2, 2.3, 1.5, 10, 7)[0]], ball(1.2, 2.3, 1.5, 10, 7)[1])), "eye", bone="body", sub=1, color=RED, glow=0.85)
    m.blood(body.ring(-10, 26, 2), 15, 0.9)
    m.blood(body.ring(190, 30, 2), 14, 0.8)


# Name of the item: (builder, triangles, finest detail in cm)
ROBES = {
    "RobeApprentice": (robe_apprentice, 7900, 0.36), "RobeQuilt": (robe_quilt, 7900, 0.38), "RobeBandage": (robe_bandage, 7900, 0.38),
    "RobeHide": (robe_hide, 7900, 0.40), "RobeExecutioner": (robe_executioner, 7900, 0.36),
}
# The one that is sculpted and painted
MODEL = "Mage"


def skeleton(m, hero):
    """The bones that a robe hangs on, of any hero."""
    from courtiers import human_bones
    body = BODIES[hero]
    human_bones(m, **body.joints)
    if body.tail:
        m.bone(body.tail[0], (-15, 0, body.tail[2]), "hips")
        m.bone(body.tail[1], (-20, 0, body.tail[3]), body.tail[0])


def build(m, robe, hero):
    skeleton(m, hero)
    m.near, m.cluster, m.palette, m.means = True, 0.6, 96, 4
    ROBES[robe][0](m, BODIES[hero])
    for part in m.parts:
        part["rules"].setdefault("home", robe)


# Surfaces for sculpt.py and paints for paintwork.py that only clothes have. Both see the same point, so that seams and colours meet.

def patches(p):
    """The patches of the quilt: which one a point is in, and how far it is from a seam, in cm. Nine around, some of them sewn from two."""
    angle, around, tall = np.arctan2(p[:, 1], p[:, 0]), 9, 15.0
    row = p[:, 2] / tall + 0.10 * np.sin(angle * 3 + 1) + 0.3
    column = angle / math.tau * around + 0.05 * np.sin(p[:, 2] * 0.35) + 0.5
    i, j = np.floor(column) % around, np.floor(row)
    wide = math.tau * np.maximum(6.0, np.hypot(p[:, 0], p[:, 1])) / around
    u, v = column % 1, row % 1
    edge = np.minimum(np.minimum(u, 1 - u) * wide, np.minimum(v, 1 - v) * tall)
    name = (i * 4 + j * 7).astype(int)
    # A third of them is cut in two, across or from corner to corner
    kind = (i * 5 + j * 3).astype(int) % 6
    cut = np.where(kind == 1, (u - 0.5) * wide, np.where(kind == 4, (u - v) * 0.7 * wide, 99.0))
    return name + np.where((cut > 0) & (cut < 50), 5, 0), np.minimum(edge, np.abs(cut))


def surfaces():
    def quilt(part, p, n):
        _, edge = patches(p)
        return 1.5 * step(0.0, 5.0, edge) ** 0.6 - 0.25 * step(0.45, 0.1, edge) + 0.45 * fbm(p, 4.5, 2, 611) - 0.9

    def cap(part, p, n):
        return 0.5 * fbm(p, 9, 2, 612) - 0.25 * step(0.72, 1, ridge(p, 8, 613))

    def wart(part, p, n):
        return 0.45 * fbm(p, 2.0, 3, 614)
    return dict(quilt=quilt, cap=cap, wart=wart, ball=lambda part, p, n: 0.06 * fbm(p, 2, 2, 615))


def paints(w):
    """w is paintwork.py."""
    w.FELTS = w.ramp("120b0a", "2c1b14", "4c3120", "6f4a2f", "936a45", "b88f62", "deba8c")
    w.DUSKS = w.ramp("0c0516", "22093a", "431360", "68238c", "9140b4", "ba70d2", "e6b4ee")
    w.TEALS = w.ramp("04100f", "0c2a2c", "17494a", "2a6e6a", "46958a", "74bca8", "b8e2ce")
    w.PLUMS = w.ramp("14060f", "34102a", "5c2048", "86386a", "ae5c8c", "d08cb0", "eec4d6")
    w.MUSTARDS = w.ramp("170c04", "3c2408", "6c440e", "9c6a18", "c69434", "e4bc62", "f8e4a8")
    w.COPPERS = w.ramp("1a0a08", "401a12", "743322", "a5533a", "cc7a55", "e8a880", "fbd8b8")
    w.CAPS = w.ramp("16030a", "3e0710", "740c14", "aa181a", "d6342a", "f06848", "ffb08c")
    at, mix = w.at, w.mix

    def quilt(s):
        name, edge = patches(s.q)
        light = s.light + 0.10 * step(40, 112, s.q[:, 2]) - 0.10 * step(40, 14, s.q[:, 2])
        colors = (w.CRIMSONS, w.MUSTARDS, w.TEALS, w.PLUMS, w.BANDAGES, w.CRIMSONS, w.MOSSES, w.PLUMS, w.MUSTARDS, w.DUSKS, w.TEALS)
        s.color = np.zeros((len(s.p), 3), np.float32)
        for i, ramp in enumerate(colors):
            here = name % len(colors) == i
            # Every third one was a shirt once: checked, or with dots
            weave = 0.12 * ((np.sin(s.q[:, 2] * 1.9) > 0.3) ^ (np.sin(np.arctan2(s.q[:, 1], s.q[:, 0]) * 33) > 0.3)) if i % 3 == 0 else 0.16 * (cells(s.q, 2.6, 620 + i)[0] < 0.24) if i % 3 == 1 else 0
            s.color = np.where(here[:, None], at(ramp, light - 0.13 + weave + 0.08 * fbm(s.p, 3, 2, 621)), s.color)
        # Large uneven stitches across every seam
        thread = step(1.5, 1.2, edge) * (np.sin((s.q[:, 2] + 15 * np.arctan2(s.q[:, 1], s.q[:, 0])) * 2.1) > 0.45)
        s.over(at(w.SOOTS, light), 0.45 * step(0.35, 0.1, edge))
        s.over(at(w.IVORIES, 0.45 + 0.5 * np.clip(s.light, 0, 1)), 0.95 * thread)
        s.over(at(w.MUDS, light), 0.35 * step(0.16, 0.4, fbm(s.p, 9, 3, 622)))
        s.rough[:], s.thin[:] = 0.86, 0.06
        s.relief = 0.25 * thread

    def cap(s):
        z = s.q[:, 2]
        s.color = at(w.CAPS, s.light - 0.04 + 0.10 * fbm(s.p, 6, 2, 631) + 0.08 * s.n[:, 2])
        s.over(at(w.IVORIES, s.light - 0.05), 0.9 * step(-0.25, -0.6, s.n[:, 2]))
        s.over(at(w.CAPS, s.light + 0.35), 0.4 * s.worn)
        s.rough, s.thin[:] = 0.22 + 0.1 * fbm(s.p, 3, 2, 632), 0.3

    def wart(s):
        s.color = at(w.BANDAGES, s.light + 0.16 + 0.10 * fbm(s.p, 1.6, 2, 633))
        s.rough[:] = 0.7

    def white(s):
        red = step(0.74, 0.95, ridge(s.p, 2.2, 641))
        s.color = at(w.IVORIES, s.light + 0.24)
        s.over(at(w.RAWMEAT, s.light + 0.15), 0.6 * red)
        s.rough[:] = 0.12

    plain_robe = w.PAINTS["wool"]
    def smoky(s):
        """Black cloth has to be told from the night behind it."""
        plain_robe(s)
        if s.rules.get("colors") == "SOOTS":
            s.color = s.color * np.array([1.05, 0.98, 1.16], np.float32) + 0.012
    w.PAINTS.update(quilt=quilt, cap=cap, wart=wart, ball=white, wool=smoky)
