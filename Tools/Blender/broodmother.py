"""The Broodmother of the Red Ford. In centimetres of the game. What nests in the drowned is in brood.py."""

import math
import random

import numpy as np

from acting import unit
from bossworks import giant
from brood import both, by_path, face, frame_at, hand, moved, on_body, put
from figures import along, loft, sheet, skirt
from monstrous import drip, drowned_face
from rpg_mesh import ball
from sculpted import path_points

# Where the young ripen, and how large they are. The first three burst in the second phase, the others in the third
SACS = (((-104, 6, 262), 33), ((-150, -46, 250), 29), ((-158, 42, 244), 31), ((-70, -60, 236), 25), ((-196, -8, 226), 27), ((-78, 64, 230), 24))
BRIDE = 2.5
BELLY, WIDE = np.array((-126.0, 0.0, 168.0)), np.array((112.0, 100.0, 88.0))


def belly_at(a, t, out=0.0):
    """On the belly: a goes around it from above over her left side, t from 0 in front to 1 behind."""
    angle = math.pi * t
    r = math.sin(angle)
    return tuple(BELLY + (WIDE + out) * np.array((math.cos(angle), r * math.sin(a), r * math.cos(a))))


def swaddled(m, place, bone, seed, long=1.0, face_out=True):
    """Somebody who is kept for later: a bundle of silk as long as a man, tied round and round."""
    s = place.size
    at = lambda x, y, z: place((x, y, z * long))
    shape = loft([(0, 0, -44, 0, 0), (0, 0, -42, 5, 6), (1, 0, -30, 8, 9), (0, 0, -12, 9.5, 11), (0, 0, 8, 11, 14), (0, 0, 22, 10, 13), (1, 0, 31, 7, 7.5), (2, 0, 40, 8.5, 8), (1, 0, 48, 6, 6), (1, 0, 51, 0, 0)], 14)
    m.add(([at(*p) for p in shape[0]], shape[1]), "silk", bone=bone, sub=2, path=[at(0, 0, -44), at(0, 0, 51)], tint=(0.86, 0.84, 0.92))
    chance = random.Random(seed)
    for k, z in enumerate((-36, -24, -13, -2, 9, 19, 29)):
        r = (6.5, 9, 10.5, 11.5, 13, 13.6, 9)[k]
        lean = chance.uniform(-5, 5)
        put(m, [at((r * 0.86 + 0.8) * math.cos(a), (r + 0.8) * math.sin(a), z + lean * math.sin(a + 0.7)) for a in (math.tau * i / 10 for i in range(11))], [1.5 * s] * 3, "silk", bone, count=18, sides=6, sub=0)
    if face_out:
        m.add(moved(place, ([(x + 8.5, y, z + 40 * long) for x, y, z in ball(2.6, 4.2, 5.0, 10, 7)[0]], ball(2.6, 4.2, 5.0, 10, 7)[1])), "void", bone=bone, sub=1, share=0.5)


def broodmother(m):
    """They gave the river a girl each spring, in white, with lilies in her hair and her hands tied. The river gave nothing back, so
    the girls stayed together. Now they have one belly and one face, and walk on all the hands that were tied."""
    body = frame_at((58, 0, 163), (1, 0, -0.06), (0.06, 0, 1), BRIDE)
    up = lambda x, y, z: body((x, y, z - 76))
    m.bone("root", (0, 0, 0))
    m.bone("hips", (0, 0, 138), "root")
    m.bone("body", up(0, 0, 80), "hips")
    m.bone("head", up(1, 0, 119), "body")
    skull = frame_at(up(8, 0, 135), (1, 0, -0.02), (0.02, 0, 1), 2.4)
    m.bone("jaw", skull((1, 0, -7)), "head")
    m.bone("tail", (-34, 0, 158), "hips")
    for side, s in ((1, "l"), (-1, "r")):
        m.bone(f"arm_{s}", up(0, 16 * side, 110), "body")
        m.bone(f"fore_{s}", up(6, 27 * side, 92), f"arm_{s}")
        m.bone(f"palm_{s}", up(21, 9 * side, 92 if side > 0 else 84), f"fore_{s}")
        m.bone(f"fang_{s}", skull((3, 6.0 * side, -6)), "head")
    for name, x, y in (("lock_l", 2, 8.5), ("lock_r", 2, -8.5), ("lock_b", -9, 0)):
        m.bone(f"{name}1", skull((x, y, 5)), "head")
        m.bone(f"{name}2", skull((x - 1, y * 1.35, -12)), f"{name}1")
        m.bone(f"{name}3", skull((x - 2, y * 1.5, -30)), f"{name}2")
        m.chain([f"{name}1", f"{name}2", f"{name}3"], skull((x - 8, y * 1.45, -46)), 0.22, 0.35)
    m.bone("train1", (92, 0, 160), "hips")
    m.bone("train2", (108, 0, 104), "train1")
    m.chain(["train1", "train2"], (114, 0, 34), 0.30, 0.8)
    for i, (at, size) in enumerate(SACS, 1):
        m.bone(f"sac_{i}", (at[0], at[1], at[2] - size * 0.75), "tail")
    legs = {}
    for k, (angle, root, knee, tip, high) in enumerate(((47, 54, 158, 176, 228), (78, 54, 158, 166, 234), (111, 52, 162, 170, 240), (143, 50, 160, 192, 236)), 1):
        for side, s in ((1, "l"), (-1, "r")):
            a = math.radians(angle)
            way = lambda r, z, x=8: (r * math.cos(a) + x, side * r * math.sin(a), z)
            legs[f"{k}{s}"] = (way(root, 140), way(knee, high), way(tip, 24))
    m.tips, m.curled = {}, {}
    for name, (root, knee, tip) in legs.items():
        m.bone(f"leg_{name}", root, "hips")
        m.bone(f"shin_{name}", knee, f"leg_{name}")
        m.bone(f"paw_{name}", tip, f"shin_{name}")
        m.tips[name] = tip
    import boss_acting
    m.extra = boss_acting.on_hands

    # One trunk for all of them, and the belly. It is nearly black, so that what she carries on it can be seen to shine
    rng = random.Random(21)
    m.add(ball(62, 54, 42, 20, 14), "womb", (6, 0, 140), bone="hips", fuse="skin", sub=2)
    put(m, [(-10, 0, 144), (-42, 0, 158), (-76, 0, 166)], [36, 30, 44], "womb", along(["hips", "tail"], [-16, -52], 0), count=8, sides=16, fuse="skin", sub=2)
    m.add(ball(*WIDE, 24, 16), "womb", tuple(BELLY), (0, 8, 0), bone="tail", fuse="skin", sub=2)
    m.add(ball(66, 74, 52, 18, 12), "womb", (-118, 4, 112), bone="tail", fuse="skin", sub=2)
    m.add(ball(44, 40, 38, 16, 10), "womb", (-220, 0, 146), bone="tail", fuse="skin", sub=2)
    for y, z in ((-15, 136), (15, 136), (0, 156), (0, 124)):
        put(m, [(-238, y * 0.8, z), (-260, y * 1.2, z - 4), (-274, y * 1.7, z - 14)], [15, 10, 2], "chitin", "tail", count=8, sides=10, sub=1)
    for i in range(9):
        a = math.radians(-120 + i * 30)
        m.press((-50, 46 * math.sin(a), 158 + 42 * math.cos(a)), 17, 6, None, "skin")
    # They push from inside: faces, and the flat of a hand
    for a, t, size, turn, seed in ((1.42, 0.50, 3.1, 0.35, 1), (-1.30, 0.44, 3.3, -0.3, 2), (2.0, 0.72, 2.5, -0.5, 3), (-1.75, 0.70, 2.7, 0.5, 4), (0.55, 0.86, 2.3, 0.2, 5)):
        at, out = np.array(belly_at(a, t, -11)), np.array(belly_at(a, t)) - BELLY
        drowned_face(m, frame_at(at, out / WIDE, (0.2 * turn, turn, 1), size), "tail", "skin", "womb", gape=1.25, detail=0.5)
    for a, t, size, side, way in ((1.75, 0.34, 3.4, 1, (-0.25, 0, 1)), (-1.65, 0.58, 3.4, -1, (0.2, 0, 1)), (1.15, 0.70, 3.0, 1, (0.5, 0, 1))):
        at, out = np.array(belly_at(a, t, -3)), unit((np.array(belly_at(a, t)) - BELLY) / WIDE)
        way = unit(np.array(way) - out * (np.array(way) @ out))
        hand(m, side, tuple(at), tuple(way), paint="womb", size=size, spread_out=1.5, claws=None, fuse="skin", bone="tail", curl=0.05, seed=int(a * 10) + 20, front=tuple(np.cross(out, way)), detail=0.4)

    # Sacs that will burst. What they leave behind lies under them: a torn crater
    for i, (at, size) in enumerate(SACS, 1):
        out = unit((np.array(at) - BELLY) / WIDE)
        low = np.array(at) - out * size * 0.55
        m.press(tuple(low), size * 1.25, size * 0.55, tuple(-out), "skin")
        place = frame_at(low, np.cross(out, [0.3, 1, 0.1]), out, size)
        m.add(moved(place, loft([(0, 0, -0.5, 0, 0), (0, 0, -0.44, 0.62, 0.62), (0, 0, -0.1, 0.74, 0.74), (0, 0, 0.02, 0.6, 0.6), (0, 0, -0.14, 0.5, 0.5), (0, 0, -0.3, 0, 0)], 14)), "flesh", bone="tail", sub=1)
        for j in range(8):
            a = math.tau * j / 8 + rng.uniform(-0.2, 0.2)
            x, y = math.cos(a), math.sin(a)
            put(m, [place((x * 0.7, y * 0.7, -0.2)), place((x * 0.90, y * 0.90, 0.14)), place((x * 1.08, y * 1.08, 0.34 + rng.uniform(-0.05, 0.25)))], [size * 0.20, size * 0.17, size * 0.02], "womb", "tail", count=7, sides=7, flat=0.5, sub=0)
        m.add(moved(place, loft([(0, 0, -0.16, 0, 0), (0, 0, -0.12, 0.52, 0.52), (0, 0, 0.2, 0.86, 0.9), (0.03, 0, 0.62, 1.0, 1.0), (0.06, 0.02, 1.04, 0.86, 0.84), (0.08, 0.03, 1.36, 0.48, 0.48), (0.08, 0.03, 1.5, 0, 0)], 16)), "egg", bone=f"sac_{i}", sub=2, share=1.1, lit=0.34, middle=place((0.25, 0.05, 0.50)), wide=size * 1.15, tint=(0.92, 0.66, 0.58))

    # A net of silk carries the belly, as one carries an unborn child
    net = lambda a, t: belly_at(a, t, 2.5)
    for t in (0.24, 0.42, 0.60, 0.77):
        put(m, [net(a, t + 0.05 * math.sin(a * 2 + t * 9)) for a in (math.tau * i / 16 for i in range(17))], [3.4] * 3, "silk", "tail", count=34, sides=7, sub=0)
    for i in range(9):
        a = math.tau * (i + 0.5) / 9
        put(m, [net(a + 0.16 * (-1) ** (k + i), t) for k, t in enumerate((0.13, 0.24, 0.42, 0.60, 0.77, 0.88))], [2.0, 2.8, 2.8, 2.8, 2.6, 1.6], "silk", "tail", count=20, sides=6, sub=0)
    for a, t, size, seed, tilt in ((1.95, 0.44, 1.35, 3, 0.35), (-2.05, 0.68, 1.3, 4, -0.3)):
        at = np.array(belly_at(a, t, 12))
        swaddled(m, frame_at(at - (0, 0, 14), (0.3, math.copysign(1, a), 0), (tilt, 0, -1 if seed == 4 else 1), size), "tail", seed)
    for i in range(12):
        x, y = rng.uniform(-196, -70), rng.uniform(-56, 56)
        z = 112 - 48 * math.sqrt(max(0.1, 1 - ((x + 118) / 84) ** 2 - (y / 84) ** 2))
        put(m, [(x, y, z + 12), (x + 1, y, z - 4), (x + 3, y * 1.02, z - rng.uniform(14, 34))], [4.4, 2.8, 0.7], "silk" if i % 3 else "gore", "tail", count=8, sides=6, sub=0)

    # The arms of the others, pulled out to three times their length. Each still has its rope
    for name, (root, knee, tip) in legs.items():
        side = 1 if name[1] == "l" else -1
        root, knee, tip = (np.array(p, float) for p in (root, knee, tip))
        out = knee - root
        out[2] = 0
        out = unit(out)
        across = np.array((-out[1], out[0], 0.0))
        wrist = tip + (0, 0, 10)
        half = knee + (wrist - knee) * 0.34 + out * 12
        line = [tuple(p) for p in (root * (0.7, 0.7, 1), root + (0, 0, 10), root + (knee - root) * 0.5 + (0, 0, 9), knee - (knee - root) * 0.10, knee + out * 2, half, (half + wrist) / 2 + out * 2, wrist, tip)]
        path = path_points(line, 24)
        weights = by_path(path, [f"leg_{name}", f"shin_{name}"], [0.47])
        pale = dict(colors="DROWNED", fuse="skin", tint=(0.94, 0.80, 0.84), flush=(np.array([0, 0, 140.0]), 60, 130))
        put(m, line, [25, 24, 19, 12, 13.5, 16, 11, 8, 8.5], "skin", weights, count=26, sides=12, sub=2, **pale)
        mid = root + (knee - root) * 0.46
        for off, r in ((7, 11), (-7, 9)):
            put(m, [tuple(root + (0, 0, 14)), tuple(mid + (0, 0, 15) + across * off), tuple(knee + (0, 0, 2))], [6, r, 4], "skin", f"leg_{name}", count=10, sides=9, **pale)
        # Elbow, the two bones below it, and the cords of the wrist
        m.add(ball(10, 10, 9, 10, 8), "skin", tuple(knee + out * 8 + (0, 0, 5)), bone=f"shin_{name}", sub=1, **pale)
        put(m, [tuple(knee + out * 6), tuple(half + out * 7 + across * 4), tuple(wrist + out * 3 + across * 3)], [6, 8, 3.5], "skin", f"shin_{name}", count=10, sides=9, **pale)
        for j in (-1, 1):
            put(m, [tuple(half + across * 7 * j - out * 4), tuple((half + wrist) / 2 + across * 6 * j), tuple(wrist + across * 4 * j)], [2, 2.6, 2.0], "skin", f"shin_{name}", count=8, sides=6, **pale)
        turn = 0.18 * (-1) ** int(name[0]) * side
        way = unit(out + across * turn + (0, 0, 0.02))
        hand(m, side, tuple(tip - way * 3 + (0, 0, 1)), tuple(way), size=3.3, spread_out=1.35, claws="horn", fuse="skin", bone=f"paw_{name}", curl=0.42, seed=int(name[0]) + side, front=tuple(np.cross((0, 0, 1.0), way) * side), colors="BANDAGES", tint=(1.0, 1.02, 0.94))
        for k in range(3):
            c = wrist + (0, 0, 2 + k * 5.0) + (half - wrist) * 0.03 * k
            put(m, [tuple(c + (out * math.cos(a) + across * math.sin(a)) * 11.5 + (0, 0, 1.5 * math.sin(a + k))) for a in (math.tau * i / 9 for i in range(10))], [2.9] * 3, "rope", f"shin_{name}", count=16, sides=6, thick=2.9, sub=0, tint=(1.05, 0.82, 0.74))
        end = wrist + across * 11 * side
        put(m, [tuple(end + (0, 0, 6)), tuple(end + across * 5 * side + out * 3 - (0, 0, 2)), tuple(end + across * 6 * side + out * 5 - (0, 0, 24 + 6 * (int(name[0]) % 2)))], [2.6, 2.4, 1.8], "rope", f"shin_{name}", count=8, sides=6, thick=2.4, sub=0, tint=(1.05, 0.82, 0.74))
        m.blood(tuple(tip + way * 62 - (0, 0, 20)), 34, 0.95)
        if name in ("1r", "2l", "3r", "4l"):
            m.gash([tuple(mid + (knee - root) * u + (0, 0, 17) + across * 5 * math.sin(u * 20)) for u in (-0.16, 0, 0.18, 0.34)], 6, 5, stitches=9 if name in ("2l", "3r") else 0, only="skin")

    # The one who does the looking. She is the only clean thing for miles
    white = dict(colors="PORCELAIN", fuse="woman", sub=1, detail=0.5)
    trunk = [(-5, 0, 64, 13, 17), (-2, 0, 74, 9.5, 12.5), (0, 0, 84, 7.4, 10), (0, 0, 92, 8.2, 11.6), (0.5, 0, 101, 9.8, 14), (-0.5, 0, 109, 8.6, 15.5), (-0.5, 0, 114, 5.6, 9), (1, 0, 118, 3.6, 4), (1, 0, 119, 0, 0)]
    bend = along(["hips", "body"], [164, 194])
    line = lambda points, radii, bone, **options: put(m, [up(*p) for p in points], [r * BRIDE for r in radii], options.pop("paint", "hide"), bone, **{**white, **options})
    shape = loft(trunk, 18)
    m.add(([up(*v) for v in shape[0]], shape[1]), "hide", bone=bend, path=[up(0, 0, 66), up(0, 0, 119)], **{**white, "sub": 2})
    for side in (1, -1):
        line([(6.5, 2.0 * side, 112), (5.6, 8 * side, 113.4), (1, 16 * side, 113)], [0.9, 1.1, 1.3], "body", sides=7)
        for i in range(5):
            z = 106 - i * 4.4
            line([on_body(trunk, a * side, z - (4 + i) * (1 - a / 150) + 2, 0.0) for a in (22, 50, 82, 115)], [0.5, 0.9, 1.0, 0.6], "body", count=10, sides=6)
    neck = along(["body", "head"], [262, 282])
    line([(0, 0, 112), (2.5, 0, 119), (5, 0, 128)], [4.6, 3.1, 3.3], neck, sub=2)
    for side in (1, -1):
        line([(4.6, 1.2 * side, 112), (5.6, 2.4 * side, 119), (4.6, 3.8 * side, 127)], [0.7, 0.9, 0.8], neck, sides=6)
    # A mouth that is quiet until it opens, and then does not stop opening
    face(m, skull, "head", "jaw", fuse="woman", gape=0.26, eyes=(1.0, 0.24, 0.06), seed=33, colors="PORCELAIN", teeth=False)
    for k in range(7):
        a = math.radians(-48 + 16 * k)
        x, y = 4.2 + 6.0 * math.cos(a), 4.6 * math.sin(a)
        put(m, [skull((x, y, -7.2)), skull((x + 0.4, y, -9.4)), skull((x, y, -11.0 - (k % 2)))], [1.5, 1.2, 0.2], "bone", "head", count=4, sides=5, sub=0, colors="IVORIES")
    for side, s in ((1, "l"), (-1, "r")):
        f = lambda *p: skull((p[0], p[1] * side, p[2]))
        for x, y, z, r in ((8.9, 1.9, 4.8, 1.0), (7.5, 4.8, 5.2, 0.85), (6.3, 6.8, 2.6, 0.7)):
            m.add(ball(r * 1.9, r * 1.9, r * 1.9, 10, 8), "eye", f(x, y, z), bone="head", sub=1, share=0.6, color=(1.0, 0.24, 0.06), glow=0.85)
        put(m, [f(2, 6.2, -5), f(6, 8.4, -8), f(10.5, 7.2, -13), f(12.5, 3.0, -17)], [2.8, 4.2, 3.2, 0], "chitin", f"fang_{s}", count=14, sides=10, sub=1)
        # What she has cried
        put(m, [f(8.9, 3.6, -2.0), f(8.9, 4.2, -5.5), f(7.2, 5.0, -10)], [0.9, 1.5, 0.4], "gore", "head", count=8, sides=6, sub=0)
    for i, (y, long) in enumerate(((-2.4, 15), (1.2, 26), (3.6, 11))):
        put(m, [skull((9, y, -12.5)), skull((12.0, y, -13.5)), skull((11.6, y * 1.2, -18)), skull((10.5, y * 1.4, -13 - long))], [2.2, 2.6, 2.0, 0.8], "gore", "jaw", count=10, sides=7, sub=0)

    # The dress. Below the ribs the belly came through it
    hem = skirt([(0.4, 10.6, 17.0, 110), (0.6, 11.6, 16.6, 103), (0.2, 9.6, 13.4, 95), (0, 8.8, 11.6, 86), (-2, 11, 14.6, 78)], 8, 5, 34, 0.05, thick=0.9)
    cloth = dict(colors="PORCELAIN", tint=(0.95, 0.94, 0.94), detail=0.7)
    m.add(([up(*v) for v in hem[0]], hem[1]), "robe", bone=bend, sub=2, **cloth)
    gown = skirt([(-2, 11.5, 15.5, 80), (-4, 17, 22, 72), (-8, 23, 29, 62), (-11, 27, 34, 50), (-13, 28, 36, 40)], 5, 14, 48, 0.09, math.radians(40), math.radians(320), thick=1.0)
    m.add(([up(*v) for v in gown[0]], gown[1]), "robe", bone=along(["hips", "body"], [158, 184]), sub=2, **cloth)
    # In front it still falls to the ground, as it did in the boat
    fall = []
    for i, (px, half, pz) in enumerate(((84, 28, 196), (96, 38, 176), (106, 47, 148), (110, 52, 116), (112, 55, 84), (114, 57, 52), (118, 58, 26))):
        fall.append([(px + 6 * math.sin(j * 1.5 + 0.4) * (0.3 + 0.12 * i) - 0.0075 * ((j - 8) * 7) ** 2 * (1.2 - 0.06 * i), (j - 8) / 8 * half, pz + (9 * (j % 3) - 6 + 8 * (j % 5 == 1) if i == 6 else 0)) for j in range(17)])
    m.add(sheet(fall, 2.6), "robe", bone=along(["hips", "train1", "train2"], [166, 138, 84]), sub=2, share=1.3, **cloth)
    both(m, [up(-8, 9, 112), up(-1, 11.5, 117), up(7, 9.5, 110)], [5, 6, 4], "robe", "body", count=8, sides=8, flat=0.6, sub=1, **cloth)
    for i, (y, long) in enumerate(((-12, 46), (0, 84), (11, 40), (-5, 62))):
        put(m, [(84, y, 190), (100, y * 1.3, 176 - i * 3), (110, y * 1.6, 150), (116, y * 1.5, 168 - long)], [5, 7, 5.6, 2], "gore" if i % 2 else "flesh", "hips", count=14, sides=9)

    # The bundle. Nobody has seen what is in it and lived, and there is nothing in it
    nest = frame_at(up(15.5, 1, 92), (0.86, -0.10, 0.34), (-0.20, 0.86, 0.42), 1.9)
    shape = loft([(0, 0, -15, 0, 0), (0, 0, -14, 3, 3.2), (0, 0, -6, 6, 6.6), (0.4, 0, 3, 6.6, 7.2), (0.6, 0, 10, 6.0, 6.2), (0.2, 0, 15, 3.4, 3.4), (0, 0, 16.4, 0, 0)], 14)
    m.add(moved(nest, shape), "robe", bone="body", sub=2, path=[nest((0, 0, -15)), nest((0, 0, 16))], **{**cloth, "tint": (1.0, 0.98, 0.96)})
    m.add(moved(nest, ([(x + 5.2, y, z + 9) for x, y, z in ball(1.8, 3.5, 3.9, 12, 8)[0]], ball(1.8, 3.5, 3.9, 12, 8)[1])), "void", bone="body", sub=1, share=0.6)
    put(m, [nest((5.0 + 1.2 * math.cos(2 * a), 4.6 * math.cos(a), 9 + 5.0 * math.sin(a))) for a in (math.tau * i / 10 for i in range(11))], [2.0] * 3, "robe", "body", count=16, sides=7, sub=0, **cloth)
    for z, lean in ((-10, 1.5), (-5, -1.5), (0.5, 1.5)):
        r = 6.9 if z > -8 else 5.2
        put(m, [nest((r * math.cos(a), (r + 0.5) * math.sin(a), z + lean * math.sin(a))) for a in (math.tau * i / 10 for i in range(11))], [1.7] * 3, "silk", "body", count=16, sides=6, sub=0)
    for side in (1, -1):
        put(m, [up(13, 9 * side, 96 if side > 0 else 88), up(6, 12 * side, 106), up(-6, 8 * side, 113), up(-9, 0, 111)], [3.4, 3.6, 3.6, 3.0], "silk", "body", count=12, sides=7, sub=0)

    # Her own arms hold it, as long as she does not need them
    for side, s in ((1, "l"), (-1, "r")):
        palm = m_at = np.array((21, 9 * side, 92 if side > 0 else 84), float)
        points = [(-1, 11 * side, 109), (0, 16.5 * side, 110), (2, 21 * side, 102), (5, 25.5 * side, 95), (6.5, 26.6 * side, 91), (12, 22 * side, 90), (17, 15 * side, 90 if side > 0 else 86), tuple(m_at)]
        arm = by_path(path_points([up(*p) for p in points], 24), [f"arm_{s}", f"fore_{s}"], [0.50])
        line(points, [3.0, 4.0, 3.0, 2.5, 2.7, 2.7, 2.1, 1.7], arm, count=26, sides=10)
        a, b = np.array(up(*points[-2])), np.array(up(*points[-1]))
        hand(m, side, tuple(b), tuple(unit(b - a) + (0.1, 0, -0.1)), paint="hide", size=1.95, fuse="woman", seed=40 + side, curl=0.55, spread_out=1.1, front=(0.3, 0, 1), colors="PORCELAIN", detail=0.4)
        m.blood(tuple(b + (unit(b - a)) * 32), 20, 0.9)

    # Hair that is still wet, and the lilies
    high = skull((0, 0, 0))[2]
    for name, angles, spread_ in (("lock_l", range(76, 136, 12), 1), ("lock_r", range(224, 290, 12), 1), ("lock_b", range(140, 222, 11), 0)):
        weigh = along(["head", f"{name}1", f"{name}2", f"{name}3"], [high + 18, high + 4, high - 26, high - 64])
        for i, angle in enumerate(angles):
            a = math.radians(angle)
            c, v = math.cos(a), math.sin(a)
            long = rng.uniform(58, 76) + (8 if spread_ else 14)
            put(m, [skull((7.5 * c - 1, 6.6 * v, 9.5)), skull((10.4 * c - 2, 9.8 * v, 3)), skull((11.5 * c - 4, 11.0 * v, -12)), skull((11 * c - 8, 11.5 * v, -12 - long * 0.36)), skull((10 * c - 10 + rng.uniform(-3, 3), 12 * v + rng.uniform(-3, 3), -8 - long * 0.68))], [4, 7.0, 7.6, 6.2, 0.4], "locks", weigh, count=14, sides=7, flat=0.55, sub=1)
    cap = ball(10.6, 9.2, 8.2, 16, 10)
    m.add(moved(skull, ([(x - 1.8, y, z + 3.2) for x, y, z in cap[0]], cap[1])), "locks", bone="head", sub=2, path=[skull((10, 0, 8)), skull((-3, 0, 12)), skull((-13, 0, 2))])
    for i, a in enumerate(math.radians(d) for d in (-112, -72, -36, 4, 40, 76, 116, 180)):
        out = np.array((math.cos(a), math.sin(a), 0.75))
        at = np.array((8.8 * math.cos(a) - 1.4, 8.6 * math.sin(a), 8.6 + 1.2 * (i % 2)))
        size, side = (6.2, 4.8, 5.6, 6.6, 5.0, 6.0, 5.2, 6.4)[i], unit(np.cross(out, (0, 0, 1.0)))
        other = np.cross(unit(out), side)
        for k in range(5):
            b = math.tau * k / 5 + i
            petal = side * math.cos(b) + other * math.sin(b)
            put(m, [skull(tuple(at)), skull(tuple(at + (unit(out) * 0.55 + petal * 0.55) * size * 0.7)), skull(tuple(at + (unit(out) * 0.5 + petal * 1.1) * size))], [1.8, 3.6, 0.2], "silk", "head", count=6, sides=6, flat=0.45, sub=0, tint=(1.1, 1.08, 1.04))
        m.add(ball(2.2, 2.2, 2.2, 7, 5), "gore", skull(tuple(at + unit(out) * size * 0.4)), bone="head", sub=0)
    rim_ = [skull((9.6 * math.cos(a) - 1.4, 9.0 * math.sin(a), 7.4 + 0.8 * math.sin(5 * a))) for a in (math.tau * k / 14 for k in range(15))]
    put(m, rim_, [2.2] * 3, "rope", "head", count=24, sides=6, thick=2.2, sub=0, tint=(0.6, 0.9, 0.6))

    m.blood(up(16, 0, 78), 24, 0.95)
    m.blood((114, 0, 128), 42, 1.0)
    m.blood((118, 10, 34), 46, 0.9)
    for at, size in SACS:
        m.blood((at[0], at[1], at[2] - size * 0.7), size * 1.5, 0.8)
    giant(m, 112)
    m.grain, m.fine = 2.1, {"woman": 0.7}
