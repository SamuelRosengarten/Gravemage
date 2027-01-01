"""The Oathbroken, rebuilt to the standard of sculpted.py: real armour on a body that is half a skeleton by now.

The bones keep the names and the order of courtiers.oathbroken, so that its clips, the gore and the weapons go on working.
"""

import math
import random

import numpy as np

from acting import unit
from anatomy import arm_bones, crumple, drape, grip, panel, tube
from brood import frame_at, moved, on_body, put
from courtiers import human_bones
from figures import along, around_legs, edge_blade, loft, sheet, skirt
from monstrous import drip, near_to, prick, skull, tooth
from rpg_mesh import ball, box

GLOW = (0.06, 0.62, 1.0)


def rim(m, points, radius, bone, paint="metal", closed=False, count=None, **options):
    """A rolled edge, which is what the light catches on armour."""
    line = [*points, points[0]] if closed else points
    put(m, line, [radius] * 3, paint, bone, count=count or len(line) * 3, sides=6, sub=0, **options)


def ring_at(x, y, z, rx, ry, start=0, end=360, steps=14, tilt=0.0):
    return [(x + rx * math.cos(a), y + ry * math.sin(a), z + tilt * math.cos(a)) for a in (math.radians(start + (end - start) * i / steps) for i in range(steps + 1))]


def rivets(m, points, size, bone, **options):
    for p in points:
        m.add(ball(size, size, size, 7, 5), "metal", p, bone=bone, sub=0, share=0.5, **options)


def long_bone(m, a, b, radius, bone, bend=(0, 0, 0)):
    a, b, bend = (np.array(p, float) for p in (a, b, bend))
    way = lambda t: tuple(a + (b - a) * t + bend * math.sin(math.pi * t))
    put(m, [way(t) for t in (0, 0.08, 0.2, 0.5, 0.8, 0.92, 1)], [radius * k for k in (1.3, 1.75, 1.0, 0.82, 1.0, 1.65, 1.2)], "bone", bone, count=16, sides=9, sub=1)


def finger_bones(m, at, way, bone, side, size=1.0):
    """A hand of bones, closed around something."""
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    across = np.array([-way[1], way[0], 0.0])
    for i in range(4):
        start = at + np.array([0, 0, 3.0 - i * 2.0]) * size
        points = [start, start + way * 4 * size, start + way * 7 * size - across * side * 1.5, start + way * 7.5 * size - across * side * 4.5, start + way * 5 * size - across * side * 6.5]
        put(m, [tuple(p) for p in points], [0.9 * size, 1.15 * size, 0.85 * size, 1.0 * size, 0.6 * size], "bone", bone, count=12, sides=6, sub=0)


def oathbroken(m):
    """He swore that he would hold the line, and then he ran. They tore out the jaw that he swore with and nailed it to his shield. The pike went
    through him later, and made no difference: he is holding the line now."""
    from heroes import closed_hands, mirrored, plates, shell, strap, trousers, wraps, yoke

    joints = dict(hip=(0, 9.5, 68), knee=(4, 11, 38.5), ankle=(-1, 12, 8), shoulder=(0, 19.5, 111), elbow=(-3, 28.5, 85.5), hand=(14, 32, 63))
    human_bones(m, neck=116, **joints)
    for name, at, parent in (("cape1", (-14, 0, 110), "body"), ("cape2", (-20, 0, 86), "cape1"), ("cape3", (-24, 0, 62), "cape2"), ("plume1", (-4, 0, 149), "head"), ("plume2", (-18, 0, 150), "plume1"),
                             ("fist_l", joints["hand"], "fore_l"), ("fist_r", (14, -32, 63), "fore_r"), ("rag1", (15, 0, 70), "hips"), ("rag2", (17, 0, 50), "rag1")):
        m.bone(name, at, parent)
    m.chain(["cape1", "cape2", "cape3"], (-27, 0, 34), 0.16, 1.0, behind=5)
    m.chain(["plume1", "plume2"], (-31, 0, 138), 0.4, 0.8)
    m.chain(["rag1", "rag2"], (19, 0, 28), 0.3, 0.9)
    m.open_left, m.bar_left, m.extra, m.elbows = False, (0.0, 0.0, 1.0), closed_hands, (-0.8, 0.46, -0.40)
    steel, brass = dict(colors="WEATHERED", rust=0.62, tint=(0.86, 0.88, 0.94)), dict(colors="BRASSES", rust=0.35, tint=(0.82, 0.76, 0.74))
    red = dict(colors="CRIMSONS", tint=(0.76, 0.62, 0.68))
    chance = random.Random(12)
    r, f = mirrored(-1), mirrored(1)

    # The leg that is still a knight's
    trousers(m, -1, "mail", (9.8, 8.4, 6.2, 5.6), 24, 3, 0.2, share=0.45)
    thigh = [(3.4, -10.8, 45, 7.4, 7.2), (2.4, -10.6, 54, 8.6, 8.1), (1.0, -10.0, 65, 9.5, 8.8)]
    shell(m, thigh, 45, 65, -120, 120, "leg_r", "plate", thick=1.2, out=0.5, ridge=1.2, rows=8, columns=20, **steel)
    rim(m, [on_body(thigh, a, 45.4, 0.9) for a in range(-120, 121, 20)], 0.7, "leg_r", "plate", **brass)
    m.add(ball(7.2, 6.8, 6.6, 18, 12), "plate", r(5.0, 11, 38.8), bone="shin_r", sub=1, **steel)
    m.add(ball(6.6, 6.5, 3.8, 16, 8), "plate", r(3.6, 11, 44), bone="leg_r", sub=1, share=0.6, **steel)
    put(m, [r(11, 11, 42), r(15, 11, 41), r(19, 11, 42.5)], [2.3, 1.5, 0.1], "plate", "shin_r", count=6, sides=8, sub=1, **steel)
    calf = [(-0.9, -12, 8, 5.4, 5.2), (-0.6, -11.9, 15, 5.5, 5.3), (0.2, -11.5, 25, 7.3, 6.9), (2.2, -11.2, 34, 6.8, 6.6)]
    m.add(loft(calf, 20), "plate", bone="shin_r", sub=1, **steel)
    for z in (9.5, 33):
        rim(m, [on_body(calf, a, z, 0.5) for a in range(0, 360, 24)], 0.7, "shin_r", "plate", closed=True, **brass)
    strap(m, r(0, 11.8, 23), r(0, 11.8, 19), 0.5, 7.0, "shin_r", -1, 0.9, tint=(0.62, 0.56, 0.56))
    for x, z, size, high in ((-4.0, 4.4, 4.7, 4.6), (1.0, 4.8, 4.9, 4.5), (6.0, 4.1, 4.5, 3.6), (10.6, 3.4, 3.9, 2.8)):
        m.add(([(a, b, max(c, -2.8)) for a, b, c in ball(4.2, size, high, 16, 10)[0]], ball(4.2, size, high, 16, 10)[1]), "plate", r(x, 12.2 + 0.08 * (x + 4), z), (0, 10, 0), bone="foot_r", sub=1, share=0.7, **steel)
    put(m, [r(12, 13.4, 2.9), r(17, 13.8, 2.4), r(21.5, 13.8, 3.6)], [3.0, 1.8, 0.2], "plate", "foot_r", count=6, sides=9, sub=1, **steel)

    # And the one the crows have had since
    shape, path = tube([f(0, 8.6, 70), f(0.8, 9.8, 61), f(2.8, 10.6, 50), f(4.0, 11, 42)], [8.0, 8.4, 7.0, 7.6], crumple([(0.3, 0.15, 0.7), (0.9, 0.1, 0.5)], 7, 0.4, 3.2), rows=20, columns=20, thick=1.0)
    ragged = [(x, y, z + (5.5 * max(0.0, math.sin(math.atan2(y - 11, x - 4) * 3 + 1)) + 2.5 * max(0.0, math.sin(math.atan2(y - 11, x - 4) * 7)) if z < 45 else 0)) for x, y, z in shape[0]]
    m.add((ragged, shape[1]), "wool", bone="leg_l", path=path, sub=1, colors="PELTS", tint=(0.66, 0.60, 0.62), share=0.7)
    long_bone(m, (2.6, 10.6, 52), (4, 11, 40.5), 2.5, "leg_l", (0.3, 0, 0))
    m.add(ball(3.0, 2.6, 3.3, 10, 8), "bone", (7.4, 11, 39), bone="shin_l", sub=1)
    long_bone(m, (4, 10.4, 37.5), (-0.6, 11.2, 9), 2.3, "shin_l", (1.8, 0, 0))
    long_bone(m, (2.6, 13.6, 36.5), (-1.2, 13.8, 9), 1.2, "shin_l", (-0.6, 1.0, 0))
    put(m, [(1.0, 11.6, 50), (-1.6, 11.8, 41), (-3.6, 12, 30), (-3.0, 12, 20), (-3.2, 11.9, 9)], [1.4, 2.0, 2.9, 1.5, 0.7], "flesh", along(["leg_l", "shin_l"], [43, 36]), count=14, sides=9, sub=1)
    put(m, [(6, 9.6, 38), (4.6, 9.0, 28), (2.6, 9.8, 17)], [0.8, 1.4, 0.4], "flesh", "shin_l", count=8, sides=7, sub=0)
    wraps(m, (1.2, 12, 23), (-0.6, 12, 11), 4.0, 3.6, 3.2, "shin_l", 1.15, "wool", colors="HEMPS", tint=(0.8, 0.74, 0.72))
    m.add(ball(4, 3.2, 3.2, 10, 7), "bone", (-3.6, 12, 4), bone="foot_l", sub=1)
    for i in range(5):
        y = 9.2 + i * 1.6
        put(m, [(0, 10.8 + i * 0.5, 6), (6, y, 4.6), (10.5, y * 1.02, 2.6), (14.8 - abs(i - 1) * 0.8, y * 1.04, 1.3)], [1.2, 1.0, 1.15, 0.6], "bone", "foot_l", count=9, sides=6, sub=0)

    # A trunk that has dried out in its quilted coat
    spine = along(["hips", "body"], [64, 80])
    trunk = [(0, 0, 60, 10.0, 13.0), (0, 0, 68, 11.0, 13.8), (0, 0, 78, 9.6, 12.0), (0.3, 0, 90, 11.2, 14.8), (0, 0, 102, 11.8, 17.0), (-1, 0, 109, 9.8, 15.6), (-1, 0, 114, 6.8, 8.0), (-1, 0, 116, 0, 0)]
    m.add(loft(trunk, 22), "wool", bone=spine, sub=2, colors="HEMPS", tint=(0.62, 0.55, 0.52), share=0.5)
    m.add(drape([(0, 11.8, 14.8, 75), (0.6, 13.4, 16.6, 66), (1.0, 14.6, 18.2, 56), (1.2, 15.4, 19.2, 45)], 5, 9, 1.2, 56, 12, thick=1.1, tear=6, lining=0.8), "mail", bone=around_legs(70, 46, 0.72), sub=1, share=0.7)
    plate = [(0.6, 0, 75, 11.6, 14.0), (1.0, 0, 82, 12.6, 15.2), (2.4, 0, 94, 15.4, 18.0), (2.0, 0, 103, 15.2, 18.6), (0.2, 0, 110, 11.6, 16.0), (-0.4, 0, 114, 9.0, 10.6)]
    torn = lambda a, z: 18 < a < 88 and abs((a - 52) / 30) ** 1.7 + abs((z - 90 - 0.08 * (a - 52)) / 10.5) ** 1.7 < 1.0 + 0.30 * math.sin(a * 0.35) * math.sin(z * 0.8)
    shell(m, plate, 75, 113.5, 0, 360, "body", "plate", ridge=2.4, rows=20, columns=58, thick=1.3, gone=torn, share=1.35, **steel)
    rim(m, [on_body(plate, a, 75.5, 0.8) for a in range(0, 360, 20)], 0.9, "body", "plate", closed=True, **brass)
    rim(m, [on_body(plate, a, 113.6, 0.5) for a in range(0, 360, 20)], 1.0, "body", "plate", closed=True, **brass)
    for side in (1, -1):
        for k in range(3 if side < 0 else 0):
            put(m, [on_body(plate, side * (22 + 15 * k + t * (12 + 7 * k)), 79 + 26 * t, 0.5) for t in (0, 0.3, 0.6, 1)], [0.2, 0.7, 0.75, 0.2], "plate", "body", count=11, sides=6, sub=0, **steel)
    # What one sees through the hole
    m.add(ball(7.4, 8.4, 11.5, 14, 10), "gore", (4.0, 7.4, 90), bone="body", sub=1, dark=0.42)
    for i in range(5):
        put(m, [on_body(trunk, a, 99 - i * 4.3 - (a - 10) * 0.05, 1.1) for a in (8, 30, 52, 74, 96)], [0.9, 1.45, 1.5, 1.4, 1.0], "bone", "body", count=12, sides=7, sub=0)
    for a, z, turn in ((22, 84, -0.6), (26, 98, 0.5), (46, 101, 1.0), (80, 97, 0.4), (84, 86, -0.5), (52, 79.5, -1.0)):
        x, y, z = on_body(plate, a, z, 0.3)
        c, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        put(m, [(x, y, z), (x + 2.6 * c, y + 2.6 * v, z + 1.6 * turn), (x + 4.2 * c, y + 4.2 * v, z + 4.6 * turn)], [2.6, 1.9, 0.15], "plate", "body", count=5, sides=6, flat=0.32, sub=0, **steel)
    for y, long in ((7, 14), (10.5, 23), (13, 10)):
        drip(m, (13.4 - 0.35 * (y - 7), y, 82), long, 1.35, spine, long)

    # The pike goes in between the shoulders and comes out of it
    a, b = np.array((-52, 19, 127.0)), np.array((29, 8.0, 90.0))
    way = unit(b - a)
    put(m, [tuple(a), tuple(a + (b - a) * 0.35 + (0, 0, -0.6)), tuple(a + (b - a) * 0.7), tuple(b - way * 4)], [1.35, 1.45, 1.4, 1.3], "wood", "body", count=14, sides=8, sub=0)
    for k in range(5):
        c = math.tau * k / 5
        side = np.cross(way, (0, 0, 1.0)) * math.cos(c) + np.cross(way, np.cross(way, (0, 0, 1.0))) * math.sin(c)
        prick(m, tuple(a + side * 0.5), tuple(-way + side * 0.35), 5 + 3 * (k % 2), 0.9, "body", colors="HORNS", share=0.5)
    near = frame_at(tuple(b - way * 6), tuple(way), (0.2, -0.3, 1), 1.0)
    m.add(moved(near, edge_blade([(0, -1.4, 1.4), (3, -3.2, 3.2), (10, -1.9, 1.9), (17, 0, 0)], 1.9)), "plate", bone="body", sub=0, **steel)
    m.add(ball(3.6, 3.6, 2.4, 10, 7), "flesh", (-13.5, 12.0, 106), (0, 60, -14), bone="body", sub=1)
    # A company flag is still on it, or the half of one
    flag = []
    for i in range(7):
        p = a + (b - a) * (0.05 + 0.050 * i)
        flag.append([tuple(p + np.array((0.5 * math.sin(i * 1.3 + t * 3) - 3 * t, 2.2 * t * math.sin(i * 1.1 + 4 * t), -1.0 - (17 + 5 * math.sin(i * 2.4)) * t))) for t in (0, 0.25, 0.5, 0.75, 1)])
    m.add(sheet(flag, 0.9), "wool", bone="body", sub=1, pattern=lambda q: q[:, 2] > 113, second="HEMPS", share=0.8, **red)

    # The surcoat of the order, and what he swore, nailed where he can read it
    for name, sign, seed in (("rag", 1, 5),):
        bone = along(["hips", "rag1", "rag2"], [74, 62, 42])
        m.add(panel([(14.2, -2, 7.6, 74.5), (17.0, -2, 9.0, 64), (19.0, -1.5, 10.4, 48), (20.0, -1, 10.6, 24)], seed, 4, 1.9, 30, 18, tear=15, way=1, curl=0.10), "wool", bone=bone, sub=1, share=1.3, fade=(52, 20), pattern=lambda q: np.abs(q[:, 1] + 1.8) < 2.1, second="IVORIES", **red)
    for start, end, seed in ((104, 176, 8), (184, 256, 11), (42, 84, 4)):
        m.add(drape([(0, 13.2, 16.2, 75), (0.4, 15.0, 18.4, 62), (0.6, 16.8, 20.4, 46), (0.4, 18, 21.6, 27)], seed, 11, 1.9, 24, 14, math.radians(start), math.radians(end), tear=15, thick=1.0, lining=0.6), "wool", bone=around_legs(68, 34, 0.85), sub=1, share=0.55, fade=(52, 20), **red)
    ring = [on_body(plate, a, 74.5 - 1.6 * math.sin(math.radians(a)), 1.4) for a in range(0, 361, 18)]
    m.add(sheet([[(x + k * math.cos(math.radians(i * 18)), y + k * math.sin(math.radians(i * 18)), z + h) for i, (x, y, z) in enumerate(ring)] for h, k in ((2.1, 0), (0.8, 0.5), (-0.8, 0.5), (-2.1, 0))], 1.1), "cured", bone="hips", sub=1, colors="STRAPS", tint=(0.62, 0.56, 0.56))
    m.add(moved(frame_at((15.8, -1, 74.3), (1, 0, 0), (0, 0, 1), 1.0), box(1.6, 6.6, 6.0, 0.3)), "plate", bone="hips", sub=0, bevel=0.5, **brass)
    m.add(box(5, 7, 7.5, 0.35), "cured", (4, 18.4, 66), (8, 0, 76), bone="hips", sub=1, colors="STRAPS", tint=(0.8, 0.74, 0.7))
    oath = [[tuple(np.array(on_body(plate, -22 - 24 * u + 2 * t, 103 - 15 * t + 1.0 * u, 1.3 + 1.2 * t * abs(u - 0.5) + (1.6 * (t - 0.8) if t > 0.8 else 0)))) for u in (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
    m.add(sheet(oath, 0.5), "wool", bone="body", sub=1, colors="HEMPS", tint=(1.0, 0.95, 0.86), pattern=lambda q: (np.sin(q[:, 2] * 3.6) > 0.55) & (q[:, 2] > 91.5) & (q[:, 2] < 101), second="SOOTS", share=0.8)
    x, y, z = on_body(plate, -34, 102, 2.2)
    m.add(ball(1.3, 1.3, 1.3, 8, 6), "plate", (x, y, z), bone="body", sub=0, colors="IRONS", rust=0.3)
    x, y, z = on_body(plate, -33, 89.5, 2.8)
    m.add(moved(frame_at((x, y, z), (0.84, -0.54, 0), (0, 0, 1), 1.0), ball(0.9, 2.2, 2.2, 10, 7)), "gore", bone="body", sub=1, dark=0.9)

    # The sword arm is iron down to the fingers, and the sword has been wired to it
    arm_a, arm_b = np.array((-3, -28.5, 85.5)), np.array((14, -32.0, 63))
    way = unit(arm_b - arm_a)
    shape, path = tube([r(0, 14, 112), r(0, 19.5, 109.5), r(-1.5, 24.6, 98), tuple(arm_a), tuple(arm_a + (arm_b - arm_a) * 0.8)], [6.2, 6.2, 5.2, 4.9, 4.0], crumple([(0.66, 0.1, 0.3)], 3, 0.15, 3.0), rows=24, columns=18)
    m.add(shape, "mail", bone=arm_bones(m, "r"), path=path, sub=1, share=0.45)
    put(m, [r(-1.3, 24.0, 99), r(-2.0, 26.0, 94), r(-2.6, 27.4, 90)], [6.2, 6.1, 5.6], "plate", "arm_r", count=6, sides=16, sub=1, **steel)
    m.add(ball(6.1, 5.9, 5.7, 16, 11), "plate", tuple(arm_a + (-0.4, -0.3, 0)), bone="fore_r", sub=1, share=0.8, **steel)
    put(m, [tuple(arm_a + (-3, -1, 0)), tuple(arm_a + (-8, -2.4, 0.5)), tuple(arm_a + (-13, -3.4, 2.4))], [2.9, 1.9, 0.12], "plate", "fore_r", count=6, sides=8, sub=1, **brass)
    put(m, [tuple(arm_a + way * 5), tuple(arm_a + way * 12), tuple(arm_a + way * 20)], [5.3, 5.2, 4.1], "plate", "fore_r", count=9, sides=16, sub=1, **steel)
    shape, path = tube([tuple(arm_a + way * 14), tuple(arm_a + way * 18), tuple(arm_a + way * 23)], [7.0, 5.9, 4.3], None, rows=7, columns=18, thick=1.0)
    m.add(shape, "plate", bone="fore_r", path=path, sub=1, share=0.7, **steel)
    grip(m, -1, "plate", 1.14, nails=False, **steel)
    plates(m, -1, 4, 13.0, (-0.6, 21.2, 112), (-0.3, 2.0, -5.0), 15, 0.84, flute=0.06, **steel)
    rim(m, [r(-0.6 + 14.0 * math.cos(c), 21.2 + 13.6 * math.sin(c) * math.cos(0.26), 112 - 13.6 * math.sin(c) * math.sin(0.26)) for c in (math.tau * k / 22 for k in range(22))], 0.95, "arm_r", "plate", closed=True, **brass)
    for x, y, z, lean in ((-6, 22, 122.5, -0.25), (0.5, 24, 123, 0.0), (7, 22, 121.5, 0.25)):
        put(m, [r(x, y, z - 2), r(x + lean * 6, y + 3, z + 4), r(x + lean * 12, y + 4.5, z + 10.5)], [2.2, 1.5, 0.1], "plate", "arm_r", count=6, sides=8, sub=1, **steel)
    x, y, z = 14, -32, 63
    for i in range(4):
        put(m, [(x - 5.5 + 3.2 * i + 1.3 * math.sin(c), y + 6.0 * math.cos(c) - 1.0, z + 0.4 + 6.4 * math.sin(c)) for c in (math.tau * k / 14 for k in range(15))], [0.55] * 3, "plate", "weapon", count=26, sides=5, sub=0, share=0.5, **{**steel, "rust": 1.0})
    put(m, [(x - 11, y, z), (x + 8, y, z)], [1.7, 1.7], "cured", "weapon", count=6, sides=10, colors="STRAPS", tint=(0.6, 0.55, 0.55))
    m.add(ball(3.3, 3.3, 3.3, 12, 8), "plate", (x - 13, y, z), bone="weapon", sub=1, **brass)
    put(m, [(x + 12, y, z - 14.5), (x + 9.4, y, z - 7.5), (x + 8.8, y, z), (x + 9.4, y, z + 7.5), (x + 12, y, z + 14.5)], [2.3, 1.5, 2.1, 1.5, 2.3], "plate", "weapon", count=14, sides=8, sub=1, **brass)
    w, long = 5.4, 84
    profile = [(0, -w * 0.9, w * 0.9), (long * 0.12, -w, w), (long * 0.3, -w * 0.96, w * 0.96), (long * 0.5, -w * 0.9, w * 0.9), (long * 0.7, -w * 0.84, w * 0.84), (long * 0.88, -w * 0.72, w * 0.72), (long, 0, 0)]
    m.add(edge_blade(profile, 2.8, notches=((long * 0.2, 1, 1.0), (long * 0.42, -1, 1.5), (long * 0.6, 1, 1.3))), "plate", (x + 9, y, z), bone="weapon", sub=0, share=2.4, **steel)
    put(m, [(x + 9, y, z), (x + 9 + long * 0.35, y, z), (x + 9 + long * 0.66, y, z)], [1.7, 1.55, 0.5], "plate", "weapon", count=8, sides=6, sub=0, colors="SOOTS", rust=0.9)
    m.blood((x + 9 + long * 0.82, y, z), 27, 0.9)

    # Of the other arm there are the bones and a little string
    m.add(ball(6.2, 6.4, 5.6, 12, 9), "flesh", (-0.6, 18.8, 109.6), bone=yoke(10, 20, 0.9), sub=1)
    long_bone(m, (0, 19.6, 110), (-3, 28.3, 87.5), 2.4, "arm_l", (-0.8, 1, 0))
    long_bone(m, (-3, 27.8, 84), (11, 31, 66), 1.7, "fore_l", (0, 0.8, 1.2))
    long_bone(m, (-3, 30, 84), (11.6, 33.4, 66.4), 1.3, "fore_l", (0, 0.8, -1.4))
    put(m, [(0.6, 20, 108), (1.2, 25, 97), (-1.4, 28, 88)], [2.6, 2.4, 0.7], "flesh", "arm_l", count=9, sides=8, sub=1)
    put(m, [(-2.5, 28.6, 82), (2.5, 29.6, 75), (8, 31.4, 69)], [1.0, 2.0, 0.5], "flesh", "fore_l", count=8, sides=7, sub=1)
    shape, path = tube([f(-0.6, 13, 113), f(-0.6, 19, 111), f(-1.4, 23.5, 102), f(-2.4, 26, 95)], [7.0, 7.4, 6.8, 7.4], crumple([(0.5, 0.2, 0.5)], 9, 0.3, 3.0), rows=16, columns=20, thick=1.0)
    m.add(([(x, y, z + (5 * max(0.0, math.sin(math.atan2(y - 26, x + 2) * 4)) if z < 97 else 0)) for x, y, z in shape[0]], shape[1]), "mail", bone=arm_bones(m, "l"), path=path, sub=1, share=0.6)
    grip(m, 1, "bone", 0.98, nails=False, tight=0.9, bar="z", thumb=True)

    # The shield: five planks that held, one that did not, and his own word in the middle of it
    x, y, z = 14, 32, 63
    board = lambda v: 19.5 * (1 if v > 2 else max(0.0, 1 - ((2 - v) / 34.0) ** 2.0))
    bow = lambda u: -0.012 * u * u
    for i in range(6):
        low, high = -19.5 + i * 6.5 + 0.25, -13 + i * 6.5 - 0.25
        middle = (low + high) / 2
        top, bottom = 20.0 + 0.8 * math.sin(i * 2.2), 2 - 34 * math.sqrt(max(0.0, 1 - abs(middle) / 19.5))
        if i == 5:
            top = 4.0
        elif i == 4:
            top = 13.5
        m.add(box(2.4, high - low, top - bottom, 0.12), "wood", (x + 6.4 + bow(middle), y + middle, z + (top + bottom) / 2), (0, 0, -middle * 1.35), bone="palm_l", sub=0, bevel=0.5, path=[(x, y, z - 20), (x, y, z + 20)],
              pattern=lambda q: (q[:, 1] < 32) == (q[:, 2] > 63), second="CRIMSONS", base="HEMPS", tint=(0.86, 0.80, 0.80), share=0.9)
    edge = [(-19.5, 20), (-19.6, 9), (-19.2, 0), (-16.5, -12), (-10.5, -23), (0, -32.5), (10.5, -23), (16.5, -12), (19.2, -2), (19.4, 3.5)]
    rim(m, [(x + 7.0 + bow(u), y + u, z + v) for u, v in edge], 1.5, "palm_l", "plate", count=40, **steel)
    rim(m, [(x + 7.0 + bow(u), y + u, z + v) for u, v in ((-19.5, 20), (-10, 21), (0, 20.6), (6, 21))], 1.5, "palm_l", "plate", count=12, **steel)
    for v in (11, -9):
        put(m, [(x + 8.2 + bow(u), y + u, z + v) for u in ((-19, -8, 4, 11 if v > 0 else 17))], [1.4] * 3, "plate", "palm_l", count=10, sides=7, flat=0.5, sub=0, **steel)
        rivets(m, [(x + 9.0 + bow(u), y + u, z + v) for u in (-15, -7, 1, 9)], 0.95, "palm_l", **steel)
    jawed = frame_at((x + 10.6, y - 1.5, z + 1.5), (0.94, 0, 0.34), (-0.34, 0.10, 0.94), 1.18)
    put(m, [jawed(p) for p in ((-7, 7.4, 6.5), (-5, 7.3, 0), (-1, 5.6, -3.4), (3.4, 2.6, -4.6), (4.2, 0, -4.7), (3.4, -2.6, -4.6), (-1, -5.6, -3.4), (-5, -7.3, 0), (-7, -7.4, 6.5))], [1.4, 2.0, 2.0, 2.0, 2.3, 2.0, 2.0, 2.0, 1.4], "bone", "palm_l", count=27, sides=9, sub=1, share=1.3)
    for i in range(9):
        c = math.radians(-66 + i * 16.5)
        if i not in (3, 7):
            tooth(m, jawed((-0.6 + 4.6 * math.cos(c), 4.4 * math.sin(c), -2.2)), tuple(jawed.axes[:, 2]), 3.0, 1.1, "palm_l")
    for side in (1, -1):
        p = jawed((-4.2, 7.3 * side, 1.0))
        put(m, [p, (p[0] + 3.4, p[1], p[2])], [1.5, 1.1], "plate", "palm_l", count=3, sides=7, sub=0, colors="IRONS", rust=0.5)
    m.blood((x + 9, y, z - 8), 12, 0.95)
    for dy, dz, tilt in ((-10, 15, 12), (9, -14, -10)):
        put(m, [(x + 5, y + dy, z + dz), (x + 19, y + dy + tilt * 0.3, z + dz + 4), (x + 28, y + dy + tilt * 0.5, z + dz + 6)], [0.6] * 3, "wood", "palm_l", count=6, sides=6, sub=0, share=0.6)
        for k in range(3):
            c = math.tau * k / 3
            put(m, [(x + 21, y + dy + tilt * 0.34, z + dz + 4.4), (x + 25, y + dy + tilt * 0.42 + 2.2 * math.cos(c), z + dz + 5.2 + 2.2 * math.sin(c)), (x + 29, y + dy + tilt * 0.5 + 1.8 * math.cos(c), z + dz + 6.2 + 1.8 * math.sin(c))], [0.3, 1.4, 0.5], "wool", "palm_l", count=5, sides=5, flat=0.25, sub=0, colors="HEMPS", share=0.5)

    # The head: a skull without its lower half, in a sallet
    m.add(loft([(-1, 0, 109, 12.0, 14.5), (0, 0, 114, 10.6, 11.4), (1.0, 0, 119.5, 8.4, 8.6), (1.2, 0, 124, 7.0, 7.4), (1.2, 0, 125, 0, 0)], 20), "mail", bone=along(["body", "head"], [111, 119]), sub=1, share=0.6)
    head = frame_at((5.2, 0, 131.5), (1, 0, -0.10), (0.10, 0, 1), 0.93)
    skull(m, head, "head", eyes=GLOW, glow=0.95, seed=5, lower=False, tint=(1.0, 0.96, 0.90))
    m.add(moved(head, ([(a + 2.0, b, c - 10.5) for a, b, c in ball(5.0, 4.6, 3.6, 12, 8)[0]], ball(5.0, 4.6, 3.6, 12, 8)[1])), "flesh", bone="head", sub=1)
    put(m, [head((3, 0.3, -10)), head((8, 0.8, -12.5)), head((9.6, 1.2, -18)), head((9.0, 1.0, -24)), head((9.6, 0.4, -27.5))], [2.2, 2.5, 2.3, 1.9, 0.5], "flesh", along(["body", "head"], [108, 117]), count=14, sides=9, flat=0.55, sub=0, tint=(1.0, 0.60, 0.74))
    for side in (1, -1):
        drip(m, head((4.5, 4.6 * side, -9.5)), 13 + 4 * side, 1.1, along(["body", "head"], [112, 120]), side)
        put(m, [head((1.5, 6.2 * side, -7)), head((2.5, 5.6 * side, -11)), head((2.5, 5.0 * side, -14 - side))], [1.2, 1.7, 0.4], "flesh", "head", count=6, sides=7, sub=0)
    helm = [(0.2, 0, 133.5, 13.4, 11.4), (0.6, 0, 137, 13.2, 11.3), (0.2, 0, 142, 12.0, 10.4), (-0.8, 0, 147, 9.0, 8.0), (-1.4, 0, 150, 4.8, 4.4), (-1.6, 0, 151, 0, 0)]
    m.add(loft([(0.2, 0, 139, 0, 0), (0.2, 0, 133.6, 11.9, 9.9), *helm], 28), "plate", bone="head", sub=1, share=1.6, **steel)
    put(m, [(14.6, 0, 136), (13.4, 0, 142.5), (7.0, 0, 149.6), (-2, 0, 152.2), (-10, 0, 148.5), (-14.2, 0, 139), (-16, 0, 132)], [0.9, 1.4, 1.6, 1.7, 1.5, 1.2, 0.6], "plate", "head", count=22, sides=8, sub=1, **steel)
    m.add(skirt([(0.0, 13.2, 11.3, 135.5), (-2.0, 16.0, 12.8, 130), (-4.6, 20.4, 14.4, 125.5)], 2, 0, 24, 0.0, math.radians(68), math.radians(292), 1.2), "plate", bone="head", sub=1, **steel)
    rim(m, [(-4.6 + 20.4 * math.cos(c), 14.4 * math.sin(c), 125.4) for c in (math.radians(d) for d in range(70, 292, 18))], 0.85, "head", "plate", **brass)
    rim(m, [(0.6 + 14.6 * math.cos(c), 12.4 * math.sin(c), 135.0 + 1.0 * math.cos(c)) for c in (math.radians(d) for d in range(-76, 77, 19))], 1.45, "head", "plate", **brass)
    m.gash([(8, -9.6, 141), (4, -8.0, 146), (0, -4, 150)], 1.6, 2.4)
    rivets(m, [(0.4 + 13.6 * math.cos(c), 11.7 * math.sin(c), 138.0) for c in (math.radians(d) for d in range(-165, 180, 30))], 0.75, "head", **brass)
    fan = along(["head", "plume1", "plume2"], [-2, -10, -24], 0)
    for i in range(11):
        v, high = -2.0 + 4.0 * ((i * 7) % 11) / 10, i / 10
        put(m, [(1 - 5 * high, v * 0.3, 150), (-3 - 4 * high, v, 156 + 4 * high), (-15, v * 1.6, 158 + 3.5 * high - 5 * (1 - high)), (-26, v * 2, 150 + 6 * high), (-33 - 3 * high, v * 2.4, 136 + 9 * high)], [1.4, 2.5, 2.7, 2.0, 0.12], "locks", fan, count=13, sides=7, flat=0.55, sub=1, colors="CRIMSONS", fuse="crest", tint=(0.95, 0.80, 0.82))

    # Half a cloak, from the shoulder that he still covers
    chains = along(["body", "cape1", "cape2", "cape3"], [112, 102, 78, 50])
    m.add(drape([(-1.5, 11.0, 15.5, 113), (-4, 13.0, 19.0, 104), (-7.5, 14.5, 21.5, 86), (-10.0, 15.5, 22.5, 64), (-12.0, 16.0, 23.0, 34)], 9, 9, 2.6, 46, 20, math.radians(118), math.radians(262), tear=22, thick=1.1, lining=1.0, early=0.25), "wool", bone=chains, sub=1, share=1.1, fade=(70, 30), **red)
    shape, path = tube([(-10, -16, 112), (-1, -16, 117.5), (8, -9, 116), (11.5, 0, 113), (8, 9, 114.5), (-1, 13.5, 116.5), (-10, 12, 113)], [3.0, 3.6, 3.4, 3.2, 3.2, 3.4, 2.8], crumple([(0.5, 0.5, 0.7)], 4, 0.5, 3.4), rows=34, columns=12)
    m.add(shape, "wool", bone="body", path=path, sub=1, share=0.7, **red)
    m.blood((15, 9, 88), 15, 1.0)
    m.blood((12, 0, 112), 13, 1.0)
    m.blood((20, -2, 34), 17, 0.85)
    m.blood((-16, 10, 106), 12, 0.9)
    m.blood((-22, -4, 44), 16, 0.7)
    m.mud = 20
    near_to(m, 0.56, 120)
