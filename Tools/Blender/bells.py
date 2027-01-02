"""What the Summoner holds: one design for each bell of Items.json. armoury.py turns them into models, halves.py cuts them for the forge.

The handle is at the origin and the mouth of the bell looks along +X, where she throws the sound. At rest she holds it up beside her ear: then
+Z looks ahead, +Y to her right, and the camera looks into the mouth and sees who rings. So each bell has another outline and another tongue.
As large as her head, 50 long at most. Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from arms import BRASS, DARK, RUSTY, SLAB, STEEL, band, disc, knob, lines, nails, plate, ribbon, spots, warp
from brood import frame_at, moved, put
from heroes import wraps
from oathbound import long_bone, rim
from rpg_mesh import ball, box, cone
from sculpted import fbm, ridge, step
from staffs import IRON, chain, dead_hand, drop, flame, rod, skull, wail

GREEN = dict(colors="MOSSES", tint=(0.86, 1.22, 1.06), rust=0.35)


# Parts

def stem(m, back=-12, start=11, radius=2.2, paint="wood", waist=0.82, end=3.4, **look):
    """A turned handle: a knob behind, thin where the fingers are."""
    rod(m, [(back - 2.5, 0, 0), (back, 0, 0), (back + 3, 0, 0), (-3, 0, 0), (4, 0, 0), (start - 2, 0, 0), (start + 2, 0, 0)], [end * 0.6, end, radius * waist, radius * 1.15, radius * waist, radius, radius * 1.15], paint, count=26, sides=12, share=0.9, **look)


def bowl(m, x, long, r, at=(0, 0), wall=1.5, sides=34, lip=1.24, crown=0.50, squash=1.0, flare=0.0, paint="metal", sub=1, **look):
    """The bell itself, hollow: shoulder, waist, and a lip that is thick enough to hurt."""
    outer = [(0, x), (crown * r * 0.72, x + 0.02 * long), (crown * r * 1.08, x + 0.10 * long), (0.66 * r, x + 0.26 * long), (0.74 * r, x + 0.52 * long), (0.86 * r, x + 0.76 * long), (r, x + 0.91 * long), (lip * r + flare, x + 0.985 * long), (lip * r + flare - 0.3, x + long)]
    inner = [(r * 1.02, x + 0.985 * long), (0.84 * r - wall, x + 0.78 * long), (0.70 * r - wall, x + 0.50 * long), (0.60 * r - wall, x + 0.28 * long), (0.3 * r, x + 0.16 * long), (0, x + 0.15 * long)]
    shape = disc([*outer, *inner], sides)
    m.add(([(a, b * squash + at[0], c + at[1]) for a, b, c in shape[0]], shape[1]), paint, sub=sub, **{"share": 2.0, **look})


def hoop(m, x, radius, thick, at=(0, 0), paint="metal", squash=1.0, **look):
    rim(m, [(x, at[0] + radius * squash * math.cos(a), at[1] + radius * math.sin(a)) for a in (math.tau * i / 24 for i in range(24))], thick, None, paint, closed=True, count=40, **{"share": 0.6, **look})


def letters_of(x, height, radius, count, width=0.7):
    """Writing that runs around it and that nobody can read any more."""
    marks = []
    for i in range(count):
        a = (i + 0.5) / count
        kind, u = i % 5, 0.30 / count
        marks += [[(x - height, a - u), (x + height, a - u)], [(x - height, a + u), (x + height, a + u)][:: 1 if kind % 2 else -1]] if kind in (0, 3) else [[(x - height, a), (x + height, a)], [(x + height * (0.6 if kind == 1 else -0.5), a - u), (x + height * (0.6 if kind == 1 else -0.5), a + u)]]

    def where(q):
        turned = np.stack([q[:, 0], (np.arctan2(q[:, 2], q[:, 1]) / math.tau % 1)], axis=1)
        # Around the bell a share of the circle is as long as its girth
        scale = math.tau * radius
        best = np.zeros(len(q), np.float32)
        for (x0, a0), (x1, a1) in marks:
            u, v = turned[:, 0] - x0, (turned[:, 1] - a0) * scale
            da, db = x1 - x0, (a1 - a0) * scale
            t = np.clip((u * da + v * db) / max(da * da + db * db, 1e-6), 0, 1)
            best = np.maximum(best, step(width, width * 0.5, np.hypot(u - t * da, v - t * db)))
        return best
    return where


def mouth_blood(x, deep=9.0, side=None):
    """Blood at the lip, all around or on one side."""
    return lambda q: np.clip((q[:, 0] - x + deep) / deep, 0, 1) * (1.0 if side is None else np.clip(0.5 + (q[:, 1] * side[0] + q[:, 2] * side[1]) / 9, 0, 1))


# The common ones

def supper(m):
    """A small brass bell with good manners. The hand that used to ring it is now inside."""
    stem(m, tint=(0.95, 0.66, 0.56))
    hoop(m, 10.5, 3.0, 1.1, **BRASS)
    writing = letters_of(33, 1.6, 12, 16, 0.55)
    bowl(m, 12, 31, 13.5, carve=[(writing, -0.35)], marks=[(writing, "SOOTS", -0.1)], wet=mouth_blood(43, 7, (0.6, 0.6)), **BRASS)
    for x, r in ((20.5, 9.1), (28, 9.9), (38, 12.2)):
        hoop(m, x, r, 0.75, **BRASS)
    # It came late once, and has been on time ever since. It has brought its own fork
    look = dict(colors="DROWNED", tint=(1.2, 1.0, 0.92))
    rod(m, [(18, 0, 0), (28, 0.8, 0), (36, 0, 0)], [2.6, 3.0, 2.3], "skin", count=8, sides=9, fuse="late", sub=1, **look)
    dead_hand(m, (38, 0, 0), (1, 0, 0), (0, 0, 1), 0.92, (1.1, 1.2, 1.25, 1.2), "skin", "late", thumb=0.9, **look)
    rod(m, [(44, -11, 3.5), (45, 0, 4.2), (46, 9, 3.6)], [1.1, 1.0, 1.3], "metal", count=10, sides=7, share=0.5, colors="STEELS", rust=0.1)
    for k in (-1.5, -0.5, 0.5, 1.5):
        put(m, [(46, 9, 3.6), (46 + 1.7 * k, 11.5, 3.6), (46.2 + 1.7 * k, 18, 3.2)], [0.9, 0.75, 0.25], "metal", None, count=7, sides=6, share=0.25, colors="STEELS", rust=0.1)
    knob(m, (46, 17, 3.6), (2.6, 2.2, 2.4), "raw", share=0.3)
    # A napkin, folded by somebody who was proud of it
    m.add(ball(4.4, 5.4, 5.4, 14, 9), "robe", (12, 0, 0), sub=1, share=0.6, colors="BANDAGES")
    for s in (1, -1):
        ribbon(m, [(12, 3 * s, 4), (15, 9 * s, 7), (9, 14 * s, 6), (2, 16 * s, 4)], [3, 7, 7.5, 9], "robe", 0.7, colors="BANDAGES", wet=lambda q, s=s: np.clip((8 - q[:, 0]) / 7, 0, 1) * (s > 0))


def goat(m):
    """Folded from a sheet of iron around the one who wore it. The horns did not fit inside."""
    stem(m, -12, 10, 2.5, tint=(0.9, 0.8, 0.72), end=3.0)
    # A yoke of wood on a collar, as it hung from the neck
    m.add(warp(plate([(-13, -2.6, 2.6), (-8, -3.4, 3.4), (8, -3.4, 3.4), (13, -2.6, 2.6)], 4.6, SLAB, 1.6), lambda x, y, z: (11.5 + y - 0.02 * x * x, x, z)), "wood", share=0.9, path=[(11, -13, 0), (11, 13, 0)], tint=(1.1, 0.9, 0.8))
    squared = disc([(0, 13), (9.5, 13.2), (11.5, 15), (12.6, 24), (14.4, 34), (17.0, 44), (17.4, 46), (15.6, 45.6), (12.6, 34), (10.4, 18), (0, 17)], 32)
    def box_it(x, y, z):
        r, a = math.hypot(y, z), math.atan2(z, y)
        k = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5)
        return x + 0.9 * math.sin(3 * a), r * k * math.cos(a) * 1.08, r * k * math.sin(a) * 0.62
    m.add(warp(squared, box_it), "metal", sub=1, share=2.0, wet=mouth_blood(46, 8, (-0.6, 0.5)), **{**RUSTY, "rust": 1.1})
    for s in (1, -1):
        m.add(plate([(15, -1.5, 1.5), (43, -1.8, 1.8)], 0.8, SLAB, 3.0), "metal", (0, s * 13.6, 0), (0, 0, s * 8), sub=0, share=0.5, **RUSTY)
        for x in (18, 25, 32, 39):
            knob(m, (x, s * (10.5 + 0.13 * x), 2.4), (1.3, 1.3, 1.3), share=0.25, **IRON)
        # Horns, as wide as a door
        line = [(13, s * 9, 0), (18, s * 19, -1), (29, s * 27, 0), (41, s * 26, 2), (48, s * 19, 3), (47, s * 13.5, 4)]
        rod(m, line, [4.6, 4.4, 3.7, 2.8, 1.7, 0.2], "horn", count=34, sides=10, share=1.2, carve=[(lambda q: 0.5 + 0.5 * np.sin(1.9 * np.hypot(q[:, 0] - 30, np.abs(q[:, 1]) - 12) + 2.5 * np.arctan2(np.abs(q[:, 1]) - 12, q[:, 0] - 30) * 3), -0.45)])
    # Its eye, which has a door in it
    m.add(ball(4.0, 4.6, 2.2, 16, 9), "lit", (28, 0, 8.0), sub=1, share=0.7, colors="OCHRES", glow=0.5, marks=[(spots((28, 0, 0.9, 2.9), axes=(0, 1)), "SOOTS", -0.5)], light=lambda q: 0.05)
    for s in (1, -1):
        put(m, [(28, -5.4, 7.8), (28 + 3.9 * s, 0, 9.8), (28, 5.4, 7.8)], [0.6, 1.3, 0.6], "metal", None, count=10, sides=7, share=0.4, **IRON)
    # The tongue is what was left: a hoof
    rod(m, [(18, 0, 0), (34, 0.6, 0), (44, 0, 0)], [1.5, 1.7, 2.4], "fur", count=10, sides=8, share=0.5, colors="PELTS")
    for s in (1, -1):
        put(m, [(43, s * 1.4, 0), (48, s * 2.2, 0), (51.5, s * 1.4, 0.8)], [2.3, 2.7, 0.8], "horn", None, count=7, sides=9, share=0.4, tint=(0.5, 0.42, 0.42))


def ship(m):
    """Rung once for each of them. Then the sea wanted to know who was ringing."""
    rope = dict(paint="rope", bone=None, sides=8, sub=0, thick=1.6)
    # The handle is the rope of its tongue, knotted by somebody with time
    for k in range(3):
        put(m, [(x, 1.25 * math.cos(x * 0.55 + math.tau * k / 3), 1.25 * math.sin(x * 0.55 + math.tau * k / 3)) for x in np.linspace(-13, 11, 14)], [1.55] * 3, count=36, share=0.7, **rope)
    knob(m, (-14, 0, 0), (3.6, 3.9, 3.9), "rope", thick=1.6, path=[(-18, 0, 0), (-10, 0, 0)])
    for k in range(7):
        a = math.tau * k / 7
        put(m, [(-15, 1.5 * math.cos(a), 1.5 * math.sin(a)), (-20, 3.2 * math.cos(a), 3.2 * math.sin(a)), (-24 - (k % 3), 3.8 * math.cos(a + 0.4), 3.8 * math.sin(a + 0.4))], [1.0, 0.9, 0.5], count=6, share=0.25, **rope)
    counted = lambda q: step(0.34, 0.20, np.abs((np.arctan2(q[:, 2], q[:, 1]) / math.tau % 1 - 0.12) / 0.026 % 1 - 0.5)) * step(0.11, 0.12, np.arctan2(q[:, 2], q[:, 1]) / math.tau % 1) * step(0.40, 0.39, np.arctan2(q[:, 2], q[:, 1]) / math.tau % 1) * step(23.5, 24.5, q[:, 0]) * step(29.5, 28.5, q[:, 0])
    bowl(m, 13, 27, 15.0, lip=1.42, crown=0.66, share=2.0, carve=[(counted, -0.45)], marks=[(counted, "SOOTS", -0.1)], **GREEN)
    for x, r in ((21, 10.4), (32, 13.0)):
        hoop(m, x, r, 1.0, **GREEN)
    # Hung in a fork, as on deck
    for s in (1, -1):
        rod(m, [(10, 0, 0), (11, s * 9, 0), (17, s * 16, 0), (25, s * 17.5, 0)], [2.6, 2.3, 2.1, 1.9], "metal", count=16, sides=8, share=0.7, **{**IRON, "rust": 1.2})
        knob(m, (25, s * 16.5, 0), (2.6, 3.0, 2.6), share=0.4, **RUSTY)
    chance = random.Random(8)
    for i in range(16):
        # Barnacles
        a, x = chance.uniform(0.4, 2.9) + (math.pi if i % 4 == 0 else 0), chance.uniform(26, 39)
        r = np.interp(x, (26, 34, 39), (11.0, 13.4, 18.5))
        size = chance.uniform(1.3, 2.4)
        place = frame_at((x, r * math.cos(a), r * math.sin(a)), (-0.3, math.cos(a), math.sin(a)), (1, 0, 0), size)
        cup = disc([(0, 0.2), (1.05, 0), (0.8, 0.8), (0.55, 1.05), (0.4, 0.9), (0.3, 0.4), (0, 0.4)], 9)
        m.add(moved(place, cup), "bone", sub=1, share=0.3, colors="IVORIES")
    # Nobody knows what has moved in, but it is holding on
    for i, line in enumerate(([(24, 2, 0), (36, 5, 2), (43, 13, 6), (40, 21, 9), (30, 23, 9), (24, 18, 10), (26, 14, 11)], [(24, -2, 0), (38, -6, 4), (45, -12, 9), (41, -18, 13), (31, -17, 15), (26, -12, 14.5)], [(24, 0, -1), (40, 2, -3), (50, 7, -1), (54, 3, 3), (50, -2, 4)])):
        rod(m, line, [3.6, 3.3, 2.7, 2.1, 1.5, 0.3], "skin", count=32, sides=9, share=0.9, colors="BRUISED", tint=(1.25, 0.95, 1.1))
        for p, q in zip(line[1:-1], line[2:]):
            for t in (0.2, 0.7):
                knob(m, tuple(a + (b - a) * t for a, b in zip(p, (q[0], q[1], q[2] + 3.5))), (1.2, 1.2, 1.0), "bone", share=0.18, colors="IVORIES", sides=9)
    for y, z, long in ((9, 9, 15), (-11, 6, 11), (3, 13, 13)):
        put(m, [(30, y, z), (30 - long * 0.5, y * 1.2, z * 1.1), (30 - long, y * 1.1, z + 1)], [1.3, 2.0, 0.3], "robe", None, count=8, sides=6, flat=0.3, colors="HUNTERS", share=0.35)


def pull(m):
    """The board from the kitchen wall. All three rooms want something, and nobody lives there any more."""
    stem(m, -12, 8, 2.1, tint=(0.8, 0.66, 0.6))
    m.add(warp(plate([(-21, -3.6, 3.6), (-19, -5, 5), (19, -5, 5), (21, -3.6, 3.6)], 1.7, SLAB, 2.0, notches=((15, 1, 2.0, 2.4),)), lambda x, y, z: (13 + y, x, z)), "wood", share=1.4, path=[(13, -20, 0), (13, 20, 0)], tint=(0.9, 0.72, 0.64))
    for y, r, high in ((-14, 7.4, 15), (1, 9.4, 21), (15, 6.0, 12)):
        # A flat spring, coiled like a snail, and the bell on its free end
        x0 = 18.5
        spiral = [(x0 + 3.4 + (4.8 - 0.42 * k) * math.sin(k * 0.9), y + (4.8 - 0.42 * k) * math.cos(k * 0.9), 2.0 + 0.1 * k) for k in range(10)][::-1]
        rod(m, [*spiral, (x0 + high * 0.55, y + 4.6, 2.6), (x0 + high - 3, y + 1.2, 2.2), (x0 + high, y, 2)], [0.95, 1.05, 1.1, 1.0], "metal", count=46, sides=6, share=0.7, **{**STEEL, "rust": 0.3})
        nails(m, [(x0 + 3.4, y, 3.4)], 1.7)
        bowl(m, x0 + high - 2, r * 2.0, r, (y, 2), 1.0, 24, share=1.0, lip=1.26, **{**BRASS, "rust": 0.2 if y else 0.1}, wet=mouth_blood(x0 + high - 2 + r * 2, 5) if r > 9 else (lambda q: q[:, 0] * 0))
        knob(m, (x0 + high - 2 + r * 1.95, y + 0.8, 2), (2.0, 1.8, 1.8), share=0.3, **DARK)
    # Name plates: two of them have been scratched out
    for y, gone in ((-14, True), (0, False), (14, True)):
        scrawl = lines([(11.5, y - 3.4), (14.6, y + 3.2)], [(14.8, y - 3.2), (11.4, y + 3.0)], [(13, y - 3.6), (13, y + 3.6)], width=0.5) if gone else lines([(12.2, y - 3), (12.2, y + 3)], [(14, y - 3), (14, y + 1.4)], width=0.45)
        m.add(box(4.6, 9, 0.8, 0.1), "paper", (13, y, 2.1), sub=0, share=0.4, marks=[(scrawl, "CRIMSONS" if gone else "SOOTS", -0.1)])
    # The wire still goes somewhere
    put(m, [(8.6, -18, 0), (2, -21, 1), (-7, -19, 0), (-15, -23, 1), (-22, -20, 0)], [0.55] * 3, "metal", None, count=20, sides=5, sub=0, share=0.4, **IRON)
    knob(m, (-23, -20, 0), (3.0, 2.0, 2.0), "raw", share=0.3)


def mute(m):
    """It has been gagged, to be on the safe side. The tongue that is nailed to it is not the bell's."""
    stem(m, -12, 10, 2.3, "metal", **{**IRON, "rust": 0.4})
    # Tall, narrow and black, like those who carried it
    black = dict(colors="SOOTS", rust=0.35, tint=(1.35, 1.3, 1.5))
    face = spots((26, 4.4, 2.0, 1.9), (26, -4.4, 2.0, 1.9), axes=(0, 1))
    bowl(m, 12, 37, 11.6, lip=1.34, crown=0.62, carve=[(lambda q: face(q) * (q[:, 2] > 0), -1.3)], marks=[(lambda q: face(q) * (q[:, 2] > 0), "SOOTS", -0.6)], **black)
    for s in (1, -1):
        knob(m, (26, 4.3 * s, 7.5), (1.2, 1.2, 0.9), "lit", colors="GASLIGHTS", glow=0.8, share=0.3)
    for x, r in ((19, 8.3), (22, 8.7), (45, 13.0)):
        hoop(m, x, r, 0.85, **black)
    # The gag goes all the way around and into the mouth
    look = dict(paint="robe", colors="BANDAGES", sub=1)
    for k in range(4):
        r = 10.6 + 0.30 * k
        rim(m, [(34.4 + 2.5 * k + 0.9 * math.sin(a * 2 + k), r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 20 for i in range(20))], 1.75, None, "robe", closed=True, count=40, share=0.7, colors="BANDAGES", wet=lambda q: np.clip(1 - np.hypot(q[:, 1], q[:, 2] - 12) / 9, 0, 1))
    m.add(ball(5.0, 9.6, 9.6, 18, 11), at=(47.5, 0, 0), share=0.9, wet=lambda q: np.clip(1.1 - np.hypot(q[:, 1], q[:, 2]) / 7, 0, 1), **look)
    m.add(ball(3.0, 3.4, 2.8, 12, 8), at=(39, 12.6, 1), share=0.5, **look)
    for y, z, long in ((19, 3, 1.0), (17, -4, 0.8)):
        ribbon(m, [(39, 13, 0), (37, 17, z * 0.6), (30, y + 2, z), (24 + 5 * (1 - long), y, z * 1.4)], [2.5, 5, 5.5, 6], "robe", 0.8, colors="BANDAGES")
    # And there it is
    put(m, [(29.5, 0, 9.6), (35, 0.4, 13.4), (42, 0.8, 15.6), (50, -0.6, 14.0), (55, -1.6, 10.8)], [2.0, 3.4, 4.0, 3.5, 1.0], "raw", None, count=16, sides=10, flat=0.45, sub=1, share=0.8)
    rod(m, [(33, 0.2, 18.5), (33, 0.2, 9)], [1.15, 0.9], "metal", count=5, sides=6, share=0.3, **IRON)
    m.add(ball(2.3, 2.3, 1.0, 10, 6), "metal", (33, 0.2, 18.6), sub=0, share=0.3, **IRON)
    drop(m, (32, 2, 12.5), 14, 1.3)
    # Its own, for whoever finds the courage
    chain(m, [(12, -4, 1), (5, -11, 2), (-4, -12, 2), (-10, -11, 2)], 2.5, 0.85, **IRON)
    knob(m, (-15, -11, 2), (4.0, 3.2, 3.2), share=0.5, **{**IRON, "rust": 0.9})


# The uncommon ones

def gossip(m):
    """He knew everything about everybody, and now he has all the time in the world to tell it."""
    for i in range(6):
        # As much of the neck as one needs to hold it
        x = -13 + 4.3 * i
        m.add(ball(2.2, 2.9, 2.9, 12, 8), "bone", (x, 0, 0), sub=1, share=0.5)
        put(m, [(x, 0, -2), (x - 1.0, 0, -5.4)], [1.3, 0.5], "bone", None, count=4, sides=7, share=0.25)
        for s in (1, -1):
            put(m, [(x, 2 * s, 0), (x - 0.6, 4.6 * s, -0.6)], [1.3, 0.7], "bone", None, count=4, sides=7, share=0.25)
    wraps(m, (-9, 0, 0), (6, 0, 0), 3.2, 3.2, 4.5, None, 0.8, "robe", colors="CRIMSONS", share=0.4)
    look = dict(fuse="gossip", sub=1, tint=(1.06, 1.02, 0.94))
    # Crown down, the jaw wide open: a bell if one wants it to be
    m.add(ball(13.5, 12.0, 13.0, 20, 14), "bone", (22, 0, -1.0), share=1.6, **look)
    for s in (1, -1):
        put(m, [(27, 9.8 * s, 4), (32, 9.6 * s, 6), (35, 6.6 * s, 9.8)], [2.0, 2.3, 1.8], "bone", None, count=8, sides=9, **look)
        put(m, [(24.2, 1.6 * s, 11.5), (23.4, 5.4 * s, 11.0), (26.0, 9.0 * s, 8.0)], [1.5, 1.9, 1.4], "bone", None, count=8, sides=9, **look)
        m.press((28.2, 5.0 * s, 12.5), (4.3, 4.3, 7), 6.2, (0, 0, -1), "gossip")
        knob(m, (28.2, 5.0 * s, 6.4), (2.0, 2.0, 1.4), "lit", colors="GASLIGHTS", glow=0.9, share=0.4)
    m.press((33.4, 0, 12.0), (2.8, 1.9, 5), 3.8, (0, 0, -1), "gossip")
    m.add(ball(6.5, 7.6, 7.0, 14, 10), "bone", (34, 0, 3.0), **look)
    for i in range(8):
        u = (i - 3.5) / 3.5
        m.add(ball(1.9 if i != 2 else 1.1, 0.95, 0.9, 8, 6), "bone", (41.2 - 0.6 * abs(u), 6.1 * u, 9.0 - 4.6 * u * u), sub=1, share=0.25, colors="IVORIES")
    # The jaw hangs down in front: he has not finished his sentence
    jaw = [(26, 10.6, 0.5), (33, 10.2, -5), (42, 8.0, -9.5), (47, 3.6, -11), (47.8, 0, -11.4), (47, -3.6, -11), (42, -8.0, -9.5), (33, -10.2, -5), (26, -10.6, 0.5)]
    put(m, jaw, [1.5, 2.2, 2.5, 2.7, 2.8, 2.7, 2.5, 2.2, 1.5], "bone", None, count=34, sides=10, sub=1, share=1.0, tint=(1.06, 1.02, 0.94))
    for i in range(8):
        u = (i - 3.5) / 3.5
        m.add(ball(1.0, 0.95, 1.7, 8, 6), "bone", (46.6 - 4.4 * u * u, 6.4 * u, -8.2 + 1.2 * u * u), (0, -28, 0), sub=1, share=0.25, colors="IVORIES")
    # The tongue, long enough for three villages, and somebody has tied a knot in it. It did not help
    line = [(28, 0, -3), (36, 0.5, -3.5), (44, 1.4, -3.5), (51, 4, -1), (55, 9, 1), (53, 15, 1), (46, 18, 0), (39, 17, -1)]
    put(m, line, [3.2, 3.9, 4.2, 4.0, 3.6, 3.5, 3.4, 0.7], "raw", None, count=40, sides=11, sub=1, flat=0.62, share=1.3)
    rim(m, [(54.2 + 3.4 * math.cos(a), 11.6 + 1.6 * math.sin(a), 0.8 + 3.2 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.15, None, "rope", closed=True, count=20, thick=1.1, share=0.35)
    drop(m, (40, 17, -1), 9, 1.0)
    m.blood((36, 0, 4), 8, 0.8)


def funeral(m):
    """Half a bell, half a ribbon, half a wreath. The family will pay the rest when the will has been read."""
    stem(m, -12, 9, 2.2, tint=(0.62, 0.56, 0.56))
    # The headstock of a real one, sawn off on one side
    m.add(warp(plate([(-16, -3.4, 3.4), (-14, -4.4, 4.4), (-5, -4.4, 5.0), (5, -4.4, 5.0), (9.5, -4.0, 4.0)], 4.0, SLAB, 1.6), lambda x, y, z: (11.5 - y, x, z)), "wood", share=1.0, path=[(12, -16, 0), (12, 9, 0)], tint=(0.8, 0.7, 0.66))
    for y in (-9, 4):
        rim(m, [(12 + 5.6 * math.cos(a), y, 5.2 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 1.2, None, closed=True, count=22, share=0.4, **RUSTY)
    split = lambda q: step(0.9, 0.35, np.abs((np.arctan2(q[:, 2], q[:, 1]) / math.tau % 1 - 0.27) * 78 + 1.3 * np.sin(q[:, 0] * 0.75) + 0.6 * np.sin(q[:, 0] * 1.9)) * np.interp(q[:, 0], (20, 46), (2.6, 0.55))) * step(19, 22, q[:, 0])
    tin = dict(colors="STEELS", rust=0.65, tint=(0.95, 0.92, 0.88))
    bowl(m, 16, 30, 14.6, lip=1.30, crown=0.58, fuse="tin", carve=[(split, -1.5)], marks=[(split, "SOOTS", -0.5)], **tin)
    # A piece has fallen out at the lip
    m.press((47, 8, 17), (8, 7, 9), 6.0, (0.9, -0.1, -0.3), "tin")
    for x, r in ((24, 10.2), (37, 12.9)):
        hoop(m, x, r, 0.8, **tin)
    # Crape, for one half of it
    for k in range(3):
        rim_points = [(25 + 4.6 * k + 1.2 * math.sin(a * 3 + k), (11.0 + 1.1 * k) * math.cos(a), (11.0 + 1.1 * k) * math.sin(a)) for a in np.linspace(-2.6, 0.5, 14)]
        ribbon(m, rim_points, 5.6, "robe", 0.9, colors="SOOTS", tint=(1.5, 1.4, 1.6))
    for y, long in ((16, 24), (20, 17)):
        ribbon(m, [(30, 12, 6), (26, y, 7), (18, y + 2, 5), (30 - long, y + 1, 3)], [3, 5.5, 5, 5.5], "robe", 0.8, colors="SOOTS", tint=(1.5, 1.4, 1.6))
    # Roses of paper. There were to be twelve
    for i, (a, tone) in enumerate(((2.9, "CRIMSONS"), (2.45, "PAPERS"), (2.0, "CRIMSONS"), (1.5, "PAPERS"), (1.0, "CRIMSONS"))):
        x, y, z = 19.5 + 0.4 * i, 11.0 * math.cos(a), 11.0 * math.sin(a)
        place = frame_at((x, y, z), (-0.25, math.cos(a), math.sin(a)), (1, 0, 0), 1.0)
        for ring_, (count, far, size) in enumerate(((5, 2.5, 2.3), (3, 1.1, 1.7))):
            for k in range(count):
                b = math.tau * k / count + ring_ * 0.5
                m.add(moved(place, ([(p + 0.8 * ring_ + 1.0, q + far * math.cos(b), r + far * math.sin(b)) for p, q, r in ball(1.2, size * 0.8, size * 0.8, 9, 6)[0]], ball(1.2, size * 0.8, size * 0.8, 9, 6)[1])), "robe", sub=1, share=0.2, colors=tone if tone == "CRIMSONS" else "BANDAGES")
        put(m, [place((0.5, 2, 1)), place((1.2, 4.6, 2.4)), place((0.3, 7.0, 2.8))], [0.6, 1.5, 0.2], "robe", None, count=6, sides=6, flat=0.35, sub=0, colors="HUNTERS", share=0.2)
    # A tongue was not in the price either. It has a coffin nail
    rod(m, [(21, 0, 0), (40, 0.8, 0), (48, 0, 0)], [1.3, 1.3, 1.2], "metal", count=10, sides=4, share=0.5, **IRON)
    m.add(ball(1.4, 3.6, 3.6, 10, 6), "metal", (49, 0, 0), sub=0, share=0.4, **IRON)


# Of the bosses

def vigil(m):
    """His helm, upside down. He is still in there, and he is still looking."""
    stem(m, -12, 9, 2.3, "metal", waist=0.9, colors="CRIMSONS", rust=0.1)
    wraps(m, (-9, 0, 0), (6, 0, 0), 2.4, 2.4, 5.5, None, 0.8, "robe", colors="SOOTS", share=0.4)
    steel = dict(colors="STEELS", rust=0.3)
    # Crown at the handle, neck to the mouth: +Z is where his face is
    helm = disc([(0, 11), (4.6, 11.4), (9.4, 14), (12.6, 20), (13.6, 28), (13.4, 37), (14.6, 42), (18.0, 46), (18.3, 47.4), (16.2, 47), (12.6, 41), (11.6, 30), (9, 18), (0, 16)], 36)
    slit = lambda q: step(1.5, 0.9, np.abs(q[:, 0] - 27.0 - 0.02 * q[:, 1] ** 2)) * step(10.2, 9.4, np.abs(q[:, 1])) * (np.abs(q[:, 1]) > 1.6) * (q[:, 2] > 2)
    breath = spots(*[(33.4 + 3.0 * (k // 4), (2.8 + 2.1 * (k % 4) + 1.0 * (k // 4)) * s, 0.75, 0.75) for k in range(8) for s in (1, -1)], axes=(0, 1))
    m.add(helm, "metal", sub=1, share=2.4, carve=[(slit, -1.8), (lambda q: breath(q) * (q[:, 2] > 2), -1.0)], marks=[(slit, "BLOODLIGHT", 0.24, dict(glow=0.85, rough=0.3)), (lambda q: breath(q) * (q[:, 2] > 2), "SOOTS", -0.6)], wet=mouth_blood(47, 9, (0.5, -0.5)), **steel)
    # The cross of his order, and the nails through it
    rod(m, [(13, 0, 11.0), (20, 0, 13.6), (30, 0, 14.6), (41, 0, 14.6), (46, 0, 18.4)], [1.7, 1.9, 1.9, 1.8, 1.3], "metal", count=18, sides=8, share=0.7, **BRASS)
    for s in (1, -1):
        rod(m, [(23.4, 0.5 * s, 14.2), (23.0, 7.4 * s, 11.6), (22.4, 12.0 * s, 5.0), (22, 13.2 * s, -2)], [1.8, 1.6, 1.4, 1.0], "metal", count=14, sides=8, share=0.6, **BRASS)
        nails(m, [(23, 7 * s, 13.0), (38, 1.0 * s, 16.0)], 1.0, colors="IRONS")
    for x, r in ((15.4, 10.4), (41.5, 14.4)):
        hoop(m, x, r, 1.1, **BRASS)
    # Candles on his brow, burnt down on the side of the wind: it is long past midnight
    for a, high, seed in ((3.3, 13, 1), (-2.5, 17, 2), (-1.7, 10, 3), (0.0, 15, 4), (-0.8, 9, 5)):
        y, z = 12.8 * math.cos(a), 12.8 * math.sin(a)
        oy, oz = y * 0.28, z * 0.28
        put(m, [(18, y * 0.9, z * 0.9), (20, y + oy * 0.7, z + oz * 0.7), (22 + high * 0.5, y + oy, z + oz), (22 + high, y + oy, z + oz)], [3.0, 2.8, 2.4, 2.5], "wax", None, count=10, sides=10, sub=1, share=0.5)
        for k in range(3):
            b = a + 0.7 * (k - 1)
            put(m, [(22 + high, y + oy + 2.2 * math.cos(b), z + oz + 2.2 * math.sin(b)), (22 + high - 5 - 2 * k, y + oy + 2.7 * math.cos(b), z + oz + 2.7 * math.sin(b)), (22 + high - 9 - 2 * k, y + oy + 2.6 * math.cos(b), z + oz + 2.6 * math.sin(b))], [0.8, 0.9, 1.2], "wax", None, count=6, sides=6, sub=0, share=0.2)
        flame(m, (22.6 + high, y + oy, z + oz), 9.5, "HOTS", 0.7)
    # The tongue is his fist. It has sworn on something and did not let go
    look = dict(colors="IRONS", rust=0.45)
    rod(m, [(20, 0, 0), (36, 0, 0), (43, 0, 0)], [2.4, 3.0, 3.8], "metal", count=10, sides=10, share=0.6, **look)
    m.add(ball(5.0, 6.0, 5.2, 14, 9), "metal", (48.5, 0, 0), sub=1, share=0.7, **look)
    for i in range(4):
        y = -4.4 + 2.9 * i
        put(m, [(46, y, 4.6), (51, y, 5.6), (54, y, 2.0), (51.5, y, -1.5)], [1.5, 1.6, 1.6, 1.3], "metal", None, count=9, sides=8, share=0.3, **look)
    m.blood((50, 0, 2), 7, 0.9)


def knock(m):
    """Cut from where his heart would be. Something in it knocks back."""
    wood = dict(paint="bark", fuse="stump", sub=1, tint=(1.4, 1.32, 1.18))
    for i in range(3):
        a = math.tau * i / 3
        rod(m, [(x, math.cos(a + x * 0.12) * r, math.sin(a + x * 0.12) * r) for x, r in ((-22, 4.6), (-15, 2.6), (-6, 1.5), (4, 1.4), (12, 2.8), (17, 5.5))], [0.3, 1.9, 1.9, 1.8, 2.4, 3.2], count=18, sides=8, share=0.6, **wood)
    shell = disc([(0, 12), (6, 13), (10.4, 17), (11.6, 25), (11.2, 33), (13.4, 41), (16.8, 46), (17.0, 47.6), (14.4, 47), (10.0, 40), (7.8, 30), (6.4, 20), (0, 19)], 30)
    gnarled = lambda x, y, z: (x + 1.8 * math.sin(3 * math.atan2(z, y) + 1) * (x > 40), y * (1 + 0.10 * math.sin(4 * math.atan2(z, y) + x * 0.1)), z * (1 + 0.10 * math.sin(4 * math.atan2(z, y) + x * 0.1)))
    m.add(warp(shell, gnarled), share=2.2, **wood)
    # Roots around the mouth, like fingers around a cup
    for i in range(7):
        a = math.tau * i / 7 + 0.25
        c, s, far = math.cos(a), math.sin(a), (1.0, 0.8, 1.15)[i % 3]
        rod(m, [(36, 11 * c, 11 * s), (45, 16.5 * c, 16.5 * s), (51 + 3 * far, 20 * c * far, 20 * s * far), (59 * far ** 0.3, 15.5 * c * far, 15.5 * s * far)], [3.2, 2.9, 2.1, 0.3], count=13, sides=8, share=0.5, **wood)
    # His face, and he is asleep with one eye
    for s, open_ in ((1, True), (-1, False)):
        at = (25, 5.0 * s, 11.5)
        m.press(at, (3.9, 3.9, 5), 4.4, (0, 0, -1), "stump")
        if open_:
            knob(m, (25, 5.0 * s, 8.3), (3.0, 3.0, 1.9), "lit", colors="SAPS", glow=0.55, share=0.5, light=lambda q: -0.05)
        else:
            put(m, [(25, 1.8 * s, 9.6), (26.6, 5.0 * s, 10.2), (25, 8.2 * s, 8.6)], [1.0, 1.7, 1.0], bone=None, count=8, sides=8, share=0.3, **wood)
        put(m, [(20.8, 1.6 * s, 11.6), (20.4, 5.2 * s, 11.8), (22.4, 9.0 * s, 9.0)], [1.4, 2.1, 1.2], bone=None, count=8, sides=8, share=0.3, **wood)
    put(m, [(24, 0, 11.6), (29, 0, 14.4), (31.6, 0, 12.6)], [1.5, 2.2, 1.4], bone=None, count=7, sides=8, share=0.3, **wood)
    m.gash([(35, -6.0, 10.4), (36.8, 0, 12.0), (34.6, 6.2, 10.0)], 1.5, 2.0, only="stump")
    # The knocker hangs in him: a fist of twigs around a drop of his sap
    rod(m, [(21, 0, 0), (34, 1.4, 0), (45, 0, 0)], [2.0, 1.9, 2.4], "bark", count=12, sides=8, share=0.5, tint=(1.1, 1.0, 0.95))
    knob(m, (51, 0, 0), (5.4, 5.2, 5.2), "lit", colors="SAPS", glow=0.55, share=0.6, light=lambda q: -0.05)
    for i in range(5):
        a = math.tau * i / 5
        c, s = math.cos(a), math.sin(a)
        put(m, [(44, 1.6 * c, 1.6 * s), (48.5, 5.9 * c, 5.9 * s), (54, 5.0 * c, 5.0 * s), (57.4, 1.6 * c, 1.6 * s)], [1.7, 1.6, 1.4, 0.5], "bark", None, count=11, sides=7, share=0.35, tint=(1.1, 1.0, 0.95))
    # What grows on old men
    for x, a, size in ((18, 0.2, 5.2), (23, -0.15, 4.0), (30, 2.9, 5.6), (36, 3.25, 3.9)):
        c, s = math.cos(a), math.sin(a)
        m.add(ball(1.8, size, size, 14, 7), "robe", (x, 12.0 * c, 12.0 * s), (0, 12 * c, 0), sub=1, share=0.4, colors="EMBERS")
    for i, a in enumerate((1.1, 2.2, -0.9, -2.0)):
        y, z = 10.5 * math.cos(a), 10.5 * math.sin(a)
        put(m, [(20, y, z), (12 - 2 * i, y * 1.25, z * 1.25), (4 - 2 * i, y * 1.2, z * 1.3)], [1.1, 1.9, 0.3], "robe", None, count=9, sides=6, flat=0.35, colors="HUNTERS", share=0.35)


def cocoon(m):
    """It sways by itself, and something in it is counting. Ring it, and they will all want their breakfast."""
    # A rattle for small hands, with a leg of their mother for a handle
    rod(m, [(-20, 0, 0), (-13, 0, 0), (-4, 0.6, 0), (6, 0, 0), (14, 0, 0)], [0.5, 2.4, 2.3, 2.5, 3.6], "chitin", count=20, sides=10, share=0.8)
    knob(m, (-12, 0, 0), (3.2, 3.4, 3.4), "chitin", share=0.5)
    for i, (x, s) in enumerate(((-8, 1), (-1, -1), (5, 1), (9, -1))):
        put(m, [(x, 1.5 * s, 0), (x + 2, 4.6 * s, 0.6), (x + 5, 7.5 * s, 1)], [1.0, 0.7, 0.05], "bone", None, count=5, sides=6, sub=0, share=0.2, tint=(0.42, 0.30, 0.30))
    lumps = lambda q: step(0.45, 0.95, np.sin(q[:, 0] * 0.42 + 2.2 * np.sin(np.arctan2(q[:, 2], q[:, 1]) * 2)) * np.sin(np.arctan2(q[:, 2], q[:, 1]) * 3 + 0.7))
    sac = disc([(0, 12), (4.6, 12.6), (9.6, 17), (13.6, 25), (14.2, 33), (12.2, 41), (13.6, 46), (16.4, 49), (16.0, 50), (13, 49), (10.2, 42), (11, 32), (8, 20), (0, 18)], 32)
    m.add(sac, "silk", sub=1, share=2.2, carve=[(lumps, 0.9)], tint=(1.05, 0.98, 0.95))
    # Threads, wound by somebody with eight hands
    look = dict(paint="cloth", bone=None, colors="BANDAGES", sides=6, sub=0, share=0.45)
    for k in range(7):
        turn, lean = k * 0.9, 0.9 * (-1) ** k
        line = [(30 + 13 * lean * math.sin(a + turn) * 0.8, *(np.interp(30 + 13 * lean * math.sin(a + turn) * 0.8, (12, 17, 25, 33, 41, 46), (5.5, 10.3, 14.2, 14.9, 13.0, 14.4)) * np.array((math.cos(a), math.sin(a))))) for a in np.linspace(0, math.tau * 0.95, 22)]
        put(m, line, [0.55, 0.95, 0.55], count=44, **look)
    for a, x, long in ((0.5, 47, 13), (1.9, 46, 9), (3.0, 47, 16), (4.2, 46, 10), (5.3, 47, 12)):
        put(m, [(x, 15 * math.cos(a), 15 * math.sin(a)), (x - long * 0.4, 20 * math.cos(a), 20 * math.sin(a)), (x - long, 21 * math.cos(a + 0.1), 21 * math.sin(a + 0.1))], [0.7, 0.8, 0.5], count=9, **look)
    # Windows of the nursery
    for x, a, size in ((24, 1.2, 4.4), (31, 2.05, 3.8), (35, 0.95, 4.2), (27, 2.7, 3.2), (23, 0.3, 3.4), (36, 2.9, 3.4), (30, -1.4, 4.0)):
        r = float(np.interp(x, (12, 17, 25, 33, 41), (4.6, 9.6, 13.6, 14.2, 12.4)))
        y, z = r * math.cos(a), r * math.sin(a)
        knob(m, (x, y, z), (size, size * 0.9, size * 0.9), "lit", colors="BLOODLIGHT", glow=0.45, share=0.45, light=lambda q: -0.02)
        knob(m, (x + 0.5, y * (1 + 0.18 * size / 4), z * (1 + 0.18 * size / 4)), (1.5, 1.5, 1.5), "gore", tint=(0.2, 0.12, 0.16), share=0.25)
    # The eldest is awake: it is the tongue
    m.add(ball(6.0, 5.4, 5.4, 14, 10), "chitin", (46, 0, 0), sub=1, share=0.7)
    m.add(ball(3.6, 4.0, 3.8, 12, 8), "chitin", (52, 0, 0.6), sub=1, share=0.5)
    for s in (1, -1):
        for y, z, size in ((1.3, 3.0, 1.15), (2.9, 1.8, 0.8)):
            knob(m, (54.4, y * s, z), (size,) * 3, "lit", colors="BLOODLIGHT", glow=0.9, share=0.2)
        put(m, [(54.6, 1.3 * s, -0.6), (57.6, 1.8 * s, -1.0), (58.6, 0.5 * s, -1.6)], [0.9, 0.7, 0.05], "bone", None, count=6, sides=6, sub=0, share=0.2, tint=(0.34, 0.24, 0.24))
        for i, a in enumerate((0.15, 0.75, -0.55, -1.15)):
            c, d = s * math.cos(a), math.sin(a)
            put(m, [(47, 4.5 * c, 4.5 * d), (55 - i, 11 * c, 11 * d), (51 - i, 17.5 * c, 17.5 * d), (43 - i, 20.5 * c, 20.5 * d)], [1.5, 1.35, 1.1, 0.15], "chitin", None, count=14, sides=7, share=0.3)
    m.blood((49, 0, 5), 6, 0.6)


def drop_bell(m):
    """He rings it with his feet. He has stopped minding."""
    timber = dict(paint="wood", sub=0, bevel=0.45, tint=(1.1, 1.0, 0.92))
    rod(m, [(-15, 0, 0), (-6, 0, 0), (4, 0, 0), (11, 0, 0)], [2.7, 2.4, 2.4, 2.9], "wood", count=14, sides=10, tint=(1.1, 1.0, 0.92))
    wraps(m, (-9, 0, 0), (6, 0, 0), 2.5, 2.5, 5, None, 0.85, "robe", colors="SOOTS", share=0.4)
    # A gallows for two, with one place taken by the bell
    m.add(warp(plate([(-22, -2.8, 2.8), (-20, -3.6, 3.6), (20, -3.6, 3.6), (22, -2.8, 2.8)], 3.4, SLAB, 2.0, notches=((-12, 1, 2.0, 1.5),)), lambda x, y, z: (14 + y, x, z)), "wood", share=1.3, path=[(14, -22, 0), (14, 22, 0)], tint=(1.1, 1.0, 0.92))
    for s in (1, -1):
        place = frame_at((15, 20 * s, 0), (1, 0, 0), (0, 0, 1), 1.0)
        m.add(moved(place, plate([(0, -2.8, 2.8), (29, -2.8, 2.8), (32, -2.0, 2.0)], 2.8, SLAB, 2.0)), share=0.9, path=[(15, 20 * s, 0), (47, 20 * s, 0)], **timber)
        brace = frame_at((18, 11 * s, 0), (11, 8.5 * s, 0), (0, 0, 1), 1.0)
        m.add(moved(brace, plate([(0, -1.9, 1.9), (13.5, -1.9, 1.9)], 2.0, SLAB, 2.0)), share=0.4, path=[(18, 11 * s, 0), (29, 19 * s, 0)], **timber)
        nails(m, [(14, 20 * s, 3.8), (18.5, 20 * s, 3.2)], 1.3, colors="IRONS", rust=0.5)
    for y in (1.2, -1.2):
        rim(m, [(14 + 4.6 * math.cos(a), y, 4.6 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.15, None, "rope", closed=True, count=20, thick=1.2, share=0.35)
    iron = dict(colors="IRONS", rust=0.5)
    strokes = lambda q: lines(*[[(27, -6 + 2.4 * i), (32, -6 + 2.4 * i)] for i in range(5)], [(27.5, -7), (31.5, 5)], width=0.55)(q) * (q[:, 2] > 0)
    bowl(m, 18, 25, 11.4, lip=1.30, crown=0.56, carve=[(strokes, -0.5)], marks=[(strokes, "CRIMSONS", 0.1)], **iron)
    for x, r in ((24, 8.0), (35.5, 9.8)):
        hoop(m, x, r, 0.9, **iron)
    # The one who was hanged from the inside: trousers, and boots that are still good
    for s, swing_ in ((1, 2.2), (-1, -1.2)):
        rod(m, [(24, 2.0 * s, 0), (36, 3.0 * s, 0.8), (46, 3.8 * s + 0.4 * swing_, 1.6), (54, 4.0 * s + swing_, 0.6)], [3.2, 3.4, 3.0, 2.6], "robe", count=14, sides=10, sub=1, share=0.7, colors="SHROUDS", tint=(1.3, 1.15, 1.1))
        y = 4.1 * s + swing_
        rod(m, [(51, y - 0.1 * swing_, 0.6), (57, y, 0.4), (60.5, y, 1.0)], [3.3, 3.0, 3.4], "leather", count=8, sides=10, sub=1, fuse=f"boot{s}", share=0.5, tint=(0.9, 0.8, 0.8))
        rod(m, [(60.5, y, 0), (62.5, y + 0.3 * s, 5), (64.5, y + 0.6 * s, 10)], [3.3, 3.2, 2.2], "leather", count=8, sides=10, sub=1, fuse=f"boot{s}", share=0.5, tint=(0.9, 0.8, 0.8))
    knob(m, (65.6, 5.4, 11.4), (1.3, 1.5, 1.3), "skin", share=0.2, colors="DROWNED")
    # The trapdoor hangs open on its hinges
    door = frame_at((46, -20, 0), (0.62, -0.10, 0.62), (0, 1, 0.1), 1.0)
    m.add(moved(door, warp(plate([(0, -7, 7), (15, -7, 7)], 1.3, SLAB, 2.0, notches=((11, 1, 1.5, 2.5),)), lambda x, y, z: (x, z, y))), share=0.7, path=[door((0, 0, 0)), door((15, 0, 0))], **timber)
    for k in (-4.6, 4.6):
        m.add(moved(door, box(9, 3.4, 2.0, 0.1)), "metal", tuple(np.array(door((3.5, 0, k))) - np.array(door((0, 0, 0)))), sub=0, bevel=0.2, share=0.25, **RUSTY)
    # And the other place is free
    rope = dict(paint="rope", bone=None, sides=7, sub=0, thick=1.3, share=0.45)
    put(m, [(16, 15.5, 3.4), (24, 15.8, 4.6), (31, 15.5, 4.8)], [1.25] * 3, count=10, **rope)
    for k in range(3):
        rim(m, [(29 + 2.2 * k, 15.5 + 2.1 * math.cos(a), 4.8 + 2.1 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.1, None, "rope", closed=True, count=16, thick=1.1, share=0.25)
    rim(m, [(41.5 + 6.2 * math.cos(a), 15.5 + 4.4 * math.sin(a), 5.0) for a in (math.tau * i / 16 for i in range(16))], 1.25, None, "rope", closed=True, count=26, thick=1.3, share=0.45)
    m.blood((42, 0, 10), 8, 0.7)


BELLS = {f"SM_Weapon_Bell{name}": (builder, 3000, True) for name, builder in dict(Supper=supper, Goat=goat, Ship=ship, Pull=pull, Mute=mute, Skull=gossip, Funeral=funeral, Vigil=vigil, Root=knock, Cocoon=cocoon, Gallows=drop_bell).items()}
# Where the joint for the forge is, from the hand, and what covers it
AT = {"BellSupper": (8.0, "brass"), "BellGoat": (7.0, "rope"), "BellShip": (7.5, "iron"), "BellPull": (6.5, "brass"), "BellMute": (8.0, "iron"), "BellSkull": (8.0, "rope"), "BellFuneral": (6.5, "iron"),
      "BellVigil": (7.5, "brass"), "BellRoot": (8.5, "bone"), "BellCocoon": (9.0, "bone"), "BellGallows": (7.5, "iron")}
# The napkin and the chain go with the bell, see GOES of halves.py
GOES = {"BellSupper": dict.fromkeys((22, 23, 24), "head"), "BellMute": dict.fromkeys(range(19, 26), "head")}
