"""The four the player can be: Mage, Warrior, Guardian and Assassin. Made with sculpted.py, like the Oathbroken of oathbound.py.

They share one skeleton plan. `weapon` and `palm_l` are where the game hangs weapons, which point along +X at rest. The game hides
whatever belongs to `weapon`, so hands belong to `fist_l` and `fist_r`: these close around the weapon and turn to face the forearm.
"""

import math
import random

import numpy as np

from acting import frame, unit
from anatomy import DRESS, HEADGEAR, arm_bones, band, braid, cowl, crumple, drape, face, grip, leg_bones, lock, panel, pleats, reach, sheet, skirt_bones, tube, worn
from brood import both, frame_at, moved, on_body, put
from courtiers import human_bones
from figures import along, around_legs, cape, loft, share, skirt, smooth_step
from oathbound import rim, rivets
from rpg_mesh import ball, box, cone, cylinder, gem
from sculpted import path_points

LILAC, AMBER, VENOM = (0.43, 0.17, 1.0), (1.0, 0.55, 0.13), (0.30, 1.0, 0.50)
FLAME = (1.0, 0.62, 0.20)


# Shared

def looked_at(m):
    """One of the four that fill the height of the screen when the bag opens: smaller clusters of paint, more colours, and blood that runs. Elbows stay at the ribs."""
    m.near, m.cluster, m.palette, m.means, m.elbows = True, 0.5, 144, 4, (-0.85, 0.36, -0.40)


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


def yoke(inner=12, outer=30, amount=0.5):
    """What lies on the shoulders gives way when an arm goes up."""
    def weigh(p):
        t = amount * smooth_step(inner, outer, abs(p[1]))
        return share(("body", 1 - t), ("arm_l" if p[1] > 0 else "arm_r", t))
    return weigh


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


def sole(m, outline, low, high, paint, bone, **look):
    """A flat thing cut along an outline of (x, y), with rounded edges."""
    n, cx, cy = len(outline), sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    rings = [[(cx + (x - cx) * k, cy + (y - cy) * k, z) for x, y in outline] for k, z in ((0.93, low), (1.0, low + 0.3 * (high - low)), (1.0, high - 0.2 * (high - low)), (0.95, high))]
    verts, faces = [p for ring in rings for p in ring], [tuple(range(n)), tuple(reversed(range(3 * n, 4 * n)))]
    for k in range(3):
        faces += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
    m.add((verts, faces), paint, bone=bone, **{**dict(sub=1, share=0.7), **look})


def strap(m, a, b, t, radius, bone, side, wide=1.0, buckle=True, colors="STRAPS", squash=1.0, **look):
    """A belt around the limb from a to b, with its buckle outside."""
    a, b = np.array(a, float), np.array(b, float)
    axes, at = frame(b - a, (1.0, 0.0, 0.0)), a + (b - a) * t
    way = axes[:, 0]
    ring = [[tuple(at + way * w * wide + (radius + k) * (axes[:, 1] * math.cos(c) + axes[:, 2] * squash * math.sin(c))) for c in (math.tau * i / 18 for i in range(19))] for w, k in ((-1, -0.1), (-0.3, 0.25), (0.3, 0.25), (1, -0.1))]
    m.add(sheet(ring, 0.8), "cured", bone=bone, **{**dict(sub=1, colors=colors, share=0.7), **look})
    if buckle:
        out = unit(np.array((0.45, 0.9 * side, 0.0)) - way * (way @ np.array((0.45, 0.9 * side, 0.0))))
        m.add(moved(frame_at(tuple(at + out * (radius + 0.8)), tuple(out), tuple(way), 1.0), box(0.9, 2.6 * wide, 2.9 * wide, 0.25)), "plate", bone=bone, sub=0, bevel=0.25, colors="BRASSES", rust=0.1, share=0.5)


def high_boot(m, side, top=30, size=1.0, calf=6.0, colors="LEATHERS", tint=(1, 1, 1), straps=3, toe=None, seed=1, mouth=1.0):
    """Shaft, wrinkled ankle, foot, sole and heel."""
    s, f = ("l" if side > 0 else "r"), mirrored(side)
    (kx, ky, kz), (ax, ay, az) = m.joints["knee"], m.joints["ankle"]
    look = dict(colors=colors, tint=tint)
    wrinkles = crumple([(0.80, 0.10, 0.55), (0.45, 0.06, 0.2)], seed, 0.10, 2.4)
    start, half, low = (kx - 0.4, ky, top), (kx * 0.45 + ax * 0.55 - 1.8, (ky + ay) / 2, top * 0.66 + 2), (ax - 0.4, ay, 9.5)
    shape, path = tube([f(*start), f(*half), f(*low), f(ax + 0.6, ay, 5.5)], [calf * 1.02 * mouth, calf * size, 4.2 * size, 4.5 * size], wrinkles, rows=26, columns=18, thick=1.1)
    m.add(shape, "cured", bone=along([f"shin_{s}", f"foot_{s}"], [11, 6]), path=path, sub=1, **look)
    fuse = dict(fuse=f"boot_{s}", sub=1, **look)
    foot = f"foot_{s}"
    put(m, [f(ax - 4.0, ay, 4.9), f(ax + 1.0, ay, 6.4), f(ax + 5.5, ay + 0.5, 5.2), f(ax + 10.0, ay + 1.1, 3.7), f(ax + 13.8 * size, ay + 1.5, 3.0)], [3.7 * size, 4.2 * size, 3.8 * size, 3.5 * size, 2.3 * size], "cured", foot, count=12, sides=11, **fuse)
    put(m, [f(ax - 5.0, ay, 7.5), f(ax - 5.4, ay, 3.6)], [3.0 * size, 3.4 * size], "cured", foot, count=4, sides=10, **fuse)
    for x in (4.2, 6.4):
        put(m, [f(ax + x, ay - 3.9 * size, 4.2), f(ax + x - 0.8, ay + 0.5, 9.0 * size ** 0.5 - 0.35 * x), f(ax + x, ay + 4.7 * size, 4.0)], [0.35, 0.5, 0.35], "cured", foot, count=9, sides=6, **{**fuse, "sub": 0})
    outline = [(ax + x * size, side * (ay + y * size)) for x, y in ((-8.6, 0), (-7.6, 2.6), (-4, 3.7), (1, 3.6), (6, 4.9), (10.5, 5.2), (14.6, 3.6), (16.6, 1.4), (15.6, -1.2), (11, -2.9), (5, -3.3), (0, -3.2), (-4, -3.4), (-7.6, -2.5))]
    sole(m, outline, 0.7, 2.4, "cured", foot, colors="STRAPS", tint=(0.5, 0.46, 0.46))
    sole(m, [(x, y) for x, y in outline if x < ax + 1.5], 0.0, 1.5, "cured", foot, colors="STRAPS", tint=(0.42, 0.38, 0.38))
    if toe:
        m.add(([(x, y, max(z, -1.6)) for x, y, z in ball(4.6 * size, 4.1 * size, 3.1 * size, 14, 9)[0]], ball(4.6 * size, 4.1 * size, 3.1 * size, 14, 9)[1]), "plate", f(ax + 12.3 * size, ay + 1.4, 3.3), bone=foot, sub=1, share=0.8, **toe)
    for k in range(straps):
        t = 0.10 + 0.72 * k / max(1, straps - 1)
        z = top + (az + 2.5 - top) * t
        x = np.interp(z, [az + 1, half[2], top], [ax - 0.4, half[0], start[0]])
        r = np.interp(z, [az + 1, half[2], top], [4.5 * size, calf * size, calf * mouth]) + 0.7
        strap(m, f(x, ay + (ky - ay) * (z - az) / (kz - az), z + 2), f(x, ay + (ky - ay) * (z - az) / (kz - az), z - 2), 0.5, r, f"shin_{s}", side, 0.95, tint=(0.62, 0.56, 0.56))


def trousers(m, side, paint, radii=(8.4, 7.4, 5.6, 5.4), low=24, seed=2, deep=0.7, **look):
    """Down into the boots, with wrinkles behind the knee. radii: hip, thigh, knee, calf."""
    s, f = ("l" if side > 0 else "r"), mirrored(side)
    (hx, hy, hz), (kx, ky, kz), (ax, ay, _) = (m.joints[k] for k in ("hip", "knee", "ankle"))
    t = (kz - low) / (kz - 8)
    line = [f(hx, hy * 0.9, hz + 3), f(hx + 0.8, hy, hz - 6), f((hx + kx) / 2 + 0.8, (hy + ky) / 2, (hz + kz) / 2 - 1), f(kx, ky, kz), f(kx + (ax - kx) * t - 1.2, ky + (ay - ky) * t, low)]
    shape, path = tube(line, [radii[0] * 0.9, radii[0], radii[1], radii[2], radii[3]], crumple([(0.70, 0.10, deep), (0.08, 0.10, 0.5 * deep)], seed, 0.3 * deep, 3.4), rows=30, columns=20, thick=1.0)
    m.add(shape, paint, bone=leg_bones(m, s), path=path, sub=1, **look)


# The mage

def mage(m):
    """He buries others for a living and borrows what they no longer need: a violet habit with its old gold, a dead thing's jaw for a visor, a crown that nobody asked back, candles to read by."""
    skeleton(m, open_left=True, hip=(0, 7.5, 71), knee=(3, 8.5, 40.5), ankle=(-1, 9.5, 8), shoulder=(0, 15.5, 110.5), elbow=(-3, 24, 87), hand=(13, 31, 65), neck=117)
    looked_at(m)
    for name, at, parent in (("hat1", (-6, -1.5, 149), "head"), ("hat2", (-14, -7, 154), "hat1"), ("train1", (-11, 0, 78), "hips"), ("train2", (-17, 0, 44), "train1"), ("book", (-11, 13, 79), "hips")):
        m.bone(name, at, parent)
    m.chain(["hat1", "hat2"], (-22, -17, 141), 0.45, 0.7)
    m.chain(["train1", "train2"], (-26, 0, 8), 0.20, 0.9, behind=6)
    m.chain(["book"], (-15, 16, 56), 0.35, 0.8)
    violet, gold = dict(colors="VIOLETS", tint=(0.74, 0.68, 0.80), lift=(20, 112, 0.10)), dict(colors="BRASSES", rust=0.05)

    for side, s in sides():
        trousers(m, side, "wool", (7.0, 5.5, 4.3, 4.5), 24, colors="SHROUDS", tint=(0.8, 0.76, 0.8))
        high_boot(m, side, 30, 0.92, 5.3, tint=(0.78, 0.70, 0.76), straps=3, seed=4 + side)

    spine = along(["hips", "body"], [68, 84])
    trunk = [(0, 0, 62, 9.0, 11.5), (0, 0, 70, 9.8, 12.2), (0.2, 0, 80, 8.6, 10.6), (0.4, 0, 92, 10.0, 12.6), (0, 0, 102, 10.4, 14.2), (-1, 0, 109, 8.6, 13.0), (-1, 0, 114, 5.6, 6.4), (-0.5, 0, 118, 0, 0)]
    with worn(m, DRESS):
        # A grey shirt, crossed over the chest
        m.add(drape([(-0.6, 7.2, 8.0, 115.5), (-0.4, 9.6, 13.6, 109), (0.3, 11.0, 14.8, 101), (0.6, 10.6, 13.2, 91), (0.3, 9.4, 11.4, 80)], 5, 9, 0.5, 56, 14, early=0.5, lean=0.6, gathers=18, gather=0.3), "wool", bone=spine, sub=1, colors="SHROUDS", share=0.6)
        # Fingers on a string. He knows whose they were.
        string = [on_body([(0, 0, 90, 12.4, 15.0), (0, 0, 112, 10.8, 13.0)], a, 92.5 + 14 * (a / 46) ** 2) for a in range(-46, 47, 7)]
        put(m, string, [0.4] * 3, "rope", "body", count=28, sides=5, sub=0, thick=0.5)
        for i, (x, y, z) in enumerate(string[2:-2]):
            long = (3.6, 4.4, 5.0, 5.6, 6.0, 5.4, 5.2, 4.4, 3.8, 3.6)[i % 10]
            put(m, [(x + 0.3, y, z), (x + 0.9, y * 1.02, z - long * 0.45), (x + 0.6, y * 1.03, z - long)], [0.72, 0.62, 0.34], "living" if i == 4 else "bone", "body", count=7, sides=7, sub=0, share=0.5, **(dict(colors="LIVID") if i == 4 else {}))
        m.add(drape([(0.2, 10.0, 12.0, 80), (1.4, 13.2, 14.6, 66), (2.2, 15.6, 17.0, 40), (1.8, 17.4, 18.8, 15)], 9, 9, 1.5, 64, 16, lining=2.6, gathers=22, gather=0.5, tear=5), "wool", bone=skirt_bones(m.joints), sub=1, colors="SHROUDS", share=0.7, fade=(46, 14))
        # The habit: open in front, heavy, and it has been dragged through every graveyard of the province
        legs, low = skirt_bones(m.joints), along(["hips", "train1", "train2"], [78, 60, 28])
        def train(p):
            back = 0.45 * smooth_step(-3, -15, p[0])
            return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in low(p)])
        gap = math.radians(33)
        edge = lambda q: (np.abs(np.arctan2(q[:, 1], q[:, 0] + 2)) < gap + 0.15 - 0.0012 * (80 - q[:, 2])) | (np.abs(q[:, 2] - 13.5 - 0.02 * q[:, 0]) < 1.5)
        m.add(drape([(0.0, 10.6, 12.6, 81), (-0.4, 13.0, 15.0, 68), (-1.6, 16.0, 17.8, 46), (-4.2, 20.0, 20.6, 22), (-7.5, 24.0, 23.0, 4.5)], 3, 10, 3.3, 90, 20, gap, math.tau - gap, lining=1.6, gathers=26, gather=0.8, tear=8, thick=1.4), "wool", bone=train, sub=1, pattern=edge, second="GILDED", share=1.25, fade=(40, 4), **violet)
        m.add(drape([(-1.2, 8.6, 11.0, 114), (-0.6, 11.4, 16.0, 108), (0.0, 12.0, 15.8, 99), (0.3, 11.4, 13.8, 89), (0.0, 10.4, 12.2, 79)], 6, 9, 0.9, 64, 14, math.radians(27), math.radians(333), gathers=24, gather=0.5, early=0.3), "wool", bone=spine, sub=1, share=0.8,
              pattern=lambda q: np.abs(np.arctan2(q[:, 1], q[:, 0])) < math.radians(33), second="GILDED", **violet)
        # A sash, a belt over it, and what hangs there
        m.add(drape([(0.1, 11.2, 13.2, 84.5), (0.1, 11.9, 13.8, 80.5), (0.1, 11.9, 14.0, 76)], 8, 8, 0.35, 60, 8, early=1.0, lean=2.2, sharp=0.9), "wool", bone=spine, sub=1, colors="SHROUDS", tint=(0.72, 0.66, 0.8), share=0.6)
        belt = [on_body([(0.1, 0, 90, 12.6, 14.6), (0.1, 0, 60, 13.2, 15.4)], a, 78.5 - 2.6 * math.cos(math.radians(a)) + 1.2 * math.sin(math.radians(a))) for a in range(0, 360, 20)]
        m.add(sheet([[(x * k, y * k, z + h) for x, y, z in [*belt, belt[0]]] for h, k in ((2.0, 0.99), (0.7, 1.02), (-0.7, 1.02), (-2.0, 0.99))], 1.0), "cured", bone="hips", sub=1, colors="STRAPS", tint=(0.62, 0.56, 0.56))
        m.add(moved(frame_at((13.5, 0.4, 75.8), (1, 0, 0), (0, 0, 1), 1.0), box(1.4, 7.0, 6.4, 0.3)), "plate", bone="hips", sub=0, bevel=0.5, **gold)
        m.add(moved(frame_at((14.2, 0.4, 75.8), (1, 0, 0), (0, 0, 1), 1.0), box(1.4, 4.0, 3.4, 0.3)), "void", bone="hips", sub=0, bevel=0.3, share=0.4)
        put(m, [(14.6, 1.5, 75.8), (15.0, 5.5, 74), (15.0, 7.2, 66), (15.6, 7.0, 57)], [1.5, 1.6, 1.6, 1.2], "cured", around_legs(74, 40, 0.5), count=12, sides=7, flat=0.3, sub=0, colors="STRAPS", tint=(0.62, 0.56, 0.56))
        little_skull(m, (12.0, -9.5, 69), (0.85, -0.5, -0.1), (0, 0, 1), 3.5, "hips", "trophy")
        put(m, [(12.0, -9.0, 77), (12.4, -9.4, 73.0)], [0.5, 0.5], "rope", "hips", count=4, sides=6, sub=0, thick=0.6)
        for i, (a, z) in enumerate(((-58, 69), (-70, 67.5), (-82, 69))):
            x, y, zz = on_body([(0, 0, 90, 14.0, 16.2), (0, 0, 60, 14.0, 16.2)], a, z)
            m.add(cylinder(1.5, 5.2, 1.25, 10), "glass", (x, y, zz - 3), bone="hips", sub=1, color=(LILAC, VENOM, (0.9, 0.08, 0.08))[i], share=0.6)
            m.add(cylinder(0.9, 1.6, 0.9, 8), "wood", (x, y, zz + 2.2), bone="hips", sub=1, share=0.4)
            put(m, [(x, y, zz + 2.6), (x * 0.96, y * 0.96, zz + 8)], [0.35, 0.35], "cured", "hips", count=3, sides=5, sub=0, colors="STRAPS", share=0.4)

    # The grimoire on its chain, where the camera sees it from behind
    place = frame_at((-14.5, 17.5, 62), (-0.66, 0.75, 0.0), (0.1, 0.05, 1), 0.82)
    part = lambda size, at, paint, **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, at)) for v in box(*size, 0.12)[0]], box(*size, 0.12)[1])), paint, bone="book", sub=0, **more)
    part((1.3, 15.5, 20), (2.9, 0, 0), "cured", colors="CRIMSONS", bevel=0.4)
    part((1.3, 15.5, 20), (-2.9, 0, 0), "cured", colors="CRIMSONS", bevel=0.4)
    part((5, 13.8, 18.4), (0, 0.4, 0), "bone", colors="IVORIES", bevel=0.3)
    part((7.4, 2.0, 20.2), (0, -7.6, 0), "cured", colors="CRIMSONS", bevel=0.6)
    for y, z in ((6.2, 8.5), (6.2, -8.5), (-5.6, 8.5), (-5.6, -8.5)):
        part((7.6, 4, 4), (0, y, z), "plate", bevel=0.4, **gold)
    m.add(moved(place, ([(x + 3.8, y, z) for x, y, z in ball(1.3, 3.6, 4.4, 12, 8)[0]], ball(1.3, 3.6, 4.4, 12, 8)[1])), "plate", bone="book", sub=1, **gold)
    put(m, [(-10, 12, 79), (-13, 15, 75.5), (-14.5, 17.5, 70)], [0.7] * 3, "plate", along(["hips", "book"], [79, 74]), count=6, sides=6, sub=0, **gold)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way, long = unit(b - a), float(np.linalg.norm(b - a))
        weigh = arm_bones(m, s)
        with worn(m, DRESS):
            shape, path = tube([f(-0.8, 10.5, 111.5), f(-0.2, 15.8, 110.0), f(-1.6, 19.8, 99), tuple(a), tuple(a + way * long * 0.34), tuple(a + way * long * 0.66)], [5.2, 6.3, 5.5, 5.4, 6.8, 9.2],
                               crumple([(0.60, 0.11, 0.9), (0.22, 0.10, 0.4)], 11 + side, 0.35, 3.4), rows=40, columns=26, thick=1.3, hang=lambda t: 13 * smooth_step(0.70, 1.0, t))
            m.add(shape, "wool", bone=weigh, path=path, sub=1, pattern=lambda q, a=a, way=way, long=long: (q - a) @ way > long * 0.66 - 2.4 + 0.0 * q[:, 0], second="GILDED", share=1.0, **violet)
        shape, path = tube([tuple(a - way * 2), tuple(a + way * long * 0.4), tuple(a + way * long * 0.80)], [4.2, 3.7, 2.7], crumple([(0.85, 0.2, 0.35)], 5, 0.2, 2.4), rows=18, columns=16)
        m.add(shape, "wool", bone=f"fore_{s}", path=path, sub=1, colors="SHROUDS", share=0.7)
        wraps(m, tuple(a + way * long * 0.45), tuple(a + way * long * 0.84), 3.8, 2.9, 4.2, f"fore_{s}", 0.75, colors="HEMPS", flat=0.6)
    grip(m, -1, "living", 0.95, colors="SALLOW", tint=(0.95, 0.9, 0.95))
    reach(m, 1, "living", (0.66, 0.06, -0.72), (0.7, 0, 0.7), 0.98, colors="SALLOW", tint=(0.95, 0.9, 0.95))
    wraps(m, (13.8, 31.1, 64.2), (17.2, 31.4, 60.5), 3.4, 4.0, 2.2, "fist_l", 0.6, colors="HEMPS", flat=0.6)
    put(m, [(11, -29.5, 68), (8, -29, 62), (6, -30, 54)], [0.9, 1.2, 0.3], "cloth", "fore_r", count=7, sides=6, flat=0.3, colors="HEMPS")

    # The mantle, and over it the ribs of somebody who no longer breathes
    top = yoke(11, 24, 0.55)
    mantle = [(-1, 0, 117, 8.6, 9.4), (-1.2, 0, 113, 12.0, 16.5), (-1.6, 0, 105, 15.0, 21.0), (-2.2, 0, 96, 16.6, 22.8), (-2.8, 0, 88, 17.2, 23.2)]
    with worn(m, DRESS):
        m.add(drape([(x, rx, ry, z) for x, _, z, rx, ry in mantle], 11, 11, 2.7, 84, 16, math.radians(15), math.radians(345), early=0.05, tear=7, thick=1.4), "wool", bone=top, sub=1, pattern=lambda q: np.abs(q[:, 2] - 93.5) < 1.3, second="GILDED", share=1.2, **violet)
        for i, z in enumerate((115, 111.5, 107.5, 103, 98)):
            x, _, zz = on_body(mantle, 180, z, 1.6)
            m.add(ball(1.5, 1.9, 1.7, 9, 7), "bone", (x - 0.4, 0, zz), bone=top, sub=1, share=0.7)
            put(m, [(x, 0, zz), (x - 2.6, 0, zz - 0.8)], [0.9, 0.3], "bone", top, count=4, sides=6, sub=0, share=0.4)
            for side in (1, -1):
                end = (40, 58, 76, 92, 108)[i]
                line = [on_body(mantle, side * (176 - (176 - end) * t), z + 1.2 * math.sin(math.pi * t) - (9.0 + 1.2 * i) * t ** 1.6, 1.9 + 0.9 * math.sin(math.pi * t)) for t in (0, 0.25, 0.5, 0.75, 1)]
                put(m, line, [1.0, 1.25, 1.15, 0.95, 0.25], "bone", top, count=14, sides=8, sub=1, flat=0.7, tint=(1.05, 1.02, 0.98), share=0.9)
        # Candles on the left shoulder, around a skull
        little_skull(m, (-1.0, 17.5, 115.6), (0.8, 0.6, 0.0), (0, 0.15, 1), 3.9, top, "reader")
        for i, (x, y, z, h, r) in enumerate(((-7.5, 16.5, 112.5, 9, 1.7), (-5.0, 21.5, 109.5, 5.5, 1.6), (-10.5, 11.8, 113.0, 5.5, 1.45))):
            candle(m, (x, y, z), h, r, top, i)
        m.add(ball(1.3, 3.0, 3.0, 14, 9), "plate", (13.2, 0, 107.5), bone="body", sub=1, **gold)
        m.add(ball(1.2, 1.7, 1.7, 10, 7), "eye", (14.0, 0, 107.5), bone="body", sub=1, color=LILAC, glow=0.7)

    # The face: wound in linen, because of the smell. His or the others', nobody asked.
    skull = [(0.6, 0, 113, 4.6, 4.6), (0.9, 0, 118, 4.8, 4.8), (1.8, 0, 121, 6.6, 5.4), (1.6, 0, 125, 8.0, 6.5), (0.6, 0, 131, 9.0, 7.3), (-0.2, 0, 136, 8.6, 7.0), (-0.8, 0, 140, 5.4, 4.6), (-0.8, 0, 141.6, 0, 0)]
    neck = along(["body", "head"], [113, 120])
    m.add(loft(skull, 20), "wool", bone=neck, sub=2, colors="SOOTS", tint=(0.55, 0.45, 0.62), fuse="face", share=1.0)
    put(m, [(9.4, 0, 129), (10.9, 0, 125.6), (9.4, 0, 124)], [0.9, 1.2, 0.9], "wool", "head", count=6, sides=8, colors="SOOTS", tint=(0.55, 0.45, 0.62), fuse="face", sub=1)
    for side in (1, -1):
        m.press((10.2, side * 3.2, 128.6), (4.0, 2.9, 2.3), 2.6, (-1, 0, 0), "face")
        m.add(ball(1.0, 1.95, 1.15, 12, 8), "eye", (8.5, side * 3.1, 128.2), (side * 16, 0, side * 14), bone="head", sub=1, share=0.9, color=LILAC, glow=1.0)
    linen = lambda i: dict(colors="HEMPS", tint=(1.0 + 0.10 * math.sin(i * 2.3),) * 3, detail=0.6, share=0.8)
    for i, (z, lean, turn) in enumerate(((119.4, 1.2, 0), (121.4, -1.4, 40), (123.2, 1.6, 90), (125.0, -0.8, 10), (126.0, 1.0, 200), (132.0, -1.2, 0), (133.8, 1.5, 120), (135.8, -1.4, 60), (137.8, 1.0, 20), (139.4, -0.6, 0))):
        band(m, skull, [(turn + k * 32, z + lean * math.cos(math.radians(k * 32 + turn))) for k in range(13)], "cloth", neck, 1.35, 0.55 + 0.35 * (i % 2), 0.6, **linen(i))
    band(m, skull, [(-62, 137), (-48, 131), (-42, 126), (-30, 121)], "cloth", "head", 1.2, 1.3, 0.6, **linen(3))
    band(m, skull, [(150, 124), (190, 128), (230, 131), (262, 127), (290, 122)], "cloth", "head", 1.3, 1.2, 0.6, **linen(5))
    put(m, [(6.6, -5.2, 121.5), (9.5, -6.4, 118), (10.4, -6.6, 112), (10.0, -6.0, 106)], [0.9, 1.2, 1.1, 0.4], "cloth", along(["body", "head"], [110, 119]), count=9, sides=6, flat=0.35, sub=1, colors="HEMPS")

    with worn(m, HEADGEAR):
        # The hood: heavy on the shoulders, deep over the face, and its point hangs down behind
        cap = along(["head", "hat1", "hat2"], [-3, -9, -17], 0)
        both_ = lambda p: cap(p) if p[2] > 139 else along(["body", "head"], [112, 121])(p)
        rings = [(-2.0, 17.0, 21.0, 107.5, 40), (-1.5, 14.6, 17.6, 112.6, 42), (-0.9, 10.6, 11.0, 117, 46), (0.0, 10.8, 9.6, 122, 46), (0.9, 12.3, 10.9, 129, 41), (0.8, 12.6, 11.0, 135, 36), (-0.4, 11.4, 9.6, 141, 24), (-2.6, 8.4, 7.0, 146, 2)]
        rolled = cowl(m, rings, "wool", both_, 44, 1.6, 7, 0.7, fuse="hood", share=1.3, tint=(0.64, 0.57, 0.72), colors="VIOLETS", lift=(116, 150, 0.12))
        tip = [(-1.5, 0, 141.5), (-4.5, -1.0, 147), (-9, -3.2, 152), (-15, -7.4, 153.5), (-20, -12.5, 149.5), (-22.5, -17, 141)]
        shape, path = tube(tip, [8.4, 7.0, 5.2, 3.7, 2.3, 0.5], crumple([(0.45, 0.25, 0.7)], 3, 0.25, 3.6), rows=30, columns=20, thick=1.5)
        put(m, tip, [8.2, 7.0, 5.1, 3.7, 2.3, 0.4], "wool", cap, count=22, sides=16, sub=1, fuse="hood", colors="VIOLETS", tint=(0.64, 0.57, 0.72), lift=(116, 150, 0.12))
        for i in range(5):
            # Creases where the point gives way
            t = 0.25 + 0.14 * i
            p, q = np.array(path[int(t * 29)]), np.array(path[min(29, int(t * 29) + 1)])
            put(m, ring_on(tuple(p), tuple(q), 0.0, float(np.interp(t, np.linspace(0, 1, 6), [8.2, 7.0, 5.1, 3.7, 2.3, 0.4])) + 0.15, 12)[:8], [0.3, 0.8, 0.3], "wool", cap, count=12, sides=6, sub=0, fuse="hood", colors="VIOLETS", tint=(0.64, 0.57, 0.72))
        put(m, rolled[1:-1], [1.1, 1.25, 1.25, 1.1], "wool", both_, count=46, sides=8, sub=1, colors="GILDED", tint=(0.72, 0.62, 0.5), share=1.1)
        # A dead thing's upper jaw over the eyes
        first = len(m.parts), len(m.presses)
        ivory = dict(colors="BONES", fuse="jaw", tint=(1.05, 1.0, 0.94))
        m.fine = {**m.fine, "jaw": 0.6}
        put(m, [(6.6, 9.2, 133.0), (10.6, 6.8, 133.6), (12.9, 3.4, 134.0), (13.6, 0, 134.0), (12.9, -3.4, 134.0), (10.6, -6.8, 133.6), (6.6, -9.2, 133.0)], [0.9, 1.5, 1.8, 2.0, 1.8, 1.5, 0.9], "bone", "head", count=20, sides=9, sub=1, **ivory)
        m.add(ball(3.2, 5.0, 4.0, 14, 10), "bone", (11.2, 0, 137.6), (0, -18, 0), bone="head", sub=2, **ivory)
        put(m, [(13.4, 0, 139.5), (15.2, 0, 136.6), (14.8, 0, 134.4)], [1.2, 1.5, 1.6], "bone", "head", count=7, sides=9, sub=1, **ivory)
        for side in (1, -1):
            f = mirrored(side)
            put(m, [f(13.8, 0.9, 139.6), f(13.2, 3.4, 139.9), f(10.6, 5.6, 138.4)], [0.8, 1.0, 0.7], "bone", "head", count=7, sides=8, sub=1, **ivory)
            m.press(f(14.6, 2.6, 137.6), (2.6, 1.6, 1.5), 2.0, (-1, 0, 0), "jaw")
            m.add(ball(1.0, 1.1, 1.0, 9, 7), "void", f(12.2, 2.7, 137.5), bone="head", sub=1, dull=1, share=0.4)
            m.press(f(16.4, 0.6, 135.2), (1.2, 0.6, 1.0), 0.9, (-1, 0, 0), "jaw")
        for i in range(13):
            a = (i - 6) / 6
            x, y = 13.5 - 6.6 * abs(a) ** 2.2, 8.8 * a
            long = (2.0, 1.8, 3.9, 2.1, 1.9, 1.7, 1.6)[abs(i - 6)] if i != 4 else 1.0
            put(m, [(x, y, 133.0), (x + 0.5, y * 1.02, 132.2 - long * 0.45), (x + 0.1, y * 1.01, 132.2 - long)], [0.85, 0.72, 0.12 if long > 2 else 0.4], "bone", "head", count=7, sides=8, sub=1, colors="IVORIES", share=0.55)
        for part in m.parts[first[0]:]:
            part["verts"] = [(x, y, z + 1.7) for x, y, z in part["verts"]]
            part["path"] = part["path"] and [(x, y, z + 1.7) for x, y, z in part["path"]]
        m.presses[first[1]:] = [((at[0], at[1], at[2] + 1.7), *more) for at, *more in m.presses[first[1]:]]
        # The crown, beaten out to fit over the hood
        ring = lambda z, out, a: (-0.6 + (11.9 + out) * math.cos(a), (10.1 + out) * math.sin(a), z - 1.8 * math.cos(a) + 0.6 * math.sin(a))
        angles = [math.tau * i / 30 for i in range(31)]
        m.add(sheet([[ring(z, out, a) for a in angles] for z, out in ((145.0, 0.2), (143.4, 0.9), (141.6, 1.1), (140.0, 0.9))], 0.9), "plate", bone="head", sub=1, share=1.1, **gold)
        for z, out in ((145.2, 0.3), (139.9, 1.1)):
            rim(m, [ring(z, out, a) for a in angles[:-1]], 0.55, "head", "plate", closed=True, **gold)
        for i in range(9):
            a = math.tau * i / 9
            if i == 7:
                continue
            high = 8.5 if i % 2 == 0 else 5.5
            p, q = np.array(ring(144.5, 0.5, a)), np.array((math.cos(a) * 0.16, math.sin(a) * 0.16, 1.0))
            put(m, [tuple(p), tuple(p + q * high * 0.5), tuple(p + q * high)], [1.45, 0.95, 0.10], "plate" if i % 2 else "bone", "head", count=7, sides=8, sub=1, share=0.8, **(gold if i % 2 else dict(colors="IVORIES")))
        for a in (math.radians(48), math.radians(-48), math.radians(100), math.radians(-100)):
            m.add(ball(0.9, 0.9, 0.9, 9, 7), "eye", ring(142.4, 1.5, a), bone="head", sub=1, color=(0.9, 0.05, 0.10), glow=0.25, share=0.5)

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

    m.blood((19, 9, 22), 15, 0.85)
    m.blood((-26, -9, 14), 17, 0.8)
    m.blood((20, 31.4, 55), 6, 0.6)
    m.blood((16, -2, 56), 9, 0.7)
    m.blood((15, -30, 62), 6, 0.6)
    m.mud = 11


def plates(m, side, count, size, at, step, tilt, squash=0.8, lips=True, flute=0, **look):
    """Iron over a shoulder, one plate under the other, each with a rolled edge that throws a shadow on the next."""
    s = "l" if side > 0 else "r"
    for i in range(count):
        r, turn = size - i * 0.75, math.radians(tilt + i * 7)
        x, y, z = (a + b * i for a, b in zip(at, step))
        spot = lambda a, b, c: (x + a, side * (y + b * math.cos(turn) + c * math.sin(turn)), z - b * math.sin(turn) + c * math.cos(turn))
        grid = []
        for k in range(7):
            t = math.radians(0.6 + 89.4 * k / 6)
            out = 1.0 + (0.05 if k == 6 else 0)
            ring = []
            for j in range(33):
                a = math.tau * j / 32
                rib = 1 + flute * (0.5 + 0.5 * math.cos(8 * a)) ** 4 * math.sin(t) ** 2
                ring.append(spot(r * rib * out * math.sin(t) * math.cos(a), r * 0.97 * rib * out * math.sin(t) * math.sin(a), r * (squash - 0.05 * i) * math.cos(t)))
            grid.append(ring)
        m.add(sheet(grid, 1.3), "plate", bone=f"arm_{s}", sub=1, share=0.9, **look)
        if lips:
            rim(m, [spot(r * 1.06 * math.cos(a), r * 1.03 * math.sin(a), -0.2) for a in (math.tau * k / 20 for k in range(20))], 0.62, f"arm_{s}", "plate", closed=True, **{**look, "rust": 0.1})


def pelt(m, rows, paint, bone, fuse, seed, width=2.6, colors="PELTS", **look):
    """Fur as it lies on a shoulder: rows of locks, each of them over the next. rows are (number, point(i of 0 to 1) -> (root, way out), length)."""
    chance = random.Random(seed)
    m.fine = {**getattr(m, "fine", {}), fuse: 0.85}
    for number, spot, long in rows:
        for i in range(number):
            root, out = spot((i + chance.uniform(-0.35, 0.35)) / max(1, number - 1))
            root, out = np.array(root, float), unit(np.array(out, float))
            size, fall, aside = long * chance.uniform(0.7, 1.25), np.array((0, 0, -1.0)), np.array((chance.uniform(-0.25, 0.25), chance.uniform(-0.25, 0.25), 0))
            p1 = root + (out * 0.75 + aside) * size * 0.35
            p2 = p1 + (out * 0.25 + fall * 0.9 + aside) * size * 0.4
            p3 = p2 + (fall + aside * 1.5 - out * 0.05) * size * 0.45
            k = width * chance.uniform(0.75, 1.2)
            put(m, [tuple(root - out * 1.2), tuple(p1), tuple(p2), tuple(p3)], [k * 0.9, k, k * 0.7, 0.15], paint, bone, count=8, sides=6, fuse=fuse, flat=0.75, sub=1, colors=colors, tint=(chance.uniform(0.85, 1.12),) * 3, **look)


# The warrior

def warrior(m):
    """Somebody broke his armour and did not live to tell of it. What is left he wears over scars and a wolf."""
    skeleton(m, hip=(0, 10, 70), knee=(4, 12.5, 39.5), ankle=(-1, 13.5, 8), shoulder=(0, 20.5, 114), elbow=(-4, 31, 88), hand=(14, 38, 63), neck=119)
    looked_at(m)
    m.elbows = (-0.75, 0.50, -0.42)
    for name, at, parent in (("pelt1", (-14, 0, 108), "body"), ("pelt2", (-19, 0, 84), "pelt1"), ("braid1", (-9, 0, 139), "head"), ("braid2", (-15, 0, 126), "braid1"), ("sash1", (14, 1, 72), "hips"), ("sash2", (16, 1, 50), "sash1")):
        m.bone(name, at, parent)
    m.chain(["pelt1", "pelt2"], (-23, 0, 58), 0.25, 0.7, behind=5)
    m.chain(["braid1", "braid2"], (-20, 0, 106), 0.3, 0.7)
    m.chain(["sash1", "sash2"], (18, 1, 26), 0.35, 0.9)
    steel = dict(colors="WEATHERED", rust=0.55)

    for side, s in sides():
        f = mirrored(side)
        trousers(m, side, "wool", (10.4, 9.2, 6.9, 6.6), 24, 3 + side, 1.0, colors="PELTS", tint=(0.66, 0.60, 0.60))
        high_boot(m, side, 31, 1.14, 6.9, colors="LEATHERS", tint=(0.82, 0.74, 0.70), straps=3, seed=6 + side, toe=dict(steel))
        kx, ky = m.joints["knee"][0], m.joints["knee"][1]
        cuff = lambda z, r: (lambda u: (f(kx - 0.8 + r * math.cos(math.tau * u), ky + r * 0.97 * math.sin(math.tau * u), z), f(math.cos(math.tau * u), math.sin(math.tau * u), 0.15)))
        with_ = dict(seed=5 + side, width=1.9)
        pelt(m, [(15, cuff(33.5, 7.2), 6.5), (16, cuff(30.5, 7.6), 7.5)], "locks", f"shin_{s}", f"cuff_{s}", **with_)
    # One greave
    shell(m, [(0.6, 13, 9, 5.7, 5.6), (1.6, 13, 20, 7.9, 7.6), (3.4, 12.6, 33, 8.5, 8.1)], 11, 33, -88, 88, "shin_l", "plate", ridge=1.4, rows=9, columns=18, **steel)
    m.add(ball(6.2, 6.6, 6.8, 16, 11), "plate", (7.0, 12.5, 40), bone="shin_l", sub=1, **steel)
    with worn(m, DRESS):
        put(m, [(12, 12.5, 40), (15.5, 12.5, 41), (20, 12.5, 43.5)], [2.3, 1.5, 0.1], "plate", "shin_l", count=7, sides=9, sub=1, **steel)
    rim(m, [(3.4 + 9.2 * math.cos(a), 12.6 + 8.8 * math.sin(a), 33) for a in (math.radians(d) for d in range(-88, 89, 16))], 0.7, "shin_l", "plate", **steel)

    # The body: what twenty years of swinging a door make of a man
    spine = along(["hips", "body"], [66, 82])
    trunk = [(0, 0, 62, 10.6, 14.0), (0, 0, 70, 11.4, 14.4), (0.4, 0, 80, 11.2, 14.2), (0.8, 0, 90, 12.0, 17.0), (0.8, 0, 100, 13.0, 19.2), (0.4, 0, 107, 12.4, 18.6), (-1, 0, 113, 9.6, 15.5), (-1, 0, 118, 7.0, 8.5), (0, 0, 122, 0, 0)]
    flesh = dict(colors="SKINS", fuse="skin", sub=1)
    m.add(loft(trunk, 24), "living", bone=spine, **{**flesh, "sub": 2})
    on = lambda points, radii, bone=(lambda s: "body"), **more: both(m, points, radii, "living", bone, **{**dict(count=10, sides=10), **flesh, **more})
    on([(11.6, 1.6, 108.5), (13.4, 6.5, 105.5), (12.2, 12.5, 105.5), (7.0, 17.5, 109)], [2.8, 4.9, 4.9, 3.6])
    on([(12.0, 1.4, 101.5), (12.9, 7, 99.8), (10.5, 13.5, 101)], [1.6, 2.2, 2.2])
    for z, r, x in ((96.0, 2.5, 12.3), (90.2, 2.6, 11.9), (84.2, 2.6, 11.5), (77.0, 2.9, 11.0)):
        on([(x - 0.4, 2.3, z + 1.2), (x, 3.6, z), (x - 0.8, 5.0, z - 0.6)], [r * 0.82, r, r * 0.8], lambda s: spine, count=5, sides=9)
    for i in range(4):
        # Ribs and the muscle that holds on to them
        on([(9.5 - 0.5 * i, 9.8 + 0.3 * i, 97 - 4.5 * i), (6.0, 14.2 - 0.6 * i, 99 - 4.5 * i), (1.5, 16.6 - 0.9 * i, 101.5 - 4.5 * i)], [0.9, 1.7, 1.0], lambda s: spine, count=6, sides=7)
    on([(7.5, 10.5, 84), (6.5, 12.3, 79), (8.4, 10.0, 73)], [2.6, 3.3, 2.3], lambda s: spine)
    on([(-4, 17.0, 108), (-5.5, 16.5, 98), (-5.5, 12.5, 87)], [3.8, 4.6, 2.6], lambda s: spine)
    on([(-2.0, 3.6, 126), (-3.0, 9.5, 120), (-1.6, 17, 116)], [3.0, 4.4, 3.9])
    on([(1.6, 5.6, 127), (4.4, 3.8, 121), (6.6, 1.4, 116)], [1.3, 1.5, 1.1], lambda s: along(["body", "head"], [115, 126]), sides=8)
    on([(7.0, 2.0, 115.5), (6.0, 9, 117), (1.0, 17, 117.2)], [1.0, 1.1, 1.2], sides=8)
    put(m, [(-1, 0, 114), (0.2, 0, 121), (1.4, 0, 129)], [7.2, 6.7, 6.5], "living", along(["body", "head"], [116, 125]), count=6, sides=12, **flesh)
    for side, s in sides():
        f, arm = mirrored(side), arm_bones(m, s)
        line = lambda points, radii, **more: put(m, [f(*p) for p in points], radii, "living", arm, **{**dict(count=10, sides=11), **flesh, **more})
        line([(0, 17, 113.5), (-0.5, 22.5, 109), (-2.2, 27, 99), (-4, 31, 88), (-1.5, 32.6, 82), (5.5, 35, 73.5), (11.6, 37.2, 65.8)], [6.6, 6.0, 5.1, 4.5, 5.2, 4.3, 3.1], count=26)
        line([(3.0, 18, 115), (4.6, 23.0, 110), (2.0, 27.0, 101.5)], [3.3, 4.2, 1.6])
        line([(-1.0, 20.5, 117), (-0.6, 27.0, 111), (-1.8, 29.0, 101)], [3.4, 4.3, 1.6])
        line([(-4.5, 19, 115), (-6.0, 23.5, 109), (-4.5, 27.5, 101)], [3.0, 3.7, 1.6])
        line([(2.5, 24.5, 104), (3.0, 27.0, 98), (0.2, 30.4, 90.5)], [2.0, 4.0, 1.6])
        line([(-5.4, 25.5, 104), (-7.0, 28.2, 97.5), (-6.0, 30.8, 90)], [2.4, 3.6, 1.5])
        line([(-2.0, 33.0, 89), (1.5, 35.8, 82), (7.5, 37.0, 73)], [2.0, 3.0, 1.3])
        grip(m, side, "living", 1.2, tight=1.0 if side > 0 else 0.3, colors="SKINS", rosy=[(f(15, 42, 65), 7.0, 0.35)])
        a, b = np.array(f(-4, 31, 88)), np.array(f(14, 38, 63))
        wraps(m, tuple(a + (b - a) * 0.50), tuple(a + (b - a) * 0.86), 5.3, 3.9, 4.6, f"fore_{s}", 0.9, colors="HEMPS", tint=(0.72, 0.58, 0.55), flat=0.55)
        strap(m, tuple(a), tuple(b), 0.44, 5.8, f"fore_{s}", side, 1.2)
        wraps(m, f(13.9, 37.6, 69.5), f(14.2, 40.4, 64.5), 4.2, 4.8, 1.8, f"fist_{s}", 0.7, colors="HEMPS", tint=(0.72, 0.58, 0.55), flat=0.55)
    strap(m, (-1.0, -24.5, 104), (-3.0, -29.5, 92), 0.45, 6.4, "arm_r", -1, 1.1)
    m.gash([(14, 15, 110), (18, 7, 101), (14, -3, 90)], 1.1, 1.0, stitches=2.6, only="skin")
    m.gash([(3.5, -33, 101), (4.6, -33.5, 97), (2, -34, 92)], 0.8, 0.8, only="skin")
    m.gash([(12, -9, 84), (11, -12, 80), (8, -14, 75)], 0.8, 0.7, stitches=2.2, only="skin")

    with worn(m, DRESS):
        # Half a breastplate, torn open from the shoulder to the hip
        plate = [(0.4, 0, 75, 13.0, 16.4), (0.8, 0, 84, 13.4, 16.8), (1.8, 0, 96, 16.0, 20.0), (1.8, 0, 105, 16.4, 21.0), (0, 0, 113, 12.2, 17.8)]
        torn = lambda a, z: a > 6 + (z - 94) * -1.35 + 6 * math.sin(z * 0.9) or ((a + 58) / 13) ** 2 + ((z - 88) / 4.5) ** 2 < 1
        shell(m, plate, 75, 112, -152, 44, "body", "plate", thick=1.5, ridge=1.2, rows=20, columns=46, share=1.2, gone=torn, **steel)
        for a, z in ((9, 88), (-3, 101), (26, 79), (17, 84)):
            x, y, zz = on_body(plate, a, z, 0.4)
            put(m, [(x, y, zz), (x * 1.10, y + 2.5, zz + 1.2), (x * 1.20, y + 4, zz + 3.8)], [2.3, 1.5, 0.08], "plate", "body", count=5, sides=5, flat=0.25, sub=0, **steel)
        for z in (79, 84.5):
            rim(m, [on_body(plate, a, z - 1.5 * math.cos(math.radians(a)), 0.8) for a in range(-150, 12, 12)], 0.6, "body", "plate", **steel)
        rivets(m, [on_body(plate, a, 76.8, 1.0) for a in range(-145, 20, 15)], 0.75, "body", colors="BRASSES")
        rim(m, [on_body(plate, a, 111.5, 0.6) for a in range(-150, -20, 14)], 0.75, "body", "plate", **steel)
        for line in (((40, 79), (52, 92), (62, 105), (76, 114)), ((-166, 112), (172, 102), (140, 90), (112, 79))):
            put(m, [on_body(trunk, a, z, 2.3) for a, z in line], [1.7] * 3, "cured", spine, count=16, sides=6, flat=0.4, sub=0, colors="STRAPS", tint=(0.66, 0.58, 0.56))

        # Belts, a skull for a buckle, strips of hide and the red cloth that everybody remembers him by
        for z, out, lean, wide in ((75.5, 2.1, 1.0, 2.5), (70.5, 3.3, -2.4, 1.5)):
            ring = [on_body(trunk, a, z - 1.6 * math.cos(math.radians(a)) + lean * math.sin(math.radians(a)), 0) for a in range(0, 361, 15)]
            m.add(sheet([[(x + (out + k) * math.cos(math.radians(i * 15)), y + (out + k) * math.sin(math.radians(i * 15)), zz + h * wide) for i, (x, y, zz) in enumerate(ring)] for h, k in ((1, -0.3), (0.5, 0.2), (-0.5, 0.2), (-1, -0.3))], 1.1), "cured", bone="hips", sub=1, colors="STRAPS", tint=(0.70, 0.62, 0.60))
            rivets(m, [(x + (out + 1.0) * math.cos(math.radians(i * 15)), y + (out + 1.0) * math.sin(math.radians(i * 15)), zz) for i, (x, y, zz) in enumerate(ring[:-1]) if i % 2], 0.7, "hips", colors="BRASSES")
        m.add(ball(2.0, 5.6, 5.4, 16, 10), "plate", (14.4, 0, 73.6), bone="hips", sub=1, **steel)
        rim(m, [(14.9, 5.5 * math.cos(a), 73.6 + 5.3 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 0.6, "hips", "plate", closed=True, colors="BRASSES", rust=0.1)
        little_skull(m, (15.6, 0, 74.4), (1, 0, 0), (0, 0, 1), 2.9, "hips", "buckle", colors="IVORIES")
        hang = around_legs(70, 48, 0.8)
        for i in range(17):
            a = 28 + i * 19
            if abs(a - 180) > 16:
                c, v, long = math.cos(math.radians(a)), math.sin(math.radians(a)), 50 + 4 * math.sin(i * 3.1)
                grid = [[((r + (0.4 if k == 0 else 0)) * c - k * w * v, (r + 2.6 + (0.4 if k == 0 else 0)) * v + k * w * c, z) for k in (-1, 0, 1)] for z, r, w in ((71, 12.6, 2.4), (65, 14.0, 2.8), (58, 15.4, 2.9), (long + 2, 16.6, 2.9), (long, 16.8, 1.8))]
                m.add(sheet(grid, 1.0), "cured", bone=hang, sub=1, colors="LEATHERS", tint=(0.86, 0.76, 0.72), share=0.8)
                m.add(ball(0.9, 0.9, 0.9, 8, 6), "plate", (17.2 * c, 19.8 * v, long + 4.5), bone=hang, sub=0, share=0.4, colors="BRASSES", rust=0.2)
        cloths = along(["hips", "sash1", "sash2"], [74, 62, 40])
        m.add(panel([(14.0, 0.5, 5.2, 73), (15.6, 0.8, 6.2, 62), (16.8, 1.0, 7.4, 46), (17.6, 1.4, 7.8, 24)], 4, 4, 1.5, 26, 18, tear=9), "wool", bone=cloths, sub=1, colors="EMBERS", tint=(0.66, 0.50, 0.52), share=1.3, fade=(50, 20))
        m.add(panel([(-11.8, 0, 7.0, 74), (-14.4, 0, 8.6, 62), (-16.4, 0, 10.0, 46), (-17.6, 0, 9.6, 28)], 7, 4, 1.4, 26, 16, tear=8, way=-1), "wool", bone=hang, sub=1, colors="EMBERS", tint=(0.60, 0.46, 0.48), fade=(54, 24))

        # The wolf: round the neck, over the right shoulder, and down the back
        top, chance = yoke(14, 30, 0.5), random.Random(4)
        cloak = [(-2, 0, 121, 9.4, 10.5), (-2.4, 0, 118, 13.2, 17.5), (-3.0, 0, 112, 15.6, 23.5), (-3.6, 0, 105, 16.6, 25.5)]
        m.add(skirt([(x, rx, ry, z) for x, _, z, rx, ry in cloak], 6, 0, 30, 0.0, math.radians(48), math.radians(312), 3.6), "fur", bone=top, fuse="fur", colors="PELTS", sub=1)
        def over(z, start, end):
            def spot(u):
                a = start + (end - start) * u
                p = on_body(cloak, a, z, 0.8)
                return p, (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.25 + (z - 105) * 0.03)
            return spot
        pelt(m, [(20, over(120.5, 44, 316), 7), (24, over(118.5, 46, 316), 9), (28, over(115.5, 52, 318), 10.5), (30, over(111.5, 60, 318), 11.5), (28, over(107.5, 84, 314), 12.5)], "locks", top, "fur", 11, 2.5)
        hang = along(["body", "pelt1", "pelt2"], [115, 100, 72])
        m.add(cape([(-14, 114, 15), (-18, 104, 16.5), (-20, 90, 15.5), (-22, 76, 13), (-24, 64, 9)], 9, 6, columns=18, folds=0.8, wrap=0.2, thick=2.6), "fur", bone=hang, fuse="pelt", colors="PELTS", sub=1)
        down = lambda z, half: (lambda u: ((-17.6 - 0.135 * (110 - z) + 0.012 * ((u - 0.5) * 2 * half) ** 2, (u - 0.5) * 2 * half, z), (-1, (u - 0.5) * 0.5, 0.1)))
        pelt(m, [(9 - k // 3, down(108 - k * 7.0, 14.5 - 0.9 * k), 12) for k in range(7)], "locks", hang, "pelt", 12, 2.9)
        for side in (1, -1):
            # Its paws are knotted in front of his throat
            put(m, [(6.5, side * 12, 118), (11, side * 7, 113.5), (13.8, side * 1.8, 109.5)], [3.4, 2.7, 2.1], "fur", "body", count=8, sides=8, colors="PELTS", sub=1)
            for k in (-1, 0, 1):
                put(m, [(14.6, side * 1.8 + k * 1.3, 108.6), (16.2, side * 1.8 + k * 1.6, 106.4), (15.6, side * 1.8 + k * 1.8, 103.8)], [0.75, 0.65, 0.08], "horn", "body", count=5, sides=6, sub=0, share=0.6)

        # One shoulder still has its iron, with spikes that somebody else ran into
        plates(m, 1, 4, 11.6, (-0.4, 21.5, 114.5), (-0.5, 2.0, -4.7), 16, 0.82, flute=0.05, **steel)
        for x, y, z, long, out in ((-5.5, 24.5, 121.0, 11, 0.45), (2.5, 26.0, 121.0, 12, 0.55), (-1.5, 32.0, 114.5, 9, 1.0)):
            m.add(ball(2.6, 2.6, 1.8, 12, 8), "plate", (x, y, z), bone="arm_l", sub=1, share=0.6, **steel)
            put(m, [(x, y, z), (x - 0.4, y + long * 0.30 * out, z + long * 0.45), (x - 1.6, y + long * 0.42 * out, z + long)], [2.1, 1.4, 0.08], "plate", "arm_l", count=8, sides=9, sub=1, colors="WEATHERED", rust=0.25)

    # The head: shaved at the sides, a nose that was straight once, a beard with rings in it
    place = frame_at((1.2, 0, 136.2), (1, 0, -0.03), (0.03, 0, 1), 1.0)
    skin = dict(colors="SKINS", pattern=lambda q: (np.abs(q[:, 2] - 134.6 - 0.10 * np.abs(q[:, 1])) < 1.35) & (q[:, 0] > 3.5), second="GORE", rosy=[(place((11.5, 0, -6)), 3.0, 0.55), (place((-1, 8.5, -1)), 4, 0.5), (place((-1, -8.5, -1)), 4, 0.5), (place((8, 5, -4.5)), 3.0, 0.25), (place((8, -5, -4.5)), 3.0, 0.25)])
    face(m, place, nose=0.35, heavy=1.15, eyes=(1.0, 0.62, 0.22), glow=0.35, scowl=0.9, **skin)
    m.gash([place((9.8, 3.4, 4.6)), place((10.2, 3.9, 0.8)), place((9.4, 4.6, -5.2))], 0.45, 0.45, only="head")
    red = dict(colors="EMBERS", tint=(0.70, 0.56, 0.56))
    chance = random.Random(8)
    with worn(m, HEADGEAR):
        for i, (x, z) in enumerate(((7.4, 8.3), (5.0, 9.8), (2.2, 10.8), (-0.8, 11.1), (-3.8, 10.5), (-6.4, 9.0), (-8.6, 6.6))):
            for y in (-2.1, -0.7, 0.7, 2.1):
                q = lambda a, b, c: place((x + a, y * b + 0.2 * math.sin(i * 2 + y), z + c))
                lock(m, [q(1.6, 1, -1.2), q(-0.6, 1.0, 2.6), q(-4.6, 0.8, 3.0 - 0.3 * i), q(-9.0, 0.5, -0.4 - 0.5 * i)], 1.55 * chance.uniform(0.85, 1.15), "locks", "head", i * 7 + int(y * 3), 0.5, 0.8, **red)
    braid(m, [place((-9.0, 0, 3.0)), place((-13.0, 0, -4)), place((-16.0, 0, -14)), place((-19.5, 0, -28))], 3.6, "locks", along(["head", "braid1", "braid2"], [139, 132, 117]), 2.6, **red)
    rim(m, ring_on(place((-16.0, 0, -14)), place((-17.0, 0, -18)), 0.5, 2.6, 12), 0.8, "braid2", "plate", closed=True, colors="BRASSES", rust=0.05)
    for layer, (number, out, long, wide) in enumerate(((15, 0.3, 1.0, 2.3), (14, 1.7, 0.86, 2.15), (11, 2.8, 0.62, 1.9))):
        for i in range(number):
            u = -1 + 2 * (i + 0.5 * (layer % 2)) / (number - 1 + layer % 2)
            w, side = abs(u), math.copysign(1, u)
            root = (8.9 - 9.0 * w ** 1.9 + out * 0.8, side * 6.9 * math.sin(w * math.pi / 2) ** 0.9, -10.6 + 6.2 * w ** 2.0 + 0.6 * layer)
            fall = (19.5 - 9.0 * w ** 1.3) * long * chance.uniform(0.88, 1.12)
            mid = (root[0] + 1.8 + out, root[1] * 1.14, root[2] - fall * 0.35)
            low = (10.6 - 2.5 * w + out * 0.5, root[1] * 0.78, root[2] - fall * 0.75)
            tip = (10.0 - 2.0 * w, root[1] * 0.42 + chance.uniform(-0.6, 0.6), root[2] - fall)
            lock(m, [place(p) for p in (root, mid, low, tip)], wide * chance.uniform(0.85, 1.15), "locks", "head", layer * 40 + i, 0.55, 0.7, **red)
    for side in (1, -1):
        g = lambda x, y, z: place((x, y * side, z))
        braid(m, [g(10.8, 2.6, -13), g(12.4, 3.0, -18), g(11.8, 2.8, -25)], 2.0, "locks", "head", 1.8, **red)
        rim(m, ring_on(g(12.2, 3.0, -20.5), g(12.1, 3.0, -22), 0.5, 1.45, 10), 0.55, "head", "plate", closed=True, colors="BRASSES", rust=0.05, share=0.6)
        for k, (drop, y) in enumerate(((0, 5.0), (1.4, 6.0))):
            lock(m, [g(11.6, 0.3, -7.5 - 0.3 * k), g(11.3, 2.4, -8.2 - 0.4 * k), g(10.2, 4.4, -10.8 - drop), g(9.9, y, -16.0 - drop)], 1.35, "locks", "head", 90 + k, 0.3, 0.75, **red)
        for k in range(3):
            lock(m, [g(9.9, 1.0 + 1.6 * k, 0.2 + 0.35 * k), g(10.1, 2.0 + 1.6 * k, 1.0 + 0.3 * k), g(8.9 - 0.8 * k, 3.6 + 1.5 * k, 1.3 + 0.1 * k)], 0.72, "locks", "head", 95 + k, 0.0, 0.7, **red)
        lock(m, [g(0.6, 7.6, -1.0), g(1.4, 7.8, -4.0), g(2.4, 7.2, -8.0)], 1.3, "locks", "head", 99, 0.2, 0.5, **red)

    m.blood((16, -7, 92), 12, 0.85)
    m.blood((13, 3, 113), 8, 0.7)
    m.blood((19, 3, 34), 15, 0.8)
    m.blood((-2, -30, 102), 9, 0.7)
    m.blood((18, 39, 61), 7, 0.6)
    m.blood((18, -39, 61), 8.5, 0.7)
    m.blood(place((9, -5, 3)), 6, 0.75)
    m.mud = 14


# The guardian

def over_plate(plate, middle, half, top, low, out, seed, deep=0.5, columns=24, rows=16, wide=0.0):
    """Cloth that lies on a breastplate, drawn together at the belt. middle and half in degrees."""
    fold, grid = pleats(5, seed, 0.5), []
    for i in range(rows):
        t, line = i / (rows - 1), []
        z = top + (low - top) * t
        for j in range(columns + 1):
            u = 2 * j / columns - 1
            a = middle + u * (half + wide * (1 - t))
            lie = out + deep * (0.2 + 0.8 * t) * fold(u * 2.4) + 0.5 * abs(u) ** 6 * math.sin(z * 0.6 + seed)
            line.append(on_body(plate, a, z + 1.2 * math.sin(u * 3) * t, lie))
        grid.append(line)
    return sheet(grid, lambda i, j: 1.0 + (0.6 if j in (0, columns) or i == 0 else 0))


def guardian(m):
    """The last door of a house that has no walls any more. Nobody has seen him without the helm, he least of all."""
    skeleton(m, bar_left=(0.0, 0.0, 1.0), hip=(0, 9.5, 70), knee=(4, 11.5, 39.5), ankle=(-1, 12.5, 8), shoulder=(0, 20, 114), elbow=(-3, 29.5, 88.5), hand=(15, 35, 65), neck=119)
    looked_at(m)
    m.elbows = (-0.8, 0.44, -0.40)
    for name, at, parent in (("front1", (16, 0, 72), "hips"), ("front2", (18, 0, 48), "front1"), ("back1", (-14, 0, 72), "hips"), ("back2", (-18, 0, 48), "back1"), ("keys", (4, -17, 70), "hips")):
        m.bone(name, at, parent)
    m.chain(["front1", "front2"], (20, 0, 22), 0.35, 0.9)
    m.chain(["back1", "back2"], (-22, 0, 20), 0.25, 0.9, behind=4)
    m.chain(["keys"], (4, -18.5, 48), 0.3, 0.6)
    steel, brass = dict(colors="STEELS", rust=0.34), dict(colors="BRASSES", rust=0.14)

    for side, s in sides():
        f = mirrored(side)
        trousers(m, side, "mail", (10.0, 8.6, 6.2, 5.8), 22, 3, 0.2, share=0.5)
        thigh = [(3.4, side * 11.2, 46, 7.6, 7.4), (2.4, side * 10.9, 54, 8.8, 8.3), (1.4, side * 10.4, 62, 9.7, 9.0), (0.8, side * 10.0, 67, 9.9, 9.2)]
        shell(m, thigh, 46, 67, -125, 125, f"leg_{s}", "plate", thick=1.1, out=0.6, ridge=1.2, rows=9, columns=24, **steel)
        for z in (46.5, 57):
            rim(m, [on_body(thigh, a, z, 1.0) for a in range(-125, 126, 18)], 0.65, f"leg_{s}", "plate", **(brass if z < 50 else steel))
        # The knee: a cup, two plates that let it bend, and a wing on the outside
        for z, r, x in ((44.0, 6.9, 4.2), (35.6, 6.9, 3.4)):
            m.add(ball(r, r * 0.98, 4.0, 18, 9), "plate", f(x, 11.5, z), bone=f"leg_{s}" if z > 40 else f"shin_{s}", sub=1, share=0.7, **steel)
        m.add(ball(7.4, 7.0, 6.2, 20, 13), "plate", f(5.2, 11.5, 39.8), bone=f"shin_{s}", sub=1, **steel)
        put(m, [f(11.6, 11.5, 45), f(13.2, 11.5, 40), f(11.0, 11.5, 34.6)], [0.4, 1.1, 0.4], "plate", f"shin_{s}", count=8, sides=7, sub=1, **brass)
        fan = [[f(4.5 + r * math.cos(a) * 1.1, 18.0 + 1.6 * r / 6.5, 39.8 + r * math.sin(a)) for a in (math.radians(d) for d in range(-180, 181, 24))] for r in (1.0, 3.4, 5.6)]
        m.add(sheet(fan, 1.0), "plate", bone=f"shin_{s}", sub=1, share=0.6, **brass)
        calf = [(-0.8, side * 12.5, 8, 5.8, 5.6), (-0.8, side * 12.3, 14, 5.9, 5.7), (0.2, side * 12.0, 24, 7.6, 7.2), (1.6, side * 11.8, 31, 7.5, 7.2), (2.4, side * 11.7, 35, 7.0, 6.8)]
        m.add(loft(calf, 22), "plate", bone=f"shin_{s}", sub=1, **steel)
        put(m, [on_body(calf, 0, z, 0.3) for z in (34, 28, 20, 12)], [0.4, 1.0, 0.9, 0.5], "plate", f"shin_{s}", count=10, sides=6, sub=0, **steel)
        for z in (10, 33.6):
            rim(m, [on_body(calf, a, z, 0.5) for a in range(0, 360, 20)], 0.7, f"shin_{s}", "plate", closed=True, **brass)
        for z in (15, 26):
            strap(m, f(-0.4, 12.2, z + 2), f(-0.4, 12.2, z - 2), 0.5, float(np.interp(z, [14, 24], [6.3, 8.1])), f"shin_{s}", side, 0.9, tint=(0.62, 0.56, 0.56))
        # Shoes of five plates and a point
        for k, (x, z, r, high) in enumerate(((-4.5, 4.4, 5.0, 4.6), (0.0, 5.0, 5.3, 4.9), (4.4, 4.5, 5.0, 4.0), (8.4, 3.9, 4.6, 3.3), (12.2, 3.3, 3.9, 2.7))):
            m.add(([(a, b, max(c, -2.6)) for a, b, c in ball(4.0, r, high, 18, 11)[0]], ball(4.0, r, high, 18, 11)[1]), "plate", f(x, 12.5 + 0.09 * (x + 4), z), (0, 10, 0), bone=f"foot_{s}", sub=1, share=0.7, **steel)
        put(m, [f(12.5, 14, 2.8), f(16, 14.1, 2.5), f(19.5, 14.0, 3.4)], [3.0, 1.9, 0.2], "plate", f"foot_{s}", count=7, sides=9, sub=1, **steel)
        sole(m, [(x, side * (12.5 + y)) for x, y in ((-9, 0), (-7.5, 3.4), (0, 4.4), (8, 5.4), (14, 4.2), (17, 1.6), (14, -1.6), (7, -3.6), (0, -4.0), (-7.5, -3.2))], 0, 1.9, "cured", f"foot_{s}", colors="STRAPS", tint=(0.4, 0.37, 0.37))

    spine = along(["hips", "body"], [66, 82])
    trunk = [(0, 0, 62, 10.6, 13.5), (0, 0, 70, 11.6, 14.4), (0, 0, 80, 11.0, 13.6), (0, 0, 92, 12.0, 16.0), (0, 0, 104, 12.4, 18.0), (-1, 0, 112, 10.2, 16.4), (-1, 0, 118, 7.6, 8.8), (-1, 0, 120, 0, 0)]
    m.add(loft(trunk, 24), "mail", bone=spine, sub=1, share=0.5)
    plate = [(0.4, 0, 76, 12.4, 15.2), (0.8, 0, 84, 13.6, 16.6), (2.0, 0, 95, 16.4, 19.6), (1.9, 0, 104, 16.4, 20.2), (0.2, 0, 112, 12.8, 17.6), (-0.4, 0, 117, 9.8, 11.4)]
    yellow = dict(colors="OCHRES", tint=(0.86, 0.80, 0.74))
    def keyhole(z, k=1.0):
        def inside(q):
            y, h = np.abs(q[:, 1]) / k, (q[:, 2] - z) / k
            return (np.hypot(y, h) < 4.4) | ((h < 0) & (h > -13) & (y < 1.4 - h * 0.21))
        return inside
    with worn(m, DRESS):
        m.add(drape([(0, 12.2, 15.0, 76), (0.4, 13.0, 16.4, 66), (0.8, 13.6, 17.2, 56), (1.0, 13.8, 17.4, 49)], 5, 9, 0.9, 54, 10, thick=1.0), "mail", bone=around_legs(70, 48, 0.75), sub=1, share=0.6)
        shell(m, plate, 76, 116.5, 0, 360, "body", "plate", ridge=2.2, rows=18, columns=53, thick=1.3, share=1.0, **steel)
        rim(m, [on_body(plate, a, 76.6, 0.8) for a in range(0, 360, 18)], 0.95, "body", "plate", closed=True, **brass)
        rim(m, [on_body(plate, a, 116.6, 0.5) for a in range(0, 360, 18)], 1.0, "body", "plate", closed=True, **brass)
        for side in (1, -1):
            for k in range(3):
                # Flutes that run from the belt to the arms
                put(m, [on_body(plate, side * (20 + 15 * k + t * (12 + 7 * k)), 80 + 26 * t, 0.5) for t in (0, 0.3, 0.6, 1)], [0.2, 0.7, 0.75, 0.2], "plate", "body", count=12, sides=6, sub=0, **steel)
            # Hoops round the hips, and a plate that hangs over the thigh
            for k, (z, r) in enumerate(((78, 0.0), (74, 1.1), (70, 2.1))):
                a0, a1 = math.radians(side * 90 - 62), math.radians(side * 90 + 62)
                m.add(skirt([(0.4, 13.0 + r, 16.0 + r, z), (0.5, 13.8 + r, 17.0 + r, z - 2.6), (0.5, 14.3 + r, 17.6 + r, z - 5)], 1, 0, 22, 0.0, a0, a1, 1.1), "plate", bone=spine, sub=1, share=0.7, **steel)
                rim(m, [(0.5 + (14.5 + r) * math.cos(a), (17.9 + r) * math.sin(a), z - 5) for a in np.linspace(a0, a1, 12)], 0.6, spine, "plate", **(brass if k == 2 else steel))
            hang = around_legs(72, 50, 0.6)
            points = [[(0.6 + (18.2 + 3.0 * t) * math.cos(a), (21.0 + 3.8 * t) * math.sin(a), 67 - 15 * t * (1 - 0.35 * (abs(u) ** 2.2))) for u in np.linspace(-1, 1, 11) for a in [math.radians(side * 90 - side * 20 + 30 * u)]] for t in (0, 0.33, 0.66, 1)]
            m.add(sheet(points, 1.3), "plate", bone=hang, sub=1, share=0.9, **steel)
            rim(m, points[-1], 0.75, hang, "plate", **brass)
            for x in (3, 7):
                p = points[0][x]
                put(m, [(p[0] * 1.02, p[1] * 1.02, 70.5), (p[0] * 1.05, p[1] * 1.05, 65)], [1.0, 1.0], "cured", hang, count=4, sides=6, flat=0.4, sub=0, colors="STRAPS", tint=(0.6, 0.55, 0.55))

        # The tabard, with the black keyhole of the house, in front and behind
        for middle, mark, seed in ((0, 101, 3), (180, 103, 8)):
            m.add(over_plate(plate, middle, 30, 115.5, 75, 2.4 if middle == 0 else 1.6, seed, 0.7, wide=8), "wool", bone="body", sub=1, pattern=keyhole(mark), second="PITCH", lift=(92, 114, 0.10), share=1.3, **yellow)
        for name, sign, seed in (("front", 1, 5), ("back", -1, 6)):
            low = 20 if sign > 0 else 12
            bone = along(["hips", f"{name}1", f"{name}2"], [76, 62, 40])
            m.add(panel([(sign * 15.6, 0, 8.6, 75.5), (sign * 18.6, 0, 10.4, 64), (sign * 20.6, 0, 12.0, 46), (sign * (21.4 if sign > 0 else 23), 0, 12.4, low)], seed, 4, 2.1, 34, 20, tear=11, way=sign, curl=0.10), "wool", bone=bone, sub=1, share=1.5, fade=(54, 16),
                  pattern=lambda q: np.abs(np.abs(q[:, 1]) - 8.8) < 0.9, second="PITCH", **yellow)
        ring = [on_body(plate, a, 75.5 - 1.5 * math.cos(math.radians(a)), 0) for a in range(0, 361, 15)]
        m.add(sheet([[(x + (3.3 + k) * math.cos(math.radians(i * 15)), y + (3.0 + k) * math.sin(math.radians(i * 15)), z + h) for i, (x, y, z) in enumerate(ring)] for h, k in ((2.3, -0.3), (0.9, 0.2), (-0.9, 0.2), (-2.3, -0.3))], 1.1), "cured", bone="hips", sub=1, colors="STRAPS", tint=(0.62, 0.56, 0.56))
        rivets(m, [(x + 4.2 * math.cos(math.radians(i * 15)), y + 3.9 * math.sin(math.radians(i * 15)), z) for i, (x, y, z) in enumerate(ring[:-1]) if i % 2], 0.7, "hips", colors="BRASSES")
        m.add(moved(frame_at((17.2, 0, 74), (1, 0, 0), (0, 0, 1), 1.0), box(1.6, 7.6, 7.0, 0.3)), "plate", bone="hips", sub=0, bevel=0.5, **brass)
        m.add(moved(frame_at((17.9, 0, 74), (1, 0, 0), (0, 0, 1), 1.0), box(1.5, 4.4, 3.8, 0.3)), "void", bone="hips", sub=0, bevel=0.3, share=0.4)
        put(m, [(18.2, 2.0, 74), (19.0, 6.0, 72), (19.6, 6.8, 62), (20.4, 6.6, 52)], [1.5, 1.6, 1.6, 1.1], "cured", along(["hips", "front1"], [74, 62]), count=12, sides=7, flat=0.3, sub=0, colors="STRAPS", tint=(0.62, 0.56, 0.56))
        # Keys to doors that burned
        rim(m, [(4 + 4.2 * math.cos(a), -19.6, 66 + 4.2 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.6, "keys", "plate", closed=True, **brass)
        for i, (x, lean) in enumerate(((1, -3), (4, 0), (7, 3))):
            look = brass if i == 1 else dict(steel, rust=0.7)
            put(m, [(x, -20 - i * 0.4, 62.5), (x + lean, -20.8 - i * 0.4, 49 + abs(lean))], [0.75, 0.7], "plate", "keys", count=4, sides=7, sub=0, **look)
            for dz in (0.4, 3.0):
                m.add(box(3.6, 0.9, 1.5, 0.2), "plate", (x + lean + 1.9, -20.8 - i * 0.4, 50 + abs(lean) + dz), bone="keys", sub=0, bevel=0.2, share=0.4, **look)
            rim(m, [(x + 1.9 * math.cos(a), -20 - i * 0.4, 63.5 + 1.9 * math.sin(a)) for a in (math.tau * k / 8 for k in range(8))], 0.5, "keys", "plate", closed=True, share=0.5, **look)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way = unit(b - a)
        shape, path = tube([f(0, 15, 114.5), f(0, 20, 112), f(-1.5, 25, 100), tuple(a), tuple(a + (b - a) * 0.8)], [6.6, 6.6, 5.6, 5.2, 4.2], crumple([(0.66, 0.1, 0.3)], 3, 0.15, 3.0), rows=26, columns=20)
        m.add(shape, "mail", bone=arm_bones(m, s), path=path, sub=1, share=0.5)
        put(m, [f(-1.3, 24.8, 101), f(-2.0, 26.8, 96), f(-2.6, 28.2, 92.5)], [6.6, 6.5, 6.0], "plate", f"arm_{s}", count=6, sides=18, sub=1, **steel)
        rim(m, ring_on(f(-2.0, 26.8, 96), f(-2.6, 28.2, 92.5), 1.0, 6.3, 16), 0.6, f"arm_{s}", "plate", closed=True, **steel)
        # Elbow, with a fan that catches blades
        m.add(ball(6.3, 6.1, 5.8, 18, 12), "plate", tuple(a + (-0.4, side * 0.3, 0)), bone=f"fore_{s}", sub=1, share=0.8, **steel)
        place = frame_at(tuple(a + (-0.6, side * 5.6, 0)), (0.1, side, 0.15), (0, 0, 1), 1.0)
        m.add(sheet([[place((0.9 * (r / 6) ** 2, r * 0.9 * math.cos(c), r * math.sin(c) * (1.15 if math.sin(c) > 0 else 1))) for c in (math.tau * k / 16 for k in range(17))] for r in (0.8, 3.4, 6.2)], 0.9), "plate", bone=f"fore_{s}", sub=1, share=0.7, **brass)
        put(m, [tuple(a + way * 5), tuple(a + way * 12), tuple(a + way * 20)], [5.6, 5.5, 4.3], "plate", f"fore_{s}", count=10, sides=18, sub=1, **steel)
        # The gauntlet: a wide cuff, and fingers in iron
        shape, path = tube([tuple(a + way * 14.5), tuple(a + way * 18), tuple(a + way * 23)], [7.4, 6.2, 4.5], None, rows=8, columns=20, thick=1.0)
        m.add(shape, "plate", bone=f"fore_{s}", path=path, sub=1, share=0.8, **steel)
        rim(m, ring_on(tuple(a + way * 14.5), tuple(a + way * 18), 0.0, 7.5, 18), 0.7, f"fore_{s}", "plate", closed=True, **brass)
        grip(m, side, "plate", 1.2, nails=False, bar="z" if side > 0 else "x", **steel)
        with worn(m, DRESS):
            big = 13.4 if side > 0 else 12.4
            plates(m, side, 4, big, (-0.4, 21.5, 115), (-0.3, 2.0, -4.9), 14, 0.84, flute=0.07, **steel)
            rim(m, [f(-0.4 + big * 1.08 * math.cos(c), 21.5 + big * 1.05 * math.sin(c) * math.cos(0.244), 115 - big * 1.05 * math.sin(c) * math.sin(0.244)) for c in (math.tau * k / 24 for k in range(24))], 0.95, f"arm_{s}", "plate", closed=True, **brass)
            # A round plate before the armpit
            place = frame_at(f(13.2, 17.0, 106), (1, side * 0.35, 0.05), (0, 0, 1), 1.0)
            m.add(moved(place, ball(1.3, 5.0, 5.0, 20, 9)), "plate", bone=yoke(12, 24, 0.5), sub=1, share=0.8, **steel)
            rim(m, [place((0.3, 5.0 * math.cos(c), 5.0 * math.sin(c))) for c in (math.tau * k / 18 for k in range(18))], 0.6, yoke(12, 24, 0.5), "plate", closed=True, share=0.7, **brass)
            m.add(moved(place, ([(x + 1.2, y, z) for x, y, z in ball(1.0, 1.5, 1.5, 12, 8)[0]], ball(1.0, 1.5, 1.5, 12, 8)[1])), "plate", bone=yoke(12, 24, 0.5), sub=1, share=0.5, **brass)
    with worn(m, DRESS):
        # A wall on the left shoulder, against blows at the neck
        wall = [[(-0.5 + (11.0 + k) * math.cos(a), 15.5 + (3.4 + k) * math.sin(a), z) for a in (math.radians(d) for d in range(-8, 189, 14))] for z, k in ((119, 0), (123.5, 0.3), (127.5, 1.0), (129.5, 1.9))]
        m.add(sheet(wall, 1.3), "plate", bone="arm_l", sub=1, **steel)
        rim(m, wall[-1], 0.75, "arm_l", "plate", **brass)
        # Two who were not good enough with a bow
        for at, way, bone in (((-6, -25, 121), (-0.45, -0.35, 0.82), "arm_r"), ((-15.5, 8, 104), (-0.86, 0.2, 0.47), "body")):
            at, way = np.array(at, float), unit(np.array(way, float))
            put(m, [tuple(at - way * 3), tuple(at + way * 9), tuple(at + way * 15)], [0.55, 0.55, 0.5], "wood", bone, count=6, sides=6, sub=0, share=0.6)
            for c in range(3):
                v = unit(np.cross(way, (math.cos(c * 2.1), math.sin(c * 2.1), 0.3)))
                m.add(sheet([[tuple(at + way * (9.5 + k) + v * w) for k in (0, 2.5, 5.5)] for w in (0.3, 1.9)], 0.35), "cloth", bone=bone, sub=0, colors="CRIMSONS", share=0.4)

    # The helm: a bell of iron, a cross to look through and a broken sun behind it
    m.add(loft([(-1, 0, 112, 11.5, 14), (0, 0, 117, 10.4, 11.6), (1, 0, 122, 9.0, 8.6), (1, 0, 125, 0, 0)], 20), "mail", bone=along(["body", "head"], [113, 121]), sub=1, share=0.5)
    helm = [(2.0, 0, 119.5, 10.2, 8.8), (2.2, 0, 124, 11.2, 9.4), (1.7, 0, 130, 11.7, 10.0), (1.1, 0, 137, 11.6, 10.2), (0.5, 0, 142.5, 10.0, 8.9), (-0.1, 0, 147, 6.4, 5.8), (-0.2, 0, 149.6, 2.4, 2.2), (-0.2, 0, 150, 0, 0)]
    m.add(loft(helm, 28), "plate", bone="head", sub=2, share=1.5, fuse=None, **steel)
    for z, out in ((119.8, 0.5), (135.8, 0.35)):
        rim(m, [on_body(helm, a, z - (2.0 * max(0, math.cos(math.radians(a))) ** 3 if z < 125 else 0), out) for a in range(-180, 180, 15)], 0.85, "head", "plate", closed=True, **(brass if z < 125 else steel))
    put(m, [on_body(helm, 0, z, 0.7) for z in (118.2, 123, 128.6)], [1.3, 1.15, 1.1], "plate", "head", count=10, sides=8, sub=1, **brass)
    put(m, [on_body(helm, 0, z, 0.6) for z in (135.2, 139, 143, 147)], [1.1, 1.2, 1.2, 0.9], "plate", "head", count=12, sides=8, sub=1, **brass)
    for side in (1, -1):
        for dz, lean in ((2.1, 0.7), (-2.0, -0.2)):
            put(m, [on_body(helm, side * a, 132.0 + dz + lean * (a / 60), 0.5) for a in (3, 22, 42, 60)], [0.9, 1.05, 1.0, 0.6], "plate", "head", count=12, sides=7, sub=1, **brass)
        put(m, [on_body(helm, side * a, 132.0 + 0.3 * a / 60, 0.15) for a in (5, 22, 38, 52)], [0.9, 1.45, 1.45, 0.6], "void", "head", count=10, sides=8, sub=0, dull=1)
        put(m, [on_body(helm, side * a, 132.0, 0.75) for a in (9, 18, 27, 36)], [0.3, 0.85, 0.8, 0.2], "eye", "head", count=8, sides=7, sub=0, color=AMBER, glow=0.9, share=0.7)
        for k in range(8):
            x, y, z = on_body(helm, side * (16 + 9 * (k % 4) + 4.5 * (k // 4)), 126.8 - 2.9 * (k // 4), 0.0)
            put(m, [(x * 0.99, y * 0.99, z + 0.9), (x * 1.01 + 0.1, y * 1.01, z - 0.9)], [0.5, 0.5], "void", "head", count=3, sides=6, sub=0, dull=1, share=0.4)
        rivets(m, [on_body(helm, side * a, 137.6, 0.4) for a in (20, 50, 80, 110, 140, 168)], 0.6, "head", **brass)
    with worn(m, HEADGEAR):
        arc = lambda d, r: (-3.0 - 0.10 * (r - 10), r * 0.98 * math.sin(math.radians(d)), 134.0 + r * 1.08 * math.cos(math.radians(d)))
        m.add(sheet([[arc(d, r) for d in range(-104, 105, 13)] for r in (10.0, 11.6, 13.2)], 1.3), "plate", bone="head", sub=1, share=0.9, **brass)
        rim(m, [arc(d, 13.4) for d in range(-104, 105, 13)], 0.6, "head", "plate", **brass)
        for i in range(13):
            d = -102 + i * 17
            long = 2.5 if i == 3 else 5.0 if i == 9 else (11.0 if i % 2 == 0 else 7.0)
            put(m, [arc(d, 12.6), arc(d, 12.6 + long * 0.5), arc(d, 12.6 + long)], [1.75, 1.15, 0.8 if long < 6 else 0.08], "plate", "head", count=7, sides=8, sub=1, flat=0.6, share=0.8, **brass)

    m.blood((21, 5, 82), 13, 0.8)
    m.blood((22, -4, 32), 17, 0.85)
    m.blood((16, -36, 63), 8, 0.6)
    m.blood((-23, 5, 30), 14, 0.7)
    m.blood((9, -14, 127), 7, 0.75)
    m.blood((6, 12, 20), 12, 0.7)
    m.mud = 9


# The assassin

def assassin(m):
    """Paid by the head, keeps the smaller parts. The mask is from the first one: a doctor."""
    skeleton(m, hip=(0, 7.5, 72), knee=(3.5, 8.8, 41), ankle=(-1, 9.5, 8), shoulder=(0, 14.5, 110.5), elbow=(-3.5, 22.5, 88), hand=(13, 28, 66), neck=117)
    looked_at(m)
    for name, at, parent in (("scarf1", (-9, 3, 117), "body"), ("scarf2", (-19, 5, 106), "scarf1"), ("scarf3", (-28, 7, 91), "scarf2"), ("tail1", (-9, 0, 77), "hips"), ("tail2", (-14, 0, 52), "tail1"), ("hood1", (-9, 0, 142), "head")):
        m.bone(name, at, parent)
    m.chain(["scarf1", "scarf2", "scarf3"], (-36, 9, 72), 0.10, 1.1, behind=6)
    m.chain(["tail1", "tail2"], (-19, 0, 28), 0.25, 0.9, behind=5)
    m.chain(["hood1"], (-19, 0, 132), 0.5, 0.5)
    dark = dict(colors="LEATHERS", tint=(0.50, 0.55, 0.60))
    moss, green = dict(colors="MOSSES", tint=(0.80, 0.92, 0.84)), dict(colors="VERDIGRIS", tint=(0.72, 0.78, 0.74))
    strapped = dict(colors="STRAPS", tint=(0.66, 0.58, 0.54))

    for side, s in sides():
        f = mirrored(side)
        trousers(m, side, "wool", (7.9, 6.7, 5.0, 5.0), 26, 4 + side, 0.9, colors="MOSSES", tint=(0.62, 0.60, 0.62))
        high_boot(m, side, 34, 0.90, 5.4, tint=(0.56, 0.58, 0.62), straps=2, seed=7 + side, mouth=1.06)
        wraps(m, f(2.0, 9.0, 31), f(-0.8, 9.4, 13), 5.9, 4.4, 5.5, f"shin_{s}", 0.7, colors="HEMPS", tint=(0.66, 0.74, 0.70), flat=0.55)
        m.add(ball(3.2, 4.3, 5.4, 16, 11), "cured", f(6.6, 8.8, 41.5), bone=f"shin_{s}", sub=1, colors="LEATHERS", tint=(0.72, 0.70, 0.68))
        for z in (62, 57):
            strap(m, f(1.0, 8.2, z + 2), f(1.2, 8.2, z - 2), 0.5, 7.6 - 0.05 * (62 - z), f"leg_{s}", side, 0.9, tint=(0.66, 0.58, 0.54))
        # Knives on both thighs
        put(m, [f(3, 15.8, 66), f(3.6, 15.8, 56), f(4.0, 15.2, 48)], [1.5, 1.4, 0.5], "cured", f"leg_{s}", count=7, sides=8, flat=0.6, sub=1, **strapped)
        put(m, [f(3, 15.9, 66), f(2.6, 16.1, 73)], [0.85, 1.0], "wood", f"leg_{s}", count=4, sides=8, sub=1)
        put(m, [f(0.6, 15.9, 66.6), f(5.4, 15.9, 66.6)], [0.7, 0.7], "plate", f"leg_{s}", count=3, sides=6, sub=0, colors="BRASSES", rust=0.1)

    spine = along(["hips", "body"], [68, 84])
    trunk = [(0, 0, 63, 8.8, 11.0), (0, 0, 71, 9.6, 11.8), (0.3, 0, 81, 8.0, 9.8), (0.5, 0, 92, 9.4, 11.8), (0.3, 0, 102, 10.0, 13.4), (-1, 0, 108.5, 8.2, 12.0), (-1, 0, 114, 5.6, 6.4), (-0.5, 0, 118, 0, 0)]
    m.add(loft(trunk, 22), "wool", bone=spine, sub=2, share=0.6, colors="MOSSES", tint=(0.62, 0.60, 0.62))
    with worn(m, DRESS):
        # A jerkin of leather strips, each over the next, laced in front
        for i, (low, high, out) in enumerate(((76, 84.5, 1.5), (81.5, 90.5, 1.5), (87.5, 96.5, 1.6), (93.5, 103, 1.7), (100, 110, 1.6))):
            grid = [[on_body(trunk, a, z + (1.6 * abs(math.sin(math.radians(a * 3))) if k == 0 else 0), out + (1.0 if k < 2 else 0.1)) for a in range(7, 354, 10)] for k, z in enumerate((low, low + 2.2, (low + high) / 2, high))]
            m.add(sheet(grid, 1.0), "cured", bone=spine, sub=1, share=0.9, **{**dark, "tint": (0.56 + 0.04 * i, 0.62 + 0.045 * i, 0.66 + 0.045 * i)})
            rivets(m, [on_body(trunk, a, low + 3.0, out + 1.5) for a in (16, 46, 76, 106, 254, 284, 314, 344)], 0.55, spine, colors="BRASSES")
            put(m, [on_body(trunk, a, low + 4, out + 1.0) for a in (-9, 0, 9)], [0.4] * 3, "rope", spine, count=5, sides=5, sub=0, thick=0.5, share=0.4)
        # A sash, belts, pouches
        m.add(drape([(0.2, 10.2, 12.2, 85), (0.2, 10.9, 12.8, 80), (0.2, 11.0, 13.2, 74.5)], 9, 7, 0.5, 60, 9, early=1.0, lean=2.6, sharp=0.9), "wool", bone=spine, sub=1, share=0.8, **green)
        for dz, lean, out in ((76.5, 2.2, 1.9), (72.0, -3.2, 3.0)):
            ring = [on_body(trunk, a, dz + lean * math.sin(math.radians(a)), 0) for a in range(0, 361, 15)]
            m.add(sheet([[(x + (out + k) * math.cos(math.radians(i * 15)), y + (out + k) * math.sin(math.radians(i * 15)), z + h) for i, (x, y, z) in enumerate(ring)] for h, k in ((1.5, -0.2), (0.5, 0.2), (-0.5, 0.2), (-1.5, -0.2))], 1.0), "cured", bone="hips", sub=1, **strapped)
        m.add(moved(frame_at((12.4, 0, 76.4), (1, 0, 0), (0, 0, 1), 1.0), box(1.2, 5.0, 5.0, 0.3)), "plate", bone="hips", sub=0, bevel=0.4, colors="BRASSES", rust=0.1)
        for a in (48, 78, 116, 244):
            x, y, z = on_body(trunk, a, 69 - 3.2 * math.sin(math.radians(a)), 4.4)
            m.add(box(4.4, 5.6, 6.4, 0.35), "cured", (x, y, z), (0, 0, a), bone="hips", sub=1, share=0.8, **strapped)
            m.add(box(4.8, 6.0, 2.4, 0.35), "cured", (x, y, z + 2.4), (0, 0, a), bone="hips", sub=1, share=0.6, **dark)
        # What is left of the others: a skull, fingers on a string
        little_skull(m, (10.8, -9.6, 67), (0.8, -0.6, -0.1), (0, 0, 1), 3.3, "hips", "trophy")
        for i in range(6):
            x, y, z = on_body(trunk, -56 - i * 13, 70.5 - 0.8 * math.sin(i), 4.6)
            put(m, [(x, y, z), (x * 1.02, y * 1.04, z - 2.8), (x * 1.05, y * 1.02, z - 6.0)], [0.85, 0.95, 0.55], "living", "hips", count=7, sides=7, sub=1, colors=("LIVID", "SALLOW")[i % 2], share=0.5)
        # Tails of a coat, torn by many fences
        tails = along(["hips", "tail1", "tail2"], [78, 62, 40])
        legs = skirt_bones(m.joints)
        def hem(p):
            back = 0.5 * smooth_step(0, -9, p[0])
            return share(*[(b, w * (1 - back)) for b, w in legs(p)], *[(b, w * back) for b, w in tails(p)])
        m.add(drape([(0.1, 10.2, 12.2, 79), (-0.4, 12.0, 14.2, 68), (-1.6, 14.0, 16.2, 52), (-3.6, 16.6, 18.0, 32)], 7, 9, 2.6, 66, 16, math.radians(58), math.radians(302), gathers=20, gather=0.6, tear=12, thick=1.2), "wool", bone=hem, sub=1, share=1.2, fade=(56, 24), **moss)
        # Two straps over the chest, with what he throws
        for side in (1, -1):
            line = [on_body(trunk, side * a, z, 3.2) for a, z in ((-140, 84), (-96, 80), (-52, 84), (-16, 92), (16, 100), (44, 107))]
            put(m, [*line, (-1, side * 10.8, 114.0), *[on_body(trunk, side * a, z, 3.0) for a, z in ((142, 107), (170, 98), (198, 90), (212, 84))]], [1.7] * 3, "cured", spine, count=36, sides=6, flat=0.4, sub=0, **strapped)
        for i in range(5):
            t = i / 4
            a, z = -46 + 66 * t, 84.5 + 17.5 * t
            at, way = np.array(on_body(trunk, a, z, 4.9)), unit(np.array((0.0, 0.35, 0.9)))
            put(m, [tuple(at - way * 6.5), tuple(at - way * 2.5), tuple(at + way * 1.0)], [0.12, 1.5, 1.2], "plate", spine, count=6, sides=6, flat=0.35, sub=0, colors="STEELS", rust=0.1, share=0.8)
            put(m, [tuple(at + way * 1.0), tuple(at + way * 4.6)], [0.65, 0.75], "cured", spine, count=4, sides=7, sub=0, share=0.5, **strapped)
            m.add(ball(1.0, 1.0, 1.0, 8, 6), "plate", tuple(at + way * 5.2), bone=spine, sub=0, colors="BRASSES", rust=0.05, share=0.4)

    for side, s in sides():
        f = mirrored(side)
        a, b = np.array(f(*m.joints["elbow"])), np.array(f(*m.joints["hand"]))
        way = unit(b - a)
        with worn(m, DRESS):
            shape, path = tube([f(-0.8, 9.5, 111), f(-0.2, 14.6, 110), f(-1.8, 18.6, 99), tuple(a), tuple(a + way * 9)], [4.8, 5.5, 4.6, 4.3, 4.6], crumple([(0.72, 0.14, 0.9), (0.25, 0.12, 0.4)], 21 + side, 0.35, 2.9), rows=34, columns=20, thick=1.1)
            m.add(shape, "wool", bone=arm_bones(m, s), path=path, sub=1, **moss)
        shape, path = tube([tuple(a - way * 3), tuple(a + way * 10), tuple(a + way * 23)], [3.7, 3.4, 2.6], crumple([(0.2, 0.2, 0.3)], 5, 0.2, 2.4), rows=16, columns=16)
        m.add(shape, "wool", bone=f"fore_{s}", path=path, sub=1, share=0.5, colors="MOSSES", tint=(0.62, 0.60, 0.62))
        put(m, [tuple(a + way * 6.5), tuple(a + way * 12), tuple(a + way * 21.5)], [4.9, 4.9, 3.5], "cured", f"fore_{s}", count=9, sides=16, sub=1, colors="LEATHERS", tint=(0.70, 0.66, 0.62))
        for t in (8, 13, 18.5):
            strap(m, tuple(a + way * (t - 1)), tuple(a + way * (t + 1)), 0.5, float(np.interp(t, [6, 12, 21], [5.1, 5.1, 3.9])), f"fore_{s}", side, 0.8, tint=(0.66, 0.58, 0.54))
        # A blade along the outside of each arm
        out = unit(np.array((0.1, side, 0.5)) - way * (way @ np.array((0.1, side, 0.5))))
        with worn(m, DRESS):
            put(m, [tuple(a + way * 20 + out * 4.4), tuple(a + way * 9 + out * 6.2), tuple(a - way * 3 + out * 7.4)], [0.5, 1.5, 0.08], "plate", f"fore_{s}", count=8, sides=6, flat=0.3, sub=0, colors="STEELS", rust=0.1, share=0.9)
        grip(m, side, "cured", 1.02, tight=0.55, colors="LEATHERS", tint=(0.52, 0.54, 0.58), nails=False)
        with worn(m, DRESS):
            for i in range(4 if side < 0 else 2):
                # Scales of hardened leather
                r, turn = 7.6 - i * 0.5, math.radians(18 + i * 8)
                spot = lambda p, q, c: f(-0.4 + p, 15.6 + i * 1.8 + q * math.cos(turn) + c * math.sin(turn), 111.2 - i * 4.0 - q * math.sin(turn) + c * math.cos(turn))
                grid = [[spot(r * (1 + 0.05 * (k == 4)) * math.sin(t) * math.cos(c), r * 0.95 * math.sin(t) * math.sin(c), r * 0.78 * math.cos(t) - 1.1 * abs(math.sin(4 * c)) * (k == 4)) for c in (math.tau * j / 24 for j in range(25))] for k, t in enumerate((0.15, 0.6, 1.0, 1.35, 1.6))]
                m.add(sheet(grid, 1.1), "cured", bone=f"arm_{s}", sub=1, share=0.9, colors="LEATHERS", tint=(0.62, 0.66, 0.68))
                rivets(m, [spot(r * 0.98 * math.cos(c), r * 0.94 * math.sin(c), 0.8) for c in (0.4, 1.2, 1.9, 2.7)], 0.5, f"arm_{s}", colors="BRASSES")

    # Cowl, a cape over the left shoulder only, a scarf with two long ends
    top = yoke(9, 20, 0.5)
    with worn(m, DRESS):
        m.add(drape([(-1, 7.8, 8.8, 117), (-1.2, 10.6, 14.2, 112.5), (-1.8, 12.6, 18.0, 105), (-2.4, 13.4, 19.0, 96), (-3.4, 14.4, 19.8, 80)], 13, 8, 2.2, 54, 16, math.radians(38), math.radians(205), early=0.1, tear=9, thick=1.3), "wool", bone=top, sub=1, lift=(84, 114, 0.10), share=1.1, **moss)
    coil = [(9.0, -3.6, 114.5), (10.4, 1.6, 113.6), (7.6, 7.6, 115), (-2, 9.8, 117), (-9, 2, 118), (-5, -9.4, 117), (4.4, -9.0, 115.6), (9.4, -2.6, 116.6), (8.8, 4.4, 117.2), (0, 8.8, 118.8), (-8, 0, 119.8)]
    put(m, coil, [2.2, 2.9, 2.8, 2.8, 3.0, 2.8, 2.6, 2.6, 2.5, 2.3, 2.0], "wool", "body", count=50, sides=11, sub=1, flat=0.8, share=1.2, **green)
    for k, (dy, long) in enumerate(((0, 1.0), (5.0, 0.78))):
        line = [(-8, 2 + dy * 0.5, 118), (-13, 3.5 + dy, 113), (-20.5, 5.5 + dy, 104), (-28, 7 + dy * 1.2, 91), (-36, 9 + dy * 1.3, 73)][: 5 if long == 1.0 else 4]
        grid = []
        for i, (x, y, z) in enumerate(path_points(line, 14)):
            t = i / 13
            w = float(np.interp(t, (0, 0.3, 0.7, 1), (2.4, 4.6, 5.2, 4.4)))
            grid.append([(x + 1.1 * (0.3 + t) * math.sin(u * 2.6 + t * 3 + k), y + u * w * 0.9, z + u * w * 0.45 + (3.2 * (j % 2) if i == 13 else 0)) for j, u in enumerate(np.linspace(-1, 1, 11))])
        m.add(sheet(grid, 1.0), "wool", bone=along(["body", "scarf1", "scarf2", "scarf3"], [-7, -13, -23, -31], 0), sub=1, share=1.5, **green)

    with worn(m, HEADGEAR):
        neck = along(["body", "head"], [111, 120])
        both_ = lambda p: along(["head", "hood1"], [-6, -12], 0)(p) if p[2] > 128 else neck(p)
        hooded = dict(colors="MOSSES", tint=(0.74, 0.92, 0.80), lift=(114, 144, 0.14), fuse="hood")
        rolled = cowl(m, [(-1.8, 14.2, 17.6, 107.5, 50), (-1.2, 12.0, 13.6, 112.5, 50), (-0.5, 9.6, 9.4, 117.5, 48), (0.4, 10.0, 8.8, 122, 44), (1.4, 12.0, 9.9, 129, 39), (1.5, 12.8, 10.2, 135, 32), (0.0, 11.6, 8.8, 140.5, 19), (-2.4, 8.0, 6.0, 144.6, 2)], "wool", both_, 44, 1.6, 9, 0.6, share=1.4, **hooded)
        put(m, [(-1, 0, 141.5), (-7, 0, 142.5), (-13, 0, 139.5), (-19, 0, 132)], [7.4, 5.2, 2.9, 0.3], "wool", both_, count=14, sides=14, sub=1, **hooded)
        # The brim is drawn forward into a point
        put(m, [(4, 0, 142.2), (10, 0, 141.0), (15.2, 0, 137.0)], [5.0, 3.1, 0.5], "wool", "head", count=10, sides=12, sub=1, flat=1.5, **hooded)
        put(m, rolled[1:-1], [0.9, 1.05, 1.05, 0.9], "wool", both_, count=46, sides=8, sub=1, share=1.0, **green)

    # The mask: a beak of bone and leather, with something for the smell in it
    skull = [(0.6, 0, 113, 4.6, 4.6), (0.9, 0, 118, 4.9, 4.9), (1.6, 0, 122, 6.6, 5.8), (1.0, 0, 127, 8.2, 7.0), (0.4, 0, 133, 9.0, 7.5), (-0.4, 0, 138, 8.2, 6.9), (-0.8, 0, 142, 4.4, 3.8), (-0.8, 0, 143, 0, 0)]
    m.add(loft(skull, 20), "wool", bone=along(["body", "head"], [113, 120]), sub=2, colors="SOOTS", tint=(0.7, 0.8, 0.8), share=0.8)
    bony = dict(colors="IVORIES", fuse="mask", sub=1)
    m.fine = {**getattr(m, "fine", {}), "mask": 0.6}
    m.add(ball(4.6, 6.9, 8.6, 18, 14), "bone", (5.6, 0, 129.6), bone="head", **{**bony, "sub": 2})
    put(m, [(8.0, 0, 128.6), (13.0, 0, 127.2), (18.4, 0, 123.6), (22.6, 0, 117.6), (24.0, 0, 113.0)], [5.0, 4.0, 2.7, 1.3, 0.15], "bone", "head", count=20, sides=14, flat=0.78, **bony)
    put(m, [(9.6, 0, 134.6), (13.6, 0, 131.0), (18.6, 0, 126.4), (22.6, 0, 120)], [0.6, 0.9, 0.8, 0.3], "bone", "head", count=12, sides=8, **bony)
    for side in (1, -1):
        f = mirrored(side)
        put(m, [f(9.8, 1.0, 134.6), f(9.6, 3.8, 135.4), f(6.6, 6.2, 134.2)], [0.9, 1.2, 0.7], "bone", "head", count=8, sides=8, **bony)
        out = unit(np.array((0.86, side * 0.50, 0.04)))
        place = frame_at(f(9.4, 3.9, 131.4), tuple(out), (0, 0, 1), 1.0)
        m.press(place((0.6, 0, 0)), 2.6, 1.7, tuple(-out), "mask")
        rim(m, [place((0.4, 2.15 * math.cos(c), 2.15 * math.sin(c))) for c in (math.tau * k / 16 for k in range(16))], 0.62, "head", "plate", closed=True, colors="BRASSES", rust=0.1)
        m.add(moved(place, ball(1.35, 1.8, 1.8, 16, 9)), "eye", bone="head", sub=1, color=VENOM, glow=0.9, share=0.9)
        put(m, [f(17.0, 2.0, 123.9), f(18.6, 1.7, 122.6)], [0.35, 0.3], "void", "head", count=4, sides=6, sub=0, dull=1, share=0.4)
        # Stitches along the beak, and the strap that holds it
        for k in range(6):
            t = k / 5
            x, z, y = 10.5 + 8.6 * t, 125.6 - 4.9 * t, 3.3 - 1.7 * t
            put(m, [f(x, y, z + 1.0), f(x + 0.1, y + 0.45, z), f(x, y - 0.2, z - 1.0)], [0.25] * 3, "rope", "head", count=5, sides=5, sub=0, thick=0.35, share=0.4)
    for z, lean in ((132, 1.5), (124.5, -3.0)):
        band(m, skull, [(a, z - lean * math.cos(math.radians(a))) for a in range(38, 325, 22)], "cured", "head", 1.1, 0.5, 0.7, **strapped)
    m.gash([(10.4, -2.0, 137.5), (11.0, -3.0, 134.6), (10.0, -5.2, 129)], 0.35, 0.5, only="mask")

    m.blood((11, 4, 82), 8, 0.6)
    m.blood((15, 27, 62), 6.5, 0.6)
    m.blood((15, -27, 62), 7.5, 0.7)
    m.blood((8, 6, 44), 10, 0.65)
    m.blood((22, 1, 117), 8, 0.95)
    m.blood((-18, -6, 40), 12, 0.7)
    m.mud = 10
