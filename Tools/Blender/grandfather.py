"""The Hollow Grandfather, the oak that hangs people. Built in the size of his predecessor, see grown.scaled()."""

import math
import random

import numpy as np

from acting import unit
from blackwood_folk import corpse, felling_axe, gnarled, on_roots, thorn
from bossworks import foliage, giant, joined, noose_end
from brood import frame_at, moved, on_body, outline_at, put
from figures import along, limb, loft
from grown import scaled
from heroes import mirrored
from monstrous import skull
from rpg_mesh import ball, box

FIRE = (1.0, 0.42, 0.06)


def flip(p):
    return (p[0], -p[1], p[2])


def between(a, b, low, high):
    """Weights that go from one bone to another along the line from low to high."""
    low, span = np.array(low, float), np.array(high, float) - np.array(low, float)

    def weigh(p):
        t = min(1.0, max(0.0, float((np.array(p) - low) @ span / (span @ span))))
        return ((a, 1 - t), (b, t)) if 0.01 < t < 0.99 else ((a if t < 0.5 else b, 1.0),)
    return weigh


def branch(m, bone, path, radius, seed, twigs=5, reach=1.0, moss=0.8):
    """A bough with an elbow in it, and claws for twigs."""
    chance, count = random.Random(seed), len(path)
    radii = [radius * (1 - 0.70 * i / (count - 1)) for i in range(count)]
    gnarled(m, path, [*radii[:-1], radius * 0.16], bone, seed, 3, 0.5, 13, 8, moss=moss)
    for i in range(twigs):
        k = 1 + i % max(1, count - 2)
        a, b = np.array(path[k], float), np.array(path[min(count - 1, k + 1)], float)
        start, long = a + (b - a) * chance.uniform(0.0, 0.8), reach * radius * chance.uniform(2.2, 3.8)
        way, side = unit(b - a), 1 if (i + seed) % 2 else -1
        out = unit(np.cross(way, (0.0, 0.0, 1.0)) * side + np.array((0, 0, chance.uniform(0.2, 0.9))) + way * 0.6)
        line = [start - out * radii[k] * 0.3, start + out * long * 0.35, start + (out + np.array((0, 0, -0.10))) * long * 0.7, start + (out + np.array((chance.uniform(-0.3, 0.3), 0, 0.45))) * long]
        put(m, [tuple(p) for p in line], [radii[k] * 0.58, radii[k] * 0.44, radii[k] * 0.30, 0.3], "oakbark", bone, count=8, sides=7, fuse="bark", sub=1, moss=0.3)


def hollow_grandfather(m):
    """For two hundred years they hanged their thieves on him. He kept every rope, and by now it is a beard. The dead lie in their
    coffins between his roots, the ladder of the hangman has grown into his back, and the fire that somebody lit in him to be rid of
    him never went out. He opens his mouth only to show it."""
    for name, at, parent in (("root", (0, 0, 0), None), ("hips", (0, 0, 66), "root"), ("body", (-6, 0, 100), "hips"), ("head", (-12, 0, 150), "body")):
        m.bone(name, at, parent)
    shoulder, elbow, fist = (-8, -54, 190), (4, -112, 128), (46, -116, 36)
    left = ((-6, 46, 196), (2, 92, 218), (20, 128, 214))
    m.bone("arm_l", left[0], "body")
    m.bone("arm_r", shoulder, "body")
    legs = {"fl": ((22, 22, 62), (58, 48, 56), (76, 62, 6)), "bl": ((-24, 22, 62), (-56, 52, 54), (-76, 68, 6))}
    legs = {"fl": legs["fl"], "fr": tuple(flip(p) for p in legs["fl"]), "bl": legs["bl"], "br": tuple(flip(p) for p in legs["bl"])}
    for k in legs:
        m.bone(f"leg_{k}", legs[k][0], "hips")
    m.bone("fore_l", left[1], "arm_l")
    m.bone("fore_r", elbow, "arm_r")
    m.bone("palm_l", left[2], "fore_l")
    m.bone("palm_r", fist, "fore_r")
    for k in legs:
        m.bone(f"shin_{k}", legs[k][1], f"leg_{k}")
        m.bone(f"foot_{k}", legs[k][2], f"shin_{k}")
    m.bone("jaw", (14, 0, 140), "head")
    m.bone("crown", (-8, 0, 224), "head")
    fruit = (((14, -92, 268), 40, 0.86, "crown"), ((26, 122, 206), 26, 1.0, "palm_l"), ((-80, 40, 276), 48, 0.84, "crown"), ((-84, -44, 272), 34, 0.80, "crown"))
    for i, (tie, long, size, bone) in enumerate(fruit, 1):
        m.bone(f"rope{i}", tie, bone)
        m.bone(f"hanged{i}", (tie[0], tie[1], tie[2] - long), f"rope{i}")
        m.chain([f"rope{i}", f"hanged{i}"], (tie[0], tie[1], tie[2] - long - 80 * size), 0.04, 0.35)
    for name, y, high in (("m", 0, 112), ("l", 20, 120), ("r", -20, 120)):
        m.bone(f"beard_{name}1", (54 - abs(y) * 0.3, y, high), "jaw")
        m.bone(f"beard_{name}2", (70 - abs(y) * 0.3, y * 1.15, high - 34), f"beard_{name}1")
        m.chain([f"beard_{name}1", f"beard_{name}2"], (66 - abs(y) * 0.3, y * 1.3, high - 90), 0.16, 0.6)
    m.extra = on_roots

    # The trunk of an old man: broad below, hollow in the back, and a hump on which the head sits too far in front
    stem = along(["hips", "body", "head"], [66, 110, 156])
    trunk = [(0, 0, 30, 30, 34), (0, 0, 44, 46, 50), (-3, 0, 64, 43, 48), (-8, 0, 90, 37, 42), (-14, 0, 118, 38, 44), (-16, 0, 146, 43, 51), (-12, 0, 172, 47, 55), (-7, 0, 196, 45, 51), (-5, 0, 216, 37, 41), (-6, 0, 232, 27, 30), (-7, 0, 240, 0, 0)]
    m.add(loft(trunk, 20), "oakbark", bone=stem, sub=2, fuse="bark", path=[(0, 0, 30), (-8, 0, 240)])
    chance = random.Random(12)
    for i in range(13):
        a0 = 62 + i * 236 / 12
        wind = (0.34, -0.26, 0.2)[i % 3]
        line, radii = [], []
        for j, z in enumerate((34, 58, 88, 120, 152, 182, 210, 230)):
            a = a0 + wind * (z - 130) * 0.5 + 5 * math.sin(j * 2.3 + i)
            face = 58 if 110 < z < 214 else 24
            line.append(on_body(trunk, max(face, min(360 - face, a)), z, 1.5 + 1.5 * math.sin(j + i * 2)))
            radii.append(chance.uniform(8, 14) * (1.15 if z < 70 else 0.8 if z > 205 else 1.0))
        put(m, line, radii, "oakbark", stem, count=20, sides=9, fuse="bark", sub=1)
    for x, y, z, r in ((-46, 30, 176, 19), (-50, -24, 158, 17), (-30, 40, 108, 13), (-2, -44, 100, 13)):
        m.add(ball(r, r, r * 1.1, 12, 9), "oakbark", (x, y, z), bone=stem, sub=2, fuse="bark")

    # The face. Nobody carved it, but hands have touched it smooth
    wood = dict(fuse="bark", sub=1)
    line = lambda points, radii, bone="head", paint="bare", count=12, sides=10, **more: put(m, points, radii, paint, bone, count=count, sides=sides, **{**wood, **more})
    m.press((38, 0, 138), (36, 29, 27), 46, (-1, 0, 0), "bark")
    for side in (1, -1):
        f = mirrored(side)
        m.press((44, 19 * side, 188), (26, 17, 12), 25, (-1, -0.1 * side, 0), "bark")
        line([f(44, 3, 199), f(50, 14, 206), f(45, 30, 205), f(32, 44, 196), f(20, 52, 184)], [7, 11, 10.5, 8.5, 5])
        line([f(42, 14, 170), f(49, 24, 169), f(42, 36, 174), f(28, 46, 182)], [8, 11, 9, 5])
        line([f(45, 22, 164), f(46, 31, 150), f(38, 37, 132), f(26, 40, 116)], [7, 7, 6.5, 5])
        line([f(36, 40, 168), f(32, 45, 148), f(22, 48, 126)], [5, 5.5, 4])
        line([f(42, 9, 214), f(39, 22, 218), f(28, 36, 214)], [3.5, 4.5, 3])
        line([f(38, 8, 224), f(34, 20, 227), f(24, 32, 223)], [3, 4, 2.5])
        # Brows of dead roots
        for k, (y, long) in enumerate(((31, 24), (40, 36), (48, 30))):
            line([f(42 - k * 7, y, 206 - k * 4), f(53 - k * 7, y * 1.12, 210 - k * 4), f(56 - k * 7, y * 1.24, 202 - k * 5), f(52 - k * 7, y * 1.32, 208 - k * 4 - long)], [5, 5, 3.6, 0.4], paint="oakbark", count=10, sides=7, moss=1.0)
        m.add(ball(6, 9, 6.5, 12, 9), "void", (26, 18 * side, 187), bone="head", sub=1, share=0.5)
        m.add(ball(4.6, 6.0, 4.6, 10, 8), "eye", (36.5, 18 * side, 187.5), bone="head", sub=1, share=0.9, color=FIRE, glow=0.8)
        # A moustache that reaches the ground on bad days
        for k, (out, low, r) in enumerate(((1.0, 92, 8.5), (0.62, 104, 7.0), (1.32, 110, 6.5))):
            line([f(50, 3, 161 - k), f(60 - 4 * k, 15 * out, 157 - 2 * k), f(56 - 6 * k, 27 * out, 142), f(50 - 7 * k, 34 * out, 122), f(50 - 7 * k, 33 * out, low)], [r * 0.8, r, r * 0.85, r * 0.6, 0.5], count=16, sides=9, fuse="lip", tint=(0.86, 0.84, 0.86))
    line([(43, 0, 205), (53, 0, 195), (62, 1, 181), (67, 2, 168), (60, 1, 160)], [8, 8.5, 9.5, 10, 6], count=14)
    for side in (1, -1):
        line([(50, 7 * side, 172), (57, 9.5 * side, 165), (54, 8 * side, 160)], [5, 6, 4], count=6)
    m.press((67, -4, 176), (8, 6, 9), 4, None, "bark")
    gnarled(m, [(46, -18, 222), (54, -23, 236), (52, -30, 252), (58, -33, 264)], [7.5, 5, 3, 0.5], "head", 7, 2, 0.5, 9, 8, moss=0.2)

    # What burns in him, and the teeth in front of it
    m.add(ball(15, 25, 26, 16, 12), "egg", (4, 0, 138), bone="head", sub=2, lit=1.0, middle=(14, 0, 136), wide=44, tint=(1.0, 0.62, 0.40), detail=1.3, share=0.6)
    for y, z, long in ((-22, 150, 16), (-13, 154, 23), (-4, 156, 17), (5, 156, 25), (14, 153, 19), (23, 149, 15)):
        thorn(m, (38 - abs(y) * 0.2, y, z), (0.16, -y * 0.006, -1), long, 5.0, "head", (2, 0, 0), "bare", share=1.2)
    chin = dict(fuse="chin", sub=1)
    put(m, [(14, 37, 138), (34, 32, 126), (48, 18, 116), (53, 0, 112), (48, -18, 116), (34, -32, 126), (14, -37, 138)], [8, 11, 13, 14.5, 13, 11, 8], "bare", "jaw", count=24, sides=11, **chin)
    put(m, [(36, 27, 132), (49, 12, 126), (52, 0, 125), (49, -12, 126), (36, -27, 132)], [5, 6.5, 7, 6.5, 5], "bare", "jaw", count=15, sides=9, **chin)
    put(m, [(10, 0, 116), (34, 0, 108), (48, 0, 102)], [18, 20, 13], "bare", "jaw", count=8, sides=12, flat=1.0, **chin)
    for y, long in ((-25, 20), (-15, 27), (-5, 19), (6, 29), (17, 21), (26, 17)):
        thorn(m, (45 - abs(y) * 0.42, y, 126 + abs(y) * 0.18), (0.10, 0, 1), long, 5.4, "jaw", (1, 0, 0), "bare", share=1.2)

    # The beard. It was tied one rope at a time
    lengths = random.Random(5)
    hangs = {name: along(["jaw", f"beard_{name}1", f"beard_{name}2"], [high + 8, high - 8, high - 42]) for name, high in (("m", 112), ("l", 120), ("r", 120))}
    for i in range(34):
        y = -40 + i * 80 / 33
        group = "m" if abs(y) < 13 else "l" if y > 0 else "r"
        x, top = 55 - 0.012 * y * y + 7 * (i % 2), 114 + 0.014 * y * y
        long, thick = lengths.uniform(66, 102) * (1.05 - 0.010 * abs(y)), lengths.choice((3.8, 4.4, 5.2))
        bend = lengths.uniform(-6, 6)
        path = [(x - 12, y * 0.85, top + 6), (x + 9, y * 0.95, top - 4), (x + 17, y * 1.12 + bend * 0.5, top - long * 0.45), (x + 11, y * 1.25 + bend, top - long)]
        tint = [(1.16, 1.12, 1.06), (0.80, 0.70, 0.66), (1.24, 1.20, 1.14), (1.0, 0.86, 0.76)][i % 4]
        put(m, path, [thick] * 4, "rope", hangs[group], count=12, sides=6, thick=thick, sub=0, tint=tint, share=1.2)
        if i % 3 == 1:
            noose_end(m, path[-1], lengths.uniform(8, 11), thick * 0.8, f"beard_{group}2", lengths.uniform(-0.5, 0.5), tint=tint)
        else:
            px, py, pz = path[-1]
            put(m, [(px, py, pz + 3), (px, py, pz - 3), (px + 1, py, pz - 14)], [thick * 1.4, thick * 1.6, thick * 0.9], "rope", f"beard_{group}2", count=5, sides=6, thick=thick * 0.8, sub=0, tint=tint)
    # Plaits that keep it together, and somebody he has not put away yet
    for y, name in ((18, "l"), (-18, "r"), (0, "m")):
        put(m, [(60, y * 1.1 - 13, 88), (75, y * 1.1 - 5, 86), (76, y * 1.1 + 5, 85), (61, y * 1.1 + 13, 87)], [5.4] * 4, "rope", f"beard_{name}1", count=9, sides=7, thick=4.4, sub=0)
    corpse(m, (80, -24, 100), 0.80, 9, ("beard_r2",) * 6, "beard_r2", "LIVID", "CRIMSONS")
    place = frame_at((84, 21, 74), (1, 0.25, 0.15), (-0.15, 0.2, 1), 0.95)
    skull(m, place, "beard_l2", fuse="kept", gape=0.5, seed=8, colors="BONES")
    put(m, [(66, 20, 104), place((-3, 0, 12)), place((-6, 0, 2)), place((-3, 5, -6))], [2.6] * 4, "rope", "beard_l2", count=9, sides=6, thick=2.6, sub=0)

    # Legs of root
    for n, (k, (hip, knee, ankle)) in enumerate(legs.items()):
        hip, knee, ankle = (np.array(p, float) for p in (hip, knee, ankle))
        middle = (knee - hip) / np.linalg.norm(knee - hip) + (ankle - knee) / np.linalg.norm(ankle - knee)
        weigh = between(f"leg_{k}", f"shin_{k}", knee - unit(middle) * 9, knee + unit(middle) * 9)
        gnarled(m, [tuple(hip * (0.5, 0.5, 1)), tuple(hip), tuple((hip + knee) / 2 + (0, 0, 9)), tuple(knee + (0, 0, 6)), tuple((knee + ankle) / 2 + (knee - hip) * 0.12), tuple(ankle + (0, 0, 6))], [25, 23, 20, 18, 14, 13], weigh, 30 + n, 5, 0.7, 18, 11)
        out = unit(np.array((knee[0], knee[1], 0.0)))
        thorn(m, knee + (0, 0, 14), (out[0] * 0.5, out[1] * 0.5, 1), 24, 8, f"shin_{k}", tuple(out * 9), "oakbark")
        turn = math.atan2(ankle[1], ankle[0])
        for i, off in enumerate((-1.35, -0.7, -0.12, 0.45, 1.1)):
            a, far = turn + off, (27, 38, 46, 40, 28)[i]
            c, v, bent = math.cos(a), math.sin(a), turn + off + 0.35 * (-1) ** i
            put(m, [tuple(ankle + (0, 0, 9)), tuple(ankle + (far * 0.35 * c, far * 0.35 * v, 8)), tuple(ankle + (far * 0.7 * c, far * 0.7 * v, 0)), tuple(ankle + (far * math.cos(bent), far * math.sin(bent), -5))], [10.5, 9.0, 6.0, 0.6], "oakbark", f"foot_{k}", count=11, sides=8, fuse="bark", sub=1)
    for i in range(11):
        # Roots that hold nothing any more, with the earth still on them
        a = math.tau * (i + 0.3) / 11
        r, c, v = chance.uniform(30, 40), math.cos(a), math.sin(a)
        put(m, [(r * c, r * v, 52), (r * 1.2 * c, r * 1.2 * v, 34), (r * math.cos(a + 0.2), r * math.sin(a + 0.2), chance.uniform(8, 18))], [7.5, 5.0, 0.5], "oakbark", "hips", count=8, sides=7, sub=1, fuse="bark", moss=0)

    # The arm that he reaped them with
    s, e, h = (np.array(p, float) for p in (shoulder, elbow, fist))
    arm = between("arm_r", "fore_r", e + (0, 0, 13), e - (0, 0, 13))
    m.add(ball(31, 28, 27, 14, 10), "oakbark", (-8, -54, 194), bone="arm_r", fuse="bark", sub=2)
    gnarled(m, [(-10, -30, 186), tuple(s), tuple((s + e) / 2 + (-2, -9, 7)), tuple(e), tuple(e + (h - e) * 0.4 + (1, -8, 0)), tuple(e + (h - e) * 0.8), tuple(h)], [26, 29, 23, 20, 23, 27, 22], arm, 41, 6, 0.8, 20, 12)
    for t, turn, long in ((0.0, 165, 40), (0.3, 215, 32), (0.58, 140, 30)):
        x, y, z = e + (h - e) * t
        c, v = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        thorn(m, (x + 14 * c, y + 14 * v, z + 3), (c, v, 0.65), long, 9.0, "fore_r", (0, 0, 10), "oakbark", fuse="bark")
    for i, (dx, dy, out) in enumerate(((17, -17, 1.0), (24, -5, 1.2), (21, 9, 1.15), (4, 20, 0.95), (-15, -6, 0.8))):
        points = [(h[0] + dx * 0.3, h[1] + dy * 0.4, h[2]), (h[0] + dx * 1.3 * out, h[1] + dy * 1.1, h[2] + 1), (h[0] + dx * 2.1 * out, h[1] + dy * 1.6, h[2] - 9), (h[0] + dx * 2.5 * out, h[1] + dy * 1.7, h[2] - 22), (h[0] + dx * 2.3 * out, h[1] + dy * 1.5, h[2] - 36)]
        gnarled(m, points, [13, 12.5, 11, 8, 1.0], "palm_r", 70 + i, 2, 0.4, 13, 9, moss=0.1)
        tip, before = np.array(points[-1]), np.array(points[-2])
        put(m, [tuple(before + (tip - before) * 0.3), tuple(before + (tip - before) * 0.8), tuple(tip + (tip - before) * 0.35)], [6.4, 4.4, 0.3], "bare", "palm_r", count=5, sides=7, sub=0)
    put(m, [(28, -62, 186), (34, -78, 170), (18, -101, 148), (-10, -98, 158), (-8, -72, 184), (16, -62, 196), (30, -70, 180)], [3.0] * 3, "rope", "arm_r", count=28, sides=7, thick=3.0, sub=0)

    # The other one he only holds out, and waits
    a, b, c = (np.array(p, float) for p in left)
    bar = between("arm_l", "fore_l", b - (2, 10, 4), b + (2, 10, 0))
    gnarled(m, [(-10, 26, 186), tuple(a), tuple((a + b) / 2 + (0, 0, 6)), tuple(b)], [22, 20, 15, 13], "arm_l", 42, 5, 0.5, 14, 11)
    gnarled(m, [tuple(a + (b - a) * 0.7 + (0, 0, 3)), tuple(b), tuple((b + c) / 2 + (0, 0, 2)), tuple(c)], [13, 13.5, 11, 9], bar, 43, 4, 0.5, 11, 10)
    for way, long, r in (((0.55, 0.45, 0.45), 32, 6), ((-0.5, 0.6, 0.7), 30, 6), ((0.9, -0.1, 0.05), 27, 6), ((0.1, 0.7, -0.15), 24, 6)):
        way = unit(np.array(way))
        gnarled(m, [tuple(c - way * 6), tuple(c + way * long * 0.5 + (0, 0, -2)), tuple(c + way * long + (0, 0, 5))], [r + 2.5, r, 0.6], "palm_l", int(long), 2, 0.4, 9, 8, moss=0.2)
    put(m, [(fruit[1][0][0] + 9 * math.cos(t) - 6, 121 + 2.5 * math.sin(3 * t), 213 + 12 * math.sin(t)) for t in (math.tau * k / 9 for k in range(10))], [3.0] * 3, "rope", "palm_l", count=18, sides=6, thick=3.0, sub=0)

    # The crown leans away from the weather. On the other side the storm has been
    for i, (path, radius, twigs) in enumerate((
            ([(-8, 16, 222), (-14, 46, 250), (0, 74, 270), (6, 100, 290)], 17, 4), ([(-16, 6, 228), (-46, 18, 254), (-70, 36, 280), (-88, 50, 308)], 16, 4),
            ([(-14, -6, 228), (-46, -24, 256), (-74, -40, 276), (-92, -36, 300)], 15, 4), ([(-4, 4, 232), (-10, 14, 274), (-26, 10, 306), (-20, 24, 346)], 17, 5),
            ([(-4, -18, 224), (-8, -46, 250), (10, -78, 264), (24, -104, 274)], 17, 3))):
        branch(m, "crown", path, radius, 20 + i, twigs)
    # Struck off: pale splinters as long as a man
    gnarled(m, [(4, -10, 228), (18, -28, 252), (22, -40, 276)], [15, 13, 11], "crown", 27, 3, 0.5, 9, 9)
    for k in range(7):
        t = math.tau * k / 7
        thorn(m, (22 + 6 * math.cos(t), -40 + 6 * math.sin(t), 270), (0.15 + 0.12 * math.cos(t), -0.35 + 0.12 * math.sin(t), 1), 20 + 13 * ((k * 3) % 4), 4.6, "crown", paint="bare")
    clouds = [((2, 66, 284), 27, 1), ((10, 102, 292), 25, 2), ((-16, 98, 308), 24, 3), ((-34, 54, 300), 30, 4), ((-62, 30, 292), 27, 5), ((-92, 52, 308), 25, 6), ((-66, 66, 322), 25, 7),
              ((-30, 14, 322), 30, 8), ((-8, 32, 346), 27, 9), ((-34, 38, 358), 24, 10), ((-92, -32, 302), 24, 11), ((-62, -18, 318), 23, 12), ((28, -108, 280), 15, 13)]
    m.add(joined([foliage(at, r, seed, 46 + int(r * 1.2), 12.5) for at, r, seed in clouds]), "leaves", bone="crown", sub=0, share=0.95)
    m.add(joined([foliage((38, 140, 226), 11, 31, 26, 11), foliage((4, 138, 236), 11, 32, 24, 11)]), "leaves", bone="palm_l", sub=0, share=0.7)
    m.add(joined([foliage((-52, 6, 206), 15, 33, 30, 11, 0.5), foliage((-40, -44, 200), 12, 34, 26, 11, 0.5)]), "leaves", bone="head", sub=0, share=0.7)

    for i, (tie, long, size, bone) in enumerate(fruit, 1):
        neck = (tie[0], tie[1], tie[2] - long)
        put(m, [(tie[0], tie[1], tie[2] + 6), (tie[0], tie[1], tie[2] - long * 0.5), (neck[0] - 2, neck[1], neck[2] + 3)], [2.6] * 3, "rope", f"rope{i}", count=8, sides=6, thick=2.6, sub=0)
        corpse(m, neck, size, 4 + i, (f"hanged{i}",) * 6, f"hanged{i}", ("LIVID", "STRANGLED", "DROWNED", "SWOLLEN")[i - 1], ("BANDAGES", "LINEN", "CRIMSONS", "BANDAGES")[i - 1], hooded=i in (2, 3))

    # The ladder of the hangman leaned here for so long that he kept it
    rails = [[(-84, -40, 22), (-70, -32, 110), (-58, -24, 196), (-50, -20, 246)], [(-84, -12, 20), (-71, -4, 110), (-60, 4, 196), (-53, 8, 232)]]
    for rail in rails:
        put(m, rail, [4.6] * 4, "wood", "body", count=10, sides=6, sub=0, tint=(1.5, 1.38, 1.26), share=1.2)
    for k, t in enumerate((0.08, 0.20, 0.32, 0.56, 0.68, 0.80, 0.92)):
        p, q = (tuple(np.interp(t, (0, 0.36, 0.76, 1), [r[i] for r in rail]) for i in range(3)) for rail in rails)
        p, q = np.array(p), np.array(q)
        put(m, [tuple(p + (p - q) * 0.14), tuple((p + q) / 2), tuple(q + (q - p) * 0.14)], [3.2] * 3, "wood", "body", count=4, sides=6, sub=0, tint=(1.5, 1.38, 1.26))
    for y, z in ((-34, 84), (0, 150), (-22, 178)):
        x = -46 + outline_at(trunk, z)[0] * 0.6
        gnarled(m, [(x + 10, y - 26, z - 10), (x - 30, y - 10, z + 3), (x - 30, y + 10, z + 4), (x + 8, y + 27, z - 6)], [7, 8, 8, 6], stem, int(z), 2, 0.5, 11, 8)

    # A coffin that came up with the roots. Somebody is still trying to get out
    lid = frame_at((-46, 36, 46), (-0.72, 0.66, 0.12), (0.26, -0.16, 1), 1.0)
    for dx, sign in ((0, 1), (9, 0)):
        outline = [(-34, 9), (-4, 15), (16, 13), (34, 9)]
        for (z0, w0), (z1, w1) in zip(outline, outline[1:]):
            shape = [(x + dx, y * w, z) for z, w in ((z0, w0), (z1, w1)) for x in (-3, 3) for y in (-1, 1)]
            m.add(moved(lid, (shape, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)])), "wood", bone="hips", sub=0, bevel=0.8, tint=(1.42, 1.22, 1.08) if sign else (0.8, 0.62, 0.58), path=[lid((0, 0, -30)), lid((0, 0, 30))], share=1.3)
    put(m, [lid((8, 2, 8)), lid((20, 6, 16)), lid((33, 3, 26)), lid((39, 1, 33))], [3.2, 2.8, 2.5, 2.9], "bone", "hips", count=10, sides=7)
    for k in range(4):
        put(m, [lid((39, -2 + k * 2.2, 33)), lid((44, -5 + k * 3.6, 40)), lid((47, -6 + k * 4.3, 45 - abs(k - 1.5)))], [1.7, 1.4, 0.7], "bone", "hips", count=5, sides=6, sub=0)
    for at, way, size, seed in (((40, -24, 36), (0.9, -0.3, 0.1), 1.0, 3), ((-36, -38, 34), (-0.7, -0.7, 0.0), 1.05, 4)):
        skull(m, frame_at(at, way, (0, 0.25, 1), size), "hips", fuse=f"buried{seed}", gape=0.2, seed=seed, lower=False)

    # Those who came to fell him left their axes
    felling_axe(m, "fore_r", (-4, -126, 110), (-0.75, -0.5, 0.5), (0.3, 0, 1), 1.45)
    felling_axe(m, "body", (-34, 50, 132), (-0.5, 0.8, 0.35), (0, 0, 1), 1.4)
    for k in (-1, 1):
        m.blood((h[0] + 46, h[1] + 14 * k, 4), 30, 1.0)
    m.blood((56, 0, 112), 20, 0.8)
    m.blood((64, -17, 60), 26, 0.9)
    # gnarled() knows only the bark of the brambles
    for part in m.parts:
        if part["paint"] == "bark":
            part["paint"] = "oakbark"
    giant(m, 112, mud=12)
    m.melt = 4
    scaled(m, 1.32, 2.0)
