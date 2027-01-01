"""What the Warrior, the Guardian and the Assassin hold: one design for each weapon of Items.json. armoury.py turns them into models.

RPGWeaponModel.cpp decides how they are held, and its table FDesign gives length, width and colours: the grip is at the origin, the
length runs along +X, the width across Y and the flat side looks up. A shield looks along +X, and its handle stands upright at the
origin. Unreal mirrors Y, so the side that the table calls +Y is -Y here. A cleaver cuts on that side; a swing leads with the other one.
Centimetres, for a body of 140. No bpy here.
"""

import math
import random

import numpy as np

from brood import frame_at, hand, moved, put
from figures import limb, sheet
from heroes import candle, little_skull, living_head, wraps
from oathbound import long_bone, rim
from rpg_mesh import _skin, ball, box, cone, cylinder, lathe
from sculpted import fbm, ridge, step

# Cross sections of plates: share of the width, and how thick it is there compared to the thickest place
EDGED = ((0, 0.05), (0.12, 0.5), (0.27, 0.92), (0.38, 1.0), (0.44, 0.66), (0.56, 0.66), (0.62, 1.0), (0.73, 0.92), (0.88, 0.5), (1, 0.05))
RIDGED = ((0, 0.05), (0.15, 0.42), (0.32, 0.74), (0.5, 1.0), (0.68, 0.74), (0.85, 0.42), (1, 0.05))
CUTS_HIGH = ((0, 0.9), (0.06, 1.0), (0.3, 0.96), (0.5, 0.86), (0.7, 0.66), (0.88, 0.32), (1, 0.04))
CUTS_LOW = tuple((1 - u, k) for u, k in reversed(CUTS_HIGH))
SLAB = ((0, 0.72), (0.04, 1.0), *((0.04 + 0.92 * i / 8, 1.0) for i in range(1, 8)), (0.96, 1.0), (1, 0.72))

STEEL, DARK = dict(colors="STEELS", rust=0.45), dict(colors="IRONS", rust=0.35)
BRASS, RUSTY = dict(colors="BRASSES", rust=0.1), dict(colors="IRONS", rust=1.5)


# Shapes

def plate(profile, half, section=EDGED, pace=1.6, notches=(), wave=None):
    """A flat thing along X. profile holds (x, low y, high y), half is its largest half thickness, or pairs of (x, half).

    notches are (x, side, width, depth): bites out of the high (1) or low (-1) edge. wave(x) moves it to the side.
    """
    xs = [p[0] for p in profile]
    halves = half if isinstance(half, (list, tuple)) else [(xs[0], half), (xs[-1], half)]
    marks = {round(x, 3) for x in xs}
    for x, _, width, _ in notches:
        marks |= {round(x + width * k, 3) for k in (-1, -0.5, 0, 0.5, 1)}
    at = sorted(marks | {round(xs[0] + (xs[-1] - xs[0]) * i / max(1, round((xs[-1] - xs[0]) / pace)), 3) for i in range(round((xs[-1] - xs[0]) / pace) + 1)})
    at = [x for i, x in enumerate(at) if xs[0] <= x <= xs[-1] and (i == 0 or x in marks or x - at[i - 1] > pace * 0.3)]
    rings = []
    for x in at:
        low, high = (float(np.interp(x, xs, [p[k] for p in profile])) for k in (1, 2))
        for spot, side, width, depth in notches:
            bite = depth * max(0.0, 1 - abs(x - spot) / width)
            low, high = (low, high - bite) if side > 0 else (low + bite, high)
        thick = float(np.interp(x, [h[0] for h in halves], [h[1] for h in halves]))
        aside = wave(x) if wave else 0.0
        if high - low < 0.06:
            rings.append([(x, (low + high) / 2 + aside, 0.0)])
            continue
        point = lambda u, z: (x, low + (high - low) * u + aside, z)
        rings.append([point(u, thick * k) for u, k in section] + [point(u, -thick * k) for u, k in reversed(section)])
    return _skin(rings)


def upright(shape, x=0.0):
    """A plate along X becomes one that stands along Z and looks along +X, its middle at x."""
    return [(x + c, b, a) for a, b, c in shape[0]], shape[1]


def warp(shape, change):
    return [tuple(change(*v)) for v in shape[0]], shape[1]


def disc(profile, sides=40):
    """Turned around the X axis. profile holds (radius, x)."""
    dense = []
    for (r0, x0), (r1, x1) in zip(profile, profile[1:]):
        count = max(1, round(math.hypot(r1 - r0, x1 - x0) / 2.6))
        dense += [(r0 + (r1 - r0) * i / count, x0 + (x1 - x0) * i / count) for i in range(count)]
    return [(z, y, -x) for x, y, z in lathe([*dense, profile[-1]], sides)[0]], lathe([*dense, profile[-1]], sides)[1]


def circle(radius, x, steps=24, start=0.0, end=360.0, flat=1.0):
    return [(x, radius * math.cos(a), radius * flat * math.sin(a)) for a in (math.radians(start + (end - start) * i / steps) for i in range(steps + (end - start < 360)))]


def ring_around(x, radius, steps=12):
    """A circle around a bar along X."""
    return [(x, radius * math.cos(math.tau * i / steps), radius * math.sin(math.tau * i / steps)) for i in range(steps)]


def band(m, x, radius, thick, paint="metal", **look):
    rim(m, ring_around(x, radius), thick, None, paint, closed=True, count=24, **look)


def knob(m, at, size, paint="metal", sides=14, sub=1, **look):
    m.add(ball(*(size if isinstance(size, tuple) else (size,) * 3), sides, max(6, sides * 2 // 3)), paint, at, sub=sub, **look)


def nails(m, points, size, **look):
    for p in points:
        m.add(ball(size, size, size, 8, 5), "metal", p, sub=0, share=0.45, **{**BRASS, **look})


# Patterns

def grow(where, *more):
    """The strongest of several patterns."""
    return (lambda q: np.maximum.reduce([f(q) for f in (where, *more)])) if more else where


def spots(*circles, soft=0.25, axes=(1, 2)):
    """Filled ellipses (a, b, radius a, radius b, turned by degrees) on the plane of two axes."""
    def where(q):
        best = np.zeros(len(q), np.float32)
        for a, b, ra, rb, *turn in circles:
            t = math.radians(turn[0] if turn else 0)
            u, v = q[:, axes[0]] - a, q[:, axes[1]] - b
            r = np.hypot((u * math.cos(t) + v * math.sin(t)) / ra, (v * math.cos(t) - u * math.sin(t)) / rb)
            best = np.maximum(best, step(1 + soft, 1 - soft, r))
        return best
    return where


def lines(*paths, width=0.5, axes=(0, 1)):
    """Strokes along lines of points on the plane of two axes."""
    def where(q):
        best = np.zeros(len(q), np.float32)
        for path in paths:
            for (a0, b0), (a1, b1) in zip(path, path[1:]):
                u, v = q[:, axes[0]] - a0, q[:, axes[1]] - b0
                da, db = a1 - a0, b1 - b0
                t = np.clip((u * da + v * db) / max(da * da + db * db, 1e-6), 0, 1)
                best = np.maximum(best, step(width, width * 0.55, np.hypot(u - t * da, v - t * db)))
        return best
    return where


LETTERS = dict(S="###,#..,###,..#,###", O="###,#.#,#.#,#.#,###", R="##.,#.#,##.,#.#,#.#", Y="#.#,#.#,.#.,.#.,.#.", F="###,#..,##.,#..,#..", T="###,.#.,.#.,.#.,.#.", H="#.#,#.#,###,#.#,#.#",
               E="###,#..,##.,#..,###", W="#...#,#.#.#,#.#.#,#.#.#,.#.#.", A=".#.,#.#,###,#.#,#.#", I="#,#,#,#,#")


def words(text, x, cell, tall=None):
    """Letters along X, readable from both sides of a blade."""
    tall, columns = tall or cell, []
    for letter in text:
        rows = LETTERS[letter].split(",") if letter != " " else ["..", "..", "..", "..", ".."]
        columns += [[rows[r][c] == "#" for r in range(5)] for c in range(len(rows[0]))] + [[False] * 5]
    picture = np.array(columns, np.float32)

    def where(q):
        i = np.floor((q[:, 0] - x) / cell).astype(int)
        j = np.floor(2.5 - q[:, 1] * np.where(q[:, 2] < 0, -1, 1) / tall).astype(int)
        inside = (i >= 0) & (i < len(picture)) & (j >= 0) & (j < 5)
        return np.where(inside, picture[np.clip(i, 0, len(picture) - 1), np.clip(j, 0, 4)], 0)
    return where


def edge_blood(start, end, side, reach):
    """Along one edge of a blade, or both with side 0. reach is how far up the blade it goes, as a function of nothing but y."""
    def wet(q):
        y = np.abs(q[:, 1]) if side == 0 else q[:, 1] * side
        return step(start - 8, start + 10, q[:, 0]) * step(end + 6, end - 2, q[:, 0]) * np.clip((y - reach + 4) / 5, 0, 1)
    return wet


def tip_blood(start, full):
    return lambda q: np.clip((q[:, 0] - start) / (full - start), 0, 1)


def skull_mark(y, z, size):
    """A painted skull on a shield, seen from the front."""
    bone = spots((y, z + 0.25 * size, 0.95 * size, 0.85 * size), (y, z - 0.55 * size, 0.55 * size, 0.5 * size), soft=0.12)
    holes = spots((y + 0.4 * size, z + 0.1 * size, 0.27 * size, 0.3 * size), (y - 0.4 * size, z + 0.1 * size, 0.27 * size, 0.3 * size), (y, z - 0.28 * size, 0.1 * size, 0.18 * size), soft=0.15)
    teeth = lines(*[[(y + k * 0.2 * size, z - 0.62 * size), (y + k * 0.2 * size, z - 1.05 * size)] for k in (-1.5, -0.5, 0.5, 1.5)], width=0.07 * size + 0.25, axes=(1, 2))
    return lambda q: bone(q) * (1 - np.maximum(holes(q), teeth(q)))


# Parts that many weapons have

def grip_of(length):
    """Length of the handle and where the head starts, as in RPGWeaponModel.cpp."""
    return min(30.0, max(13.0, length * 0.26)), min(10.0, max(4.0, length * 0.08))


def handle(m, length, colors="STRAPS", radius=2.15, core="leather", turns=None, under="LEATHERS", back=None):
    """A bar with a strap around it. Returns where it ends at the back and where the head starts."""
    grip, start = grip_of(length)
    back = -0.72 * grip if back is None else back
    put(m, [(back, 0, 0), ((back + start) / 2, 0, 0), (start, 0, 0)], [radius * 0.94, radius * 1.04, radius * 0.98], core, None, count=8, sides=10, colors=under, share=0.6)
    if turns != 0:
        wraps(m, (back + 1.2, 0, 0), (start - 1.5, 0, 0), radius * 0.98, radius * 0.98, turns or (start - back) / 3.0, None, radius * 0.36, "leather", colors=colors, share=0.55)
    return back, start


def shield_grip(m, x=7.5, tall=9.0, **look):
    """The upright bar that the left hand holds, and the iron that carries it. x is the back of the shield."""
    put(m, [(x, 0, tall + 1.5), (1.5, 0, tall), (0, 0, tall * 0.6), (0, 0, 0), (0, 0, -tall * 0.6), (1.5, 0, -tall), (x, 0, -tall - 1.5)], [1.5, 1.4, 1.7, 1.8, 1.7, 1.4, 1.5], "leather", None, count=18, sides=8, sub=0, colors="STRAPS", share=0.45)
    for z in (tall + 1.5, -tall - 1.5):
        m.add(box(1.4, 7, 4, 0.25), "metal", (x, 0, z), sub=0, bevel=0.3, share=0.4, **{**DARK, **look})


def ribbon(m, points, width, paint="cloth", thick=0.5, **look):
    """A strip of cloth that lies across its own path."""
    grid = []
    for i, p in enumerate(points):
        ahead = np.array(points[min(i + 1, len(points) - 1)], float) - np.array(points[max(i - 1, 0)], float)
        side = np.cross(ahead, (0.15, 0.1, 1.0))
        side = side / max(np.linalg.norm(side), 1e-6) * (width[i] if isinstance(width, (list, tuple)) else width) / 2
        grid.append([tuple(np.array(p) + side * k) for k in (-1, -0.33, 0.33, 1)])
    m.add(sheet(grid, thick), paint, sub=1, share=0.8, **look)


# Greatswords: 9 of them, both hands

def doorstop(m):
    """A wedge of iron from under a door, with a hinge for a guard and the knocker at the other end."""
    back, start = handle(m, 118, under="TIMBER", core="wood")
    gouges = lines([(34, 5), (52, -3)], [(61, 6), (70, 1)], [(83, -5), (97, 2)], [(44, -6), (47, 0)], width=0.7)
    m.add(plate([(start - 1, -9.5, 9.5), (30, -8.8, 8.8), (70, -7.6, 7.6), (97, -6.6, 6.6), (109, -4.2, 3.6), (118, -0.4, 0.2)], [(start, 3.3), (60, 2.5), (100, 1.7), (118, 0.5)], EDGED,
                notches=((31, 1, 2.6, 2.6), (58, -1, 3.4, 3.0), (66, 1, 2.0, 1.7), (88, 1, 3.0, 2.6), (99, -1, 2.2, 2.0))), "metal", share=1.6, carve=[(gouges, -0.5)], wet=edge_blood(60, 118, 0, 5.5), **{**STEEL, "rust": 0.9})
    # The hinge: a strap along the blade that ends in a lily, and the barrel across
    for side in (1, -1):
        m.add(plate([(6, -3.6, 3.6), (22, -2.2, 2.2), (36, -1.6, 1.6), (39, -4.4, 4.4), (43, -2.2, 2.2), (50, -0.1, 0.1)], 0.7, SLAB, 2.0), "metal", (0, 0, side * 3.1), share=0.7, **RUSTY)
        nails(m, [(13, 0, side * 4.1), (25, 0, side * 3.8), (40, 0, side * 3.7)], 1.15, colors="IRONS", rust=0.3)
    for i in range(5):
        y = -16 + i * 8
        put(m, [(start - 1.5, y - 3.5, 0), (start - 1.5, y + 3.5, 0)], [3.7 if i % 2 else 3.2] * 2, "metal", None, count=4, sides=12, share=0.8, **(DARK if i % 2 else RUSTY))
    for y in (21, -21):
        knob(m, (start - 1.5, y, 0), (2.6, 2.2, 2.6), **BRASS)
    # The knocker
    knob(m, (back - 1.2, 0, 0), (3.0, 3.6, 3.6), **BRASS)
    rim(m, [(back - 8.6 + 6.2 * math.cos(a), 6.2 * math.sin(a), 0.8 * math.sin(a)) for a in (math.tau * i / 20 for i in range(20))], 1.35, None, closed=True, count=32, **BRASS)


def headstone(m):
    """Torn out of the ground with its iron and some of the garden."""
    length = 112
    back, start = handle(m, length, core="metal", under="IRONS", radius=2.3, turns=5)
    put(m, [(start - 3, 0, 0), (40, 0, 0), (72, 0, 0)], [2.5, 2.7, 2.7], "metal", None, count=12, sides=8, sub=0, **RUSTY)
    worn = lines([(85, -11), (85, 9)], [(80, -9), (80, 11)], [(75, -12), (75, 3)], [(70, -8), (70, 8)], width=0.9)
    cross = lines([(91, 0), (106, 0)], [(101, -5), (101, 5)], width=1.5)
    crack = lines([(112, 9), (103, 11), (96, 8), (88, 14), (82, 21)], [(96, 8), (91, 4)], width=0.7)
    outline = [(56, -18, 17), (60, -20, 20), (92, -19.5, 19.5), (100, -17.6, 17.6), (106, -13.5, 13.5), (110, -8, 8), (112, -3, 3)]
    stone = plate(outline, 6.0, SLAB, 1.7, notches=((62, 1, 5, 6), (84, -1, 3.5, 2.6), (104, 1, 3.5, 3.0)))
    m.add(stone, "grave", share=1.7, carve=[(worn, -0.9), (cross, -1.2), (crack, -1.0)], marks=[(cross, "STONES", -0.34), (worn, "STONES", -0.26), (crack, "SOOTS", -0.2)],
          wet=lambda q: np.clip((q[:, 0] - 84) / 26 + 0.35 * np.sign(q[:, 1]) * (q[:, 1] < -6), 0, 1) * (np.abs(q[:, 1]) > 7))
    # Iron that holds it, earth and roots that came with it
    for x in (61, 73):
        loop = [(x, 21 * a, 6.9 * b) for a, b in ((-1, 0), (-1, 0.9), (-0.5, 1), (0, 1.02), (0.5, 1), (1, 0.9), (1, 0), (1, -0.9), (0.5, -1), (0, -1.02), (-0.5, -1), (-1, -0.9))] if x > 70 else None
        if loop:
            rim(m, loop, 1.35, None, closed=True, count=44, **RUSTY)
    for side in (1, -1):
        m.add(plate([(44, -2.6, 2.6), (62, -2.8, 2.8), (74, -2.8, 2.8)], 0.8, SLAB, 3), "metal", (0, 0, side * 6.4), share=0.5, **RUSTY)
        nails(m, [(50, 0, side * 7.3), (68, 0, side * 7.3)], 1.2, colors="IRONS", rust=0.4)
    chance = random.Random(4)
    for i in range(9):
        y, z = chance.uniform(-16, 16), chance.uniform(-4, 4)
        put(m, [(60, y, z), (54, y * 0.95 + chance.uniform(-2, 2), z), (48 - chance.uniform(0, 9), y * 0.8 + chance.uniform(-4, 4), z + chance.uniform(-3, 3))], [2.0, 1.1, 0.15], "bark", None, count=6, sides=6, sub=0, share=0.5)
    m.add(ball(6, 13, 5.4, 14, 9), "stone", (56, 2, 0), fuse="earth", sub=1, tint=(0.52, 0.40, 0.32))
    # The railing of the grave is the handle, with its lance at the end
    band(m, back, 2.7, 1.2, **RUSTY)
    m.add(plate([(-34, -0.1, 0.1), (-28, -3.4, 3.4), (-25, -1.8, 1.8), (back, -2.2, 2.2)], 1.6, RIDGED, 1.5), "metal", share=0.8, **RUSTY)


def weathervane(m):
    """The cock still shows where the wind comes from. Today it is the left."""
    length = 122
    back, start = handle(m, length, core="metal", under="IRONS")
    put(m, [(start - 2, 0, 0), (40, 0.6, 0), (80, -0.5, 0), (118, 0, 0)], [2.9, 2.5, 2.3, 1.7], "metal", None, count=26, sides=9, **RUSTY)
    # The arrow, across. Its point is on the side that the table asks for
    x = 84
    put(m, [(x, 27, 0), (x, 0, 0), (x, -24, 0)], [1.9, 2.1, 1.9], "metal", None, count=12, sides=8, **BRASS)
    turned = lambda shape: warp(shape, lambda a, b, c: (x + b, -a, c))
    m.add(turned(plate([(18, -9.5, 9.5), (22, -7.8, 7.8), (36, -0.1, 0.1)], 1.9, RIDGED, 1.4, notches=((26, 1, 1.6, 1.4),))), "metal", share=1.2, **{**BRASS, "rust": 0.35}, wet=lambda q: np.clip((-q[:, 1] - 20) / 9, 0, 1))
    m.add(turned(plate([(-34, -9, 9), (-31, -8.4, 8.4), (-19, -6.6, 6.6), (-15, -1.5, 1.5)], 1.2, SLAB, 1.3, notches=((-33.5, 1, 2.0, 0.1), (-27, 1, 1.0, 3.6), (-27, -1, 1.0, 3.6), (-22, 1, 1.0, 3.2), (-22, -1, 1.0, 3.2)))), "metal", share=1.2, **RUSTY)
    # The cock on top: comb, beak, and a tail like a sickle
    cock = [(85, -2, 2), (89, -3, 3), (91, -8, 9), (95, -11.5, 13), (100, -11.5, 12), (103.5, -10.6, 2), (108, -10.4, -2.4), (110.4, -14.6, -2.2), (112, -12, -2.0), (114.4, -9, -4.0)]
    m.add(plate(cock, 1.5, SLAB, 1.2), "metal", share=1.4, **{**RUSTY, "rust": 1.1}, marks=[(spots((110.4, -6.6, 1.2, 1.2), axes=(0, 1)), "HOTS", 0.1, dict(glow=0.6))])
    for i, (a, b, c) in enumerate((((98, 8, 0), (107, 13, 0), (115, 11, 0)), ((97, 10, 0), (105, 18, 0), (114, 18.5, 0)), ((95, 10, 0), (100, 20, 0), (108, 24, 0)), ((93, 9, 0), (95, 19, 0), (100, 25, 0)))):
        put(m, [a, b, c], [2.4, 2.9, 0.4], "metal", None, count=9, sides=6, flat=0.5, share=0.8, **RUSTY)
    for a in ((114, -5.4), (112.6, -2.8), (110, -1.2), (107, -0.8)):
        m.add(ball(2.3, 2.0, 1.5, 9, 7), "metal", (a[0] + 0.6, a[1], 0), sub=0, share=0.7, colors="EMBERS", rust=0.1)
    # North and south, and what the lightning left
    for y, mark in ((14, "N"), (-14, "S")):
        put(m, [(58, 0, 0), (58, y * 0.75, 0)], [1.3, 1.2], "metal", None, count=5, sides=7, sub=0, **RUSTY)
        points = [(54, y - 2.4, 0), (62, y - 2.4, 0), (54, y + 2.4, 0), (62, y + 2.4, 0)] if mark == "N" else [(54.6, y + 2.6, 0), (54, y - 2, 0), (58, y - 2.2, 0), (58, y + 2.2, 0), (62, y + 2, 0), (61.4, y - 2.6, 0)]
        put(m, points, [1.0] * 3, "metal", None, count=20, sides=6, sub=0, share=0.8, **BRASS)
    put(m, [(114, 0, 0), (121, 0.4, 0), (129, 0, 0)], [1.9, 1.5, 0.1], "lit", None, count=9, sides=8, colors="ICES", glow=0.5, share=0.9)
    put(m, [(104, 1.5, 2.2), (96, -2, 2.8), (90, 2.4, 2.6), (80, -2.2, 2.7), (70, 1.6, 2.9), (62, 0, 2.6)], [0.25, 0.55, 0.5, 0.55, 0.45, 0.1], "lit", None, count=22, sides=5, sub=0, colors="ICES", glow=0.45, share=0.5)
    band(m, start, 3.4, 1.5, **BRASS)
    put(m, [(start + 1.5, -13, 0), (start, -7, 0), (start, 7, 0), (start + 1.5, 13, 0)], [1.3, 1.9, 1.9, 1.3], "metal", None, count=10, sides=8, **RUSTY)
    knob(m, (back - 2, 0, 0), 3.6, **BRASS)


def plough(m):
    """Nine rings on the shaft, one for each of them."""
    length = 104
    back, start = handle(m, length, core="wood", under="TIMBER", radius=2.5)
    put(m, [(start - 2, 0, 0), (34, 0.5, 0), (64, 0, 0)], [3.0, 3.4, 3.6], "wood", None, count=14, sides=10)
    for i in range(9):
        band(m, 15 + i * 3.6, 3.6, 0.95, colors="GILDED", rust=0.0, share=0.55)
    # The share: one wing wider than the other, its point a little off, the mouldboard rolled to one side
    share = plate([(50, -13, 19), (55, -15, 19.5), (64, -14, 17), (78, -10, 11.5), (92, -5.2, 5.4), (104, -0.4, 0.3)], [(50, 1.6), (60, 2.9), (85, 2.6), (104, 0.5)], RIDGED, 1.6, notches=((70, 1, 3.4, 2.8), (84, -1, 2.6, 2.0), (58, -1, 2.6, 2.4)))
    bent = lambda x, y, z: (x, y, z + 5.0 * max(0.0, y / 19) ** 2 * step(104, 62, np.float32(x)) + 3.0 * max(0.0, -y / 15) ** 2)
    m.add(warp(share, bent), "metal", share=1.9, wet=grow(edge_blood(60, 104, 0, 9), lambda q: 0.85 * np.clip((q[:, 0] - 82) / 20, 0, 1)), **{**STEEL, "rust": 0.55})
    m.add(warp(plate([(46, -4.5, 4.5), (64, -4.2, 4.2), (80, -0.6, 0.6)], 1.4, SLAB, 2.2), lambda x, y, z: (x, y, z + 3.4)), "metal", share=0.7, **RUSTY)
    nails(m, [(51, 0, 5.2), (60, 0, 5.2), (69, 0, 5.1)], 1.5, colors="IRONS", rust=0.2)
    put(m, [(47, -17, 1), (46, -8, 0), (46, 8, 0), (47, 21, 2)], [1.2, 2.4, 2.4, 1.2], "metal", None, count=14, sides=9, **RUSTY)
    # Turf
    for i, (y, z) in enumerate(((13, 2), (-9, -2), (4, -3))):
        m.add(ball(3.6, 4.2, 2.4, 10, 7), "stone", (51, y, z), fuse="earth", tint=(0.50, 0.38, 0.30))
    band(m, start, 3.5, 1.4, **RUSTY)
    m.add(cylinder(4.2, 4.6, 3.4, 12), "wood", (back - 4, 0, 0), (0, 90, 0), sub=1)


def heirloom(m):
    """A flame of black steel with grandmother in the guard, and the label of the post still on it."""
    length = 110
    back, start = handle(m, length, colors="SHROUDS", under="VIOLETS", radius=1.95, turns=7)
    wave = lambda x: 2.3 * math.sin((x - 14) * 0.235) * min(1.0, max(0.0, (x - 14) / 14))
    runes = lambda q: lines(*[[(22 + i * 9.5, -1.6), (25 + i * 9.5, 1.5), (27 + i * 9.5, -1.0)] for i in range(7)], width=0.75)(q - np.stack([q[:, 0] * 0, [wave(x) for x in q[:, 0].tolist()], q[:, 0] * 0], axis=1).astype(np.float32))
    m.add(plate([(start, -5.2, 5.2), (15, -7, 7), (24, -6.2, 6.2), (80, -5.6, 5.6), (98, -4.0, 4.0), (110, -0.1, 0.1)], [(start, 2.3), (80, 1.7), (110, 0.4)], EDGED, 1.25, wave=wave), "metal", share=1.7,
          carve=[(runes, -0.35)], marks=[(runes, "DUSKLIGHT", 0.25, dict(glow=0.45, rough=0.3))], wet=edge_blood(76, 110, 0, 4.0), colors="SOOTS", rust=0.12)
    # Arms of a candlestick, rolled up at the ends
    for s in (1, -1):
        put(m, [(start, 0, 0), (start - 1, s * 7, 0), (start + 2.5, s * 13, 0), (start + 8, s * 15.5, 0), (start + 11, s * 12.5, 0), (start + 8.5, s * 10.5, 0), (start + 6.8, s * 12.2, 0)], [2.6, 2.1, 2.0, 1.8, 1.5, 1.2, 0.9], "metal", None, count=22, sides=8, **BRASS)
        put(m, [(start + 1, s * 5, 0), (start + 7, s * 6.8, 0), (start + 13, s * 9.2, 0)], [1.7, 1.3, 0.1], "metal", None, count=8, sides=7, **BRASS)
    for side in (1, -1):
        m.add(ball(5.4, 4.5, 1.5, 18, 9), "metal", (start + 0.6, 0, side * 2.0), sub=1, share=0.9, **BRASS)
        m.add(ball(4.0, 3.2, 1.2, 16, 9), "wax", (start + 0.6, 0, side * 2.9), sub=1, share=0.9, tint=(0.9, 0.84, 0.8),
              marks=[(spots((start + 1.8, 1.15, 0.7, 0.75), (start + 1.8, -1.15, 0.7, 0.75), (start - 1.2, 0, 0.45, 1.2), axes=(0, 1)), "SOOTS", -0.4), (spots((start + 3.9, 0, 1.3, 3.0), axes=(0, 1)), "SOOTS", 0.0)])
    knob(m, (back - 1.6, 0, 0), (2.8, 3.4, 3.4), **BRASS)
    knob(m, (back - 4.8, 0, 0), (1.9, 1.7, 1.7), "lit", colors="DUSKLIGHT", glow=0.5)
    # Return to sender
    put(m, [(start - 1, -4, 2), (start - 4, -8, 3.2), (start - 8, -11, 3)], [0.35] * 3, "rope", None, count=8, sides=5, sub=0, share=0.4, thick=0.5)
    label = [(0, -3.4, 3.4), (2.6, -4.6, 4.6), (13, -4.6, 4.6)]
    m.add(warp(plate(label, 0.35, SLAB, 1.6), lambda x, y, z: (start - 8 - 0.86 * x + 0.5 * y, -11 - 0.5 * x - 0.86 * y, z + 3 + 0.5 * math.sin(x * 0.4))), "paper", share=0.8,
          marks=[(lines([(start - 13, -20.5), (start - 18, -14.5)], [(start - 15.6, -21), (start - 20, -15.6)], width=0.55), "CRIMSONS", 0.05)])


def headsman(m):
    """Broad, square at the end, and polite."""
    length = 112
    back, start = handle(m, length, colors="SOOTS", under="LEATHERS", radius=2.2)
    sorry = words("SORRY FOR THE WAIT", 19.5, 1.2, 1.75)
    holes = spots((107, -7, 1.5, 1.5), (107, 7, 1.5, 1.5), (107, 0, 1.5, 1.5), axes=(0, 1))
    m.add(plate([(start, -9, 9), (16, -12.6, 12.0), (60, -12.9, 12.6), (100, -13.2, 13.0), (110, -13.0, 12.4), (112, -11.4, 10.4)], [(start, 2.3), (90, 1.7), (112, 1.1)],
                ((0, 0.05), (0.07, 0.4), (0.16, 0.8), (0.24, 1.0), (0.27, 0.72), (0.5, 0.72), (0.73, 0.72), (0.76, 1.0), (0.84, 0.8), (0.93, 0.4), (1, 0.05)), 1.5,
                notches=((48, -1, 2.0, 1.6), (71, -1, 4.6, 3.6), (90, 1, 2.2, 1.8), (36, 1, 1.6, 1.2))), "metal", share=1.9, colors="STEELS", rust=0.35,
          carve=[(sorry, -0.55), (holes, -1.0)], marks=[(sorry, "SOOTS", -0.25, dict(rough=0.8)), (holes, "SOOTS", -0.5)], wet=grow(edge_blood(26, 114, -1, 11.5), edge_blood(80, 114, 1, 12.5)))
    put(m, [(start + 0.6, -18, 0), (start, -9, 0), (start, 9, 0), (start + 0.6, 18, 0)], [2.0, 2.5, 2.5, 2.0], "metal", None, count=14, sides=8, **DARK)
    for y in (19, -19):
        knob(m, (start + 0.6, y, 0), 3.0, **DARK)
    # The bow on the present
    for s in (1, -1):
        put(m, [(start + 4, 0, 2.8), (start + 7, s * 5, 4.4), (start + 3.6, s * 8.4, 4.2), (start + 2.2, s * 4, 3.2), (start + 4, 0, 2.8)], [0.9, 2.0, 2.3, 1.7, 0.9], "robe", None, count=14, sides=7, flat=0.45, colors="CRIMSONS", share=0.9)
        put(m, [(start + 4, 0, 2.8), (start + 5.5, s * 6.0, 3.2), (start + 9, s * 10.6, 2.7)], [0.8, 1.7, 1.5], "robe", None, count=8, sides=6, flat=0.3, colors="CRIMSONS", share=0.7)
    knob(m, (start + 4, 0, 3.4), (1.8, 1.6, 1.4), "robe", colors="CRIMSONS")
    knob(m, (back - 2.2, 0, 0), (3.4, 4.0, 4.0), **DARK)
    band(m, back + 0.6, 2.6, 0.8, **BRASS)


def poker(m):
    """One guest did hold on to it."""
    length = 120
    back, start = handle(m, length, core="metal", under="IRONS", radius=2.0, turns=6)
    hot = lambda q: step(66, 88, q[:, 0] + 5 * fbm(q, 5, 2, 7))
    rod = [(start, 0, 0), (30, 0.4, 0), (60, -0.5, 0), (90, 0.5, 0), (108, 0, 0)]
    twist = lambda q: np.sin(q[:, 0] * 0.9 + np.arctan2(q[:, 2], q[:, 1])) * (q[:, 0] < 60) * 0.5 + 0.5 * (q[:, 0] < 60)
    put(m, rod, [3.9, 4.0, 4.1, 4.4, 4.5], "metal", None, count=40, sides=12, carve=[(twist, -0.9)], marks=[(hot, "HOTS", -0.16, dict(glow=0.8, rough=0.5))], share=1.2, **{**DARK, "rust": 0.7})
    # The end: a point, and a hook for whoever lies too far back
    m.add(cone(4.9, 19, 12), "lit", (106, 0, 0), (0, 90, 0), sub=1, glow=0.7, light=lambda q: q[:, 0] * 0 - 0.10)
    put(m, [(98, 2, 0), (103, 9, 0), (100, 16, 0), (91, 19, 0)], [3.6, 3.4, 2.8, 0.3], "lit", None, count=14, sides=9, glow=0.7, light=lambda q: q[:, 0] * 0 - 0.14)
    # A burnt hand, closed around it
    for i in range(4):
        x = 59 + i * 3.1
        put(m, [(x, 6.6, -0.5), (x + 0.2, 4.8, 4.4), (x + 0.2, 0, 6.2), (x, -4.6, 4.2), (x - 0.3, -5.6, 0.2)], [1.5, 1.35, 1.5, 1.2, 0.5], "bone", None, count=12, sides=7, share=0.8, tint=(0.66, 0.56, 0.5))
    put(m, [(57, 6, 0), (54, 3, -5), (55, -3, -6)], [1.6, 1.4, 0.6], "bone", None, count=8, sides=7, tint=(0.66, 0.56, 0.5), share=0.7)
    m.add(ball(6.4, 3.4, 3.8, 12, 8), "bone", (63.5, 7.6, -1.6), fuse="wrist", tint=(0.6, 0.5, 0.45))
    for y, z, end in ((9, -2.6, (47, 20, -4)), (9.4, 0.4, (52, 23, -1))):
        put(m, [(63, y, z), (57, y + 5, z - 0.6), end], [1.9, 1.5, 1.7], "bone", None, count=8, sides=7, tint=(0.56, 0.46, 0.42), share=0.8, marks=[(lambda q: step(17, 21, q[:, 1]), "SOOTS", -0.2)])
    # A handle of brass, as in better houses
    for x, r in ((start + 1, 5.2), (start - 2.4, 3.6), (start + 5, 4.4)):
        band(m, x, r * 0.62, r * 0.42, **BRASS)
    knob(m, (back - 1.5, 0, 0), (2.4, 3.2, 3.2), **BRASS)
    knob(m, (back - 5.6, 0, 0), (3.6, 4.0, 4.0), **BRASS)


def verdict(m):
    """Malgrave's own: the scales are the guard, and one of them always weighs more."""
    length = 130
    back, start = handle(m, length, colors="CRIMSONS", under="SOOTS", radius=2.2)
    vein = lambda q: np.maximum(lines([(22, 0), (38, 0.7), (56, -0.6), (76, 0.6), (96, -0.3), (114, 0)], width=1.9)(q), lines(*[[(x, 0), (x + 7, s * 5)] for x, s in ((32, 1), (44, -1), (57, 1), (69, -1), (82, 1), (93, -1))], width=0.8)(q))
    barbs = [(start, -5, 5), (14, -7, 7), (20, -14.5, 14.5), (23, -9.5, 9.5), (30, -8.2, 8.2), (62, -9.2, 9.2), (92, -10.2, 10.2), (108, -8.2, 8.2), (122, -3.6, 3.6), (130, -0.1, 0.1)]
    m.add(plate(barbs, [(start, 2.8), (90, 2.2), (130, 0.4)], RIDGED, 1.5, notches=((52, 1, 2.0, 1.6), (74, -1, 2.6, 2.0), (97, 1, 1.8, 1.4))), "metal", share=2.0, colors="SOOTS", rust=0.1,
          carve=[(vein, -0.5)], marks=[(vein, "BLOODLIGHT", 0.16, dict(glow=0.42, rough=0.2)), (lambda q: 0.55 * step(6.2, 8.6, np.abs(q[:, 1])), "STEELS", 0.06, dict(metal=0.9, rough=0.3))], wet=edge_blood(88, 130, 0, 7.5))
    # The beam, and the pans on their chains
    put(m, [(start + 3, -24, 0), (start + 0.5, -12, 0), (start - 0.5, 0, 0), (start + 0.5, 12, 0), (start + 3, 24, 0)], [1.5, 2.2, 3.2, 2.2, 1.5], "metal", None, count=22, sides=9, **BRASS)
    for s, drop in ((1, 11.5), (-1, 7.5)):
        knob(m, (start + 3.4, s * 24.4, 0), 2.1, **BRASS)
        x = start + 2 - drop
        for a in (0, 120, 240):
            c, d = 5.0 * math.cos(math.radians(a)), 5.0 * math.sin(math.radians(a))
            put(m, [(start + 2.4, s * 24.4, 0), (x, s * 24.4 + c, d)], [0.45, 0.45], "metal", None, count=4, sides=5, sub=0, share=0.35, **BRASS)
        m.add(disc([(0, x - 2.2), (3.4, x - 1.9), (5.8, x + 0.2), (5.4, x + 0.8), (0, x - 0.8)], 18), "metal", (0, s * 24.4, 0), share=0.9, **BRASS)
    little_skull(m, (start - 7.0, 24.4, 0), (0.1, 0.2, 1), (1, 0, 0), 2.9, None, "guilty")
    knob(m, (start - 4, -24.4, 0), (1.7, 2.2, 1.9), "gore")
    # His face in the middle, screaming
    for side in (1, -1):
        m.add(ball(4.6, 3.9, 2.4, 16, 10), "metal", (start + 1.4, 0, side * 2.2), sub=1, share=0.9, **BRASS,
              carve=[(spots((start + 2.9, 1.5, 0.9, 0.8), (start + 2.9, -1.5, 0.9, 0.8), (start - 1.0, 0, 1.5, 1.1), axes=(0, 1)), -0.8)], marks=[(spots((start + 2.9, 1.5, 0.9, 0.8), (start + 2.9, -1.5, 0.9, 0.8), (start - 1.0, 0, 1.5, 1.1), axes=(0, 1)), "BLOODLIGHT", -0.1, dict(glow=0.3))])
    knob(m, (back - 2.4, 0, 0), (3.2, 3.6, 3.6), **BRASS)
    m.add(cone(2.6, 8, 8), "lit", (back - 4.4, 0, 0), (0, -90, 0), sub=1, colors="BLOODLIGHT", glow=0.5)


def grandfather(m):
    """It was always the strong one. It still makes a fist when nobody looks."""
    length = 124
    back, start = handle(m, length, core="bark", under="BARKS", radius=2.3, turns=5)
    skin = dict(paint="bark", bone=None, fuse="arm", sides=10, sub=1)
    elbow, wrist = (50, -7, 0), (88, 5, 0)
    put(m, [(start - 6, 0, 0), (18, -1, 0), (30, -5.5, 0.6), elbow], [3.0, 5.4, 7.4, 6.4], count=12, **skin)
    put(m, [elbow, (62, -2.5, 0), (76, 3, 0), wrist], [6.6, 7.0, 5.0, 3.7], count=12, **skin)
    put(m, [(46, -10, 0), (51, -12, 0), (55, -9, 0)], [3.0, 4.2, 3.0], count=6, **skin)
    # Sinews of root
    for k in range(3):
        put(m, [(12, 3 - 3 * k, 3), (28, -3 - 3 * k, 6.6), (46, -6 - k, 6.0 - k), (64, -3 + 3 * k, 6.2), (84, 3 + k, 3.4)], [1.2, 1.9, 1.4, 1.8, 0.9], count=20, **skin)
    # The hand: long, and open
    for i, (a, b, c) in enumerate((((99, 14, 1), (109, 20, 4), (113, 17, 9)), ((103, 10, 2), (116, 13, 4), (123, 9, 8)), ((104, 4, 2), (118, 3, 4), (125, -1, 8)), ((101, -1, 1), (112, -6, 4), (118, -11, 7)))):
        put(m, [wrist, (94, 5 + (a[1] - 6) * 0.45, 0.6), a, b, c], [3.4, 2.9, 2.5, 2.0, 0.9], count=16, **{**skin, "sides": 8})
        put(m, [b, c, (c[0] + 2.2, c[1] - 0.8 + 0.2 * i, c[2] + 2.8)], [1.5, 1.3, 0.05], "bone", None, count=7, sides=6, share=0.6, tint=(0.94, 0.86, 0.7))
    put(m, [(86, 3, 0), (92, -5, 1), (99, -11, 5), (103, -11, 9)], [3.2, 2.7, 2.1, 0.5], count=10, **{**skin, "sides": 8})
    # The bone it was torn off with, twigs, and what runs out where it is cracked
    long_bone(m, (30, 1, 5.5), (16, 5, 5), 1.7, None)
    for p, q, r in (((34, -11, 1), (38, -21, 2), (46, -26, 2)), ((70, 7, 2), (72, 15, 3), (80, 19, 4)), ((24, 3, 1), (23, 12, 2), (29, 18, 1))):
        put(m, [p, q, r], [2.3, 1.4, 0.15], count=9, **{**skin, "sides": 7})
    for x, y, z, r in ((40, -5, 5.6, 3.0), (66, 0.5, 5.6, 2.6), (40, -6, -5.6, 2.8), (93, 5.5, 2.4, 2.4), (93, 5.5, -2.4, 2.2)):
        knob(m, (x, y, z), (r * 1.5, r, r * 0.9), "lit", colors="SAPS", glow=0.35, share=0.8)
    band(m, start - 1, 3.3, 1.4, paint="bark")
    for i in range(5):
        a = math.tau * i / 5
        put(m, [(back + 3, 1.6 * math.cos(a), 1.6 * math.sin(a)), (back - 3, 3.2 * math.cos(a), 3.2 * math.sin(a)), (back - 8 - 2 * (i % 2), 4.6 * math.cos(a + 0.4), 4.6 * math.sin(a + 0.4))], [1.5, 1.1, 0.1], "bark", None, count=7, sides=6, share=0.5)
    m.blood((118, 4, 6), 12, 0.9)


def foreleg(m):
    """The Broodmother's. Three joints, a hook at the end, and the bristles still stand up when something is near."""
    length = 122
    back, start = handle(m, length, colors="BANDAGES", core="chitin", under="SOOTS", radius=2.4)
    leg = dict(paint="chitin", bone=None, fuse="leg", sides=10, sub=1)
    hip, knee, ankle = (44, 5, 0), (78, -6, 0), (101, -3, 0)
    put(m, [(start - 5, 0, 0), (18, 1.4, 0), (32, 4.4, 0), hip], [3.0, 4.6, 5.4, 6.0], count=14, **leg)
    put(m, [hip, (56, 2.4, 0), (68, -3.4, 0), knee], [5.6, 5.2, 4.8, 5.8], count=14, **leg)
    put(m, [knee, (90, -6.4, 0), ankle], [5.0, 4.6, 4.8], count=10, **leg)
    for at, r in ((hip, 7.6), (knee, 7.4), (ankle, 6.0)):
        knob(m, at, (r, r * 0.95, r * 0.8), "chitin")
    # The claw: a long hook that has opened many things
    put(m, [ankle, (112, -1, 0), (119, 5, 0), (122, 13, 0), (119, 20, 0)], [4.4, 3.8, 3.0, 1.8, 0.1], "bone", None, count=20, sides=9, share=1.1, tint=(0.34, 0.24, 0.24), wet=tip_blood(108, 122))
    put(m, [(104, -6, 0), (112, -10, 0), (115, -15, 0)], [2.4, 1.5, 0.1], "bone", None, count=8, sides=7, share=0.5, tint=(0.34, 0.24, 0.24))
    # Bristles, thick enough to be seen
    for i, (x, y, side) in enumerate(((26, 6.6, 1), (36, 10, 1), (52, 7.6, 1), (62, 4.4, 1), (31, -0.6, -1), (49, -1.8, -1), (60, -4.4, -1), (73, -10.6, -1), (86, -10.6, -1), (94, -9, -1), (84, -1.8, 1), (94, -0.6, 1))):
        put(m, [(x, y - side * 2.2, 0), (x + 4, y + side * 2.4, 0.6 * (i % 2)), (x + 9.5, y + side * 5.4, 1.2 * (i % 2))], [1.25, 0.7, 0.05], "bone", None, count=6, sides=6, share=0.35, tint=(0.8, 0.72, 0.6))
    # Silk that came away with it
    thread = dict(paint="cloth", bone=None, colors="BANDAGES", sides=5, sub=0, share=0.6)
    put(m, [(start - 2, -2, 2), (16, 6, 4), (30, -2, 5), (43, 10, 3), (48, 12, -4), (44, 0, -6), (54, -4, -3), (60, 6, 4)], [0.5, 0.75, 0.75, 0.5], count=30, **thread)
    put(m, [(76, -12, 1), (74, -17, 0), (77, -22, -1)], [0.8, 0.6, 0.2], count=8, **thread)
    for x, y, z in ((45, 5, 5.6), (78, -6, 5.6), (45, 5, -5.6), (78, -6, -5.6)):
        knob(m, (x, y, z), (2.2, 2.0, 1.4), "lit", colors="BLOODLIGHT", glow=0.45, share=0.5)
    band(m, start - 1, 3.2, 1.3, colors="IRONS", rust=0.2)
    knob(m, (back - 2, 0, 0), (3.6, 3.6, 3.4), "chitin")
    m.add(cone(2.2, 8, 7), "bone", (back - 4, 0, 0), (0, -90, 0), sub=1, tint=(0.34, 0.24, 0.24))
    m.blood((112, 3, 4), 11, 0.8)


def toll_axe(m):
    """The Gatekeeper's own size, cut down until a person can lift it, which is not far enough."""
    length = 126
    back, start = handle(m, length, colors="SOOTS", under="TIMBER", core="wood", radius=2.6)
    put(m, [(start - 2, 0, 0), (50, 0.5, 0), (90, -0.3, 0), (120, 0, 0)], [2.6, 2.7, 2.9, 2.6], "wood", None, count=30, sides=10, colors="TIMBER", share=1.0)
    for x in (24, 62, 84):
        band(m, x, 2.7, 1.1, colors="IRONS", rust=0.5)
    notched = ((48 + 52, -1, 2.6, 3.0), (116, -1, 1.8, 2.0))
    # The great blade: a bearded crescent
    m.add(plate([(82, -31, -20), (86, -30, -12), (92, -28, -4), (98, -30.5, -2), (108, -33, -2), (118, -30.5, -2), (126, -23, -14)], [(82, 1.0), (104, 2.4), (126, 1.0)],
                CUTS_LOW, 1.6, notches=((100, -1, 2.6, 3.0), (114, -1, 1.8, 2.2))), "metal", share=1.9, colors="IRONS", rust=0.35,
          wet=lambda q: np.clip((-q[:, 1] - 20) / 8, 0, 1), marks=[(lambda q: step(-26.5, -29, q[:, 1]), "STEELS", 0.10, dict(metal=0.9, rough=0.3))])
    # The neck that carries it, and the eye around the haft
    m.add(plate([(94, -12, 4), (100, -8, 5), (112, -8, 5), (117, -12, 4)], 2.8, SLAB, 1.5), "metal", share=1.0, colors="IRONS", rust=0.35)
    # The other side: a short heavy beak
    put(m, [(106, 4, 0), (107, 12, 0), (103, 19, 0), (96, 23, 0)], [4.6, 3.4, 2.0, 0.15], "metal", None, count=16, sides=8, colors="IRONS", rust=0.3, share=0.9, wet=lambda q: np.clip((q[:, 1] - 14) / 8, 0, 1))
    put(m, [(116, 0, 0), (123, 0, 0), (126, 0, 0)], [3.6, 2.0, 0.1], "metal", None, count=8, sides=8, **DARK)
    # The toll, painted on the blade, once for each who could not pay
    tally = lines(*[[(100 + 2.6 * i, -10), (100.6 + 2.6 * i, -20)] for i in range(4)], [(98.6, -17), (110, -12)], width=0.65)
    m.add(plate([(96, -22, -9), (113, -22, -9)], 2.65, SLAB, 1.4), "metal", share=1.1, colors="IRONS", rust=0.2, carve=[(tally, -0.5)], marks=[(tally, "CRIMSONS", 0.1, dict(rough=0.6))])
    for y in (-6, 2):
        nails(m, [(x, y, s * 3.1) for x in (99, 113) for s in (1, -1)], 1.2)
    # The end of the rope he tied to it
    rope = dict(paint="leather", bone=None, colors="STRAPS", sides=7, sub=0, share=0.9)
    for x in (91, 93.6):
        band(m, x, 3.4, 1.2, paint="leather", colors="STRAPS")
    put(m, [(92, 3.4, 1), (84, 10, 1), (75, 11, 0), (68, 7, 1)], [1.3, 1.3, 1.2, 1.0], count=16, **rope)
    rim(m, [(63.5 + 5.2 * math.cos(a), 5.4 + 3.6 * math.sin(a), 1) for a in (math.tau * i / 16 for i in range(16))], 1.1, None, "leather", closed=True, count=24, colors="STRAPS")
    knob(m, (back - 2.6, 0, 0), (4.0, 4.2, 4.2), **DARK)
    m.blood((110, -30, 3), 14, 1.0)


# Sword and shield: the blade first, then what the left hand holds

def carving_knife(m):
    back, start = handle(m, 60, turns=0, core="wood", under="TIMBER", radius=2.3)
    nails(m, [(-7, 0, 2.2), (0, 0, 2.3), (-7, 0, -2.2), (0, 0, -2.3)], 0.95)
    m.add(plate([(start - 1, -3.2, 3.6), (10, -3.6, 5.4), (40, -3.4, 5.4), (52, -3.0, 3.6), (60, -2.4, -2.2)], [(start, 1.5), (60, 0.4)], CUTS_HIGH, 1.3, notches=((24, 1, 1.4, 1.2), (37, 1, 1.8, 1.4))), "metal", share=1.4,
          wet=edge_blood(18, 60, 1, 2.0), **{**STEEL, "rust": 0.3})
    band(m, start - 1, 2.5, 1.1, **BRASS)
    knob(m, (back, 0, 0), (1.8, 2.7, 2.7), "wood")


def pot_lid(m):
    shield_grip(m)
    dent = lambda x, y, z: (x - 2.6 * max(0.0, 1 - math.hypot(y - 12, z - 9) / 9) ** 1.5 - 1.6 * max(0.0, 1 - math.hypot(y + 14, z + 8) / 7), y, z)
    cuts = lines([(-20, 12), (-6, 18)], [(4, -20), (16, -12)], [(-4, -10), (-15, -18)], [(8, 14), (19, 3)], width=0.7, axes=(1, 2))
    lid = disc([(0, 7.4), (18, 7.0), (25, 5.6), (26.5, 7.2), (25, 8.2), (18, 11.0), (9, 12.8), (0, 13.2)], 44)
    m.add(warp(lid, dent), "metal", share=1.7, colors="COPPERS", rust=0.35, carve=[(cuts, -0.5)], marks=[(cuts, "STEELS", 0.16, dict(metal=0.9, rough=0.3)), (lambda q: 0.8 * step(0.15, 0.45, fbm(q, 9, 3, 5) + 0.02 * (-q[:, 2] - 6)), "SOOTS", 0.05, dict(rough=0.5))],
          wet=lambda q: np.clip(1.1 - np.hypot(q[:, 1] + 9, q[:, 2] - 12) / 15, 0, 1))
    rim(m, circle(27.2, 7.4, 30), 1.9, None, closed=True, count=60, share=1.3, **BRASS)
    for r in (13.5,):
        rim(m, circle(r, 12.2, 24), 0.8, None, closed=True, count=44, share=0.6, colors="COPPERS", rust=0.2)
    m.add(disc([(0, 12), (3.4, 12), (2.8, 15), (0, 15)], 14), "metal", **BRASS)
    m.add(ball(3.6, 6.2, 6.2, 16, 10), "wood", (18, 0, 0), sub=1)
    nails(m, [(12.6, y, z) for y, z in ((5.6, 5.6), (-5.6, 5.6), (5.6, -5.6), (-5.6, -5.6))], 1.1)


def slate(m):
    """What was left of the neighbour's stone."""
    back, start = handle(m, 62, under="IRONS", core="metal")
    lettering = lines([(18, 0), (48, 0)], [(22, -2.4), (40, -2.4)], width=0.6)
    m.add(plate([(start, -5, 5), (18, -6.2, 6), (34, -5.2, 6.2), (46, -5.6, 5), (55, -4.6, 2.6), (62, -2.0, -1.4)], [(start, 2.6), (40, 2.1), (62, 0.5)], RIDGED, 1.5, notches=((26, 1, 2.6, 2.4), (41, -1, 2.4, 2.2), (52, 1, 1.8, 1.4))), "grave", detail=0.7, share=1.5,
          carve=[(lettering, -0.4)], marks=[(lettering, "STONES", -0.3)], wet=edge_blood(34, 62, 0, 2.6))
    put(m, [(start - 1, -12, 0), (start - 1, 0, 0), (start - 1, 12, 0)], [1.3, 2.4, 1.3], "metal", None, count=10, sides=8, **DARK)
    knob(m, (back - 1, 0, 0), 2.9, **DARK)


def tomb_door(m):
    shield_grip(m)
    arch = [(-37, -25, 25), (-36, -25, 25), (12, -24.6, 24.6), (22, -22.6, 22.6), (30, -18, 18), (35, -12, 12), (38, -5, 5)]
    frame_line = lines([(-19, -31), (-19, 12), (-15, 21), (-8, 28), (0, 30.5), (8, 28), (15, 21), (19, 12), (19, -31), (-19, -31)], width=1.5, axes=(1, 2))
    split = lines([(20, 24), (12, 14), (14, 4), (6, -6), (9, -17), (2, -27), (4, -37)], [(14, 4), (22, -2)], width=0.9, axes=(1, 2))
    cross = lines([(0, 24), (0, 8)], [(-6, 18.5), (6, 18.5)], width=2.0, axes=(1, 2))
    m.add(upright(plate(arch, 3.0, SLAB, 1.9, notches=((-30, 1, 5, 4.5), (20, -1, 4, 3), (-8, 1, 3, 1.8))), 9.5), "grave", share=2.0, carve=[(frame_line, -0.9), (split, -1.3), (cross, 1.3)],
          marks=[(frame_line, "STONES", -0.3), (split, "SOOTS", -0.3), (cross, "STONES", 0.16)], wet=lambda q: np.clip(1.15 - np.hypot(q[:, 1] * 1.1, q[:, 2] + 8) / 15, 0, 1))
    # Hinges, the knocker, and a hand that came through the crack
    for z in (16, -22):
        m.add(warp(upright(plate([(-25, -2.6, 2.6), (-10, -1.8, 1.8), (-4, -3.4, 3.4), (1, -0.1, 0.1)], 0.8, SLAB, 2.2)), lambda x, y, z2, h=z: (13 + x, z2, h + y)), "metal", share=0.6, **RUSTY)
        nails(m, [(14, -20, z), (14, -12, z)], 1.1, colors="IRONS", rust=0.3)
    knob(m, (13.4, 0, -1), (2.2, 3.4, 3.4), **DARK)
    rim(m, [(15.2, 5.6 * math.cos(a), -6.4 + 5.6 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 1.25, None, closed=True, count=30, **DARK)
    for i, (y, z, a) in enumerate(((11, -11, 0.35), (8.6, -14, 0.05), (8.4, -17.4, -0.25), (10, -20.4, -0.6))):
        put(m, [(10.5, y, z), (15, y + 2.5, z + 4 * a), (16.6, y + 6.4, z + 7 * a), (14, y + 10.4, z + 10 * a)], [1.2, 1.35, 1.15, 0.4], "bone", None, count=10, sides=6, share=0.8)


def no_finger(m):
    """What the doorman had at the end of his sleeve. He still means it."""
    length = 48
    back, start = handle(m, length, turns=0, core="wood", under="TIMBER", radius=2.2)
    for y, z in ((1.0, 0.6), (-1.0, -0.6)):
        long_bone(m, (-6, y, z), (26, y * 1.5, z * 1.5), 1.35, None)
    put(m, [(start - 1, 0, 0), (10, 0, 0), (17, 0, 0)], [3.0, 3.8, 4.4], "robe", None, count=9, sides=12, colors="SHROUDS", share=0.9)
    put(m, [(16, 0, 0), (19.5, 0, 0)], [4.5, 4.7], "cloth", None, count=4, sides=12, colors="BANDAGES", detail=0.3, share=0.8)
    nails(m, [(11, 0.5, 3.9), (14, 0.5, 4.2), (11, 0.5, -3.9), (14, 0.5, -4.2)], 1.0)
    glove = dict(paint="cloth", bone=None, fuse="glove", colors="BANDAGES", detail=0.25)
    put(m, [(21, 0, 0), (26, 0, 0), (31, 0, 0)], [3.2, 4.6, 4.6], count=6, sides=10, flat=0.8, **glove)
    put(m, [(31, 3.4, 0), (36, 3.8, 0), (41, 3.7, -0.2), (48, 3.4, -0.6)], [2.0, 1.9, 1.75, 1.2], count=9, sides=8, **glove)
    for i, y in enumerate((0.4, -2.0, -4.2)):
        put(m, [(31, y, 0.6), (35.6 - i * 0.7, y, 2.2), (35.4 - i * 0.7, y, 5.2), (31, y, 5.6), (28.6, y, 4.2)], [1.9, 1.9, 1.7, 1.6, 1.2], count=10, sides=7, **glove)
    put(m, [(25, 3.6, 1), (29, 6.0, 3.2), (33, 3.6, 5.6), (34, 0, 6.6)], [1.9, 1.9, 1.7, 1.2], count=9, sides=7, **glove)
    m.blood((20, 0, 2), 7, 1.0)
    m.blood((46, 3, 0), 7, 0.9)
    knob(m, (back - 0.6, 0, 0), (2, 2.8, 2.8), **BRASS)


def doorman(m):
    shield_grip(m)
    for i in range(5):
        y, top = -20 + i * 10, (34, 37, 37.5, 37, 32)[i]
        m.add(upright(plate([(-37 + (i * 7) % 3, y - 4.85, y + 4.85), (top, y - 4.85, y + 4.85)], 2.2, ((0, 0.7), (0.1, 1), (0.37, 1), (0.63, 1), (0.9, 1), (1, 0.7)), 2.6), 9), "wood", share=0.9, base="SHROUDS", group="door")
    for z in (27, -28):
        m.add(box(2.0, 50.5, 5, 0.15), "metal", (11.3, 0, z), sub=0, bevel=0.5, share=0.9, **BRASS)
        nails(m, [(12.6, y, z) for y in (-20, -10, 0, 10, 20)], 1.25, colors="IRONS", rust=0.1)
    # The rest of him: head, tie, ribs and the buttons of the coat
    little_skull(m, (14, 0, 22), (1, 0, -0.05), (0, 0, 1), 7.4, None, "head")
    for s in (1, -1):
        put(m, [(17, 0, 9.6), (18.4, s * 4.5, 12.6), (18, s * 8.6, 12.4), (18, s * 8.6, 6.8), (18.4, s * 4.5, 6.6), (17, 0, 9.6)], [1.2, 2.0, 2.0, 2.0, 2.0, 1.2], "robe", None, count=18, sides=7, colors="CRIMSONS", share=0.8)
    knob(m, (18.6, 0, 9.6), (1.8, 2.2, 2.3), "robe", colors="CRIMSONS")
    put(m, [(13, 0, 12), (14, 0, -4), (13, 0, -26)], [1.9, 2.3, 2.0], "bone", None, count=12, sides=8, share=0.8)
    for i in range(5):
        z, wide = 3 - i * 5.4, (15, 17.4, 17.4, 15, 11)[i]
        for s in (1, -1):
            if (i, s) != (3, 1):
                put(m, [(13.4, 0, z), (15.6, s * wide * 0.5, z + 1.4), (14.4, s * wide * 0.92, z - 1.6), (11.4, s * wide, z - 5)], [1.5, 1.65, 1.5, 0.9], "bone", None, count=10, sides=7, share=0.7)
    # A hat with a brim, because he is at work
    m.add(warp(disc([(0, 0), (10.6, 0), (11.2, 0.8), (10.6, 1.5), (7.2, 1.7), (7.0, 9), (7.5, 10.5), (0, 10.8)], 24), lambda x, y, z: (13.6 - z * 0.9 + 0.16 * x, y, 28 + x)), "robe", colors="SHROUDS", tint=(0.55, 0.52, 0.6), share=1.0, detail=0.3)
    rim(m, [(13.6 + 7.2 * math.cos(a), 7.6 * math.sin(a), 31) for a in (math.tau * i / 16 for i in range(16))], 1.1, None, "robe", closed=True, count=28, colors="CRIMSONS", share=0.6)
    m.blood((14, 4, -16), 12, 0.9)


def hearse_torch(m):
    length = 60
    back, start = handle(m, length, core="metal", under="IRONS", radius=2.0)
    put(m, [(start, 0, 0), (24, 0, 0), (40, 0, 0)], [2.3, 2.2, 2.8], "metal", None, count=12, sides=9, **DARK)
    knob(m, (47, 0, 0), (6.4, 3.9, 3.9), "lit", glow=0.55, sub=1, share=1.2)
    m.add(cone(3.6, 12, 9), "lit", (50, 0.4, 0), (0, 90, 4), sub=1, glow=0.7)
    for i in range(5):
        a = math.tau * i / 5
        c, s = math.cos(a), math.sin(a)
        put(m, [(38, 2 * c, 2 * s), (42, 5.4 * c, 5.4 * s), (50, 5.6 * c, 5.6 * s), (57, 3.0 * c, 3.0 * s)], [1.1, 1.05, 0.95, 0.15], "metal", None, count=10, sides=6, share=0.7, **DARK)
    band(m, 50, 5.5, 0.9, **BRASS)
    band(m, start, 2.8, 1.3, **BRASS)
    knob(m, (back - 1, 0, 0), 2.7, **DARK)


def hearse(m):
    """A coffin lid that has been on fire since the last funeral."""
    shield_grip(m)
    coffin = [(-38, -13, 13), (-36.5, -14, 14), (14, -25, 25), (17, -25, 25), (36.5, -15.5, 15.5), (38, -14.5, 14.5)]
    glowing = lambda q: step(0.60, 0.82, ridge(q * np.array([1, 1, 0.45], np.float32), 9.5, 77, 2)) * step(6, 10, q[:, 0]) * step(-0.1, 0.35, fbm(q, 16, 2, 78) + 0.25)
    m.add(upright(plate(coffin, 2.8, SLAB, 1.8, notches=((-22, -1, 4, 2.6), (28, 1, 4, 3))), 9.3), "wood", share=1.9, tint=(0.55, 0.48, 0.48), carve=[(glowing, -0.8)], marks=[(glowing, "HOTS", 0.16, dict(glow=0.5))])
    edge = [(-13, -36.5), (-24, 15), (-14.5, 37), (14.5, 37), (24, 15), (13, -36.5)]
    rim(m, [(11.4, a + (c - a) * t, b + (d - b) * t) for (a, b), (c, d) in zip(edge, edge[1:] + edge[:1]) for t in (0, 0.25, 0.5, 0.75)], 1.7, None, closed=True, count=70, share=1.1, **RUSTY)
    nails(m, [(13, y, z) for y, z in ((-23, 15), (23, 15), (-13.5, 36), (13.5, 36), (-12, -35.5), (12, -35.5), (-18.5, -10), (18.5, -10))], 1.6, colors="IRONS", rust=0.2)
    # The cross, and the ram: a spike that has gone through a door or two
    for points in ([(13, 0, 32), (13.2, 0, 10), (13, 0, -30)], [(13, -15, 15), (13.4, 0, 15), (13, 15, 15)]):
        put(m, points, [2.0, 2.3, 2.0], "metal", None, count=12, sides=7, share=0.9, **DARK)
    m.add(disc([(0, 12.4), (7.5, 12.4), (7.0, 14.6), (4.6, 16.4), (3.2, 20), (0, 27)], 16), "metal", (0, 0, 15), share=1.1, **DARK, wet=lambda q: np.clip((q[:, 0] - 15) / 7, 0, 1))
    for y, z, h in ((-9, 37, 6), (0, 38, 9), (8, 37, 5)):
        put(m, [(9.3, y, z), (9.3, y + 0.8, z + h * 0.5), (9.0, y - 0.6, z + h)], [2.3, 1.8, 0.1], "lit", None, count=7, sides=8, glow=0.65, share=0.5)


def carving_fork(m):
    back, start = handle(m, 54, turns=0, core="bone", under="BONES", radius=2.2)
    band(m, start - 1, 2.5, 1.0, colors="STEELS", rust=0.05)
    band(m, back + 1, 2.3, 0.9, colors="STEELS", rust=0.05)
    put(m, [(start, 0, 0), (16, 0, 0), (24, 0, 0)], [1.8, 1.5, 2.2], "metal", None, count=8, sides=9, colors="STEELS", rust=0.1)
    for s in (1, -1):
        put(m, [(23, 0, 0), (27, s * 3.6, 0), (34, s * 4.2, 0.5), (45, s * 3.6, 0.6), (54, s * 3.2, 0)], [2.0, 1.7, 1.5, 1.25, 0.1], "metal", None, count=18, sides=8, colors="STEELS", rust=0.1, wet=tip_blood(30, 46))
    # Something from the last course
    m.add(ball(3.8, 5.8, 2.9, 12, 8), "flesh", (40.5, 0.5, 0.4), fuse="bite")
    m.add(ball(2.6, 2.6, 2.2, 9, 7), "flesh", (43, 3.4, 1.2), fuse="bite")
    knob(m, (back - 0.6, 0, 0), (2.0, 2.9, 2.9), "bone")


def platter(m):
    """Dinner is served. It used to own the house."""
    shield_grip(m, colors="STEELS")
    scallop = lambda x, y, z: (x, *(c * (1 + 0.032 * math.cos(14 * math.atan2(z, y)) * step(19, 27, np.float32(math.hypot(y, z)))) for c in (y, z)))
    chased = lambda q: lines(*[[(21.5 * math.cos(a), 21.5 * math.sin(a)), (25.5 * math.cos(a + 0.11), 25.5 * math.sin(a + 0.11))] for a in (math.tau * i / 28 for i in range(28))], width=0.8, axes=(1, 2))(q)
    m.add(warp(disc([(0, 7.0), (18, 7.0), (27.6, 9.4), (28.4, 10.4), (27.4, 11.0), (20, 9.8), (17.5, 8.8), (0, 8.8)], 56), scallop), "metal", share=1.8, colors="STEELS", rust=0.0, carve=[(chased, -0.45)], marks=[(lambda q: q[:, 0] * 0 + 1, "STEELS", 0.10, dict(metal=0.35, rough=0.22)), (chased, "IRONS", -0.1, dict(metal=0.5, rough=0.35))],
          wet=lambda q: np.clip(1.15 - np.hypot(q[:, 1], (q[:, 2] + 3) * 0.9) / 16, 0, 1))
    rim(m, [(10.9, c * (1 + 0.032 * math.cos(14 * a)) * 28.2, s * (1 + 0.032 * math.cos(14 * a)) * 28.2) for a, c, s in ((a, math.cos(a), math.sin(a)) for a in (math.tau * i / 84 for i in range(84)))], 1.0, None, closed=True, count=100, share=1.0, colors="STEELS", rust=0.0)
    living_head(m, frame_at((15.2, 0, 2.0), (1, 0, 0.12), (0, 0, 1), 0.86), eyes=(0.82, 0.84, 0.78), glow=0.02, tint=(0.86, 0.92, 0.84))
    # Apple, moustache, and something green to go with it
    knob(m, (24.0, 0, -5.6), (3.0, 3.3, 3.1), "wax", colors="CRIMSONS", marks=[(lambda q: q[:, 0] * 0 + 0.95, "CRIMSONS", 0.16, dict(rough=0.2))])
    for s in (1, -1):
        put(m, [(24.6, 0, -1.6), (24.4, s * 3.6, -2.2), (22.6, s * 7.0, -0.8), (22.0, s * 8.4, 1.4)], [0.9, 1.25, 0.9, 0.1], "fur", None, count=10, sides=6, colors="PELTS", share=0.7)
        put(m, [(14, s * 7, 8), (16.6, s * 6.4, 10.2), (14, s * 2.4, 12)], [1.6, 2.0, 1.4], "fur", None, count=7, sides=7, colors="PELTS", share=0.6)
    for i, a in enumerate((200, 232, 262, 290, 322, 345, 18, 160, 180)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(9.6, 8 * c, 8 * s), (12.2, 13.4 * c, 13.4 * s), (10.6, 18.4 * c, 18.4 * s)], [1.4, 3.7, 0.3], "weed", None, count=8, sides=8, flat=0.35, share=0.6, tint=(1.0, 1.05, 0.9))


def flag_spear(m):
    length = 66
    back, start = handle(m, length, turns=0, core="wood", under="TIMBER", radius=2.1)
    put(m, [(start, 0, 0), (20, 0, 0), (34, 0, 0)], [2.2, 2.1, 2.2], "wood", None, count=10, sides=9)
    m.add(plate([(32, -1.8, 1.8), (36, -2.6, 2.6), (42, -5.6, 5.6), (48, -4.8, 4.8), (66, -0.1, 0.1)], 1.9, RIDGED, 1.3, notches=((52, 1, 1.4, 1.2),)), "metal", share=1.5, wet=tip_blood(44, 58), **BRASS)
    for s in (1, -1):
        put(m, [(34, s * 2, 0), (33, s * 6, 0), (37, s * 8.6, 0), (41, s * 8.2, 0)], [1.3, 1.3, 1.0, 0.2], "metal", None, count=9, sides=7, **BRASS)
    band(m, 31, 2.6, 1.1, **BRASS)
    band(m, start, 2.5, 1.1, **BRASS)
    for w, points in ((8, [(28, 1, 1.6), (23, 6, 3.4), (17, 7, 0.6), (11, 11, 3.0), (3, 11, 0.8), (-3, 15, 2.6)]), (7, [(27, -1, 1.2), (21, -5, 2.8), (15, -5.5, 0.4), (9, -9.5, 2.2), (2, -9, 0.6)])):
        ribbon(m, points, [w * (0.5 if i == 0 else 0.95 - 0.12 * (i % 2)) for i in range(len(points))], "robe", 1.3, colors="VIOLETS", detail=0.3)
    wraps(m, (25, 0, 0), (30, 0, 0), 2.3, 2.3, 2.5, None, 0.9, "robe", colors="VIOLETS", share=0.6)
    knob(m, (back - 0.6, 0, 0), 2.6, **BRASS)


def lost_cause(m):
    """The flag would not stay on the pole, so somebody nailed it to the last shield."""
    shield_grip(m)
    m.add(disc([(0, 7.0), (16, 6.6), (27, 5.4), (28.6, 6.6), (27, 8.2), (16, 10.4), (0, 11.4)], 42), "metal", share=1.3, colors="BRASSES", rust=0.35, wet=lambda q: 0.8 * np.clip(1 - np.hypot(q[:, 1] - 18, q[:, 2] - 14) / 12, 0, 1))
    rim(m, circle(28, 7, 30), 1.6, None, closed=True, count=60, **BRASS)
    chance, grid = random.Random(8), []
    for i in range(12):
        z, row = 20 - i * 4.9, []
        for j in range(10):
            y = -22 + j * 44 / 9 + 1.2 * math.sin(i * 0.8)
            y *= 0.82 + 0.02 * i
            over = max(0.0, 1 - (y * y + z * z) / 860)
            hem = chance.uniform(-5, 5) if i == 11 else 0
            row.append((8.2 + 4.2 * over + 0.9 * math.sin(j * 1.5 + i * 0.35) * (0.5 + i / 11), y, z + hem + 1.5 * math.cos(j * 0.9)))
        grid.append(row)
    mark = skull_mark(0, 1, 11.5)
    stripe = lambda q: step(1.1, 0.5, np.abs(np.abs(q[:, 1]) - 15.2 - 0.06 * (1 - q[:, 2])))
    m.add(sheet(grid, 1.1), "robe", sub=1, share=1.8, colors="VIOLETS", detail=0.6, marks=[(mark, "BONES", 0.14), (stripe, "GILDED", 0.0, dict(metal=0.5, rough=0.5))], light=lambda q: 0.07 * step(-10, 20, q[:, 2]),
          wet=lambda q: np.clip(1.0 - np.hypot(q[:, 1] + 9, q[:, 2] + 20) / 13, 0, 1))
    nails(m, [(12.0, y, z) for y, z in ((-16, 19.5), (-6, 21.5), (6, 21), (15.6, 18.6))], 1.7, colors="IRONS", rust=0.3)
    # Arrows that came from behind, going by the angle
    for y, z, a, b in ((12, -7, 0.25, 0.5), (16, 3, 0.5, 0.15), (-15, -9, -0.5, 0.35)):
        tail = (11 + 19, y + 19 * a, z + 19 * b)
        put(m, [(9, y, z), tail], [0.85, 0.85], "wood", None, count=5, sides=6, sub=0, share=0.5)
        for k in (0, 1):
            fin = [(tail[0] - 7, tail[1] - 7 * a, tail[2] - 7 * b), (tail[0] - 3, tail[1] - 3 * a + (2.6 if k else 0), tail[2] - 3 * b + (0 if k else 2.6)), (tail[0] + 1, tail[1] + 2 * k, tail[2] + 2 * (1 - k))]
            put(m, fin, [0.5, 1.8, 0.4], "cloth", None, count=5, sides=6, flat=0.4, sub=0, colors="BANDAGES", share=0.4)


def ice_cleaver(m):
    """Cleaver on one side, saw on the other: the meat was very frozen."""
    length = 56
    back, start = handle(m, length, turns=0, core="wood", under="TIMBER", radius=2.3)
    nails(m, [(-6, 0, 2.2), (0, 0, 2.3), (-6, 0, -2.2), (0, 0, -2.3)], 0.95, colors="STEELS", rust=0.1)
    teeth = tuple((18 + i * 4.2, 1, 1.5, 2.3) for i in range(9))
    frost = lambda q: 0.9 * step(0.1, 0.35, fbm(q, 6, 3, 21) + 0.02 * (q[:, 0] - 36))
    hole = spots((49.5, 3.2, 1.6, 1.6), axes=(0, 1))
    m.add(plate([(start - 1, -2.4, 2.6), (11, -3, 4), (14, -7.4, 5.8), (36, -8.6, 6.0), (54, -8.2, 5.8), (56, -7.0, 4.8)], [(start, 1.7), (56, 1.1)], CUTS_LOW, 1.3, notches=(*teeth, (30, -1, 1.8, 1.5))), "metal", share=1.5, **{**STEEL, "rust": 0.25},
          carve=[(hole, -0.8)], marks=[(hole, "SOOTS", -0.5), (frost, "ICES", 0.26, dict(rough=0.6))], wet=edge_blood(18, 58, -1, 6.0))
    band(m, start - 1, 2.6, 1.0, **STEEL)
    knob(m, (back, 0, 0), (1.9, 2.8, 2.8), "wood")


def cellar_lid(m):
    shield_grip(m)
    frost = lambda q: 0.92 * step(0.02, 0.34, fbm(q, 8, 3, 31) + 0.35 * step(17, 29, np.hypot(q[:, 1], q[:, 2])) - 0.1)
    for i in range(6):
        y = -24 + i * 9.6
        half = lambda w: math.sqrt(max(4.0, 28.0 ** 2 - w * w))
        a, b = y - 4.6, y + 4.6
        top, low = (half(a), half(b)), (half(a), half(b))
        points = [(max(abs(a), abs(b)), 0)]
        long = min(top), max(top)
        slope = [(-long[1], *((b - 0.3, b) if top[1] > top[0] else (a, a + 0.3))), (-long[0], a, b), (long[0], a, b), (long[1], *((b - 0.3, b) if top[1] > top[0] else (a, a + 0.3)))] if long[1] - long[0] > 0.5 else [(-long[0], a, b), (long[0], a, b)]
        m.add(upright(plate(slope, 2.2, ((0, 0.7), (0.1, 1), (0.37, 1), (0.63, 1), (0.9, 1), (1, 0.7)), 2.4), 9), "wood", share=0.8, marks=[(frost, "ICES", 0.22, dict(rough=0.5))])
    rim(m, circle(28.2, 9, 30), 2.1, None, closed=True, count=60, share=1.2, **{**STEEL, "rust": 0.5}, marks=[(frost, "ICES", 0.24, dict(rough=0.5))])
    for z in (12, -12):
        m.add(box(1.7, 51, 4.6, 0.15), "metal", (11.7, 0, z), sub=0, bevel=0.5, share=0.8, **RUSTY)
        nails(m, [(12.9, y, z) for y in (-20, -10, 10, 20)], 1.3, colors="STEELS", rust=0.2)
    m.add(ball(1.8, 3.2, 3.2, 12, 8), "metal", (12.4, 0, 4), sub=1, **DARK)
    rim(m, [(15 + 0.8 * math.sin(a), 6.2 * math.cos(a), -1.6 + 6.2 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 1.5, None, closed=True, count=30, **DARK)
    chance = random.Random(3)
    for i in range(11):
        a = math.radians(206 + i * 13 + chance.uniform(-3, 3))
        y, z, h = 28.4 * math.cos(a), 28.4 * math.sin(a), chance.uniform(6, 13)
        put(m, [(9.6, y, z + 2), (10.2, y, z - h * 0.35), (10, y, z - h)], [2.3, 1.6, 0.1], "ice", None, count=7, sides=7, sub=1, share=0.6)
    for y, z, r in ((-17, 17, 6), (-22, 9, 5), (-10, 23, 5), (19, -18, 5)):
        m.add(ball(3.4, r, r * 0.8, 10, 7), "ice", (10.6, y, z), fuse="ice", share=0.8)
    # Somebody did not make it out in time
    for i, (y, z) in enumerate(((7.4, 20), (10.2, 20.6), (13, 20), (15.6, 18.6))):
        put(m, [(9, y, z + 1.6), (13.8, y, z + 1), (14.2, y + 0.3, z - 4), (13.0, y + 0.4, z - 7)], [1.35, 1.45, 1.35, 0.8], "skin", None, count=9, sides=7, share=0.6, tint=(0.8, 0.95, 1.1))


def red_blade(m):
    length = 72
    back, start = handle(m, length, colors="CRIMSONS", under="SOOTS", radius=2.0)
    vein = lines([(14, 0), (30, 0.4), (44, -0.4), (62, 0)], width=1.4)
    m.add(plate([(start, -3.4, 3.4), (11, -4.6, 4.6), (15, -8.6, 8.6), (18, -5.4, 5.4), (44, -5.8, 5.8), (58, -4.2, 4.2), (72, -0.1, 0.1)], [(start, 2.1), (72, 0.4)], RIDGED, 1.25, notches=((36, 1, 1.5, 1.2),)), "metal", share=1.6, colors="SOOTS", rust=0.08,
          carve=[(vein, -0.4)], marks=[(vein, "BLOODLIGHT", 0.16, dict(glow=0.42, rough=0.2)), (lambda q: 0.55 * step(3.4, 5.0, np.abs(q[:, 1])), "STEELS", 0.06, dict(metal=0.9, rough=0.3))], wet=edge_blood(48, 72, 0, 3))
    for s in (1, -1):
        put(m, [(start, 0, 0), (start, s * 6, 0), (start + 3.5, s * 11, 0), (start + 8, s * 12.4, 0)], [2.4, 1.9, 1.6, 0.2], "metal", None, count=12, sides=8, **BRASS)
    knob(m, (back - 1.6, 0, 0), 2.8, "lit", colors="BLOODLIGHT", glow=0.45)
    band(m, back + 0.4, 2.3, 0.9, **BRASS)


def refusal(m):
    """Black iron with his own hand on it: as far as this, and no further."""
    shield_grip(m, **BRASS)
    outline = [(-41, -0.6, 0.6), (-34, -8, 8), (-22, -17, 17), (-6, -23, 23), (14, -25, 25), (28, -24.4, 24.4), (33, -25, 25), (36, -18, 18), (37.5, -8, 8), (40, -0.5, 0.5)]
    curve = lambda x, y, z: (x + 4.0 * (1 - (y / 25) ** 2), y, z)
    palm = spots((0, -3, 7.6, 8.4), soft=0.1)
    fingers = lines([(-5.4, 2), (-8.6, 18)], [(-1.8, 4), (-2.6, 23)], [(2.2, 4), (3.0, 22)], [(5.6, 2), (8.8, 16)], [(6, -4), (14.6, 4.5)], width=3.2, axes=(1, 2))
    drips = lines([(-4, -10), (-4.4, -24)], [(1.4, -10), (1.6, -30)], [(5, -9), (5.2, -19)], width=1.3, axes=(1, 2))
    print_ = grow(palm, fingers, drips)
    m.add(warp(upright(plate(outline, 2.3, SLAB, 1.7), 8.6), curve), "metal", share=2.0, colors="SOOTS", rust=0.1, carve=[(lambda q: print_(q) * (q[:, 0] > 8.6), -0.6)],
          marks=[(lambda q: print_(q) * (q[:, 0] > 8.6), "BLOODLIGHT", 0.05, dict(glow=0.34, rough=0.2))])
    border = [(y, z) for z, y, _ in outline] + [(-y, z) for z, y, _ in reversed(outline)]
    rim(m, [(curve(10.0, y, z)[0], y, z) for y, z in border], 1.75, None, closed=True, count=84, share=1.4, **BRASS)
    for s in (1, -1):
        put(m, [(11, s * 23.6, 31), (11.4, s * 27, 37), (10.6, s * 26, 44)], [2.1, 1.8, 0.1], "metal", None, count=8, sides=8, **BRASS)
        for z, y in ((17, 20), (-2, 18.8), (-18, 14)):
            nails(m, [(curve(11.6, y, z)[0], s * y, z)], 1.7)
    little_skull(m, (14.6, 0, 33.5), (1, 0, -0.1), (0, 0, 1), 5.0, None, "crest", tint=(1.0, 0.96, 0.9))


def thorn_club(m):
    length = 64
    back, start = handle(m, length, core="bark", under="BARKS", radius=2.2, turns=4)
    skin = dict(paint="bark", bone=None, fuse="root", sides=9, sub=1)
    put(m, [(start - 4, 0, 0), (16, -1.4, 0), (30, 1.6, 0), (44, -1.0, 0), (55, 1.0, 0), (64, 0, 0)], [2.8, 3.6, 4.4, 5.2, 4.2, 0.6], count=22, **skin)
    for p, q in (((26, 4, 0), (31, 10.5, 1)), ((38, -4, 0), (44, -11, -1)), ((48, 3, 1), (55, 9.5, 2)), ((36, 1, 4), (40, 2, 10)), ((44, 0, -4), (48, -1, -10)), ((52, -3, 0), (59, -8, 0))):
        put(m, [p, tuple((a + b) / 2 + (1.0 if i == 0 else 0) for i, (a, b) in enumerate(zip(p, q))), q], [1.9, 1.3, 0.1], "bone", None, count=6, sides=7, share=0.7, tint=(0.95, 0.86, 0.7))
    for x, y, z in ((34, 1, 4.0), (47, -0.4, -4.4), (47, -0.6, 4.4), (22, 0, -3.4)):
        knob(m, (x, y, z), (3.0, 1.9, 1.6), "lit", colors="SAPS", glow=0.35, share=0.7)
    m.blood((56, 2, 2), 9, 1.0)
    knob(m, (back - 1, 0, 0), (3, 3.2, 3.0), "bark")


def hollow_bark(m):
    """It still has his face. Something behind it has his appetite."""
    shield_grip(m, colors="IRONS")
    eyes = spots((-9.8, 12.6, 6.6, 4.8, 18), (9.8, 11.6, 6.2, 5.2, -18), soft=0.16)
    mouth = spots((0.5, -12, 10.5, 9.0), soft=0.14)
    inside = lambda q: np.maximum(eyes(q), mouth(q)) * (q[:, 0] > 9)
    core = lambda q: np.maximum(spots((-9.3, 12.2, 3.7, 2.7, 18), (9.3, 11.4, 3.5, 3.0, -18), soft=0.3)(q), 0.8 * spots((0.5, -14, 6.4, 5.0), soft=0.6)(q)) * (q[:, 0] > 8)
    outline = [(-39, -12, 9), (-35, -18, 15), (-26, -22, 20), (-12, -24, 23), (4, -23.5, 24.5), (18, -25, 23), (27, -22, 21), (33, -17, 20), (37, -12, 10), (39, -9, -5)]
    curve = lambda x, y, z: (x + 5.0 * (1 - (y / 25) ** 2), y, z)
    brow = lines([(-17, 20.5), (-5, 17)], [(17, 20.5), (5, 16.5)], [(0, 15), (1, 0)], width=3.2, axes=(1, 2))
    m.add(warp(upright(plate(outline, 3.0, SLAB, 1.7, notches=((-37, 1, 3, 4), (31, -1, 3, 5), (-20, -1, 3, 3), (10, 1, 3, 2.6))), 8.8), curve), "bark", share=2.0, path=[(8, 0, 40), (8, 0, -40)],
          carve=[(inside, -3.4), (brow, 2.4)], marks=[(inside, "SOOTS", -0.45), (core, "SAPS", 0.10, dict(glow=0.9)), (brow, "BARKS", 0.10)], light=lambda q: 0.10 * step(7, 13, q[:, 0]))
    for i, (y, z, h, up) in enumerate(((-7, -4.6, 6.2, -1), (-2.6, -3.2, 7.4, -1), (2.6, -3.2, 6.6, -1), (7.2, -4.8, 7.0, -1), (-5.4, -20, 6.0, 1), (0.4, -21.2, 7.2, 1), (6, -20, 5.4, 1))):
        put(m, [(13, y, z - up * 1.5), (14.4, y + 0.3, z + up * h * 0.5), (14.0, y, z + up * h)], [1.9, 1.5, 0.15], "bone", None, count=7, sides=7, share=0.7, tint=(0.95, 0.88, 0.7))
    for p, q, r in (((9, -16, 34), (8, -21, 43), (7, -16, 50)), ((9, 12, 34), (9, 17, 44), (8, 25, 47)), ((9, 2, 37), (8, 1, 44), (9, 5, 50)), ((9, 21, 2), (10, 30, 5), (10, 33, 12)), ((9, -23, -4), (10, -31, -4), (11, -34, -11))):
        put(m, [p, q, r], [2.6, 1.7, 0.15], "bark", None, count=10, sides=7, share=0.6)
    for y, z, r in ((-19, -14, 4.2), (-20.5, -20, 3.2), (-16, -25, 3.4), (18, 24, 3.4)):
        m.add(ball(2.6, r, r * 0.5, 12, 7), "chitin", (13, y, z), sub=1, colors="EGGS", share=0.5)
    m.blood((14, 4, -29), 8, 0.8)


def sac_fang(m):
    """One of the two she bit with."""
    length = 56
    back, start = handle(m, length, colors="BANDAGES", core="chitin", under="SOOTS", radius=2.2)
    put(m, [(start - 2, 0, 0), (16, 2.6, 0), (30, 3.6, 0), (43, 1.4, 0), (56, -6, 0)], [4.6, 4.2, 3.2, 2.1, 0.1], "bone", None, count=30, sides=10, share=1.5, tint=(0.24, 0.17, 0.2),
        wet=tip_blood(38, 54))
    put(m, [(22, 6.6, 1.5), (34, 7, 1.4), (46, 3, 1)], [0.9, 0.8, 0.3], "lit", None, count=14, sides=6, colors="SAPS", glow=0.4, share=0.5)
    knob(m, (start, 0, 0), (4.0, 6.0, 4.0), "chitin")
    for s in (1, -1):
        put(m, [(start, s * 4, 0), (start + 3, s * 9, 0), (start + 9, s * 10, 0)], [2.0, 1.4, 0.15], "chitin", None, count=10, sides=7)
    knob(m, (back - 1.4, 0, 0), (2.4, 3.0, 3.0), "chitin")


def egg_sac(m):
    """Her last clutch, spun tight around a ring of her own legs. Warm."""
    shield_grip(m, colors="BANDAGES")
    silk = dict(colors="BANDAGES")
    dome = disc([(0, 7.6), (18, 7.4), (24, 8.4), (23, 11.6), (18, 14.6), (10, 17.0), (0, 18.2)], 44)
    lumps = lambda x, y, z: (x + (2.2 * math.sin(y * 0.33 + 1) * math.sin(z * 0.41) + 1.2 * math.sin(y * 0.8 + z * 0.6)) * (x > 10), y, z * 1.12)
    wrap = lines(*[[(-26 + k, -28), (10 + k, 28)] for k in (-6, 6, 18)], *[[(-26, 12 + k), (26, -10 + k)] for k in (-18, -2, 14)], width=0.75, axes=(1, 2))
    stain = lambda q: 0.8 * step(0.18, 0.5, fbm(q, 10, 3, 81))
    m.add(warp(dome, lumps), "cloth", share=2.0, carve=[(wrap, 0.7)], marks=[(wrap, "BANDAGES", 0.22, dict(rough=0.5)), (stain, "EGGS", -0.05, dict(rough=0.35))], **silk)
    # What taps from inside
    for y, z, r, glow in ((-7.5, -8.5, 6.4, 0.55), (8.5, 3.5, 5.0, 0.45), (-3, 10, 4.2, 0.35), (6, -15, 3.6, 0.3)):
        m.add(ball(3.6, r, r * 1.12, 14, 9), "lit", (15.4 - 0.16 * math.hypot(y, z), y, z), sub=1, colors="BLOODLIGHT", glow=glow, share=0.7,
              heat=lambda q, y=y, z=z, r=r: 1.0 - 0.75 * spots((y, z, r * 0.3, r * 0.55), soft=0.4)(q))
    # Her legs, folded around the rim
    for a in (30, 90, 150, 210, 270, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        turn = math.radians(a + 26)
        put(m, [(8, 22 * c, 24 * s), (12, 29 * c, 31 * s), (14.5, 24.5 * math.cos(turn), 27 * math.sin(turn)), (15, 18 * math.cos(turn + 0.22), 20 * math.sin(turn + 0.22))], [2.2, 2.3, 1.5, 0.1], "chitin", None, count=16, sides=7, share=0.55)
        knob(m, (12, 29 * c, 31 * s), 2.7, "chitin")
    thread = dict(paint="cloth", bone=None, colors="BANDAGES", sides=5, sub=0, share=0.5)
    put(m, [(10, 10, -26), (11, 13, -34), (10, 12, -42)], [0.8, 0.6, 0.2], count=8, **thread)
    put(m, [(10, -13, -25), (11, -15, -32)], [0.8, 0.2], count=6, **thread)
    m.blood((16, -12, -18), 10, 0.7)


def gibbet_spike(m):
    """The bolt that held the beam, with the hook still on it."""
    length = 62
    back, start = handle(m, length, colors="STRAPS", core="metal", under="IRONS", radius=2.0)
    iron = dict(colors="IRONS", rust=0.8)
    put(m, [(start - 1, 0, 0), (26, 0, 0), (50, 0, 0), (62, 0, 0)], [3.0, 2.8, 2.6, 0.1], "metal", None, count=24, sides=4, share=1.3, wet=tip_blood(42, 58), **iron)
    put(m, [(46, 2, 0), (49, 9, 0), (45, 15, 0), (37, 14, 0)], [2.4, 2.1, 1.7, 0.15], "metal", None, count=14, sides=7, **iron)
    for x in (start + 1, 30):
        band(m, x, 3.4, 1.2, **iron)
    m.add(box(3.2, 13, 4.4, 0.4), "metal", (start, 0, 0), sub=0, bevel=0.5, share=0.6, **iron)
    knob(m, (back - 1.6, 0, 0), (2.6, 3.4, 3.4), **iron)


def trap_hatch(m):
    """The boards that everybody stands on once."""
    shield_grip(m, colors="IRONS")
    planks = [(-37, -20, 20), (-34, -22.5, 22.5), (33, -22.5, 22.5), (36, -20, 20)]
    seams = lines(*[[(y, -40), (y + 0.6, 40)] for y in (-11.4, 0.2, 11.6)], width=0.9, axes=(1, 2))
    wood = lambda q: 0.5 * step(0.1, 0.45, fbm(q * np.array([1, 1, 0.16], np.float32), 2.6, 3, 91))
    m.add(upright(plate(planks, 2.4, SLAB, 1.8, notches=((-35, 1, 3, 3.2), (34, -1, 3, 2.6))), 8.6), "wood", share=2.0, colors="TIMBER", path=[(8, 0, 40), (8, 0, -40)],
          carve=[(seams, -1.1)], marks=[(seams, "SOOTS", -0.35), (wood, "BARKS", -0.04)])
    iron = dict(colors="IRONS", rust=0.9)
    for z in (-25, 24):
        m.add(box(1.8, 47, 6.4, 0.4), "metal", (11.4, 0, z), sub=0, bevel=0.5, share=0.9, **iron)
        nails(m, [(12.8, y, z) for y in (-20, -9, 3, 15, 20)], 1.5, **iron)
        # Hinge
        put(m, [(11.6, 22.5, z - 3.6), (11.6, 22.5, z + 3.6)], [2.4, 2.4], "metal", None, count=5, sides=10, share=0.5, **iron)
    # The rope through the ring, and the loop that hangs in front
    rim(m, [(13.4, 4.6 * math.cos(a), 13 + 4.6 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 1.2, None, closed=True, count=26, **iron)
    hemp = dict(colors="STRAPS", tint=(1.3, 1.2, 0.95))
    put(m, [(13, 1, 34), (15.4, 0.4, 22), (15.4, 0, 12), (14.4, 0, 2)], [1.7, 1.7, 1.7, 1.7], "leather", None, count=22, sides=8, share=0.9, **hemp)
    for z in (1.2, -1.2, -3.6):
        rim(m, [(14.4 + 2.5 * math.cos(a), 2.5 * math.sin(a), z) for a in (math.tau * i / 10 for i in range(10))], 1.05, None, "leather", closed=True, count=16, **hemp)
    rim(m, [(14.6, 8.4 * math.sin(a), -14.5 - 10 * math.cos(a)) for a in (math.tau * i / 24 for i in range(24))], 1.75, None, "leather", closed=True, count=40, **hemp)
    m.blood((13, -10, -20), 11, 0.9)
    m.blood((13, 8, 6), 6, 0.7)


# Daggers: one for each hand

def spoon(m):
    """Sharpened on one side. It has been used for what everybody fears."""
    length = 42
    put(m, [(-11.5, 0, 0), (0, 0, 0), (14, 0, 0), (23, 0, 0)], [2.8, 2.0, 1.9, 2.8], "metal", None, count=14, sides=9, **{**STEEL, "rust": 0.25})
    wraps(m, (-8.5, 0, 0), (4, 0, 0), 2.1, 2.0, 5, None, 0.9, "robe", colors="CRIMSONS", share=0.7)
    bowl = plate([(19, -1.8, 1.8), (22.5, -5.4, 5.4), (28, -8.0, 8.0), (34, -7.6, 7.6), (39, -4.6, 4.6), (44, -0.1, 0.1)], 1.0, ((0, 0.15), (0.14, 0.7), (0.32, 1), (0.5, 1), (0.68, 1), (0.86, 0.7), (1, 0.15)), 1.0, notches=((31, 1, 1.4, 1.3), (36, -1, 1.2, 1.0)))
    m.add(warp(bowl, lambda x, y, z: (x, y, z - 3.8 * max(0.0, 1 - ((x - 31) / 11.5) ** 2 - (y / 8.4) ** 2))), "metal", share=1.3, **{**STEEL, "rust": 0.12}, wet=lambda q: np.clip(1.3 - np.hypot((q[:, 0] - 32) / 9, q[:, 1] / 6), 0, 1))
    eye = spots((31.4, 0.6, 2.5, 2.5), axes=(0, 1))
    m.add(ball(5.2, 5.2, 5.2, 16, 11), "wax", (30.5, 0, 0.6), sub=1, share=1.0, marks=[(eye, "GASLIGHTS", 0.10), (spots((31.4, 0.6, 1.2, 1.2), axes=(0, 1)), "SOOTS", -0.5)], wet=lambda q: np.clip((27.4 - q[:, 0]) / 2, 0, 1))
    put(m, [(27, -1, 1), (21, -4, 2), (15, -3.6, 1.6), (11, -5.6, 0.6)], [1.5, 1.1, 0.9, 0.5], "raw", None, count=12, sides=7, share=0.5)
    m.add(plate([(-17, -2, 2), (-14, -4.0, 4.0), (-10, -2.2, 2.2)], 1.3, RIDGED, 0.8), "metal", share=0.6, **STEEL)


def letter_opener(m):
    length = 42
    back, start = handle(m, length, turns=0, core="bone", under="IVORIES", radius=1.8)
    m.add(plate([(start - 0.5, -2.2, 2.2), (8, -3.1, 3.1), (24, -2.5, 2.5), (42, -0.1, 0.1)], [(4, 1.2), (42, 0.3)], RIDGED, 0.9), "metal", share=1.3, wet=tip_blood(20, 32), **BRASS)
    for s in (1, -1):
        put(m, [(start, 0, 0), (start, s * 4, 0), (start + 2.4, s * 6, 0), (start + 3.6, s * 4.4, 0)], [1.5, 1.2, 1.0, 0.6], "metal", None, count=10, sides=7, **BRASS)
    # It went through the letter, the seal and the postman
    seal = spots((17, 0, 2.6, 2.6), axes=(0, 1))
    folds = lines([(11.5, 7), (17, 0), (22.5, 7)], width=0.4)
    m.add(warp(plate([(11, -7.6, 7.6), (23, -7.6, 7.6)], 0.5, SLAB, 1.2), lambda x, y, z: (x + 0.25 * y, y, z + 1.1 + 0.05 * y * abs(y) * 0.3)), "paper", share=1.0, carve=[(folds, -0.2)], marks=[(folds, "PAPERS", -0.2)], wet=lambda q: np.clip(1.0 - np.hypot(q[:, 0] - 18, q[:, 1] + 3) / 6, 0, 1))
    m.add(ball(2.4, 2.4, 0.9, 12, 7), "wax", (17, 0, 2.0), sub=1, share=0.7, marks=[(lambda q: q[:, 0] * 0 + 1, "CRIMSONS", 0.12, dict(rough=0.25))])
    knob(m, (back - 0.6, 0, 0), (1.6, 2.3, 2.3), **BRASS)


def needle(m):
    """For sewing up, and for the other way round. A piece of the last work still hangs on the thread."""
    length = 54
    back, start = handle(m, length, core="bone", under="BONES", radius=1.9, colors="BANDAGES", turns=3)
    put(m, [(start - 1, 0, 0), (20, 0, 0), (40, 0, 0), (54, 0, 0)], [2.8, 2.7, 2.1, 0.05], "metal", None, count=26, sides=10, share=1.1, colors="STEELS", rust=0.05, wet=tip_blood(34, 47))
    # The eye is at the back, big enough for a rope
    rim(m, [(back - 6 + 6 * math.cos(a), 3.9 * math.sin(a), 0) for a in (math.tau * i / 18 for i in range(18))], 1.5, None, closed=True, count=30, colors="STEELS", rust=0.05)
    thread = dict(paint="robe", bone=None, colors="CRIMSONS", sides=7, sub=0, share=0.8)
    put(m, [(back - 7, 0, -3), (back - 7, 0, 0), (back - 5, 3, 3), (back + 2, 8, 2.6), (5, 9.6, 1.0), (14, 5, 2.4), (20, -3.6, 2.2)], [0.8, 1.25, 1.25, 1.2], count=34, **thread)
    put(m, [(back - 7, 0, -2), (back - 13, -4, -2.5), (back - 18, -1, -1.5), (back - 23, -6, -2)], [1.2, 1.1, 0.5], count=14, **thread)
    grid = [[(18 + i * 2.9 + 0.5 * math.sin(j * 1.9), -8.6 + j * 2.9 + 0.7 * math.sin(i * 1.7), 3.3 + 1.5 * math.sin(i * 0.9 + j * 0.7)) for j in range(7)] for i in range(5)]
    m.add(sheet(grid, 1.5), "hide", sub=1, share=1.2, colors="SALLOW", wet=lambda q: 0.85 * np.clip((np.abs(q[:, 1]) - 4) / 4, 0, 1))
    for i in range(4):
        x = 19.4 + i * 3.0
        put(m, [(x, -3.0, 4.4), (x + 0.8, 0, 6.4), (x + 1.6, 3.0, 4.6)], [1.0, 1.1, 1.0], count=7, **{**thread, "share": 0.35})
    band(m, start, 2.7, 1.1, **BRASS)


def censer(m):
    length = 36
    back, start = handle(m, length, turns=0, core="metal", under="IRONS", radius=1.7)
    knob(m, (back - 0.5, 0, 0), 2.4, **BRASS)
    put(m, [(start - 1, 0, 0), (12, 0, 0), (17, 0, 0)], [1.8, 1.5, 2.3], "metal", None, count=8, sides=9, **BRASS)
    slots = lambda q: step(0.25, 0.6, np.cos(5 * np.arctan2(q[:, 2], q[:, 1]))) * step(3.2, 2.2, np.abs(q[:, 0] - 23.5))
    m.add(disc([(0, 15.5), (3.2, 16), (5.6, 18.6), (6.4, 21.5), (6.4, 25), (5.4, 28), (3.4, 30), (2.2, 31.4), (0, 32)], 22), "metal", share=1.6, **BRASS, carve=[(slots, -1.0)], marks=[(slots, "HOTS", 0.28, dict(glow=0.55))])
    for x in (19, 28):
        band(m, x, 5.9 if x < 20 else 5.6, 0.7, **BRASS)
    m.add(plate([(31, -1.5, 1.5), (33, -2.0, 2.0), (39, -0.1, 0.1)], 1.2, RIDGED, 0.9), "metal", share=0.7, **DARK)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        c, s = math.cos(a), math.sin(a)
        put(m, [(6, 2.2 * c, 2.2 * s), (12, 5.2 * c, 5.2 * s), (20, 7.1 * c, 7.1 * s)], [0.7, 0.7, 0.7], "metal", None, count=12, sides=6, sub=0, share=0.6, **DARK)
    # Ash and somebody's blood over the gold
    m.blood((30, 3, 2), 7, 0.9)


def regret(m):
    length = 44
    back, start = handle(m, length, colors="STRAPS", radius=1.7)
    drip = lambda q: step(0.25, 0.5, 0.8 * fbm(q * np.array([0.25, 1, 1], np.float32), 2.4, 2, 61) + 0.75 * (1 - (q[:, 0] - 8) / 26)) * (q[:, 0] > 7)
    m.add(plate([(start, -2.4, 2.4), (12, -3.6, 4.2), (26, -2.6, 4.2), (36, -0.6, 3.4), (44, 2.6, 2.8)], [(4, 1.3), (44, 0.3)], RIDGED, 1.0), "metal", share=1.4, colors="IRONS", rust=0.1, marks=[(drip, "SAPS", 0.06, dict(glow=0.22, rough=0.1))])
    # The dose, in the guard, with its cork
    m.add(ball(3.3, 4.0, 3.6, 16, 10), "lit", (start + 1.4, 0, 0), sub=1, colors="SAPS", glow=0.4, share=1.0)
    for s in (1, -1):
        put(m, [(start + 1.4, s * 3.4, 0), (start + 1.4, s * 6.4, 0)], [1.7, 1.5], "glass", None, count=4, sides=9, color=(0.55, 0.9, 0.45), share=0.5)
        put(m, [(start + 1.4, s * 6, 0), (start + 1.4, s * 8.2, 0)], [1.9, 1.6], "wood", None, count=4, sides=9, share=0.6)
    band(m, start - 1.8, 2.0, 0.9, **BRASS)
    band(m, start + 5.0, 2.2, 0.8, **BRASS)
    little_skull(m, (back - 1.6, 0, 0), (-0.3, 0, 1), (-1, 0, 0.1), 2.3, None, "label")


def obituary(m):
    """Folded, sealed, and sharpened along the crease."""
    length = 40
    back, start = handle(m, length, colors="SOOTS", under="SOOTS", radius=1.8)
    m.add(plate([(start - 0.6, -2.4, 2.4), (8, -4.6, 4.4), (34, -5.0, 4.8), (40, -4.2, 0.6)], [(4, 1.3), (40, 0.4)], CUTS_LOW, 1.0, notches=((30, -1, 1.2, 1.0),)), "metal", share=1.3, colors="IRONS", rust=0.06, wet=edge_blood(16, 42, -1, 2.6))
    for side in (1, -1):
        rows = lines(*[[(13.5 + i * 2.3, -1.8), (13.5 + i * 2.3, 2.6 - (i % 3))] for i in range(3)], *[[(25.5 + i * 2.2, -1.8), (25.5 + i * 2.2, 2.4 - (i % 2))] for i in range(2)], width=0.45)
        m.add(plate([(11, -3.0, 4.5), (20, -2.8, 4.7), (31, -3.1, 4.5)], 0.4, SLAB, 1.2), "paper", (0, 0, side * 1.35), share=0.9, marks=[(rows, "SOOTS", -0.1), (lambda q: step(3.5, 4.0, q[:, 1]) + step(-2.0, -2.5, q[:, 1]) + step(12.3, 11.8, q[:, 0]) + step(29.8, 30.3, q[:, 0]), "SOOTS", -0.1)])
        m.add(ball(2.9, 2.9, 0.9, 14, 7), "lit", (21.5, 0.8, side * 1.9), sub=1, colors="VIOLETS", glow=0.16, share=0.8, heat=lambda q: 1.0 - 0.6 * spots((22.2, 1.7, 0.6, 0.6), (22.2, -0.1, 0.6, 0.6), axes=(0, 1))(q))
        ribbon(m, [(21.5, -1, side * 2.0), (20, -5, side * 2.2), (21, -9, side * 1.6)], [1.5, 1.9, 1.5], "robe", 0.5, colors="VIOLETS")
    put(m, [(start, -5.4, 0), (start, 0, 0), (start, 5.4, 0)], [1.1, 1.7, 1.1], "metal", None, count=8, sides=8, **DARK)
    knob(m, (back - 0.5, 0, 0), 2.3, "bone")


def icicle(m):
    length = 46
    back, start = handle(m, length, colors="BANDAGES", radius=1.8)
    put(m, [(start - 1, 0, 0), (10, 0.5, 0), (20, -0.3, 0.2), (32, 0.4, 0), (46, 0, 0)], [3.2, 3.5, 2.8, 1.8, 0.05], "ice", None, count=24, sides=7, share=1.3, glow=0.12, wet=tip_blood(38, 47))
    for p, q, r in (((8, 2.4, 0), (16, 4.6, 0.6), 1.7), ((9, -2.4, 0), (20, -5.0, -0.4), 1.9), ((8, 0, 2.4), (15, 0.6, 4.6), 1.5), ((8, 0, -2.4), (14, -0.6, -4.4), 1.5)):
        put(m, [(start, p[1] * 0.5, p[2] * 0.5), p, q], [r, r, 0.05], "ice", None, count=8, sides=6, share=0.6, glow=0.1)
    band(m, start - 0.6, 2.7, 1.3, colors="STEELS", rust=0.1)
    band(m, back + 0.6, 1.9, 0.8, colors="STEELS", rust=0.1)
    knob(m, (back - 1, 0, 0), (1.9, 2.3, 2.3), "ice", glow=0.1)


def vow(m, side):
    """One sword, broken along its length. side is the half."""
    length = 52
    back, start = handle(m, length, colors="CRIMSONS", under="SOOTS", radius=1.8)
    inner = lambda q: step(1.9, 0.5, q[:, 1] * side) * (q[:, 0] > start)
    jag = [(start, 0.3), (10, -0.5), (15, 0.9), (20, -0.4), (26, 0.8), (31, -0.6), (37, 0.6), (43, 0.0), (52, 0.0)]
    outer = [(start, 5.0), (8, 6.4), (11, 9.0), (14, 6.0), (34, 5.6), (44, 3.4), (52, 0.1)]
    xs = sorted({x for x, _ in jag} | {x for x, _ in outer})
    at = lambda x, line: float(np.interp(x, [p[0] for p in line], [p[1] for p in line]))
    profile = [(x, *sorted((side * at(x, jag), side * at(x, outer)))) for x in xs]
    section = ((0, 0.85), (0.1, 1.0), (0.35, 0.9), (0.65, 0.62), (0.88, 0.3), (1, 0.05))
    m.add(plate(profile, [(4, 1.9), (52, 0.35)], section if side > 0 else tuple((1 - u, k) for u, k in reversed(section)), 0.9), "metal", share=1.5, colors="SOOTS", rust=0.06,
          marks=[(lambda q: 0.6 * step(3.0, 5.2, q[:, 1] * side), "STEELS", 0.08, dict(metal=0.9, rough=0.3)), (inner, "BLOODLIGHT", -0.18, dict(glow=0.7, rough=0.3))], wet=edge_blood(34, 52, side, 1.5))
    put(m, [(start, -side * 1.6, 0), (start, side * 4, 0), (start + 1.4, side * 8.4, 0), (start + 5, side * 10, 0)], [2.0, 1.9, 1.5, 0.3], "metal", None, count=12, sides=8, **BRASS)
    m.add(ball(1.9, 1.9, 1.8, 12, 8), "lit", (start + 0.2, side * 1.2, 1.7), sub=1, colors="BLOODLIGHT", glow=0.45, share=0.6)
    band(m, back + 0.6, 2.0, 0.8, **BRASS)
    knob(m, (back - 1, 0, 0), (1.9, 2.4, 2.4), **BRASS)


def splinter(m):
    length = 44
    back, start = handle(m, length, core="bark", under="BARKS", radius=1.8, colors="BANDAGES", turns=3.5)
    raw = dict(colors="TIMBER", tint=(1.25, 1.12, 0.92))
    for points, radii, n in (([(3, 0, 0), (14, 0.8, 0), (28, 0.2, 0.4), (44, 0.6, 0)], [2.2, 3.3, 2.3, 0.05], 22), ([(3, 1, 0.4), (14, 3.4, 0.6), (30, 5.2, 0.6)], [1.6, 2.0, 0.05], 12), ([(3, -1, 0), (12, -3.2, -0.4), (23, -5.4, -0.6)], [1.6, 2.0, 0.05], 12), ([(4, 0, 1), (12, -0.6, 3.2), (20, -1.4, 4.4)], [1.3, 1.5, 0.05], 9)):
        put(m, points, radii, "wood", None, count=n, sides=7, share=0.9, wet=tip_blood(30, 44), **raw)
    put(m, [(4, 0, 0), (9, -0.4, 0), (13, 0, 0)], [2.6, 3.6, 2.4], "bark", None, count=7, sides=9)
    for x, y, z in ((16, 1.8, 2.6), (22, -1.2, 2.0), (17, -0.6, -3.0), (10, 2.6, 2.4)):
        knob(m, (x, y, z), (2.0, 1.1, 0.9), "lit", colors="SAPS", glow=0.4, share=0.6)
    long_bone(m, (back - 4.5, 0, 0), (back + 2, 0, 0), 1.5, None)


def widow_fang(m):
    """Hers came in pairs."""
    length = 46
    back, start = handle(m, length, colors="BANDAGES", core="chitin", under="SOOTS", radius=1.8)
    put(m, [(start - 1.5, 0, 0), (13, 2.4, 0), (24, 3.6, 0), (35, 2.2, 0), (46, -4, 0)], [3.6, 3.5, 2.7, 1.7, 0.05], "bone", None, count=28, sides=9, share=1.5, tint=(0.24, 0.17, 0.2),
        wet=tip_blood(34, 45))
    put(m, [(16, 6, 1.2), (27, 6.2, 1.1), (38, 2.4, 0.8)], [0.75, 0.65, 0.25], "lit", None, count=14, sides=6, colors="SAPS", glow=0.4, share=0.6)
    knob(m, (start, 0, 0), (3.4, 4.6, 3.2), "chitin")
    for s in (1, -1):
        put(m, [(start, s * 3, 0), (start + 2, s * 7, 0), (start + 7, s * 7.8, 0)], [1.6, 1.1, 0.1], "chitin", None, count=9, sides=7, share=0.7)
    for z in (1, -1):
        knob(m, (start + 0.4, 0, z * 3), (1.5, 1.5, 0.9), "lit", colors="BLOODLIGHT", glow=0.45, share=0.5)
    knob(m, (back - 1, 0, 0), (1.9, 2.4, 2.4), "chitin")


def hangnail(m):
    """A nail out of the scaffold, as long as a forearm, with some of the scaffold and the end of a rope."""
    length = 48
    back, start = handle(m, length, colors="STRAPS", core="metal", under="IRONS", radius=1.9, turns=4)
    iron = dict(colors="STEELS", rust=0.8)
    put(m, [(start - 1, 0, 0), (20, 0.5, 0), (34, -0.4, 0), (50, 0, 0)], [4.6, 4.1, 2.9, 0.05], "metal", None, count=22, sides=4, share=1.3, wet=tip_blood(32, 46), **iron)
    m.add(box(4, 17, 7, 0.35), "metal", (start - 0.4, 0, 0), sub=0, bevel=0.9, share=0.7, **iron)
    wood = plate([(-12.5, -1, 1.5), (-11, -3.4, 4), (-5, -4.4, 4.6), (5, -4.4, 4.4), (9, -4, 2), (13.5, -2.4, -1)], 3.6, SLAB, 1.2, notches=((-9, 1, 1.4, 2.4), (8, -1, 1.2, 1.6)))
    m.add(warp(wood, lambda x, y, z: (16 + y, x, z)), "wood", share=1.0, path=[(16, -14, 0), (16, 14, 0)], tint=(1.3, 1.2, 1.05), wet=lambda q: np.clip((np.abs(q[:, 1]) - 8) / 4, 0, 0.8))
    # What is left of the rope: once around the nail, and the loop behind the hand
    rope = dict(paint="rope", bone=None, sides=7, sub=0, thick=1.4)
    for x in (9.4, 23.4):
        rim(m, [(x, 5.2 * math.cos(a), 5.2 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.3, None, "rope", closed=True, count=18, thick=1.3, share=0.5)
    put(m, [(back + 2, 0, 0), (back - 2, 1.6, 0), (back - 6, 6.4, 0), (back - 13, 6.6, 0), (back - 17, 0.6, 0), (back - 13, -5.6, 0), (back - 6, -5.4, 0), (back - 2, -1, 0)], [1.5] * 3, count=32, share=0.9, **rope)
    m.add(ball(2.6, 2.9, 2.9, 10, 7), "rope", (back - 0.6, 0, 0), sub=1, share=0.5, path=[(back - 3, 0, 0), (back + 2, 0, 0)], thick=1.4)
    m.blood((40, 1, 2), 7, 0.9)


GREATSWORDS = {f"SM_Weapon_Sword{name}": (builder, 2400, True) for name, builder in dict(Doorstop=doorstop, Headstone=headstone, Weathervane=weathervane, Plough=plough, Heirloom=heirloom, Headsman=headsman, Poker=poker, Verdict=verdict, Grandfather=grandfather, Foreleg=foreleg, Toll=toll_axe).items()}
SHIELDS = {}
for _name, _blade, _shield in (("Potlid", carving_knife, pot_lid), ("Tombdoor", slate, tomb_door), ("Doorman", no_finger, doorman), ("Ram", hearse_torch, hearse), ("Platter", carving_fork, platter), ("Banner", flag_spear, lost_cause),
                               ("Cellar", ice_cleaver, cellar_lid), ("Refusal", red_blade, refusal), ("Bark", thorn_club, hollow_bark), ("EggSac", sac_fang, egg_sac), ("Gallows", gibbet_spike, trap_hatch)):
    SHIELDS[f"SM_Weapon_Shield{_name}"], SHIELDS[f"SM_Weapon_Shield{_name}_Off"] = (_blade, 1300, True), (_shield, 2400, False)
DAGGERS = {f"SM_Weapon_Dagger{name}": (builder, 1300, True) for name, builder in {"Spoons": spoon, "Letters": letter_opener, "Needles": needle, "Censer": censer, "Regret": regret, "Obituary": obituary, "Icicles": icicle, "BothSides": lambda m: vow(m, 1),
                                                                                "BothSides_Off": lambda m: vow(m, -1), "Splinters": splinter, "Widow": widow_fang, "Trapdoor": hangnail}.items()}
