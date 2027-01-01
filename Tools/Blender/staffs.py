"""What the Mage holds: one design for each staff and wand of Items.json. armoury.py turns them into models.

They take the place of the staff that is part of his model: the grip is at the origin and +X runs up to the head. When he stands still
+Z looks ahead, +Y to his right, and the ground is 66 below the hand. So faces look along +Z and wide things spread along Y.
On screen he is 110 pixels tall, less than one for a centimetre: a head has to be as large as his own, and have a shape of its own.
Centimetres. No bpy here.
"""

import math
import random

import numpy as np

from arms import BRASS, DARK, EDGED, RUSTY, SLAB, STEEL, CUTS_HIGH, band, disc, edge_blood, knob, lines, nails, plate, spots, warp
from brood import frame_at, moved, put
from heroes import little_skull, wraps
from oathbound import long_bone, rim
from rpg_mesh import ball, box, cone, gem, lathe
from sculpted import fbm, path_points, ridge, step

AHEAD, UP = (0, 0, 1), (1, 0, 0)
IRON = dict(colors="IRONS", rust=0.8)


# Parts that many of them have

def rod(m, points, radii, paint="wood", count=None, sides=10, **look):
    return put(m, points, radii, paint, None, count=count or max(8, round(abs(points[-1][0] - points[0][0]) / 4)), sides=sides, **{"share": 0.8, **look})


def hold(m, colors, radius=2.2, low=-13, high=13, thick=0.85, turns=None):
    """Strips around the place where the hand is."""
    wraps(m, (low, 0, 0), (high, 0, 0), radius, radius, turns or (high - low) / 2.7, None, thick, "robe", colors=colors, share=0.5)


def unit(v):
    v = np.array(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def chain(m, points, link=2.7, thick=0.95, **look):
    """Links as large as a thumb. Real ones would be less than a pixel."""
    length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    line = [np.array(p) for p in path_points(points, max(3, round(length / (link * 1.55))))]
    for i, at in enumerate(line):
        way = unit(line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)])
        side = unit(np.cross(way, (0.1, 0.2, 1.0) if i % 2 else (0.1, 1.0, 0.2)))
        rim(m, [tuple(at + way * link * 1.1 * math.cos(a) + side * link * 0.66 * math.sin(a)) for a in (math.tau * k / 10 for k in range(10))], thick, None, closed=True, count=12, share=0.35, **look)


def flame(m, at, size, colors="HOTS", glow=0.9):
    x, y, z = at
    put(m, [(x, y, z), (x + 0.22 * size, y, z), (x + 0.6 * size, y + 0.07 * size, z), (x + size, y - 0.06 * size, z)], [0.13 * size, 0.29 * size, 0.17 * size, 0.01], "lit", None,
        count=12, sides=10, colors=colors, glow=glow, light=lambda q: 0.12 + 0.3 * step(x + 0.7 * size, x, q[:, 0]))


def drop(m, at, long, radius, paint="gore", **look):
    """Hangs towards the ground, thick at the end."""
    x, y, z = at
    put(m, [(x, y, z), (x - long * 0.55, y, z), (x - long * 0.85, y, z), (x - long, y, z)], [radius, radius * 0.55, radius * 0.95, radius * 0.3], paint, None, count=8, sides=7, sub=1, share=0.5, **look)


def dead_hand(m, at, way, front, size, curls, paint="skin", fuse="hand", thumb=0.5, fan=0.09, side=1, **look):
    """Palm and fingers. front is where the palm looks, curls says how far each joint of the four fingers is bent, in radians."""
    w = unit(way)
    f = unit(np.array(front, float) - w * (w @ np.array(front, float)))
    s, at = np.cross(w, f) * side, np.array(at, float)
    spot = lambda a, b, c: tuple(at + size * (w * a + s * b + f * c))
    look = dict(paint=paint, bone=None, fuse=fuse, sides=8, sub=1, **look)
    put(m, [spot(-4, 0, 0), spot(0, 0, 0)], [2.4 * size, 2.7 * size], count=4, **look)
    for b in (2.6, 0.2, -2.2):
        put(m, [spot(0, b * 0.5, 0), spot(4, b * 0.95, 0.2), spot(8, b * 1.1, 0)], [2.0 * size, 2.0 * size, 1.75 * size], count=5, **look)
    for i, curl in enumerate(curls):
        b, turn, lean = 3.5 - 2.3 * i, 0.0, fan * (1.5 - i)
        p, line = np.array([7.2, b, 0.0]), []
        for long in (4.6, 3.3, 2.5):
            line.append(spot(*p))
            turn += curl
            p = p + long * (0.94, 1.06, 1.0, 0.82)[i] * np.array([math.cos(turn), math.sin(lean), math.sin(turn)])
        line.append(spot(*p))
        put(m, line, [1.5 * size, 1.35 * size, 1.25 * size, 0.8 * size], count=12, **look)
    put(m, [spot(1, 2.4, 0.4), spot(3.6, 5.4, 0.8 + thumb), spot(6.2, 6.6 - 2.6 * thumb, 1.0 + 2.8 * thumb), spot(8.4, 6.8 - 6.0 * thumb, 1.0 + 3.6 * thumb)], [1.9 * size, 1.7 * size, 1.4 * size, 0.9 * size], count=10, **look)


def skull(m, at, forward, up, size, fuse, glow=None):
    """Clean enough to be known from far away, with holes that stay dark. Its face is turned up a little, to where the camera is."""
    look = dict(detail=0.4, tint=(1.08, 1.04, 0.96))
    little_skull(m, at, forward, up, size, None, fuse, **look)
    place = frame_at(at, forward, up, size)
    for y in (0.4, -0.4):
        m.add(moved(place, ([(a + 1.0, b + y, c - 0.1) for a, b, c in ball(0.17, 0.33, 0.38, 10, 7)[0]], ball(0.17, 0.33, 0.38, 10, 7)[1])), "gore", sub=1, share=0.35, tint=(0.10, 0.08, 0.12))
        if glow:
            m.add(moved(place, ([(a + 1.13, b + y, c - 0.1) for a, b, c in ball(0.12, 0.17, 0.19, 8, 6)[0]], ball(0.12, 0.17, 0.19, 8, 6)[1])), "lit", sub=1, share=0.3, colors=glow, glow=0.8, light=lambda q: -0.06)
    m.add(moved(place, ([(a + 1.2, b, c - 0.48) for a, b, c in ball(0.12, 0.11, 0.17, 8, 6)[0]], ball(0.12, 0.11, 0.17, 8, 6)[1])), "gore", sub=1, share=0.2, tint=(0.10, 0.08, 0.12))
    # The jaw, a little open
    put(m, [place(p) for p in ((0.1, 0.74, -0.7), (0.3, 0.68, -1.45), (0.95, 0.36, -1.82), (1.12, 0, -1.86), (0.95, -0.36, -1.82), (0.3, -0.68, -1.45), (0.1, -0.74, -0.7))], [0.16 * size, 0.2 * size, 0.24 * size, 0.2 * size, 0.16 * size], "bone", None, count=18, sides=7, share=0.5, **look)
    for i in range(6):
        b = (i - 2.5) * 0.17
        m.add(moved(place, ([(a + 1.16 - 1.0 * b * b, b + y, c - 1.16) for a, y, c in box(0.2, 0.14, 0.32, 0.2)[0]], box(0.2, 0.14, 0.32, 0.2)[1])), "bone", sub=0, bevel=0.03 * size, share=0.2, **look)


def wail(x, size, radius, count=3, middle=(0, 0)):
    """Screaming faces around something round: two eyes and a mouth, for carving and for light."""
    def where(q):
        sector = math.tau / count
        u = ((np.arctan2(q[:, 2] - middle[1], q[:, 1] - middle[0]) - math.pi / 2 + sector / 2) % sector - sector / 2) * radius / size
        v = (q[:, 0] - x) / size
        eyes = np.hypot((np.abs(u) - 0.45) / 0.27, (v - 0.4 + 0.25 * (np.abs(u) - 0.45)) / 0.33)
        mouth = np.hypot(u / 0.32, (v + 0.52) / 0.46)
        return step(1.15, 0.8, np.minimum(eyes, mouth))
    return where


# Staffs: as long as the one of his model

def twig(m):
    """A stick, and a slime that has agreed to pretend."""
    bark = dict(paint="bark", fuse="twig", sides=9, sub=1)
    rod(m, [(-62, 2, 0), (-40, -3, 1), (-18, 2, -0.5), (0, 0, 0), (16, -1.6, 0), (30, 1.8, 0), (40, 0, 0)], [1.3, 2.5, 2.3, 2.2, 2.6, 3.2, 4.2], **bark)
    for points, radii in (([(38, 0, 0), (48, 11, 0), (60, 18, 1), (74, 16, 2)], [3.6, 3.1, 2.5, 0.4]), ([(58, 17, 1), (64, 25, 0), (66, 31, -1)], [2.3, 1.7, 0.3]),
                          ([(38, 0, 0), (46, -11, 0), (60, -16, 0), (78, -25, -1)], [3.6, 3.2, 2.6, 0.4]), ([(58, -15, 0), (62, -24, 2), (60, -32, 3)], [2.2, 1.6, 0.3]),
                          ([(17, -1, 0), (26, -10, 1), (34, -12, 2)], [2.3, 1.8, 0.3]), ([(-26, 1, 0), (-20, 7, 1), (-13, 9, 1)], [2.0, 1.5, 0.3])):
        rod(m, points, radii, count=12, **bark)
    hold(m, "HUNTERS", 2.3, -9, 9)
    slime = dict(paint="lit", fuse="slime", colors="SAPS", glow=0.26, sides=10)
    mouth = lines([(50, -4), (48.6, -1.5), (49.6, 1.5), (48.4, 4)], width=1.1)
    m.add(ball(10.5, 12.5, 9.5, 16, 11), at=(54, 0, 2), sub=1, share=1.3, marks=[(lambda q: mouth(q) * (q[:, 2] > 3), "SOOTS", -0.3)], **{k: v for k, v in slime.items() if k != "sides"})
    for y, z, low, r in ((4, 5, 30, 2.6), (-5, 3, 36, 2.0), (1, -5, 33, 2.4)):
        put(m, [(50, y, z), (43, y * 1.05, z * 1.05), (low + 5, y, z * 0.9), (low, y, z * 0.9)], [4.5, 2.2, 1.7, r], bone=None, count=10, **slime)
    for y, r in ((5, 3.5), (-4.6, 2.8)):
        m.add(ball(r, r, r * 0.9, 12, 9), "eye", (58, y, 9.6), sub=1, color=(0.95, 0.95, 0.78), glow=0.15, share=0.7, marks=[(spots((57.4, y * 0.9, r * 0.45, r * 0.42), axes=(0, 1)), "SOOTS", -0.5)])
    for x, y, turn in ((67, 30, 40), (72, 13, -30), (61, -33, 120), (76, -22, -25), (34, -13, 70)):
        m.add(ball(4.8, 2.5, 0.8, 10, 6), "robe", (x, y, 1.5), (0, 20, turn), sub=1, share=0.5, colors="HUNTERS", light=lambda q: 0.15)


def butcher(m):
    """A shepherd's crook with a cleaver nailed to it. The bell is what is left of the herd."""
    rod(m, [(-62, 0, 0), (-30, 0.8, 0), (0, 0, 0), (30, -0.6, 0), (48, 1, 0), (62, -1, 0), (71, -12, 0), (69, -25, 0), (58, -32, 0), (47, -28, 0), (45, -20, 0)],
        [2.4, 2.4, 2.3, 2.9, 3.4, 3.7, 3.8, 3.7, 3.4, 3.0, 2.2], count=52, share=1.3)
    knob(m, (46, -19, 0), (3.2, 3.2, 3.2), "wood")
    hold(m, "BANDAGES")
    hole = spots((38.5, 21, 2.0, 2.0), axes=(0, 1))
    m.add(plate([(16, -4, 20), (18, -4.6, 26), (40, -4.6, 28), (43, -4, 24)], 2.1, CUTS_HIGH, 1.6, notches=((26, 1, 2.2, 2.6), (34, 1, 1.4, 1.5))), "metal", (0, 0, 3.0), share=1.7, colors="STEELS", rust=0.35,
          carve=[(hole, -1.4)], marks=[(hole, "SOOTS", -0.5)], wet=edge_blood(18, 42, 1, 19))
    for x in (20, 38):
        m.add(box(5, 12, 1.6, 0.2), "metal", (x, 0.5, 5.4), sub=0, bevel=0.4, share=0.5, **RUSTY)
        nails(m, [(x, -3, 6.4), (x, 4.4, 6.4)], 1.5, colors="IRONS", rust=0.2)
        band(m, x, 3.3, 1.3, **RUSTY)
    m.add(disc([(0, 59), (2.6, 58.6), (5.2, 55), (6.4, 49), (9.4, 43), (9.0, 42), (0, 45)], 18), "metal", (0, -13, 0), sub=1, share=1.1, **{**BRASS, "rust": 0.3}, wet=lambda q: np.clip((50 - q[:, 0]) / 10, 0, 1))
    rim(m, [(63 + 4 * math.cos(a), -13, 3.4 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.1, None, closed=True, count=16, share=0.4, **BRASS)
    knob(m, (41.5, -13, 0), 2.4, **DARK)
    # Wool
    for i, (x, y, z, r) in enumerate(((14, 3, 2, 4.4), (11, -2, 3, 3.8), (16, -3, -3, 4.0), (15, 8, 3, 3.2))):
        m.add(ball(r, r, r * 0.9, 10, 7), "fur", (x, y, z), fuse="wool", sub=1, share=0.6, colors="BANDAGES", wet=lambda q: 0.9 * step(0, 5, q[:, 1]))
    drop(m, (24, 27, 3.2), 13, 1.5)
    drop(m, (19, 22, 3.2), 9, 1.3)


def drumstick(m):
    """It was a leg. Somebody had begun to eat it when it froze."""
    rod(m, [(-58, 0, 0), (-50, 0, 0), (-30, 0, 0), (0, 0, 0), (22, 0, 0)], [4.0, 3.4, 2.4, 2.2, 3.2], "bone", fuse="shin", sides=10)
    for y in (4.2, -4.2):
        m.add(ball(5.0, 4.6, 4.6, 12, 8), "bone", (-59, y, 0), fuse="shin", sub=1)
    hold(m, "COBALTS")
    frost = lambda q: 0.95 * step(0.02, 0.30, fbm(q, 9, 3, 611) + 0.012 * (q[:, 0] - 42))
    meat = dict(fuse="leg", sub=1, sides=14, marks=[(frost, "ICES", 0.24, dict(rough=0.25))])
    rod(m, [(14, 0, 0), (20, 0, 0), (30, 0, 0), (38, 1, 0)], [3.2, 6.5, 11.5, 14], "hide", colors="LIVID", count=9, **meat)
    rod(m, [(36, 1, 0), (46, 1, 0), (55, 0, 0), (62, 0, 0)], [13.6, 14, 10.5, 4], "flesh", count=9, **meat)
    m.press((45, 17, 5), (9, 9, 9), 8, (0, -1, -0.3), "leg")
    m.press((52, 15, 4), (6, 7, 7), 5, (-0.4, -1, -0.2), "leg")
    long_bone(m, (54, 1, 1), (66, 3, 2), 3.0, None)
    shard = lambda root, tip, r: put(m, [root, tuple(a + (b - a) * 0.45 for a, b in zip(root, tip)), tip], [r, r * 0.86, 0.05], "ice", None, count=7, sides=6, sub=0, share=0.7, glow=0.13)
    for root, tip, r in (((52, -3, 0), (88, -7, 0), 5.6), ((50, 8, 0), (82, 15, 2), 4.6), ((46, -10, 0), (74, -29, -2), 5.2), ((40, -12, 2), (52, -33, 3), 4.2), ((48, 9, -4), (66, 30, -4), 4.6), ((48, 0, 8), (68, 3, 22), 4.4), ((46, -2, -8), (66, -6, -22), 4.4)):
        shard(root, tip, r)
    for y, z, long in ((9, 5, 17), (-9, 4, 21), (3, 10, 15), (-3, -10, 18), (-12, -2, 12)):
        shard((31, y, z), (31 - long, y * 1.05, z * 1.05), 2.5)


def broom(m):
    """It still sweeps. Somebody has been swept."""
    rod(m, [(-62, 0, 0), (-30, -0.8, 0), (0, 0, 0), (40, 0.6, 0)], [2.1, 2.4, 2.2, 2.8])
    knob(m, (-62, 0, 0), (3, 3, 3), "wood")
    hold(m, "CRIMSONS")
    chance = random.Random(8)
    soaked = lambda q: np.clip((q[:, 0] - 62 - 5 * np.abs(np.sin(q[:, 1]))) / 6, 0, 1)
    straw = dict(paint="fur", bone=None, colors="OCHRES", sides=7)
    put(m, [(30, 0, 0), (37, 0, 0), (47, 0, 0), (58, 0, 0)], [3.5, 6.6, 8.6, 7.0], count=8, sub=1, share=1.0, **{**straw, "sides": 12})
    for i in range(30):
        y = (i - 14.5) / 14.5
        z, top = (5.5 if i % 2 else -5.5) * (1 - 0.5 * y * y), 72 - 9 * y * y + chance.uniform(-5, 4)
        put(m, [(31, y * 4, z * 0.5), (40, y * 9, z * 0.9), (54, y * 17, z), (top, y * 22 + chance.uniform(-2, 2), z + chance.uniform(-2, 2))], [1.3, 1.9, 2.3, 0.5], count=9, sub=0, share=0.55, wet=soaked, **straw)
    for x, wide in ((35, 7.4), (39, 9.2), (43, 10.8)):
        rim(m, [(x, wide * math.cos(a), 7.0 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 1.35, None, "robe", closed=True, count=28, colors="CRIMSONS", share=0.7)
    # What lay on the floor
    dead_hand(m, (64, 4, 6), (1, 0.14, 0.12), AHEAD, 1.5, (0.34, 0.16, 0.3, 0.55), colors="SALLOW", thumb=0.15, fan=0.16, share=1.3, wet=lambda q: np.clip((66 - q[:, 0]) / 5, 0, 1))
    m.add(ball(3.9, 3.9, 3.9, 14, 10), "wax", (59, -10, 8.5), sub=1, share=0.8, marks=[(spots((59.6, -10.2, 1.9, 1.9), axes=(0, 1)), "HUNTERS", 0.1), (spots((59.6, -10.2, 0.9, 0.9), axes=(0, 1)), "SOOTS", -0.5)], wet=lambda q: np.clip((57.5 - q[:, 0]) / 2, 0, 1))
    put(m, [(57, -12, 7), (51, -14, 8), (47, -11, 8.4)], [1.1, 0.9, 0.4], "raw", None, count=8, sides=6, share=0.4)
    for p, q in (((52, 12, 7), (46, 17, 7.5)), ((49, -2, 8), (43, 2, 9))):
        put(m, [p, tuple((a + b) / 2 + (0.8 if k == 2 else 0) for k, (a, b) in enumerate(zip(p, q))), q], [1.5, 1.6, 1.3], "skin", None, count=6, sides=7, colors="SALLOW", share=0.4, wet=lambda q: q[:, 0] * 0 + 0.3)


def spine(m):
    """All of it, up to the head, which has not been told."""
    way = lambda x: 5.0 * math.sin(x * 0.055)
    rod(m, [(x, way(x), 0) for x in range(-62, 51, 8)], [1.5, 1.9, 2.1, 2.1], "raw", count=30)
    hold(m, "SHROUDS", 2.5, -8, 8, 1.0)
    for x in range(-58, 50, 8):
        if abs(x) < 9:
            continue
        y, s = way(x), 0.82 + 0.0042 * (x + 58)
        put(m, [(x - 2.6, y, 0), (x - 1.0, y, 0), (x + 1.0, y, 0), (x + 2.6, y, 0)], [4.1 * s, 3.5 * s, 3.5 * s, 4.1 * s], "bone", None, count=6, sides=10, share=0.7)
        for side in (1, -1):
            put(m, [(x, y + side * 2, -1), (x - 1.0, y + side * 6 * s, -2), (x - 2.5, y + side * 9 * s, -2)], [1.9, 1.5, 0.9], "bone", None, count=5, sides=6, share=0.4)
        put(m, [(x, y, -2), (x - 3.5, y, -9 * s)], [1.9, 0.9], "bone", None, count=4, sides=6, share=0.35)
    # Ribs that did not come off
    for x, wide in ((21, 15), (29, 19), (37, 17)):
        for side in (1, -1):
            short = 0.55 if (x, side) == (29, -1) else 1.0
            line = [(x, way(x) + side * 2, -2), (x + 6, side * wide * 0.72, -4), (x + 5, side * wide, 4), (x - 2, side * wide * 0.72, 12), (x - 5, side * wide * 0.3, 14)]
            put(m, line if short == 1.0 else line[:3], [2.0, 2.1, 1.9, 1.7, 0.9], "bone", None, count=16, sides=7, share=0.7)
    m.add(ball(6.4, 5.2, 4.8, 14, 10), "lit", (30, way(30), 6), sub=1, colors="DUSKLIGHT", glow=0.75, share=0.7, light=lambda q: 0.18)
    top = way(50)
    skull(m, (61, top, 2), (0.6, 0.1, 1.0), (1, 0, -0.6), 10.4, "skull", "DUSKLIGHT")
    m.blood((46, 2, 4), 9, 0.9)


def lantern(m):
    """The tenants look out. Three of them, and the bars are theirs to hold."""
    rod(m, [(-63, 1, 0), (-32, -1.5, 0), (0, 0, 0), (34, 4, 0), (58, 6, 0), (73, 1, 0), (77, -10, 0), (73, -18, 0)], [2.0, 2.5, 2.3, 2.8, 3.0, 2.9, 2.4, 1.5], count=36)
    rod(m, [(50, 5, 0), (62, -2, 0), (74, -6, 0)], [1.5, 1.4, 1.3], "metal", count=9, sides=7, **IRON)
    hold(m, "GASLIGHTS")
    for x in (-58, 20, 50):
        band(m, x, 3.5 if x < 40 else 4.0, 1.3, **BRASS)
    y = -17
    at = (0, y, 0)
    rim(m, [(70 + 3.6 * math.cos(a), y + 3.2 * math.sin(a), 0) for a in (math.tau * i / 12 for i in range(12))], 1.2, None, closed=True, count=18, share=0.4, **BRASS)
    m.add(disc([(0, 67), (2.4, 66), (4.2, 62), (8, 58.5), (14.5, 54), (15.2, 51.5), (13, 51), (0, 52)], 8), "metal", at, sub=0, bevel=0.5, share=1.3, **{**BRASS, "rust": 0.35})
    m.add(disc([(0, 28.5), (12, 28.5), (14.4, 26), (13.4, 22.5), (8, 20), (4, 17), (0, 14)], 8), "metal", at, sub=0, bevel=0.5, share=1.2, **{**BRASS, "rust": 0.35})
    faces = wail(39.5, 7.8, 10.5, 3, (y, 0))
    m.add(disc([(0, 27), (9.6, 28), (11, 34), (11, 45), (9.6, 51), (0, 52)], 24), "lit", at, sub=1, share=1.3, colors="GASLIGHTS", glow=0.75, carve=[(faces, -1.6)], light=lambda q: 0.2, heat=lambda q: 1.0 - 0.92 * faces(q))
    for i in range(6):
        a = math.tau * i / 6
        c, s = math.cos(a) * 12.8, math.sin(a) * 12.8
        put(m, [(27, y + c, s), (40, y + c * 1.06, s * 1.06), (53, y + c, s)], [1.25, 1.1, 1.25], "metal", None, count=7, sides=6, share=0.5, **IRON)
        if i in (1, 2, 4):
            for k in range(4):
                x, side = 41 - k * 2.5 + i, (c * 0.10, s * 0.10)
                put(m, [(x, y + c * 0.86 - side[1] * 1.6, s * 0.86 + side[0] * 1.6), (x, y + c * 1.18 - side[1], s * 1.18 + side[0]), (x - 0.4, y + c * 1.18 + side[1] * 1.6, s * 1.18 - side[0] * 1.6), (x - 0.6, y + c * 0.96 + side[1] * 2.4, s * 0.96 - side[0] * 2.4)], [0.95, 1.1, 1.05, 0.7], "bone", None, count=8, sides=6, share=0.25)


def meat_hook(m):
    """Service with a smile."""
    rod(m, [(-60, 0, 0), (-25, 0.6, 0), (0, 0, 0), (26, 0, 0)], [2.7, 2.6, 2.5, 3.2])
    hold(m, "CRIMSONS", 2.5)
    knob(m, (-61, 0, 0), (3.2, 4, 4), **RUSTY)
    for x in (18, 27):
        band(m, x, 3.9, 1.7, **RUSTY)
    put(m, [(24, 0, 0), (40, 0, 0), (54, 5, 0), (67, 3, 0), (76, -8, 0), (74, -22, 0), (62, -30, 0), (50, -27, 0), (45, -17, 0), (50, -9, 0)], [3.4, 3.6, 4.0, 4.3, 4.5, 4.4, 4.0, 3.2, 2.2, 0.05], "metal", None, count=46, sides=9, share=1.4,
        wet=lambda q: np.clip((-14 - q[:, 1]) / 8, 0, 1), **{**STEEL, "rust": 0.3})
    # Today's special
    grin = lines([(41, -38), (34, -34), (31.5, -27), (34, -20), (41, -16)], width=3.6)
    mouth = lambda q: grin(q) * (q[:, 2] > 2)
    cut = dict(paint="raw", fuse="cut", sides=14, sub=1, share=1.2, marks=[(mouth, "GORE", -0.3, dict(rough=0.1))], carve=[(mouth, -1.6)])
    rod(m, [(56, -28, 0), (46, -28, 0), (36, -27, 0), (25, -26, 0), (17, -24, 0)], [4.5, 11, 13.5, 11, 4], count=12, **cut)
    for i in range(7):
        t = (i - 3) / 3
        x, y = 32.6 + 7.4 * t * t, -27 + 9.6 * t
        for up in (1.9, -1.5):
            m.add(box(3.0, 2.5, 2.2, 0.25), "bone", (x + up, y, 12.6 - 3.2 * t * t), (0, 0, -24 * t), sub=0, bevel=0.5, share=0.25, tint=(1.05, 1.0, 0.9))
    for s in (1, -1):
        knob(m, (45, -27 + 5 * s, 10.5), (1.5, 2.2, 1.2), "gore", share=0.3)
    put(m, [(48, -38, 2), (36, -41.4, 1), (24, -37, 1)], [1.6, 2.9, 1.2], "wax", None, count=9, sides=7, share=0.5, tint=(1.0, 0.86, 0.68), wet=lambda q: q[:, 0] * 0 + 0.25)
    drop(m, (19, -25, 1), 17, 2.0)
    drop(m, (24, -31, 2), 12, 1.6)
    chain(m, [(27, 3, 2), (17, 13, 3), (27, 19, 2), (42, 12, 0), (56, 7, 0)], **RUSTY)


def rotroot(m):
    """Legendary, and it never stops crying."""
    wood = dict(paint="bark", fuse="bough", sub=1, tint=(1.45, 1.38, 1.25))
    for i in range(3):
        a = math.tau * i / 3
        line = [(x, math.cos(a + x * 0.07) * r, math.sin(a + x * 0.07) * r) for x, r in ((-64, 5.5), (-54, 2.6), (-36, 1.8), (-18, 1.5), (0, 1.1), (18, 1.7), (32, 3.4), (42, 6))]
        rod(m, line, [0.4, 2.1, 2.1, 1.9, 1.8, 2.3, 3.2, 4.4], sides=8, share=1.0, **wood)
    m.add(ball(14, 11, 9.5, 18, 12), at=(47, 0, 0), share=1.3, **wood)
    put(m, [(57, -8.5, 6), (55, -4.6, 10), (52, 0, 9.5), (55, 4.6, 10), (57, 8.5, 6)], [1.6, 2.4, 2.0, 2.4, 1.6], bone=None, count=12, sides=8, **wood)
    put(m, [(53, 0, 9), (47, 0, 11.4), (44, 0, 10)], [1.6, 2.2, 1.4], bone=None, count=6, sides=7, **wood)
    for s in (1, -1):
        m.press((50, s * 5.0, 11), (4.8, 4.5, 6), 5.0, (0, 0, -1), "bough")
        m.add(ball(3.9, 3.7, 2.4, 12, 8), "lit", (50, s * 5.0, 7.4), sub=1, colors="SAPS", glow=0.9, share=0.5, light=lambda q: 0.25)
        put(m, [(48.5, s * 4.8, 8.4), (42, s * 6.4, 9.4), (33, s * 5.4, 6.8), (22, s * 3.6, 4.6), (19, s * 3.4, 4.2)], [1.3, 1.5, 1.2, 1.1, 1.9], "lit", None, count=16, sides=7, colors="SAPS", glow=0.6, share=0.6, light=lambda q: 0.15)
    m.press((38, 0, 11), (7.2, 4.6, 7), 6, (0, 0, -1), "bough")
    m.add(ball(5.4, 3.2, 2.0, 12, 8), "gore", (38, 0, 5.4), sub=1, share=0.4, tint=(0.12, 0.14, 0.1))
    # Arms that hang like those of a willow
    hanging = []
    for line, radii in (([(52, 7, 0), (66, 15, 0), (74, 24, 1), (66, 32, 2), (54, 32, 2)], [4.6, 3.6, 2.8, 2.0, 0.3]), ([(52, -7, 0), (68, -12, -2), (78, -22, -2), (72, -33, 0), (60, -35, 1)], [4.6, 3.8, 2.9, 2.0, 0.3]),
                        ([(56, 2, -3), (72, 4, -4), (84, -3, -3), (88, -12, 0)], [4.4, 3.4, 2.3, 0.3]), ([(50, 8, -4), (58, 20, -10), (52, 27, -14), (42, 26, -14)], [3.6, 2.7, 1.9, 0.3]), ([(50, -8, 3), (56, -19, 10), (49, -25, 13), (40, -24, 12)], [3.6, 2.6, 1.8, 0.3])):
        rod(m, line, radii, count=16, sides=8, **wood)
        hanging += line[2:4]
    chance = random.Random(6)
    for i, (x, y, z) in enumerate(hanging):
        long = chance.uniform(13, 25)
        put(m, [(x, y, z), (x - long * 0.5, y + chance.uniform(-1.5, 1.5), z + 1), (x - long, y, z)], [1.5, 1.1, 0.8], "robe", None, count=7, sides=6, colors="HUNTERS", share=0.35)
        if i % 2:
            knob(m, (x - long - 1, y, z), (2.5, 1.7, 1.7), "lit", colors="SAPS", glow=0.8, share=0.3, light=lambda q: 0.2)


def femur(m):
    """A leg with a crown on. It has not noticed the difference."""
    fire = lambda q: step(0.80, 0.90, ridge(q * np.array([0.5, 1, 1], np.float32), 11, 621, 1)) * step(13, 20, np.abs(q[:, 0]))
    warm = lambda q: 0.7 * step(0.62, 0.82, ridge(q * np.array([0.5, 1, 1], np.float32), 11, 621, 1)) * step(13, 20, np.abs(q[:, 0]))
    leg = dict(paint="bone", fuse="femur", sub=1, carve=[(fire, -0.9)], marks=[(warm, "SOOTS", 0.1), (fire, "HOTS", 0.30, dict(glow=0.95, rough=0.3))])
    rod(m, [(-60, 0, 0), (-48, 0, 0), (-28, 0.8, 0), (0, 0, 0), (24, -0.6, 0), (40, 0, 0), (52, 2, 0)], [6, 4.6, 3.2, 2.6, 3.8, 5.4, 7.4], sides=12, share=1.3, **leg)
    for y in (5.2, -5.2):
        m.add(ball(6.4, 5.4, 6.4, 12, 9), at=(-59, y, 0), **leg)
    rod(m, [(46, 0, 0), (55, -8, 0), (60, -14, 0)], [7.0, 6.2, 6.6], sides=12, count=8, **leg)
    m.add(ball(11.5, 11.5, 11, 18, 13), at=(63, -17, 0), share=1.2, **leg)
    m.add(ball(10, 7.4, 8, 14, 10), at=(56, 9, 0), **leg)
    m.add(ball(4, 4, 4, 10, 7), at=(40, -6, 1), **leg)
    hold(m, "EMBERS", 2.7, -11, 11, 1.0)
    # The crown, where it thinks that its head is
    place = frame_at((66, -18.5, 0), (0, 0, 1), (1, -0.3, 0), 1.0)
    gold = dict(colors="GILDED", rust=0.0)
    for z, thick in ((3.4, 1.9), (8.2, 1.3)):
        rim(m, [place((11.0 * math.cos(a), 11.0 * math.sin(a), z)) for a in (math.tau * i / 20 for i in range(20))], thick, None, closed=True, count=32, share=0.9, **gold)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        c, s, tall = 11.2 * math.cos(a), 11.2 * math.sin(a), 20 if i % 2 else 15
        put(m, [place((c, s, 2)), place((c * 1.03, s * 1.03, 9)), place((c * 1.22, s * 1.22, tall))], [2.9, 2.5, 0.2], "metal", None, count=7, sides=6, share=0.5, **gold)
        if i % 2 == 0:
            m.add(ball(1.7, 1.7, 1.7, 8, 6), "lit", place((12.4 * math.cos(a), 12.4 * math.sin(a), 5.6)), sub=1, colors="BLOODLIGHT", glow=0.4, share=0.25)
    # The collar he put on others
    band(m, 29, 5.0, 2.1, **DARK)
    for i in range(6):
        a = math.tau * i / 6
        c, s = math.cos(a), math.sin(a)
        put(m, [(29, 4.5 * c, 4.5 * s), (29, 8 * c, 8 * s), (30, 14 * c, 14 * s)], [2.5, 1.9, 0.05], "metal", None, count=6, sides=6, share=0.4, **STEEL)
    for i, (a, b, c) in enumerate((((-54, 4, 3), (-42, 7, 4), (-33, 4, 3)), ((-55, -6, 2), (-44, -6.4, 3), (-37, -3, 2)), ((46, 8, 6), (36, 9, 6), (27, 6, 6)))):
        put(m, [a, b, c], [2.6, 1.9, 0.4], "raw", None, count=9, sides=7, share=0.5)
    m.blood((-56, 2, 4), 12, 0.9)
    m.blood((54, 8, 6), 9, 0.7)


def distaff(m):
    """One of her own legs, and the last thing she had spun. It is not wool."""
    shell = dict(paint="chitin", sub=1, colors="SOOTS")
    rod(m, [(-66, -2, 0), (-50, 0, 0), (-32, 3, 0), (0, 0, 0), (20, -2, 0), (37, 0, 0)], [0.3, 1.9, 2.9, 2.3, 3.0, 3.4], count=26, share=1.0, **shell)
    for x, y, r in ((-32, 3, 4.0), (20, -2, 4.4)):
        knob(m, (x, y, 0), (r * 1.1, r, r), "chitin", colors="SOOTS")
    for x, s in ((-46, 1), (-38, -1), (-24, 1), (14, -1), (26, 1), (30, -1)):
        put(m, [(x, s * 2, 0), (x + 4, s * 7, 1)], [1.2, 0.1], "chitin", None, colors="SOOTS", count=4, sides=5, share=0.25)
    hold(m, "BANDAGES")
    wound = lambda q: 0.5 + 0.5 * np.sin(1.45 * q[:, 0] + 2.2 * np.sin(np.arctan2(q[:, 2], q[:, 1]) + 0.3 * np.floor(q[:, 0] / 9)))
    stain = lambda q: 0.9 * step(0.12, 0.36, fbm(q, 9, 3, 631) + 0.3 * step(13, 4, np.hypot(q[:, 0] - 46, q[:, 1])) * (q[:, 2] > 0))
    torn = lambda q: step(1.1, 0.85, np.hypot((q[:, 0] - 54) / 11.5, q[:, 1] / 10.5)) * (q[:, 2] > 0)
    m.add(disc([(0, 33), (6, 34), (12.5, 40), (15.5, 49), (14.5, 60), (9.5, 70), (4, 77), (0, 79)], 26), "silk", sub=1, share=1.5, group="silk", carve=[(wound, 1.1)], marks=[(stain, "GORE", 0.06, dict(rough=0.25)), (torn, "GORE", -0.2, dict(rough=0.2))], light=lambda q: 0.12)
    m.press((54, 0, 17), (13.5, 12.5, 12), 8, (0, 0, -1), "silk")
    # Dinner looks out
    skull(m, (55, 0, 11.5), (0.4, 0.1, 1), (1, 0, -0.4), 8.4, "dinner")
    for s in (1, -1):
        for k in range(3):
            put(m, [(42 - k * 2.2, s * (6 + k * 0.4), 12), (43.5 - k * 2.2, s * 4.6, 16), (40.5 - k * 2.2, s * 2.6, 16.4)], [1.1, 1.1, 0.7], "bone", None, count=7, sides=6, share=0.25)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        c, s, high = math.cos(a), math.sin(a), 1 if i % 2 else 0.9
        put(m, [(34, 3 * c, 3 * s), (36, 15 * c, 13 * s), (48, 25 * c, 21 * s), (64 * high, 22 * c, 19 * s), (78 * high, 9 * c, 8 * s)], [2.9, 2.5, 3.1, 1.9, 0.1], count=18, sides=8, bone=None, share=0.9, **shell)
        knob(m, (48, 25 * c, 21 * s), 3.4, "chitin", share=0.4, colors="SOOTS")
    for y, r in ((0, 2.6), (4.6, 2.0), (-4.6, 2.0)):
        knob(m, (33.5, y, 6.4), r, "lit", colors="BLOODLIGHT", glow=0.9, share=0.35, light=lambda q: 0.2)
    # And one for later
    put(m, [(46, 24, 2), (36, 25, 3), (29, 24, 3)], [0.7, 0.7, 0.7], "cloth", None, count=7, sides=5, sub=0, colors="BANDAGES", share=0.3)
    m.add(disc([(0, 30), (2.6, 28), (5, 22), (4.4, 14), (2, 9), (0, 8)], 14), "silk", (0, 24, 3), sub=1, share=0.6, carve=[(wound, 0.7)], wet=lambda q: np.clip((16 - q[:, 0]) / 6, 0, 1))


def gallows(m):
    """A beam, a brace and a rope: nobody has to ask. He cut a notch for each."""
    count = lines(*[[(24 + i * 2.6, -2), (24 + i * 2.6, 2)] for i in range(4)], [(22.5, -2.4), (33.6, 2.4)], *[[(40 + i * 2.6, -2), (40 + i * 2.6, 2)] for i in range(4)], [(38.5, -2.4), (49.6, 2.4)], width=0.8)
    timber = dict(sides=4, sub=0, carve=[(count, -0.9)], marks=[(count, "SOOTS", -0.3)])
    rod(m, [(-63, 0, 0), (-30, 0, 0), (0, 0, 0), (40, 0, 0), (76, 0.8, 0)], [3.4, 3.0, 2.8, 4.2, 4.4], share=1.2, **timber)
    put(m, [(69, 12, 0), (69, -8, 0), (70, -36, 0)], [4.3, 4.6, 4.0], "wood", None, count=14, sides=4, sub=0, share=1.1)
    put(m, [(47, -1, 0), (57, -10, 0), (67, -20, 0)], [3.0, 3.0, 3.0], "wood", None, count=8, sides=4, sub=0, share=0.7)
    hold(m, "STRAPS", 2.9)
    m.add(box(17, 10, 10, 0.1), "metal", (69, 0, 0), sub=0, bevel=0.5, share=0.7, **RUSTY)
    nails(m, [(x, y, 5.4) for x in (63.5, 74.5) for y in (-3, 3)] + [(64, -17, 4.0), (51, -4, 3.6)], 1.6, colors="IRONS", rust=0.3)
    hemp = lambda r: dict(paint="rope", bone=None, sides=8, thick=r)
    y = -29
    for k in range(3):
        rim(m, [(70 + 5.6 * math.cos(a), y - 2.4 + k * 2.6, 5.6 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.5, None, "rope", closed=True, count=20, thick=1.5, share=0.5)
    put(m, [(65, y, 2), (56, y, 1), (47, y, 0)], [1.7] * 3, count=8, share=0.6, **hemp(1.7))
    for k in range(6):
        rim(m, [(51 - k * 2.5 + 0.6 * math.cos(a), y + 3.3 * math.cos(a), 3.3 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.5, None, "rope", closed=True, count=16, thick=1.5, share=0.45)
    put(m, [(22 + 16 * math.cos(a), y + 11.0 * math.sin(a), 1.2 * math.sin(a)) for a in (math.tau * i / 20 for i in range(21))], [1.95] * 3, count=40, share=1.2, wet=lambda q: np.clip((16 - q[:, 0]) / 8, 0, 1), **hemp(1.95))
    put(m, [(36, y + 4, 2), (28, y + 6.5, 4), (21, y + 5, 4)], [1.3, 1.3, 0.8], count=8, share=0.35, **hemp(1.3))
    drop(m, (6, y - 1, 0), 11, 1.6)
    drop(m, (7.5, y + 6, 0), 7, 1.3)
    # What is left over goes around the post
    line = [(-46 + 26 * t / 60, 4.1 * math.cos(t * 0.52), 4.1 * math.sin(t * 0.52)) for t in range(61)]
    put(m, line, [1.35] * 3, count=61, share=0.9, **hemp(1.35))


# Wands: short below the hand, the head as high as that of a staff

def altar_candle(m):
    """Lit for someone. Someone is coming."""
    rod(m, [(-25, 0, 0), (0, 0, 0), (22, 0, 0)], [2.0, 2.2, 2.4], "metal", **BRASS)
    m.add(disc([(0, -32), (4, -31.5), (7.4, -28), (6.4, -25), (2.6, -22), (0, -21)], 16), "metal", sub=1, **BRASS)
    knob(m, (14, 0, 0), (3.2, 4.6, 4.6), **BRASS)
    hold(m, "CRIMSONS", 2.3, -11, 10)
    m.add(disc([(0, 18), (4, 19), (8, 22), (15.5, 25.5), (17.5, 29), (16.4, 30), (12, 28), (0, 27)], 24), "metal", sub=1, share=1.1, **{**BRASS, "rust": 0.2})
    near = lambda q: 0.22 * step(38, 58, q[:, 0]) - 0.05
    wax = dict(paint="wax", fuse="wax", sub=1, light=near)
    rod(m, [(26, 0, 0), (32, 0, 0), (42, 0.5, 0), (52, 0, 0), (59, 0, 0)], [13.5, 11.5, 10.2, 10, 10.6], sides=16, count=12, share=1.3, **wax)
    chance = random.Random(12)
    for i in range(11):
        a, long = math.tau * i / 11 + chance.uniform(-0.2, 0.2), chance.uniform(9, 30)
        c, s = math.cos(a) * 10.4, math.sin(a) * 10.4
        if s > 6.5:
            long = 8
        put(m, [(60, c * 0.9, s * 0.9), (57, c * 1.04, s * 1.04), (60 - long * 0.7, c * 1.06, s * 1.06), (60 - long, c * 1.1, s * 1.1)], [1.3, 1.8, 1.5, 2.5], bone=None, count=9, sides=8, **wax)
    for a, long in ((0.3, 15), (2.2, 19), (3.6, 12), (5.2, 17)):
        drop(m, (29, 16.6 * math.cos(a), 16.6 * math.sin(a)), long, 2.3, "wax")
    # A face that leans against the wax from inside
    m.add(ball(10, 7.4, 6, 14, 10), at=(44, 0, 7.2), share=1.0, **wax)
    put(m, [(50, 0, 12.4), (45, 0, 15.2), (43, 0, 13)], [1.4, 2.1, 1.3], bone=None, count=6, sides=7, **wax)
    for s in (1, -1):
        put(m, [(50.4, s * 1.2, 12.6), (51, s * 4.6, 11.6)], [1.5, 1.4], bone=None, count=4, sides=7, **wax)
        m.press((47.4, s * 3.5, 13.6), (2.9, 2.9, 4), 4.0, (0, 0, -1), "wax")
        m.add(ball(2.3, 2.3, 1.2, 10, 7), "gore", (47.4, s * 3.5, 9.6), sub=1, share=0.35, tint=(0.35, 0.2, 0.2))
    m.press((38.6, 0, 14), (4.2, 3.2, 5), 5.2, (0, 0, -1), "wax")
    m.add(ball(3.8, 2.6, 1.3, 10, 7), "gore", (38.6, 0, 8.2), sub=1, share=0.35, tint=(0.35, 0.2, 0.2))
    put(m, [(58, 0, 0), (63, 0.4, 0)], [1.1, 0.9], "wood", None, count=4, sides=6, share=0.2)
    flame(m, (60, 0, 0), 27)


def coffin_nail(m):
    """Pulled out from the inside, with some of the lid, and with some of whoever pulled."""
    iron = dict(colors="IRONS", rust=0.75)
    rod(m, [(-40, -9, 0), (-28, -4, 0), (-14, -0.6, 0), (0, 0, 0), (30, 0, 0), (66, 1, 0)], [0.1, 1.8, 2.5, 2.8, 4.4, 5.6], "metal", sides=4, sub=0, count=32, share=1.1, **iron, wet=lambda q: np.clip((-16 - q[:, 0]) / 12, 0, 1))
    hold(m, "SHROUDS", 2.9, -10, 11, 1.0)
    m.add(warp(disc([(0, 74), (9, 73), (16, 69.5), (17.5, 66.5), (15, 64), (6, 62.5), (0, 62)], 7), lambda x, y, z: (x + 0.14 * y, y, z)), "metal", sub=0, bevel=0.9, share=1.2, colors="STEELS", rust=0.7)
    clawed = lines(*[[(50 - 0.5 * k, 5 + k * 2.9), (43, 7 + k * 2.9), (34.5 + k, 6.4 + k * 2.9)] for k in range(4)], *[[(49 - k, -8 - k * 2.8), (41, -9 - k * 2.8), (35, -7.4 - k * 2.8)] for k in range(4)], width=1.0)
    scratch = lambda q: clawed(q) * (q[:, 2] > 0)
    turned = lambda shape: warp(shape, lambda a, b, c: (42 + b, a, c))
    board = [(-27, -2, 3), (-25, -6, 8), (-20, -9.5, 9.5), (0, -9.8, 9.8), (18, -9.5, 9.6), (22, -9, 4), (26, -8, 7), (30, -3, -1)]
    m.add(turned(plate(board, 4.2, SLAB, 1.5, notches=((-23, 1, 2.6, 5), (-14, -1, 2, 2.4), (11, 1, 2, 2)))), "wood", share=1.6, path=[(42, -30, 0), (42, 30, 0)], carve=[(scratch, -1.3)], marks=[(scratch, "BONES", 0.0)], wet=lambda q: 0.75 * clawed(q) + np.clip((-15 - q[:, 1]) / 9, 0, 0.8))
    for y in (-6.6, 6.6):
        nails(m, [(47, y * 3.0, 4.6), (37, y * 3.0, 4.6)], 1.6, **{**BRASS, "rust": 0.4})
    for i, y in enumerate((9, 12.6, 16.1, 19.2)):
        up = (39.5, 41.5, 40.5, 37.5)[i]
        put(m, [(27, y, -7), (30, y, -1), (31.5, y, 5.6), (36, y, 7.0), (up, y, 5.6)], [1.8, 2.0, 2.0, 1.8, 1.2], "skin", None, count=14, sides=8, colors="SALLOW", share=0.6, wet=lambda q: np.clip((33 - q[:, 0]) / 5, 0, 1))
    drop(m, (27, 12, -6), 12, 1.9)
    drop(m, (28, 18, -6), 8, 1.5)


def fly_jar(m):
    """They came for the funeral. He is still in there, as far as they have left him."""
    long_bone(m, (-28, 0, 0), (17, 0, 0), 2.8, None)
    hold(m, "HUNTERS", 2.4, -11, 11)
    for x in (16, 19.5):
        band(m, x, 5.2, 1.6, **RUSTY)
    around = lambda q: np.arctan2(q[:, 2], q[:, 1])
    chance = random.Random(21)
    dots = [(chance.uniform(24, 53), chance.uniform(-math.pi, math.pi), chance.uniform(0.8, 1.4)) for _ in range(44)]

    def crawling(q):
        best, a = np.zeros(len(q), np.float32), around(q)
        for x, turn, r in dots:
            side = ((a - turn + math.pi) % math.tau - math.pi) * 14
            best = np.maximum(best, step(1.2, 0.8, np.hypot((q[:, 0] - x) / (r * 1.3), side / r)))
        return best
    faces = wail(39, 7.6, 15, 2)
    head = lambda q: 0.85 * step(1.25, 0.65, np.hypot((((around(q) - math.pi / 2 + math.pi / 2) % math.pi) - math.pi / 2) * 15 / 8.8, (q[:, 0] - 38) / 11.5))
    slop = lambda q: step(28, 26, q[:, 0] + 1.5 * np.sin(2 * around(q)))
    m.add(disc([(0, 20), (11, 20), (14.5, 22.5), (15, 28), (15, 47), (13.4, 52), (10, 55), (9.4, 58), (0, 59)], 28), "lit", sub=1, share=1.6, colors="SAPS", glow=0.10, heat=lambda q: 0.58,
          marks=[(head, "MOSSES", 0.28, dict(rough=0.15)), (faces, "SOOTS", -0.45, dict(rough=0.15)), (slop, "MUDS", -0.1, dict(rough=0.1)), (crawling, "SOOTS", -0.25), (lambda q: 0.8 * spots((40, 11.4, 9, 0.8), axes=(0, 1))(q), "IVORIES", 0.4, dict(rough=0.05))])
    wave = lambda x, y, z: (x + (1.6 * math.sin(7 * math.atan2(z, y)) if math.hypot(y, z) > 11 else 0), y, z)
    m.add(warp(disc([(0, 63.5), (7, 63), (11, 60.5), (11.4, 57), (16.5, 50), (15.6, 49), (10.6, 55.5), (0, 59)], 30), wave), "cloth", sub=1, share=1.0, colors="CRIMSONS")
    rim(m, [(56.6, 11.9 * math.cos(a), 11.9 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 1.3, None, "rope", closed=True, count=28, thick=1.3, share=0.5)
    m.add(ball(1.0, 4.2, 3.4, 10, 6), "gore", (63.6, 1, 1), sub=1, share=0.3, tint=(0.3, 0.2, 0.2))

    def fly(at, turn, size):
        place = frame_at(at, (math.cos(turn), math.sin(turn), 0.2), (0, 0, 1), size)
        m.add(moved(place, ball(3.0, 1.9, 1.7, 10, 7)), "chitin", sub=1, share=0.35)
        m.add(moved(place, ([(x + 3.0, y, z) for x, y, z in ball(1.4, 1.7, 1.4, 8, 6)[0]], ball(1.4, 1.7, 1.4, 8, 6)[1])), "lit", sub=1, share=0.25, colors="BLOODLIGHT", glow=0.35)
        for s in (1, -1):
            m.add(moved(place, warp(ball(3.0, 1.35, 0.35, 8, 5), lambda x, y, z: (x * 0.9 - 2.2 - 0.2 * abs(y), y + s * (2.8 - 0.5 * x), z + 1.8 + 0.3 * y * s))), "ice", sub=1, share=0.3)
    for at, turn, size in (((70, 2, 2), 0.3, 1.35), ((79, -8, 4), 1.2, 1.1), ((76, 12, -3), -0.8, 1.15), ((66, -17, 3), 2.3, 1.1), ((88, 4, 0), -0.3, 0.95), ((60, 20, 4), -1.6, 1.0), ((44, -18, 3), 0.9, 1.1), ((30, 17.5, 5), 0.2, 1.05)):
        fly(at, turn, size)
    drop(m, (52, -14, 5), 12, 1.6)


def tuning_fork(m):
    """It is what sang him, in the end."""
    rod(m, [(-28, 0, 0), (0, 0, 0), (28, 0, 0)], [2.0, 2.3, 3.2], "metal", **STEEL)
    knob(m, (-29, 0, 0), 4.4, **STEEL)
    hold(m, "VIOLETS", 2.4, -11, 11)
    put(m, [(84, 15.5, 0), (64, 15, 0), (44, 15, 0), (33, 11.6, 0), (27.4, 4, 0), (27.4, -4, 0), (33, -11.6, 0), (44, -15, 0), (64, -15, 0), (84, -15.5, 0)], [3.9, 3.8, 3.8, 4.0, 4.2, 4.2, 4.0, 3.8, 3.8, 3.9], "metal", None, count=58, sides=8, share=1.9, colors="STEELS", rust=0.15,
        wet=lambda q: np.clip((q[:, 0] - 71) / 9, 0, 1) * (q[:, 1] > 0) + 0.9 * np.clip((q[:, 0] - 78) / 5, 0, 1))
    # The ruff, and who wore it
    ruff = []
    for r, x in ((4, 22), (17, 18.6), (17.4, 21.2), (4.6, 26)):
        ruff.append([(x + (2.4 * math.sin(11 * a) if r > 10 else 0), r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 66 for i in range(66))])
    faces = [(i * 66 + k, i * 66 + (k + 1) % 66, (i + 1) % 4 * 66 + (k + 1) % 66, (i + 1) % 4 * 66 + k) for i in range(4) for k in range(66)]
    m.add(([p for row in ruff for p in row], faces), "cloth", sub=0, share=1.2, colors="BANDAGES", light=lambda q: 0.10, wet=lambda q: np.clip((11 - np.hypot(q[:, 1], q[:, 2])) / 5, 0, 1))
    skull(m, (48, 0, 1), (0.45, 0, 1), (1, 0, -0.45), 8.8, "boy", "DUSKLIGHT")
    put(m, [(36, 5.4, 2), (31.5, 4.4, 8), (30.4, 0, 9.6), (31.5, -4.4, 8), (36, -5.4, 2)], [1.6, 1.8, 2.0, 1.8, 1.6], "bone", None, count=14, sides=8, share=0.6)
    m.add(ball(5.0, 3.8, 3.2, 12, 8), "gore", (36.4, 0, 4.2), sub=1, share=0.4, tint=(0.5, 0.3, 0.35))
    # His voice, still in tune
    for i, x in enumerate((63, 69, 75)):
        put(m, [(x, -14, 0), (x - 1.8 + i * 0.3, 0, 1.0), (x, 14, 0)], [1.5, 0.95, 1.5], "raw", None, count=12, sides=6, share=0.5)
        drop(m, (x - 1.5, 5 - 5 * i, 1), 5.5, 1.2)


def straw(m):
    """For drinks that object. This one has stopped."""
    stripe = lambda q: step(0.05, 0.25, np.sin(0.52 * q[:, 0] + np.arctan2(q[:, 2], q[:, 1] + 30 * step(63, 82, q[:, 0]))))
    line = [(-34, 0, 0), (-20, 0, 0), (0, 0, 0), (40, 0, 0), (62, 0, 0), (71, -4, 0), (76, -13, 0), (80, -29, 0)]
    put(m, line, [0.6, 2.8, 2.9, 3.4, 3.5, 3.6, 3.5, 3.5], "bone", None, count=40, sides=12, share=1.5, marks=[(stripe, "CRIMSONS", 0.12, dict(rough=0.25))], light=lambda q: 0.10)
    for i in range(4):
        a = i / 3
        at, r = np.array([64 + 9.4 * a, -0.6 - 6.4 * a * a - 1.2 * a, 0]), 4.2
        way = unit((1 - 0.72 * a, -a, 0))
        side = np.array([-way[1], way[0], 0])
        rim(m, [tuple(at + r * (side * math.cos(c) + np.array(AHEAD) * math.sin(c))) for c in (math.tau * k / 12 for k in range(12))], 1.0, None, "bone", closed=True, count=18, share=0.35)
    m.add(ball(1.2, 2.5, 2.5, 10, 6), "gore", (80.4, -31, 0), (0, 0, -76), sub=1, share=0.3)
    drop(m, (78, -31, 0), 12, 2.2)
    hold(m, "SHROUDS", 3.1, -10, 10)
    # The drink
    heart = dict(paint="raw", fuse="heart", sub=1)
    rod(m, [(17, 3, 2), (24, 2, 1), (34, 0, 0), (43, 0, 0), (50, 1, 0)], [2.5, 8, 13, 13.5, 7], sides=14, count=12, share=1.5, **heart)
    m.add(ball(8, 9, 8.5, 12, 9), at=(45, 8, 0), **heart)
    m.add(ball(8.5, 9, 8.5, 12, 9), at=(45, -8, 1), **heart)
    for a, b, c, r in (((48, -7, 0), (57, -11, 0), (62, -18, 1), 3.6), ((49, 5, -3), (59, 7, -4), (64, 13, -4), 3.2), ((48, -3, 7), (57, -4, 10), (62, -2, 12), 2.8)):
        put(m, [a, b, c], [r * 1.2, r, r], "bowel", None, count=9, sides=10, share=0.6)
        way = unit(np.array(c) - np.array(b))
        m.add(ball(1.0, r * 0.72, r * 0.72, 9, 6), "gore", tuple(np.array(c) + way * r * 0.45), (0, 0, math.degrees(math.atan2(way[1], way[0]))), sub=1, share=0.2, tint=(0.4, 0.3, 0.3))
    for line in ([(46, -4, 13), (38, 1, 14), (29, 2, 11), (21, 4, 6)], [(38, 1, 14), (34, 7, 11), (28, 8, 8)], [(46, 13, 6), (36, 12, 6), (28, 8, 6)]):
        put(m, line, [1.1, 1.0, 0.8, 0.5], "bowel", None, count=12, sides=6, share=0.3)
    for x, y, long in ((18, 3, 14), (22, -5, 8)):
        drop(m, (x, y, 3), long, 2.0)
    # It came with an umbrella
    place = frame_at((66, 31, 4), (0.62, 0.66, 0.42), (-0.6, 0.7, 0.1), 1.0)
    put(m, [(42, 9, 2), place((4.0, 0, 0))], [0.95, 0.95], "wood", None, count=9, sides=6, share=0.4)
    rib = lambda q: step(0.15, 0.3, np.sin(5 * np.arctan2((q - np.array(place((0, 0, 0)))) @ place.axes[:, 2], (q - np.array(place((0, 0, 0)))) @ place.axes[:, 1])))
    shade = [(0, 5.4), (4, 4.6), (9, 1.6), (14, -3.4), (14, -4.4), (8, 0), (0, 3.4)]
    m.add(moved(place, disc(shade, 20)), "paper", sub=0, share=1.1, marks=[(rib, "CRIMSONS", 0.16)], light=lambda q: 0.08)


def spade(m):
    """It digs both ways, and somebody has come up the other one."""
    rod(m, [(-50, 0, 0), (-20, 0.6, 0), (0, 0, 0), (28, 0, 0)], [2.5, 2.5, 2.4, 3.1])
    put(m, [(-52, 11, 0), (-51, 0, 0), (-52, -11, 0)], [2.6, 2.9, 2.6], "wood", None, count=8, sides=9, share=0.6)
    band(m, -45, 3.2, 1.4, **RUSTY)
    hold(m, "STRAPS")
    rod(m, [(18, 0, 0), (34, 0, 0), (52, 0, 1)], [3.9, 3.9, 1.2], "metal", count=10, **DARK)
    nails(m, [(24, 0, 3.9), (30, 0, 3.9)], 1.4, colors="STEELS", rust=0.2)
    bright = lambda q: 0.85 * step(0.0, 0.25, fbm(q, 7, 2, 641) + 0.05 * (q[:, 0] - 74) + 0.02 * np.abs(q[:, 1]))
    blade = plate([(33, -14, 14), (36, -16, 16), (56, -15.4, 15.4), (70, -11, 11), (79, -5, 5), (84, -0.3, 0.3)], [(33, 2.0), (70, 1.5), (84, 0.5)], EDGED, 1.6, notches=((66, 1, 2.6, 2.6), (48, 1, 1.6, 1.4)))
    dish = lambda x, y, z: (x, y, z + 0.018 * y * y - 1)
    m.add(warp(blade, dish), "metal", share=1.9, marks=[(bright, "STEELS", 0.10, dict(metal=0.9, rough=0.25))], wet=lambda q: np.clip((q[:, 0] - 70) / 9, 0, 1), **DARK)
    put(m, [(33.5, -16, 3.6), (33, -8, 0.6), (33, 8, 0.6), (33.5, 16, 3.6)], [2.2, 2.3, 2.3, 2.2], "metal", None, count=12, sides=8, share=0.6, **RUSTY)
    for x, y, r in ((52, 8, 4.4), (57, 3, 5.0), (60, 10, 3.8), (48, 2, 3.8), (64, 5, 3.2)):
        m.add(ball(r, r * 1.2, r * 0.8, 10, 7), "stone", (x, y, 2.2), fuse="earth", sub=1, tint=(0.52, 0.38, 0.30))
    put(m, [(60, 9, 5), (67, 13, 8), (71, 10, 9)], [1.0, 0.9, 0.3], "bark", None, count=7, sides=6, share=0.3)
    # He holds on to the blade
    bone = dict(paint="bone", tint=(1.05, 1.0, 0.9))
    for a, b, r in (((10, -27, -4), (38, -22, -3.4), 1.9), ((12, -22, -7), (38, -18.6, -4.6), 1.6)):
        long_bone(m, a, b, r, None)
    dead_hand(m, (42, -20, -4), (1, 0.30, 0.10), (-0.1, 0.75, 1), 1.35, (0.85, 0.8, 0.75, 0.8), fuse=None, thumb=0.9, fan=0.14, share=0.5, **bone)
    ragged = [(8, -25, -5), (15, -25, -5), (22, -23.6, -5)]
    put(m, ragged, [5.4, 4.6, 3.6], "cloth", None, count=6, sides=10, colors="SHROUDS", share=0.6)
    m.blood((40, -20, -2), 7, 0.8)


def thurible(m):
    """Swing gently. What is in it does not like to be woken."""
    rod(m, [(-30, 0, 0), (0, 0, 0), (34, 0, 0)], [2.0, 2.3, 3.0], "metal", **BRASS)
    knob(m, (-31, 0, 0), (3.4, 4.6, 4.6), **BRASS)
    hold(m, "EMBERS", 2.4, -11, 11)
    knob(m, (19, 0, 0), (3, 5.4, 5.4), **BRASS)
    bowl, lid = wail(42, 7.8, 15.5, 4), wail(66, 5.2, 13, 5)
    glow = lambda where: dict(carve=[(where, -2.0)], marks=[(where, "HOTS", 0.42, dict(glow=1.0, rough=0.4))])
    metal = {**BRASS, "rust": 0.25}
    m.add(disc([(0, 28), (5, 28.6), (8, 31), (13.5, 35), (17, 41), (17.5, 47), (16.4, 50), (0, 50)], 30), "metal", sub=1, share=1.5, **metal, **glow(bowl))
    m.add(disc([(0, 48), (15.2, 49), (15.2, 60), (0, 61)], 24), "lit", sub=1, share=0.7, colors="HOTS", glow=1.0, light=lambda q: 0.2)
    m.add(disc([(0, 59), (16.6, 59), (17.6, 61), (15.6, 64.5), (11, 71), (6, 75), (3.6, 79), (0, 80)], 30), "metal", sub=1, share=1.3, **metal, **glow(lid))
    for x, r in ((49.8, 17.2), (60.2, 17.4)):
        rim(m, [(x, r * math.cos(a), r * math.sin(a)) for a in (math.tau * i / 24 for i in range(24))], 1.5, None, closed=True, count=40, share=0.8, **BRASS)
    put(m, [(78, 0, 0), (92, 0, 0)], [1.9, 1.7], "metal", None, count=7, sides=7, share=0.5, **BRASS)
    put(m, [(86.5, -6.6, 0), (86.5, 6.6, 0)], [1.7, 1.7], "metal", None, count=6, sides=7, share=0.4, **BRASS)
    for i in range(3):
        a = math.tau * i / 3 + math.pi / 6
        c, s = math.cos(a), math.sin(a)
        knob(m, (52.6, 18.4 * c, 18.4 * s), 2.4, share=0.3, **BRASS)
        chain(m, [(51, 20 * c, 20 * s), (36, 25 * c, 25 * s), (24, 17 * c, 17 * s), (19, 6 * c, 6 * s)], **DARK)
    for i in range(4):
        y = -7.5 + i * 3.6
        z = math.sqrt(17.6 ** 2 - y * y)
        put(m, [(52.6, y, z - 4), (53.4, y, z + 0.8), (49.6, y, z + 2.4), (45.6 - i % 2, y, z + 1.4)], [1.3, 1.45, 1.3, 0.8], "bone", None, count=10, sides=7, share=0.4, tint=(0.5, 0.42, 0.4))


def red_vow(m):
    """The hand that swore, as it swore, and what it swore to."""
    rod(m, [(-30, 0, 0), (0, 0, 0), (26, 0, 0)], [2.2, 2.4, 3.4], "metal", colors="SOOTS", rust=0.05)
    knob(m, (-31, 0, 0), (4.4, 3.6, 3.6), "lit", colors="BLOODLIGHT", glow=0.5)
    band(m, -26, 2.8, 1.4, colors="GILDED", rust=0.0)
    hold(m, "CRIMSONS", 2.5, -12, 12)
    sigil = lambda q: (q[:, 2] > 0) * np.maximum(lines([(50, -7), (42, 6.6)], [(50, 6.6), (42, -7)], [(37.5, 0), (55, 0)], width=1.6)(q), step(1.8, 1.1, np.abs(np.hypot(q[:, 0] - 46.2, q[:, 1]) - 9.0)))
    dead_hand(m, (35, 0, 0), UP, AHEAD, 2.7, (0.02, 0.04, 1.35, 1.4), "hide", thumb=0.95, fan=0.05, colors="SKINS", share=2.0, marks=[(sigil, "BLOODLIGHT", 0.22, dict(glow=1.0, rough=0.2))],
              wet=lambda q: np.clip((q[:, 0] - 72) / 9, 0, 1) + np.clip((34 - q[:, 0]) / 7, 0, 0.9))
    # Thorns of gold that do not let it take anything back
    gold = dict(colors="GILDED", rust=0.0)
    for x, tilt in ((27, 1.3), (30.6, -1.5)):
        rim(m, [(x + tilt * math.sin(2 * a), 8.2 * math.cos(a), 8.2 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 1.7, None, closed=True, count=32, share=0.9, **gold)
    for i in range(7):
        a = math.tau * (i + 0.5) / 7
        c, s, up = math.cos(a), math.sin(a), 1 if i % 2 else -0.5
        put(m, [(29, 7.6 * c, 7.6 * s), (30 + 2 * up, 13 * c, 13 * s), (31 + 10 * up, 19 * c, 19 * s)], [2.3, 1.8, 0.05], "metal", None, count=8, sides=7, share=0.5, **gold)
    # The contract, nailed through the wrist
    text = lines(*[[(31 - i * 3.1, -14.4), (31 - i * 3.1, -28.4 + (i * 5) % 4)] for i in range(7)], width=0.75)
    name = lines([(7, -15), (9.6, -18), (6, -20), (9.4, -23), (6.8, -26), (8.6, -29)], width=1.1)
    sheet = plate([(0, -30, -13), (2, -31.6, -12), (20, -31, -12.4), (36, -31.6, -12)], 0.8, SLAB, 1.5, notches=((1, 1, 2, 2.4), (13, -1, 1.6, 2)))
    bend = lambda x, y, z: (x, y, z + 3.2 * math.sin(x * 0.17) + 0.012 * (y + 22) ** 2)
    m.add(warp(sheet, bend), "paper", share=1.5, marks=[(text, "SOOTS", -0.05), (name, "CRIMSONS", 0.1, dict(rough=0.2))], light=lambda q: 0.1, wet=lambda q: 0.9 * np.clip((5 - q[:, 0]) / 6, 0, 1))
    put(m, [(37, -33, 0), (37.4, -22, 0), (37, -9, 0), (34, -2, 0)], [2.7, 2.7, 2.4, 1.2], "paper", None, count=14, sides=9, share=0.7)
    m.add(ball(4.2, 4.4, 1.6, 14, 8), "wax", (2, -22, 3.6), sub=1, share=0.6, marks=[(lambda q: q[:, 0] * 0 + 1, "CRIMSONS", 0.16, dict(rough=0.2))])
    for y in (-20, -24.5):
        put(m, [(0, y, 2.6), (-9, y - 1, 2.0), (-16, y + 1, 1.4)], [1.5, 1.8, 1.2], "robe", None, count=7, sides=6, flat=0.4, colors="CRIMSONS", share=0.35)


STAFFS = {f"SM_Weapon_{name}": (builder, 2600, True) for name, builder in dict(StaffTwig=twig, StaffButcher=butcher, StaffIcicle=drumstick, StaffBroom=broom, StaffSpine=spine, StaffLantern=lantern, StaffMeatHook=meat_hook,
                                                                               StaffRotroot=rotroot, StaffTyrantFemur=femur, StaffCradle=distaff, StaffNoose=gallows).items()}
WANDS = {f"SM_Weapon_{name}": (builder, 2600, True) for name, builder in dict(WandCandle=altar_candle, WandNail=coffin_nail, WandFlies=fly_jar, WandFork=tuning_fork, WandStraw=straw, WandSpade=spade, WandThurible=thurible, WandRedVow=red_vow).items()}
