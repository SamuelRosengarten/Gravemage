"""What the Alchemist holds: one design for each flask of Items.json. armoury.py turns them into models.

He holds them by the neck, which is at the origin. The belly is at +X, whatever closes it at -X, and because they hang from his hand, down is +X.
He is 110 pixels tall on screen, less than one for a centimetre: each of them needs an outline of its own. Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from anatomy import lock
from arms import BRASS, DARK, RUSTY, STEEL, band, disc, grow, knob, lines, ring_around, spots
from brood import frame_at, moved, put
from figures import sheet
from monstrous import prick
from oathbound import long_bone, rim
from rpg_mesh import ball, box, lathe
from sculpted import fbm, step
from staffs import chain, dead_hand, hold, rod, unit


def blown(m, profile, sides=30, paint="vessel", sub=0, **look):
    """Turned around the X axis. profile holds (radius, x)."""
    m.add(disc(profile, sides), paint, sub=sub, **{**dict(bevel=0.25, share=1.8), **look})


def filled(x):
    """Liquid up to x. Down is +X."""
    return lambda q: q[:, 0] - x


def cork(m, x=-8.0, size=2.4, colors="TIMBER"):
    put(m, [(x + 3, 0, 0), (x, 0, 0), (x - 2.6, 0, 0)], [size * 0.82, size, size * 1.08], "wood", None, count=5, sides=12, sub=1, share=0.5, colors=colors)


def spilt(m, at, way, long, colors="ACIDS", glow=0.5, radius=1.2):
    """Runs down the outside. Down is +X."""
    at, way = np.array(at, float), np.array(way, float)
    put(m, [tuple(at - (1.5, 0, 0)), tuple(at + way * long * 0.45), tuple(at + way * long * 0.85), tuple(at + way * long)], [radius * 0.8, radius * 0.7, radius * 1.15, radius * 0.5], "lit", None, count=9, sides=8, sub=1, share=0.35, colors=colors, glow=glow)


def vinegar(m):
    """A good year, a long time ago. It is working on the glass now."""
    green = dict(colors="ACIDS", glow=0.16, fill=filled(12), depth=26, lighter=-0.16)
    blown(m, [(0, -7), (2.3, -7), (2.3, -5.5), (2.0, -4), (2.1, 5), (2.8, 9), (5.6, 13), (8.2, 16.5), (8.8, 20), (8.8, 36), (8.0, 39), (6.0, 39.4), (4, 37), (0, 36)], tint=(0.72, 0.62, 0.28), **green)
    for x in (-5.2, 5.5):
        band(m, x, 2.5, 0.7, "wax", share=0.4)
    cork(m, -8, 2.2)
    # The label says wine, as far as it says anything
    chance = random.Random(2)
    grid = []
    for i, x in enumerate(np.linspace(20, 33, 9)):
        row = []
        for j in range(17):
            a = -1.5 + 3.0 * j / 16
            edge = 1.8 * chance.random() * (i in (0, 8)) * (1 if i else -1)
            row.append((x - edge, 9.15 * math.sin(a), 9.15 * math.cos(a)))
        grid.append(row)
    writing = grow(lines([(24, -5), (24, -2), (24, 3)], [(26.5, -6), (26.5, 5)], [(29, -4), (29, 2)], width=0.55), lines([(22.2, -4), (21.2, 0), (22.2, 4)], width=0.4))
    gone = spots((30, 4.6, 2.4, 2.0), (25, -6.0, 1.6, 1.8), (31.5, -1.5, 1.4, 1.5), axes=(0, 1))
    m.add(sheet(grid, 0.5), "paper", sub=1, share=0.8, marks=[(writing, "SOOTS", -0.25), (gone, "ACIDS", 0.1, dict(glow=0.5))], carve=[(gone, -0.7)])
    for y, z, long in ((4.8, 7.8, 9), (-1.5, 9.4, 7), (-6.2, 6.6, 11)):
        spilt(m, (31, y, z), (1, 0.05 * y, -0.04), long)
    # Grapes that stayed on the neck
    put(m, [(8, 3, 1), (12, 7, 3), (16, 11, 2)], [0.6, 0.6, 0.5], "wood", None, count=7, sides=6, sub=0, share=0.25)
    for i in range(13):
        a, r = 2.4 * i, 2.6 * (1 - i / 16)
        m.add(ball(1.9, 1.8, 1.8, 10, 7), "glass" if i % 4 else "leather", (13 + 0.95 * i, 11.6 + r * math.cos(a), 2 + r * math.sin(a)), sub=1, share=0.25, **(dict(color=(0.16, 0.05, 0.16)) if i % 4 else dict(colors="SOOTS")))


def oil(m):
    """He kept one for emergencies. The wick is still wet."""
    copper = dict(colors="KETTLES", green=0.35)
    blown(m, [(0, -4), (2.2, -4), (2.1, 4), (3.2, 6.5), (4.6, 8), (5.2, 14), (8.4, 22), (11.8, 31), (12.4, 33), (12.4, 36), (11.0, 37.2), (0, 37.2)], paint="patina", **copper)
    for x, r in ((8.5, 5.0), (20.5, 8.3), (33.5, 12.6)):
        band(m, x, r, 0.9, "patina", share=0.6, green=0.7)
    # The spout, as long as the can, with a flame that nobody lit
    line = [(30, 0, 9), (24, 0, 16), (13, 0, 19), (4, 0, 24), (-3, 0, 25)]
    put(m, line, [2.9, 2.2, 1.6, 1.25, 1.2], "patina", None, count=24, sides=11, sub=1, share=1.0, half="head", **copper)
    rim(m, [(-3, 1.3 * math.cos(a), 25 + 1.3 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 0.7, None, "patina", closed=True, count=14, share=0.3, half="head")
    put(m, [(-3, 0, 25), (-7, 0, 25.4), (-11, 0.6, 25), (-17, -0.4, 26)], [1.2, 2.7, 1.7, 0.05], "lit", None, count=10, sides=10, sub=1, share=0.6, half="head", colors="HOTS", glow=0.7)
    # Its handle, and a strut
    put(m, [(8, 0, -4.5), (10, 0, -13), (20, 0, -17), (29, 0, -13), (32, 0, -11)], [1.2, 1.5, 1.6, 1.5, 1.2], "patina", None, count=20, sides=9, flat=0.6, sub=1, share=0.7, **copper)
    put(m, [(11.5, 0, 5.6), (12.5, 0, 18.4)], [0.8, 0.8], "metal", None, count=4, sides=7, sub=0, share=0.3, **DARK)
    m.add(ball(4.2, 3.4, 1.2, 14, 8), "lit", (25, 0, 9.0), (0, 20, 0), sub=1, share=0.5, colors="HOTS", glow=0.4)
    rim(m, [(25 + 4.2 * math.cos(a), 3.5 * math.sin(a), 9.4 + 1.5 * math.cos(a)) for a in (math.tau * i / 14 for i in range(14))], 0.7, None, closed=True, count=20, share=0.35, **BRASS)
    for x in (-3.4, 3.6):
        band(m, x, 2.6, 0.8, **RUSTY)
    cork(m, -5.5, 2.2, "SOOTS")
    for a, x, long in ((0.3, 31, 6), (2.0, 33, 8), (3.8, 30, 9), (5.2, 33, 6)):
        put(m, [(x, 12.2 * math.cos(a), 12.2 * math.sin(a)), (x + long * 0.6, 13.0 * math.cos(a), 13.0 * math.sin(a)), (x + long, 12.4 * math.cos(a), 12.4 * math.sin(a))], [0.9, 0.9, 1.3], "gore", None, count=7, sides=7, sub=1, share=0.3, tint=(0.16, 0.14, 0.14))


def well(m):
    """The bucket came up full."""
    staves = lambda q: step(0.94, 0.99, np.abs(np.cos(6.5 * np.arctan2(q[:, 2], q[:, 1]))))
    blown(m, [(0, 20), (10.2, 20), (10.6, 14), (12.2, 14), (12.0, 20), (10.4, 37), (9.4, 38), (0, 38)], paint="wood", share=1.6, tint=(0.80, 0.74, 0.70), carve=[(staves, -0.6)], marks=[(staves, "SOOTS", -0.35)])
    for x, r in ((18, 12.2), (32, 10.9)):
        rim(m, ring_around(x, r, 18), 1.0, None, "metal", closed=True, count=30, share=0.5, **RUSTY)
    # Black water, and it is cold enough to smoke
    m.add(disc([(0, 15.2), (5, 15.0), (10.7, 15.3), (10.5, 17), (0, 17)], 26), "vessel", sub=0, share=0.7, colors="GASLIGHTS", tint=(0.55, 0.75, 0.85), fill=lambda q: q[:, 0] * 0 + 12, depth=20, glow=0.14)
    # The handle, and a good knot around it
    put(m, [(18, 12.6, 0), (12, 11.4, 0), (8.2, 6, 0), (7.6, 0, 0), (8.2, -6, 0), (12, -11.4, 0), (18, -12.6, 0)], [1.0, 1.0, 1.1, 1.2, 1.1, 1.0, 1.0], "metal", None, count=30, sides=8, sub=0, share=0.7, half="head", **RUSTY)
    for s in (1, -1):
        knob(m, (18, 12.6 * s, 0), 1.8, share=0.35, **RUSTY)
    put(m, [(-10, 0, 0), (-3, 0.3, 0), (8, 0, 0)], [2.0, 2.2, 2.1], "rope", None, count=10, sides=10, sub=0, thick=2.0, share=0.7)
    for k in range(3):
        rim(m, [(4.0 + 2.0 * (k - 1) + 0.6 * math.cos(a), 2.9 * math.cos(a), 2.9 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.25, None, "rope", closed=True, count=16, thick=1.25, share=0.35)
    put(m, [(-9, 0, 0), (-14, 2, 1), (-12, 5, 2), (-5, 6, 2)], [1.6, 1.5, 1.4, 1.5], "rope", None, count=12, sides=8, sub=0, thick=1.5, share=0.4)
    # Somebody did come up, as far as the wrist
    dead_hand(m, (17, 5.5, 2), (-1, 0.55, 0.35), (0.2, 0.8, 0.5), 0.72, (0.25, 0.35, 0.3, 0.5), "skin", colors="DROWNED", share=0.5)
    for y, z, long in ((3, 4, 15), (-5, -3, 12), (-3, 6, 9)):
        # Weed
        put(m, [(15, y, z), (12.5, y * 1.9, z * 1.9), (17, y * 2.5, z * 2.5), (17 + long, y * 2.3, z * 2.3)], [0.7, 1.1, 1.1, 0.4], "fur", None, count=12, sides=7, flat=0.45, sub=1, share=0.35, colors="WEEDS")
    for a, long in ((0.8, 6), (2.7, 8), (4.4, 5)):
        put(m, [(37, 9.4 * math.cos(a), 9.4 * math.sin(a)), (37 + long * 0.7, 9.2 * math.cos(a), 9.2 * math.sin(a)), (37 + long, 9.2 * math.cos(a), 9.2 * math.sin(a))], [0.9, 0.6, 0.9], "ice", None, count=6, sides=7, sub=1, share=0.25, glow=0.1)


def weather(m):
    """Plums, it says on the lid. Somebody has crossed that out."""
    blown(m, [(0, 6), (5.6, 6), (5.8, 9), (9.6, 11.5), (12.6, 16), (13.4, 22), (13.0, 30), (11.0, 35), (7, 36.5), (0, 36.5)], share=1.9, colors="GASLIGHTS", tint=(0.55, 0.62, 0.80), fill=filled(10), depth=46, glow=0.06, lighter=-0.24)
    # Clouds press against the glass
    chance = random.Random(8)
    for i in range(20):
        a, x = 2.4 * i, 13 + 9.0 * chance.random()
        r = float(np.interp(x, (11.5, 16, 22, 30), (9.6, 12.6, 13.4, 13.0)))
        size = chance.uniform(3.0, 4.8)
        m.add(ball(size * 0.9, size, size, 10, 7), "silk", (x, (r - size * 0.62) * math.cos(a), (r - size * 0.62) * math.sin(a)), sub=1, fuse="cloud", share=0.4, colors="STONES", tint=(0.55, 0.55, 0.70))
    for a in (0.4, 1.7, 2.9, 4.2, 5.4):
        # And from every one of them
        c, s = math.cos(a), math.sin(a)
        side = np.array((0, -s, c))
        line = []
        for k, (x, off) in enumerate(((20, 0), (24, 2.4), (25, -0.8), (30, 1.6), (31, -1.2), (35.5, 0.6))):
            r = float(np.interp(x, (16, 22, 30, 35), (12.7, 13.5, 13.1, 11.2))) + 0.25
            line.append(tuple(np.array((x, r * c, r * s)) + side * off))
        for p, q in zip(line, line[1:]):
            put(m, [p, q], [0.95, 0.75], "lit", None, count=3, sides=6, sub=0, share=0.2, colors="GASLIGHTS", glow=0.8, light=lambda q: 0.10)
    # Lid, wire and a lock that is not enough
    blown(m, [(0, 1.5), (6.2, 1.5), (6.6, 2.4), (6.6, 6.4), (6.0, 7), (0, 7)], paint="metal", share=0.7, colors="BRASSES", rust=0.35)
    put(m, [(3, 0, 0), (-2, 0, 0), (-9, 0, 0)], [2.8, 2.2, 2.5], "metal", None, count=8, sides=11, sub=1, share=0.6, colors="STEELS", rust=0.2)
    knob(m, (-9.5, 0, 0), (1.8, 3.2, 3.2), colors="STEELS", rust=0.2, share=0.5)
    for s in (1, -1):
        put(m, [(0.8, 0, 0), (1.0, 5.0 * s, 0), (5, 7.6 * s, 0), (10.5, 8.6 * s, 0)], [0.6] * 3, "metal", None, count=10, sides=6, sub=0, share=0.3, **DARK)
    rim(m, ring_around(10.2, 8.2, 16), 0.7, None, closed=True, count=24, share=0.35, **DARK)
    chain(m, [(9, 8.6, 2), (16, 13.4, 4), (24, 14.6, 1), (31, 13.2, -5), (36, 7, -8)], 2.2, 0.75, **RUSTY)
    m.add(box(6, 3, 5, 0.15), "metal", (10, 0, 9.6), (0, -36, 0), sub=0, bevel=0.5, share=0.45, **BRASS)
    put(m, [(8, 1.8, 8), (4.5, 1.6, 8), (4.5, -1.6, 8), (8, -1.8, 8)], [0.7] * 3, "metal", None, count=10, sides=7, sub=0, share=0.3, **DARK)


def perfume(m):
    """Six rings on one neck. She never took them off, she took them over."""
    rose = dict(colors="BLUSHED", glow=0.05, depth=34, lighter=-0.26)
    # A heart cut like a stone
    outline = [(7, 2.4), (9.5, 7.5), (14, 12.5), (20, 14.2), (26, 11.6), (33, 5.8), (38, 0.6)]
    rings = []
    for x, w in outline:
        flat = 0.58 + 0.10 * (x > 20)
        rings.append([(x - 2.2 * math.cos(2 * a) * (x < 15) * (w > 6), w * math.cos(a), w * flat * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))])
    n = 10
    verts = [p for r in rings for p in r]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)] + [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    m.add((verts, faces), "vessel", sub=0, bevel=0.5, share=1.8, fill=filled(13), **rose)
    gold = dict(colors="GILDED", rust=0.0)
    for k in range(6):
        rim(m, ring_around(-5.6 + 2.2 * k, 2.35 + 0.1 * (k % 2), 14), 0.72, None, closed=True, count=22, share=0.4, **(gold if k % 3 else dict(colors="STEELS", rust=0.0)))
        if k % 2:
            m.add(ball(1.1, 1.1, 0.9, 7, 5), "glass", (-5.6 + 2.2 * k, 0, 3.4), sub=0, share=0.2, color=((0.9, 0.9, 1.0), (0.9, 0.05, 0.1), (0.2, 0.9, 0.5))[k // 2])
    put(m, [(-8, 0, 0), (0, 0, 0), (8.5, 0, 0)], [2.0, 2.0, 2.3], "metal", None, count=7, sides=11, sub=0, share=0.5, **gold)
    for s in (1, -1):
        # Leaves of gold hold the glass
        put(m, [(6.5, 2 * s, 0), (9, 7.6 * s, 0), (15, 13.2 * s, 0), (22, 14.4 * s, 0), (25, 11.6 * s, 0)], [1.3, 1.2, 1.1, 0.9, 0.2], "metal", None, count=16, sides=8, flat=0.6, sub=0, share=0.5, **gold)
        put(m, [(6.5, 0, 2 * s), (10, 0, 5.4 * s), (18, 0, 8.4 * s), (25, 0, 7.6 * s)], [1.2, 1.1, 0.9, 0.2], "metal", None, count=12, sides=8, flat=0.6, sub=0, share=0.4, **gold)
    # The bulb one squeezes, and its tassel
    put(m, [(-7.5, 0, 0), (-10, 0, 3), (-9, 0, 9), (-4, 0, 13)], [0.9, 0.9, 0.9, 1.1], "leather", None, count=14, sides=8, sub=0, share=0.4, colors="CRIMSONS")
    m.add(ball(6.2, 4.6, 4.6, 16, 11), "robe", (1.0, 0, 16.5), sub=1, share=0.8, colors="CRIMSONS")
    rim(m, [(7.0, 1.6 * math.cos(a), 16.5 + 1.6 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 0.7, None, closed=True, count=14, share=0.25, **gold)
    for k in range(9):
        a = math.tau * k / 9
        lock(m, [(7.5, 1.2 * math.cos(a), 16.5 + 1.2 * math.sin(a)), (12, 2.2 * math.cos(a), 16.5 + 2.2 * math.sin(a)), (19, 2.6 * math.cos(a), 16.5 + 2.6 * math.sin(a))], 1.0, "locks", None, k, 0.2, 0.7, share=0.22, colors="CRIMSONS")
    # She kissed it
    lips = grow(spots((22.5, 2.4, 1.5, 3.0, 12), (22.5, -2.4, 1.5, 3.0, -12), (25.4, 0, 1.7, 4.2), axes=(0, 1)))
    m.parts[0]["rules"]["marks"] = [(lambda q: lips(q) * (q[:, 2] > 2) * (np.abs(q[:, 0] - 24 - 0.05 * q[:, 1] ** 2) > 0.35), "CRIMSONS", 0.1)]
    knob(m, (-9.6, 0, 0), 2.3, paint="glass", color=(0.95, 0.35, 0.5), share=0.35)


def mercury(m):
    """Three drops a day. The hat is his."""
    silver = dict(colors="STEELS", rust=0.0)
    # A medicine bottle with flat sides, and a scale on it that stops at three
    rings = []
    for x, w in ((6, 2.4), (8, 3.0), (11, 7.6), (13, 9.0), (34, 9.0), (36.5, 7.6)):
        rings.append([(x, w * math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)), 0.66 * w * math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a))) for a in (math.tau * (i + 0.5) / 16 for i in range(16))])
    n = 16
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(5 * n, 6 * n))]
    scale = lines(*[[(16 + 3 * k, 2.0 if k % 2 else 0.0), (16 + 3 * k, 5.0)] for k in range(6)], width=0.5)
    m.add(([p for r in rings for p in r], faces), "vessel", sub=0, bevel=0.4, share=1.7, colors="STEELS", fill=filled(15), depth=60, glow=0.0, lighter=-0.20, marks=[(lambda q: scale(q) * (q[:, 2] > 3), "IVORIES", 0.3)], carve=[(lambda q: scale(q) * (q[:, 2] > 3), 0.4)])
    put(m, [(8, 0, 0), (0, 0, 0), (-7, 0, 0)], [2.4, 2.0, 2.3], "metal", None, count=7, sides=11, sub=0, share=0.5, **silver)
    for x in (-5, 5.4):
        band(m, x, 2.5, 0.7, **silver)
    # The top hat, worn at the end where others have a cork
    felt = dict(paint="robe", colors="SOOTS", tint=(1.0, 0.92, 1.15))
    tilt = lambda shape: [(x, y + 0.14 * (x + 7), z + 0.10 * (x + 7)) for x, y, z in shape[0]]
    for profile, share in (([(0, -7), (10.4, -6.0), (11.0, -6.8), (10.6, -7.8), (6.6, -8.6), (6.4, -10), (6.2, -16), (7.4, -24), (7.0, -25), (0, -25.2)], 1.4),):
        shape = disc(profile, 26)
        m.add((tilt(shape), shape[1]), sub=1, share=share, **felt)
    shape = disc([(6.7, -8.4), (7.1, -8.8), (7.0, -12.2), (6.5, -12.6), (6.0, -10.5)], 24)
    m.add((tilt(shape), shape[1]), "robe", sub=0, share=0.5, colors="CRIMSONS")
    m.add(box(4.6, 5.8, 0.5, 0.1), "paper", (-13.6, 1.4, 6.6), (0, 0, 14), sub=0, bevel=0.1, share=0.3, marks=[(lines([(-12.4, 0), (-12.4, 3)], [(-14.4, -0.4), (-14.4, 3)], width=0.4), "SOOTS", -0.3)])
    # It gets out, and it stays together
    for x, y, z, r in ((20, 9.8, 1, 1.7), (24, 10.4, 2.0, 1.1), (30, -9.8, 0, 2.0), (26, -10.2, 1.5, 1.0), (38.5, 2, 1, 2.3), (41.5, 3.4, 0.4, 1.3), (39, -4, 0, 1.5), (43.5, 1.6, 1.2, 0.8), (33, 10, -1, 1.3)):
        m.add(ball(r * 1.1, r, r, 12, 8), "metal", (x, y, z), sub=1, share=0.3, colors="STEELS", rust=0.0, tint=(1.15, 1.15, 1.2))
    # The spoon, bent by somebody in a hurry
    put(m, [(12, -7, 5.2), (20, -8, 7.8), (30, -6, 7.2), (34, -5, 6.4)], [0.8, 0.9, 0.8, 1.1], "metal", None, count=14, sides=7, flat=0.5, sub=0, share=0.35, colors="BRASSES", rust=0.2)
    m.add(ball(4.0, 2.6, 1.2, 12, 8), "metal", (37, -4.4, 6.4), sub=1, share=0.35, colors="BRASSES", rust=0.2)
    rim(m, [(14, 9.6 * math.cos(a), 6.8 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 0.55, None, "rope", closed=True, count=24, thick=0.55, share=0.3)


def nothing(m):
    """What is left of a bottle when the nothing in it gets hungry."""
    dim = dict(paint="vessel", colors="STONES", fill=filled(90))
    blown(m, [(0, -5.5), (2.9, -5.5), (3.0, -4), (2.1, -3), (2.1, 4), (3.0, 8), (5.6, 11), (5.0, 11.6), (0, 9)], share=0.9, **dim)
    # Shards that stay where the belly was
    chance = random.Random(5)
    for i in range(17):
        a, t = 2.4 * i + 0.3, (i + 0.5) / 17
        x = 11 + 27 * t
        r = float(np.interp(x, (11, 17, 24, 32, 38), (6.5, 11.5, 13.0, 11.5, 6.0))) + chance.uniform(-0.4, 1.8)
        c, s = math.cos(a), math.sin(a)
        out, along_, side = np.array((0.25 * (t - 0.5), c, s)), np.array((1.0, -0.25 * (t - 0.5) * c, -0.25 * (t - 0.5) * s)), np.array((0, -s, c))
        turn, size = chance.uniform(0, 3), chance.uniform(3.0, 5.2)
        points = [(size * k * math.cos(turn + b), size * k * 0.72 * math.sin(turn + b)) for b, k in ((0, 1.25), (1.3, 0.8), (2.4, 1.0), (3.9, 0.75), (5.0, 1.0))]
        at = np.array((x, r * c, r * s))
        front = [tuple(at + along_ * u + side * v - out * 0.02 * (u * u + v * v)) for u, v in points]
        back = [tuple(np.array(p) - out * 0.8) for p in front]
        m.add((front + back, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, k + 5, (k + 1) % 5 + 5, (k + 1) % 5) for k in range(5)]), sub=0, bevel=0.15, share=0.35, tint=(1.3, 1.35, 1.6), **dim)
    # And it
    m.add(ball(7.6, 7.6, 7.6, 24, 16), "void", (24.5, 0, 0), sub=1, share=0.9, dull=1)
    for k, (r, lean) in enumerate(((9.6, 0.35), (8.6, -0.5))):
        line = [(24.5 + r * math.sin(a) * lean, r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 22 for i in range(22))]
        rim(m, line, 0.65 - 0.15 * k, None, "lit", closed=True, count=40, share=0.5, colors="DUSKLIGHT", glow=0.55, light=lambda q: 0.0)
    for i in range(4):
        # The room, or the last of it
        a = 1.6 * i + 0.7
        at = (24.5 + 6 * math.sin(a * 2), 10.6 * math.cos(a), 10.6 * math.sin(a))
        if i == 0:
            m.add(box(3.2, 3.2, 0.9, 0.1), "wood", at, (20, 40, 10), sub=0, bevel=0.15, share=0.2)
        elif i == 1:
            put(m, [at, (at[0] + 2.5, at[1], at[2] + 3)], [0.9, 0.7], "bone", None, count=4, sides=7, sub=1, share=0.2)
        else:
            m.add(ball(1.2, 1.0, 1.2, 8, 6), "grave", at, sub=1, share=0.2)
    for x in (-8.5, 6.8):
        long_bone(m, (x, -4.4, 2.0), (x, 4.4, 2.0), 0.95, None)
    hold(m, "SOOTS", 2.3, -3, 5, 0.6)


def vintage(m):
    """The last supper of the order. Everybody drank, and the helm of the steward went round."""
    steel = {**STEEL, "rust": 0.3, "colors": "IRONS"}
    # A helm, held by what was its neck: crown down, full to the eyes
    blown(m, [(0, 6), (5.4, 6), (7.4, 7.6), (8.6, 11), (10.8, 14), (12.0, 20), (12.2, 27), (11.0, 33), (8.0, 38), (4.0, 41), (0, 42)], paint="metal", share=1.9, carve=[(lines([(12, 0), (40, 0)], width=1.0), 0.6)], **steel)
    for s in (1, -1):
        put(m, [(21.5, 1.2 * s, 12.2), (20.4, 5.5 * s, 11.0), (19.6, 9.8 * s, 7.2)], [0.8, 1.7, 0.5], "lit", None, count=10, sides=8, sub=1, share=0.5, colors="BLOODLIGHT", glow=0.9)
        put(m, [(23.6, 0.8 * s, 12.8), (22.8, 5.5 * s, 11.8), (21.6, 10.4 * s, 7.6)], [1.0, 1.3, 0.8], "metal", None, count=10, sides=8, sub=1, share=0.45, colors="BRASSES", rust=0.25)
        for k in range(4):
            m.add(ball(1.0, 0.6, 0.6, 8, 5), "void", (15.5 - 1.1 * (k % 2), (3.0 + 2.2 * (k // 2)) * s, 10.6 - 0.8 * (k // 2)), sub=0, share=0.12)
        # Wings of the order, one of them cut
        for k in range(4 if s > 0 else 2):
            put(m, [(19 + 2.4 * k, 11.6 * s, -1), (13 + 3.6 * k, 17 * s, -2), (4 + 5.2 * k, (22 - 1.6 * k) * s, -3)], [1.9, 1.5, 0.2], "metal", None, count=9, sides=8, flat=0.5, sub=1, share=0.4, colors="BRASSES", rust=0.3)
    put(m, [(8, 0, 9.2), (16, 0, 12.4), (26, 0, 13.2), (36, 0, 10)], [1.0, 1.2, 1.2, 0.8], "metal", None, count=14, sides=8, sub=0, share=0.5, colors="BRASSES", rust=0.25)
    # Wine, or somebody
    for x, y, z, long in ((20.5, 3, 12.4, 13), (20, -6, 11, 16), (20, 8, 9, 8), (40, 1, 0, 6), (38, -4, 2, 8)):
        put(m, [(x, y, z), (x + long * 0.5, y * 1.04, z + 0.4), (x + long * 0.9, y, z), (x + long, y, z - 0.2)], [1.0, 0.8, 1.25, 0.4], "gore", None, count=9, sides=8, sub=1, share=0.35)
    # Neck of the bottle, its seal, and a crown of thorns
    put(m, [(-8, 0, 0), (0, 0, 0), (7, 0, 0)], [2.5, 2.1, 2.9], "metal", None, count=8, sides=12, sub=0, share=0.5, **DARK)
    m.add(ball(3.4, 3.5, 3.5, 14, 9), "wax", (-9, 0, 0), sub=1, share=0.6, marks=[(lambda q: q[:, 0] * 0 + 1, "CRIMSONS", 0.1, dict(rough=0.2))])
    for a, long in ((0.5, 5), (2.2, 7), (3.9, 4), (5.3, 6)):
        put(m, [(-8.5, 2.8 * math.cos(a), 2.8 * math.sin(a)), (-8.5 + long * 0.7, 3.2 * math.cos(a), 3.2 * math.sin(a)), (-8.5 + long, 2.9 * math.cos(a), 2.9 * math.sin(a))], [1.1, 0.8, 1.1], "wax", None, count=6, sides=7, sub=1, share=0.25, marks=[(lambda q: q[:, 0] * 0 + 1, "CRIMSONS", 0.1, dict(rough=0.2))])
    for turn in (0, 1.0):
        rim(m, [(8.2 + 0.9 * math.sin(3 * a + turn * 3), (8.4 + 0.6 * math.cos(4 * a)) * math.cos(a), (8.4 + 0.6 * math.cos(4 * a)) * math.sin(a)) for a in (math.tau * i / 20 for i in range(20))], 0.75, None, "wood", closed=True, count=36, share=0.4, colors="SOOTS", tint=(1.6, 1.2, 1.1))
    for i in range(11):
        a = math.tau * i / 11
        prick(m, (8.2, 8.8 * math.cos(a), 8.8 * math.sin(a)), (0.5 * (-1) ** i, math.cos(a), math.sin(a)), 4.2, 0.75, None, share=0.2)
    m.stains.append(((24, 3, 12), 11, 0.8))


def sap(m):
    """A burl from his own chest. Put an ear to it. Not that one."""
    oak = dict(paint="bark", fuse="burl", sub=1)
    m.add(ball(13.5, 11.5, 11.0, 20, 14), at=(23, 0, 0), share=1.4, **{k: v for k, v in oak.items() if k != "sides"})
    for x, y, z, r in ((16, 6, 3, 6.4), (29, -6, 2, 7.0), (28, 6, -4, 6.6), (17, -6, -3, 6.0), (34, 2, 3, 5.6)):
        m.add(ball(r, r, r * 0.9, 14, 10), at=(x, y, z), share=0.7, **oak)
    rod(m, [(16, 0, 0), (8, 0.5, 0), (0, 0, 0), (-7, -0.6, 0.4), (-12, 1, 1.5)], [6.5, 3.3, 2.3, 2.6, 3.0], count=18, sides=12, **oak)
    # A mouth that has coughed for three hundred years, and two eyes that are tired of it
    m.press((27, 0, 12.5), (4.2, 5.2, 4.6), 5.0, (0, 0, -1), "burl")
    lips = [(27 + 4.9 * math.cos(a), 5.8 * math.sin(a), 9.6 + 0.8 * math.cos(2 * a)) for a in (math.tau * i / 16 for i in range(16))]
    rim(m, lips, 1.5, None, "bark", closed=True, count=30, share=0.7)
    m.add(ball(3.8, 4.7, 2.0, 14, 9), "lit", (27, 0, 7.2), sub=1, share=0.7, colors="SAPS", glow=0.75)
    for y in (5.2, -5.2):
        m.press((15.5, y, 10.0), (2.4, 2.9, 3.0), 2.6, (0, 0, -1), "burl")
        m.add(ball(1.7, 2.0, 1.0, 12, 8), "lit", (15.5, y, 7.7), sub=1, share=0.4, colors="SAPS", glow=0.9)
        put(m, [(13.0, y * 1.7, 7.2), (12.8, y, 9.8), (14.4, y * 0.35, 9.4)], [0.9, 1.5, 0.8], "bark", None, count=8, sides=8, sub=1, share=0.35)
    for y, long in ((-3, 12), (0.5, 16), (3.4, 10)):
        put(m, [(30, y, 9.4), (33, y * 1.1, 11.4), (33 + long * 0.7, y, 10), (33 + long, y, 8.8)], [1.5, 1.3, 1.0, 1.7], "lit", None, count=10, sides=9, sub=1, share=0.4, colors="SAPS", glow=0.7)
    # It spreads
    for x, y, z, way, size in ((12, 9, 5, (-0.5, 1, 0.4), 1.2), (20, 12, 1, (-0.2, 1, 0.1), 1.5), (31, 11.5, 0, (0.3, 1, 0), 1.0), (14, -9, 3, (-0.6, -1, 0.3), 1.35), (25, -12, 4, (0, -1, 0.3), 1.1), (9, 0, 5, (-0.9, 0.1, 1), 0.95)):
        w = unit(way)
        p = np.array((x, y, z), float) - w * 2
        put(m, [tuple(p), tuple(p + w * 3.4 * size), tuple(p + w * 6.4 * size + (-0.8, 0, 0))], [1.3 * size, 0.95 * size, 0.9 * size], "silk", None, count=7, sides=9, sub=1, share=0.3)
        place = frame_at(tuple(p + w * 6.2 * size + (-0.8, 0, 0)), tuple(np.cross(w, (0.3, 0.2, 1.0))), tuple(w), size)
        cap = lathe([(0, 2.9), (1.6, 2.6), (3.3, 1.4), (4.1, -0.3), (3.6, -0.9), (1.2, 0.0), (0, 0)][::-1], 16)
        m.add(moved(place, cap), "lit", sub=1, share=0.5, colors="SAPS", glow=0.42)
    for a in (0.3, 2.4, 4.4):
        rod(m, [(-10, 2.6 * math.cos(a), 2.6 * math.sin(a)), (-4, 3.0 * math.cos(a + 1), 3.0 * math.sin(a + 1)), (4, 3.0 * math.cos(a + 2.2), 3.0 * math.sin(a + 2.2)), (10, 5.0 * math.cos(a + 3), 5.0 * math.sin(a + 3))], [0.5, 0.9, 1.0, 1.4], count=14, share=0.35, paint="bark", sides=8, sub=1)
    for points in ([(-11, 1, 1.5), (-17, 4, 3), (-20, 9, 2)], [(-11, 1, 1.5), (-18, -2, 2), (-22, -3, 5)]):
        rod(m, points, [2.0, 1.3, 0.2], count=8, share=0.35, paint="bark", sides=8, sub=1)


def eggs(m):
    """One egg, beaten. She never said with what."""
    # A dozen, in a net of her own making
    chance = random.Random(6)
    spots_ = ((16, 4.6, 3.6), (15.5, -5.0, 2.6), (16.5, 0.4, -5.4), (25, 7.6, -1.0), (24, 1.2, 7.4), (25.5, -7.4, 2.0), (24.5, -2.8, -7.0), (25, 5, -7), (33, 3.6, 4.0), (33.5, -3.8, 3.8), (34, 0.6, -4.2), (40, 0.2, 0.6))
    for i, (x, y, z) in enumerate(spots_):
        if i == 4:
            continue
        r = chance.uniform(4.9, 5.9)
        m.add(ball(r * 1.16, r, r, 16, 11), "egg", (x, y, z), sub=1, share=0.7)
    # This one could not wait
    x, y, z = spots_[4]
    m.add(ball(5.0, 5.2, 4.2, 14, 9), "gore", (x, y, z - 0.6), sub=1, share=0.5)
    rim(m, [(x + 5.0 * math.cos(a) * (1 + 0.12 * (i % 2)), y + 5.0 * math.sin(a) * (1 + 0.12 * (i % 2)), z + 2.0 + 1.3 * (i % 2)) for i, a in enumerate(math.tau * i / 14 for i in range(14))], 0.8, None, "egg", closed=True, count=28, share=0.5)
    m.add(ball(2.9, 2.6, 2.3, 12, 9), "chitin", (x, y, z + 3.4), sub=1, share=0.45, colors="LEECHES")
    for s in (1, -1):
        for k in range(3):
            put(m, [(x + 1.4 * (k - 1), y + 1.5 * s, z + 3.6), (x + 3.4 * (k - 1), y + 6.0 * s, z + 7.0), (x + 5.4 * (k - 1), y + 9.4 * s, z + 2.0)], [0.75, 0.65, 0.1], "chitin", None, count=9, sides=7, sub=0, share=0.25, colors="LEECHES")
        m.add(ball(0.75, 0.75, 0.75, 8, 6), "eye", (x - 1.6, y + 1.0 * s, z + 5.2), sub=1, share=0.15, color=(0.95, 0.08, 0.04), glow=0.35)
    hull = lambda x: float(np.interp(x, (4, 9, 15, 24, 34, 42, 46), (2.6, 6.0, 11.0, 13.8, 10.4, 5.6, 0.6)))
    for k in range(7):
        for way in (1, -1):
            line = []
            for i in range(13):
                xx = 4 + 42 * i / 12
                a = math.tau * k / 7 + way * 1.5 * i / 12
                line.append((xx, hull(xx) * math.cos(a), hull(xx) * math.sin(a)))
            put(m, line, [0.55] * 3, "silk", None, count=26, sides=5, sub=0, share=0.3)
    put(m, [(9, 0, 0), (3, 0, 0), (-6, 0, 0), (-11, 0, 0)], [4.8, 2.7, 2.2, 2.6], "silk", None, count=14, sides=12, sub=1, share=0.6)
    for x_ in (-4.5, -1, 2.5, 5.5):
        rim(m, [(x_ + 0.6 * math.cos(a), 2.7 * math.cos(a), 2.7 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 0.6, None, "silk", closed=True, count=16, share=0.25)
    for i in range(8):
        a = math.tau * i / 8
        lock(m, [(-10, 1.6 * math.cos(a), 1.6 * math.sin(a)), (-15, 3.6 * math.cos(a), 3.6 * math.sin(a)), (-20 - i % 3, 2.8 * math.cos(a), 2.8 * math.sin(a))], 1.1, "locks", None, i, 0.5, 0.6, share=0.22, colors="TRESSES")
    for y_, long in ((2, 7), (-1.5, 10)):
        put(m, [(44, y_, 0), (44 + long * 0.6, y_, 0), (44 + long, y_, 0)], [1.1, 0.7, 1.2], "gore", None, count=7, sides=7, sub=1, share=0.25)


def tar(m):
    """Received warmly, from above."""
    iron = dict(colors="IRONS", rust=0.55)
    # A cauldron that hangs from his hand, and it boils
    blown(m, [(0, 19), (11.2, 19), (11.6, 14.4), (13.6, 13.4), (14.4, 14.6), (13.4, 17.4), (14.8, 24), (13.8, 32), (9.5, 37.5), (4, 39), (0, 39)], paint="metal", share=1.7, **iron)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        put(m, [(34, 11.0 * math.cos(a), 11.0 * math.sin(a)), (40, 11.4 * math.cos(a), 11.4 * math.sin(a)), (44, 9.8 * math.cos(a), 9.8 * math.sin(a))], [2.2, 1.7, 2.0], "metal", None, count=7, sides=9, sub=1, share=0.4, **iron)
    # A portcullis across its front: it is still his gate
    for y in (-7.5, -2.5, 2.5, 7.5):
        depth = lambda x, y=y: math.sqrt(max(0.0, float(np.interp(x, (17, 24, 32, 36), (13.4, 14.8, 13.8, 11))) ** 2 - y * y)) + 0.9
        put(m, [(x, y, depth(x)) for x in (17, 21, 25, 29, 32.5)] + [(36, y, depth(33) - 0.8)], [1.0, 1.0, 1.0, 1.0, 1.0, 0.1], "metal", None, count=14, sides=5, sub=0, share=0.3, colors="STEELS", rust=0.5)
    for x in (20, 27):
        put(m, [(x, y, math.sqrt(14.6 ** 2 - y * y) + 1.2) for y in (-10, -5, 0, 5, 10)], [0.95] * 3, "metal", None, count=14, sides=5, sub=0, share=0.3, colors="STEELS", rust=0.5)
    glow_ = lambda q: step(0.28, 0.6, fbm(q, 5.0, 2, 781) + 0.25)
    m.add(ball(3.4, 11.4, 11.4, 22, 10), "lit", (15.5, 0, 0), sub=1, share=0.9, colors="HOTS", glow=0.75, heat=lambda q: 0.35 + 0.65 * glow_(q))
    for y, z, r in ((4, 3, 3.4), (-5, 1, 2.8), (1, -6, 2.4), (-1, 6, 2.2), (6.5, -3, 1.9)):
        m.add(ball(r, r, r, 12, 8), "lit", (13.4, y, z), sub=1, share=0.35, colors="HOTS", glow=0.7, heat=lambda q: 0.45 + 0.5 * glow_(q))
    for a, long in ((0.2, 17), (1.25, 12), (2.3, 22), (3.5, 14), (4.5, 19), (5.6, 11)):
        c, s = math.cos(a), math.sin(a)
        put(m, [(13.0, 11.6 * c, 11.6 * s), (13.0, 15.0 * c, 15.0 * s), (13 + long * 0.5, 15.8 * c, 15.8 * s), (13 + long, 15.4 * c, 15.4 * s)], [2.0, 1.9, 1.4, 2.2], "gore", None, count=12, sides=9, sub=1, share=0.45, tint=(0.13, 0.11, 0.12))
    for a, long in ((0.75, 9), (2.9, 11), (5.0, 8)):
        c, s = math.cos(a), math.sin(a)
        put(m, [(13.2, 11.6 * c, 11.6 * s), (13.0, 14.8 * c, 14.8 * s), (13 + long, 15.8 * c, 15.8 * s)], [1.2, 1.2, 1.5], "lit", None, count=9, sides=8, sub=1, share=0.35, colors="HOTS", glow=0.85)
    # Its handle, on a good rope
    for s in (1, -1):
        put(m, [(18, 14.6 * s, 0), (11.5, 13.8 * s, 0), (8.0, 7 * s, 0), (7.4, 0, 0)], [1.3, 1.2, 1.2, 1.4], "metal", None, count=16, sides=8, sub=0, share=0.45, half="head", **RUSTY)
        knob(m, (18, 14.8 * s, 0), 2.5, share=0.35, **RUSTY)
    put(m, [(-10, 0, 0), (-2, 0, 0), (8, 0, 0)], [2.3, 2.3, 2.5], "rope", None, count=10, sides=10, sub=0, thick=2.3, share=0.7)
    for k in range(4):
        rim(m, [(-8.5 + 2.2 * k + (9 if k > 1 else 0) + 0.5 * math.cos(a), 2.9 * math.cos(a), 2.9 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.15, None, "rope", closed=True, count=16, thick=1.15, share=0.3)
    put(m, [(-10, 0, 0), (-15, -2, 2), (-19, 1, 3), (-22, 5, 2)], [2.0, 1.5, 1.3, 1.7], "rope", None, count=12, sides=8, sub=0, thick=1.5, share=0.35)


COMMON = dict(FlaskVinegar=vinegar, FlaskOil=oil, FlaskWell=well, FlaskWeather=weather, FlaskPerfume=perfume, FlaskMercury=mercury, FlaskNothing=nothing)
BOSSES = dict(FlaskVintage=vintage, FlaskSap=sap, FlaskEggs=eggs, FlaskTar=tar)
JOINTS = dict(FlaskVinegar="iron", FlaskOil="iron", FlaskWell="rope", FlaskWeather="brass", FlaskPerfume="brass", FlaskMercury="brass", FlaskNothing="bone", FlaskVintage="iron", FlaskSap="rope", FlaskEggs="bone", FlaskTar="rope")
AT = 6.4
