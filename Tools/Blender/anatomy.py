"""What the heroes of heroes.py and the robes of clothes.py are made of since their second sculpture: bodies with bones and muscles
in them, hands with five fingers, faces, and cloth that hangs in folds. Parts for sculpted.py, in cm, +X forward. No Blender here.
"""

import math
import random
from contextlib import contextmanager

import numpy as np

from acting import unit
from brood import frame_at, moved, put
import figures
from figures import share, smooth_step
from rpg_mesh import ball
from sculpted import path_points, spread

PAINTED, HEADGEAR, DRESS = "Painted", "Headgear", "Dress"


@contextmanager
def worn(m, kind):
    """Everything added inside gives way to a hat (HEADGEAR) or to a robe (DRESS). wardrobe.py cuts the model by it."""
    first = len(m.parts)
    yield
    for part in m.parts[first:]:
        part["rules"]["wear"] = kind


def lerp(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# Cloth

def sheet(grid, thick):
    """figures.sheet(), but what closes around a body closes without a seam."""
    if math.dist(grid[0][0], grid[0][-1]) > 1e-6 or math.dist(grid[-1][0], grid[-1][-1]) > 1e-6:
        return figures.sheet(grid, thick)
    p = np.array(grid, float)[:, :-1]
    rows, columns = p.shape[:2]
    down = np.concatenate([p[1:2] - p[:1], p[2:] - p[:-2], p[-1:] - p[-2:-1]])
    n = np.cross(down, np.roll(p, -1, 1) - np.roll(p, 1, 1))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    half = np.array([[(thick(i, j) if callable(thick) else thick) / 2 for j in range(columns)] for i in range(rows)])[..., None]
    total, faces = rows * columns, []
    for i in range(rows - 1):
        for j in range(columns):
            a, b = i * columns + j, i * columns + (j + 1) % columns
            c, d = b + columns, a + columns
            faces += [(a, d, c, b), (a + total, b + total, c + total, d + total)]
    last = (rows - 1) * columns
    for j in range(columns):
        k = (j + 1) % columns
        faces += [(j, k, k + total, j + total), (last + j, last + j + total, last + k + total, last + k)]
    return [tuple(v) for v in (p + n * half).reshape(-1, 3).tolist()] + [tuple(v) for v in (p - n * half).reshape(-1, 3).tolist()], faces


def lined(shape, rows, back):
    """Sets the inner side of a sheet() further back, except at its upper and lower edge. In a stride the few triangles of the game bend unevenly, and a lining close to the cloth breaks through it in black shards."""
    verts, faces = np.array(shape[0], float), shape[1]
    total = len(verts) // 2
    way = verts[total:] - verts[:total]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    share = np.repeat(np.arange(rows) / (rows - 1), total // rows)
    deep = back * np.clip(np.minimum(share / 0.15, (1 - share) / 0.15), 0, 1)
    verts[total:] += way * deep[:, None]
    return [tuple(v) for v in verts.tolist()], faces


def pleats(count, seed, drift=0.5, sharp=0.75):
    """Folds around a body: round backs with narrow valleys between them, no two as wide as each other. Angle to about -1 to 1."""
    chance = random.Random(seed)
    waves = [(k, chance.uniform(0.3, 1.0) * drift * count / (2.2 * k), chance.uniform(0, math.tau)) for k in (1, 2, 3, 5)]
    weight = [chance.uniform(0.0, math.tau) for _ in range(2)]

    def fold(a):
        w = a * count + sum(size / 2 * math.sin(k * a + phase) for k, size, phase in waves)
        high = 0.78 + 0.22 * math.sin(2 * a + weight[0]) * math.sin(3 * a + weight[1])
        return (2 * abs(math.sin(w / 2)) ** sharp - 1.15) * high
    return fold


def drape(rings, seed, count=11, deep=2.6, columns=72, rows=16, start=0.0, end=math.tau, gathers=0, gather=0.0, tear=0.0, thick=1.2, sharp=0.75, lean=0.0, early=0.0, hem=0.7, lining=0.0):
    """Heavy cloth around a body. rings are (x, radius along x, radius along y, z) from where it is held down to the hem.

    count folds grow to deep cm on the way down. gathers small ones of gather cm start at the top, where a belt pulls the cloth together.
    early: how deep the large folds are at the top already, 0 to 1. lean twists them, in radians. hem is how much thicker the seam is. lining: see lined().
    """
    chance = random.Random(seed)
    large, small = pleats(count, seed, sharp=sharp), pleats(max(3, gathers), seed + 1, 0.4, 0.9)
    notch = [chance.uniform(0.0, 1.0) ** 2 for _ in range(columns + 1)]
    lines, whole = path_points(rings, rows), end - start > math.tau - 1e-3
    grid = []
    for i, (x, rx, ry, z) in enumerate(lines):
        t = i / (rows - 1)
        grown, held = early + (1 - early) * smooth_step(0.0, 0.85, t), smooth_step(0.0, 0.12, t) * (1 - smooth_step(0.15, 0.75, t))
        line = []
        for j in range(columns + 1):
            a = start + (end - start) * j / columns
            out = deep * grown * large(a + lean * t) + (gather * held * small(a) if gathers else 0.0)
            rag = tear * (0.25 * notch[j] + 0.75 * notch[j] * (j % 3 == 1) + 0.25 * max(0.0, math.sin(5 * a + seed))) if i == rows - 1 else tear * 0.12 * notch[j] if i == rows - 2 else 0.0
            line.append((x + (rx + out) * math.cos(a), (ry + out) * math.sin(a), z + rag + 0.25 * out * (t > 0.9)))
        if whole:
            line[-1] = line[0]
        grid.append(line)
    edge = lambda i, j: thick + (hem if i >= rows - 1 or not whole and j in (0, columns) else 0.0)
    return lined(sheet(grid, edge), rows, lining)


def panel(rows_, seed, count=4, deep=1.6, columns=22, rows=14, tear=0.0, thick=1.2, way=1.0, curl=0.0, hem=0.6, sharp=0.75):
    """A strip of cloth that hangs in front (way 1) or behind (-1). rows_ are (x, y, half width, z) from top to bottom."""
    chance, fold = random.Random(seed), pleats(count, seed, 0.5, sharp)
    notch = [chance.uniform(0.0, 1.0) for _ in range(columns + 1)]
    grid = []
    for i, (x, y, wide, z) in enumerate(path_points(rows_, rows)):
        t, line = i / (rows - 1), []
        for j in range(columns + 1):
            u = 2 * j / columns - 1
            out = deep * (0.25 + 0.75 * t) * fold(u * math.pi * 0.98) - curl * u * u * wide
            rag = tear * (0.35 * notch[j] + 0.65 * notch[j] * (j % 3 == 0)) if i == rows - 1 else 0.0
            line.append((x + way * out, y + u * wide * (1 - 0.05 * math.sin(t * 7 + seed)), z + rag))
        grid.append(line)
    return sheet(grid, lambda i, j: thick + (hem if i == rows - 1 or j in (0, columns) else 0))


def crumple(places, seed, all_over=0.25, pitch=3.0):
    """Wrinkles across a sleeve or a trouser leg for tube(). places are (share of the way, how wide, how deep): elbows, knees, cuffs."""
    chance = random.Random(seed)
    phase = [chance.uniform(0, math.tau) for _ in range(6)]

    def bump(s, a, t):
        total = all_over * math.sin(s / pitch * 2.2 + 1.6 * math.sin(a + phase[0]) + phase[1]) * (0.6 + 0.4 * math.sin(2 * a + phase[2]))
        for i, (at, wide, deep) in enumerate(places):
            near = math.exp(-((t - at) / wide) ** 2)
            if near > 0.02:
                w = s / pitch * math.pi + 1.3 * math.sin(a + phase[3] + i) + 0.5 * math.sin(2 * a + phase[4])
                total += near * deep * (2 * abs(math.sin(w)) ** 0.7 - 1.1) * (0.75 + 0.25 * math.sin(a + phase[5] + i))
        return total
    return bump


def tube(points, radii, bump=None, rows=30, columns=22, thick=1.0, flat=1.0, hang=None, cap=False):
    """An open sleeve through points. hang(t): how far its lower side drops. Returns (shape, path)."""
    path, sizes = path_points(points, rows), spread(radii, rows)
    grid, side, s = [], None, 0.0
    for i, p in enumerate(path):
        a, b = np.array(path[max(0, i - 1)]), np.array(path[min(rows - 1, i + 1)])
        way = unit(b - a)
        if side is None:
            side = unit(np.cross((0.0, 1.0, 0.0) if abs(way[1]) < 0.9 else (1.0, 0.0, 0.0), way))
        side = unit(side - way * (side @ way))
        up = np.cross(way, side)
        s += float(np.linalg.norm(np.array(p) - np.array(path[i - 1]))) if i else 0.0
        t, line = i / (rows - 1), []
        for j in range(columns):
            c = math.tau * j / columns
            r = sizes[i] + (bump(s, c, t) if bump else 0.0)
            out = side * math.cos(c) + up * flat * math.sin(c)
            q = np.array(p) + out * r
            if hang:
                q = q + np.array((0.0, 0.0, -hang(t))) * max(0.0, -float(out[2])) ** 1.5
            line.append(tuple(q))
        grid.append([*line, line[0]])
    return sheet(grid, lambda i, j: thick + (0.5 if i == rows - 1 else 0.0)), path


def cowl(m, rings, paint, bone, columns=34, thick=1.7, seed=3, wrinkle=0.45, fuse=None, **look):
    """A hood, open in front. rings are (x, radius along x, radius along y, z, half of the opening in degrees) from the neck to the crown. Returns its edge."""
    fold, grid, rows = pleats(7, seed, 0.6), [], 20
    for i, (x, rx, ry, z, gap) in enumerate(path_points(rings, rows)):
        t, line, open_ = i / (rows - 1), [], math.radians(max(0.0, gap))
        for j in range(columns + 1):
            u = j / columns
            a = open_ + (math.tau - 2 * open_) * u
            out = wrinkle * (1.4 - t) * fold(a + 1.1 * t) * math.sin(math.pi * u) ** 0.5
            line.append((x + (rx + out) * math.cos(a), (ry + out) * math.sin(a), z))
        grid.append(line)
    m.add(sheet(grid, thick), paint, bone=bone, sub=1, fuse=fuse, **look)
    return [line[0] for line in grid] + [line[-1] for line in reversed(grid)]


def band(m, sections, turns, paint, bone, wide=1.6, out=0.5, thick=0.7, **look):
    """A strip of cloth or leather that lies on a loft along points of (angle, height). sections are those of figures.loft."""
    rows = sorted(sections, key=lambda s: s[2])
    levels = [s[2] for s in rows]
    def on(angle, z, more):
        x, y, rx, ry = (float(np.interp(z, levels, [s[k] for s in rows])) for k in (0, 1, 3, 4))
        a = math.radians(angle)
        return x + (rx + more) * math.cos(a), y + (ry + more) * math.sin(a), z
    points = path_points(turns, max(8, len(turns) * 4))
    grid = []
    for i, (angle, z) in enumerate(points):
        (a0, z0), (a1, z1) = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        girth = max(0.06, math.radians(1) * math.dist(on(angle, z, 0), on(angle + 1, z, 0)) / math.radians(1))
        u, v = (a1 - a0) * girth, z1 - z0
        size = math.hypot(u, v) or 1.0
        grid.append([on(angle - v / size * k * wide / girth, z + u / size * k * wide, out + (0.25 if abs(k) < 0.5 else 0)) for k in (-1, -0.4, 0.4, 1)])
    m.add(sheet(grid, thick), paint, bone=bone, sub=1, path=[g[1] for g in grid], **look)


# Bones that limbs hang on

def arm_bones(m, s, soft=5.0):
    """Body, upper arm, forearm, with a shoulder that gives."""
    y0, z1 = m.joints["shoulder"][1], m.joints["elbow"][2]
    def weigh(p):
        out = smooth_step(y0 - soft, y0 + soft * 0.5, abs(p[1]))
        low = smooth_step(z1 + 6, z1 - 6, p[2])
        return share(("body", 1 - out), (f"arm_{s}", out * (1 - low)), (f"fore_{s}", out * low))
    return weigh


def leg_bones(m, s):
    """Hips, thigh, shin."""
    top, mid = m.joints["hip"][2], m.joints["knee"][2]
    def weigh(p):
        high, low = smooth_step(top - 7, top + 5, p[2]), smooth_step(mid + 7, mid - 6, p[2])
        return share(("hips", high), (f"leg_{s}", (1 - high) * (1 - low)), (f"shin_{s}", (1 - high) * low))
    return weigh


def skirt_bones(joints, follow=0.98):
    """Long cloth around both legs. It bends at the heights at which leg_bones() bends the trousers below it, so that a knee that comes up takes the cloth along."""
    hip, knee = joints["hip"][2], joints["knee"][2]
    def weigh(p):
        t, left, low = follow * smooth_step(hip + 5, hip - 7, p[2]), smooth_step(-4, 4, p[1]), smooth_step(knee + 7, knee - 6, p[2])
        return share(("hips", 1 - t), ("leg_l", t * left * (1 - low)), ("leg_r", t * (1 - left) * (1 - low)), ("shin_l", t * left * low), ("shin_r", t * (1 - left) * low))
    return weigh


# Hands

def grip(m, side, paint, size=1.0, nails=True, bone=None, thumb=True, tight=0.35, bar="x", **look):
    """A hand closed around a bar along X: back and knuckles outside, the fingers below the bar and up again inside, the thumb over them.

    tight: 1 closes the hand around nothing, 0 leaves room for a beam. The second finger passes 1.6, 4.5 and -1 from the joint, for a hand of 1.2: rings of RPGWardrobeComponent.cpp lie there.
    """
    s = "l" if side > 0 else "r"
    x, y, z = m.joints["hand"]
    bone = bone or f"fist_{s}"
    def f(a, out, up):
        out, up = (out + 1.15 * tight * smooth_step(0.5, -2.0, out)) * size, (up + 0.9 * tight * smooth_step(-2.2, -3.6, up)) * size
        # Around an upright bar the forearm comes from behind
        return (x + a * size, side * (y + out), z + up) if bar == "x" else (x - up, side * (y + out), z + a * size)
    look = {**dict(fuse=f"fist_{s}", sub=1), **look}
    line = lambda points, radii, **more: put(m, [f(*p) for p in points], [r * size for r in radii], paint, bone, **{**look, **more})
    m.fine = {**getattr(m, "fine", {}), f"fist_{s}": 0.55}
    # Wrist and the back of the hand: a wedge, not a ball
    line([(0.2, -0.9, 11.0), (0.2, 0.2, 8.2)], [2.5, 2.7], count=4, sides=10, flat=0.78)
    for i, a in enumerate((3.4, 1.3, -0.9, -2.9)):
        line([(a * 0.45, 0.2, 8.0), (a * 0.85, 2.2, 4.6), (a, 3.3, 1.4)], [1.7, 1.45, 1.3], count=6, sides=8)
        # A tendon and the knuckle that it runs to
        line([(a * 0.55, 1.9, 6.8), (a * 0.9, 3.5, 3.6), (a, 4.3, 1.6)], [0.25, 0.42, 0.5], count=6, sides=6)
        line([(a - 0.1, 3.7, 1.5), (a + 0.1, 3.9, 1.1)], [1.35, 1.35], count=3, sides=8)
        k = (1.0, 1.06, 1.0, 0.88)[i]
        line([(a, 3.9, 1.0), (a * 1.02, 3.75, -1.0), (a * 1.03, 3.0, -3.1 * k)], [1.22 * k, 1.02 * k, 1.16 * k], count=7, sides=9)
        line([(a * 1.03, 3.0, -3.1 * k), (a * 1.02, 0.9, -4.1 * k), (a, -1.0, -3.9 * k)], [1.14 * k, 0.94 * k, 1.04 * k], count=7, sides=9)
        line([(a, -1.0, -3.9 * k), (a * 0.98, -2.5, -2.7 * k), (a * 0.97, -2.9, -1.0)], [1.0 * k, 0.9 * k, 0.72 * k], count=6, sides=9)
        if nails:
            m.add(moved(frame_at(f(a * 0.97, -3.5, -1.5), (0, -side, 0.1), (0, 0, 1), size), ball(0.22, 0.52, 0.75, 8, 6)), "horn", bone=bone, sub=1, share=0.5)
    if tight > 0.8:
        line([(-3.0, 0.9, -0.6), (3.4, 0.9, -0.6)], [2.1, 2.1], count=5)
    if thumb:
        line([(2.2, 0.2, 7.0), (3.9, -1.0, 4.2), (4.6, -2.4, 2.0)], [1.9, 1.7, 1.35], count=7, sides=9)
        line([(4.6, -2.4, 2.0), (4.2, -3.6, 0.0), (2.9, -4.1, -1.7)], [1.3, 1.14, 0.84], count=7, sides=9)
        if nails:
            m.add(moved(frame_at(f(3.2, -5.0, -1.3), (0.25, -side, 0), (-0.5, 0, -1), size), ball(0.25, 0.62, 0.85, 8, 6)), "horn", bone=bone, sub=1, share=0.5)


def reach(m, side, paint, way, front, size=1.0, curl=0.4, seed=3, nails=True, **look):
    """An open hand that is about to take something. Its joints and its ring finger lie where brood.hand had them."""
    s = "l" if side > 0 else "r"
    chance, at, way = random.Random(seed), np.array((m.joints["hand"][0], side * m.joints["hand"][1], m.joints["hand"][2]), float), unit(np.array(way, float))
    front = unit(np.array(front, float) - way * (way @ np.array(front, float)))
    inward = np.cross(way, front) * -side
    bone, fuse = f"fist_{s}", f"fist_{s}"
    m.fine = {**getattr(m, "fine", {}), fuse: 0.5}
    line = lambda points, radii, **more: put(m, [tuple(p) for p in points], [r * size for r in radii], paint, bone, **{**dict(fuse=fuse, sub=1, sides=9), **look, **more})
    line([at - way * 4, at - way * 0.5, at + way * 1.5 * size], [2.3, 2.2, 2.4], count=6, flat=0.8)
    for i in range(4):
        across = front * (3.3 - i * 2.2) * size
        knuckle = at + way * (8.6, 9.0, 8.6, 7.8)[i] * size + across - inward * 0.3 * size
        line([at + across * 0.35, at + way * 4 * size + across * 0.8, knuckle], [1.7, 1.5, 1.25], count=6)
        long, lean = size * (8.0, 9.2, 8.6, 6.8)[i] * chance.uniform(0.95, 1.05), curl * (0.7 + 0.25 * i)
        out = unit(way + front * (0.30 - i * 0.19) + inward * lean * 0.45)
        bend = unit(out + inward * lean * 1.3)
        last = unit(bend + inward * lean * 1.1)
        a, b = knuckle, knuckle + out * long * 0.45
        c = b + bend * long * 0.31
        d = c + last * long * 0.24
        line([a - inward * 0.4 * size, a + out * 0.4], [1.3, 1.25], count=3)
        line([a, (a + b) / 2, b], [1.15, 0.92, 1.05], count=6)
        line([b, (b + c) / 2, c], [1.0, 0.82, 0.92], count=6)
        line([c, d], [0.86, 0.6], count=5)
        if nails:
            put(m, [tuple(c + last * long * 0.10 - inward * 0.55 * size), tuple(d - inward * 0.35 * size), tuple(d + last * 1.5 * size)], [0.5 * size, 0.45 * size, 0.05], "horn", bone, count=5, sides=6, sub=0, flat=0.6, share=0.5)
    base = at + way * 2.2 * size + front * 2.4 * size
    mid = base + unit(way * 0.55 + front * 0.9 + inward * 0.35) * 4.3 * size
    tip = mid + unit(way * 0.95 + front * 0.45 + inward * 0.5) * 3.4 * size
    end = tip + unit(way + inward * 0.6) * 2.6 * size
    line([base - front * 1.5 * size, base, mid], [1.9, 1.8, 1.25], count=7)
    line([mid, (mid + tip) / 2, tip], [1.25, 1.0, 1.05], count=6)
    line([tip, end], [0.98, 0.65], count=5)


# A head of 24 cm from the chin to the crown. Its origin lies between the brows, +X forward.

def face(m, place, paint="living", bone="head", fuse="head", nose=0.0, heavy=1.0, eyes=(0.95, 0.86, 0.66), glow=0.0, scowl=0.5, ears=True, **look):
    """Skull, jaw, brows, nose, lips and lids of somebody who has been hit before. nose: how crooked. heavy: brows and jaw."""
    size = place.size
    m.fine = {**getattr(m, "fine", {}), fuse: 0.55}
    look = {**dict(fuse=fuse, sub=1, sides=9), **look}
    line = lambda points, radii, **more: put(m, [place(p) for p in points], [r * size for r in radii], paint, bone, **{**look, **more})
    solid = {k: v for k, v in look.items() if k != "sides"}
    add = lambda shape, at, **more: m.add(moved(place, ([tuple(a + b for a, b in zip(v, at)) for v in shape[0]], shape[1])), paint, bone=bone, **{**solid, "sub": 2, **more})
    add(ball(9.6, 7.7, 8.6, 18, 13), (-1.6, 0, 2.6))
    add(ball(6.4, 6.3, 8.4, 14, 11), (3.4, 0, -4.2))
    add(ball(5.6, 5.9, 5.8, 14, 11), (2.6, 0, 3.2))
    line([(9.0, 0, -11.4), (9.9, 0, -12.1)], [2.1 * heavy, 1.9 * heavy], count=4)
    line([(8.2, 0, -8.6), (9.0, 0, -9.0)], [2.8, 2.4], count=4)
    for side in (1, -1):
        f = lambda x, y, z: (x, y * side, z)
        line([f(-1.0, 6.5, -5.0), f(0.8, 6.3, -9.0), f(5.4, 4.3, -11.6), f(9.2, 1.0, -12.2)], [1.6, 1.9 * heavy, 1.9 * heavy, 1.8], count=10)
        # Brows, low in the middle
        line([f(9.1, 0.8, 0.5 - scowl), f(9.1, 3.2, 1.1), f(7.0, 6.1, 1.2), f(3.8, 7.3, -0.4)], [1.15, 1.45 * heavy, 1.3, 0.9], count=9)
        line([f(8.3, 3.2, -4.9), f(6.7, 5.7, -4.1), f(2.4, 7.3, -2.9), f(-1, 7.4, -2.4)], [1.2, 1.55, 1.15, 0.8], count=9)
        line([f(9.6, 1.9, -6.6), f(8.6, 3.5, -8.4), f(7.4, 4.0, -10.2)], [0.6, 0.75, 0.6], count=6)
        # Wings of the nose, and lips
        line([f(10.3, 1.35 + nose * side * 0.5, -6.5), f(9.4, 1.9 + nose * side * 0.5, -6.4)], [0.95, 0.7], count=4)
        line([f(10.9, 0, -8.35), f(10.5, 1.5, -8.5), f(9.4, 2.9, -8.9)], [0.62, 0.55, 0.3], count=6)
        line([f(10.7, 0, -9.65), f(10.3, 1.5, -9.55), f(9.4, 2.7, -9.1)], [0.75, 0.66, 0.3], count=6)
        m.press(place(f(9.6, 3.1, -1.7)), (3.4 * size, 2.5 * size, 1.9 * size), 2.0 * size, tuple(-place.axes[:, 0]), fuse)
        m.press(place(f(7.6, 5.3, -7.2)), 3.0 * size, 0.9 * size, None, fuse)
        m.press(place(f(5.4, 7.2, 1.8)), 3.2 * size, 0.7 * size, None, fuse)
        m.press(place(f(11.4, 0.75 + nose * side * 0.5, -7.4)), 0.75 * size, 0.6 * size, tuple(-place.axes[:, 2] * -1), fuse)
        eyeball(m, place(f(6.95, 3.15, -1.75)), unit(place.axes @ np.array((1.0, 0.03 * side, -0.04))), 1.42 * size, eyes, glow, bone)
        lid = {**solid, "fuse": None, "sub": 1}
        for points, r in (([f(8.1, 1.55, -2.0), f(8.55, 2.6, -1.05 + 0.2 * scowl), f(8.25, 4.0, -0.95), f(7.1, 5.0, -1.8)], 0.5), ([f(8.0, 1.65, -2.1), f(8.25, 2.9, -2.85), f(7.9, 4.1, -2.75), f(7.0, 4.95, -2.0)], 0.42)):
            put(m, [place(p) for p in points], [r * 0.6 * size, r * size, r * size, r * 0.5 * size], paint, bone, count=10, sides=7, **{**lid, "share": 0.7})
        if ears:
            line([f(-0.4, 7.2, -4.4), f(-1.6, 8.4, -2.6), f(-1.7, 9.0, 0.2), f(-0.3, 8.5, 1.6), f(1.0, 7.6, 0.4)], [0.75, 0.6, 0.75, 0.7, 0.5], count=12, sides=7)
            line([f(-0.2, 7.5, -2.6), f(-0.5, 8.0, -0.8)], [1.0, 0.9], count=4)
    line([(9.0, 0, 0.3), (10.0, nose * 0.5, -2.0), (11.3, nose, -4.4), (12.0, nose * 0.8, -6.0)], [0.95, 0.92, 1.05, 1.2], count=10)


def eyeball(m, at, out, size, color, glow, bone):
    """White, iris and pupil. Small, but at full height they are what one looks at."""
    place = frame_at(at, out, (0, 0, 1), size)
    shift = lambda shape, x: ([(a + x, b, c) for a, b, c in shape[0]], shape[1])
    m.add(moved(place, ball(1, 1, 1, 12, 9)), "white", bone=bone, sub=1, share=0.6)
    m.add(moved(place, shift(ball(0.24, 0.52, 0.52, 12, 7), 0.84)), "eye", bone=bone, sub=1, color=color, glow=glow, share=0.5)
    m.add(moved(place, shift(ball(0.14, 0.22, 0.24, 8, 6), 1.03)), "void", bone=bone, sub=0, share=0.4)


def lock(m, points, width, paint, bone, seed=0, curl=0.0, flat=0.5, **look):
    """A tapered strand of hair, a little wavy."""
    line = path_points(points, 9)
    if curl:
        chance = random.Random(seed)
        phase = chance.uniform(0, math.tau)
        line = [tuple(np.array(p) + curl * (i / 8) * np.array((math.cos(i * 1.1 + phase), math.sin(i * 1.3 + phase), 0))) for i, p in enumerate(line)]
    put(m, line, [width * 0.55, width, width * 0.95, width * 0.7, width * 0.35, 0.08], paint, bone, count=12, sides=7, flat=flat, **{**dict(sub=1, share=0.9), **look})


def braid(m, points, width, paint, bone, turns=3.2, **look):
    """Three strands around each other."""
    line = path_points(points, 28)
    for k in range(3):
        strand = []
        for i, p in enumerate(line):
            t = i / 27
            way = unit(np.array(line[min(27, i + 1)]) - np.array(line[max(0, i - 1)]))
            side = unit(np.cross(way, (1.0, 0.1, 0.05) if abs(way[0]) < 0.9 else (0.0, 0.0, 1.0)))
            up = np.cross(way, side)
            w = math.tau * (turns * t + k / 3)
            strand.append(tuple(np.array(p) + (1 - 0.45 * t) * width * (side * 0.62 * math.sin(w) + up * 0.34 * math.sin(2 * w))))
        put(m, strand, [width * 0.50, width * 0.50, width * 0.28], paint, bone, count=34, sides=7, **{**dict(sub=0, share=1.1), **look})
