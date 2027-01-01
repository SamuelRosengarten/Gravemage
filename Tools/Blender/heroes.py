"""The four the player can be: Mage, Warrior, Guardian and Assassin. Made with sculpted.py, like the Oathbroken of oathbound.py.

They share one skeleton plan. `weapon` and `palm_l` are where the game hangs weapons, which point along +X at rest. The game hides
whatever belongs to `weapon`, so hands belong to `fist_l` and `fist_r`: these close around the weapon and turn to face the forearm.
"""

import math
import random

import numpy as np

from acting import frame, unit
from brood import both, frame_at, hand, moved, on_body, outline_at, put, strands
from courtiers import human_bones
from figures import along, around_legs, cape, limb, loft, share, sheet, skirt, smooth_step
from oathbound import long_bone, rim, ring_at, rivets
from rpg_mesh import ball, box, cone, cylinder, gem

LILAC, AMBER, VENOM = (0.43, 0.17, 1.0), (1.0, 0.55, 0.13), (0.30, 1.0, 0.50)
FLAME = (1.0, 0.62, 0.20)


# Shared

def closed_hands(stage, world, pose):
    """Turns the hands around what they hold, so that the wrist always looks at its forearm."""
    rest, model = stage.rest, stage.model
    for s, held in (("l", "palm_l"), ("r", "weapon")):
        at = world[held][1]
        if s == "l" and model.open_left:
            world["fist_l"] = (world["fore_l"][0], at)
            continue
        along_rest = np.array(model.bar_left if s == "l" else (1.0, 0.0, 0.0))
        bar = world[held][0] @ along_rest
        if s == "l" and pose["grip"][0] > 0:
            bar = unit(bar * (1 - pose["grip"][0]) + world["weapon"][0][:, 0] * pose["grip"][0])
        flat = lambda v, axis: v - axis * (v @ axis)
        before = unit(flat(rest[f"fore_{s}"] - rest[held], along_rest))
        after = unit(flat(unit(world[f"fore_{s}"][1] - at), bar)) if abs(unit(world[f"fore_{s}"][1] - at) @ bar) < 0.995 else world[f"fore_{s}"][0] @ before
        world[f"fist_{s}"] = (frame(bar, after) @ frame(along_rest, before).T, at)


def skeleton(m, open_left=False, bar_left=(1.0, 0.0, 0.0), **joints):
    human_bones(m, **joints)
    m.open_left, m.bar_left, m.extra = open_left, bar_left, closed_hands
    hand_l = m.joints["hand"]
    m.bone("fist_l", hand_l, "fore_l")
    m.bone("fist_r", (hand_l[0], -hand_l[1], hand_l[2]), "fore_r")


def sides():
    return (1, "l"), (-1, "r")


def mirrored(side):
    return lambda x, y, z: (x, y * side, z)


def elbow(m, s):
    z = m.joints["elbow"][2]
    return along([f"arm_{s}", f"fore_{s}"], [z + 6, z - 6])


def knee(m, s):
    z = m.joints["knee"][2]
    return along([f"leg_{s}", f"shin_{s}"], [z + 7, z - 6])


def yoke(inner=12, outer=30, amount=0.5):
    """What lies on the shoulders gives way when an arm goes up."""
    def weigh(p):
        t = amount * smooth_step(inner, outer, abs(p[1]))
        return share(("body", 1 - t), ("arm_l" if p[1] > 0 else "arm_r", t))
    return weigh


def fist(m, side, paint, size=1.0, **look):
    """A hand closed around a bar along X. The wrist is above it, the fingers come round from outside and below."""
    s = "l" if side > 0 else "r"
    x, y, z = m.joints["hand"]
    f = lambda a, out, up: (x + a * size, side * (y + out * size), z + up * size)
    line = lambda points, radii, **more: put(m, [f(*p) for p in points], [r * size for r in radii], paint, f"fist_{s}", fuse=f"fist_{s}", sub=1, **{**look, **more})
    for a in (-1.8, 1.8):
        line([(a * 0.7, -0.6, 9.5), (a, 1.6, 5), (a, 3.4, 0.6)], [2.9, 3.2, 2.7], count=6)
    for i in range(4):
        a = 3.9 - 2.5 * i
        line([(a, 3.9, 0.6), (a * 1.02, 3.9, -2.4), (a, 0.8, -4.4), (a, -2.8, -2.9), (a, -3.2, 0.2)], [1.75, 1.6, 1.5, 1.45, 1.1], count=10, sides=7)
    line([(3.0, 1.4, 5.4), (4.2, -2.0, 4.4), (5.0, -3.6, 1.4), (4.6, -3.4, -1.4)], [1.8, 1.7, 1.45, 1.1], count=8, sides=7)


def ring_on(a, b, t, radius, steps=12):
    """A circle around the limb from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    axes = frame(b - a, (0.0, 0.0, 1.0) if abs(unit(b - a)[2]) < 0.9 else (1.0, 0.0, 0.0))
    return [tuple(a + (b - a) * t + radius * (axes[:, 1] * math.cos(c) + axes[:, 2] * math.sin(c))) for c in (math.tau * i / steps for i in range(steps))]


def wraps(m, a, b, low, high, turns, bone, thick=1.15, paint="cloth", **options):
    """A bandage or strap wound around the limb from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    axes, count = frame(b - a, (0.13, 0.21, 0.97) if abs(unit(b - a)[2]) < 0.9 else (1.0, 0.0, 0.0)), int(turns * 9)
    line = []
    for i in range(count + 1):
        t = i / count
        c, r = math.tau * turns * t, low + (high - low) * t
        line.append(tuple(a + (b - a) * t + r * (axes[:, 1] * math.cos(c) + axes[:, 2] * math.sin(c))))
    put(m, line, [thick] * 3, paint, bone, count=count + 1, sides=6, sub=0, **options)


def shell(m, sections, low, high, start, end, bone, paint="metal", thick=1.4, out=0.0, ridge=0.0, gone=None, rows=12, columns=28, **options):
    """Plate that follows a body. gone(angle, z) says where it broke away."""
    grid = []
    for i in range(rows):
        z = low + (high - low) * i / (rows - 1)
        line = []
        for j in range(columns):
            a = start + (end - start) * j / (columns - 1)
            x, y, zz = on_body(sections, a, z, out)
            line.append((x + ridge * math.exp(-(a / 13) ** 2) * math.sin(math.pi * i / (rows - 1)), y, zz))
        grid.append(line)
    verts, total = [], rows * columns
    for way in (thick / 2, -thick / 2):
        for i in range(rows):
            for j in range(columns):
                a = math.radians(start + (end - start) * j / (columns - 1))
                x, y, z = grid[i][j]
                verts.append((x + way * math.cos(a), y + way * math.sin(a), z))
    middle = lambda i, j: (start + (end - start) * (j + 0.5) / (columns - 1), low + (high - low) * (i + 0.5) / (rows - 1))
    there = lambda i, j: 0 <= i < rows - 1 and 0 <= j < columns - 1 and not (gone and gone(*middle(i, j)))
    faces = []
    for i in range(rows - 1):
        for j in range(columns - 1):
            if there(i, j):
                a, b, c, d = i * columns + j, i * columns + j + 1, (i + 1) * columns + j + 1, (i + 1) * columns + j
                faces += [(a, b, c, d), (a + total, d + total, c + total, b + total)]
                for (p, q), other in (((a, b), (i - 1, j)), ((b, c), (i, j + 1)), ((c, d), (i + 1, j)), ((d, a), (i, j - 1))):
                    if not there(*other):
                        faces.append((p, p + total, q + total, q))
    used = {k: n for n, k in enumerate(sorted({k for f in faces for k in f}))}
    m.add(([verts[k] for k in used], [tuple(used[k] for k in f) for f in faces]), paint, bone=bone, **{"sub": 1, **options})


def lames(m, side, count, size, at, step, tilt, trim="BRASSES", squash=0.8, **look):
    """Plates over a shoulder, one under the other."""
    s = "l" if side > 0 else "r"
    for i in range(count):
        r = size - i * 0.85
        verts, faces = ball(r, r * 0.98, r * (squash - 0.05 * i), 18, 12)
        x, y, z = (a + b * i for a, b in zip(at, step))
        m.add(([(a, b, max(c, -r * 0.18)) for a, b, c in verts], faces), "metal", (x, side * y, z), (-side * (tilt + i * 6), 0, 0), bone=f"arm_{s}", sub=1, share=0.9, **look)
    if trim:
        x, y, z = at
        turn, r = math.radians(tilt), size * 1.02
        edge = [(r * math.cos(a), r * 0.98 * math.sin(a), -size * 0.17) for a in (math.tau * i / 16 for i in range(16))]
        rim(m, [(x + a, side * (y + b * math.cos(turn) + c * math.sin(turn)), z - b * math.sin(turn) + c * math.cos(turn)) for a, b, c in edge], 0.95, f"arm_{s}", closed=True, colors=trim, rust=0.15)


def little_skull(m, at, forward, up, size, bone, fuse, **look):
    """A human skull about 2 * size wide."""
    place = frame_at(at, forward, up, size)
    add = lambda shape, move, paint="bone", **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, move)) for v in shape[0]], shape[1])), paint, bone=bone, **{**look, **more})
    add(ball(1.15, 0.95, 1.0, 12, 9), (0, 0, 0), fuse=fuse)
    add(ball(0.55, 0.62, 0.6, 10, 7), (0.72, 0, -0.72), fuse=fuse)
    for y in (0.4, -0.4):
        m.press(place((1.15, y, -0.12)), 0.40 * size, 0.5 * size, tuple(-place.axes[:, 0]), fuse)
        add(ball(0.18, 0.28, 0.28, 8, 6), (0.93, y, -0.12), "gore", tint=(0.12, 0.1, 0.14), sub=0, share=0.6)


def candle(m, at, height, radius, bone, seed, lean=(0, 0)):
    """Burnt down on somebody's shoulder, with the wax run over whatever is below."""
    chance = random.Random(seed)
    x, y, z = at
    top = (x + lean[0], y + lean[1], z + height)
    put(m, [(x, y, z - 2.5), (x, y, z), ((x + top[0]) / 2, (y + top[1]) / 2, z + height / 2), top], [radius * 1.7, radius * 1.3, radius, radius * 1.04], "wax", bone, count=7, sides=10, sub=1)
    for i in range(4):
        a = math.tau * i / 4 + chance.uniform(0, 1)
        c, s, long = math.cos(a) * radius, math.sin(a) * radius, chance.uniform(0.35, 0.95) * height
        put(m, [(top[0] + c, top[1] + s, top[2] - 0.3), (top[0] + c * 1.1, top[1] + s * 1.1, top[2] - long * 0.6), (top[0] + c * 1.15, top[1] + s * 1.15, top[2] - long)], [0.5, 0.65, 0.85], "wax", bone, count=5, sides=6, sub=0)
    x, y, z = top
    put(m, [(x, y, z + 0.2), (x, y, z + 1.8), (x - 0.5, y, z + 4.2), (x - 1.3, y, z + 7.2)], [0.7, 1.75, 1.3, 0.1], "eye", bone, count=7, sides=8, sub=1, color=FLAME, glow=0.9)


def boot(m, side, colors="LEATHERS", size=1.0, top=30, tint=(1, 1, 1)):
    s, f = ("l" if side > 0 else "r"), mirrored(side)
    (kx, ky, kz), (ax, ay, az) = m.joints["knee"], m.joints["ankle"]
    put(m, [f(kx + 0.6, ky, top), f((kx + ax) / 2 - 0.4, (ky + ay) / 2, (top + az) / 2 + 2), f(ax - 0.3, ay, az + 1)], [6.4 * size, 6.3 * size, 4.9 * size], "leather", f"shin_{s}", count=8, sides=12, sub=1, colors=colors, tint=tint)
    put(m, [f(ax - 5, ay, 4.4), f(ax + 1, ay, 5.6), f(ax + 8, ay + 0.9, 4.3), f(ax + 15.5, ay + 1.7, 3.2)], [4.2 * size, 5.2 * size, 4.5 * size, 3.2 * size], "leather", f"foot_{s}", count=10, sides=10, sub=1, flat=0.9, colors=colors, tint=tint)
    m.add(ball(5.2 * size, 4.4 * size, 3.3 * size, 12, 8), "metal", f(ax + 15.0, ay + 1.6, 3.2), bone=f"foot_{s}", sub=1, colors="STEELS", rust=0.9, tint=tint)
    rim(m, [f(ax + 9 * math.cos(a) * 1.35 + 5.5, ay + 1 + 5.2 * size * math.sin(a), 1.3) for a in (math.tau * i / 14 for i in range(14))], 1.3, f"foot_{s}", "leather", closed=True, tint=(0.4, 0.4, 0.42))
    put(m, [f(ax + 2, ay - 5.6 * size, 4.4), f(ax + 4, ay, 10.0 * size ** 0.5), f(ax + 5, ay + 6.0 * size, 4.2)], [1.1, 1.3, 1.1], "leather", f"foot_{s}", count=8, sides=6, sub=0, colors="STRAPS")
    for z in (top - 3, (top + az) / 2, az + 4):
        t = (kz - z) / (kz - az)
        middle = np.array(f(kx + (ax - kx) * t, ky + (ay - ky) * t, z))
        rim(m, [tuple(middle + (6.9 * size * math.cos(a), 6.7 * size * math.sin(a), 0.8 * math.cos(a))) for a in (math.tau * i / 12 for i in range(12))], 0.95, f"shin_{s}", "leather", closed=True, colors="STRAPS")


def living_head(m, place, colors="SKINS", jaw=1.0, eyes=(0.95, 0.86, 0.66), glow=0.25, **look):
    """A man's head, 20 from the brow to the nape in its own space, +X forward."""
    size = place.size
    line = lambda points, radii, **more: put(m, [place(p) for p in points], [r * size for r in radii], "hide", "head", **{**dict(fuse="head", sides=8, colors=colors), **look, **more})
    add = lambda shape, move, **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, move)) for v in shape[0]], shape[1])), "hide", bone="head", fuse="head", sub=2, colors=colors, **look, **more)
    add(ball(9.6, 7.9, 9.0, 16, 12), (-0.5, 0, 1.5))
    add(ball(6.0, 6.3 * jaw, 6.6, 12, 9), (4.4, 0, -5))
    line([(4.5, 5.4 * jaw, -9), (8.6, 3.0, -10.6), (9.6, 0, -10.8), (8.6, -3.0, -10.6), (4.5, -5.4 * jaw, -9)], [1.8, 2.2, 2.6, 2.2, 1.8], count=9)
    line([(8.4, 0, 2.2), (11.4, 0, -1.8), (10.4, 0, -3.8)], [1.2, 1.5, 1.7], count=6)
    for side in (1, -1):
        f = lambda *p: place((p[0], p[1] * side, p[2]))
        put(m, [f(9.0, 1.2, 2.6), f(8.2, 4.8, 3.2), f(4.0, 7.3, 1.4)], [1.5 * size, 1.8 * size, 1.1 * size], "hide", "head", fuse="head", sides=7, colors=colors, **look)
        put(m, [f(8.4, 3.2, -4.0), f(6.0, 6.2, -3.0), f(1.0, 7.6, -2.0)], [1.2 * size, 1.8 * size, 1.1 * size], "hide", "head", fuse="head", sides=7, colors=colors, **look)
        m.press(f(10, 3.6, -0.2), 3.1 * size, 2.6 * size, tuple(-place.axes[:, 0]), "head")
        m.add(moved(place, ([(x + 7.3, y + side * 3.5, z - 0.3) for x, y, z in ball(1.5, 1.6, 1.3, 9, 7)[0]], ball(1.5, 1.6, 1.3, 9, 7)[1])), "eye", bone="head", sub=1, share=0.6, color=eyes, glow=glow)
        put(m, [f(-1.5, 8.0, -3.4), f(-1.0, 9.2, 0), f(0.2, 8.4, 2.2)], [0.9 * size, 1.5 * size, 0.9 * size], "hide", "head", fuse="head", sides=7, colors=colors, **look)


# The mage

def mage(m):
    """He buries others for a living and borrows what they no longer need: a patched violet robe with its old gold, bones over the shoulders, candles to read by."""
    skeleton(m, open_left=True, hip=(0, 8.5, 66), knee=(4, 9.5, 37), ankle=(-1, 10, 8), shoulder=(0, 18, 108), elbow=(-4, 28, 84), hand=(13, 31, 65), neck=114)
    for name, at, parent in (("hat1", (-1.5, -3.5, 147), "head"), ("hat2", (-4, -11, 154), "hat1"), ("train1", (-13, 0, 72), "hips"), ("train2", (-19, 0, 42), "train1"), ("book", (-13, 14, 72), "hips")):
        m.bone(name, at, parent)
    m.chain(["hat1", "hat2"], (-9, -24, 148), 0.45, 0.7)
    m.chain(["train1", "train2"], (-26, 0, 10), 0.22, 0.9, behind=6)
    m.chain(["book"], (-17, 17, 50), 0.35, 0.8)

    for side, s in sides():
        f = mirrored(side)
        put(m, [f(0, 8.5, 66), f(3, 9.3, 48), f(4, 9.5, 37), f(1, 9.8, 22)], [7.5, 6.6, 5.8, 5.4], "cloth", knee(m, s), count=10, sides=10, colors="SHROUDS")
        boot(m, side, top=27, tint=(0.8, 0.72, 0.8))

    # Robe: a dark shirt below, the violet one open in front and torn, its train drags behind
    spine = along(["hips", "body"], [62, 78])
    trunk = [(0, 0, 60, 11.5, 13.5), (0, 0, 68, 11.5, 13.8), (0, 0, 76, 10.4, 12.6), (0, 0, 88, 11.4, 14.4), (0, 0, 100, 11.8, 16.2), (-1, 0, 109, 9.5, 15), (-0.5, 0, 114, 6.4, 7.5), (-0.5, 0, 117, 0, 0)]
    m.add(loft(trunk, 20), "robe", bone=spine, sub=2, colors="VIOLETS", detail=0.6, pattern=lambda q: (q[:, 0] > 2) & (np.abs(q[:, 1]) < 4.6), second="SHROUDS", share=0.7)
    m.add(skirt([(0, 12.0, 14.0, 72), (0.5, 14.5, 16.5, 56), (1, 17, 19, 34), (1, 18.5, 21, 14)], 3, 9, 30, 0.05, thick=1.0), "robe", bone=around_legs(66, 26, 0.8), sub=2, colors="SHROUDS", share=0.6)
    legs, low = around_legs(66, 24, 0.8), along(["hips", "train1", "train2"], [72, 56, 26])
    def train(p):
        back = smooth_step(-2, -13, p[0])
        return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in low(p)])
    rows = [(0, 13.0, 15.0, 74), (-0.5, 15.0, 17.0, 62), (-1.5, 18.5, 20.5, 42), (-3.0, 22.5, 24, 22), (-4.5, 25.5, 26.5, 8)]
    open_front = math.radians(26)
    hem = lambda q: (np.abs(np.arctan2(q[:, 1], q[:, 0] + 1.5)) < open_front + 0.19 - 0.0016 * (74 - q[:, 2])) | ((q[:, 2] > 20) & (q[:, 2] < 23.4))
    m.add(skirt(rows, 7, 30, 46, 0.085, open_front, math.tau - open_front, 1.3), "robe", bone=train, sub=2, colors="VIOLETS", pattern=hem, second="GILDED", share=1.1, fade=(60, 6))
    belt = [on_body(trunk, a, 73 - 1.5 * math.cos(math.radians(a)), 2.6) for a in range(0, 360, 20)]
    rim(m, belt, 1.8, "hips", "leather", closed=True, colors="STRAPS")
    rim(m, [(x * 1.02, y * 1.02, z - 3.4) for x, y, z in belt], 1.0, "hips", "rope", closed=True, thick=1.0)
    m.add(box(2.6, 7.4, 7, 0.3), "metal", (14.6, 0, 72), bone="hips", sub=0, bevel=0.5, colors="BRASSES", rust=0.1)
    little_skull(m, (12.8, -10.5, 66), (0.8, -0.6, -0.1), (0, 0, 1), 4.0, "hips", "trophy")
    for i, (y, z) in enumerate(((5.5, 62), (8.6, 60.5))):
        m.add(cylinder(1.9, 6.5, 1.6, 9), "glass", (14.6 - i * 1.6, y, z), bone="hips", sub=1, color=LILAC if i else VENOM)

    # The grimoire on its chain, where the camera sees it from behind
    place = frame_at((-17.5, 16.5, 57), (-0.84, 0.54, 0.0), (0.1, 0.05, 1), 1.0)
    part = lambda size, at, paint, **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, at)) for v in box(*size, 0.12)[0]], box(*size, 0.12)[1])), paint, bone="book", sub=0, **more)
    part((1.3, 15.5, 20), (2.9, 0, 0), "leather", colors="CRIMSONS", bevel=0.4)
    part((1.3, 15.5, 20), (-2.9, 0, 0), "leather", colors="CRIMSONS", bevel=0.4)
    part((5, 13.8, 18.4), (0, 0.4, 0), "bone", colors="IVORIES", bevel=0.3)
    part((7.4, 2.0, 20.2), (0, -7.6, 0), "leather", colors="CRIMSONS", bevel=0.6)
    for y, z in ((6.2, 8.5), (6.2, -8.5), (-5.6, 8.5), (-5.6, -8.5)):
        part((7.6, 4, 4), (0, y, z), "metal", colors="BRASSES", rust=0.1, bevel=0.4)
    m.add(moved(place, ([(x + 3.8, y, z) for x, y, z in ball(1.3, 3.6, 4.4, 12, 8)[0]], ball(1.3, 3.6, 4.4, 12, 8)[1])), "metal", bone="book", sub=1, colors="BRASSES", rust=0.05)
    put(m, [(-10, 12, 74), (-15, 15, 71), (-17.5, 16.5, 68)], [0.9] * 3, "metal", along(["hips", "book"], [74, 69]), count=6, sides=6, sub=0, colors="BRASSES")

    # Sleeves, wide enough to lose a hand in
    for side, s in sides():
        f = mirrored(side)
        put(m, [f(-1, 13, 110), f(0, 18.5, 108), f(-2.5, 23.5, 96), f(-4, 28, 84), f(1, 29, 77), f(7, 30, 70.5)], [5, 7.2, 6.4, 6.4, 8.0, 9.8], "robe", elbow(m, s), count=18, sides=14, colors="VIOLETS", sub=1)
        a, b = f(-4, 28, 84), f(13, 31, 65)
        rim(m, ring_on(a, b, 0.70, 9.9, 16), 1.15, f"fore_{s}", closed=True, colors="BRASSES", rust=0.1)
        put(m, [f(1, 29, 78.5), f(8, 30, 70.5), f(12.6, 30.9, 65.5)], [4.0, 3.9, 3.0], "cloth", f"fore_{s}", count=7, sides=10, colors="BANDAGES")
        wraps(m, f(5, 29.6, 74), f(12.8, 31, 65.2), 4.1, 3.3, 3.2, f"fore_{s}", 0.95, colors="BANDAGES")
        # Cloth that hangs from the cuff
        put(m, [f(6, 30.4, 62.5), f(4, 31, 55), f(3.4, 31.4, 46)], [4.6, 3.4, 0.3], "robe", f"fore_{s}", count=8, sides=8, flat=0.32, colors="VIOLETS", sub=1)
    fist(m, -1, "cloth", 1.05, colors="BANDAGES", detail=0.6)
    hand(m, 1, (13, 31, 65), (0.66, 0.06, -0.72), paint="cloth", size=1.12, claws=None, fuse="fist_l", bone="fist_l", curl=0.45, spread_out=1.3, seed=3, front=(0.7, 0, 0.7), colors="BANDAGES", detail=0.6)
    put(m, [(12, -29.5, 69), (8, -29, 63), (5, -30, 55)], [1.3, 1.5, 0.3], "cloth", "fore_r", count=7, sides=6, flat=0.3, colors="BANDAGES")

    # Mantle with a gold hem, and over it a collar of other people's ribs
    top = yoke(14, 30, 0.55)
    m.add(skirt([(-1, 8.5, 10, 116), (-1, 13.5, 18, 112.5), (-1, 17, 24, 104), (-1, 19.5, 27, 93), (-1, 20.5, 28, 86)], 11, 8, 34, 0.06, thick=1.3), "robe", bone=top, sub=2, colors="VIOLETS", lift=(88, 112, 0.17),
          pattern=lambda q: (q[:, 2] < 93.5) & (q[:, 2] > 90), second="GILDED", share=1.1)
    for i in range(14):
        a = math.radians(24 + i * 24)
        if i in (4, 11):
            continue
        c, s_ = math.cos(a), math.sin(a)
        long = 1.0 + 0.12 * math.sin(i * 2.3)
        put(m, [(-1 + 9.5 * c, 11.5 * s_, 115.4), (-1 + 14.5 * c * long, 19 * s_ * long, 114.2), (-1 + 17.6 * c * long, 25 * s_ * long, 107.5), (-1 + 18.6 * c * long, 27.2 * s_ * long, 100)], [1.9, 1.7, 1.45, 0.5], "bone", top, count=9, sides=7, sub=1, tint=(1.05, 1.02, 0.98))
    put(m, [(10, -5, 112), (11.5, 0, 110.5), (10, 5, 112), (4, 10, 115), (-6, 9.6, 117), (-10, 0, 117.5), (-6, -9.6, 117), (4, -10, 115), (10, -5, 112)], [2.3, 2.5, 2.3, 2.2, 2.2, 2.3, 2.2, 2.2, 2.3], "robe", "body", count=26, sides=9, colors="SHROUDS", sub=1)
    m.add(ball(1.8, 3.8, 3.8, 12, 8), "metal", (14.4, 0, 106.5), bone="body", sub=1, colors="BRASSES", rust=0.05)
    m.add(ball(1.5, 2.1, 2.1, 10, 7), "eye", (15.4, 0, 106.5), bone="body", sub=1, color=LILAC, glow=0.7)
    # Candles on the left shoulder, around a skull
    little_skull(m, (1.5, 21.5, 116.5), (0.75, 0.65, 0.05), (0, 0.15, 1), 5.0, top, "reader")
    for i, (x, y, z, h, r) in enumerate(((-6.5, 19.5, 113.5, 10, 2.1), (-3.5, 26, 110.5, 6, 2.0), (-10.5, 14.5, 113.5, 6, 1.8), (0.6, 21, 121, 4.5, 1.9))):
        candle(m, (x, y, z), h, r, top, i)

    # Under the hat: a face like an unlit room, and two lights in it
    m.add(ball(8.6, 7.6, 9.4, 14, 10), "cloth", (2.0, 0, 125), bone="head", sub=1, colors="SHROUDS", tint=(0.35, 0.3, 0.4), detail=0.2)
    for side in (1, -1):
        m.add(ball(1.5, 2.1, 1.45, 10, 8), "eye", (10.0, side * 3.5, 125.6), (side * 14, 0, side * 16), bone="head", sub=1, share=0.8, color=LILAC, glow=1.0)
    put(m, [(8.6, -4.5, 119.5), (10.2, 0, 118.6), (8.6, 4.5, 119.5), (0, 8.6, 120), (-7, 0, 120.5), (0, -8.6, 120), (8.6, -4.5, 119.5)], [2.3, 2.6, 2.3, 2.2, 2.2, 2.2, 2.3], "cloth", "head", count=20, sides=8, colors="BANDAGES", tint=(0.8, 0.76, 0.84), sub=1)
    m.add(skirt([(-1, 10.0, 9.6, 133), (-1.6, 11.6, 11, 125), (-2.4, 12.4, 12.6, 116), (-3, 13, 15, 111)], 4, 3, 24, 0.05, math.radians(56), math.radians(304), 1.6), "robe", bone=along(["body", "head"], [113, 121]), sub=2, colors="VIOLETS", fade=(150, 96))
    # The hat: no wider than the mantle, its brim bent up in front so that the eyes are seen
    chance, n = random.Random(12), 28
    grid = []
    for t in (0.0, 0.4, 0.8, 1.0):
        line = []
        for i in range(n):
            a = math.tau * i / n
            r = 9.4 + t * (11.2 + 1.3 * math.sin(3 * a + 1) - 3.6 * max(0, math.cos(a)) ** 2 + (chance.uniform(-1.3, 0.8) if t == 1 else 0) - (4 if i == 9 and t > 0.5 else 0))
            line.append((r * math.cos(a), r * math.sin(a), 3.4 * t * t * max(0, math.cos(a)) - 2.8 * t * t * abs(math.sin(a)) - 2.4 * t * max(0, -math.cos(a))))
        grid.append([*line, line[0]])
    m.add(sheet(grid, 1.5), "robe", (0.4, 0, 133), (0, -6, 0), bone="head", sub=2, colors="VIOLETS", tint=(0.62, 0.58, 0.66), detail=0.6, pattern=lambda q: np.hypot(q[:, 0] - 0.4, q[:, 1]) > 18.6 - 3.4 * np.clip(q[:, 0] / 18, 0, 1) ** 2, second="GILDED")
    cap = along(["head", "hat1", "hat2"], [-1.5, -6, -14], 1)
    put(m, [(0.6, 0, 131), (0.2, -0.3, 137.5), (-0.6, -1.5, 143.5), (-2, -4.8, 150), (-4, -11, 155), (-6.5, -18.5, 154.5), (-9, -24, 148)], [10.4, 9.4, 7.8, 6.2, 4.6, 3.0, 0.4], "robe", cap, count=24, sides=16, colors="VIOLETS", tint=(0.62, 0.58, 0.66), sub=1, detail=1.1)
    rim(m, [(0.3 + 10.4 * math.cos(a), 10.2 * math.sin(a), 135.2 + 1.0 * math.cos(a)) for a in (math.tau * i / 18 for i in range(18))], 1.5, "head", "leather", closed=True, colors="STRAPS")
    for i, a in enumerate((-52, -26, 0, 26, 52, 150, 205)):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        if a:
            put(m, [(0.3 + 11.8 * c, 11.6 * s_, 135), (0.3 + 12.4 * c, 12.2 * s_, 138.6), (0.3 + 11.4 * c, 11.2 * s_, 143)], [1.1, 1.0, 0.2], "bone", "head", count=6, sides=6, sub=0)
    m.add(ball(1.5, 3.1, 3.1, 12, 8), "metal", (11.6, 0, 136.4), bone="head", sub=1, colors="BRASSES", rust=0.05)

    # The staff: a grave digger's rod, and a hand of bones that will not let go of the light
    x, y, z = 13, -31, 65
    put(m, [(x - 60, y, z), (x - 40, y + 1.2, z + 0.8), (x - 18, y - 0.6, z - 0.6), (x, y, z), (x + 20, y + 1.0, z + 0.9), (x + 42, y, z)], [1.9, 2.1, 2.2, 2.1, 2.3, 3.0], "wood", "weapon", count=26, sides=9, sub=1)
    m.add(cone(2.6, 9, 9), "metal", (x - 62, y, z), (0, -90, 0), bone="weapon", sub=1)
    for at in (-9, 9, 40):
        rim(m, [(x + at, y + 2.7 * math.cos(a), z + 2.7 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 1.0, "weapon", closed=True, colors="BRASSES", rust=0.1)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        c, s_, big = math.cos(a), math.sin(a), 1.0 if i else 0.8
        put(m, [(x + 41, y + 2 * c, z + 2 * s_), (x + 48, y + 6.5 * c, z + 6.5 * s_), (x + 51, y + 8.6 * c, z + 8.6 * s_), (x + 59 * big + 1, y + 8.6 * c, z + 8.6 * s_), (x + 62 * big + 1, y + 8.0 * c, z + 8.0 * s_), (x + 70 * big, y + 3.0 * c, z + 3.0 * s_)], [1.5, 1.2, 1.9, 1.1, 1.6, 0.3], "bone", "weapon", count=14, sides=7, sub=1, tint=(1.05, 1.02, 0.98))
    m.add(gem(5.6, 20, 6), "eye", (x + 47, y, z), (0, 90, 0), bone="weapon", sub=0, color=LILAC, glow=0.85)
    put(m, [(x + 38, y, z + 2), (x + 30, y + 3, z + 5), (x + 20, y + 3, z + 4), (x + 12, y + 4, z + 6)], [1.3, 2.2, 1.9, 0.2], "robe", "weapon", count=9, sides=6, flat=0.3, colors="VIOLETS", sub=1)

    m.blood((16, 12, 20), 15, 0.8)
    m.blood((-24, -8, 14), 16, 0.7)
    m.blood((14, 31, 56), 8, 0.7)
    m.mud = 9


# The warrior

def warrior(m):
    """Somebody broke his armour and did not live to tell of it. What is left he wears over scars and a wolf."""
    skeleton(m, hip=(0, 11, 65), knee=(4, 13, 37), ankle=(-1, 13.5, 8), shoulder=(0, 25, 109), elbow=(-4, 36, 84), hand=(14, 38, 63), neck=114)
    for name, at, parent in (("pelt1", (-15, 0, 104), "body"), ("pelt2", (-21, 0, 78), "pelt1"), ("braid1", (-9, 0, 132), "head"), ("braid2", (-16, 0, 120), "braid1"), ("sash1", (16, 2, 66), "hips"), ("sash2", (18, 2, 46), "sash1")):
        m.bone(name, at, parent)
    m.chain(["pelt1", "pelt2"], (-25, 0, 50), 0.25, 0.7, behind=5)
    m.chain(["braid1", "braid2"], (-22, 0, 100), 0.3, 0.7)
    m.chain(["sash1", "sash2"], (20, 2, 24), 0.35, 0.9)

    # Legs: hide trousers, boots with fur at the top, one greave
    for side, s in sides():
        f = mirrored(side)
        put(m, [f(0, 10, 69), f(1.5, 12, 58), f(3, 12.6, 47), f(4.6, 13, 38), f(2, 13.2, 28)], [10.5, 10.2, 8.4, 7.2, 6.6], "leather", knee(m, s), count=14, sides=12, sub=1, tint=(0.86, 0.8, 0.8))
        boot(m, side, size=1.14, top=29)
        for i in range(13):
            a = math.tau * i / 13
            c, v = math.cos(a), math.sin(a)
            put(m, [f(3.4 + 6 * c, 13 + 5.8 * v, 32.5), f(3.2 + 9 * c, 13 + 8.8 * v, 30), f(2.6 + 9.6 * c, 13 + 9.4 * v, 23 + 2 * math.sin(i * 2.2))], [3.0, 3.2, 0.4], "fur", f"shin_{s}", count=6, sides=6, fuse=f"cuff_{s}", colors="PELTS", sub=1)
    f = mirrored(1)
    shin = [(3.4, 13, 33, 8.6, 8.2), (0.8, 13.3, 20, 7.4, 7.2), (-0.6, 13.5, 9, 6.6, 6.4)]
    shell(m, [(3.0, 13, 9, 7.0, 6.8), (3.6, 13, 20, 7.8, 7.4), (5.0, 13, 31, 8.6, 8.0)], 10, 31, -95, 95, "shin_l", ridge=1.2, rows=7, columns=14)
    m.add(ball(6.6, 6.8, 6.8, 14, 10), "metal", (6.2, 13, 38.5), bone="shin_l", sub=1)
    m.add(cone(2.8, 8, 9), "metal", (11, 13, 38.5), (0, 90, 0), bone="shin_l", sub=1)

    # Body: muscle under scars
    spine = along(["hips", "body"], [62, 78])
    trunk = [(0, 0, 58, 11.5, 15), (0, 0, 66, 12.6, 16.5), (0.6, 0, 75, 12.6, 16), (0.8, 0, 84, 13, 17.4), (1, 0, 94, 14.6, 21), (0.5, 0, 103, 14.4, 23), (-1, 0, 110, 11, 20), (-1, 0, 115, 8, 10), (0, 0, 118, 0, 0)]
    skin = dict(colors="SKINS", fuse="skin", bloodied=(82, 68))
    m.add(loft(trunk, 20), "hide", bone=spine, sub=2, **{**skin, "bloodied": (30, 20)})
    plain = {**skin, "bloodied": (30, 20)}
    both(m, [(10, 2.5, 103), (13.5, 9, 99.5), (9, 19, 103)], [4.4, 6.6, 5.0], "hide", lambda s: "body", count=9, sides=10, **plain)
    for i, z in enumerate((90, 83, 76)):
        both(m, [(13.4, 3.6, z + 2), (13.6, 3.8, z - 2.4)], [3.3, 3.3], "hide", lambda s: spine, count=4, sides=8, **plain)
    both(m, [(-10, 4, 112), (-12.6, 11, 104), (-10.5, 15, 92), (-9, 8, 78)], [4, 6.4, 5.4, 3.6], "hide", lambda s: spine, count=10, sides=9, **plain)
    both(m, [(-1, 4, 119), (-2, 12, 115), (-1, 22, 112)], [5.0, 5.6, 5.0], "hide", lambda s: "body", count=8, sides=9, **plain)
    put(m, [(-1, 0, 112), (1, 0, 119), (3, 0, 126)], [8.4, 7.4, 7.2], "hide", along(["body", "head"], [113, 121]), **plain)
    for side, s in sides():
        f = mirrored(side)
        put(m, [f(-1, 17, 109), f(0, 25, 110), f(-2, 30, 100), f(-3.6, 34.5, 90), f(-4, 36, 84), f(-1, 36.6, 78), f(6, 37.2, 71), f(13, 37.9, 64)], [8, 9.6, 8.0, 7.0, 6.2, 7.0, 6.0, 4.2], "hide", elbow(m, s), count=26, sides=12, sub=1, **skin)
        put(m, [f(4, 29, 103), f(3.4, 32.5, 95), f(-0.6, 35, 87)], [3.4, 5.0, 2.4], "hide", f"arm_{s}", count=7, sides=8, **plain)
        put(m, [f(-5.6, 29, 103), f(-7.4, 33, 95), f(-6.6, 35.6, 88)], [3.4, 4.6, 2.2], "hide", f"arm_{s}", count=7, sides=8, **plain)
        fist(m, side, "hide", 1.22, colors="SKINS", bloodied=(90, 78))
        a, b = f(-4, 36, 84), f(14, 38, 63)
        wraps(m, tuple(np.array(a) * 0.45 + np.array(b) * 0.55), tuple(np.array(a) * 0.12 + np.array(b) * 0.88), 6.6, 5.2, 3.0, f"fore_{s}", 1.2, colors="EMBERS")
    m.gash([(13, 15, 104), (17, 6, 96), (15, -5, 86)], 1.5, 1.2, stitches=3.4, only="skin")
    m.gash([(3, 39, 103), (4, 40, 97), (1, 42, 91)], 1.1, 1.0, only="skin")
    m.gash([(4, -39, 101), (4.6, -40, 96), (2, -42, 90)], 1.1, 1.0, only="skin")

    # Half a breastplate, torn open from the shoulder to the hip
    plate = [(0.8, 0, 70, 14.2, 18), (1.2, 0, 80, 14.8, 18.6), (2.4, 0, 92, 17.6, 22.2), (2.0, 0, 101, 17.8, 24.2), (0, 0, 109, 14, 21)]
    shell(m, plate, 71, 108, -152, 40, "body", ridge=1.0, rows=15, columns=34, colors="STEELS", rust=0.55, share=1.1,
          gone=lambda a, z: a > 8 + (z - 90) * -1.25 + 7 * math.sin(z * 0.9) or ((a + 62) / 15) ** 2 + ((z - 84) / 5) ** 2 < 1)
    for a, z in ((8, 84), (-4, 98), (26, 75)):
        x, y, zz = on_body(plate, a, z, 0.6)
        put(m, [(x, y, zz), (x * 1.12, y + 3, zz + 1.5), (x * 1.2, y + 4.5, zz + 4)], [3.0, 2.0, 0.1], "metal", "body", count=5, sides=5, flat=0.3, colors="STEELS")
    rivets(m, [on_body(plate, a, 73.5, 1.2) for a in range(-145, 20, 20)], 0.95, "body", colors="BRASSES")
    put(m, [on_body(plate, a, z, 1.4) for a, z in ((40, 74), (52, 88), (62, 102), (80, 112))], [1.6] * 3, "leather", spine, count=14, sides=6, flat=0.5, colors="STRAPS", sub=0)
    put(m, [on_body(trunk, a, z, 2.2) for a, z in ((-170, 108), (170, 98), (140, 86), (110, 74))], [1.8] * 3, "leather", spine, count=14, sides=6, colors="STRAPS", sub=0)

    # Belt, strips of hide and the red cloth that everybody remembers him by
    belt = [on_body(trunk, a, 69 - 1.5 * math.cos(math.radians(a)), 2.4) for a in range(0, 360, 20)]
    for drop in (0, 3.4):
        rim(m, [(x, y, z - drop) for x, y, z in belt], 2.1, "hips", "leather", closed=True, colors="STRAPS")
    m.add(ball(2.6, 6.6, 6.2, 14, 9), "metal", (16.2, 0, 67), bone="hips", sub=1, colors="STEELS", rust=0.3)
    m.add(ball(1.6, 3.0, 2.8, 10, 7), "metal", (18.6, 0, 67), bone="hips", sub=1, colors="BRASSES", rust=0.1)
    for i in range(13):
        a = 34 + i * 24.5
        if abs(a - 180) > 20:
            out = lambda z, r: (r * math.cos(math.radians(a)), (r + 3) * math.sin(math.radians(a)), z)
            put(m, [out(66, 14.8), out(56, 17.6), out(43 + 4 * math.sin(i * 3), 19.4)], [3.2, 4.0, 3.4], "leather", around_legs(64, 44, 0.8), count=7, sides=7, flat=0.34, sub=1, tint=(1.1, 1.0, 0.95))
    cloths = along(["hips", "sash1", "sash2"], [68, 58, 36])
    grid = [[(16.6 + 0.10 * (66 - z) + 0.9 * math.sin(j * 1.9 + z * 0.05), (j / 8 - 0.5) * w + 1, z + (7 * ((j * 5) % 3) / 2 if z < 25 else 0)) for j in range(9)] for z, w in ((68, 12), (58, 14), (46, 15.5), (34, 16), (20, 15))]
    m.add(sheet(grid, 1.3), "robe", bone=cloths, sub=2, colors="EMBERS", share=1.2, fade=(50, 18))
    m.add(skirt([(0, 14.6, 17.4, 68), (-1, 17.5, 19.5, 54), (-3, 20, 21, 38), (-4, 21, 22, 26)], 5, 12, 14, 0.06, math.radians(146), math.radians(214), 1.3), "robe", bone=around_legs(66, 36, 0.7), sub=2, colors="EMBERS", fade=(56, 20))

    # The wolf: over both shoulders and down the back
    top = yoke(16, 34, 0.5)
    chance = random.Random(4)
    m.add(skirt([(-2, 9, 11, 119), (-2, 15, 20, 117), (-3, 17.5, 28, 111), (-3.5, 18.5, 31, 104)], 6, 0, 30, 0.0, math.radians(38), math.radians(322), 5.0), "fur", bone=top, fuse="fur", colors="PELTS", sub=1)
    for row, (rx, ry, z, out, long, width) in enumerate(((11, 14, 119, 7, 8, 3.6), (15, 22, 117.5, 8, 10, 4.0), (18, 29, 112, 7, 13, 4.2), (19, 31, 106, 5, 15, 4.2))):
        number = 13 + row * 4
        for i in range(number):
            a = math.radians(44 + (i + 0.5 * (row % 2)) * 272 / (number - 1) + chance.uniform(-4, 4))
            if a > math.radians(320):
                continue
            c, v = math.cos(a), math.sin(a)
            k = chance.uniform(0.75, 1.2)
            put(m, [(-2.5 + rx * c * 0.86, ry * v * 0.86, z + 1), (-2.5 + (rx + out * 0.55) * c, (ry + out * 0.55) * v, z + 1.6), (-2.5 + (rx + out) * c, (ry + out) * v, z - long * 0.5 * k), (-2.5 + (rx + out * 0.9) * c, (ry + out * 0.9) * v, z - long * k)],
                [width * 0.9, width, width * 0.75, 0.3], "fur", top, count=8, sides=7, fuse="fur", colors="PELTS", sub=1)
    hang = along(["body", "pelt1", "pelt2"], [112, 96, 66])
    m.add(cape([(-15, 111, 18), (-20, 100, 20), (-23, 86, 19), (-25.5, 72, 16), (-27.5, 58, 11)], 9, 8, columns=18, folds=0.8, wrap=0.2, thick=3.0), "fur", bone=hang, fuse="pelt", colors="PELTS", sub=1)
    for row in range(6):
        for i in range(7 - (row > 3)):
            z = 107 - row * 8.5
            y = (i - 3 + 0.5 * (row % 2)) * (5.6 - 0.5 * row) + chance.uniform(-1, 1)
            x = -20.5 - 0.17 * (107 - z) + 0.010 * y * y
            put(m, [(x + 1, y, z + 2), (x - 3.4, y * 1.03, z - 2), (x - 3.0, y * 1.08, z - 8), (x - 1, y * 1.12, z - 13 - chance.uniform(0, 3))], [3.0, 3.6, 2.7, 0.3], "fur", hang, count=8, sides=7, fuse="pelt", colors="PELTS", sub=1)
    # Claws of the wolf, knotted in front of his throat
    for side in (1, -1):
        put(m, [(8, side * 15, 113), (13, side * 8, 108.5), (15.5, side * 2, 104)], [4.4, 3.4, 2.4], "fur", "body", count=8, sides=8, colors="PELTS", sub=1)
        for k in (-1, 0, 1):
            put(m, [(16.4, side * 2 + k * 1.5, 103.4), (18.2, side * 2 + k * 2, 101), (17.6, side * 2 + k * 2.2, 98)], [0.9, 0.8, 0.1], "horn", "body", count=5, sides=5, sub=0)

    # One shoulder still has its iron, with spikes that somebody else ran into
    lames(m, 1, 4, 13.6, (-0.5, 28, 112), (-0.3, 2.4, -5.0), 20, trim="RUSTS", colors="STEELS", rust=0.45)
    for x, y, z in ((-5, 31, 121), (2.5, 33, 121.5), (-1, 39, 114)):
        put(m, [(x, y, z - 2), (x - 0.5, y + 3.5, z + 4.5), (x - 1.2, y + 5.5, z + 10)], [2.6, 1.7, 0.1], "metal", "arm_l", count=6, sides=8, colors="STEELS", rust=0.3)

    # Head: shaved at the sides, a red braid, a beard with rings
    place = frame_at((3.5, 0, 131), (1, 0, -0.08), (0.08, 0, 1), 0.98)
    living_head(m, place, jaw=1.12, eyes=(1.0, 0.72, 0.4), glow=0.3, pattern=lambda q: (np.abs(q[:, 2] - 131.5) < 1.6) & (q[:, 0] > 5), second="EMBERS")
    chance = random.Random(8)
    crest = [(9.5, 138.5), (5, 141.3), (0, 142), (-4.5, 140.2), (-7.5, 136)]
    for i, (x, z) in enumerate(crest):
        for y in (-2.6, 0, 2.6):
            put(m, [(x + 1, y, z - 2), (x - 2, y * 1.1, z + 2.4), (x - 8, y * 0.9, z + 0.4 - i * 1.4), (x - 12, y * 0.5, z - 5 - i * 1.5)], [1.8, 2.4, 2.0, 0.7], "fur", "head", count=9, sides=7, colors="EMBERS", sub=1, tint=(0.74, 0.62, 0.62))
    tail = [(-8, 0, 135), (-12.5, 0, 129), (-16, 0, 120), (-19.5, 0, 110), (-22, 0, 101)]
    for k in range(3):
        line = []
        for i in range(19):
            t = i / 18
            base = np.array([np.interp(t * 4, range(5), [p[a] for p in tail]) for a in range(3)])
            line.append(tuple(base + np.array([0.8 * math.cos(t * 16 + k * 2.1), 2.0 * math.sin(t * 16 + k * 2.1), 0]) * (1 - 0.4 * t)))
        put(m, line, [2.3, 2.3, 1.3], "fur", along(["head", "braid1", "braid2"], [134, 127, 112]), count=24, sides=7, colors="EMBERS", sub=0, tint=(0.74, 0.62, 0.62))
    rim(m, ring_on((-19, 0, 111), (-20, 0, 108), 0.5, 3.2, 10), 1.1, "braid2", closed=True, colors="BRASSES", rust=0.05)
    for i in range(11):
        a = math.radians(-78 + i * 15.6)
        x, y = 4.5 + 7.2 * math.cos(a), 7.0 * math.sin(a)
        long = 17 * (0.55 + 0.45 * math.cos(a)) * chance.uniform(0.85, 1.1)
        put(m, [(x - 1, y * 0.95, 124.5), (x + 1.6, y * 1.06, 120.5), (x + 2.0, y * 0.8, 122 - long * 0.7), (x + 1.4, y * 0.4, 122 - long)], [1.5, 2.5, 2.0, 0.3], "fur", "head", count=9, sides=7, colors="EMBERS", sub=1, tint=(0.66, 0.54, 0.56))
    put(m, [(12.6, -5.2, 125.6), (14.2, 0, 126.3), (12.6, 5.2, 125.6)], [1.0, 1.5, 1.0], "fur", "head", count=7, sides=7, colors="EMBERS", sub=1)

    m.blood((18, -4, 84), 13, 0.9)
    m.blood((12, 2, 110), 10, 0.7)
    m.blood((20, 4, 38), 18, 0.8)
    m.blood((-4, -34, 104), 12, 0.7)
    m.mud = 14


# The guardian

def guardian(m):
    """The last door of a house that has no walls any more. Nobody has seen him without the helm, he least of all."""
    skeleton(m, bar_left=(0.0, 0.0, 1.0), hip=(0, 10.5, 66), knee=(4, 12, 37), ankle=(-1, 12.5, 8), shoulder=(0, 24, 111), elbow=(-3, 33, 86), hand=(15, 35, 65), neck=116)
    for name, at, parent in (("front1", (18, 0, 66), "hips"), ("front2", (21, 0, 46), "front1"), ("back1", (-16, 0, 66), "hips"), ("back2", (-21, 0, 46), "back1"), ("keys", (4, -19.5, 66), "hips")):
        m.bone(name, at, parent)
    m.chain(["front1", "front2"], (22, 0, 22), 0.35, 0.9)
    m.chain(["back1", "back2"], (-25, 0, 20), 0.25, 0.9, behind=4)
    m.chain(["keys"], (4, -21, 46), 0.3, 0.6)
    steel = dict(colors="STEELS", rust=0.35)
    brass = dict(colors="BRASSES", rust=0.12)

    for side, s in sides():
        f = mirrored(side)
        m.add(loft([(0.5, side * 10.6, 68, 9.4, 8.8), (1.5, side * 11.2, 57, 9.4, 8.8), (3, side * 11.6, 46, 8, 7.8), (3.6, side * 12, 41, 7, 7)], 14), "metal", bone=f"leg_{s}", sub=1, **steel)
        rim(m, [f(*p) for p in ring_at(3.0, 11.7, 45.5, 8.3, 8.0, steps=12)][:-1], 1.0, f"leg_{s}", closed=True, **brass)
        m.add(ball(7.8, 7.4, 7.4, 14, 10), "metal", f(5.4, 12, 38), bone=f"shin_{s}", sub=1, **steel)
        m.add(ball(3.2, 2.6, 6.2, 10, 7), "metal", f(4.0, 19, 38.5), bone=f"shin_{s}", sub=1, **brass)
        put(m, [f(12.4, 12, 43), f(14, 12, 38.4), f(12, 12, 33)], [0.6, 1.5, 0.6], "metal", f"shin_{s}", count=6, sides=6, **brass)
        m.add(loft([(3.4, side * 12, 34, 7.4, 7.2), (1, side * 12.2, 27, 8.2, 7.8), (-0.6, side * 12.4, 17, 6.6, 6.4), (-1, side * 12.5, 8, 6.4, 6.2)], 14), "metal", bone=f"shin_{s}", sub=1, **steel)
        put(m, [f(10.8, 12, 32), f(9.8, 12.2, 26), f(6.8, 12.4, 16), f(6.0, 12.5, 9)], [0.5, 1.2, 1.0, 0.5], "metal", f"shin_{s}", count=8, sides=6, sub=0, **steel)
        rim(m, [f(*p) for p in ring_at(-0.9, 12.5, 9.5, 6.9, 6.7, steps=12)][:-1], 0.95, f"shin_{s}", closed=True, **brass)
        for x, z, r in ((-3, 5.4, 5.8), (2.8, 5.2, 5.6), (8.4, 4.5, 5.0), (13.6, 3.7, 4.0)):
            m.add(limb([f(x - 3, 12.5 + 0.1 * x, z), f(x + 3.6, 12.7 + 0.1 * x, z - 0.6)], [r, r * 0.9], 12, 0.95), "metal", bone=f"foot_{s}", sub=1, **steel)

    spine = along(["hips", "body"], [64, 80])
    trunk = [(0, 0, 58, 11.5, 14.5), (0, 0, 66, 12.5, 15.5), (0, 0, 76, 12, 15), (0, 0, 90, 13, 18), (0, 0, 102, 13, 20), (-1, 0, 111, 11, 18), (-1, 0, 117, 8, 9), (-1, 0, 119, 0, 0)]
    m.add(loft(trunk, 20), "mail", bone=spine, sub=1, share=0.6)
    m.add(skirt([(0, 14, 17, 70), (0, 15.5, 18.6, 62), (0.5, 16.8, 20, 52), (0.8, 17.4, 20.6, 46)], 3, 5, 34, 0.03, thick=1.1), "mail", bone=around_legs(66, 46, 0.7), sub=2, share=0.7)
    plate = [(0.6, 0, 74, 13.4, 16.6), (1.0, 0, 82, 14.6, 18), (1.8, 0, 94, 17.2, 21.4), (1.4, 0, 103, 16.8, 22.4), (0, 0, 111, 13, 19), (-0.6, 0, 115.5, 9.6, 11.5)]
    shell(m, plate, 74, 115, 0, 360, "body", ridge=2.0, rows=15, columns=45, share=1.0, **steel)
    rim(m, [on_body(plate, a, 74.6, 0.8) for a in range(0, 360, 20)], 1.3, "body", closed=True, **brass)
    for side in (1, -1):
        # Hips: three hoops, and a plate that hangs over the thigh
        m.add(skirt([(0.5, 14.6, 18.2, 73), (0.5, 16.4, 20.6, 66)], 1, 0, 16, 0.0, math.radians(side * 90 - 58), math.radians(side * 90 + 58), 1.2), "metal", bone=spine, sub=1, **steel)
        m.add(skirt([(0.5, 16.2, 20.4, 67), (0.8, 18.0, 23, 59)], 2, 0, 16, 0.0, math.radians(side * 90 - 54), math.radians(side * 90 + 54), 1.2), "metal", bone=around_legs(70, 50, 0.5), sub=1, **steel)
        edge = [(0.8 + 18.2 * math.cos(a), 23.3 * math.sin(a), 59) for a in (math.radians(side * 90 - 54 + k * 12) for k in range(10))]
        rim(m, edge, 1.0, around_legs(70, 50, 0.5), **brass)

    # The tabard, with the black keyhole of the house, in front and behind
    def keyhole(z):
        def inside(q):
            y, h = np.abs(q[:, 1]), q[:, 2] - z
            return (np.hypot(y, h) < 4.6) | ((h < 0) & (h > -14) & (y < 1.7 - h * 0.20))
        return inside
    for middle, mark, seed in ((0, 99, 3), (180, 101, 8)):
        shell(m, plate, 75, 113, middle - 41, middle + 41, "body", "robe", thick=1.2, out=2.2, ridge=1.6 if middle == 0 else 0, rows=12, columns=14, colors="OCHRES", pattern=keyhole(mark), second="SOOTS", sub=2, lift=(92, 112, 0.10),
              gone=lambda a, z, seed=seed: abs(a - middle) > 36 and math.sin(z * 0.8 + seed) > 0.55)
    for name, sign, seed in (("front", 1, 5), ("back", -1, 6)):
        rows = []
        for i, (z, w, out) in enumerate(((73, 22, 17.0), (62, 24, 19.2), (50, 25, 21.0), (38, 25, 22.4), (25, 24, 23.4))):
            chance = random.Random(seed)
            rows.append([(sign * (out - 0.016 * ((j / 10 - 0.5) * w) ** 2 + 0.9 * (i / 4) * math.sin(j * 2.1 + seed)), (j / 10 - 0.5) * w, z + (chance.uniform(0, 13) * (j % 2) if i == 4 else 0)) for j in range(11)])
        m.add(sheet(rows, 1.3), "robe", bone=along(["hips", f"{name}1", f"{name}2"], [70, 58, 36]), sub=2, colors="OCHRES", fade=(58, 22), share=1.3, pattern=lambda q: np.abs(np.abs(q[:, 1]) - 8.6) < 1.1, second="SOOTS")
    belt = [on_body(plate, a, 74 - 1.5 * math.cos(math.radians(a)), 3.6) for a in range(0, 360, 20)]
    rim(m, belt, 2.1, "hips", "leather", closed=True, colors="STRAPS")
    m.add(box(3, 8, 8, 0.3), "metal", (18.6, 0, 72.6), bone="hips", sub=0, bevel=0.6, **brass)
    # Keys to doors that burned
    rim(m, [(4 + 4.4 * math.cos(a), -21, 63 + 4.4 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 0.8, "keys", closed=True, **brass)
    for i, (x, lean) in enumerate(((1, -3), (4, 0), (7, 3))):
        put(m, [(x, -21.4 - i * 0.3, 59), (x + lean, -22 - i * 0.3, 46 + abs(lean))], [1.0, 0.9], "metal", "keys", count=4, sides=6, sub=0, colors="BRASSES" if i == 1 else "STEELS")
        m.add(box(4.6, 1.3, 3.0, 0.2), "metal", (x + lean + 2, -22 - i * 0.3, 48 + abs(lean)), bone="keys", sub=0, bevel=0.3, colors="BRASSES" if i == 1 else "STEELS")

    for side, s in sides():
        f = mirrored(side)
        put(m, [f(0, 22, 111), f(-1.5, 28, 99), f(-3, 33, 86), f(5, 34, 76), f(13, 34.8, 67)], [7, 6.4, 5.6, 5.4, 4.2], "mail", elbow(m, s), count=16, sides=12, share=0.6)
        m.add(limb([f(-1.6, 29, 99), f(-2.8, 32, 90)], [7.4, 6.8], 14), "metal", bone=f"arm_{s}", sub=1, **steel)
        m.add(ball(7.4, 6.8, 7.0, 14, 9), "metal", f(-3.6, 33.4, 86), bone=f"fore_{s}", sub=1, **steel)
        m.add(ball(5.4, 2.0, 6.2, 12, 8), "metal", f(-4.6, 39.4, 86), bone=f"fore_{s}", sub=1, **brass)
        put(m, [f(0, 33.6, 81.5), f(6, 34.1, 75), f(11, 34.6, 69.5)], [6.4, 6.6, 6.0], "metal", f"fore_{s}", count=8, sides=14, **steel)
        # Gauntlets with a wide cuff
        a, b = f(-3, 33, 86), f(15, 35, 65)
        rim(m, ring_on(a, b, 0.74, 6.6, 14), 1.0, f"fore_{s}", closed=True, **brass)
        fist(m, side, "metal", 1.22, **steel)
        big = 14.8 if side > 0 else 13.6
        lames(m, side, 4, big, (-0.6, 26.5, 113), (-0.3, 2.3, -5.2), 16, **steel)
        rivets(m, [f(-0.6 + big * 0.9 * math.cos(a), 27 + big * 0.78 * math.sin(a), 117.2 - 5.0 * math.sin(a)) for a in (math.radians(d) for d in range(-20, 201, 44))], 1.1, f"arm_{s}", **brass)
    for side, big in ((1, 14.8), (-1, 13.6)):
        # Flutes, so that the shoulders look forged and not blown
        for k in range(5):
            a = math.radians(-62 + k * 31)
            line = [(-0.6 + big * 1.01 * math.sin(a) * math.sin(b), side * (26.5 + big * math.cos(b) * 0.28 + big * 0.92 * math.sin(b) * math.cos(a)), 113 + big * 0.80 * math.cos(b) - big * 0.24 * math.sin(b) * math.cos(a)) for b in (0.35, 0.7, 1.05, 1.35)]
            put(m, line, [0.5, 1.1, 1.2, 0.8], "metal", "arm_l" if side > 0 else "arm_r", count=7, sides=6, sub=0, **(brass if k == 2 else steel))
    # A wall on the left shoulder, against blows at the neck
    wall = [[(-0.5 + 12.5 * math.cos(a), 17.5 + 3.5 * math.sin(a) + lean, z) for a in (math.radians(d) for d in range(0, 181, 20))] for z, lean in ((118, 0), (124, -1.0), (130, -1.4))]
    m.add(sheet(wall, 1.5), "metal", bone="arm_l", sub=1, **steel)
    rim(m, wall[-1], 1.0, "arm_l", **brass)

    # The helm: a bell of iron, a cross to look through and a broken sun behind it
    m.add(loft([(-1, 0, 110, 12, 14), (0, 0, 115, 11, 12), (1, 0, 121, 9.5, 9.5), (1, 0, 123, 0, 0)], 18), "mail", bone=along(["body", "head"], [111, 119]), sub=1, share=0.6)
    helm = [(2.0, 0, 117.5, 11.0, 9.6), (1.6, 0, 123, 11.4, 10.2), (1.0, 0, 131, 11.2, 10.2), (0.6, 0, 137, 10.4, 9.6), (0, 0, 142, 8.4, 7.8), (-0.4, 0, 145, 4.6, 4.4), (-0.4, 0, 146, 0, 0)]
    m.add(loft(helm, 24), "metal", bone="head", sub=2, share=1.3, **steel)
    rim(m, [on_body(helm, a, 118.4 - (2.4 if abs(a) < 30 else 0), 0.6) for a in range(-180, 180, 18)], 1.15, "head", closed=True, **brass)
    put(m, [on_body(helm, 0, z, 0.9) for z in (117.5, 123, 128)], [1.5] * 3, "metal", "head", count=8, sides=7, sub=0, **brass)
    put(m, [on_body(helm, 0, z, 0.7) for z in (132.5, 137, 141, 144)], [1.4, 1.5, 1.5, 1.2], "metal", "head", count=9, sides=7, sub=0, **brass)
    for side in (1, -1):
        for dz in (2.4, -2.4):
            put(m, [on_body(helm, side * a, 130.2 + dz, 0.5) for a in (4, 24, 44, 62)], [1.0, 1.25, 1.25, 0.8], "metal", "head", count=8, sides=6, sub=0, **brass)
        put(m, [on_body(helm, side * a, 130.2, 0.35) for a in (6, 22, 38, 50)], [1.0, 1.35, 1.35, 0.6], "eye", "head", count=8, sides=7, sub=0, color=AMBER, glow=0.85)
        for k in range(6):
            x, y, z = on_body(helm, side * (20 + 13 * (k % 3)), 124.5 - 3.0 * (k // 3), 0.1)
            m.add(ball(0.75, 0.75, 0.75, 7, 5), "gore", (x, y, z), bone="head", sub=0, tint=(0.12, 0.1, 0.14), share=0.5)
    for i in range(9):
        a = math.radians(-76 + i * 19)
        long = 0.35 if i == 2 else 0.6 if i == 3 else 1.0
        c, v = math.cos(a), math.sin(a)
        base, tip = 9.8, 9.8 + 11 * long
        put(m, [(-1.5, base * v, 132.5 + base * 1.15 * c), (-2.2, (base + tip) / 2 * v, 132.5 + (base + tip) / 2 * 1.1 * c), (-3.2, tip * v, 132.5 + tip * 1.08 * c)], [2.1, 1.5, 0.9 if long < 1 else 0.1], "metal", "head", count=6, sides=7, sub=0, flat=0.6, **brass)
    rim(m, [(-1.5, 10.6 * math.sin(a), 132.5 + 12.2 * math.cos(a)) for a in (math.radians(d) for d in range(-90, 91, 15))], 1.3, "head", **brass)

    m.blood((20, 6, 84), 14, 0.8)
    m.blood((22, -4, 34), 18, 0.85)
    m.blood((13, -36, 66), 13, 0.9)
    m.blood((-22, 6, 36), 14, 0.6)
    m.mud = 12


# The assassin

def assassin(m):
    """Paid by the head, keeps the smaller parts. The mask is from the first one."""
    skeleton(m, hip=(0, 8.5, 67), knee=(4, 9.5, 38), ankle=(-1, 10, 8), shoulder=(0, 17, 109), elbow=(-4, 26, 85), hand=(13, 28, 66), neck=114)
    for name, at, parent in (("scarf1", (-9, 3, 116), "body"), ("scarf2", (-20, 5, 106), "scarf1"), ("scarf3", (-30, 7, 92), "scarf2"), ("tail1", (-11, 0, 70), "hips"), ("tail2", (-16, 0, 48), "tail1"), ("hood1", (-10, 0, 134), "head")):
        m.bone(name, at, parent)
    m.chain(["scarf1", "scarf2", "scarf3"], (-38, 9, 74), 0.10, 1.1, behind=6)
    m.chain(["tail1", "tail2"], (-20, 0, 28), 0.25, 0.9, behind=5)
    m.chain(["hood1"], (-22, 0, 126), 0.5, 0.5)
    dark = dict(colors="LEATHERS", tint=(0.62, 0.68, 0.74), detail=0.45)

    for side, s in sides():
        f = mirrored(side)
        put(m, [f(0, 7.6, 70), f(1.5, 9.2, 60), f(3, 9.4, 48), f(4.6, 9.5, 38.5), f(2, 9.7, 29), f(-1, 10, 12)], [8.4, 8.0, 6.2, 5.2, 5.2, 3.9], "leather", knee(m, s), count=18, sides=12, sub=1, **dark)
        boot(m, side, size=0.88, top=26, tint=(0.7, 0.74, 0.78))
        wraps(m, f(3.6, 9.6, 34), f(0, 10, 13), 5.7, 4.9, 4.5, f"shin_{s}", 1.0, colors="BANDAGES", tint=(0.62, 0.68, 0.66))
        m.add(ball(4.6, 5.0, 6.2, 12, 8), "leather", f(6.0, 9.5, 39), bone=f"shin_{s}", sub=1, colors="STRAPS")
        for z in (58, 52):
            rim(m, [f(2 + 8.6 * math.cos(a), 9.3 + 8.0 * math.sin(a), z + 0.8 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 1.0, f"leg_{s}", "leather", closed=True, colors="STRAPS")
    # A knife on the thigh
    put(m, [(3, -18, 61), (4, -18.6, 50), (4.4, -18.4, 44)], [1.9, 1.7, 0.6], "leather", "leg_r", count=6, sides=7, colors="STRAPS", sub=0)
    put(m, [(2.8, -18, 61), (2, -18.2, 69)], [1.2, 1.3], "wood", "leg_r", count=4, sides=7, sub=0)

    # Jerkin in overlapping layers over a shirt
    spine = along(["hips", "body"], [63, 79])
    trunk = [(0, 0, 59, 9.6, 12), (0, 0, 66, 10.6, 13.2), (0, 0, 76, 9.4, 11.2), (0.4, 0, 88, 10.8, 13.4), (0.4, 0, 99, 11.6, 15.6), (-1, 0, 108, 9.4, 14.8), (-1, 0, 113, 6.4, 7.5), (-0.5, 0, 117, 0, 0)]
    m.add(loft(trunk, 20), "leather", bone=spine, sub=2, share=0.8, **dark)
    for i, (low, high, out) in enumerate(((66, 76, 1.9), (73, 83, 1.7), (80, 91, 1.5), (88, 100, 1.3))):
        shell(m, trunk, low, high, 24, 336, spine, "leather", thick=1.1, out=out + 0.6, rows=4, columns=26, **{**dark, "tint": (0.74, 0.82, 0.88)}, share=0.7)
    m.add(skirt([(0, 11.5, 14, 70), (0, 13.5, 16, 60), (0.4, 14.6, 17, 51)], 2, 6, 24, 0.05, math.radians(30), math.radians(330), 1.2), "leather", bone=around_legs(67, 48, 0.8), sub=2, **dark)
    tails = along(["hips", "tail1", "tail2"], [72, 60, 38])
    for side in (1, -1):
        grid = [[(-12.2 - 0.16 * (70 - z) - 0.02 * (y - 6) ** 2 + 0.7 * math.sin(y), side * (y * k + 0.8), z + (6 * (i % 2) if z < 30 else 0)) for i, y in enumerate((0, 2.6, 5.2, 7.8, 10.4, 13))] for z, k in ((71, 0.9), (60, 1.0), (48, 1.08), (36, 1.0), (24, 0.7))]
        m.add(sheet(grid, 1.1), "robe", bone=tails, sub=2, colors="MOSSES", fade=(64, 20))
    belt = [on_body(trunk, a, 69 - 2.4 * math.sin(math.radians(a)), 3.4) for a in range(0, 360, 20)]
    rim(m, belt, 1.6, "hips", "leather", closed=True, colors="STRAPS")
    rim(m, [(x * 1.03, y * 1.03, z - 4.6 - 2.5 * math.cos(math.atan2(y, x) - 0.8)) for x, y, z in belt], 1.2, "hips", "leather", closed=True, colors="STRAPS")
    m.add(box(2.2, 5.6, 5.6, 0.3), "metal", (14.2, 0, 69), bone="hips", sub=0, bevel=0.5, colors="STEELS", rust=0.1)
    for a in (52, 128):
        x, y, z = on_body(trunk, a, 64, 5)
        m.add(box(5.5, 7, 7.5, 0.35), "leather", (x, y, z), (0, 0, a), bone="hips", sub=1, colors="STRAPS")
    # What is left of the others: a skull, fingers on a string, teeth
    little_skull(m, (11.2, -11.5, 61.5), (0.75, -0.65, -0.1), (0, 0, 1), 3.9, "hips", "trophy")
    for i in range(6):
        x, y, z = on_body(trunk, -62 - i * 14, 64 - 0.8 * math.sin(i), 5.2)
        put(m, [(x, y, z), (x * 1.02, y * 1.04, z - 3.4), (x * 1.05, y * 1.02, z - 7.4)], [1.1, 1.25, 0.8], "bone", "hips", count=6, sides=6, sub=0, tint=(1, 0.96, 0.9))

    # Two straps over the chest, and on the back what he throws
    for side in (1, -1):
        line = [on_body(trunk, side * a, z, 3.2) for a, z in ((-150, 78), (-100, 72), (-52, 76), (-18, 86), (12, 96), (42, 105))]
        put(m, [*line, (-1, side * 11.5, 114.5), *[on_body(trunk, side * a, z, 3.4) for a, z in ((140, 106), (168, 96), (196, 86), (210, 78))]], [2.0] * 3, "leather", spine, count=34, sides=6, flat=0.5, colors="STRAPS", sub=0, tint=(0.8, 0.76, 0.74))
    for i in range(5):
        t = i / 4
        x, y, z = on_body(trunk, 150 + 58 * t, 101 - 21 * t, 5.4)
        way = np.array([0.0, 0.62, 0.78])
        at = np.array([x - 0.6, y, z])
        put(m, [tuple(at - way * 9), tuple(at - way * 3), tuple(at + way * 1.5)], [0.2, 2.9, 2.1], "metal", spine, count=6, sides=6, flat=0.35, sub=0, colors="STEELS", rust=0.1, share=1.4)
        put(m, [tuple(at + way * 1.5), tuple(at + way * 7)], [1.05, 1.2], "leather", spine, count=4, sides=7, sub=0, colors="STRAPS")
        m.add(ball(1.5, 1.5, 1.5, 8, 6), "metal", tuple(at + way * 7.8), bone=spine, sub=0, colors="STEELS", rust=0.05)

    for side, s in sides():
        f = mirrored(side)
        put(m, [f(-1, 12, 109), f(0, 17, 109), f(-2, 21.5, 97), f(-4, 26, 85), f(2, 26.8, 78), f(11.5, 27.8, 67.5)], [5, 6.4, 5.2, 4.5, 4.7, 3.3], "robe", elbow(m, s), count=18, sides=12, colors="MOSSES", sub=1)
        a, b = f(-4, 26, 85), f(13, 28, 66)
        put(m, [tuple(np.array(a) * (1 - t) + np.array(b) * t) for t in (0.24, 0.5, 0.86)], [5.8, 5.7, 4.6], "leather", f"fore_{s}", count=7, sides=12, colors="LEATHERS", sub=1)
        for t in (0.3, 0.5, 0.7, 0.86):
            rim(m, ring_on(a, b, t, 6.0 - 1.4 * max(0, t - 0.5), 12), 0.85, f"fore_{s}", "leather", closed=True, colors="STRAPS")
        fist(m, side, "leather", 1.02, colors="LEATHERS", tint=(0.9, 0.9, 0.95))
        for i in range(3 if side < 0 else 2):
            # Scales of hardened leather on the shoulders
            r = 9.0 - i * 0.7
            verts, faces = ball(r, r * 0.95, r * 0.74, 16, 10)
            m.add(([(x, y, max(z, -1.2)) for x, y, z in verts], faces), "leather", f(-0.5, 18.5 + i * 2.2, 111 - i * 5), (-side * (20 + i * 8), 0, 0), bone=f"arm_{s}", sub=1, **{**dark, "tint": (0.85, 0.95, 1.0)})
            rim(m, [f(-0.5 + r * 1.02 * math.cos(a), 18.5 + i * 2.2 + r * 0.95 * math.sin(a) * 0.92 - 0.6, 110.2 - i * 5 - r * 0.38 * math.sin(a)) for a in (math.tau * k / 14 for k in range(14))], 0.7, f"arm_{s}", closed=True, colors="STEELS", rust=0.1)

    # Cowl, scarf with two long ends, hood with a beak of cloth behind
    top = yoke(10, 24, 0.5)
    m.add(skirt([(-1, 8.5, 9.5, 117), (-1, 12.5, 16, 113), (-1.5, 15, 21.5, 105), (-2, 15.5, 22.5, 98)], 13, 8, 28, 0.06, thick=1.3), "robe", bone=top, sub=2, colors="MOSSES", lift=(98, 114, 0.10))
    put(m, [(10.5, -4, 116), (11.5, 2, 115), (8, 8, 116.5), (-3, 10.6, 118.5), (-10, 2, 119), (-5, -10, 118.5), (5, -9.6, 117), (10.5, -4, 116)], [3.0, 3.5, 3.2, 3.1, 3.3, 3.1, 3.0, 3.0], "robe", "body", count=26, sides=10, colors="VERDIGRIS", sub=1)
    for k, (dy, long, turn) in enumerate(((0, 1.0, 0.0), (5.5, 0.78, 1.0))):
        line = [(-8, 2 + dy * 0.5, 118), (-14, 3.5 + dy, 113), (-22, 5.5 + dy, 104), (-30, 7 + dy * 1.2, 92), (-38, 9 + dy * 1.3, 75)]
        line = line if long == 1.0 else line[:4]
        grid = []
        for i, (x, y, z) in enumerate(line):
            w = (3.0, 4.6, 5.2, 5.0, 3.6)[i]
            grid.append([(x + 0.8 * math.sin(j * 2 + i), y + (j / 4 - 0.5) * 2 * w * 0.9, z + (j / 4 - 0.5) * w * 0.5 + (4 * (j % 2) if i == len(line) - 1 else 0)) for j in range(5)])
        m.add(sheet(grid, 1.2), "robe", bone=along(["body", "scarf1", "scarf2", "scarf3"], [-7, -14, -24, -33], 0), sub=2, colors="VERDIGRIS", share=1.5)
    # The hood is a shell, open in front
    n, rows = 20, []
    for i, (t, rx, ry, x, z) in enumerate(((0, 9.5, 9.2, 1.0, 117), (0.2, 10.6, 9.8, 1.2, 123), (0.45, 11.2, 9.9, 1.0, 129.5), (0.7, 10.6, 9.0, 0.2, 135), (0.88, 8.0, 6.4, -1.2, 139), (1.0, 3.6, 2.6, -2.4, 141))):
        gap = math.radians((50, 46, 43, 38, 20, 0)[i])
        rows.append([(x + rx * math.cos(a) * (1.0 if math.cos(a) > 0 else 1.06), ry * math.sin(a), z + (1.2 * math.cos(a) if i > 2 else 0)) for a in (gap + (math.tau - 2 * gap) * j / n for j in range(n + 1))])
    m.add(sheet(rows, 1.7), "robe", bone="head", sub=2, colors="MOSSES", lift=(118, 138, 0.16), share=1.3)
    m.add(ball(7, 5.2, 2.6, 12, 7), "robe", (-1.5, 0, 140), bone="head", sub=1, colors="MOSSES", lift=(118, 138, 0.16))
    edge = [rows[i][0] for i in range(5)] + [rows[5][0]] + [rows[i][-1] for i in (4, 3, 2, 1, 0)]
    put(m, edge, [1.3, 1.5, 1.6, 1.6, 1.5, 1.5, 1.5, 1.6, 1.6, 1.5, 1.3], "robe", "head", count=24, sides=7, colors="VERDIGRIS", sub=1)
    put(m, [(-4, 0, 136), (-11, 0, 135), (-17, 0, 131.5), (-22, 0, 126)], [7.0, 5.4, 3.0, 0.3], "robe", along(["head", "hood1"], [-7, -13], 0), count=12, sides=12, colors="MOSSES", lift=(118, 138, 0.12), sub=1)
    # The mask: bone, without a mouth
    m.add(ball(7.6, 6.9, 8.6, 14, 10), "cloth", (1.8, 0, 127), bone="head", sub=1, colors="SHROUDS", tint=(0.3, 0.3, 0.34), detail=0.2)
    mask = []
    for z, w, x in ((116.4, 1.5, 12.4), (120, 4.2, 12.6), (125, 6.3, 11.8), (129.4, 7.2, 11.0), (133.2, 6.6, 9.8), (136, 4.6, 8.4)):
        mask.append([(x - 0.075 * (u * w) ** 2 + (0.9 if abs(u) < 0.1 and z < 130 else 0), u * w, z) for u in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)])
    m.add(sheet(mask, 1.5), "bone", bone="head", sub=2, colors="IVORIES", detail=0.5, tint=(1.35, 1.35, 1.28), share=1.6)
    for side in (1, -1):
        put(m, [(12.6, side * 1.5, 126.4), (11.9, side * 3.6, 127.3), (9.8, side * 5.7, 129.0)], [0.9, 1.5, 0.6], "eye", "head", count=7, sides=7, sub=1, color=VENOM, glow=0.9)

    m.blood((16, -4, 92), 11, 0.8)
    m.blood((11, 28, 64), 12, 0.85)
    m.blood((11, -28, 64), 12, 0.9)
    m.blood((14, 6, 44), 14, 0.7)
    m.mud = 9
