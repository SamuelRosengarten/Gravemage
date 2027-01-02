"""What the Ranger holds: one design for each bow of Items.json, and its arrow. armoury.py turns them into models.

The grip is at the origin. +X runs up the bow, the arrow flies to +Z, and the archer stands at -Z. The string of every bow runs between the
same two points, NOCK above and below, so that any upper limb of the forge fits any lower one. An arrow (`_Off`) lies along +X in the left hand.
On screen the Ranger is 110 pixels tall, less than one for a centimetre: a bow has to be known by its outline.
Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from anatomy import lock
from arms import BRASS, DARK, RUSTY, STEEL, band, knob, lines, nails, ribbon, ring_around
from brood import frame_at, moved, put
from figures import sheet
from heroes import wraps
from heroes_ranger import feather
from monstrous import prick
from oathbound import long_bone, rim
from rpg_mesh import ball, box, lathe
from sculpted import fbm, path_points, step
from staffs import chain, drop, flame, hold, rod, skull, unit

NOCK = (56.0, 0.0, -17.0)
# It goes with the upper half in the forge
STRING = dict(half="head")


def string(m, radius=0.55, paint="rope", **look):
    """From one end to the other, where the left hand will look for it."""
    x, y, z = NOCK
    put(m, [(x + 1.5, y, z), (0, y, z), (-x - 1.5, y, z)], [radius] * 3, paint, None, count=14, sides=6, sub=0, thick=radius, share=0.6, **{**STRING, **look})
    # Served in the middle, where the arrow sits
    put(m, [(5, y, z), (-5, y, z)], [radius * 1.7] * 2, "leather", None, count=3, sides=7, sub=0, share=0.25, colors="STRAPS", **STRING)


def horn_tip(m, side, radius=1.5, paint="horn", **look):
    """A hook of horn that holds the string."""
    x, y, z = NOCK
    put(m, [(side * (x - 7), y, z + 5.5), (side * x, y, z + 0.6), (side * (x + 4.5), y, z + 2.4)], [radius, radius * 1.1, radius * 0.5], paint, None, count=8, sides=8, sub=1, share=0.4, **look)


def both(m, points, radii, paint, **look):
    """One limb, and the other. Points are those of the upper one."""
    for side in (1, -1):
        put(m, [(side * x, y, z) for x, y, z in points], radii, paint, None, **{**dict(count=20, sides=10, sub=1, share=0.9), **look})


# The bows

def branch(m):
    """A branch, and the lace of a boot. The boot came with it."""
    bark = dict(paint="bark", fuse="limb", sides=9, sub=1)
    rod(m, [(-60, 1, -13), (-50, -2, -12), (-34, 2, -1), (-18, -1, 2.5), (0, 0, 0), (18, 1, 2.5), (34, -2, 1), (48, 1, -9), (60, 0, -18)], [1.1, 2.0, 2.9, 2.6, 2.3, 2.9, 3.4, 2.3, 1.1], count=34, share=1.2, **bark)
    for points, radii in (([(34, -2, 1), (46, -3, 9), (60, -2, 13), (73, -4, 10)], [2.7, 2.3, 1.8, 0.4]), ([(58, -2, 13), (66, 3, 20), (70, 4, 27)], [1.5, 1.1, 0.3]), ([(47, -3, 9), (52, -10, 14), (59, -15, 15)], [1.5, 1.1, 0.3]),
                          ([(-34, 2, -1), (-43, 4, 7), (-52, 3, 11), (-58, 6, 17)], [2.3, 1.9, 1.3, 0.3]), ([(20, 1, 2.5), (25, 7, 8), (33, 10, 11)], [1.8, 1.3, 0.3])):
        rod(m, points, radii, count=12, **bark)
    for x, y, z, a in ((73, -4, 10, 0.3), (70, 4, 27, 1.0), (68, 2, 22, -0.6), (59, -15, 15, 2.0), (33, 10, 11, 0.9), (64, -3, 13, 2.8), (-58, 6, 17, 3.6), (-52, 4, 12, 2.4)):
        # It does not know yet that it is dead
        feather(m, (x, y, z), (math.cos(a) * 0.7 + 0.3, 0.3 * math.sin(3 * a), math.sin(a)), (0.2, 1, 0.1), 12.5, 7.4, None, rows=7, columns=5, colors="LODENS", barred=0.0, tint=(1.15, 1.15, 0.9), share=0.5)
    hold(m, "BONES", 2.6, -8, 7)
    for x in (-8.5, 7.5):
        long_bone(m, (x, -4, 1.5), (x, 4, 1.5), 1.1, None)
    string(m, 0.6)
    # Its lace ends in a bow, and below hangs what it belonged to
    for s in (1, -1):
        put(m, [(-50, 0, -13), (-47, 5 * s, -14), (-51, 8 * s, -15), (-53, 4 * s, -14), (-50, 0, -13)], [0.65] * 3, "rope", None, count=14, sides=6, sub=0, thick=0.65, share=0.35)
    put(m, [(-50, 0, -13), (-56, 1, -4), (-61, 1, 0)], [0.55] * 3, "rope", None, count=8, sides=6, sub=0, thick=0.55, share=0.3)
    boot = dict(paint="leather", bone=None, fuse="boot", sub=1, sides=11, colors="LEATHERS")
    put(m, [(-60, 1, 0), (-68, 1, 0), (-75, 1, 0.5)], [4.2, 4.4, 4.6], count=7, **boot)
    put(m, [(-75, 1, -2), (-76.5, 1, 4), (-77.5, 1, 11), (-77.5, 1, 14)], [4.2, 4.3, 3.6, 2.4], count=9, **boot)
    m.add(ball(1.0, 3.6, 3.6, 12, 7), "gore", (-59.6, 1, 0), sub=1, share=0.4)
    put(m, [(-60, 1, 0), (-54.5, 1.6, 0.6)], [1.7, 1.3], "bone", None, count=4, sides=8, sub=1, share=0.4)
    m.add(box(1.6, 8.2, 20, 0.2), "leather", (-80.8, 1, 4.6), sub=0, bevel=0.5, share=0.4, colors="SOOTS")
    m.stains.append(((-62, 1, 0), 11, 0.9))


def fiddle(m):
    """All of a fiddle is in it, and so are the fingers of everybody who ever told him to stop."""
    varnish = dict(colors="CRIMSONS", tint=(0.95, 0.66, 0.44))
    # The body lies in the plane of the string: narrow waist, two lobes, holes in both sides
    outline = [(11, 6.6), (13, 10.6), (18, 12.6), (23, 10.6), (26.5, 7.0), (30, 7.2), (34, 11.6), (40, 14.6), (46, 13.4), (50, 8.0), (51, 0)]
    hole = lines([(25, -4.4), (26.6, -5.8), (31, -3.6), (35.4, -5.4), (36.8, -4.0)], [(25, 8.4), (26.6, 9.8), (31, 7.6), (35.4, 9.4), (36.8, 8.0)], width=1.0, axes=(0, 2))
    edge = [(x, 0, -3.0 + w) for x, w in outline] + [(x, 0, -1.0 - w * 0.92) for x, w in reversed(outline[:-1])]
    n, rings = len(edge), []
    for k, y in ((0.94, -4.6), (1.0, -3.4), (1.0, 3.4), (0.94, 4.6)):
        rings.append([(31 + (x - 31) * k, y, -2 + (z + 2) * k) for x, _, z in edge])
    faces = [tuple(range(n)), tuple(reversed(range(3 * n, 4 * n)))] + [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(3) for i in range(n)]
    m.add(([p for r in rings for p in r], faces), "wood", sub=1, share=2.0, path=[(8, 0, 0), (52, 0, 0)], marks=[(hole, "SOOTS", -0.5)], carve=[(hole, -0.8)], **varnish)
    for y in (-4.4, 4.4):
        rim(m, [(31 + (x - 31) * 0.97, y, -2 + (z + 2) * 0.97) for x, _, z in edge], 0.7, None, "wood", closed=True, count=46, share=0.6, colors="SOOTS")
    put(m, [(50, 0, -4), (55, 0, -11), (58, 0, -17.5), (64, 0, -17)], [2.4, 1.9, 1.7, 0.7], "wood", None, count=10, sides=9, sub=1, colors="SOOTS", tint=(1.5, 1.2, 1.1))
    # The neck is the handle, and on the other side the scroll reaches for the string
    put(m, [(12, 0, 0), (0, 0, 0), (-16, 0, 0)], [2.5, 2.2, 2.4], "wood", None, count=10, sides=10, sub=1, **varnish)
    put(m, [(-15, 0, 0), (-28, 0, 1.0), (-42, 0, -4), (-54, 0, -15), (-60, 0, -21), (-67, 0, -20), (-69, 0, -13), (-64, 0, -9.5), (-60.5, 0, -13), (-63, 0, -16)], [2.4, 2.8, 2.6, 2.3, 2.2, 2.2, 2.0, 1.8, 1.5, 1.2], "wood", None, count=40, sides=10, sub=1, share=1.3, **varnish)
    for i, x in enumerate((-22, -27, -32, -37)):
        s = 1 if i % 2 else -1
        put(m, [(x, 0, 0), (x, 6.5 * s, 0.5)], [0.9, 0.8], "wood", None, count=4, sides=7, sub=0, share=0.3, colors="SOOTS")
        m.add(ball(2.4, 0.9, 1.8, 10, 6), "wood", (x, 7.6 * s, 0.6), sub=1, share=0.3, colors="SOOTS", tint=(1.5, 1.2, 1.1))
    for x in (-10.5, 8.5):
        band(m, x, 2.9, 0.9, colors="STEELS", rust=0.05)
    hold(m, "SHROUDS", 2.3, -9, 7, 0.55)
    string(m, 0.5, "silk")
    for z in (-13.4, -15.2):
        # Broken ones
        put(m, [(50, 0, z + 1), (34, 1.0, z - 1.5), (24, 2.4, z - 4.5), (20, 5, z - 2)], [0.35] * 3, "silk", None, count=12, sides=5, sub=0, share=0.25, **STRING)
    for i, (x, z) in enumerate(((16, 9.4), (40, 12.0), (46, 11.0))):
        put(m, [(x, 0, z - 1.5), (x + 0.8, 0.5, z + 2.5), (x + 0.2, 1.4, z + 5.4)], [1.25, 1.15, 0.9], "skin", None, count=7, sides=8, sub=1, share=0.4, colors="LIVID")
    m.stains.append(((42, 0, 10), 9, 0.9))


def fishing(m):
    """Bamboo, a reel, and the one that got away, or most of it."""
    cane = dict(colors="OCHRES", tint=(0.80, 0.72, 0.60))
    knots = (16, 28, 39, 49, 59, 68)
    rings_ = lambda q: np.maximum.reduce([step(0.9, 0.2, np.abs(np.abs(q[:, 0]) - k)) for k in knots])
    put(m, [(6, 0, 0), (24, 0, 2.5), (42, 0, -3), (57, 0, -15), (70, 0, -31), (77, 0, -45)], [2.3, 2.1, 1.8, 1.5, 1.1, 0.7], "wood", None, count=36, sides=9, sub=1, share=1.1, carve=[(rings_, 0.6)], marks=[(rings_, "SOOTS", -0.1)], **cane)
    put(m, [(-6, 0, 0), (-24, 0, 2.5), (-42, 0, -3), (-58, 0, -18)], [2.3, 2.4, 2.1, 1.6], "wood", None, count=26, sides=9, sub=1, share=1.0, carve=[(rings_, 0.6)], marks=[(rings_, "SOOTS", -0.1)], **cane)
    put(m, [(-11, 0, 0), (-5, 0, 0), (8, 0, 0)], [2.8, 2.5, 2.7], "leather", None, count=8, sides=12, sub=1, colors="PELTS", tint=(1.5, 1.3, 1.1))
    hold(m, "HEMPS", 2.7, -10, 7, 0.7)
    # The reel
    place = frame_at((-19, 0, 9.0), (0, 1, 0), (0, 0, 1), 1.0)
    wheel = [(0, -2.8), (7.6, -2.8), (7.9, -2.2), (7.6, -1.6), (4.6, -1.5), (4.6, 1.5), (7.6, 1.6), (7.9, 2.2), (7.6, 2.8), (0, 2.8)]
    m.add(moved(place, ([(z, x, y) for x, y, z in lathe(wheel, 24)[0]], lathe(wheel, 24)[1])), "metal", sub=0, bevel=0.3, share=1.3, **BRASS)
    for k in range(9):
        r = 4.7 + 0.12 * (k % 3)
        rim(m, [place((-1.2 + 0.3 * k, r * math.cos(a), r * math.sin(a))) for a in (math.tau * i / 14 for i in range(14))], 0.35, None, "silk", closed=True, count=18, share=0.2)
    put(m, [place((3, 0, 0)), place((4.6, 0, 0)), place((4.8, 4.5, 2.5))], [0.9, 0.9, 0.8], "metal", None, count=6, sides=7, sub=0, share=0.4, **DARK)
    put(m, [place((4.8, 4.5, 2.5)), place((8.4, 4.6, 2.6))], [1.2, 1.5], "wood", None, count=3, sides=8, sub=1, share=0.3)
    put(m, [(-14, 0, 2.5), (-19, 0, 2.6), (-24, 0, 3.0)], [1.4, 2.0, 1.4], "metal", None, count=5, sides=8, sub=0, share=0.4, **BRASS)
    for x, z in ((24, 2.5), (42, -3), (57, -15), (70, -31)):
        band(m, x, 2.2, 0.5, "robe", colors="CRIMSONS") if x < 45 else None
        rim(m, [(x - 0.5, 1.9 * math.cos(a), z - 3.2 + 1.9 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 0.45, None, closed=True, count=14, share=0.3, **BRASS)
    string(m, 0.45, "silk")
    # From its end hangs somebody's supper, and it has been hanging
    put(m, [(77, 0, -45), (68, 0, -47), (58, 0.5, -47)], [0.35] * 3, "silk", None, count=8, sides=5, sub=0, share=0.25)
    put(m, [(58, 0.5, -47), (53, 0.5, -47.5), (50.5, 0.5, -44.5), (53.5, 0.5, -42.5)], [0.7, 0.8, 0.7, 0.1], "metal", None, count=12, sides=7, sub=0, share=0.4, colors="STEELS", rust=0.5)
    fish = dict(paint="bone", bone=None, colors="IVORIES")
    m.add(ball(5.0, 2.3, 3.4, 14, 10), "skin", (50, 0.5, -48), (0, 12, 0), sub=1, share=0.8, colors="LEECHES")
    m.add(ball(0.9, 2.5, 0.9, 9, 7), "eye", (51.0, 0.5, -46.9), sub=1, share=0.3, color=(0.95, 0.95, 0.7), glow=0.1)
    put(m, [(46, 0.5, -48.5), (36, 0.5, -49), (25, 0.5, -47)], [0.9, 0.75, 0.5], count=10, sides=7, sub=0, **fish)
    for i in range(6):
        x, long = 43 - 3.0 * i, 5.4 - 0.55 * i
        put(m, [(x - 1.5, 0.5, -48.8 + long), (x, 0.5, -48.7), (x - 1.5, 0.5, -48.8 - long)], [0.3, 0.6, 0.3], count=7, sides=6, sub=0, share=0.35, **fish)
    for s in (1, -1):
        put(m, [(26, 0.5, -47), (21, 0.5, -47 + 3.5 * s), (16.5, 0.5, -47 + 7 * s)], [0.9, 1.4, 0.3], "leather", None, count=6, sides=7, flat=0.4, sub=1, share=0.3, colors="SOOTS")


def heron(m):
    """Neck, legs and temper of a heron."""
    plume = dict(paint="quill", colors="STONES", barred=0.25, bars=1.0)
    neck = [(8, 0, 0), (17, 0, 5), (26, 0, 11), (36, 0, 10), (43, 0, 1), (47, 0, -9), (54, 0, -17), (62, 0, -18), (68, 0, -12)]
    put(m, neck, [3.2, 4.2, 3.6, 2.7, 2.4, 2.3, 2.3, 2.5, 2.8], "fur", None, count=44, sides=12, sub=1, share=1.4, colors="LINEN", tint=(1.15, 1.18, 1.25))
    m.add(ball(3.6, 3.2, 5.0, 14, 10), "fur", (69.5, 0, -9.5), (0, -14, 0), sub=1, share=0.7, colors="LINEN", tint=(1.25, 1.25, 1.3))
    put(m, [(70, 0, -6), (69.5, 0, 4), (67.5, 0, 17)], [2.1, 1.5, 0.15], "horn", None, count=12, sides=9, sub=1, share=0.7, colors="OCHRES")
    put(m, [(68.2, 0, -5), (67.0, 0, 5), (66.2, 0, 14)], [1.2, 0.9, 0.1], "horn", None, count=9, sides=7, sub=1, share=0.4, colors="OCHRES", tint=(0.7, 0.66, 0.6))
    for s in (1, -1):
        m.add(ball(1.2, 0.8, 1.2, 10, 7), "eye", (70.8, 2.7 * s, -6.8), sub=1, share=0.4, color=(1.0, 0.78, 0.1), glow=0.25)
        put(m, [(72.5, 1.2 * s, -7), (74.5, 1.6 * s, -14), (72.0, 1.4 * s, -24), (66, 1.2 * s, -31)], [1.1, 1.4, 1.0, 0.1], "feather", None, count=12, sides=6, flat=0.45, sub=1, share=0.5)
    # A ruff of feathers where the rest of it was
    for i in range(16):
        a, row = math.tau * i / 8 + 0.4 * (i // 8), i // 8
        feather(m, (19 - 5 * row, 2.6 * math.cos(a), 5.0 - 2 * row + 2.6 * math.sin(a)), (-1.0, 0.42 * math.cos(a), 0.42 * math.sin(a) - 0.1), (0.3, math.cos(a), math.sin(a)), 15 - 3 * row, 4.4, None, rows=6, columns=3, share=0.35, half="head", **plume)
    put(m, [(12, 0, 1.5), (0, 0, 0), (-12, 0, 0)], [2.6, 2.3, 2.6], "bone", None, count=9, sides=10, sub=1, share=0.6)
    for x in (-10, -5.5, 5, 8.5):
        band(m, x, 2.9, 0.8, **{**RUSTY, "rust": 0.8})
    hold(m, "SOOTS", 2.3, -5, 5, 0.6)
    # Its leg bends the wrong way, which is the right one here
    shank = dict(colors="SOOTS", tint=(1.7, 1.55, 1.2))
    put(m, [(-10, 0, 0), (-22, 0, 7), (-34, 0, 11.5)], [3.4, 2.4, 1.8], "chitin", None, count=14, sides=10, sub=1, share=0.7, **shank)
    m.add(ball(2.8, 2.5, 2.8, 12, 8), "chitin", (-35, 0, 11.8), sub=1, share=0.4, **shank)
    put(m, [(-35, 0, 11.8), (-46, 0, -3), (-56, 0, -17)], [1.9, 1.6, 1.9], "chitin", None, count=12, sides=9, sub=1, share=0.6, **shank)
    for way, long in (((-0.4, 0.55, 1.0), 13), ((-0.55, 0.0, 1.1), 15), ((-0.4, -0.55, 1.0), 13), ((-0.6, 0.0, -0.7), 9)):
        p, w = np.array((-56.5, 0, -17.0)), unit(way)
        put(m, [tuple(p), tuple(p + w * long * 0.5 + (1.4, 0, 0)), tuple(p + w * long)], [1.5, 1.25, 0.9], "chitin", None, count=8, sides=8, sub=1, share=0.35, **shank)
        put(m, [tuple(p + w * long * 0.95), tuple(p + w * (long + 4) + (-1.8, 0, 0))], [0.9, 0.05], "horn", None, count=4, sides=6, sub=0, share=0.2, colors="SOOTS")
    string(m, 0.5, "silk")
    m.stains.append(((67, 0, 14), 8, 0.9))


def rain(m):
    """An umbrella that gave up, and the weather that it was for."""
    iron = dict(colors="IRONS", rust=0.5)
    put(m, [(62, 0, -19), (54, 0, -14), (38, 0, -2), (18, 0, 1), (0, 0, 0), (-18, 0, 1), (-38, 0, -2), (-50, 0, -12)], [0.9, 1.5, 1.9, 2.1, 2.1, 2.2, 2.2, 2.2], "metal", None, count=40, sides=10, sub=1, share=1.1, **iron)
    # The crook of its handle
    put(m, [(-49, 0, -11), (-57, 0, -18), (-66, 0, -18), (-71, 0, -9), (-66, 0, -1), (-60, 0, -2)], [2.6, 2.8, 2.8, 2.7, 2.6, 2.9], "wood", None, count=26, sides=11, sub=1, share=0.9, tint=(0.9, 0.6, 0.5))
    # Ribs that spread to the front like the wing of a bat, and the cloth between them
    root, ends = np.array((60.0, 0, -16.0)), []
    for k in range(5):
        a = math.radians(8 + 31 * k)
        long = (34, 41, 45, 43, 33)[k]
        end = root + long * np.array((0.42 - math.sin(a) * 0.95, 0, 0.10 + 0.0 * k)) + long * np.array((0, 0, 1.0)) * math.sin(math.radians(28 + 27 * k)) * 0.95
        ends.append(end)
    lines_ = []
    for k, end in enumerate(ends):
        mid = (root + end) / 2 + (5.0, 0, 4.0)
        line = path_points([tuple(root), tuple(mid), tuple(end)], 9)
        lines_.append(line)
        put(m, line, [0.95, 0.8, 0.6], "metal", None, count=14, sides=6, sub=0, share=0.5, half="head", **iron)
        m.add(ball(1.3, 1.3, 1.3, 8, 6), "metal", tuple(end), sub=0, share=0.25, half="head", **BRASS)
    for k in range(4):
        a, b = lines_[k], lines_[k + 1]
        sag = lambda i, t: -2.6 * math.sin(math.pi * t) * (i / 8) ** 2
        grid = []
        for i in range(9):
            row = []
            for j in range(7):
                t = j / 6
                p = np.array(a[i]) * (1 - t) + np.array(b[i]) * t
                inward = unit(root - p) if i else np.zeros(3)
                hole = 4.5 * math.sin(math.pi * t) * (i / 8) ** 3 * (1.5 if k in (1, 3) else 0.9)
                row.append(tuple(p + inward * (hole + (2.0 if i == 8 and j % 2 else 0)) + (0, sag(i, t) * (1 if k % 2 else -1), 0)))
            grid.append(row)
        m.add(sheet(grid, 0.6), "robe", sub=1, share=0.9, half="head", colors="COBALTS", tint=(0.55, 0.55, 0.66), path=[tuple(root), tuple(ends[k])])
    # It has frozen to it
    for (x, _, z), long in zip([tuple(e) for e in ends] + [(38, 0, -3), (28, 0, 0), (-30, 0, 0), (-38, 0, -3), (-44, 0, -7)], (11, 14, 9, 13, 8, 10, 7, 9, 13, 8)):
        put(m, [(x + 1, 0, z), (x - long * 0.5, 0.3, z), (x - long, 0, z)], [1.8, 1.1, 0.08], "ice", None, count=7, sides=7, sub=1, share=0.4, half="head" if x > 0 else "grip", glow=0.14)
    put(m, [(-8, 0, 0), (0, 0, 0), (8, 0, 0)], [2.9, 2.6, 2.9], "wax", None, count=10, sides=12, sub=1, share=0.6)
    for x, y, z, r in ((6, 2, 1.5, 1.2), (3, -2, 1.8, 1.0), (-6, 1.5, -2, 1.3), (-3, -2.4, 0.5, 1.0)):
        m.add(ball(r * 1.8, r, r, 9, 7), "wax", (x, y, z), sub=1, share=0.25)
    string(m, 0.6, "ice", glow=0.1)


def pyre(m):
    """Kindling for somebody important, bundled, waxed, and lit at both ends so that nobody has to come near."""
    chance = random.Random(4)
    coal = dict(colors="SOOTS", tint=(1.5, 1.25, 1.1))
    ember = lambda q: step(0.30, 0.62, fbm(q * np.array([0.5, 1, 1], np.float32), 3.0, 2, 771) + 0.018 * (np.abs(q[:, 0]) - 26))
    for s in (1, -1):
        for i in range(5):
            a = math.tau * i / 5 + 0.3 * s
            y, z, more = 1.9 * math.cos(a), 1.9 * math.sin(a), chance.uniform(-4, 5)
            put(m, [(s * 7, y * 0.6, z * 0.6), (s * 24, y, z + 2), (s * 41, y * 1.1, z - 4), (s * (57 + more), y * 1.9, z * 1.7 - 17.5)], [1.5, 1.7, 1.6, 1.2], "wood", None, count=18, sides=7, sub=1, share=0.55, marks=[(ember, "HOTS", -0.06, dict(glow=0.45))], **coal)
        for x, r in ((15, 3.9), (31, 4.1), (47, 4.3)):
            z = float(np.interp(x, (7, 24, 41, 57), (0, 2, -4, -17.5)))
            rim(m, [(s * (x + 0.5 * math.cos(a)), r * math.cos(a), z + r * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 1.0, None, "metal", closed=True, count=22, share=0.5, colors="IRONS", rust=0.7)
        # An iron basket, and what burns in it
        x0, z0 = s * 57.0, -16.0
        for i in range(6):
            a = math.tau * i / 6
            put(m, [(x0 - s * 3, 2.4 * math.cos(a), z0 + 2.4 * math.sin(a)), (x0 + s * 4, 6.2 * math.cos(a), z0 + 6.2 * math.sin(a)), (x0 + s * 12, 7.4 * math.cos(a), z0 + 7.4 * math.sin(a)), (x0 + s * 15.5, 9.2 * math.cos(a), z0 + 9.2 * math.sin(a))], [0.8, 0.9, 0.8, 0.2], "metal", None, count=10, sides=6, sub=0, share=0.35, colors="IRONS", rust=0.7)
        rim(m, [(x0 + s * 8, 7.0 * math.cos(a), z0 + 7.0 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 0.8, None, "metal", closed=True, count=24, share=0.4, colors="IRONS", rust=0.7)
        m.add(ball(4.4, 5.0, 5.0, 12, 9), "lit", (x0 + s * 4, 0, z0), sub=1, share=0.6, colors="HOTS", glow=0.5, light=lambda q: -0.15)
        for i, (y, z, long) in enumerate(((0, 0, 21), (3.0, 1.5, 14), (-2.6, 2.4, 15), (0.5, -3.2, 12))):
            # Fire goes up, whichever end it is at
            base = x0 + s * 5
            flame(m, (base - (2 if s < 0 else 0), y * 1.3, z0 + z * 1.3), long, glow=0.55)
    hold(m, "STRAPS", 2.7, -8, 7)
    for x, y, z, long in ((13, 3.4, 1, 8), (9, -3.2, 0.5, 11), (-9, 2.8, 1.5, 9), (29, 3.4, 3, 9), (-28, -3.5, 2, 12)):
        put(m, [(x + 2, y, z), (x - long * 0.5, y * 1.08, z), (x - long, y * 1.02, z)], [1.6, 1.1, 1.5], "wax", None, count=7, sides=8, sub=1, share=0.35)
    string(m, 0.6, colors="SOOTS")


def perch(m):
    """A bough that never had leaves. They were always here first."""
    dead = dict(paint="wood", colors="PLUMES", tint=(1.9, 1.6, 1.45), sides=9, sub=1, fuse="bough")
    rod(m, [(-62, 0, -17), (-50, 0, -13), (-34, 1, -2), (-16, 0, 2), (0, 0, 0), (18, 0, 2), (36, -1, -2), (50, 0, -12), (64, 0, -19)], [0.9, 2.0, 2.7, 2.6, 2.2, 2.8, 2.8, 2.1, 0.8], count=36, share=1.2, **dead)
    perches = (((34, 0, -1), (37, 1, 10), (36, 0, 23)), ((50, 0, -12), (55, -1, -2), (54, 0, 12)), ((-26, 0, 1), (-23, 1, 11), (-24, 0, 21)))
    for line in perches:
        rod(m, line, [1.9, 1.6, 0.8], count=10, **dead)
    for points in ([(37, 1, 14), (43, 3, 18), (47, 3, 24)], [(-36, 1, -3), (-43, 2, 5), (-45, 3, 11)], [(20, 0, 2), (24, -6, 5), (30, -9, 6)]):
        rod(m, points, [1.3, 0.9, 0.2], count=8, **dead)
    up = lambda at, way, size: frame_at(at, way, (1, 0, 0), size)
    def crow(at, way, size, open_=False):
        place = up(at, way, size)
        line = lambda points, radii, paint="feather", **more: put(m, [place(p) for p in points], [r * size for r in radii], paint, None, **{**dict(count=8, sides=8, sub=1, share=0.5), **more})
        line([(-5, 0, 3.6), (0, 0, 5.4), (4.4, 0, 8.6), (5.8, 0, 12.0)], [2.6, 4.4, 3.5, 2.3], share=0.8)
        m.add(moved(place, ([(x + 6.8, y, z + 13.2) for x, y, z in ball(2.9, 2.4, 2.5, 10, 7)[0]], ball(2.9, 2.4, 2.5, 10, 7)[1])), "feather", sub=1, share=0.5)
        line([(8.8, 0, 13.3), (11.6, 0, 12.9), (14.6, 0, 11.0)], [1.3, 1.0, 0.1], "horn", count=5, sides=6, colors="SOOTS", share=0.35)
        for s in (1, -1):
            if open_:
                for k in range(6):
                    feather(m, place((2 - 1.0 * k, 2.6 * s, 9 - 0.4 * k)), tuple(place.axes @ np.array((-0.35 * k + 0.3, s * (1.0 - 0.08 * k), 0.75 - 0.22 * k))), tuple(place.axes @ np.array((0.9, 0.1 * s, 0.2))), (17 - 1.2 * k) * size, 4.6 * size, None, paint="feather", rows=6, columns=3, share=0.35)
            else:
                line([(4, 2.6 * s, 8.6), (-2, 4.4 * s, 6.6), (-8, 3.2 * s, 2.6), (-13, 1.4 * s, -1.0)], [1.0, 2.6, 2.0, 0.3], flat=0.4)
            m.add(ball(0.6 * size, 0.6 * size, 0.6 * size, 7, 5), "eye", place((8.3, 2.1 * s, 13.9)), sub=0, share=0.3, color=(1.0, 0.20, 0.06), glow=0.35)
            line([(1, 1.6 * s, 2), (1.4, 1.8 * s, -1.5)], [0.6, 0.6], "horn", count=3, sides=5, sub=0, colors="SOOTS", share=0.2)
        line([(-4, 0, 3), (-11, 0, -0.5), (-18, 0, -4.5)], [2.0, 2.3, 1.4], flat=0.35)
    crow((38.5, 0.5, 15), (0.25, 0.5, 0.9), 0.95)
    crow((56.5, 0, 5), (0.1, -0.5, 0.95), 1.05, True)
    crow((-21.5, 0.5, 14), (0.2, -0.35, 1.0), 0.85)
    # One of them has not finished
    skull(m, (-40, 0, 8.5), (0.15, 0.25, 1), (1, 0, -0.1), 3.9, "skull")
    put(m, [(-33, 0, 2.5), (-34, 0.5, 7), (-36.5, 0, 9)], [0.55] * 3, "rope", None, count=7, sides=6, sub=0, thick=0.55, share=0.3)
    for x, y, z in ((36.4, 0, 12), (54.5, 0, 1), (-23.4, 0, 9)):
        drop(m, (x, y, z), 6, 0.9, "wax")
    hold(m, "PELTS", 2.5, -8, 7)
    for i in range(7):
        lock(m, [(-8 + 0.5 * i, 2.6 * math.cos(i), 2.6 * math.sin(i)), (-13, 4.2 * math.cos(i), 4.2 * math.sin(i)), (-20 - i % 3, 3.6 * math.cos(i), 3.6 * math.sin(i))], 1.1, "locks", None, i, 0.5, 0.6, share=0.25, colors="TRESSES", half="grip")
    string(m, 0.55)


def widowmaker(m):
    """Two halves of the sword that he swore on, her veil, and both their rings."""
    steel = {**STEEL, "rust": 0.18}
    for s in (1, -1):
        # The blades are drawn back like wings
        line = path_points([(s * 9, 0, 1), (s * 20, 0, 10), (s * 33, 0, 12), (s * 46, 0, 2), (s * 56, 0, -15), (s * 66, 0, -31) if s > 0 else (s * 62, 0, -26)], 22)
        grid = []
        for i, p in enumerate(line):
            t = i / 21
            a, b = np.array(line[max(0, i - 1)]), np.array(line[min(21, i + 1)])
            way = unit(b - a)
            out = np.cross(way, (0, 1, 0)) * s
            half = float(np.interp(t, (0, 0.12, 0.5, 0.85, 1), (3.0, 4.6, 4.9, 3.6, 0.15)))
            nick = 1.3 * (i in (7, 13)) + 0.8 * (i == 16)
            grid.append([tuple(np.array(p) + out * u * (half - nick * (u > 0.9)) + np.array((0, v, 0)) * min(1, half / 2)) for u, v in ((-1, 0), (-0.55, 0.85), (-0.12, 1.15), (0, 0.72), (0.12, 1.15), (0.55, 0.85), (1, 0), (0.55, -0.85), (0.12, -1.15), (0, -0.72), (-0.12, -1.15), (-0.55, -0.85))])
        n = 12
        verts = [p for ring in grid for p in ring]
        faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(21) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(21 * n, 22 * n))]
        oath = lambda q, s=s: step(0.55, 0.3, np.abs(np.sin(q[:, 0] * 1.25))) * step(0.8, 0.5, np.abs(q[:, 1]) * 0 + np.abs(((np.abs(q[:, 0]) - 14) % 7) - 3.5) / 3.5) * (np.abs(q[:, 1]) > 0.62) * (np.abs(q[:, 0]) > 14) * (np.abs(q[:, 0]) < 42)
        m.add((verts, faces), "metal", sub=0, bevel=0.12, share=2.0, marks=[(oath, "BLOODLIGHT", 0.1, dict(glow=0.75))], wet=(lambda q: step(46, 62, q[:, 0])) if s > 0 else (lambda q: step(50, 62, -q[:, 0])), **steel)
        # Quillons for thorns
        put(m, [(s * 9, 0, -1), (s * 11, 0, -8), (s * 17, 0, -13), (s * 24, 0, -12)], [2.1, 1.6, 1.1, 0.1], "metal", None, count=12, sides=8, sub=1, share=0.6, colors="BRASSES", rust=0.25)
        m.add(ball(3.2, 3.6, 3.6, 14, 9), "metal", (s * 10.5, 0, 0.5), sub=1, share=0.6, colors="BRASSES", rust=0.25)
        for v in (1, -1):
            m.add(ball(1.3, 0.8, 1.3, 9, 6), "lit", (s * 10.5, 3.4 * v, 0.5), sub=1, share=0.3, colors="BLOODLIGHT", glow=0.8)
    put(m, [(-9, 0, 0), (0, 0, 0), (9, 0, 0)], [2.3, 2.0, 2.3], "leather", None, count=7, sides=10, sub=1, share=0.5, colors="SOOTS")
    for i in range(6):
        a = 2.3 * i
        prick(m, (-7 + 2.7 * i, 2.3 * math.cos(a), 2.3 * math.sin(a)), (0.3, math.cos(a), math.sin(a)), 3.0, 0.7, None, share=0.25) if abs(-7 + 2.7 * i) > 4 else None
    hold(m, "CRIMSONS", 2.3, -7, 6, 0.6)
    # The veil
    for k, (x0, z0, long) in enumerate(((36, 11, 46), (28, 11, 36), (43, 6, 34))):
        ribbon(m, [(x0, 0, z0 + 1), (x0 - long * 0.25, 2.0 + k, z0 + 8 + 2 * k), (x0 - long * 0.6, 3.0 - 2 * k, z0 + 13 + k), (x0 - long, 1.0 - 3 * k, z0 + 9 + 4 * k)], [7, 11, 12, 8], "robe", 0.5, colors="SOOTS", tint=(0.9, 0.85, 1.0), half="head")
    string(m, 0.55, "metal", colors="STEELS", rust=0.1)
    for x, r in ((13, 2.6), (9.5, 2.1)):
        rim(m, [(x + 0.35 * math.cos(a), r * math.cos(a), -17 + r * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.7, None, "metal", closed=True, count=20, share=0.35, colors="GILDED", rust=0.0, **STRING)


def old_wood(m):
    """It is not dead, and it is not his."""
    oak = dict(paint="bark", fuse="oak", sides=10, sub=1)
    rod(m, [(-64, 2, -21), (-54, -1, -15), (-40, 2, 1), (-24, -1, 6), (-10, 0, 0.5), (0, 0, 0), (10, 0, 0.5), (24, 1, 7), (40, -2, 3), (52, 1, -11), (64, 0, -22)], [1.0, 2.6, 4.2, 4.4, 2.8, 2.3, 3.0, 5.2, 4.6, 2.9, 1.0], count=44, share=1.5, **oak)
    # A second one has grown around the first
    for s, turn in ((1, 0.0), (-1, 2.0)):
        line = []
        for i in range(14):
            t = i / 13
            x = 10 + 42 * t
            z = float(np.interp(x, (10, 24, 40, 52), (0.5, 7, 2, -11)))
            a, r = turn + 6.6 * t, 4.6 - 1.4 * t
            line.append((s * x, r * math.cos(a), z + r * math.sin(a)))
        rod(m, line, [1.5, 2.1, 1.6, 0.9], count=30, **oak)
    for points, radii in (([(24, 1, 8), (30, 4, 20), (40, 3, 29), (53, 6, 33)], [3.4, 2.6, 1.9, 0.3]), ([(38, 3, 28), (36, -4, 37), (41, -8, 45)], [1.8, 1.3, 0.3]), ([(33, 4, 23), (27, 10, 29), (27, 13, 37)], [1.6, 1.1, 0.3]), ([(42, -2, 3), (53, -4, 9), (66, -2, 10), (75, -5, 6)], [2.8, 2.2, 1.5, 0.3]), ([(58, -4, 10), (63, 3, 17), (66, 5, 25)], [1.6, 1.1, 0.3]),
                          ([(-30, 0, 5), (-38, -3, 17), (-50, -3, 22), (-58, 0, 30)], [3.0, 2.3, 1.5, 0.3]), ([(-44, -3, 20), (-43, 4, 27), (-48, 6, 34)], [1.5, 1.0, 0.3])):
        rod(m, points, radii, count=13, **oak)
    # Grandfather's face, asleep
    for y in (2.6, -2.6):
        m.press((28.5, y, 12.6), (2.4, 2.0, 2.6), 2.4, (0, 0, -1), "oak")
        m.add(ball(1.3, 1.2, 0.8, 10, 7), "lit", (28.5, y, 10.4), sub=1, share=0.35, colors="BLOODLIGHT", glow=0.8)
    m.press((21.5, 0, 12.2), (1.9, 2.9, 2.6), 2.6, (0, 0, -1), "oak")
    put(m, [(31.5, 4.4, 10.6), (32.0, 1.6, 12.0), (30.8, 0, 12.2), (32.0, -1.6, 12.0), (31.5, -4.4, 10.6)], [0.8, 1.3, 1.1, 1.3, 0.8], "bark", None, count=14, sides=8, sub=1, fuse="oak", share=0.5)
    put(m, [(30, 0, 12), (26, 0, 14.4), (24.6, 0, 12.6)], [1.0, 1.5, 0.9], "bark", None, count=7, sides=8, sub=1, fuse="oak", share=0.4)
    for i in range(9):
        y = (i - 4) * 1.0
        put(m, [(20.0 + 0.2 * abs(y), y, 11.0 - 0.18 * y * y), (14.5, y * 1.2, 11.4 - 0.2 * abs(y)), (8.5 - (i * 5) % 4, y * 1.1, 8.4)], [1.0, 0.9, 0.1], "fur", None, count=8, sides=6, sub=1, share=0.25, colors="MOSSES", half="head")
    chance = random.Random(9)
    for x, y, z in ((53, 6, 33), (41, -8, 45), (27, 13, 37), (75, -5, 6), (66, 5, 25), (47, 5, 31), (40, -6, 41), (64, 2, 19), (-58, 0, 30), (-48, 6, 34), (-51, -3, 23), (-64, 2, -21), (69, -3, 9), (35, -5, 36)):
        for k in range(2):
            a = chance.uniform(0, math.tau)
            feather(m, (x, y, z), (math.cos(a) + 0.25 * (1 if x > 0 else -1), chance.uniform(-0.5, 0.5), math.sin(a) + 0.4), (0.2, 1, 0.2), chance.uniform(10, 14), 7.0, None, rows=6, columns=5, colors="CRIMSONS" if k else "EMBERS", barred=0.0, tint=(1.0, 0.84, 0.8), share=0.34)
    for x, y, z, long in ((36, 1, -2, 9), (-36, 0, -2, 11), (52, 0, -14, 8)):
        put(m, [(x, y, z), (x - long * 0.6, y, z - 0.5), (x - long, y, z - 0.5)], [1.5, 0.9, 1.5], "lit", None, count=7, sides=8, sub=1, share=0.35, colors="BLOODLIGHT", glow=0.45)
    hold(m, "MOSSES", 2.6, -7, 6, 0.9)
    for k in range(4):
        a = math.tau * k / 4
        rod(m, [(-12, 2.6 * math.cos(a), 2.6 * math.sin(a)), (-5, 3.2 * math.cos(a + 0.9), 3.2 * math.sin(a + 0.9)), (3, 3.0 * math.cos(a + 1.9), 3.0 * math.sin(a + 1.9)), (7, 3.0 * math.cos(a + 2.4), 3.0 * math.sin(a + 2.4))], [1.1, 0.8, 0.7, 0.3], count=12, share=0.35, paint="bark", sides=7, sub=1)
    string(m, 0.8, "rope", colors="MOSSES")


def silk_string(m):
    """Four of her legs, and everything she could still spin."""
    leg = dict(paint="chitin", colors="LEECHES", tint=(0.72, 0.56, 0.60), sides=10, sub=1)
    for s in (1, -1):
        for y, out, long in ((3.0, 0.0, 1.0), (-3.0, 5.0, 0.9)):
            a, b, c, d = (s * 8, y * 0.6, 0.5), (s * 25 * long, y, 13 + out), (s * 45 * long, y * 0.7, 8 + out), (s * (57 if y > 0 else 64), 0.0 if y > 0 else y, -17 if y > 0 else -4)
            rod(m, [a, tuple((np.array(a) + b) / 2 + (0, 0, 2)), b], [1.7, 2.6, 1.8], count=9, **leg)
            rod(m, [b, tuple((np.array(b) + c) / 2 + (0, 0, 1)), c], [1.6, 2.1, 1.4], count=9, **leg)
            rod(m, [c, tuple((np.array(c) + d) / 2), d, tuple(np.array(d) + (s * 6, 0, -4))], [1.4, 1.5, 1.1, 0.1], count=11, **leg)
            for p in (b, c):
                m.add(ball(2.5, 2.2, 2.5, 12, 8), "chitin", p, sub=1, share=0.35, colors="LEECHES", tint=(1.1, 0.5, 0.5))
            for i in range(7):
                t = i / 6
                p = np.array(b) * (1 - t) + np.array(c) * t
                put(m, [tuple(p), tuple(p + (s * 1.5, 0.6 * y, 4.6))], [0.5, 0.05], "horn", None, count=3, sides=5, sub=0, share=0.15, colors="SOOTS")
    # The cocoon is the handle. Something in it has not stopped moving
    for s in (1, -1):
        m.add(ball(6.5, 4.0, 4.4, 14, 10), "silk", (s * 11.5, 0, 1.5), sub=1, share=0.7)
    put(m, [(-10, 0, 0), (0, 0, 0), (10, 0, 0)], [3.0, 2.4, 3.0], "silk", None, count=9, sides=12, sub=1, share=0.6)
    for k in range(6):
        x = (-16, -11, -7, 7, 11, 16)[k]
        rim(m, [(x + 1.2 * math.cos(a + k), 4.3 * math.cos(a), 1.2 + 4.6 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.55, None, "silk", closed=True, count=20, share=0.3)
    for y, z in ((1.2, 5.4), (-1.3, 5.0)):
        m.add(ball(1.0, 1.0, 0.8, 9, 7), "eye", (12.5, y, z), sub=1, share=0.25, color=(0.9, 0.06, 0.05), glow=0.35)
    for y in (-1.6, 0, 1.6):
        put(m, [(9.5, y, 5.0), (7.2, y * 1.3, 8.2), (5.0, y * 1.2, 7.0)], [0.7, 0.6, 0.35], "skin", None, count=6, sides=7, sub=1, share=0.2, colors="LIVID", half="head")
    # A web between the legs and the string
    for s in (1, -1):
        hub, spokes = np.array((s * 30.0, 0, -5.0)), []
        for end in ((s * 9, 0, -3), (s * 16, 0, 8), (s * 26, 0, 14), (s * 38, 0, 11), (s * 48, 0, 1), (s * 55, 0, -15), (s * 36, 0, -17), (s * 18, 0, -17)):
            spokes.append(np.array(end, float))
            put(m, [tuple(hub), tuple(end)], [0.42, 0.42], "silk", None, count=4, sides=5, sub=0, share=0.25, half="head" if s > 0 else "grip")
        for r in (0.24, 0.45, 0.66, 0.87):
            ring = [hub + (e - hub) * r for e in spokes]
            line = []
            for i in range(8):
                a, b = ring[i], ring[(i + 1) % 8]
                line += [tuple(a), tuple((a + b) / 2 + (hub - (a + b) / 2) * 0.16)]
            rim(m, line, 0.34, None, "silk", closed=True, count=40, share=0.35, half="head" if s > 0 else "grip")
        for at, r in (((s * 37.0, 0.3, -11.0), 2.6), ((s * 23.0, -0.3, 2.5), 2.1)):
            # Tenants
            m.add(ball(r * 1.9, r, r, 12, 8), "silk", at, (0, 30 * s, 0), sub=1, share=0.35, half="head" if s > 0 else "grip")
    string(m, 0.75, "silk")
    m.stains.append(((-57, 0, -18), 9, 0.9))


def crossbeam(m):
    """A beam, two braces, a good rope. There is still room on it."""
    count = lines(*[[(20 + i * 2.6, 1.0), (20 + i * 2.6, 5.4)] for i in range(4)], [(18.5, 1.0), (29.6, 5.4)], *[[(34 + i * 2.6, 1.0), (34 + i * 2.6, 5.4)] for i in range(3)], width=0.75, axes=(0, 2))
    timber = dict(sides=4, sub=0, tint=(0.95, 0.82, 0.74))
    for s in (1, -1):
        put(m, [(s * 8, 0, 3.4), (s * 34, 0, 3.4), (s * 62, 0, 3.4)], [3.6, 4.6, 4.6], "wood", None, count=12, share=1.2, carve=[(count, -0.9)], marks=[(count, "SOOTS", -0.3)], **timber)
        # Each end has an arm that the rope runs over
        put(m, [(s * 57, 0, 3), (s * 57, 0, -8), (s * 57, 0, -20)], [3.6, 3.4, 3.2], "wood", None, count=7, share=0.7, **timber)
        put(m, [(s * 38, 0, 1), (s * 47, 0, -6), (s * 56, 0, -13)], [2.5, 2.5, 2.5], "wood", None, count=7, share=0.5, **timber)
        m.add(box(11, 10.5, 11, 0.1), "metal", (s * 57.5, 0, 3.4), sub=0, bevel=0.5, share=0.5, **RUSTY)
        nails(m, [(s * x, y, z) for x in (54.5, 60.5) for z in (0.6, 6.4) for y in (-5.4, 5.4)] + [(s * 46, y, -5) for y in (-3, 3)], 1.25, colors="IRONS", rust=0.3)
        for x in (12.5, 15.5):
            rim(m, [(s * x, 4.7 * math.cos(a) * 1.0, 3.2 + 4.9 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 1.0, None, "metal", closed=True, count=24, share=0.4, colors="IRONS", rust=0.6)
    put(m, [(-10, 0, 1.0), (0, 0, 0), (10, 0, 1.0)], [2.9, 2.3, 2.9], "wood", None, count=8, sides=10, sub=1, share=0.6)
    hold(m, "HEMPS", 2.4, -7, 6, 0.9)
    string(m, 1.1)
    hemp = dict(sides=8, thick=1.5)
    for s in (1, -1):
        for k in range(3):
            rim(m, [(s * 57 + (k - 1) * 2.7, 4.6 * math.cos(a), -18 + 4.2 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.35, None, "rope", closed=True, count=20, thick=1.35, share=0.35)
    # The noose hangs at the front, where others can see it
    put(m, [(60, 0, 8), (62, 0, 14), (57, 0, 17.5), (48, 0, 18)], [1.5] * 3, "rope", None, count=12, sub=0, share=0.5, **hemp)
    for k in range(5):
        rim(m, [(48 - k * 2.3 + 0.5 * math.cos(a), 2.7 * math.cos(a), 18 + 2.7 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.25, None, "rope", closed=True, count=16, thick=1.25, share=0.3)
    put(m, [(25.5 + 12.5 * math.cos(a), 1.0 * math.sin(a), 18 + 8.6 * math.sin(a)) for a in (math.tau * i / 20 for i in range(21))], [1.6] * 3, "rope", None, count=36, sub=0, share=0.9, half="head", wet=lambda q: np.clip((18 - q[:, 0]) / 8, 0, 1), **hemp)
    # On the other arm what is left of the last one: his shoe size was 44
    chain(m, [(-57, 0, 9), (-60, 0, 15), (-64, 0, 17)], 2.2, 0.75, **RUSTY)
    put(m, [(-64, 0, 17), (-72, 0, 17), (-79, 0, 17.5)], [2.4, 2.1, 2.6], "bone", None, count=8, sides=9, sub=1, share=0.4)
    rim(m, [(-66, 3.0 * math.cos(a), 17 + 3.0 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.0, None, "metal", closed=True, count=18, share=0.35, **RUSTY)
    put(m, [(-79, 0, 15), (-81, 0, 21), (-82, 0, 28)], [2.6, 2.6, 1.6], "bone", None, count=8, sides=9, sub=1, share=0.4)


# Arrows. +X is where they fly

def shaft(m, back=-28, front=40, radius=0.8, paint="wood", vanes="LODENS", nock=True, **look):
    put(m, [(back, 0, 0), ((back + front) / 2, 0, 0), (front, 0, 0)], [radius] * 3, paint, None, count=8, sides=7, sub=0, share=0.7, **look)
    for k in range(3 if vanes else 0):
        a = math.tau * k / 3 + 0.5
        out = np.array((0, math.cos(a), math.sin(a)))
        feather(m, (back + 15, *(out[1:] * radius)), (-1.0, *(0.16 * out[1:])), tuple(np.cross((1.0, 0, 0), out)), 14, 5.2, None, rows=6, columns=3, share=0.4, colors=vanes, barred=0.5, bars=2.0, tint=(1.2, 1.2, 1.15))


def head_of(m, x, long, wide, paint="metal", flat=0.35, **look):
    put(m, [(x, 0, 0), (x + long * 0.25, 0, 0), (x + long, 0, 0)], [wide * 0.6, wide, 0.05], paint, None, count=7, sides=8, flat=flat, sub=0, share=0.6, **{**dict(colors="IRONS", rust=0.5), **look})


def arrow_branch(m):
    put(m, [(-28, 0, 0), (-10, 1, 0.5), (12, -1, -0.4), (38, 0, 0)], [0.9, 1.1, 0.9, 0.7], "bark", None, count=12, sides=7, sub=1, share=0.7)
    for x, a in ((-22, 0.4), (-20, 2.5), (-16, 4.4)):
        feather(m, (x, 0, 0), (-0.8, math.cos(a), math.sin(a)), (0.6, -math.sin(a), math.cos(a)), 9, 4.5, None, rows=6, columns=3, colors="LODENS", barred=0.0, share=0.35)
    head_of(m, 36, 11, 2.3, "grave")
    rim(m, ring_around(36.5, 1.5, 8), 0.6, None, "rope", closed=True, count=10, thick=0.6, share=0.3)


def arrow_fiddle(m):
    shaft(m, -28, 44, 0.75, vanes=None, colors="CRIMSONS", tint=(0.9, 0.6, 0.4))
    put(m, [(-26, 0, -3.2), (40, 0, -2.6)], [0.9, 0.7], "silk", None, count=5, sides=6, flat=2.0, sub=0, share=0.4)
    m.add(box(6, 2.4, 5, 0.2), "wood", (-25, 0, -1.6), sub=0, bevel=0.4, share=0.4, colors="SOOTS")
    head_of(m, 42, 9, 1.9, colors="STEELS", rust=0.1)


def arrow_fishing(m):
    shaft(m, vanes="CRIMSONS", colors="OCHRES")
    for a in (0, 2.1, 4.2):
        c, s = math.cos(a), math.sin(a)
        put(m, [(38, 0, 0), (46, 0.8 * c, 0.8 * s), (47, 5 * c, 5 * s), (41, 5.6 * c, 5.6 * s)], [0.9, 0.8, 0.8, 0.1], "metal", None, count=10, sides=6, sub=0, share=0.4, colors="STEELS", rust=0.3)
    m.add(ball(2.6, 2.2, 2.2, 10, 7), "wood", (30, 0, 0), sub=1, share=0.4, colors="CRIMSONS")


def arrow_heron(m):
    shaft(m, vanes="STONES", paint="bone", colors="IVORIES")
    for i in range(5):
        for s in (1, -1):
            put(m, [(32 - 4 * i, 0, 0), (28 - 4 * i, 0, s * (2.6 + 0.5 * i))], [0.6, 0.1], "bone", None, count=3, sides=5, sub=0, share=0.2, colors="IVORIES")
    head_of(m, 36, 12, 2.0, "horn", colors="OCHRES", flat=0.9)


def arrow_rain(m):
    shaft(m, vanes="COBALTS", paint="metal", colors="IRONS", rust=0.4)
    put(m, [(34, 0, 0), (41, 0.4, 0), (52, 0, 0)], [1.4, 2.3, 0.06], "ice", None, count=8, sides=7, sub=0, share=0.6, glow=0.14)


def arrow_pyre(m):
    shaft(m, vanes="EMBERS", colors="SOOTS", tint=(1.5, 1.3, 1.1))
    wraps(m, (32, 0, 0), (41, 0, 0), 1.9, 2.4, 3, None, 0.9, "robe", colors="SOOTS", share=0.4)
    put(m, [(33, 0, 0), (40, 0, 0), (47, 0.6, 0), (53, -0.3, 0)], [1.6, 3.0, 1.8, 0.05], "lit", None, count=9, sides=9, sub=1, share=0.6, colors="HOTS", glow=0.9)


def arrow_perch(m):
    shaft(m, vanes=None, colors="SOOTS", tint=(2, 1.8, 1.7))
    for k in range(4):
        a = math.tau * k / 4
        feather(m, (-13, math.cos(a), math.sin(a)), (-1, 0.22 * math.cos(a), 0.22 * math.sin(a)), (0.2, math.cos(a + 1.5), math.sin(a + 1.5)), 17, 5.0, None, paint="feather", rows=6, columns=3, share=0.4)
    head_of(m, 36, 12, 1.9, "horn", colors="SOOTS", flat=0.8)


def arrow_widowmaker(m):
    shaft(m, vanes="CRIMSONS", paint="metal", colors="STEELS", rust=0.1)
    m.add(box(13, 9, 0.7, 0.1), "paper", (8, 0, 1.0), sub=0, bevel=0.15, share=0.5, marks=[(lines([(3, 2), (12, 2)], [(3, 0), (13, 0)], [(3, -2), (9, -2)], width=0.45), "SOOTS", -0.3)])
    m.add(ball(1.6, 1.6, 0.7, 10, 6), "wax", (8, 0, 1.6), sub=1, share=0.3, marks=[(lambda q: q[:, 0] * 0 + 1, "CRIMSONS", 0.2, dict(rough=0.2))])
    head_of(m, 36, 14, 2.6, colors="STEELS", rust=0.05, wet=lambda q: step(38, 48, q[:, 0]))


def arrow_old_wood(m):
    put(m, [(-28, 0, 0), (-8, 1.2, 0.4), (14, -1.0, 0.6), (36, 0, 0), (48, 0, 0)], [0.8, 1.3, 1.1, 1.8, 0.05], "bark", None, count=16, sides=8, sub=1, share=0.9)
    for x, a in ((-24, 0.2), (-21, 2.4), (-18, 4.5), (20, 1.2)):
        feather(m, (x, 0, 0), (-0.8, math.cos(a), math.sin(a)), (0.6, -math.sin(a), math.cos(a)), 8, 4.5, None, rows=6, columns=3, colors="CRIMSONS", barred=0.0, share=0.3)
    m.add(ball(1.3, 1.5, 1.5, 9, 7), "lit", (34, 0, 0.8), sub=1, share=0.3, colors="BLOODLIGHT", glow=0.7)


def arrow_silk(m):
    put(m, [(-28, 0, 0), (-20, 0, 0), (0, 0, 0), (30, 0, 0), (50, 0, 0)], [0.5, 1.8, 1.1, 1.3, 0.05], "bone", None, count=14, sides=8, sub=1, share=0.7, colors="IVORIES")
    put(m, [(-12, 0, 0), (-4, 0, 0), (5, 0, 0)], [1.3, 2.9, 1.3], "silk", None, count=8, sides=10, sub=1, share=0.5)
    put(m, [(-20, 0, 1.6), (-30, 2, 5), (-38, -1, 4)], [0.4] * 3, "silk", None, count=7, sides=5, sub=0, share=0.2)


def arrow_crossbeam(m):
    shaft(m, -28, 38, 1.3, vanes="HEMPS")
    put(m, [(36, 0, 0), (40, 0, 0), (50, 0, 0)], [2.4, 2.6, 0.1], "metal", None, count=6, sides=4, sub=0, share=0.5, colors="IRONS", rust=0.7)
    for k in range(3):
        rim(m, [(28 + 1.9 * k, 1.9 * math.cos(a), 1.9 * math.sin(a)) for a in (math.tau * i / 9 for i in range(9))], 0.8, None, "rope", closed=True, count=12, thick=0.8, share=0.25)
    put(m, [(28, 0, 1.6), (20, 1, 5), (14, 0, 4)], [0.8] * 3, "rope", None, count=7, sides=6, sub=0, thick=0.8, share=0.25)


COMMON = dict(BowBranch=(branch, arrow_branch), BowFiddle=(fiddle, arrow_fiddle), BowFishing=(fishing, arrow_fishing), BowHeron=(heron, arrow_heron), BowRain=(rain, arrow_rain), BowPyre=(pyre, arrow_pyre), BowPerch=(perch, arrow_perch))
BOSSES = dict(BowWidowmaker=(widowmaker, arrow_widowmaker), BowOldWood=(old_wood, arrow_old_wood), BowSilk=(silk_string, arrow_silk), BowCrossbeam=(crossbeam, arrow_crossbeam))
# The joint of the forge, from the hand, and what covers it: the thing that its grip is called after
JOINTS = dict(BowBranch="bone", BowFiddle="brass", BowFishing="rope", BowHeron="iron", BowRain="iron", BowPyre="iron", BowPerch="rope", BowWidowmaker="brass", BowOldWood="rope", BowSilk="bone", BowCrossbeam="rope")
AT = 10.0
