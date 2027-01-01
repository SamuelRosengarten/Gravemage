"""The Oathbroken of rank: the Veteran and the Captain. They belong to oathbound.oathbroken and are built with his tools, in the size of a man,
and then brought to their height in the game by grown.scaled(). The names of their bones are those of gravefolk.py, and more after them.
"""

import math
import random

import numpy as np

from acting import unit
from anatomy import arm_bones, braid, crumple, drape, grip, panel, sheet, tube
from brood import face, frame_at, hand, moved, on_body, put, strands
from courtiers import human_bones
from figures import along, around_legs, edge_blade, loft, skirt
from gallows_folk import links
from gravefolk import crescent, flip_y
from grown import arc, scaled, two_chains
from heroes import closed_hands, mirrored, plates, shell, trousers, yoke
from monstrous import drip, near_to, skull
from oathbound import rim, rivets
from rpg_mesh import ball, box

OATH = (0.06, 0.62, 1.0)


# Armour that is whole

def plate_leg(m, side, size, steel, trim, spike=1.0):
    """Mail, cuisse, knee with its wing, greave, spur and a shoe of plates. Follows the joints of the body."""
    s, f = ("l" if side > 0 else "r"), mirrored(side)
    (hx, hy, hz), (kx, ky, kz), (ax, ay, az) = (m.joints[k] for k in ("hip", "knee", "ankle"))
    trousers(m, side, "mail", (9.8 * size, 8.4 * size, 6.2 * size, 5.6 * size), 22, 3, 0.2, share=0.4)
    thigh = [(kx - 0.8, side * (ky - 0.2), kz + 6, 7.5 * size, 7.3 * size), ((hx + kx) / 2, side * (hy + ky) / 2, (hz + kz) / 2, 8.7 * size, 8.2 * size), (hx + 1, side * hy, hz - 3, 9.6 * size, 8.9 * size)]
    low, high = kz + 6.4, hz - 3
    shell(m, thigh, low, high, -130, 130, f"leg_{s}", "plate", thick=1.2, out=0.5, ridge=1.4, rows=8, columns=18, **steel)
    rim(m, [on_body(thigh, a, low + 0.3, 0.9) for a in range(-130, 131, 26)], 0.75, f"leg_{s}", "plate", **trim)
    m.add(ball(7.4 * size, 7.0 * size, 6.8 * size, 16, 11), "plate", f(kx + 1.0, ky, kz + 0.4), bone=f"shin_{s}", sub=1, **steel)
    m.add(ball(3.2 * size, 2.2, 6.0 * size, 10, 7), "plate", f(kx - 0.5, ky + 6.9 * size, kz + 1), (0, 20, 0), bone=f"shin_{s}", sub=1, share=0.6, **trim)
    if spike:
        put(m, [f(kx + 7 * size, ky, kz + 2), f(kx + 11 * size, ky, kz + 2), f(kx + (11 + 5 * spike) * size, ky, kz + 3 + 3 * spike)], [2.5 * size, 1.6 * size, 0.1], "plate", f"shin_{s}", count=6, sides=8, sub=1, **trim)
    calf = [(ax + 0.1, side * ay, az, 5.5 * size, 5.3 * size), (ax + 0.4, side * ay, az + 7, 5.7 * size, 5.5 * size), ((ax + kx) / 2 - 1.3, side * (ay + ky) / 2, (az + kz) / 2 + 2, 7.5 * size, 7.1 * size), (kx - 1.5, side * ky, kz - 4, 6.9 * size, 6.7 * size)]
    m.add(loft(calf, 18), "plate", bone=f"shin_{s}", sub=1, **steel)
    put(m, [on_body(calf, side * 4, z, 0.3) for z in (az + 1, az + 9, (az + kz) / 2 + 2, kz - 4)], [0.5, 0.9, 1.1, 0.5], "plate", f"shin_{s}", count=8, sides=6, sub=0, **steel)
    for z in (az + 1.5, kz - 5):
        rim(m, [on_body(calf, a, z, 0.5) for a in range(0, 360, 30)], 0.75, f"shin_{s}", "plate", closed=True, **trim)
    for x, z, r, h in ((-3.2, 4.4, 4.8, 4.7), (1.8, 4.8, 5.0, 4.6), (6.8, 4.1, 4.6, 3.7), (11.4, 3.4, 4.0, 2.9)):
        shape = ball(4.2 * size, r * size, h, 14, 9)
        m.add(([(a, b, max(c, -2.8)) for a, b, c in shape[0]], shape[1]), "plate", f(ax + x * size, ay + 0.2 + 0.08 * x, z), (0, 10, 0), bone=f"foot_{s}", sub=1, share=0.7, **steel)
    put(m, [f(ax + 13 * size, ay + 1.4, 2.9), f(ax + 18 * size, ay + 1.8, 2.4), f(ax + 23 * size, ay + 1.8, 3.8)], [3.1 * size, 1.9 * size, 0.2], "plate", f"foot_{s}", count=6, sides=9, sub=1, **steel)


def plate_arm(m, side, size, steel, trim, bar="x", cuff=1.0):
    """Mail sleeve, upper plate, elbow with a spike, and a gauntlet with a flaring cuff, closed around something."""
    s, f = ("l" if side > 0 else "r"), mirrored(side)
    a, b, c = (np.array(f(*m.joints[k]), float) for k in ("shoulder", "elbow", "hand"))
    down, way = unit(b - a), unit(c - b)
    shape, path = tube([tuple(a + (0, -side * 6, 1)), tuple(a + (0, 0, -1)), tuple(a + (b - a) * 0.5), tuple(b), tuple(b + (c - b) * 0.8)], [6.4 * size, 6.5 * size, 5.5 * size, 5.0 * size, 4.1 * size], crumple([(0.66, 0.1, 0.3)], 3, 0.15, 3.0), rows=22, columns=16)
    m.add(shape, "mail", bone=arm_bones(m, s), path=path, sub=1, share=0.4)
    put(m, [tuple(a + (b - a) * t) for t in (0.44, 0.65, 0.84)], [6.6 * size, 6.5 * size, 5.9 * size], "plate", f"arm_{s}", count=6, sides=14, sub=1, **steel)
    m.add(ball(6.5 * size, 6.2 * size, 6.0 * size, 15, 10), "plate", tuple(b + (-0.4, 0.3 * side, 0)), bone=f"fore_{s}", sub=1, share=0.8, **steel)
    put(m, [tuple(b + (-3.5 * size, side, 0)), tuple(b + (-9 * size, 2.6 * side, 0.6)), tuple(b + (-15 * size, 3.8 * side, 3.2))], [3.0 * size, 2.0 * size, 0.12], "plate", f"fore_{s}", count=6, sides=8, sub=1, **trim)
    long = np.linalg.norm(c - b)
    put(m, [tuple(b + way * long * t) for t in (0.17, 0.4, 0.68)], [5.6 * size, 5.6 * size, 4.4 * size], "plate", f"fore_{s}", count=8, sides=14, sub=1, **steel)
    shape, path = tube([tuple(b + way * long * t) for t in (0.44, 0.60, 0.78)], [7.6 * size * cuff, 6.2 * size, 4.5 * size], None, rows=7, columns=16, thick=1.0)
    m.add(shape, "plate", bone=f"fore_{s}", path=path, sub=1, share=0.7, **steel)
    side_, up = np.cross(way, (0, 1.0, 0)), None
    side_ = unit(side_)
    up = np.cross(way, side_)
    rim(m, [tuple(b + way * long * 0.44 + 7.8 * size * cuff * (side_ * math.cos(t) + up * math.sin(t))) for t in arc(17)[:-1]], 0.7, f"fore_{s}", "plate", closed=True, **trim)
    grip(m, side, "plate", 1.14 * size ** 0.5, nails=False, **({"bar": "z", "tight": 0.6} if bar == "z" else {}), **steel)


def belt(m, sections, z, wide, out, bone="hips", colors="STRAPS", tint=(0.62, 0.56, 0.56), dip=1.4):
    """A heavy belt that hangs a little lower in front."""
    ring = [on_body(sections, a, z, out) for a in range(0, 361, 18)]
    drop = lambda i: -dip * math.cos(math.radians(i * 18))
    m.add(sheet([[(x + k * math.cos(math.radians(i * 18)), y + k * math.sin(math.radians(i * 18)), q + h * wide + drop(i)) for i, (x, y, q) in enumerate(ring)] for h, k in ((0.5, 0), (0.2, 0.6), (-0.2, 0.6), (-0.5, 0))], 1.2), "cured", bone=bone, sub=1, colors=colors, tint=tint)


def tassets(m, side, rows, low, steel, trim, rx=16, ry=20.5, grow=1.4, half=44, high=8.0):
    """Hoops over the hip, one under the other."""
    bone = around_legs(low, low - 24, 0.6)
    for i in range(rows):
        z = low - i * (high - 1.6)
        m.add(skirt([(0.5, rx + i * grow, ry + i * grow, z), (0.7, rx + 2.0 + i * grow, ry + 2.2 + i * grow, z - high)], i, 0, 14, 0.0, math.radians(side * 90 - half), math.radians(side * 90 + half), 1.3), "plate", bone=bone, sub=1, **steel)
        rim(m, [(0.7 + (rx + 2.3 + i * grow) * math.cos(a), (ry + 2.5 + i * grow) * math.sin(a), z - high + 0.2) for a in arc(8, side * 90 - half, side * 90 + half)], 0.75, bone, "plate", **trim)


def torso_bones(hip):
    return along(["hips", "body"], [hip - 2, hip + 14])


# The Veteran

def veteran(m):
    """He has buried every man he ever led. Their crosses are tied to his back, because there is no ground left that he trusts with them, and
    before him he carries the door of the chapel where they took the oath, with the priest who heard it."""
    human_bones(m, hip=(0, 11.5, 63), knee=(4, 14.5, 36), ankle=(-1, 15.5, 8), shoulder=(0, 27, 107), elbow=(-4, 39, 82), hand=(17, 38, 62), neck=113)
    rows = [(-15, 110, 21), (-21, 98, 27), (-26, 78, 31), (-30, 54, 33), (-34, 30, 35), (-37, 12, 36)]
    behind = two_chains(m, rows, 13)
    x, y, z = m.joints["hand"]
    for name, at, parent in (("fist_l", (x, y, z), "fore_l"), ("fist_r", (x, -y, z), "fore_r"), ("graves", (-14, 0, 104), "body"), ("beard1", (11, 0, 113), "head"), ("beard2", (17, 0, 100), "beard1")):
        m.bone(name, at, parent)
    m.chain(["beard1", "beard2"], (21, 0, 80), 0.35, 0.8)
    m.open_left, m.bar_left, m.extra, m.elbows = False, (0.0, 0.0, 1.0), closed_hands, (-0.7, 0.62, -0.42)
    iron = dict(colors="WEATHERED", rust=0.42, tint=(0.50, 0.50, 0.60))
    brass = dict(colors="BRASSES", rust=0.30, tint=(0.80, 0.70, 0.62))
    wine = dict(colors="CRIMSONS", tint=(0.60, 0.44, 0.58))
    hemp = dict(colors="HEMPS", tint=(0.84, 0.78, 0.70))
    chance = random.Random(31)
    for side in (1, -1):
        plate_leg(m, side, 1.17, iron, brass, 1.2)

    # A barrel of a man, and a breastplate that has been beaten out again after each war
    spine = torso_bones(63)
    trunk = [(0, 0, 55, 13, 17), (0, 0, 63, 15, 19.5), (1, 0, 73, 15.5, 19.5), (1, 0, 84, 16, 21), (0, 0, 98, 16, 23), (-1, 0, 108, 13, 21), (-1, 0, 114, 9, 11), (-1, 0, 117, 0, 0)]
    m.add(loft(trunk, 20), "mail", bone=spine, sub=1, share=0.5)
    plate = [(1.6, 0, 73, 17.5, 21.5), (2.6, 0, 82, 20, 23.5), (3.6, 0, 93, 21.5, 25.5), (2.0, 0, 103, 19, 25), (-0.4, 0, 110, 13.5, 19.5), (-0.8, 0, 113, 11, 14)]
    shell(m, plate, 73, 112.5, 0, 360, "body", "plate", ridge=2.6, rows=18, columns=48, thick=1.4, share=1.2, **iron)
    for low in (80.5, 87.5):
        rim(m, [on_body(plate, a, low + 2.6 * math.cos(math.radians(a * 2)) * (abs(a) < 100), 0.9) for a in range(-100, 101, 20)], 0.85, "body", "plate", **iron)
    rim(m, [on_body(plate, a, 73.4, 0.8) for a in range(0, 360, 20)], 1.0, "body", "plate", closed=True, **brass)
    rim(m, [on_body(plate, a, 112.3, 0.5) for a in range(0, 360, 24)], 1.1, "body", "plate", closed=True, **brass)
    m.gash([on_body(plate, -46, 104, 0.6), on_body(plate, -28, 96, 1.2), on_body(plate, -8, 90, 1.8), on_body(plate, 6, 86, 1.6)], 1.7, 2.2)
    for a in (-60, -42, 42, 60):
        rivets(m, [on_body(plate, a, 107 - abs(a) * 0.05, 1.0)], 1.1, "body", **brass)

    # Skirt of mail and wool, hoops over the hips, a belt with what one needs for a burial
    m.add(drape([(0.4, 16.4, 20.6, 68), (1.0, 18.6, 23.0, 56), (1.6, 20.4, 24.6, 42)], 5, 9, 1.0, 52, 11, thick=1.1, tear=4, lining=0.8), "mail", bone=around_legs(66, 42, 0.8), sub=1, share=0.55)
    front = around_legs(64, 34, 0.55)
    m.add(panel([(18.4, -1, 9.4, 69), (21.6, -1, 11.0, 58), (23.6, -1, 12.2, 40), (24.2, -1, 12.6, 19)], 4, 4, 2.1, 28, 16, tear=11, curl=0.12), "wool", bone=front, sub=1, share=1.1, fade=(48, 16), pattern=lambda q: (np.abs(q[:, 1] + 1) < 1.9) | (np.abs(q[:, 1] + 1) < 7.5) & (np.abs(q[:, 2] - 50) < 1.9), second="IVORIES", **wine)
    for side in (1, -1):
        tassets(m, side, 3, 72, iron, brass, 17.6, 22.2, 1.3, 47)
    belt(m, trunk, 71.5, 4.6, 3.6)
    m.add(moved(frame_at((20.4, 0, 70), (1, 0, 0.1), (0, 0, 1), 1.0), box(1.8, 8, 7.2, 0.3)), "plate", bone="hips", sub=0, bevel=0.6, **brass)
    # Their tags, one for every cross
    for i, a in enumerate((-30, -40, -50, -61)):
        px, py, pz = on_body(trunk, a, 66, 6.4)
        links(m, [(px * 0.97, py * 0.97, pz + 3), (px, py, pz - 3 - 2 * (i % 2))], 1.1, "hips", "plate", **{**iron, "share": 0.35})
        m.add(moved(frame_at((px + 0.6, py, pz - 7 - 2 * (i % 2)), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0), (0, 0.1 * (-1) ** i, 1), 1.0), ball(0.7, 2.3, 3.2, 9, 6)), "plate", bone="hips", sub=0, share=0.6, **brass)

    plate_arm(m, 1, 1.14, iron, brass, "z")
    plate_arm(m, -1, 1.14, iron, brass)
    for side in (1, -1):
        plates(m, side, 4, 16.0, (-0.6, 28.5, 110.5), (-0.3, 2.3, -5.6), 17, 0.86, **iron)

    # The pelt of a bear over both shoulders, and below it a cloak that has lain on many of them
    m.add(skirt([(-2, 11, 13, 117.5), (-2, 16, 21, 116), (-3, 19, 28, 110.5), (-3, 19.5, 30, 105)], 6, 0, 28, 0.0, math.radians(32), math.radians(328), 4.0), "fur", bone=yoke(18, 36, 0.5), fuse="collar", colors="SHROUDS", tint=(1.10, 1.00, 0.94), sub=1)
    over = lambda rx, ry, high, gap: lambda t: ((-2.5 + rx * math.cos(math.radians(gap + (360 - 2 * gap) * t)), ry * math.sin(math.radians(gap + (360 - 2 * gap) * t)), high), (math.cos(math.radians(gap + (360 - 2 * gap) * t)), math.sin(math.radians(gap + (360 - 2 * gap) * t)), 0.25))
    tufts = ((12, over(13, 17, 119, 40), 12), (17, over(17.5, 25, 118.5, 36), 17), (20, over(20.5, 34, 114, 40), 21))
    for number, spot, long in tufts:
        for i in range(number):
            root, out = (np.array(v, float) for v in spot((i + chance.uniform(-0.3, 0.3)) / (number - 1)))
            out, k, far = unit(out), chance.uniform(0.85, 1.15), long * chance.uniform(0.8, 1.2)
            aside = np.array((chance.uniform(-0.2, 0.2), chance.uniform(-0.2, 0.2), 0))
            line = [root - out * 2, root + (out * 0.8 + aside) * far * 0.3, root + (out * 0.55 + aside) * far * 0.45 - (0, 0, far * 0.42), root + (out * 0.5 + aside) * far * 0.45 - (0, 0, far * 0.95)]
            put(m, [tuple(p) for p in line], [4.0 * k, 4.8 * k, 3.6 * k, 0.2], "fur", yoke(18, 36, 0.5), count=8, sides=7, flat=0.6, fuse="collar", sub=1, colors="SHROUDS", tint=(1.12 * k, 1.02 * k, 0.95 * k))
    m.add(drape([(-3, 14, 22, 111), (-5, 18, 27.5, 100), (-8, 20.5, 31, 80), (-10, 22.5, 33.5, 52), (-11, 25, 36, 14)], 8, 11, 2.9, 54, 20, math.radians(106), math.radians(254), tear=15, thick=1.2, lining=1.0, early=0.25), "wool", bone=behind, sub=1, share=0.95, fade=(74, 18), **wine)

    # Four graves
    for k, (lean, back, high, wide) in enumerate(((-44, 20, 151, 11), (-16, 25, 158, 12.5), (10, 22, 156, 12), (33, 18, 145, 10))):
        t = math.radians(lean)
        low, top = np.array((-13, 6 * math.sin(t), 92.0)), np.array((-back, 62 * math.sin(t), high))
        way = unit(top - low)
        across = unit(np.cross((1.0, 0, 0.25), way))
        bar = low + (top - low) * 0.74
        put(m, [tuple(low), tuple((low + top) / 2), tuple(top)], [2.7, 3.0, 2.7], "wood", "graves", count=7, sides=6, sub=0, bevel=0.4, flat=0.6, tint=(1.0, 0.92, 0.88))
        put(m, [tuple(bar - across * wide + way * 0.6), tuple(bar), tuple(bar + across * wide * 0.94 - way * 0.6)], [2.5, 2.8, 2.5], "wood", "graves", count=6, sides=6, sub=0, flat=0.65, tint=(1.0, 0.92, 0.88))
        for turn in (1, -1):
            put(m, [tuple(bar + (across * turn * 2.8 + way * 2.8)), tuple(bar + (1.6, 0, 0)), tuple(bar - (across * turn * 2.8 + way * 2.8))], [0.7] * 3, "rope", "graves", count=6, sides=6, sub=0, thick=0.7)
        if k == 1:
            # The youngest: his helmet was too large for him
            hat = frame_at(tuple(top - way * 4.5 + across * 1.5), (0.9, 0.35, -0.35), tuple(way + (0.30, 0.28, 0)), 1.12)
            m.add(moved(hat, loft([(0, 0, -5, 11.5, 11), (0, 0, -4, 8.6, 8.2), (0, 0, 2, 8.0, 7.6), (0, 0, 6.5, 4.8, 4.5), (0, 0, 8, 0, 0)], 16)), "plate", bone="graves", sub=1, **{**iron, "tint": (0.72, 0.72, 0.78), "rust": 0.7})
        if k in (0, 3):
            ring = [tuple(bar + across * (3.4 * math.sin(a)) * 1.3 + way * (-3 - 5 * (1 - math.cos(a)) * 0.6) + np.array((1.8, 0, 0))) for a in arc(13)]
            put(m, ring, [0.9] * 3, "rope", "graves", count=20, sides=6, sub=0, thick=0.9, colors="HEMPS")

    # Great helm, one horn of a bull, and the beard of a man who has lived too long
    m.add(loft([(-1, 0, 108, 13.5, 15.5), (0, 0, 114, 11.6, 12.4), (1, 0, 121, 9.5, 9.5), (1, 0, 123, 0, 0)], 18), "mail", bone=along(["body", "head"], [110, 118]), sub=1, share=0.4)
    helm = [(3.2, 0, 112, 11.6, 10.0), (2.6, 0, 118, 13.0, 11.5), (1.6, 0, 127, 13.4, 12.1), (0.8, 0, 133, 12.2, 11.4), (0.4, 0, 136.5, 9.4, 8.8), (0.2, 0, 138.4, 4.5, 4.2), (0.2, 0, 139, 0, 0)]
    m.add(loft(helm, 26), "plate", bone="head", sub=1, share=1.4, **iron)
    put(m, [on_body(helm, 0, v, 0.8) for v in (111.5, 117, 123, 130, 135)] + [(4, 0, 139.3), (-6, 0, 138.6)], [1.6, 1.5, 1.6, 1.7, 1.5, 1.4, 0.8], "plate", "head", count=18, sides=8, sub=1, **brass)
    rim(m, [on_body(helm, a, 133.2, 0.6) for a in range(0, 360, 20)], 1.25, "head", "plate", closed=True, **brass)
    rim(m, [on_body(helm, a, 112.4 + 1.6 * math.cos(math.radians(a)), 0.5) for a in range(0, 360, 20)], 1.1, "head", "plate", closed=True, **brass)
    for side in (1, -1):
        put(m, [on_body(helm, side * a, 126.8 + 0.02 * a, 0.3) for a in (7, 24, 42, 58)], [1.3, 1.9, 1.8, 0.8], "void", "head", count=9, sides=8, sub=0, dull=True, share=0.7)
        put(m, [on_body(helm, side * a, 126.9 + 0.02 * a, 1.1) for a in (10, 24, 40)], [0.7, 1.75, 0.7], "eye", "head", count=8, sides=8, sub=0, color=OATH, glow=0.95)
        put(m, [on_body(helm, side * a, 129.8 + 0.05 * a, 1.0) for a in (3, 24, 46, 66)], [1.0, 1.3, 1.2, 0.5], "plate", "head", count=9, sides=7, sub=0, **brass)
        for j in range(3):
            a = side * (16 + 11 * j)
            put(m, [on_body(helm, a, 122.0, 0.2), on_body(helm, a, 116.5 + j, 0.2)], [0.75, 0.75], "void", "head", count=4, sides=6, sub=0, dull=True, share=0.5)
        m.add(ball(5.4, 2.2, 5.4, 14, 8), "plate", (0.6, side * 11.6, 130.5), (0, 0, 0), bone="head", sub=1, **brass)
    put(m, [(0.6, 10, 130.5), (-0.5, 20, 132), (-2, 29, 137), (1, 35, 147), (7, 35, 158)], [4.6, 5.0, 4.2, 2.8, 0.2], "horn", "head", count=22, sides=12, sub=1, colors="IVORIES", share=1.3)
    put(m, [(0.6, -10, 130.5), (0, -16, 131.6), (-0.8, -20, 133)], [4.6, 5.0, 4.4], "horn", "head", count=8, sides=12, sub=1, colors="IVORIES")
    for i in range(7):
        a = math.tau * i / 7
        put(m, [(-0.8 + 3.0 * math.cos(a), -19.4, 133 + 3.0 * math.sin(a)), (-0.8 + 3.2 * math.cos(a), -22.6 - 2.6 * (i * 3 % 4) / 3, 134 + 3.2 * math.sin(a))], [1.5, 0.15], "horn", "head", count=4, sides=5, sub=0, colors="IVORIES")
    m.gash([(7, -11.4, 132), (11, -8.4, 124), (13, -6.2, 117)], 1.4, 2.2)
    grey = dict(colors="SHROUDS", tint=(1.30, 1.26, 1.20))
    fall = along(["head", "beard1", "beard2"], [117, 108, 92])
    for i in range(9):
        v = -1 + i / 4
        put(m, [(9 - 2 * v * v, 6.5 * v, 117), (15.5 - 2.5 * v * v, 8 * v, 111), (20 - 2 * v * v, 7.6 * v, 102), (22.5 - 1.5 * v * v, 5.6 * v, 93 + 2 * (i % 2)), (23.5, 3.4 * v, 85 + 5 * abs(v) + 3 * (i % 2))], [2.2, 3.0, 2.8, 2.0, 0.15], "locks", fall, count=12, sides=7, flat=0.6, fuse="beard", sub=1, **grey)
    braid(m, [(18, 0, 110), (23.5, 0, 98), (25, 0.6, 86), (25, 0.4, 76)], 4.0, "locks", fall, 2.6, **grey)
    rim(m, [(25 + 2.2 * math.cos(a), 0.4 + 2.2 * math.sin(a), 79) for a in arc(9)[:-1]], 0.9, "beard2", "plate", closed=True, **brass)

    # The axe
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 32, y, z - 0.4), (x, y, z + 0.5), (x + 34, y, z), (x + 66, y, z)], [2.4, 2.2, 2.4, 2.7], "wood", "weapon", count=14, sides=9, sub=1, tint=(0.8, 0.7, 0.66))
    for t in (-22, -17, 12, 17, 22):
        rim(m, [(x + t + 0.5 * math.sin(a), y + 2.7 * math.cos(a), z + 2.7 * math.sin(a)) for a in arc(10)[:-1]], 1.0, "weapon", "cured", closed=True, colors="STRAPS")
    m.add(ball(4, 4, 4, 10, 8), "plate", (x - 34, y, z), bone="weapon", sub=1, **brass)
    put(m, [(x + 42, y, z), (x + 54, y, z), (x + 66, y, z)], [4.2, 5.2, 4.2], "plate", "weapon", count=7, sides=10, sub=1, **iron)
    crescent(m, (x + 54, y, z), (30, 29), 70, 7, {2: 2.4, 6: 3.6, 9: 2.0}, 2.6, colors="WEATHERED", rust=0.35, tint=(0.80, 0.80, 0.88))
    m.parts[-1]["paint"] = "plate"
    put(m, [(x + 54, y, z - 3), (x + 53, y, z - 12), (x + 45, y, z - 25)], [4.4, 3.2, 0.1], "plate", "weapon", count=8, sides=8, sub=1, **iron)
    put(m, [(x + 66, y, z), (x + 72, y, z), (x + 86, y, z)], [2.8, 2.3, 0.1], "plate", "weapon", count=6, sides=8, sub=0, **iron)
    m.blood((x + 54, y, z + 35), 19, 1.0)

    # The door, its iron and its ring
    x, y, z = m.joints["hand"]
    bend = lambda u: x + 9 - 0.012 * u * u
    for i in range(5):
        u = -20 + i * 10
        top = (30, 38, 41.5, 38, 30)[i]
        low = -36 + (3, 0, 1.5, 0, 5)[i]
        m.add(box(3.2, 9.5, top - low, 0.12), "wood", (bend(u), y + u, z + (top + low) / 2), (0, 0, -u * 0.7), bone="palm_l", sub=0, bevel=0.7, path=[(x, y, z - 30), (x, y, z + 30)], share=1.1, colors="TIMBER", tint=(0.80, 0.62, 0.62))
    for v, curl in ((-25, 1), (24, 1)):
        put(m, [(bend(u) + 2.3, y + u, z + v + 0.5 * math.sin(u)) for u in (-26, -12, 0, 10, 18)], [2.4, 2.2, 2.0, 1.9, 1.0], "plate", "palm_l", count=14, sides=7, flat=0.5, sub=0, **iron)
        for turn in (1, -1):
            put(m, [(bend(12) + 2.4, y + 12, z + v), (bend(18) + 2.4, y + 18, z + v + 3.4 * turn), (bend(21) + 2.4, y + 21.5, z + v + 6.5 * turn), (bend(18) + 2.4, y + 18, z + v + 7.4 * turn)], [1.4, 1.2, 0.9, 0.5], "plate", "palm_l", count=9, sides=7, flat=0.5, sub=0, **iron)
        rivets(m, [(bend(u) + 3.8, y + u, z + v) for u in (-21, -11, 3)], 1.35, "palm_l", **brass)
    edge = [(-25, -36), (-25, 0), (-25, 29), (-16, 38), (0, 42.5), (16, 38), (25, 29), (25, 0), (25, -33), (10, -36)]
    rim(m, [(bend(u) + 0.4, y + u, z + v) for u, v in edge], 1.9, "palm_l", "plate", closed=True, count=46, **iron)
    rim(m, [(bend(18) + 4, y + 18 + 4 * math.sin(a), z - 7 + 4.6 * math.cos(a)) for a in arc(13)[:-1]], 0.95, "palm_l", "plate", closed=True, **brass)
    # He still holds both arms out over them
    priest = frame_at((bend(0) + 6.4, y - 1.5, z + 15), (1, 0.05, -0.20), (0.18, 0.22, 1), 0.86)
    face(m, priest, "palm_l", fuse="priest", gape=0.85, seed=21, colors="LIVID")
    for side in (1, -1):
        wrist = np.array((bend(17) + 4.2, y + 15.5 * side, z + 7 + 4 * (side > 0)))
        put(m, [(bend(6) + 2.5, y + 6 * side, z + 1), (bend(11) + 3.4, y + 11 * side, z + 4), tuple(wrist)], [2.6, 2.4, 2.0], "skin", "palm_l", count=7, sides=8, sub=1, fuse=f"nailed{side}", colors="LIVID")
        hand(m, side, tuple(wrist), (0.05, 0.62 * side, 0.78), size=0.80, bone="palm_l", fuse=f"nailed{side}", front=(0, side, -0.6), colors="LIVID", claws=None, seed=3 + side, curl=0.35)
        at = wrist + (0, 2.0 * side, 2.6)
        put(m, [tuple(at - (2, 0, 0)), tuple(at + (4, 0, 0.4)), tuple(at + (4.8, 0, 0.5))], [0.8, 0.8, 1.9], "plate", "palm_l", count=5, sides=7, sub=0, colors="IRONS", rust=0.8)
        drip(m, tuple(wrist + (0.6, 0, -1)), 13 + 5 * side, 1.3, "palm_l", side)
    # What is left of the vestment under his chin
    stole = [[(bend(u * 6) + 3.4 + 0.8 * math.sin(u * 3 + t * 4), y - 1 + u * (6.5 + 2 * t), z + 5 - 26 * t - (5 * abs(math.sin(u * 5)) if t == 1 else 0)) for u in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for t in (0, 0.25, 0.5, 0.75, 1)]
    m.add(sheet(stole, 1.2), "wool", bone="palm_l", sub=1, colors="IVORIES", tint=(0.84, 0.76, 0.72), pattern=lambda q: np.abs(q[:, 1] - 42) < 1.9, second="CRIMSONS", share=0.9)
    m.blood((x + 12, y - 1, z + 3), 11, 1.0)
    m.blood((x + 12, y - 2, z - 24), 9, 0.9)
    m.blood((24, -2, 28), 15, 0.85)
    m.blood((20, -8, 94), 11, 0.8)
    m.blood((22, 0, 92), 9, 0.7)
    m.blood((-26, 0, 20), 18, 0.7)
    m.mud = 22
    near_to(m, 0.6, 120)
    scaled(m, 1.124)


# The Captain

def captain(m):
    """Gilded, so that he could be seen from the last rank. They sent him the order to stand down, and he cut off the head of the man who brought
    it. It is still giving him the order."""
    human_bones(m, hip=(0, 10.5, 68), knee=(4, 12, 38), ankle=(-1, 12.5, 8), shoulder=(0, 25, 112), elbow=(-4, 35, 86), hand=(16, 34, 65), neck=117)
    rows = [(-14, 116, 20), (-21, 104, 26), (-26, 84, 31), (-31, 58, 35), (-36, 32, 38), (-40, 11, 40)]
    behind = two_chains(m, rows, 14)
    x, y, z = m.joints["hand"]
    for name, at, parent in (("fist_l", (x, y, z), "fore_l"), ("fist_r", (x, -y, z), "fore_r"), ("herald", (x, y, z - 4), "palm_l")):
        m.bone(name, at, parent)
    m.chain(["herald"], (x, y, z - 30), 0.10, 0.5)
    m.open_left, m.bar_left, m.extra, m.elbows = False, (1.0, 0.0, 0.0), closed_hands, (-0.75, 0.50, -0.42)
    gilt = dict(colors="GILDED", rust=0.22, tint=(0.74, 0.66, 0.60))
    steel = dict(colors="WEATHERED", rust=0.25, tint=(0.70, 0.72, 0.80))
    ivory, red = dict(colors="IVORIES", tint=(0.94, 0.88, 0.84)), dict(colors="CRIMSONS", tint=(0.80, 0.62, 0.66))
    chance = random.Random(8)
    for side in (1, -1):
        plate_leg(m, side, 1.04, gilt, steel, 1.0)

    spine = torso_bones(68)
    trunk = [(0, 0, 60, 10.5, 13.5), (0, 0, 68, 12, 15), (0, 0, 78, 11.4, 14), (0, 0, 92, 13, 18), (0, 0, 104, 13, 20), (-1, 0, 113, 11, 18), (-1, 0, 118, 7, 8), (-1, 0, 120, 0, 0)]
    m.add(loft(trunk, 20), "mail", bone=spine, sub=1, share=0.45)
    plate = [(0.8, 0, 75, 12.4, 15.2), (1.2, 0, 81, 13.0, 16.0), (2.8, 0, 94, 17.0, 21), (2.4, 0, 104, 17.0, 23), (0, 0, 113, 12, 17.5), (-0.6, 0, 117, 9.5, 11.5)]
    shell(m, plate, 75, 116.5, 0, 360, "body", "plate", ridge=2.6, rows=20, columns=50, thick=1.3, share=1.25, **gilt)
    # Muscles of bronze, and a sun that rises over them
    for side in (1, -1):
        put(m, [on_body(plate, side * a, h, 0.2) for a, h in ((6, 94), (24, 91.5), (46, 94), (60, 101))], [0.5, 1.3, 1.3, 0.4], "plate", "body", count=11, sides=7, sub=1, fuse=None, **gilt)
        for h in (78.5, 84, 89):
            put(m, [on_body(plate, side * a, h + 0.04 * a, 0.3) for a in (7, 18, 30)], [0.3, 0.75, 0.2], "plate", "body", count=7, sides=6, sub=0, **gilt)
    sun = np.array((0.0, 103.0))
    m.add(moved(frame_at(on_body(plate, 0, 103, 2.0), (1, 0, 0.06), (0, 0, 1), 1.0), ball(1.8, 4.2, 4.2, 14, 9)), "plate", bone="body", sub=1, **steel)
    for i in range(14):
        a, long = math.tau * i / 14, 8.0 if i % 2 else 12.0
        put(m, [on_body(plate, sun[0] + d * 3.0 * math.cos(a), sun[1] + d * math.sin(a) * 0.86, 1.6 * math.exp(-(d * math.cos(a) / 5) ** 2) + 0.6) for d in (4.4, long * 0.7, long)], [1.3, 0.95, 0.12], "plate", "body", count=6, sides=6, flat=0.6, sub=0, **steel)
    for h, r in ((75.6, 1.0), (116.2, 1.2)):
        rim(m, [on_body(plate, a, h, 0.6) for a in range(0, 360, 20)], r, "body", "plate", closed=True, **steel)
    m.gash([on_body(plate, 62, 99, 0.6), on_body(plate, 48, 92, 0.9), on_body(plate, 36, 84, 0.9)], 1.7, 2.4)

    # Mail, hoops, and the white of a house that had no stain on it
    m.add(drape([(0, 13.0, 16.4, 73), (0.5, 15.4, 18.8, 60), (1, 17.4, 20.8, 44)], 8, 9, 1.1, 50, 12, thick=1.1, tear=4, lining=0.8), "mail", bone=around_legs(70, 44, 0.8), sub=1, share=0.5)
    m.add(panel([(15.4, 0, 9.0, 73), (18.6, 0, 10.6, 62), (21.2, 0, 12.2, 44), (22.0, 0, 13.0, 15)], 7, 4, 2.0, 30, 18, tear=10, curl=0.12), "wool", bone=around_legs(68, 38, 0.55), sub=1, share=1.2, pattern=lambda q: (np.abs(q[:, 1]) > 7.6) & (np.abs(q[:, 1]) < 9.6) | (q[:, 2] + 5 * np.sin(q[:, 1] * 0.9) + 3 * np.sin(q[:, 1] * 2.1) < 31), second="GORE", **ivory)
    for side in (1, -1):
        tassets(m, side, 3, 75, gilt, steel, 15.2, 18.8, 1.6, 48, 9.0)
    belt(m, trunk, 74.5, 4.6, 3.2, tint=(0.52, 0.44, 0.44))
    m.add(moved(frame_at((16.0, 0, 73.4), (1, 0, 0.05), (0, 0, 1), 1.0), ball(1.8, 5.0, 5.0, 16, 9)), "plate", bone="hips", sub=1, **steel)
    little = frame_at((17.0, 0, 73.6), (1, 0, 0), (0, 0, 1), 0.30)
    skull(m, little, "hips", fuse="buckle", teeth=False, gape=0.0, colors="GILDED", tint=(0.8, 0.72, 0.66))
    # Two more, who came before
    for k, (px, py, turn, colors) in enumerate(((12.5, -20.5, -0.95, "STRANGLED"), (-3, -26, -1.7, "LIVID"))):
        own = frame_at((px, py, 55), (math.cos(turn), math.sin(turn), -0.1), (0.05, 0.16 * (-1) ** k, 1), 0.74)
        face(m, own, "hips", fuse=f"messenger{k}", gape=0.8, seed=31 + k, colors=colors)
        strands(m, [(own((6 * math.cos(a) - 2, 7 * math.sin(a), 6.4)), tuple(own.axes @ np.array([math.cos(a), math.sin(a), 0.1]))) for a in (math.radians(d) for d in range(70, 291, 44))], 31 + k, "hips", 12, paint="locks", width=2.6)
        put(m, [own((-1, 0, 8)), (px * 0.98, py * 0.96, 66), (px * 0.92, py * 0.88, 73)], [2.6, 1.9, 1.5], "locks", "hips", count=6, sides=7)
        for j in range(3):
            put(m, [own((-2 + j, (j - 1) * 2.4, -9)), own((-1 + j, (j - 1) * 2.8, -14)), own((-1 + j, (j - 1) * 3, -18 - 5 * (j % 2)))], [2.3, 1.7, 0.4], "gore", "hips", count=6, sides=7)

    plate_arm(m, 1, 1.03, gilt, steel, "x", 1.08)
    plate_arm(m, -1, 1.03, gilt, steel, "x", 1.08)
    for side in (1, -1):
        plates(m, side, 4, 15.6, (-0.5, 26.8, 116), (-0.3, 2.1, -5.4), 14, 0.90, flute=0.09, **gilt)
        for px, py, pz, long in ((-7, 27, 127, 9), (0, 29, 129, 12), (7, 27, 127, 9)):
            put(m, [(px, side * py, pz - 2), (px * 1.15, side * (py + 2), pz + long * 0.5), (px * 1.4, side * (py + 5), pz + long)], [2.4, 1.5, 0.1], "plate", f"arm_{'l' if side > 0 else 'r'}", count=6, sides=8, sub=1, **steel)

    # The cloak of a commander. Its hem has been through everything that he ordered
    wet = lambda q: q[:, 2] + 7 * np.sin(q[:, 1] * 0.21 + 1) + 4 * np.sin(q[:, 1] * 0.63) + 9 * np.abs(np.sin(q[:, 1] * 1.3)) ** 3 * np.sin(q[:, 1] * 0.37) < 41
    m.add(drape([(-3, 12.5, 19.5, 117), (-5, 17, 25.5, 106), (-8.5, 20, 30.5, 86), (-11, 23, 34.5, 58), (-13, 27, 39, 13)], 12, 12, 3.1, 60, 22, math.radians(101), math.radians(259), tear=16, thick=1.2, lining=1.0, early=0.25), "wool", bone=behind, sub=1, share=1.05, pattern=wet, second="GORE", lift=(56, 114, 0.06), **ivory)
    shape, path = tube([(-10, -18, 116), (1, -16, 120.5), (10.5, -7, 117.5), (13, 0, 115.5), (10.5, 7, 117.5), (1, 16, 120.5), (-10, 18, 116)], [3.0, 4.0, 3.6, 3.3, 3.6, 4.0, 3.0], crumple([(0.5, 0.5, 0.8)], 4, 0.5, 3.6), rows=36, columns=12)
    m.add(shape, "wool", bone="body", path=path, sub=1, share=0.7, **ivory)
    m.add(moved(frame_at((16.8, 0, 115), (1, 0, 0.1), (0, 0, 1), 1.0), ball(1.8, 4.0, 4.0, 14, 9)), "plate", bone="body", sub=1, **steel)

    # A golden face that smiles, half of it gone, and below it the one that does not
    bone_head = frame_at((4.0, 0, 131.5), (1, 0, -0.06), (0.06, 0, 1), 0.92)
    skull(m, bone_head, "head", eyes=OATH, one=-1, glow=0.95, seed=9, gape=0.55, tint=(0.92, 0.86, 0.80))
    m.add(loft([(-1, 0, 111, 12.5, 15), (0, 0, 116, 10.6, 11.6), (1.0, 0, 122, 8.4, 8.6), (1.2, 0, 126, 7.0, 7.4), (1.2, 0, 127, 0, 0)], 20), "mail", bone=along(["body", "head"], [113, 121]), sub=1, share=0.45)
    gold = dict(colors="GILDED", rust=0.06, tint=(0.92, 0.86, 0.78))
    def mask(u, v):
        """u: 0 at the nose to 1 at the left ear. v: 0 at the brow to 1 at the chin."""
        a, h = math.radians(86 * u), 135.5 - 19.5 * v
        r = 12.3 - 1.6 * v ** 3
        bulge = 2.5 * math.exp(-(u / 0.13) ** 2) * math.exp(-((v - 0.42) / 0.22) ** 2) + 1.0 * math.exp(-((u - 0.45) / 0.2) ** 2 - ((v - 0.55) / 0.13) ** 2) + 0.9 * math.exp(-((v - 0.12) / 0.06) ** 2) * (u < 0.7)
        bulge -= 1.9 * math.exp(-((u - 0.34) / 0.16) ** 2 - ((v - 0.27) / 0.07) ** 2)
        bulge += 1.1 * math.exp(-((v - 0.76 + 0.20 * u) / 0.045) ** 2) * (u < 0.42) + 0.7 * math.exp(-(u / 0.2) ** 2 - ((v - 0.95) / 0.07) ** 2)
        return 4.4 + (r + bulge) * math.cos(a), (10.4 - 2.2 * v ** 2 + 0.3 * bulge) * math.sin(a) - 0.6, h
    m.add(sheet([[mask(0.96 * u / 13 - (0.05 * math.sin(v * 1.9) if u == 0 else 0), v / 17) for u in range(14)] for v in range(18)], 1.2), "plate", bone="head", sub=1, share=1.9, **gold)
    put(m, [tuple(np.array(mask(u, 0.265 + 0.03 * math.sin(u * 9))) + (0.9, 0.3, 0)) for u in (0.20, 0.30, 0.40, 0.50)], [0.35, 0.95, 0.9, 0.3], "void", "head", count=8, sides=7, sub=0, dull=True)
    put(m, [tuple(np.array(mask(u, 0.27)) + (1.5, 0.5, 0)) for u in (0.28, 0.34, 0.41)], [0.3, 0.75, 0.3], "eye", "head", count=6, sides=7, sub=0, color=OATH, glow=0.95)
    put(m, [tuple(np.array(mask(u, 0.765 - 0.20 * u)) + (1.0, 0.2, 0)) for u in (0.0, 0.14, 0.28, 0.40)], [0.5, 0.5, 0.45, 0.2], "void", "head", count=8, sides=6, sub=0, dull=True)
    drip(m, tuple(np.array(mask(0.36, 0.33)) + (0.8, 0.2, 0)), 11, 0.75, "head", 2)

    helm = [(-0.4, 0, 133.5, 13.8, 12.2), (-0.2, 0, 137, 13.6, 12.0), (-0.8, 0, 143, 11.4, 10.2), (-1.4, 0, 148, 7.0, 6.2), (-1.6, 0, 150, 0, 0)]
    m.add(loft([(-0.2, 0, 139, 0, 0), (-0.4, 0, 133.6, 12.4, 10.8), *helm], 26), "plate", bone="head", sub=1, share=1.2, **gilt)
    m.add(skirt([(0, 13.8, 12.2, 135.5), (-1.6, 15.8, 13.6, 129), (-3.6, 19.6, 15.6, 122)], 2, 0, 24, 0.0, math.radians(82), math.radians(278), 1.3), "plate", bone="head", sub=1, **gilt)
    rim(m, [(-3.6 + 19.7 * math.cos(a), 15.7 * math.sin(a), 122) for a in arc(14, 84, 276)], 0.9, "head", "plate", **steel)
    rim(m, [(0.2 + 14.8 * math.cos(a), 13.0 * math.sin(a), 135.6 + 1.4 * math.cos(a)) for a in arc(14, -88, 88)], 1.5, "head", "plate", **steel)

    # A wheel of horsehair across the helm
    put(m, [(-1.2, 15.5 * math.sin(a), 133 + 17.4 * math.cos(a)) for a in arc(11, -92, 92)], [1.6, 2.4, 2.7, 2.7, 2.7, 2.7, 2.7, 2.7, 2.7, 2.4, 1.6], "plate", "head", count=24, sides=8, sub=1, **steel)
    m.fine = {**getattr(m, "fine", {}), "crest": 0.9}
    for i in range(45):
        a, k = math.radians(-100 + 200 * i / 44 + chance.uniform(-1, 1)), chance.uniform(0.94, 1.04)
        far = (34.5 if i not in (30, 31) else 28) * k * (0.90 + 0.10 * math.cos(a))
        s, c = math.sin(a), math.cos(a)
        put(m, [(-1.2, 16 * s, 133 + 17.6 * c), (-1.6, 23 * s, 133 + 24.5 * c), (-3.0, 0.93 * far * s, 133 + 0.95 * far * c), (-6.5 - 2 * k, far * s, 133 + far * c)], [2.1, 2.7, 2.9, 1.1], "locks", "head", count=10, sides=7, flat=0.9, fuse="crest", sub=1, **{**red, "tint": (0.80, 0.50, 0.56)})

    # The messenger. He has been saying the same four words for a hundred years
    x, y, z = m.joints["hand"]
    own = frame_at((x + 1.5, y + 0.5, z - 22), (1, -0.12, -0.05), (0.05, 0.05, 1), 0.86)
    face(m, own, "herald", fuse="herald", gape=0.95, eyes=OATH, seed=44, colors="LIVID", tint=(1.14, 1.10, 1.06))
    m.add(moved(own, ([(a + 8.2, b, c - 12.5) for a, b, c in ball(2.2, 3.2, 3.4, 10, 7)[0]], ball(2.2, 3.2, 3.4, 10, 7)[1])), "eye", bone="herald", sub=1, color=OATH, glow=0.55)
    for i in range(9):
        a = math.tau * i / 9
        put(m, [own((6.6 * math.cos(a) - 2, 7.2 * math.sin(a), 6.2)), own((3.6 * math.cos(a) - 2, 4.4 * math.sin(a), 12.5)), (x + math.cos(a), y + math.sin(a), z - 5), (x + math.cos(a), y + math.sin(a), z + 1)], [1.9, 2.5, 1.3, 0.9], "locks", along(["herald", "palm_l"], [z - 7, z - 2]), count=10, sides=7, flat=0.7, sub=1, fuse="scalp", colors="TRESSES")
    for i in range(6):
        a = math.tau * i / 6 + 0.4
        strands(m, [(own((6.6 * math.cos(a) - 3, 7.4 * math.sin(a), 4)), tuple(own.axes @ np.array([math.cos(a), math.sin(a), 0.0])))], i, "herald", 15, paint="locks", width=2.0) if math.cos(a) < 0.6 else None
    put(m, [own((-1, 0, -7)), own((-0.5, 0, -13)), own((0, 0, -17))], [5.2, 4.6, 4.2], "skin", "herald", count=6, sides=12, sub=1, colors="LIVID")
    m.add(moved(own, ([(a, b, c - 17.5) for a, b, c in ball(4.4, 4.4, 1.6, 12, 7)[0]], ball(4.4, 4.4, 1.6, 12, 7)[1])), "flesh", bone="herald", sub=1)
    for j in range(5):
        a = math.tau * j / 5
        put(m, [own((3 * math.cos(a), 3 * math.sin(a), -16.5)), own((3.2 * math.cos(a), 3.2 * math.sin(a), -21 - j % 3)), own((3.0 * math.cos(a), 3.0 * math.sin(a), -25 - 5 * (j % 3)))], [1.8, 1.2, 0.3], "gore", "herald", count=7, sides=7)

    # The halberd
    x, y, z = flip_y(m.joints["hand"])
    put(m, [(x - 58, y, z), (x, y, z + 0.4), (x + 40, y, z), (x + 74, y, z)], [2.1, 2.2, 2.2, 2.3], "wood", "weapon", count=16, sides=9, sub=1, tint=(0.62, 0.46, 0.46))
    put(m, [(x - 56, y, z), (x - 62, y, z), (x - 70, y, z)], [2.9, 2.3, 0.2], "plate", "weapon", count=6, sides=8, sub=0, **steel)
    for t in (-32, -28, 22, 26, 42, 46):
        rim(m, [(x + t, y + 2.7 * math.cos(a), z + 2.7 * math.sin(a)) for a in arc(10)[:-1]], 1.0, "weapon", "plate", closed=True, **gilt)
    put(m, [(x + 50, y, z), (x + 62, y, z), (x + 75, y, z)], [3.4, 4.6, 3.2], "plate", "weapon", count=7, sides=10, sub=1, **gilt)
    blade = dict(colors="WEATHERED", rust=0.14, tint=(1.0, 1.0, 1.06))
    crescent(m, (x + 62, y, z), (25, 25), 72, 8, {3: 2.2, 7: 3.0, 10: 1.6}, 2.3, **blade)
    m.parts[-1]["paint"] = "plate"
    put(m, [(x + 62, y, z - 3), (x + 65, y, z - 12), (x + 54, y, z - 25)], [3.8, 2.8, 0.1], "plate", "weapon", count=9, sides=8, sub=1, **blade)
    m.add(edge_blade([(0, -2.8, 2.8), (7, -4.4, 4.4), (17, -3.2, 3.2), (39, 0, 0)], 2.8), "plate", (x + 74, y, z), bone="weapon", sub=0, share=1.3, **blade)
    for i in range(8):
        a = math.tau * i / 8
        put(m, [(x + 50, y + 2 * math.cos(a), z + 2 * math.sin(a)), (x + 45, y + 4.6 * math.cos(a), z + 4.6 * math.sin(a)), (x + 36 - 3 * (i % 3), y + 4.0 * math.cos(a), z + 4.0 * math.sin(a))], [1.2, 2.3, 0.3], "locks", "weapon", count=7, sides=7, sub=1, fuse="tassel", **red)
    m.blood((x + 62, y, z + 31), 15, 1.0)
    m.blood((x + 106, y, z), 16, 1.0)
    m.blood((19, 15, 90), 10, 0.9)
    m.blood((22, 0, 24), 12, 0.9)
    m.blood((14, -7, 120), 7, 0.7)
    m.mud = 13
    near_to(m, 0.62, 132)
    scaled(m, 1.285)
