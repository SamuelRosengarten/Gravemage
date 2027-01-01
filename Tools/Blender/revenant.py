"""Lord Malgrave, the Iron Revenant of the Red Courtyard. Built in the size of a man, see grown.scaled(). His armour is in gravefolk.py."""

import math
import random

import numpy as np

from acting import unit
from bossworks import giant
from brood import frame_at, moved, on_body, put
from courtiers import human_bones
from figures import along, around_legs, edge_blade, loft, sheet, skirt
from gallows_folk import links
from gravefolk import flip_y, fur_collar, iron_arm, iron_leg
from grown import arc, hanging, scaled, two_chains
from heroes import lames, little_skull, mirrored, shell, sides, yoke
from monstrous import drowned_face
from oathbound import rim
from rpg_mesh import ball


def malgrave(m):
    """Lord Malgrave drank to the health of his guests until there were none, and his last five knights tried to cork the vessel.
    There has been nobody in the armour for a long time. What stands in it is the blood of everybody who ever guarded him, and
    it remembers how he held his cup."""
    human_bones(m, hip=(0, 13.5, 70), knee=(5, 16, 40), ankle=(-1, 16.5, 9), shoulder=(0, 33, 118), elbow=(-5, 47, 92), hand=(18, 43, 70), neck=124)
    m.bone("jaw", (7, 0, 134), "head")
    drape = [(-20, 121, 31), (-29, 106, 38), (-36, 84, 44), (-42, 58, 49), (-49, 32, 53), (-57, 14, 56), (-72, 5, 57)]
    behind = two_chains(m, drape, 18, 0.12)
    black = dict(colors="WEATHERED", rust=0.16, tint=(0.50, 0.50, 0.60))
    steel = dict(colors="STEELS", rust=0.20, tint=(0.80, 0.80, 0.86))
    gold = dict(colors="GILDED", rust=0.10)
    velvet = dict(colors="CRIMSONS", sub=2, lift=(14, 120, 0.10))
    for side, s in sides():
        iron_leg(m, side, 1.42, black, steel)

    # What fills it, and where it comes out
    spine = along(["hips", "body"], [68, 86])
    trunk = [(0, 0, 60, 15, 18.5), (0, 0, 69, 18, 22), (3, 0, 80, 21, 23.5), (3, 0, 92, 21, 25), (1, 0, 105, 19.5, 29), (-1, 0, 115, 15.5, 27), (-2, 0, 121, 10, 13), (-2, 0, 124, 0, 0)]
    m.add(loft(trunk, 20), "gore", bone=spine, sub=2, share=0.5, path=[(0, 0, 60), (0, 0, 124)])
    m.add(ball(10, 9, 19, 14, 10), "egg", (17, -3, 94), (10, 0, 0), bone="body", sub=2, lit=0.9, middle=(25, -3, 94), wide=22, tint=(1.0, 0.30, 0.20), detail=1.0)
    plate = [(1.5, 0, 74, 21.5, 24), (3.6, 0, 84, 24.5, 26.5), (4.4, 0, 97, 26.5, 31), (2.0, 0, 109, 23, 33), (-1, 0, 118, 16, 25)]
    # One blow, from the left shoulder to the belt
    line_at = lambda z: 26 - (116 - z) * 1.25
    torn = lambda a, z: abs((a if a < 180 else a - 360) - line_at(z)) < 15 - 0.30 * abs(z - 96) + 3.0 * math.sin(z * 0.9) and 76 < z < 115
    shell(m, plate, 74, 117, 0, 360, "body", rows=20, columns=60, thick=2.0, ridge=2.2, gone=torn, share=1.3, **black)
    for way in (1, -1):
        # Both lips of it stand out, bright where it tore
        lip = []
        for i, z in enumerate((80, 86, 92, 98, 104, 110)):
            wide = 15 - 0.30 * abs(z - 96)
            x, y, _ = on_body(plate, line_at(z) + way * (wide + 1), z, 0.6)
            out = (2, 4, 6, 6.5, 5, 2)[i]
            lip.append([(x + out * t, y - way * 3.0 * t * (i % 2 + 0.5), z + 1.2 * t * math.sin(i * 2)) for t in (0, 0.5, 1.0)])
        m.add(sheet(lip, 1.8), "plate", bone="body", sub=1, share=1.5, **{**black, "tint": (0.95, 0.95, 1.0)})
        rim(m, [row[-1] for row in lip], 0.9, "body", **steel)
    for side in (1, -1):
        # Ribs beaten into the steel, like those of somebody who starves
        for k, z in enumerate((84, 91, 98, 105)):
            put(m, [on_body(plate, side * a, z + 2.5 * math.sin(math.radians(a)), 1.2) for a in (50, 75, 105, 135)], [0.5, 1.7, 1.7, 0.5], "plate", "body", count=9, sides=6, sub=0, **{**black, "tint": (0.68, 0.68, 0.78)})
    rim(m, [on_body(plate, a, 117.6, 0.5) for a in range(0, 360, 18)], 2.0, "body", closed=True, **steel)
    rim(m, [on_body(plate, a, 74.4, 0.8) for a in range(0, 360, 18)], 1.8, "body", closed=True, **steel)
    chance = random.Random(4)
    for k, (z, long) in enumerate(((106, 20), (99, 34), (92, 46), (85, 40), (81, 30))):
        x, y, _ = on_body(plate, line_at(z), z, 0)
        put(m, [(x - 4, y, z + 3), (x + 3.5, y, z), (x + 4.5, y - 1, z - 8), (x + 3.5, y - 2, z - long)], [3.0, 3.6, 2.6, 0.7], "gore", spine, count=14, sides=9, sub=1)

    # Skirts of plates and mail. Between them hangs his colour, and it is still wet
    m.add(skirt([(0.5, 20, 24, 74), (1, 23, 27, 60), (1.5, 26, 30, 42), (2, 27.5, 32, 29)], 9, 7, 36, 0.04, thick=1.2), "mail", bone=around_legs(70, 40, 0.85), sub=1, share=0.5)
    hem = lambda q: np.abs(np.abs(q[:, 1]) - 14.0 - (74 - q[:, 2]) * 0.06) < 1.7
    for start, end, seed in ((-36, 36, 3), (150, 210, 7)):
        m.add(skirt([(1.5, 24.5, 28, 77), (2, 28, 31, 60), (2.5, 32, 34, 40), (3, 35, 36, 12)], seed, 14, 18, 0.05, math.radians(start), math.radians(end), 1.5), "wool", bone=around_legs(70, 38, 0.72), pattern=hem, second="GILDED", share=1.2, **velvet)
    for side in (1, -1):
        for i in range(4):
            z = 78 - i * 8.6
            low, high = side * 90 - 50 + i * 2, side * 90 + 50 - i * 2
            m.add(skirt([(0.5, 23 + i * 2.2, 27.5 + i * 2.2, z), (0.6, 26 + i * 2.2, 30.5 + i * 2.2, z - 11)], i, 0, 16, 0.0, math.radians(low), math.radians(high), 2.0), "plate", bone=around_legs(76, 44, 0.55), sub=1, **black)
            rim(m, [(0.6 + (26.4 + i * 2.2) * math.cos(a), (31 + i * 2.2) * math.sin(a), z - 10.8) for a in arc(9, low, high)], 1.15, around_legs(76, 44, 0.55), count=16, **steel)
    rim(m, [on_body(trunk, a, 76 - 3 * math.cos(math.radians(a)), 7) for a in range(0, 360, 18)], 2.8, "hips", "cured", closed=True, colors="STRAPS")
    little_skull(m, (28.5, 0, 74), (1, 0, 0), (0, 0, 1), 6.4, "hips", "buckle", colors="BONES")
    links(m, [on_body(trunk, a, 70 - 5 * abs(math.sin(math.radians(a * 1.8))), 10) for a in range(24, 101, 15)], 3.2, "hips", colors="GILDED", rust=0.1)

    # Arms, and shoulders like the prow of a ship
    for side, s in sides():
        iron_arm(m, side, 1.38, black, steel, "palm_l" if side > 0 else "weapon")
        lames(m, side, 4, 21.5, (-1, 37, 121), (-0.3, 3.4, -7.4), 16, trim=None, squash=0.78, **black)
        for k, (base, lift, out, wide) in enumerate(((31, 33, 8, 1.05), (40, 25, 14, 0.90), (50, 15, 19, 0.76))):
            if side < 0 and k == 0:
                # The third knight got as far as this
                continue
            fan = [[(-1 + 18 * wide * math.sin(a) * (1 - 0.35 * t), side * (base + out * t + 2 * math.cos(a)), 124 - (base - 31) * 0.75 + (lift * t) * (0.45 + 0.55 * math.cos(a)) - 7 * (1 - math.cos(a))) for a in arc(9, -78, 78)] for t in (0, 0.5, 1.0)]
            m.add(sheet(fan, 2.2), "plate", bone=f"arm_{s}", sub=1, share=1.3, **black)
            rim(m, fan[-1], 1.5, f"arm_{s}", count=27, share=1.6, **steel)
            put(m, [fan[0][4], fan[2][4], tuple(np.array(fan[2][4]) + (-2, side * out * 0.4, lift * 0.42))], [3.0, 2.6, 0.1], "plate", f"arm_{s}", count=8, sides=8, sub=0, **{**black, "tint": (0.8, 0.8, 0.9)})
        rim(m, [(-1 + 21.5 * math.sin(a), side * (57 + 3 * math.cos(a)), 108 - 4 * math.cos(a)) for a in arc(10, -95, 95)], 1.3, f"arm_{s}", count=18, **steel)

    # Black sable, stiff with what he has spilled
    m.add(skirt([(-3, 12, 15, 129), (-3, 20, 25, 127), (-4, 24, 35, 121), (-4, 25, 39, 113)], 6, 0, 30, 0.0, math.radians(70), math.radians(290), 5.0), "fur", bone=yoke(20, 42, 0.45), fuse="collar", colors="SOOTS", tint=(1.1, 1.0, 1.08), sub=1)
    fur_collar(m, ((20, 27, 127, 9, 12, 5.6, 17), (24, 36, 121, 10, 17, 6.2, 21), (25, 39, 113, 8, 20, 6.2, 22)), 5, yoke(20, 42, 0.45), gap=58, colors="SOOTS", tint=(1.25, 1.10, 1.18))
    border = lambda q: np.abs(np.abs(q[:, 1]) - (35 + (121 - q[:, 2]) * 0.15)) < 2.4
    m.add(hanging(drape, 21, 15, 30, 5.0, 0.26, 1.6), "wool", bone=behind, pattern=border, second="GILDED", fade=(100, 10), share=1.0, **velvet)

    # Five swords. They are the only thing that still holds him upright
    for i, (angle, long, lean) in enumerate(((-66, 62, -30), (-36, 68, -24), (-5, 74, -20), (26, 66, -24), (58, 64, -30))):
        a, back = math.radians(angle), math.radians(lean)
        way = np.array((math.sin(back), math.sin(a) * math.cos(back), math.cos(a) * math.cos(back)))
        blade = frame_at((-15, math.sin(a) * 17, 114 + math.cos(a) * 4), way, (0, math.cos(a), -math.sin(a)), 1.0)
        m.add(moved(blade, edge_blade([(-6, -5.6, 5.6), (long * 0.3, -5.5, 5.5), (long * 0.62, -5.4, 5.4)], 3.0)), "metal", bone="body", sub=0, colors="STEELS", rust=0.25, share=1.5)
        put(m, [blade((long * 0.62 + 3, 0, -15)), blade((long * 0.62, 0, -7)), blade((long * 0.63, 0, 0)), blade((long * 0.62, 0, 7)), blade((long * 0.62 + 3, 0, 15))], [3.0, 2.2, 3.0, 2.2, 3.0], "metal", "body", count=12, sides=8, sub=0, **(gold if i == 2 else steel))
        put(m, [blade((long * 0.64, 0, 0)), blade((long * 0.78, 0, 0)), blade((long * 0.90, 0, 0))], [2.1, 2.4, 2.0], "cured", "body", count=7, sides=8, colors=("STRAPS", "CRIMSONS", "STRAPS", "STRAPS", "CRIMSONS")[i], sub=1)
        m.add(ball(4.0, 4.0, 4.0, 10, 8), "metal", blade((long * 0.94, 0, 0)), bone="body", sub=1, **(gold if i == 2 else steel))
        m.blood(blade((8, 0, 0)), 15, 1.0)

    # It rises out of the collar, and it has made itself a face
    neck = along(["body", "head"], [122, 132])
    put(m, [(0, 0, 112), (2, 0, 124), (5, 0, 133)], [14, 9.5, 8.5], "gore", neck, count=10, sides=14, sub=1, fuse="blood")
    for k in range(6):
        a = math.tau * k / 6
        line = [((13 - 5 * t) * math.cos(a + 2.2 * t) + 4 * t, (14 - 6 * t) * math.sin(a + 2.2 * t), 113 + 26 * t) for t in (0, 0.33, 0.66, 1)]
        put(m, line, [5.0, 3.8, 3.2, 1.8], "gore", neck, count=12, sides=8, sub=1, fuse="blood")
    head = frame_at((8.5, 0, 146), (1, 0, 0.03), (-0.03, 0, 1), 1.42)
    drowned_face(m, head, "head", "blood", "gore", gape=1.1)
    for side in (1, -1):
        m.add(ball(1.9, 2.9, 1.7, 10, 7), "eye", head((6.4, 3.3 * side, -0.2)), (side * -14, 0, 0), bone="head", sub=1, share=0.9, color=(1.0, 0.72, 0.30), glow=1.0)
        put(m, [head((7.2, 1.6 * side, 2.4)), head((8.8, 4.4 * side, 3.8)), head((6.0, 7.4 * side, 3.6))], [1.6, 2.4, 1.0], "gore", "head", count=7, sides=7, sub=1, fuse="blood")
    put(m, [head((2, 6.4, -8)), head((7.0, 4.6, -13.5)), head((9.4, 0, -15.6)), head((7.0, -4.6, -13.5)), head((2, -6.4, -8))], [2.6, 3.2, 4.2, 3.2, 2.6], "gore", "jaw", count=16, sides=9, sub=1)
    for y, long in ((-3.6, 20), (-0.8, 32), (2.0, 24), (4.4, 14)):
        put(m, [head((8.0, y, -13)), head((10.4, y, -15)), head((10.6, y * 1.1, -20)), head((9.4, y * 1.2, -13 - long))], [2.4, 3.0, 2.2, 0.6], "gore", "jaw", count=11, sides=8, sub=1)
    # It has not quite decided to stay: it drips upwards, like a flame
    for k, (a, long, back) in enumerate(((100, 15, 12), (132, 20, 20), (164, 24, 27), (196, 22, 29), (228, 20, 19), (260, 15, 12), (180, 14, 38))):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        wave = 4 * math.sin(k * 2.1)
        put(m, [head((6 * c - 1, 6 * v, 2)), head((8.5 * c - 2 - back * 0.25, 8.6 * v, 8)), head((8 * c - 2 - back * 0.55, 8.4 * v + wave, 8 + long * 0.45)), head((6 * c - 2 - back * 0.9, 7.0 * v - wave * 0.6, 8 + long * 0.85))], [5.2, 5.6, 3.4, 0.3], "gore", "head", count=12, sides=8, sub=1, fuse="blood")
        if k % 2:
            m.add(ball(1.9, 1.7, 2.5, 8, 6), "gore", head((6 * c - 3 - back, 7.4 * v, 13 + long * 0.9)), bone="head", sub=1)

    # The crown. It is the one thing on him that is his
    place = frame_at((4.6, 0, 158), (1, 0, 0.10), (-0.10, 0, 1), 1.08)
    band = [[place((r * math.cos(a), r * 0.94 * math.sin(a), z)) for a in arc(29)] for z, r in ((-1.5, 13.2), (3, 13.8), (7.5, 14.4))]
    m.add(sheet(band, 2.4), "metal", bone="head", sub=1, share=1.5, **gold)
    for z, r in ((-1.8, 14.0), (7.6, 15.0)):
        rim(m, [place((r * math.cos(a), r * 0.94 * math.sin(a), z)) for a in arc(19)[:-1]], 1.2, "head", closed=True, count=28, **gold)
    for i in range(10):
        a = math.tau * i / 10
        long = (27, 13, 21, 13, 21, 5, 21, 13, 21, 13)[i]
        c, v = math.cos(a), math.sin(a)
        put(m, [place((13.6 * c, 12.8 * v, 6)), place((14.8 * c, 14.0 * v, 7 + long * 0.45)), place(((15.4 + long * 0.20) * c, (14.6 + long * 0.20) * v, 7 + long))], [4.0, 2.9, 0.1 if long > 5 else 2.2], "metal", "head", count=8, sides=8, flat=0.6, sub=0, share=1.4, **gold)
        if i % 2 == 0:
            m.add(ball(2.4, 2.4, 3.0, 9, 7), "glass", place((14.6 * c, 13.8 * v, 3.0)), bone="head", sub=1, share=0.6, color=(0.95, 0.06, 0.08))
    for a, long in ((22, 15), (-30, 20), (64, 13), (-78, 17), (150, 15)):
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [place((13.6 * c, 12.8 * v, 6)), place((15.0 * c, 14.0 * v, 2)), place((14.8 * c, 13.9 * v, 2 - long * 0.5)), place((14.0 * c, 13 * v, 2 - long))], [2.4, 2.6, 1.8, 0.3], "gore", "head", count=9, sides=7, sub=0)

    # His cup. It was his brother's head, and it is full, and it always will be
    cx, cy, cz = m.joints["hand"]
    at = lambda a, r, z: (cx + 5 + r * math.cos(a), cy - 2 + r * math.sin(a), cz + z)
    m.add(loft([(cx + 5, cy - 2, cz - 14, 0, 0), (cx + 5, cy - 2, cz - 13.5, 7.5, 7.5), (cx + 5, cy - 2, cz - 11, 3.2, 3.2), (cx + 5, cy - 2, cz - 1, 2.4, 2.4), (cx + 5, cy - 2, cz + 5, 3.4, 3.4), (cx + 5, cy - 2, cz + 8, 8.5, 8.5), (cx + 5, cy - 2, cz + 14, 11.4, 11.4), (cx + 5, cy - 2, cz + 21, 11.8, 11.8), (cx + 5, cy - 2, cz + 20, 10.2, 10.2), (cx + 5, cy - 2, cz + 16, 0, 0)], 18), "metal", bone="palm_l", sub=1, share=1.6, **gold)
    rim(m, [at(a, 12.0, 21) for a in arc(15)[:-1]], 1.3, "palm_l", closed=True, count=22, **gold)
    m.add(ball(10.6, 10.6, 3.0, 14, 7), "gore", at(0, 0, 19.5), bone="palm_l", sub=1)
    little_skull(m, at(0, 9.5, 13), (1, 0, 0), (0, 0, 1), 5.0, "palm_l", "cup", colors="BONES")
    for k, a in enumerate((0.7, -0.9, 2.2, 3.6)):
        long = (26, 20, 15, 22)[k]
        put(m, [at(a, 9.5, 20), at(a, 13.2, 20.5), at(a, 13.2, 14), at(a, 12.0, 20 - long)], [2.2, 2.4, 2.0, 0.7], "gore", "palm_l", count=10, sides=7, sub=0)

    # The sword that he had made for the feast
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 30, y, z), (x - 12, y, z), (x + 9, y, z)], [2.9, 3.4, 3.1], "cured", "weapon", count=10, sides=10, sub=1, colors="CRIMSONS", tint=(0.6, 0.5, 0.55))
    m.add(ball(6.0, 6.0, 6.0, 12, 9), "metal", (x - 34, y, z), bone="weapon", sub=1, **gold)
    for way in (1, -1):
        put(m, [(x + 11, y, z), (x + 10, y, z + 12 * way), (x + 15, y, z + 23 * way), (x + 27, y, z + 28 * way)], [5.2, 4.2, 3.4, 0.2], "metal", "weapon", count=12, sides=9, sub=1, **gold)
    little_skull(m, (x + 12, y - 2.5, z), (0.1, -1, 0), (1, 0, 0), 5.2, "weapon", "guard", colors="BONES")
    long = 104
    wide = ((0, 8), (0.07, 10.5), (0.16, 9.6), (0.26, 9.2), (0.38, 9.4), (0.50, 10.0), (0.62, 11.2), (0.73, 13.2), (0.82, 14.4), (0.90, 11.4), (0.96, 5.5))
    chips = ((long * 0.20, 1, 3.4), (long * 0.47, -1, 4.2), (long * 0.66, 1, 3.6))
    m.add(edge_blade([*((long * t, -w, w) for t, w in wide), (long, 0, 0)], 4.0, 0.3, notches=chips), "honed", (x + 13, y, z), bone="weapon", sub=0, share=1.8)
    m.add(edge_blade([*((long * t, -w * 0.66, w * 0.66) for t, w in wide[:-1]), (long * 0.94, 0, 0)], 6.4, 0.4), "plate", (x + 13, y, z), bone="weapon", sub=0, share=1.3, **black)
    for side in (1, -1):
        # A groove for it to run down to his hands
        put(m, [(x + 18, y + 2.6 * side, z), (x + 45, y + 3.2 * side, z + 0.8), (x + 72, y + 3.2 * side, z - 0.6), (x + 98, y + 2.4 * side, z)], [0.8, 1.9, 1.9, 0.5], "gore", "weapon", count=14, sides=7, sub=0)
    for i in range(3):
        u = x + 62 + 17 * i
        put(m, [(u - 5, y, z - 8), (u, y, z - 13), (u + 2, y, z - 17 - 5 * (i % 2))], [4.5, 2.4, 0.3], "gore", "weapon", count=7, sides=7, sub=0)

    m.blood((26, 4, 92), 17, 1.0)
    m.blood((32, 0, 20), 28, 1.0)
    m.blood((-60, 0, 8), 40, 1.0)
    m.blood((x + 100, y, z), 30, 1.0)
    m.blood((cx + 8, cy, cz - 6), 13, 0.9)
    for part in m.parts:
        if part["paint"] == "metal" and part["rules"].get("colors") == "WEATHERED":
            part["paint"] = "plate"
        # Facets of the cage would shine as a grid
        if part["paint"] == "plate" and part["sub"] == 1:
            part["sub"] = 3
    m.fine = {"blood": 0.8}
    giant(m, 112, mud=10)
    scaled(m, 1.8, 1.7)
