"""The straw man that a new weapon is tried on, whole and twice more torn. armoury.py bakes the set Straw.

He looks along +X, his stake goes into the ground at the origin, and he is as tall as the hero. No bpy here. Centimetres.
"""

import math
import random

import numpy as np

from arms import BRASS, DARK, RUSTY, lines, nails, ribbon, spots, warp, disc
from brood import put
from figures import sheet
from oathbound import long_bone, rim
from rpg_mesh import ball, box
from sculpted import fbm, step

SACK = dict(colors="HEMPS", tint=(1.0, 0.90, 0.78))


def tuft(m, at, way, long, spread, count, seed, wet=0.0, thick=0.95):
    """A handful of straw that sticks out of somewhere."""
    chance = random.Random(seed)
    way = np.array(way, float) / np.linalg.norm(way)
    a = np.cross(way, (0.3, 0.2, 1.0) if abs(way[2]) < 0.8 else (1.0, 0.1, 0.0))
    a /= np.linalg.norm(a)
    b = np.cross(way, a)
    look = dict(wet=lambda q: q[:, 0] * 0 + wet) if wet else {}
    count = round(count * 1.5)
    for i in range(count):
        turn, out = math.tau * (i * 0.382 + chance.uniform(0, 0.1)), math.sqrt((i + 0.5) / count)
        side = a * math.cos(turn) + b * math.sin(turn)
        reach = long * chance.uniform(0.7, 1.15)
        start = np.array(at, float) + side * out * spread * 0.35 - way * 2
        middle = start + way * reach * 0.55 + side * out * spread * 0.45
        end = start + way * reach + side * out * spread * 1.1 + np.array([0, 0, -0.10 * reach])
        put(m, [tuple(start), tuple(middle), tuple(end)], [thick, thick * 0.9, 0.12], "fur", None, count=6, sides=5, sub=0, share=0.40, colors="OCHRES", tint=(0.92, 0.86, 0.72), **look)


def arrow(m, at, way, long=30, deep=4):
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    tail = at + way * long
    put(m, [tuple(at - way * deep), tuple(tail)], [0.9, 0.9], "wood", None, count=7, sides=6, sub=0, share=0.5)
    a = np.cross(way, (0, 0, 1.0))
    a /= np.linalg.norm(a)
    b = np.cross(way, a)
    for k in range(3):
        side = a * math.cos(math.tau * k / 3) + b * math.sin(math.tau * k / 3)
        put(m, [tuple(tail - way * 9), tuple(tail - way * 5 + side * 2.4), tuple(tail + side * 2.6)], [0.4, 1.9, 0.5], "feather", None, count=5, sides=6, flat=0.35, sub=0, share=0.35)


def torso(m, hurt):
    """A sack with too little straw in it, and too much of something else."""
    mark = lambda q: np.maximum(step(1.2, 0.7, np.abs(np.hypot(q[:, 1], q[:, 2] - 84) - 10.5)), step(3.2, 2.4, np.hypot(q[:, 1], q[:, 2] - 84))) * (q[:, 0] > 2) * step(-0.25, 0.05, fbm(q, 5, 2, 701))
    soaked = lambda q: np.clip((0.35 + 0.35 * hurt) - np.hypot(q[:, 1] + 4, (q[:, 2] - 62) * 0.8) / 34, 0, 1) * 1.6
    look = dict(fuse="torso", marks=[(mark, "CRIMSONS", -0.05, dict(rough=0.6))], wet=soaked, **SACK)
    put(m, [(0, 0, 50), (0.5, 0, 56), (1.5, 0, 66), (0, 0, 78), (1.5, 0, 92), (0, 0, 102), (-1, 0, 108)], [8, 13.5, 16.5, 14.0, 17.5, 15.5, 6.5], "robe", None, count=18, sides=18, share=1.3, **look)
    for y, z, r in ((9, 60, 7), (-9, 63, 7.5), (7, 95, 8.5), (-8, 94, 8)):
        m.add(ball(8, r, r, 12, 9), "robe", (3, y, z), sub=1, share=0.8, **look)
    for z, r, thick in ((72, 15.6, 1.35), (74.4, 15.4, 1.35), (53.5, 11.6, 1.2)):
        rim(m, [(0.6 + r * 0.98 * math.cos(a), r * math.sin(a), z + 1.4 * math.sin(2 * a)) for a in (math.tau * i / 20 for i in range(20))], thick, None, "rope", closed=True, count=34, thick=thick, share=0.6)
    put(m, [(15.5, 3, 73), (17.6, 5, 66), (16.5, 6, 57)], [1.3, 1.25, 1.5], "rope", None, count=10, sides=7, sub=0, thick=1.3, share=0.4)
    m.gash([(18, 13, 101), (20, 4, 93), (19, -6, 86)], 1.5, 1.8, only="torso")
    if hurt:
        m.gash([(17, -15, 99), (20, -2, 88), (17, 14, 74)], 2.6 + hurt, 2.6 + 0.8 * hurt, only="torso")
        m.gash([(17, 10, 66), (19, 0, 61), (16, -12, 63)], 2.4 + hurt, 2.4 + 0.8 * hurt, only="torso")


def sleeve(m, side, hurt, fallen=False):
    """An arm of somebody's shirt around the crossbar, with a hand of straw."""
    out = lambda y, z=0.0, x=0.0: (x, side * y, 103 + 0.07 * side * y + z)
    look = dict(fuse=f"sleeve{side}", colors="SHROUDS" if side > 0 else "CRIMSONS", tint=(1.1, 1.0, 1.0))
    put(m, [out(10), out(20, -1.5), out(31, -1), out(40, 0)], [10.5, 9.6, 8.0, 7.4], "robe", None, count=12, sides=13, share=0.9, **look)
    put(m, [out(20, -8), out(27, -14), out(33, -18)], [5, 4.5, 0.6], "robe", None, count=7, sides=9, flat=0.35, share=0.5, **look)
    rim(m, [(8.0 * math.cos(a), side * 38.5, 105.6 * 1 + 0.07 * side * 38.5 - 2.6 + 8.0 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 1.2, None, "rope", closed=True, count=22, thick=1.2, share=0.5)
    tuft(m, out(40), (0.05, side, -0.12), 17, 9, 15, 11 + side, 0.0)


def head(m, hurt):
    """A face that somebody drew who did not like him."""
    tilt = lambda x, y, z: (x + 1.5, y * 1.0 + (z - 112) * 0.16, z - 0.02 * y)
    cross = lambda y, z, r: [[(y - r, z - r), (y + r, z + r)], [(y - r, z + r), (y + r, z - r)]]
    face = lines(*cross(-3.2, 127.5, 2.6), *cross(6.6, 128.5, 2.6), [(-5.5, 117.6), (-2, 115.6), (2.5, 115.6), (7.5, 119)], *[[(y, z - 1.7), (y + 0.3, z + 1.7)] for y, z in ((-4, 116.8), (-1, 115.6), (2, 115.6), (5, 117))], width=0.95, axes=(1, 2))
    look = dict(fuse="head", marks=[(lambda q: face(q) * (q[:, 0] > 3), "SOOTS", -0.15, dict(rough=0.8))], carve=[(lambda q: face(q) * (q[:, 0] > 3), -0.5)], wet=lambda q: np.clip(0.9 - np.hypot(q[:, 1] - 9, q[:, 2] - 121) / 9, 0, 1) * (q[:, 0] > 0), **SACK)
    parts = [((0, 0, 124), (11.6, 11.4, 12.4)), ((1.5, 0, 117.5), (10, 9.6, 8.2))]
    if hurt > 1:
        parts = [((0, 0, 120), (10.6, 11.0, 8.6)), ((1.5, 0, 116.5), (10, 9.6, 7.6))]
    for at, size in parts:
        m.add(warp(([tuple(a + b for a, b in zip(v, at)) for v in ball(*size, 18, 12)[0]], ball(*size, 18, 12)[1]), tilt), "robe", sub=1, share=1.2, **look)
    put(m, [(0, 0, 104), (0, -0.4, 109), (1, -0.2, 114)], [8.6, 5.6, 8.0], "robe", None, count=8, sides=14, share=0.7, **look)
    for z in (108.4, 110.4):
        rim(m, [(6.4 * math.cos(a), -0.3 + 6.4 * math.sin(a), z) for a in (math.tau * i / 14 for i in range(14))], 1.25, None, "rope", closed=True, count=22, thick=1.25, share=0.5)
    tuft(m, (1, 0, 107), (0.5, 0.3, -1), 9, 12, 12, 21)
    if hurt > 1:
        # Somebody took the rest of it along
        tuft(m, (0, 2, 125), (0.1, 0.25, 1), 17, 11, 22, 5, 0.25)
        for y, z in ((-8, 128), (4, 132), (10, 127)):
            put(m, [(6, y * 0.8, 123), (9.5, y, z), (12, y * 1.25, z - 5)], [3.4, 2.4, 0.3], "robe", None, count=7, sides=8, flat=0.3, share=0.5, **SACK)
        long_bone(m, (0, 1, 118), (1, 4, 135), 1.9, None)
    else:
        # The cap of a soldier who does not need it
        turn = lambda x, y, z: (x * 0.80 - 4.5 - z * 0.42, y * 0.84 + 1.8 + z * (0.12 + 0.2 * hurt), 134 - hurt + z * 0.9 + x * 0.42 - y * (0.10 + 0.22 * hurt))
        dent = lambda q: 0.9 * step(6, 2, np.linalg.norm(q - np.array([1, -5, 142], np.float32), axis=1))
        profile = [(0, 12.5), (4.5, 11.8), (9, 8.6), (11.6, 3.5), (12.4, 0.5), (18.0, -2.6), (18.2, -3.8), (12.0, -1.4), (11.0, -1), (0, -1)]
        pan = disc(profile, 26)
        m.add(warp(([(z, y, x) for x, y, z in pan[0]], pan[1]), turn), "metal", share=1.1, carve=[(dent, -1.6)], colors="IRONS", rust=1.0)


def breastplate(m, hurt):
    """Somebody's old armour. The hole is from the day he stopped needing it."""
    grid, rows, columns = [], 9, 13
    for i in range(rows):
        t = i / (rows - 1)
        line = []
        for j in range(columns):
            a = math.radians(-74 + 148 * j / (columns - 1))
            r, z = np.interp(t, [0, 0.25, 0.6, 1], [15.5, 20.2, 19.4, 16.4]), 104 - 27 * t
            neck = max(0.0, 1 - abs(a) / 0.55) * 5.0 * max(0.0, 1 - 4 * t)
            line.append((r * math.cos(a) * 1.02 + 1.8 * math.exp(-(a / 0.16) ** 2), r * math.sin(a) * 0.98, z - neck - 1.6 * math.cos(a) * t))
        grid.append(line)
    plate = sheet(grid, 1.5)
    hole = spots((-7, 90, 2.6, 2.0), axes=(1, 2))
    cuts = lines([(-13, 98), (3, 87)], [(-2, 101), (9, 91)], [(4, 84), (13, 80)], *([[(-14, 86), (12, 99)], [(-10, 80), (6, 92)]] if hurt else []), width=0.75, axes=(1, 2))
    if hurt == 1:
        plate = warp(plate, lambda x, y, z: (x + 1.5, y * 0.985 + (z - 104) * 0.20 - 1, z - 3 - y * 0.17))
    elif hurt > 1:
        plate = warp(plate, lambda x, y, z: (x + 2.5 - (z - 104) * 0.04, 9 + y * 0.62 + (z - 104) * 0.55, 97 + (z - 104) * 0.82 - y * 0.72))
    m.add(plate, "metal", sub=1, share=1.5, colors="IRONS", rust=0.85, carve=[(cuts, -0.7), (hole, -1.2)], marks=[(cuts, "STEELS", 0.16, dict(metal=0.9, rough=0.3)), (hole, "SOOTS", -0.4)], wet=lambda q: np.clip((90 - q[:, 2]) / 8, 0, 0.6) * (q[:, 1] < 3))
    straps = dict(colors="STRAPS")
    for s in (1, -1):
        if hurt > 1 and s < 0:
            ribbon(m, [(6, -13, 108), (14, -15, 101), (15, -17, 91)], 3.2, "leather", 0.9, **straps)
            continue
        ribbon(m, [(15.5, s * 9, 101), (9, s * 11.5, 110.5), (-6, s * 11, 110), (-15, s * 9, 99)], 3.4, "leather", 0.9, **straps)
        nails(m, [(15.8, s * 9.4, 100)], 1.5, **BRASS)
    if hurt < 2:
        # One shoulder is left
        cup = [[(11 * math.sin(b) * math.cos(a) * 1.0, 21 + 10.5 * math.cos(b), 105 + 11.5 * math.sin(b) * math.sin(a) + 1) for a in (math.radians(-12 + 204 * j / 10) for j in range(11))] for b in (math.radians(22 + 74 * i / 5) for i in range(6))]
        m.add(sheet(cup, 1.4), "metal", sub=1, share=0.9, colors="IRONS", rust=0.9)


def ground(m, hurt):
    """What holds the stake, and what has come off him."""
    for i, (x, y, r) in enumerate(((7, 3, 6.5), (-5, 7, 7), (-7, -5, 6.5), (4, -7, 7), (0, 0, 8))):
        m.add(ball(r * 1.25, r * 1.2, r * 0.62, 12, 8), "stone", (x, y, 0.6), fuse="earth", sub=1, share=0.6, tint=(0.52, 0.40, 0.32))
    for a, long in ((0.6, 16), (2.6, 18), (4.5, 15)):
        c, s = math.cos(a), math.sin(a)
        put(m, [(16 * c, 16 * s, -2), (4.2 * c, 4.2 * s, long + 8)], [2.5, 2.1], "wood", None, count=7, sides=4, sub=0, share=0.5)
    for i in range(7 + 7 * hurt):
        a, r = i * 2.4, 9 + (i * 5.3) % (9 + 7 * hurt)
        tuft(m, (r * math.cos(a), r * math.sin(a), 1.8 + 2.4 * (r < 12)), (math.cos(a * 1.7), math.sin(a * 1.7), 0.10), 12, 4, 3, 60 + i, 0.5 if i % 3 == 0 else 0.0)
    m.blood((10, 2, 2), 13, 0.5 + 0.2 * hurt)


def straw_man(m, hurt):
    put(m, [(-3.5, 0, -14), (-3.0, 0.8, 20), (-3.2, -0.4, 60), (-3.0, 0, 100), (-3.2, 0.4, 139 if hurt < 2 else 129)], [4.6, 4.3, 4.1, 3.9, 3.3], "wood", None, count=30, sides=8, share=0.8)
    ends = (46, -46 if hurt < 2 else -19)
    put(m, [(-1.5, ends[1], 103 + 0.07 * ends[1]), (-1, 0, 103), (-1.5, ends[0], 103 + 0.07 * ends[0])], [3.0, 3.3, 3.0], "wood", None, count=18, sides=8, share=0.7)
    torso(m, hurt)
    sleeve(m, 1, hurt)
    if hurt < 2:
        sleeve(m, -1, hurt)
    head(m, hurt)
    breastplate(m, hurt)
    ground(m, hurt)
    # Out of the bottom, where the legs were
    tuft(m, (0, 0, 52), (0.05, 0, -1), 20, 15, 20, 31, 0.15 + 0.15 * hurt)
    for y, z, n in ((11, 99, 6), (-7, 86, 5)):
        tuft(m, (17, y, z), (1, 0.1 * y / 9, 0.1), 7, 5, n, 40 + n)
    arrows = [((17, 5, 63), (1, 0.28, 0.24)), ((18, -9, 69), (1, -0.35, 0.05)), ((10.6, -7, 124), (1, -0.5, 0.3)), ((-15, 6, 88), (-1, 0.25, 0.35))]
    for at, way in arrows[:4 if hurt < 2 else 2]:
        arrow(m, at, way)
    if hurt:
        tuft(m, (18, -6, 91), (1, -0.25, 0.15), 15, 11, 14, 51, 0.0)
        tuft(m, (17, 2, 63), (1, 0.1, -0.35), 15, 12, 14, 52, 0.45)
        put(m, [(17, -4, 64), (21, -5, 58), (20.5, -4, 48), (22, -6, 40)], [2.6, 2.5, 2.3, 1.2], "bowel", None, count=12, sides=9, share=0.6)
    if hurt > 1:
        # It was not only straw
        for i, z in enumerate((84, 78.5, 73)):
            for s in (1, -1):
                if (i, s) != (1, -1):
                    put(m, [(4, s * 3, z + 3), (13, s * 13, z + 2), (20.5, s * 10, z - 2), (22.5, s * 3.0, z - 4)], [1.7, 1.9, 1.7, 0.9], "bone", None, count=12, sides=8, share=0.5)
        m.add(ball(7, 9, 10, 12, 9), "raw", (14, 0, 76), fuse="inside", share=0.6)
        put(m, [(19, 4, 66), (24, 8, 58), (22, 9, 46), (25, 6, 34), (23, 9, 24)], [2.8, 2.6, 2.5, 2.3, 1.0], "bowel", None, count=20, sides=9, share=0.7)
        tuft(m, (-1.5, -19, 101.7), (0, -1, -0.1), 9, 8, 14, 53, 0.4)
        for i in range(5):  # where the bar broke
            a = math.tau * i / 5
            put(m, [(-1.5 + 1.8 * math.cos(a), -17, 101.8 + 1.8 * math.sin(a)), (-1.5 + 2.4 * math.cos(a), -24 - 3 * (i % 3), 101.4 + 2.4 * math.sin(a))], [1.6, 0.1], "wood", None, count=5, sides=5, sub=0, share=0.3, tint=(1.3, 1.2, 1.0))
        # And lies in front of him, together with the cap
        look = dict(fuse="lost", colors="CRIMSONS", tint=(1.1, 1.0, 1.0))
        put(m, [(20, -32, 6), (27, -22, 6.5), (33, -11, 5.5)], [8, 7.4, 6.8], "robe", None, count=10, sides=12, flat=0.8, share=0.8, **look)
        tuft(m, (34, -10, 5.5), (0.6, 1, 0.05), 15, 8, 12, 54, 0.3)
        tuft(m, (19, -33, 6), (-0.6, -1, 0.1), 9, 8, 10, 55, 0.7)
        pan = disc([(0, 12.5), (4.5, 11.8), (9, 8.6), (11.6, 3.5), (12.4, 0.5), (18.0, -2.6), (18.2, -3.8), (12.0, -1.4), (11.0, -1), (0, -1)], 24)
        m.add(warp(([(z, y, x) for x, y, z in pan[0]], pan[1]), lambda x, y, z: (22 + x * 0.94 + z * 0.3, 27 + y, 5.2 + z * 0.9 - x * 0.28)), "metal", share=0.9, colors="IRONS", rust=1.0)
    m.blood((16, -4, 62), 15, 0.5 + 0.2 * hurt)


THINGS = {"SM_StrawMan": (lambda m: straw_man(m, 0), 5000, False), "SM_StrawMan_Hit1": (lambda m: straw_man(m, 1), 5400, False), "SM_StrawMan_Hit2": (lambda m: straw_man(m, 2), 5800, False)}
