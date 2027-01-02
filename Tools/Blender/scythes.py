"""What the Reaper holds: one design for each scythe of Items.json. armoury.py turns them into models, halves.py cuts them for the forge.

The right hand is at the origin, the left one 24 behind it, and +X runs up to the head. The blade goes to +Y, which leads when he mows
from right to left, and its edge looks back at him. He holds it upright at rest: then the blade is an arch over his head, and that is what
the camera sees of it. So blades are as wide as a hand is long, and no two of them have the same outline.
Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from acting import unit
from arms import BRASS, CUTS_HIGH, DARK, EDGED, RIDGED, RUSTY, SLAB, STEEL, band, disc, grow, knob, lines, nails, plate, ribbon, spots, warp
from brood import frame_at, moved, put
from heroes import wraps
from heroes_reaper import wheat
from oathbound import long_bone, rim
from rpg_mesh import _skin, ball, box, cone
from sculpted import fbm, nearest_on_path, path_points, ridge, spread, step
from staffs import IRON, chain, dead_hand, drop, hold, rod, skull

BACK = -46


# Shapes

def crescent(path, widths, thick, section=CUTS_HIGH, count=44, notches=()):
    """A blade along a curve. path is its back, the edge lies to the left of the way. notches are (share, width as share, depth)."""
    line, wide = path_points(path, count), spread(widths, count)
    halves, rings = spread(thick if isinstance(thick, (list, tuple)) else [thick, thick], count), []
    for i, p in enumerate(line):
        way = unit(np.array(line[min(count - 1, i + 1)]) - np.array(line[max(0, i - 1)]))
        side, t = np.array((-way[1], way[0], 0.0)), i / (count - 1)
        w = wide[i] - sum(depth * max(0.0, 1 - abs(t - at) / reach) for at, reach, depth in notches)
        if w < 0.12:
            rings.append([tuple(p)])
            continue
        spot = lambda u, z: tuple(np.array(p) + side * w * u + np.array((0, 0, z)))
        rings.append([spot(u, halves[i] * k) for u, k in section] + [spot(u, -halves[i] * k) for u, k in reversed(section)])
    return _skin(rings)


def on_edge(path, widths, start=0.0, reach=4.5, end=1.0):
    """Blood on the edge of a crescent, from a share of its length on."""
    line, count = np.array(path_points(path, 40), np.float32), len(widths)

    def wet(q):
        _, away, share = nearest_on_path(line, q * np.array((1, 1, 0), np.float32))
        wide = np.interp(share, np.linspace(0, 1, count), widths)
        return np.clip((np.linalg.norm(away, axis=1) - wide + reach) / reach, 0, 1) * step(start - 0.08, start + 0.10, share) * step(end + 0.02, end - 0.05, share)
    return wet


def from_back(path, low, high):
    """A line that runs along the back of a crescent, between two distances from it."""
    line = np.array(path_points(path, 40), np.float32)

    def where(q):
        _, away, share = nearest_on_path(line, q * np.array((1, 1, 0), np.float32))
        d = np.linalg.norm(away, axis=1)
        return step(low - 0.3, low + 0.2, d) * step(high + 0.3, high - 0.2, d) * step(0.03, 0.08, share) * step(0.94, 0.86, share)
    return where


def snath(m, end, bend=3.0, radius=2.5, paint="wood", back=BACK, pegs=True, count=30, **look):
    """The pole of a scythe: bent, because the tree was, with a peg for each hand."""
    rod(m, [(back, -1.5, 0), (-24, 0, 0), (0, 0, 0), (end * 0.34, -bend * 0.5, 0), (end * 0.70, -bend, 0), (end, 0, 0)], [radius * 0.92, radius, radius * 0.96, radius * 1.02, radius * 1.1, radius * 1.18], paint, count=count, **look)
    if pegs:
        rod(m, [(-35.5, 0, 0), (-36, -4, 2), (-36.5, -8, 2.6)], [1.7, 1.35, 1.7], paint, count=5, sides=8, **{**look, "share": 0.4})


def heel(m, x, size=1.0, **look):
    """The ring and the wedge that hold a blade on its pole."""
    for k in (0, 5.2 * size):
        band(m, x - k, 3.4 * size, 1.25 * size, **look)
    m.add(box(7.5 * size, 2.6 * size, 2.6 * size, 0.2), "metal", (x - 2.6 * size, 0, 3.3 * size), (0, -6, 0), sub=0, bevel=0.3, share=0.4, **look)


def grips(m, colors, radius=2.55, thick=0.85):
    """Strips where the hands are."""
    hold(m, colors, radius, -7, 8, thick)
    hold(m, colors, radius, -31, -17, thick)


# The common ones

def bread(m):
    """It fed a village, and there is still a loaf on it. Nobody has asked for it since."""
    snath(m, 110, 4.0)
    grips(m, "HEMPS")
    path, wide = [(109, -4, 0), (113, 8, 0), (112, 26, 0), (105, 43, 0), (92, 57, 0), (78, 64, 0)], [9, 13, 13, 11.5, 7.5, 0]
    m.add(crescent(path, wide, [1.7, 1.5, 1.2, 0.5], notches=((0.30, 0.03, 2.2), (0.62, 0.025, 1.8))), "metal", share=2.0, wet=on_edge(path, wide, 0.45, 5), carve=[(from_back(path, 2.2, 3.2), -0.5)], **{**STEEL, "rust": 0.5})
    heel(m, 108, **RUSTY)
    # The loaf, run through, with a cross on it, and one bite gone
    cross = lambda q: lines([(100, 14), (100, 36)], [(93, 21), (106, 21)], [(93, 29), (106, 29)], width=1.1)(q) * (q[:, 2] > 0)
    loaf = dict(fuse="loaf", sub=1, colors="OCHRES")
    m.add(ball(9.2, 14.5, 8.4, 18, 12), "leather", (99, 25, 0), share=1.4, tint=(2.3, 1.75, 1.25), carve=[(cross, -1.3)], marks=[(cross, "PAPERS", 0.0, dict(rough=0.9))], **loaf)
    m.press((90, 37, 2), (7, 7, 9), 6.5, (0.6, -0.8, 0), "loaf")
    # Some of that year's wheat, tied to the neck
    for i, (y, z, long) in enumerate(((-8, 2.5, 20), (-13, 1, 17), (-5, 4, 23), (-11, -3, 21))):
        wheat(m, [(88, -2.5, z * 0.6), (100, -5 + y * 0.2, z), (110 + long * 0.3, y, z), (109 + long, y * 1.5, z)], None, i, 1.15, 13, 3, colors="OCHRES", tint=(0.9, 0.8, 0.66))
    for x in (89, 91.4):
        rim(m, [(x, -2.6 + 4.6 * math.cos(a), 4.4 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.1, None, "rope", closed=True, count=18, thick=1.1, share=0.5)
    m.blood((84, 58, 0), 10, 0.9)


def grudge(m):
    """Shears as long as a man, because a scythe took too long. It has been open ever since."""
    snath(m, 84, 2.0, paint="wood", base="HUNTERS")
    grips(m, "MOSSES")
    low, wide = [(80, 2, 0), (96, 12, 0), (110, 28, 0), (115, 47, 0), (109, 66, 0)], [7, 12, 12, 9, 0]
    m.add(crescent(low, wide, [1.9, 1.7, 1.2, 0.4], notches=((0.45, 0.03, 2.0), (0.7, 0.03, 1.6))), "metal", share=1.8, wet=on_edge(low, wide, 0.4, 5), **{**STEEL, "rust": 0.35})
    high = [(80, -2, 0), (98, -10, 0), (116, -14, 0), (131, -10, 0), (140, -1, 0)]
    shape = crescent([(x, -y, z) for x, y, z in high], [6, 10, 10, 7, 0], [1.9, 1.6, 1.2, 0.4], notches=((0.55, 0.03, 2.0),))
    m.add(([(x, -y, z + 2.2) for x, y, z in shape[0]], shape[1]), "metal", share=1.6, **{**STEEL, "rust": 0.6})
    for z, r in ((3.8, 6.0), (-2.4, 5.4)):
        m.add(warp(disc([(0, 0), (r * 0.9, 0.2), (r, 1.0), (r * 0.8, 2.0), (0, 2.4)], 18), lambda x, y, c, z=z: (88 + c, y, z + x * (1 if z > 0 else -1))), "metal", share=0.7, **BRASS)
    knob(m, (88, 0, 6.6), (2.3, 2.3, 1.5), **DARK)
    # Every one of them still has its root
    chance = random.Random(3)
    for i in range(17):
        a, far = math.tau * i / 17, chance.uniform(13, 21)
        c, s = math.cos(a), math.sin(a)
        put(m, [(86, 2 * s, 1 + c), (88 + 0.5 * far * c, 0.6 * far * s, 4 + 2 * c), (90 + far * c - 3, far * s * 1.1, 1 + 2.5 * c)], [1.2, 1.5, 0.1], "robe", None, count=7, sides=6, flat=0.45, colors="HUNTERS", share=0.35)
    for x, y, z in ((98, -21, 5), (74, 11, 6)):
        # Two daisies, which he has not seen yet
        put(m, [(86, 0, 4), ((x + 86) / 2, y * 0.7, z + 1), (x, y, z)], [0.7, 0.6, 0.6], "robe", None, count=6, sides=5, sub=0, colors="HUNTERS", share=0.25)
        for k in range(7):
            a = math.tau * k / 7
            m.add(ball(1.9, 1.15, 0.5, 8, 5), "wax", (x + 2.3 * math.cos(a), y + 2.3 * math.sin(a), z + 0.6), (0, 0, math.degrees(a)), sub=0, share=0.2)
        knob(m, (x, y, z + 1.0), (1.5, 1.5, 1.0), "lit", colors="OCHRES", glow=0.1, share=0.3)
    band(m, 78, 3.0, 1.5, **RUSTY)


def december(m):
    """The harvest was still on the field. So was everybody who had waited for it."""
    snath(m, 108, 5.0, paint="bark", tint=(1.7, 1.75, 1.9), colors="BARKS")
    grips(m, "COBALTS")
    path, wide = [(106, -6, 0), (114, 6, 0), (117, 24, 0), (111, 44, 0), (97, 59, 0), (84, 65, 0)], [8, 14, 15, 13, 8, 0]
    m.add(crescent(path, wide, [2.6, 2.8, 2.0, 0.6], RIDGED, notches=((0.22, 0.03, 3.0), (0.5, 0.04, 3.5), (0.76, 0.03, 2.4))), "ice", share=2.0, glow=0.10)
    line = path_points(path, 24)
    chance = random.Random(12)
    for i in range(3, 20, 2):
        # Icicles hang from it on the side of the edge, and grow from its back like a comb
        p, way = np.array(line[i]), unit(np.array(line[i + 1]) - np.array(line[i - 1]))
        inward = np.array((-way[1], way[0], 0))
        root, long = p + inward * 9, chance.uniform(13, 24) * (1 if i % 4 == 3 else 0.62)
        put(m, [tuple(root), tuple(root + inward * long * 0.5 + np.array((-long * 0.15, 0, 0))), tuple(root + inward * long * 0.9 + np.array((-long * 0.35, 0, 0)))], [2.9, 1.8, 0.05], "ice", None, count=8, sides=7, glow=0.12, share=0.6)
        if i % 4 == 1:
            q = p - inward * (6 + chance.uniform(0, 5))
            put(m, [tuple(p + inward * 2), tuple(q)], [2.6, 0.1], "ice", None, count=5, sides=6, glow=0.12, share=0.4)
    for x in (102, 96, 90):
        knob(m, (x, -4.6, 0), (4.4, 4.2 - 0.03 * (102 - x), 4.0), "ice", glow=0.06, share=0.6)
    # Three ears that were ripe in time
    for i, (x, y) in enumerate(((124, -3), (122, -14), (112, -20))):
        wheat(m, [(88, -5, 2), (100, -7 + 0.2 * y, 3), (x * 0.5 + 54, y * 0.8, 3), (x, y, 2)], None, i + 9, 1.15, 13, 3, colors="PAPERS")
    for y, x in ((-6, 62), (-5, 40)):
        drop(m, (x, y, 0), 12, 1.7, "ice", glow=0.1)


def sitting(m):
    """A chair, a chain and a blade. He let them come to him."""
    # The leg of the chair is the pole, and a corner of its seat is still on it
    rod(m, [(BACK, 0, 0), (-38, 0, 0), (-32, 0, 0), (-10, 0, 0), (12, 0, 0), (30, 0, 0), (34, 0, 0), (38, 0, 0), (44, 0, 0), (50, 0, 0), (66, 0, 0), (74, 0, 0)], [2.2, 3.4, 2.3, 2.6, 2.3, 3.0, 4.6, 2.6, 4.4, 2.8, 3.2, 3.4], "wood", count=46, sides=12, share=1.2, tint=(1.2, 0.86, 0.72))
    grips(m, "CRIMSONS", 2.6)
    seat = plate([(66, -13, 8), (70, -17, 12), (82, -18, 15), (88, -12, 13), (91, -4, 4)], 2.3, SLAB, 1.5, notches=((86, 1, 3.5, 5), (76, -1, 2.0, 2.4)))
    m.add(seat, "wood", share=1.1, tint=(1.2, 0.86, 0.72), path=[(66, 0, 0), (90, 0, 0)])
    m.add(ball(9, 12, 3.0, 16, 9), "robe", (78, -2, 2.6), sub=1, share=0.8, colors="CRIMSONS", tint=(0.9, 0.8, 0.8))
    nails(m, [(78 + 9.4 * math.cos(a), -2 + 12 * math.sin(a), 3.0) for a in (math.tau * i / 12 for i in range(12))], 1.1)
    chain(m, [(86, 4, 0), (98, 10, 1), (106, 2, 2), (114, 6, 1), (118, 17, 0)], 3.6, 1.25, **RUSTY)
    # The blade at its end has an eye of its own
    path, wide = [(119, 15, 0), (124, 27, 0), (120, 46, 0), (107, 60, 0), (90, 66, 0), (76, 62, 0)], [7, 12, 13, 11, 7, 0]
    m.add(crescent(path, wide, [1.9, 1.7, 1.3, 0.4], notches=((0.55, 0.03, 2.4),)), "metal", share=1.8, wet=on_edge(path, wide, 0.35, 5.5), **{**STEEL, "rust": 0.6})
    rim(m, [(118 + 4.2 * math.cos(a), 16 + 4.2 * math.sin(a), 0) for a in (math.tau * i / 14 for i in range(14))], 1.6, None, closed=True, count=20, share=0.5, **RUSTY)
    knob(m, (BACK - 3, 0, 0), (3.8, 4.6, 4.6), **RUSTY)
    m.blood((92, 62, 0), 11, 0.9)


def threshing(m):
    """It was part of a machine, and the machine was in a hurry. What is between the spokes was the miller's."""
    snath(m, 92, 2.0, radius=2.8)
    grips(m, "EMBERS", 2.8)
    cx, cy, r = 104, 14, 25
    at = lambda a, far, z=0.0: (cx + far * math.cos(a), cy + far * math.sin(a), z)
    hoop = [at(math.tau * i / 40, r) for i in range(40)]
    rim(m, hoop, 2.6, None, closed=True, count=70, share=1.5, **{**IRON, "rust": 1.0})
    for i in range(9):
        # Nine knives on its rim, and one of them has gone its own way
        a = math.tau * i / 9 + 0.2
        if i == 5:
            continue
        path = [at(a, r + 0.5), at(a + 0.16, r + 8.5), at(a + 0.38, r + 13), at(a + 0.60, r + 13.5)]
        wide = [7.5, 7.0, 4.5, 0]
        m.add(crescent(path, wide, [1.6, 1.3, 0.4], count=14), "metal", share=0.8, wet=on_edge(path, wide, 0.1, 5) if i % 3 == 0 else (lambda q: q[:, 0] * 0), **{**STEEL, "rust": 0.5})
    for i in range(6):
        a = math.tau * i / 6 + 0.1
        rod(m, [at(a, 4), at(a, r)], [2.2, 1.7], "wood", count=8, sides=8, share=0.5)
    m.add(warp(disc([(0, -5), (6.0, -5), (7.4, -3.4), (7.4, 3.4), (6.0, 5), (0, 6)], 16), lambda x, y, z: (cx + z, cy + y, x)), "metal", share=0.9, **{**IRON, "rust": 0.8})
    knob(m, (cx, cy, 6.4), (3.2, 3.2, 2.2), **BRASS)
    rod(m, [(84, -2, 0), (94, 4, -3), (cx, cy, -4)], [3.0, 2.6, 2.6], "metal", count=8, sides=8, share=0.5, **IRON)
    rod(m, [(84, 0, 0), (96, 6, 4), (cx, cy, 5)], [2.6, 2.2, 2.2], "metal", count=8, sides=8, share=0.5, **IRON)
    band(m, 84, 3.4, 1.7, **RUSTY)
    band(m, 78, 3.2, 1.4, **RUSTY)
    # The miller, as far as he came
    look = dict(colors="DROWNED", tint=(1.15, 0.95, 0.9))
    put(m, [at(2.0, 29, 4), at(1.9, 20, 5), at(1.6, 12, 4), at(1.1, 9, 2)], [4.0, 4.6, 4.2, 3.4], "robe", None, count=12, sides=9, sub=1, colors="BANDAGES", share=0.8, wet=lambda q: np.clip((q[:, 1] - 34) / 6, 0, 1))
    dead_hand(m, at(0.72, 12, 3), (0.62, -0.72, 0.25), (0, 0, 1), 0.95, (0.7, 0.5, 0.3, 0.8), "skin", "millhand", **look)
    knob(m, at(2.03, 30.5, 4), (3.6, 3.6, 3.4), "raw", share=0.4)
    m.blood(at(1.9, 27, 2), 13, 1.0)
    m.blood(at(0.7, 30, 0), 9, 0.8)


# The uncommon ones

def moon(m):
    """It was thin already when he found it. He held on to the thick end and sawed."""
    rod(m, [(BACK, 0, 0), (-20, 0, 0), (0, 0, 0), (40, -2, 0), (72, -2, 0), (92, 0, 0)], [2.1, 2.5, 2.4, 2.6, 2.8, 2.6], "wood", count=34, sides=10, colors="TIMBER", tint=(0.62, 0.66, 0.95))
    grips(m, "VIOLETS", 2.5)
    cx, cy, far = 88, 30, 35
    at = lambda d, r=far: (cx + r * math.cos(math.radians(d)), cy + r * math.sin(math.radians(d)), 0)
    path = [at(d) for d in range(-128, 129, 32)]
    wide = [0, 9, 16, 20, 21.5, 20, 16, 9, 0]
    craters = spots(*[(*at(d, r)[:2], s, s) for d, r, s in ((-72, 29, 2.6), (-44, 30, 1.9), (-58, 24, 1.5), (40, 29, 3.0), (66, 27, 2.0), (84, 30, 1.5), (54, 21, 1.6), (14, 31.5, 1.8))], axes=(0, 1))
    # Asleep: a lid, a mouth, and the cheek of somebody who ate well
    lid = lines([at(17, 21)[:2], at(13, 24.4)[:2], at(7, 25.4)[:2]], [at(-21, 21.5)[:2], at(-25, 24)[:2], at(-31, 23.6)[:2]], width=0.95, axes=(0, 1))
    glowing = lambda q: 1.0 - 0.55 * craters(q) - 0.9 * lid(q)
    m.add(crescent(path, wide, [0.6, 3.0, 5.2, 5.8, 5.2, 3.0, 0.6], ((0, 0.25), (0.1, 0.7), (0.3, 0.98), (0.5, 1.0), (0.72, 0.85), (0.9, 0.5), (1, 0.12)), 56), "lit", fuse="moon", share=2.6, colors="PAPERS", glow=0.40, carve=[(craters, -0.9), (lid, -0.9)], heat=glowing, light=lambda q: 0.02)
    # A nose and lips on its inner side, so that the gap has a profile
    put(m, [at(2, 17), at(-3, 12.0), at(-8, 14.5)], [2.6, 2.4, 2.2], "lit", None, count=8, sides=9, sub=1, fuse="moon", colors="PAPERS", glow=0.40, light=lambda q: 0.02)
    for d in (-16, -21):
        put(m, [at(d, 18), at(d, 14.6)], [1.9, 1.5], "lit", None, count=4, sides=8, sub=1, fuse="moon", colors="PAPERS", glow=0.40, light=lambda q: 0.0)
    # It bleeds silver where he cut it, and hangs from four nails
    for d in (-126, 124):
        x, y, _ = at(d, far - 2)
        drop(m, (x + 2, y, 0), 13, 1.6, "metal", colors="STEELS", rust=0.0)
    for k, d in enumerate((-96, -84)):
        x, y, _ = at(d, far - 5)
        rim(m, [(x + 1.2 * (k - 0.5), y + 9.4 * math.cos(a), 7.0 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 1.35, None, "rope", closed=True, count=24, thick=1.3, share=0.6)
    for s in (1, -1):
        put(m, [(92, 2, s * 3), (88, 5, s * 7.5)], [1.3, 1.1], "metal", None, count=4, sides=7, sub=0, share=0.3, **RUSTY)
    # One star would not let go
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        put(m, [(66, 62, 0), (66 + 5.4 * math.cos(a), 62 + 5.4 * math.sin(a), 0)], [1.7, 0.1], "lit", None, count=4, sides=6, sub=0, colors="PAPERS", glow=0.5, share=0.25, light=lambda q: 0.1)
    put(m, [(70, 58.5, 0), (69, 60, 0), (67, 62, 0)], [0.5, 0.5, 0.5], "metal", None, count=5, sides=5, sub=0, share=0.3, **BRASS)
    band(m, 72, 3.2, 1.4, **BRASS)


def snuffer(m):
    """Churches have such a thing, a smaller one. This one has hair in it."""
    rod(m, [(BACK, 0, 0), (-20, 0, 0), (0, 0, 0), (40, 0, 0), (76, 0, 0), (100, -1, 0)], [2.0, 2.4, 2.3, 2.5, 2.6, 2.4], "metal", count=38, sides=10, **{**BRASS, "rust": 0.3})
    grips(m, "SOOTS", 2.4)
    for x in (18, 46, 74):
        knob(m, (x, 0, 0), (3.0, 4.2, 4.2), share=0.6, **BRASS)
    # The crook, and the bell that puts things out
    rod(m, [(98, -1, 0), (113, 2, 0), (123, 14, 0), (122, 31, 0), (112, 41, 0), (104, 43, 0)], [2.5, 2.5, 2.6, 2.4, 2.1, 1.9], "metal", count=34, sides=9, share=1.0, **BRASS)
    side = lambda shape: ([(x, y + 43, z) for x, y, z in shape[0]], shape[1])
    runes = lambda q: lines(*[[(76 + 3 * (k % 2), 43 - 14 + 4 * k), (80 - 3 * (k % 2), 45 - 14 + 4 * k)] for k in range(8)], width=0.7)(q)
    m.add(side(disc([(0, 106), (2.2, 105), (3.6, 100), (6.8, 91), (11.5, 79), (15.6, 69), (16.8, 66), (15.2, 65.6), (10, 78), (4, 92), (0, 96)], 30)), "metal", sub=1, share=2.0, carve=[(runes, -0.4)], **{**BRASS, "rust": 0.45}, wet=lambda q: np.clip((75 - q[:, 0]) / 8, 0, 1) * 0.8)
    for x, r in ((88, 9.0), (70, 16.0)):
        rim(m, [(x, 43 + r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 20 for i in range(20))], 1.0, None, closed=True, count=34, share=0.6, **BRASS)
    # Somebody was very tall and very thin, and his head was hot
    m.add(ball(8.5, 8.2, 8.2, 14, 10), "skin", (68, 43, 0), fuse="head", share=0.9, colors="DROWNED", tint=(1.2, 1.0, 0.9))
    m.add(ball(6.6, 5.6, 6.4, 12, 9), "skin", (60.5, 43, 2.4), fuse="head", share=0.6, colors="DROWNED", tint=(1.2, 1.0, 0.9))
    for s in (1, -1):
        m.press((65.5, 43 + 3.3 * s, 10), (2.6, 2.5, 4.5), 3.2, (0, 0, -1), "head")
        knob(m, (65.5, 43 + 3.3 * s, 6.6), (1.2, 1.3, 0.8), "lit", colors="HOTS", glow=0.7, share=0.3)
    m.press((58.6, 43, 10), (2.6, 2.9, 5), 3.4, (0, 0, -1), "head")
    for i in range(7):
        y = 43 - 9 + 3 * i
        put(m, [(66, y, 6 - abs(i - 3)), (58 - 2 * (i % 2), y * 1.03 - 1.3, 7.5 - abs(i - 3)), (49 - 3 * (i % 3), y, 5)], [1.1, 1.3, 0.1], "hair", None, count=7, sides=6, flat=0.5, sub=0, share=0.3)
    # The hook for the wick is a blade, and looks the other way
    path, wide = [(100, 2, 0), (112, -8, 0), (118, -22, 0), (113, -36, 0), (101, -43, 0)], [6, 9, 9.5, 7, 0]
    shape = crescent([(x, -y, z) for x, y, z in path], wide, [1.7, 1.5, 0.4], count=30)
    m.add(([(x, -y, z) for x, y, z in shape[0]], shape[1]), "metal", share=1.3, **{**DARK, "rust": 0.25}, wet=lambda q: np.clip((-q[:, 1] - 28) / 10, 0, 1))
    # Smoke that was wax a moment ago
    for y, long in ((-3, 15), (2, 22), (30, 12)):
        drop(m, (100 if y < 9 else 120, y, 2), long, 1.9, "wax", tint=(0.9, 0.82, 0.76))


# Of the bosses

def oaths(m):
    """A field of swords, cut at once. Each of them was a promise, and the red ones were kept."""
    rod(m, [(BACK, 0, 0), (-20, 0, 0), (0, 0, 0), (40, -1, 0), (80, -2, 0), (112, 0, 0)], [2.2, 2.6, 2.5, 2.7, 3.0, 3.0], "metal", count=34, sides=8, colors="SOOTS", rust=0.15, marks=[(lambda q: step(0.55, 0.9, np.sin(q[:, 0] * 0.22 + 2 * np.arctan2(q[:, 2], q[:, 1]))) * step(12, 30, q[:, 0]), "BLOODLIGHT", 0.0, dict(glow=0.30, rough=0.25))])
    grips(m, "CRIMSONS", 2.6)
    path, wide = [(108, -8, 0), (117, 6, 0), (118, 26, 0), (109, 46, 0), (92, 61, 0), (72, 68, 0)], [10, 17, 18, 15, 9, 0]
    vein = grow(from_back(path, 5.0, 6.4), lines([(110, 8), (101, 14)], [(112, 22), (100, 27)], [(106, 38), (95, 38)], [(95, 51), (86, 47)], width=0.9))
    m.add(crescent(path, wide, [2.8, 2.8, 2.0, 0.5], RIDGED, 54, ((0.33, 0.03, 2.6), (0.6, 0.03, 2.2))), "metal", share=2.4, colors="SOOTS", rust=0.1, carve=[(vein, -0.5)],
          marks=[(vein, "BLOODLIGHT", 0.18, dict(glow=0.45, rough=0.2)), (lambda q: 0.6 * on_edge(path, wide, 0.0, 2.6)(q), "STEELS", 0.08, dict(metal=0.9, rough=0.3))], wet=on_edge(path, wide, 0.55, 6))
    # The harvest: hilts inside, points outside, like ears on a stalk
    line = path_points(path, 21)
    for n, i in enumerate((1, 4, 7, 10, 13, 16)):
        p, way = np.array(line[i]), unit(np.array(line[i + 1]) - np.array(line[i - 1]))
        out = unit(np.array((way[1], -way[0], 0)) + 0.55 * way)
        long, broad = (21, 30, 25, 31, 23, 18)[n], (2.9, 3.4, 3.0, 3.4, 2.8, 2.5)[n]
        place = frame_at(tuple(p - out * 6.5), tuple(out), (0, 0, 1), 1.0)
        red = n % 2 == 1
        blade = plate([(0, -broad, broad), (long * 0.7, -broad * 0.86, broad * 0.86), (long, -0.1, 0.1)] if n != 2 else [(0, -broad, broad), (long * 0.72, -broad * 0.9, broad * 0.9), (long * 0.78, -broad * 0.3, broad * 0.9)], 1.1, RIDGED, 2.0)
        m.add(moved(place, blade), "metal", share=0.8, **(dict(colors="CRIMSONS", rust=0.0) if red else {**STEEL, "rust": 0.5}))
        put(m, [place((5.0, -broad * 1.7, 0)), place((5.0, broad * 1.7, 0))], [1.25, 1.25], "metal", None, count=5, sides=7, share=0.3, **BRASS)
    # Malgrave's face at the neck. It is he who swears
    for z in (1, -1):
        faces = spots((110.6, -5.6, 1.3, 1.5), (110.6, 1.6, 1.3, 1.5), (102.5, -2, 2.6, 1.9), axes=(0, 1))
        m.add(ball(9.0, 7.2, 3.4, 18, 11), "metal", (106, -2, z * 2.6), sub=1, share=0.9, carve=[(faces, -1.1)], marks=[(faces, "BLOODLIGHT", -0.05, dict(glow=0.4))], **BRASS)
    for k, (y, high) in enumerate(((-10, 9), (-5, 13), (1, 12))):
        put(m, [(113, y * 0.8, 0), (115 + high * 0.5, y * 1.1, 0), (113 + high, y * 1.25, 0)], [1.9, 1.3, 0.1], "metal", None, count=6, sides=6, share=0.3, **BRASS)
    for x in (92, 86):
        band(m, x, 3.4, 1.5, **BRASS)
    knob(m, (BACK - 2, 0, 0), (3.2, 4.0, 4.0), **BRASS)
    m.add(cone(2.6, 10, 8), "lit", (BACK - 4, 0, 0), (0, -90, 0), sub=1, colors="BLOODLIGHT", glow=0.5)


def pruning(m):
    """It was a branch of his, and it prunes the others. Look at the beak: it is smiling."""
    wood = dict(paint="bark", fuse="bough", sub=1, tint=(1.35, 1.28, 1.15))
    for i in range(3):
        a = math.tau * i / 3
        line = [(x, math.cos(a + x * 0.06) * r - 0.0004 * max(0, x) ** 2, math.sin(a + x * 0.06) * r) for x, r in ((BACK - 6, 5.0), (-38, 2.3), (-20, 1.4), (0, 1.1), (18, 1.5), (40, 2.2), (64, 2.8), (88, 3.6))]
        rod(m, line, [0.5, 2.0, 1.8, 1.7, 2.0, 2.5, 3.0, 3.8], sides=8, share=1.0, **wood)
    # The knot where the branch turns round, with a face in it
    m.add(ball(13, 11, 9.5, 18, 12), at=(98, 1, 0), share=1.2, **wood)
    rod(m, [(100, 4, 0), (114, 14, 0), (119, 29, 0), (114, 43, 0)], [9.5, 8.6, 7.2, 5.2], count=18, sides=11, share=1.1, **wood)
    for s in (1, -1):
        at = (102.5, 1 + 5 * s, 8.6)
        m.press(at, (4.4, 4.0, 5), 4.6, (0, 0, -1), "bough")
        knob(m, (102.5, 1 + 5 * s, 6.0), (3.0, 2.9, 1.9), "lit", colors="SAPS", glow=0.5, share=0.5, light=lambda q: -0.06)
    grin = [(93, -8, 7.6), (89.6, -3, 9.4), (89.2, 3, 9.4), (92.4, 9, 7.6)]
    m.gash(grin, 1.9, 2.2, only="bough")
    put(m, [(99, 1, 8.5), (95, 1, 11.5), (92.6, 1, 10.2)], [1.8, 2.5, 1.5], bone=None, count=7, sides=8, **wood)
    # The blade is his heartwood, sharpened on a headstone
    path, wide = [(118, 24, 0), (120, 38, 0), (113, 53, 0), (99, 63, 0), (82, 65, 0), (68, 60, 0)], [9, 13, 14, 12, 7.5, 0]
    rings = lambda q: step(0.5, 0.9, np.sin(1.35 * np.hypot(q[:, 0] - 92, (q[:, 1] - 34) * 1.15)))
    m.add(crescent(path, wide, [3.6, 2.8, 1.8, 0.4], count=46, notches=((0.4, 0.03, 2.4),)), "bone", share=1.8, tint=(0.80, 0.62, 0.42), carve=[(rings, -0.28)], wet=on_edge(path, wide, 0.45, 5.5), marks=[(from_back(path, 1.4, 3.4), "SAPS", 0.12, dict(glow=0.35, rough=0.3))])
    for i, (root, mid, tip) in enumerate((((96, -8, 0), (106, -20, 2), (122, -27, 1)), ((92, -7, 2), (92, -19, 6), (84, -30, 6)), ((110, 8, -3), (126, 9, -5), (138, 2, -4)), ((117, 22, 2), (131, 27, 3), (140, 37, 2)), ((106, -4, 3), (119, -10, 7), (131, -9, 9)))):
        # What he has not cut yet
        rod(m, [root, mid, tip], [3.0, 2.0, 0.3], count=10, sides=7, share=0.6, **wood)
        twig = tuple(0.5 * (p + q) for p, q in zip(mid, tip))
        rod(m, [mid, tuple(t + d for t, d in zip(twig, (4, 7 * (-1) ** i, 2))), tuple(t + d for t, d in zip(twig, (9, 12 * (-1) ** i, 1)))], [1.5, 1.0, 0.1], count=7, sides=6, share=0.3, **wood)
        for k in range(3):
            x, y, z = (p + (q - p) * (0.45 + 0.27 * k) for p, q in zip(mid, tip))
            m.add(ball(3.4, 1.9, 0.5, 8, 5), "robe", (x + 1, y + 2.4 * (-1) ** k, z + 0.8), (10, 12, 40 * (-1) ** k + 30 * i), sub=1, colors="EMBERS", share=0.25)
    for a, b in (((60, -3, 3), (40, -2, 3)), ((84, 3, 4.4), (70, 1, 4))):
        put(m, [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], [1.5, 1.1, 1.7], "lit", None, count=9, sides=7, colors="SAPS", glow=0.35, share=0.4, light=lambda q: -0.10)
    hold(m, "HUNTERS", 3.0, -7, 8, 0.9)
    hold(m, "HUNTERS", 3.0, -31, -17, 0.9)


def reaping_leg(m):
    """It folds as it did when it was hers, and it always folds towards something."""
    shell = dict(paint="chitin", bone=None, sub=1)
    rod(m, [(BACK, 0, 0), (-20, 0, 0), (0, 0, 0), (20, 0, 0), (30, 0, 0)], [2.4, 2.7, 2.6, 3.2, 4.6], "chitin", count=20, sides=10, fuse="femur")
    rod(m, [(28, 0, 0), (50, -3, 0), (76, -4, 0), (100, -1, 0), (112, 2, 0)], [4.4, 6.6, 7.4, 6.2, 5.2], "chitin", count=26, sides=12, share=1.3, fuse="femur")
    knob(m, (28, 0, 0), (5.6, 5.8, 5.4), "chitin")
    knee = (117, 5, 0)
    knob(m, knee, (8.6, 8.4, 7.6), "chitin", share=1.1)
    for z in (1, -1):
        knob(m, (117, 5, z * 6.8), (3.2, 3.2, 1.6), "lit", colors="BLOODLIGHT", glow=0.45, share=0.5)
    # The shin is the blade: flat, toothed on the inner side like that of a mantis
    path, wide = [(121, 8, 0), (121, 24, 0), (114, 41, 0), (100, 54, 0), (82, 61, 0), (66, 60, 0)], [9, 12, 12, 10, 6.5, 1.5]
    m.add(crescent(path, wide, [4.4, 3.8, 2.8, 1.2], ((0, 0.45), (0.15, 0.9), (0.4, 1.0), (0.65, 0.7), (0.85, 0.34), (1, 0.06)), 44), share=2.0, wet=on_edge(path, wide, 0.3, 5), **shell)
    line = path_points(path, 24)
    for i in range(3, 21, 2):
        p, way = np.array(line[i]), unit(np.array(line[i + 1]) - np.array(line[i - 1]))
        inward = np.array((-way[1], way[0], 0))
        w, long = float(np.interp(i / 23, np.linspace(0, 1, 6), wide)), 6.5 if i % 4 == 1 else 4.0
        put(m, [tuple(p + inward * (w - 2.5)), tuple(p + inward * (w + long * 0.6)), tuple(p + inward * (w + long) + way * 2.5)], [1.9, 1.3, 0.05], "bone", None, count=6, sides=7, share=0.4, tint=(0.42, 0.30, 0.30))
        if i % 4 == 3:
            # Bristles on its back
            put(m, [tuple(p), tuple(p - inward * 5 + way * 2), tuple(p - inward * 10 + way * 6)], [1.2, 0.7, 0.05], "bone", None, count=6, sides=6, share=0.3, tint=(0.8, 0.72, 0.6))
    # Two claws at the end, and they still open and close
    for s in (1, -1):
        put(m, [(67, 60, 0), (58, 58 + 4 * s, 0), (50, 53 + 9 * s, 0), (48, 46 + 7 * s, 0)], [3.0, 2.6, 1.7, 0.1], "bone", None, count=12, sides=8, share=0.6, tint=(0.34, 0.24, 0.24), wet=lambda q: np.clip((56 - q[:, 0]) / 6, 0, 1))
    for i, (x, y, side) in enumerate(((42, -8, -1), (54, -10.4, -1), (66, -11.4, -1), (78, -11.2, -1), (90, -8.6, -1), (48, 3, 1), (62, 3.4, 1), (80, 3.4, 1), (96, 5, 1))):
        put(m, [(x, y - side * 2, 0), (x + 4, y + side * 3, 0), (x + 10, y + side * 6.5, 0)], [1.3, 0.8, 0.05], "bone", None, count=6, sides=6, share=0.3, tint=(0.8, 0.72, 0.6))
    # Silk, and what she kept in it for the winter
    thread = dict(paint="cloth", bone=None, colors="BANDAGES", sides=5, sub=0, share=0.5)
    put(m, [(98, 6, 4), (92, 16, 2), (96, 26, 0), (106, 33, 3)], [1.0, 1.1, 0.9], count=18, **thread)
    put(m, [(94, 5, -3), (88, 18, 0), (90, 32, 2), (102, 42, -2)], [0.9, 1.0, 0.9], count=18, **thread)
    put(m, [(92, 17, 0), (82, 18, 0), (74, 18, 0)], [1.1, 1.0, 1.1], count=8, **thread)
    m.add(ball(7.5, 4.6, 4.4, 14, 9), "robe", (67, 18, 0), sub=1, share=0.7, colors="BANDAGES")
    knob(m, (61.5, 18, 2.6), (1.5, 1.5, 1.3), "skin", share=0.25)
    grips(m, "BANDAGES", 2.7)
    knob(m, (BACK - 2, 0, 0), (3.8, 4.0, 3.8), "chitin")
    m.add(cone(2.3, 9, 7), "bone", (BACK - 5, 0, 0), (0, -90, 0), sub=1, tint=(0.34, 0.24, 0.24))


def long_drop(m):
    """He measured them by eye. The marks on the post are for the doubters."""
    timber = dict(paint="wood", sub=0, bevel=0.5, tint=(1.15, 1.05, 0.95))
    rod(m, [(BACK, 0, 0), (-20, 0, 0), (0, 0, 0), (16, 0, 0), (24, 0, 0)], [2.5, 2.8, 2.7, 3.0, 3.4], "wood", count=18, sides=10)
    marks = lines(*[[(34 + 6 * i, -5), (34 + 6 * i, -1.5 if i % 2 else 1.5)] for i in range(13)], width=0.6)
    post = plate([(20, -3.4, 3.4), (26, -5, 5), (118, -5.2, 5.2), (124, -4.2, 4.2)], 4.4, SLAB, 2.0, notches=((66, 1, 2.4, 1.5), (97, -1, 3.0, 1.8)))
    m.add(post, "wood", share=1.6, tint=(1.15, 1.05, 0.95), path=[(20, 0, 0), (124, 0, 0)], carve=[(marks, -0.8)], marks=[(marks, "CRIMSONS", 0.05)])
    beam = warp(plate([(-12, -4.4, 4.4), (-8, -5, 5), (60, -4.8, 4.8), (66, -3.6, 3.0)], 4.2, SLAB, 2.0, notches=((40, -1, 2.6, 1.8),)), lambda x, y, z: (111 - y, x, z))
    m.add(beam, "wood", share=1.5, tint=(1.15, 1.05, 0.95), path=[(111, -12, 0), (111, 66, 0)])
    brace = frame_at((86, 3, 0), (20, 24, 0), (0, 0, 1), 1.0)
    m.add(moved(brace, plate([(0, -3, 3), (31, -3, 3)], 2.6, SLAB, 2.0)), share=0.8, path=[(86, 3, 0), (106, 27, 0)], **timber)
    for x, y in ((111, 0), (106, 4), (116, -4), (89, 2), (107, 25)):
        for z in (4.6, -4.6):
            knob(m, (x, y, z), (1.6, 1.6, 1.0), share=0.25, **RUSTY)
    # The blade of a trapdoor axe, bolted under the beam: whoever does not fall is cut
    path, wide = [(106, 30, 0), (107, 44, 0), (104, 60, 0), (96, 70, 0), (86, 72, 0)], [12, 17, 18, 13, 0]
    m.add(crescent(path, wide, [1.9, 1.7, 0.5], count=34, notches=((0.4, 0.04, 2.6), (0.68, 0.03, 2.0))), "metal", share=1.6, wet=on_edge(path, wide, 0.15, 7), colors="IRONS", rust=0.35, marks=[(lambda q: 0.7 * on_edge(path, wide, 0.0, 3)(q), "STEELS", 0.1, dict(metal=0.9, rough=0.3))])
    for y in (34, 47):
        m.add(box(13, 4.5, 11.0, 0.15), "metal", (107.5, y, 0), sub=0, bevel=0.5, share=0.5, **RUSTY)
    # The rope, and the one who was a head too long
    rope = dict(paint="rope", bone=None, sides=7, sub=0, thick=1.5)
    for y in (16.5, 19.5):
        rim(m, [(111 + 6.4 * math.cos(a), y, 5.6 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.5, None, "rope", closed=True, count=20, thick=1.5, share=0.4)
    put(m, [(106, 18, 2), (96, 18.4, 1), (84, 18, 0), (76, 18, 0)], [1.5, 1.4, 1.5], count=14, share=0.5, **rope)
    for k in range(3):
        rim(m, [(79 - 2.5 * k, 18 + 2.6 * math.cos(a), 2.6 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.3, None, "rope", closed=True, count=16, thick=1.3, share=0.3)
    rim(m, [(66.5 + 0.9 * math.cos(2 * a), 18 + 6.4 * math.cos(a), 6.2 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 1.5, None, "rope", closed=True, count=26, thick=1.5, share=0.5)
    for s in (1, -1):
        put(m, [(75, 18 + 1.4 * s, 0), (71, 18 + 4.4 * s, 0.4), (66.5, 18 + 6.2 * s, 0.6)], [1.5, 1.45, 1.4], count=7, share=0.3, **rope)
    skull(m, (61, 18, 0.5), (-0.15, 0.1, 1), (1, 0.12, 0.1), 7.2, "measured")
    put(m, [(57, 18, -2), (50, 18.6, -1), (44, 17.8, 0)], [2.6, 1.8, 0.4], "raw", None, count=8, sides=7, share=0.4)
    for x, r in ((26, 5.4), (30, 5.6)):
        band(m, x, r, 1.5, **RUSTY)
    grips(m, "SOOTS", 2.8)
    knob(m, (BACK - 3, 0, 0), (4.0, 4.4, 4.4), **DARK)
    m.blood((92, 62, 0), 13, 1.0)


SCYTHES = {f"SM_Weapon_Scythe{name}": (builder, 3000, True) for name, builder in dict(Bread=bread, Grass=grudge, Frost=december, Chain=sitting, Wheel=threshing, Moon=moon, Snuffer=snuffer, Oath=oaths, Root=pruning, Leg=reaping_leg, Beam=long_drop).items()}
# Where the joint for the forge is, from the right hand, and what covers it. All of them are straight there
AT = {"ScytheBread": (17.0, "rope"), "ScytheGrass": (17.0, "iron"), "ScytheFrost": (17.0, "bone"), "ScytheChain": (19.0, "brass"), "ScytheWheel": (17.0, "iron"), "ScytheMoon": (17.0, "brass"),
      "ScytheSnuffer": (14.0, "iron"), "ScytheOath": (16.0, "brass"), "ScytheRoot": (17.0, "bone"), "ScytheLeg": (16.0, "rope"), "ScytheBeam": (17.5, "iron")}
