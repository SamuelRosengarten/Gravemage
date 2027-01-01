"""The Blackwood's building kit in plain Python (no bpy): trees, thorns, camp and the dead. Continues kit.py.

Centimetres, Z up, +X is up the screen. Props stand on their origin unless noted. Crowns carry leaf cards that face the
camera, which never turns, so red trees, bushes and shrubs may only be placed with a small yaw.
"""

import math
import random

import kit
import rpg_mesh as shapes
from kit import IRON, OLD_WOOD, Part, bone_stick, skull, stone

kit.TILE.update({"bark_dead": 230, "leaves_red": 250, "forest_floor": 470, "forest_road": 480, "tent_cloth": 300})

CHARRED = (0.34, 0.3, 0.32)
PALE, RUST = (0.9, 0.84, 0.86), (0.75, 0.42, 0.36)


# Building blocks

def limb(part, points, radii, sides=8, material="bark_dead", tint=(1, 1, 1), rough=0.0, rng=random, shade=None):
    """A tube whose painting follows it, for trunks, branches and roots. rough makes it gnarled."""
    size = kit.TILE.get(material, 200)
    count, along, rings, side = len(points), 0.0, [], None
    lumps = [rng.uniform(1 - rough, 1 + rough) for _ in range(sides)]
    for i, point in enumerate(points):
        before, after = points[max(0, i - 1)], points[min(count - 1, i + 1)]
        forward = shapes._normal(shapes._sub(after, before))
        if side is None:
            side = shapes._normal(shapes._cross((0.0, 1.0, 0.0) if abs(forward[1]) < 0.9 else (1.0, 0.0, 0.0), forward))
        else:
            dot = sum(a * b for a, b in zip(side, forward))
            side = shapes._normal(tuple(a - b * dot for a, b in zip(side, forward)))
        up = shapes._cross(forward, side)
        if i:
            along += math.dist(point, points[i - 1])
        ring = []
        for s in range(sides):
            r = radii[i] * lumps[s] * (1 + rng.uniform(-rough, rough) * 0.4)
            c, d = r * math.cos(math.tau * s / sides), r * math.sin(math.tau * s / sides)
            ring.append(tuple(point[k] + side[k] * c + up[k] * d for k in range(3)))
        rings.append((ring, along))
    start, turn = rng.random(), max(0.12, math.tau * max(radii) / size)
    paint = lambda q: tuple(c * (shade(q[2]) if shade else 1.0) for c in tint)
    for (low, a), (high, b) in zip(rings, rings[1:]):
        for s in range(sides):
            t = (s + 1) % sides
            quad = [low[s], low[t], high[t], high[s]]
            u0, u1 = start + turn * s / sides, start + turn * (s + 1) / sides
            part.face(quad, [(u0, a / size), (u1, a / size), (u1, b / size), (u0, b / size)], material, [paint(q) for q in quad])
    for ring, order in ((rings[0][0], -1), (rings[-1][0], 1)):
        if math.dist(ring[0], ring[sides // 2]) > 5:
            cap = ring[::order]
            part.face(cap, [(q[0] / size, q[1] / size) for q in cap], material, [tuple(c * 0.6 for c in paint(q)) for q in cap])


def curve(start, direction, length, steps, rng, wander=0.3, pull=(0, 0, 0)):
    """Points of a branch that wanders and is pulled a little further at every step."""
    points, at = [tuple(start)], tuple(start)
    for _ in range(steps):
        direction = shapes._normal(tuple(c + rng.uniform(-wander, wander) + p for c, p in zip(direction, pull)))
        at = tuple(a + c * length / steps for a, c in zip(at, direction))
        points.append(at)
    return points, direction


def spray(part, at, size, roll=0.0, lean=35.0, yaw=0.0):
    """A twig of leaves growing from `at`. Roll 0 points up, 90 to the right. lean tips it away from the camera."""
    corners = [(0, -size / 2, -size * 0.12), (0, size / 2, -size * 0.12), (0, size / 2, size * 0.88), (0, -size / 2, size * 0.88)]
    points = [tuple(a + b for a, b in zip(shapes.rotate(shapes.rotate(c, (-roll, 0, 0)), (0, lean, yaw)), at)) for c in corners]
    part.face(points[::-1], [(0, 1), (1, 1), (1, 0), (0, 0)], "leaf_spray")


def leaves(part, at, radius, rng, squash=0.72, low=0.0, high=1.0, sprays=7, size=1.0):
    """A clump of a crown: a painted mass with a ragged edge. low and high are its brightness below and above."""
    x, y, z = at
    shade = lambda q: low + (high - low) * min(1.0, max(0.0, (q + radius * squash) / (2 * radius * squash)))
    part.add(shapes.rock(radius, radius * 1.08, radius * squash, rng.randrange(10 ** 6), 0.2, 9, 6), "leaves_red", at, (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 360)), shade=shade)
    for i in range(sprays):
        roll = -118 + 236 * (i + rng.uniform(0.2, 0.8)) / sprays
        a = math.radians(roll)
        reach = radius * rng.uniform(0.62, 0.8)
        spray(part, (x - radius * rng.uniform(-0.1, 0.45), y + math.sin(a) * reach, z + math.cos(a) * reach * squash), radius * rng.uniform(0.85, 1.15) * size, roll, rng.uniform(18, 45), rng.uniform(-20, 20))


def flat_roots(part, count, reach, thick, rng, tint=(1, 1, 1), at=(0, 0, 0), rise=0.0):
    """Roots that leave a trunk, crawl over the ground and dive into it."""
    for i in range(count):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / count
        far, points = reach * rng.uniform(0.6, 1.15), []
        for k in range(6):
            t = k / 5
            a += rng.uniform(-0.22, 0.22)
            points.append((at[0] + math.cos(a) * far * t, at[1] + math.sin(a) * far * t, at[2] + rise * (1 - t) ** 3 + thick * (0.55 - 1.3 * t ** 2) + rng.uniform(0, thick * 0.4) * (0 < k < 5)))
        limb(part, points, [thick * (1 - 0.82 * k / 5) for k in range(6)], 6, tint=tint, rough=0.15, rng=rng)


# Living and dead wood

def red_tree(seed, height=560):
    """A twisted trunk under a heavy crown of blood-red leaves."""
    p, rng = Part(f"RedTree{seed}"), random.Random(seed + 100)
    trunk, _ = curve((0, 0, -20), (0.02, 0.05, 1), height * 0.62, 6, rng, 0.16, (0, 0, 0.12))
    limb(p, trunk, [height * r for r in (0.075, 0.05, 0.043, 0.04, 0.036, 0.03, 0.022)], 9, rough=0.16, rng=rng, shade=lambda z: 1.05 - 0.5 * max(0.0, z / height))
    flat_roots(p, 6, height * 0.24, height * 0.026, rng, rise=height * 0.07)
    clumps = []
    for i in range(6):
        a = math.tau * (i + rng.uniform(-0.2, 0.2)) / 6
        start = trunk[4 - i % 2]
        points, _ = curve(start, (math.cos(a) * 0.8, math.sin(a), 0.75), height * rng.uniform(0.28, 0.36), 4, rng, 0.22)
        limb(p, points, [height * r for r in (0.024, 0.018, 0.013, 0.009, 0.005)], 6, rough=0.1, rng=rng, tint=(0.6, 0.6, 0.6))
        clumps.append((points[-1], height * rng.uniform(0.13, 0.17)))
    clumps.append((tuple(a + b for a, b in zip(trunk[-1], (0, 0, height * 0.17))), height * 0.18))
    clumps.append((tuple(a + b for a, b in zip(trunk[-1], (-height * 0.07, height * 0.05, height * 0.02))), height * 0.17))
    for at, r in sorted(clumps, key=lambda q: q[0][2]):
        light = 0.35 + 0.65 * min(1.0, max(0.0, (at[2] - height * 0.55) / (height * 0.35)))
        leaves(p, at, r, rng, 0.7, 0.22, 0.5 + 0.5 * light, 7)
    return p


def bush(seed, height=95):
    p, rng = Part(f"Bush{seed}"), random.Random(seed + 200)
    for i in range(4):
        y = (i - 1.5) * height * 0.42 + rng.uniform(-8, 8)
        r = height * rng.uniform(0.34, 0.5) * (1.1 - abs(i - 1.5) * 0.18)
        leaves(p, (rng.uniform(-12, 14), y, r * 0.55), r, rng, 0.85, 0.2, 0.95, 5, 1.0)
    return p


def shrub(seed, height=60):
    """A few twigs of leaves close to the ground."""
    p, rng = Part(f"Shrub{seed}"), random.Random(seed + 230)
    for i in range(5):
        spray(p, (rng.uniform(-18, 18), (i - 2) * height * 0.3, 0), height * rng.uniform(0.8, 1.2), (i - 2) * 16 + rng.uniform(-8, 8), rng.uniform(15, 40), rng.uniform(-15, 15))
    return p


def bare_tree(seed, height=560, burnt=False, spread=1.0):
    """Clawing branches without a leaf. Branches fork twice, the lower ones are broken off."""
    p, rng = Part(f"{'Burnt' if burnt else 'Bare'}Tree{seed}"), random.Random(seed + 300)
    tint = CHARRED if burnt else PALE
    lean = rng.uniform(-0.12, 0.12)
    trunk, _ = curve((0, 0, -20), (0, lean, 1), height * 0.7, 7, rng, 0.17, (0, 0, 0.1))
    radii = [height * r for r in (0.07, 0.047, 0.041, 0.036, 0.03, 0.024, 0.017, 0.01)]
    limb(p, trunk, radii, 9, rough=0.2, rng=rng, tint=tint)
    flat_roots(p, 6, height * 0.26, height * 0.026, rng, tint, rise=height * 0.07)

    def fork(at, direction, length, radius, depth):
        points, end = curve(at, direction, length, 4, rng, 0.3, (0, 0, 0.1))
        limb(p, points, [radius * (1 - 0.2 * k) for k in range(5)], 6 if depth else 5, tint=tint, rough=0.12, rng=rng)
        if depth:
            for _ in range(3):
                k = rng.choice((2, 3, 4))
                fork(points[k], (end[0] + rng.uniform(-0.9, 0.9), end[1] + rng.uniform(-0.9, 0.9) * spread, end[2] + rng.uniform(-0.25, 0.55)), length * rng.uniform(0.5, 0.75), radius * (1 - 0.2 * k) * 0.8, depth - 1)

    for i in range(6):
        a, k = i * 2.4 + rng.uniform(-0.4, 0.4), min(7, 3 + (i * 5) // 6)
        fork(trunk[k], (math.cos(a) * 0.7, math.sin(a) * spread, rng.uniform(0.35, 0.9)), height * rng.uniform(0.26, 0.4) * (1.15 - k * 0.07), radii[k] * 0.62, 1)
    for _ in range(3):
        k, a = rng.choice((1, 2)), rng.uniform(0, math.tau)
        points, _ = curve(trunk[k], (math.cos(a), math.sin(a), 0.3), height * 0.07, 2, rng, 0.1)
        limb(p, points, [height * 0.017, height * 0.014, height * 0.012], 6, tint=tint, rng=rng)
    return p


def stump(seed):
    p, rng = Part(f"Stump{seed}"), random.Random(seed + 400)
    limb(p, [(0, 0, -10), (0, 0, 12), (2, 1, 44)], [40, 31, 28], 10, rough=0.12, rng=rng)
    p.add(shapes.cylinder(25, 3, 24, 10), "wood_planks", (2, 1, 43), tint=(0.95, 0.8, 0.7))
    flat_roots(p, 5, 95, 11, rng, rise=16)
    return p


def fallen_log(seed, length=300):
    """Lies along Y."""
    p, rng = Part(f"Log{seed}"), random.Random(seed + 420)
    points = [(rng.uniform(-7, 7), length * (k / 5 - 0.5), 25 + rng.uniform(-3, 3)) for k in range(6)]
    limb(p, points, [30, 28, 27, 25, 24, 21], 9, rough=0.12, rng=rng)
    for side, y in ((-1, 0.1), (1, 0.28), (-1, -0.24)):
        branch, _ = curve((side * 10, length * y, 34), (side * 0.5, 0.4, 0.8), 70, 3, rng, 0.25)
        limb(p, branch, [9, 7, 5, 3], 6, rng=rng)
    fungus_cluster(p, (-24, length * 0.08, 26), 4, 16, rng, 0.8)
    return p


def roots(seed, length=320):
    """A web of roots over the paving, along Y. Low enough to run across."""
    p, rng = Part(f"Roots{seed}"), random.Random(seed + 440)
    for i in range(4):
        x, y, points = rng.uniform(-60, 60), -length / 2 + rng.uniform(0, 40), []
        for k in range(9):
            points.append((x, y, 3 + 7 * abs(math.sin(k * 1.3 + i)) - 9 * (k in (0, 8))))
            x, y = x + rng.uniform(-34, 34), y + length / 8 * rng.uniform(0.8, 1.15)
        limb(p, points, [(5 + 8 * math.sin(math.pi * (k + 0.7) / 9.4)) for k in range(9)], 6, rough=0.15, rng=rng, tint=PALE)
        for k in (3, 5):
            a = rng.choice((-1, 1))
            twig, _ = curve(points[k], (a, 0.3, -0.02), 75, 4, rng, 0.25)
            limb(p, [(q[0], q[1], max(-2, 6 - 2 * j)) for j, q in enumerate(twig)], [6, 5, 4, 3, 1.5], 5, rng=rng, tint=PALE)
    return p


def thorn_limb(p, points, radius, rng, tint=(0.75, 0.62, 0.68), every=2, size=1.0):
    """A bramble as thick as an arm or a tree, with spikes on all sides."""
    count = len(points)
    radii = [radius * max(0.06, 1 - (k / (count - 1)) ** 1.6) for k in range(count)]
    limb(p, points, radii, 8 if radius > 14 else 6, tint=tint, rough=0.14, rng=rng)
    for k in range(1, count - 1):
        for _ in range(every):
            forward = shapes._normal(shapes._sub(points[k + 1], points[k - 1]))
            away = shapes._normal(shapes._cross(forward, (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))))
            t = rng.random()
            at = tuple(a + (b - a) * t for a, b in zip(points[k], points[k + 1]))
            long = (radii[k] * 1.5 + 9) * rng.uniform(0.9, 1.5) * size
            tip = tuple(q + w * (radii[k] * 0.6 + long) + f * long * 0.55 for q, w, f in zip(at, away, forward))
            p.add(shapes.tube([tuple(q + w * radii[k] * 0.5 for q, w in zip(at, away)), tip], [max(2.2, radii[k] * 0.3), 0], 5), "bone", tint=(0.55, 0.32, 0.3))


def giant_thorn(seed, height=620, lean=0.7):
    """A claw out of the earth that bends towards -X. Placed around a circle, it bends inwards when yaw points out."""
    p, rng = Part(f"Thorn{seed}"), random.Random(seed + 500)
    points = []
    for k in range(9):
        t = k / 8
        points.append((height * lean * (0.28 * math.sin(math.pi * min(1, t * 1.15)) - 0.75 * t ** 2.6) + rng.uniform(-9, 9), rng.uniform(-14, 14) * (k > 0) + 40 * math.sin(t * 3 + seed), height * (t ** 0.82) - 20))
    thorn_limb(p, points, height * 0.085, rng, every=3)
    for i in range(3):
        a = math.tau * i / 3 + rng.uniform(0, 1)
        side = [(math.cos(a) * 60 + math.cos(a) * 60 * math.sin(k * 0.6), math.sin(a) * 70 + math.sin(a) * 70 * math.sin(k * 0.6), height * 0.36 * (k / 6) - 14) for k in range(7)]
        thorn_limb(p, side, height * 0.036, rng, every=2)
    flat_roots(p, 5, height * 0.3, height * 0.03, rng, (0.75, 0.62, 0.68), rise=height * 0.05)
    return p


def brambles(seed, width=240, height=100):
    """A hedge of loops along Y that nobody walks through."""
    p, rng = Part(f"Brambles{seed}"), random.Random(seed + 540)
    for i in range(7):
        y = -width / 2 + width * (i + rng.random()) / 7
        reach, top, side = rng.uniform(70, 150) * rng.choice((-1, 1)), height * rng.uniform(0.6, 1.15), rng.uniform(-40, 40)
        points = [(side + 26 * math.sin(k * 0.9 + i), y + reach * (k / 8 - 0.5), top * math.sin(math.pi * k / 8) - 6) for k in range(9)]
        thorn_limb(p, points, rng.uniform(6, 10), rng, every=2, size=0.75)
    return p


# Mushrooms. The caps carry no light of their own in the game: the stage puts a lamp above them.

def fungus_cluster(p, at, count, size, rng, spread=1.6):
    for i in range(count):
        a, r = rng.uniform(0, math.tau), size * spread * math.sqrt(i / max(1, count))
        s = size * rng.uniform(0.55, 1.15) * (1.2 - 0.5 * i / count)
        x, y, h = at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, s * rng.uniform(1.3, 2.4)
        bend = (math.cos(a) * h * 0.18, math.sin(a) * h * 0.18)
        p.add(shapes.tube([(x, y, at[2] - 2), (x + bend[0] * 0.4, y + bend[1] * 0.4, at[2] + h * 0.5), (x + bend[0], y + bend[1], at[2] + h)], [s * 0.3, s * 0.2, s * 0.17], 7), "bone", tint=(0.6, 0.72, 0.72), smooth=True)
        top = (x + bend[0], y + bend[1], at[2] + h - s * 0.08)
        p.add(shapes.lathe([(0, 0), (s * 0.94, -s * 0.1), (s, s * 0.05), (s * 0.82, s * 0.38), (s * 0.4, s * 0.62), (0, s * 0.68)], 10), "fungus", top, (rng.uniform(-14, 14), rng.uniform(-14, 14), 0), shade=lambda z, s=s: 1.0 if z < s * 0.08 else 0.55)
        for _ in range(4):
            b, q = rng.uniform(0, math.tau), s * rng.uniform(0.25, 0.7)
            p.add(shapes.ball(s * 0.13, s * 0.13, s * 0.06, 6, 4), "bone", (top[0] + math.cos(b) * q, top[1] + math.sin(b) * q, top[2] + s * 0.66 * math.cos(q / s * 1.25)), tint=(0.8, 1.0, 0.9))


def mushrooms(seed, size=22):
    p, rng = Part(f"Mushrooms{seed}"), random.Random(seed + 600)
    fungus_cluster(p, (0, 0, 0), 9, size, rng)
    return p


def great_mushroom(seed, height=190):
    """As tall as a man. Its cap has eaten somebody."""
    p, rng = Part(f"GreatMushroom{seed}"), random.Random(seed + 620)
    p.add(shapes.tube([(0, 0, -8), (4, 4, height * 0.3), (0, 8, height * 0.6), (-4, 6, height * 0.84)], [30, 21, 17, 19], 10), "bone", tint=(0.42, 0.44, 0.5), smooth=True)
    p.add(shapes.lathe([(0, 6), (60, -8), (92, -14), (96, 0), (82, 30), (46, 52), (0, 60)], 14), "fungus", (-4, 6, height * 0.84), (rng.uniform(-8, 8), -8, 0), shade=lambda z: 1.0 if z < 2 else 0.45)
    for _ in range(9):
        a, r = rng.uniform(0, math.tau), rng.uniform(15, 74)
        p.add(shapes.ball(9, 9, 4, 7, 4), "bone", (-4 + math.cos(a) * r, 6 + math.sin(a) * r, height * 0.84 + 58 - (r / 92) ** 2 * 42), tint=(0.8, 1.0, 0.9))
    for i in range(16):
        a = math.tau * i / 16
        p.add(shapes.tube([(-4 + math.cos(a) * 78, 6 + math.sin(a) * 78, height * 0.84 - 12), (-4 + math.cos(a) * 80, 6 + math.sin(a) * 80, height * 0.84 - rng.uniform(26, 58))], [1.6, 0.3], 4), "fungus", tint=(0.8, 0.8, 0.8))
    fungus_cluster(p, (-38, 26, 0), 5, 17, rng)
    skull(p, (-40, -26, 0), 1.2, 20, 8)
    return p


def merge(part, other, at=(0, 0, 0), yaw=0.0):
    """Puts a finished prop into another one."""
    for f, uv, color, material, smooth in zip(other.faces, other.uvs, other.colors, other.materials, other.smooth):
        part.face([tuple(a + b for a, b in zip(shapes.rotate(other.verts[i], (0, 0, yaw)), at)) for i in f], uv, material, color, smooth)


# The camp

def sheet(p, corners, rng, rows=6, columns=7, sag=9, holes=0.0, tint=(1, 1, 1), hem=0.0, edge_burn=0.0):
    """Canvas between four corners (top left, top right, bottom right, bottom left), seen from both sides."""
    a, b, c, d = corners
    size = kit.TILE["tent_cloth"]
    shift = (rng.random(), rng.random())
    n = shapes._normal(shapes._cross(shapes._sub(b, a), shapes._sub(d, a)))
    grid = []
    for j in range(rows + 1):
        v, row = j / rows, []
        for i in range(columns + 1):
            u = i / columns
            top, low = [q + (w - q) * u for q, w in zip(a, b)], [q + (w - q) * u for q, w in zip(d, c)]
            q = [s + (t - s) * v for s, t in zip(top, low)]
            dip = -sag * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 0.9 + 0.1)) + 4 * math.sin(u * 17 + v * 3) * v
            if j == rows and hem:
                q[2] += rng.uniform(0, hem)
            row.append(tuple(q[k] + n[k] * dip for k in range(3)))
        grid.append(row)
    lost = {(j, i) for j in range(rows) for i in range(columns) if rng.random() < holes * (0.4 + j / rows)}
    width, height = math.dist(a, b), math.dist(a, d)
    for j in range(rows):
        for i in range(columns):
            if (j, i) in lost:
                continue
            quad = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            uv = [((i + x) / columns * width / size + shift[0], -(j + y) / rows * height / size + shift[1]) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
            near = sum(((j + y, i + x) in lost) for x in (-1, 0, 1) for y in (-1, 0, 1))
            dark = max(0.12, 1 - near * 0.24 - edge_burn * j / rows)
            colors = [tuple(k * dark for k in tint)] * 4
            p.face(quad, uv, "tent_cloth", colors)
            p.face(quad[::-1], uv[::-1], "tent_cloth", [tuple(k * 0.45 for k in q) for q in colors])


def tent(seed, state="torn", length=270, width=250, height=205):
    """A ridge tent, open towards -X. state is torn, burnt or fallen."""
    p, rng = Part(f"Tent{state.title()}{seed}"), random.Random(seed + 700)
    burnt, fallen = state == "burnt", state == "fallen"
    wood = CHARRED if burnt else OLD_WOOD
    tint = (0.55, 0.5, 0.52) if burnt else (1, 1, 1) if seed % 2 else (0.86, 0.72, 0.68)
    half, back = width / 2, length
    front_top, back_top = (0, 0, height), (back, rng.uniform(-10, 10), height * (0.3 if fallen else 0.93))
    pole = lambda a, b, r=5: p.add(shapes.tube([a, b], [r, r * 0.8], 6), "wood_planks", tint=wood)
    for x, top in ((0, front_top), (back, back_top)):
        for side in (-1, 1):
            if not (fallen and x):
                over = 1.12 + rng.uniform(0, 0.08)
                foot = (x, side * half, 0)
                pole(foot, tuple(f + (t - f) * over for f, t in zip(foot, (top[0], top[1], top[2]))))
    pole(tuple(a + (a - b) * 0.08 for a, b in zip(front_top, back_top)), tuple(b + (b - a) * 0.06 for a, b in zip(front_top, back_top)), 6)
    holes = {"torn": 0.12, "burnt": 0.42, "fallen": 0.1}[state]
    burn = 0.0 if state == "torn" else 0.4 if burnt else 0.1
    for side in (-1, 1):
        corners = [front_top, back_top, (back, side * half, 3), (0, side * half, 3)]
        sheet(p, corners if side < 0 else [corners[1], corners[0], corners[3], corners[2]], rng, 6, 8, 11, holes, tint, 14, burn)
    if not burnt:
        # The back wall, and one flap of the door that still hangs
        sheet(p, [back_top, back_top, (back, half, 3), (back, -half, 3)], rng, 4, 4, 0, 0.05, tuple(c * 0.7 for c in tint))
        sheet(p, [(-2, -4, height - 6), (-2, 2, height - 6), (-14, -half * 0.36, 6), (-26, -half * 1.02, 6)], rng, 5, 3, 4, 0.0, tint, 12)
    for side in (-1, 1):
        for x in (0, back):
            peg = (x + (-46 if x == 0 else 46), side * (half + 48), 0)
            if rng.random() < 0.8:
                p.add(shapes.tube([(x, side * half * 0.5, height * 0.5), peg], [1.3, 1.3], 4), "wood_planks", tint=(0.8, 0.7, 0.6))
            p.add(shapes.cylinder(3.5, 22, 2.5, 5), "wood_planks", (peg[0], peg[1], -4), (0, 14 if x else -14, 0), tint=OLD_WOOD)
    bedroll(p, (70, half * 0.36, 0), rng)
    return p


def bedroll(p, at, rng):
    p.add(shapes.box(130, 56, 9, 0.3), "tent_cloth", (at[0], at[1], 5), (0, 0, rng.uniform(-14, 14)), tint=RUST)
    p.add(shapes.ball(13, 24, 9, 9, 5), "tent_cloth", (at[0] + 58, at[1], 13), tint=(0.8, 0.76, 0.76))


def wagon_wheel(p, at, radius, rot, tint=OLD_WOOD, missing=0):
    """In the X-Z plane before it is turned."""
    put = lambda shape, material, offset, turn=(0, 0, 0), color=tint: p.add(([shapes.rotate(tuple(a + b for a, b in zip(shapes.rotate(v, turn), offset)), rot) for v in shape[0]], shape[1]), material, at, tint=color)
    for i in range(12 - missing):
        a = math.tau * (i + 0.5) / 12
        put(shapes.box(11, 10, radius * 0.56, 0.08), "wood_planks", (math.cos(a) * radius, 0, math.sin(a) * radius), (0, -math.degrees(a), 0))
        if i % 2 == 0:
            put(shapes.box(radius * 0.95, 6, 7, 0.05), "wood_planks", (math.cos(a) * radius * 0.5, 0, math.sin(a) * radius * 0.5), (0, -math.degrees(a), 0))
    put(shapes.box(20, 20, 20, 0.25), "iron", (0, 0, 0), (0, 45, 0), IRON)


def cart():
    """Lost a wheel and came down on its corner. Along Y, about 330 long with its shafts."""
    p, rng = Part("Cart"), random.Random(71)
    tilt = (11, -5, 0)

    def put(shape, material, offset, tint=OLD_WOOD, rot=(0, 0, 0)):
        verts = [shapes.rotate(tuple(a + b for a, b in zip(shapes.rotate(v, rot), offset)), tilt) for v in shape[0]]
        p.add((verts, shape[1]), material, (0, 0, 52), tint=tint)

    for i in range(6):
        put(shapes.box(21, 230, 7, 0.08), "wood_planks", (-55 + i * 22, 0, 0))
    for x in (-66, 66):
        for z in (17, 38):
            put(shapes.box(6, 230 if z < 20 or x > 0 else 150, 17, 0.1), "wood_planks", (x, 0 if z < 20 or x > 0 else 36, z), (0.75, 0.62, 0.58))
        for y in (-108, 0, 108):
            put(shapes.box(9, 9, 62, 0.05), "wood_planks", (x * 1.04, y, 22))
    put(shapes.box(126, 6, 42, 0.05), "wood_planks", (0, 113, 24), (0.75, 0.62, 0.58))
    for x in (-34, 34):
        put(shapes.box(9, 170, 9, 0.08), "wood_planks", (x, -195, -6), rot=(4, 0, 0))
    put(shapes.box(170, 11, 11, 0.05), "wood_planks", (0, 20, -10))
    wagon_wheel(p, (84, 22, 46), 46, (0, 12, 90))
    wagon_wheel(p, (-128, 74, 9), 46, (90, 6, 20), missing=2)
    # What it carried
    for x, y, s in ((-24, 70, 1.0), (22, 82, 0.9), (4, 40, 1.05)):
        put(shapes.ball(24 * s, 28 * s, 20 * s, 9, 6), "tent_cloth", (x, y, 20), (0.86, 0.72, 0.6))
    corpse_into(p, (-30, -30, 62), rng, 74, seat=True)
    return p


def campfire(pot=True):
    """Ring of stones, burning logs, and what is left of a meal. Flame and light come from the stage."""
    p, rng = Part("Campfire" if pot else "Firepit"), random.Random(72)
    for i in range(11):
        a = math.tau * i / 11
        p.add(shapes.rock(15, 13, 11, i + 80, 0.25, 7, 5), "cliff_rock", (math.cos(a) * 50, math.sin(a) * 50, 6), (0, 0, i * 40), tint=(0.8, 0.72, 0.72))
    p.add(shapes.cylinder(44, 4, 40, 12), "bark_dead", (0, 0, 0), tint=(0.12, 0.1, 0.11))
    for i in range(6):
        a = math.tau * i / 6 + 0.3
        limb(p, [(math.cos(a) * 42, math.sin(a) * 42, 7), (math.cos(a) * 5, math.sin(a) * 5, 30)], [8, 6.5], 7, tint=CHARRED, rng=rng)
    for i in range(16):
        a, r = rng.uniform(0, math.tau), rng.uniform(0, 30)
        p.add(shapes.rock(7, 6, 5, i, 0.3, 6, 4), "lamp", (math.cos(a) * r, math.sin(a) * r, 6 + rng.uniform(0, 5)), tint=(1, 0.4, 0.15))
    if pot:
        for side in (-1, 1):
            for lean in (-1, 1):
                p.add(shapes.tube([(lean * 22, side * 72, 0), (-lean * 5, side * 72, 132)], [3.4, 2.8], 6), "wood_planks", tint=CHARRED)
        p.add(shapes.tube([(0, -84, 122), (0, 84, 122)], [3, 3], 6), "iron", tint=IRON)
        # Nobody was cooking soup
        for y, r in ((-20, 13), (8, 15), (32, 12)):
            p.add(shapes.rock(r * 0.9, r * 1.1, r, int(r), 0.2, 9, 6), "flesh", (0, y, 121), tint=(0.8, 0.55, 0.5), smooth=True)
        p.add(shapes.tube([(0, 20, 118), (-6, 24, 98), (-3, 28, 82)], [6, 5, 4], 7), "skin", tint=(0.6, 0.35, 0.3), smooth=True)
        p.add(shapes.box(6, 9, 10, 0.2), "skin", (-3, 29, 77), tint=(0.6, 0.35, 0.3), smooth=True)
    return p


def well():
    p, rng = Part("Well"), random.Random(73)
    for level in range(4):
        for i in range(12):
            a = math.tau * (i + 0.5 * (level % 2)) / 12
            p.add(stone(27, 38, 21, 0.08), "wall_trim", (math.cos(a) * 72, math.sin(a) * 72, 10 + level * 20.5), (0, 0, math.degrees(a)), tint=(0.9, 0.86, 0.9))
    p.add(shapes.cylinder(62, 2, 62, 14), "blood_water", (0, 0, 58))
    for side in (-1, 1):
        p.add(shapes.box(13, 13, 215, 0.05), "wood_planks", (0, side * 84, 107), tint=OLD_WOOD)
        p.add(shapes.box(10, 10, 70, 0.05), "wood_planks", (0, side * 62, 188), (side * 42, 0, 0), tint=OLD_WOOD)
    p.add(shapes.tube([(0, -96, 168), (0, 96, 168)], [6.5, 6.5], 8), "wood_planks", tint=OLD_WOOD)
    p.add(shapes.lathe([(0, -16), (10, -16), (10, 16), (0, 16)], 9), "tent_cloth", (0, 0, 168), (90, 0, 0), tint=(0.7, 0.6, 0.5))
    for side in (-1, 1):
        for i in range(5):
            if (side, i) not in ((-1, 1), (-1, 3)):
                at = (side * 40, -88 + i * 44, 226 + rng.uniform(-3, 3))
                p.add(shapes.box(104, 41, 5, 0.1), "wood_planks", at, (rng.uniform(-3, 3), side * 38, rng.uniform(-3, 3)), tint=(0.6, 0.48, 0.46))
    # The rope still holds what was drawn up last
    p.add(shapes.tube([(0, 0, 160), (0, 0, 122)], [2, 2], 5), "tent_cloth", tint=(0.8, 0.7, 0.55))
    p.add(shapes.lathe([(0, 0), (15, 0), (19, 28), (17, 28), (0, 24)], 10), "wood_planks", (0, 0, 92), tint=(0.8, 0.5, 0.45))
    severed_head(p, (0, 0, 118), rng, 0.9, 10)
    for y, reach in ((-30, 24), (18, 34)):
        p.add(shapes.tube([(-52, y, 78), (-76, y + 2, 95), (-92, y + 3, 84), (-95, y + 4, 84 - reach)], [5, 5.4, 4.6, 3.6], 7), "skin", smooth=True)
        p.add(shapes.box(6, 10, 12, 0.25), "skin", (-95, y + 4, 79 - reach), smooth=True)
    return p


def palisade(seed, width=210):
    """Sharpened stakes along Y, some broken."""
    p, rng = Part(f"Palisade{seed}"), random.Random(seed + 730)
    count = round(width / 27)
    for i in range(count):
        h = rng.uniform(150, 195) * (0.45 if rng.random() < 0.18 else 1)
        y = -width / 2 + width * (i + 0.5) / count
        limb(p, [(0, y, -8), (rng.uniform(-3, 3), y, h), (0, y + rng.uniform(-3, 3), h + 26)], [13, 12, 1.5], 7, tint=(0.85, 0.72, 0.68), rng=rng)
    for z in (52, 116):
        p.add(shapes.box(9, width, 10, 0.1), "wood_planks", (-13, 0, z), (rng.uniform(-2, 2), 0, 0), tint=OLD_WOOD)
    return p


def barricade(seed):
    """Crossed stakes on a beam along Y. Stops horses, and stopped somebody."""
    p, rng = Part(f"Barricade{seed}"), random.Random(seed + 740)
    limb(p, [(0, -110, 46), (0, 0, 48), (0, 110, 44)], [9, 9, 8], 7, tint=OLD_WOOD, rng=rng)
    for i in range(6):
        y, lean = -95 + i * 38, 1 if i % 2 else -1
        limb(p, [(-lean * 46, y, -4), (0, y + 3, 48), (lean * 48, y + 6, 104), (lean * 58, y + 7, 116)], [7, 6.5, 5.5, 0.6], 6, tint=OLD_WOOD, rng=rng)
    if seed % 2:
        corpse_into(p, (-52, 20, 84), rng, 100, drape=True)
    return p


def lantern_post(seed=1):
    """A crooked branch with a lamp. The lamp hangs 58 in front of the post (-X) at Z = 178."""
    p, rng = Part(f"LanternPost{seed}"), random.Random(seed + 750)
    limb(p, [(0, 0, -10), (3, 2, 90), (0, -2, 190), (-18, 0, 226), (-58, 0, 230)], [9, 7.5, 6.5, 5, 3], 7, tint=(0.8, 0.68, 0.66), rng=rng, rough=0.08)
    p.add(shapes.tube([(-54, 0, 229), (-58, 0, 204)], [1.6, 1.6], 4), "iron", tint=IRON)
    p.add(shapes.box(17, 17, 27, 0.05), "lamp", (-58, 0, 182))
    p.add(shapes.cone(18, 15, 6), "iron", (-58, 0, 196), tint=IRON)
    p.add(shapes.box(22, 22, 5, 0.05), "iron", (-58, 0, 166), tint=IRON)
    for x in (-9, 9):
        for y in (-9, 9):
            p.add(shapes.box(3, 3, 28, 0.0), "iron", (-58 + x, y, 182), tint=IRON)
    for i in range(5):
        p.add(shapes.rock(15, 13, 10, i + 20, 0.25, 7, 5), "cliff_rock", (math.cos(i * 1.3) * 15, math.sin(i * 1.3) * 15, 3))
    return p


def signpost():
    p, rng = Part("Signpost"), random.Random(76)
    limb(p, [(0, 0, -10), (2, 0, 110), (0, 3, 214)], [9, 8, 7], 7, tint=OLD_WOOD, rng=rng)
    for z, yaw, w in ((184, 10, 108), (150, -14, 92)):
        p.add(shapes.box(6, w, 25, 0.12), "wood_planks", (-9, w * 0.24 * (1 if yaw > 0 else -1), z), (rng.uniform(-6, 6), 0, yaw), tint=(0.95, 0.82, 0.74))
    skull(p, (0, 3, 210), 1.1, 12, 6)
    p.add(shapes.tube([(-13, 34, 176), (-14, 35, 150), (-13, 34, 138)], [5, 3, 0.5], 5), "flesh", smooth=True)
    return p


def milestone():
    p = Part("Milestone")
    p.add(shapes.box(30, 52, 92, 0.12), "wall_trim", (0, 0, 40), (3, -6, 0))
    p.add(shapes.box(44, 70, 16, 0.12), "wall_trim", (0, 0, 5))
    rng = random.Random(5)
    for i in range(4):
        h = rng.uniform(9, 20)
        x, y = -24 + rng.uniform(-6, 6), -24 + i * 15
        p.add(shapes.cylinder(3.6, h, 3.2, 7), "wax", (x, y, 11))
        p.add(shapes.ball(1.6, 1.6, 4.2, 6, 5), "lamp", (x, y, h + 15))
    return p


def cairn(seed):
    """A grave of piled stones with a cross of sticks."""
    p, rng = Part(f"Cairn{seed}"), random.Random(seed + 770)
    for i in range(22):
        t = rng.random()
        x, y = rng.uniform(-28, 28) * (1 - t * 0.4), rng.uniform(-68, 68) * (1 - t * 0.35)
        p.add(shapes.rock(17, 15, 11, i, 0.25, 7, 5), "cliff_rock", (x, y, 5 + t * 22), (0, 0, rng.uniform(0, 360)))
    p.add(shapes.box(7, 8, 92, 0.1), "wood_planks", (6, 58, 58), (6, rng.uniform(-8, 8), 0), tint=OLD_WOOD)
    p.add(shapes.box(6, 48, 7, 0.1), "wood_planks", (2, 58, 82), (8, 0, 0), tint=OLD_WOOD)
    return p


def kerb(seed, length=240):
    """Edge stones of the old road, along Y, half sunk."""
    p, rng = Part(f"Kerb{seed}"), random.Random(seed + 780)
    y = -length / 2
    while y < length / 2 - 20:
        w = rng.uniform(34, 66)
        if rng.random() < 0.78:
            p.add(stone(25, w - 5, 26, 0.12), "wall_trim", (rng.uniform(-6, 6), y + w / 2, rng.uniform(-3, 6)), (rng.uniform(-8, 8), rng.uniform(-10, 10), rng.uniform(-9, 9)), tint=(0.86, 0.84, 0.92))
        y += w
    return p


def boulder(seed, size=80):
    p, rng = Part(f"Boulder{seed}"), random.Random(seed + 790)
    for i, (x, y, s) in enumerate(((0, 0, 1.0), (-0.5, 0.9, 0.55), (0.3, -0.95, 0.45))):
        shade = lambda z, s=s: 0.5 + 0.5 * min(1.0, max(0.0, (z + size * s * 0.6) / (size * s)))
        p.add(shapes.rock(size * s, size * s * 1.1, size * s * 0.8, seed * 9 + i, 0.24, 9, 7), "cliff_rock", (x * size, y * size, size * s * 0.36), (0, 0, rng.uniform(0, 360)), shade=shade)
    return p


# The dead. Bulky heads and hands, like everybody in this game.

def severed_head(p, at, rng, size=1.0, yaw=0.0, lean=0.0):
    put = lambda shape, material, offset, tint=(1, 1, 1): p.add(([tuple(c * size for c in v) for v in shape[0]], shape[1]), material, tuple(a + b for a, b in zip(at, shapes.rotate(tuple(c * size for c in offset), (0, lean, yaw)))), (0, lean, yaw), tint=tint, smooth=True)
    put(shapes.ball(14, 13, 15, 10, 7), "skin", (0, 0, 14), (0.9, 0.86, 0.88))
    hair = rng.choice(((0.2, 0.14, 0.13), (0.36, 0.24, 0.17), (0.5, 0.48, 0.5)))
    put(shapes.rock(15.5, 14.5, 12, rng.randrange(999), 0.14, 9, 6), "tent_cloth", (3.5, 0, 20), hair)
    for side in (-1, 1):
        put(shapes.ball(3.2, 3.2, 3.6, 6, 5), "iron", (-11.6, side * 5, 15), (0.03, 0.02, 0.03))
    put(shapes.box(4, 8, 5, 0.3), "flesh", (-11.8, 0, 6), (0.4, 0.4, 0.4))
    put(shapes.rock(8, 8, 6, 5, 0.3, 8, 5), "flesh", (1, 0, 0))


def body(p, joints, rng, cloth=(0.7, 0.56, 0.5), sack=False, wounds=2, lost=(), head=True):
    """A ragged refugee from its joints: head, neck, hip, and hand, elbow, knee, foot for L and R."""
    j = joints
    mid = tuple((a + b) / 2 for a, b in zip(j["neck"], j["hip"]))
    tube = lambda points, radii, material, tint=(1, 1, 1), sides=8: p.add(shapes.tube(points, radii, sides), material, tint=tint, smooth=True)
    limb(p, [j["neck"], tuple((a * 2 + b) / 3 for a, b in zip(j["neck"], mid)), mid, j["hip"], tuple(b + (b - a) * 0.28 for a, b in zip(mid, j["hip"]))], [8, 19, 18, 17, 20], 9, "tent_cloth", cloth, 0.06, rng)
    down = shapes._normal(shapes._sub(j["hip"], j["neck"]))
    for side in "LR":
        shoulder = tuple(a + d * 9 + (b - a) * 0.14 for a, b, d in zip(j["neck"], j["elbow" + side], down))
        limb(p, [shoulder, j["elbow" + side]], [8.5, 7.5], 7, "tent_cloth", tuple(c * 0.85 for c in cloth), 0.05, rng)
        if "hand" + side in lost:
            stump_at(p, j["elbow" + side], shoulder, 7, rng)
        else:
            tube([j["elbow" + side], j["hand" + side]], [5.4, 4.2], "skin")
            p.add(shapes.ball(6, 6, 7, 7, 5), "skin", j["hand" + side], smooth=True)
        thigh = tuple(a + (b - a) * 0.12 for a, b in zip(j["hip"], j["knee" + side]))
        limb(p, [thigh, j["knee" + side]], [10, 8.5], 7, "tent_cloth", tuple(c * 0.55 for c in cloth), 0.05, rng)
        if "foot" + side in lost:
            stump_at(p, j["knee" + side], thigh, 8.5, rng)
        else:
            tube([j["knee" + side], j["foot" + side]], [6.4, 5], "skin", (0.8, 0.75, 0.78))
            ahead = tuple(a + b for a, b in zip(j["foot" + side], (-7, 0, -4)))
            p.add(shapes.ball(11, 6, 5, 7, 5), "skin", ahead, smooth=True)
    if head:
        turn = shapes._normal(shapes._sub(j["head"], j["neck"]))
        tube([j["neck"], j["head"]], [6, 6], "skin")
        if sack:
            p.add(shapes.rock(17, 16, 19, rng.randrange(999), 0.1, 9, 7), "tent_cloth", j["head"], tint=(0.95, 0.85, 0.72), smooth=True)
            face = tuple(a + b for a, b in zip(j["head"], (-14, 0, 0)))
            p.add(shapes.ball(5, 9, 8, 7, 5), "flesh", face, tint=(0.6, 0.6, 0.6), smooth=True)
        else:
            severed_head(p, tuple(h - t * 14 for h, t in zip(j["head"], (0, 0, 1))), rng, 1.0, rng.uniform(-25, 25), rng.uniform(-10, 25))
    else:
        stump_at(p, j["neck"], mid, 9, rng)
    for _ in range(wounds):
        t = rng.uniform(0.2, 0.9)
        at = tuple(a + (b - a) * t for a, b in zip(j["neck"], j["hip"]))
        p.add(shapes.rock(8, 9, 11, rng.randrange(999), 0.3, 8, 5), "flesh", (at[0] - 13, at[1] + rng.uniform(-8, 8), at[2]), smooth=True)


def stump_at(p, at, inner, radius, rng):
    away = shapes._normal(shapes._sub(at, inner))
    p.add(shapes.rock(radius * 1.05, radius * 1.05, radius, rng.randrange(999), 0.28, 8, 5), "flesh", at, smooth=True)
    p.add(shapes.tube([at, tuple(a + d * radius * 1.7 for a, d in zip(at, away))], [2.8, 2.4], 6), "bone", smooth=True)
    p.add(shapes.tube([at, tuple(a + d * radius + b for a, d, b in zip(at, away, (3, 3, -9))), tuple(a + d * radius + b for a, d, b in zip(at, away, (4, 4, -20)))], [3, 2, 0.6], 5), "flesh", smooth=True)


def guts(p, at, length, rng):
    points = [tuple(a + b for a, b in zip(at, (-6 - 5 * math.sin(k * 1.1), 9 * math.sin(k * 1.7), -length * k / 9))) for k in range(10)]
    p.add(shapes.tube(points, [3] + [5.4, 4.4] * 4 + [2], 7), "guts", smooth=True)
    p.add(shapes.rock(13, 13, 10, 7, 0.3, 8, 5), "flesh", tuple(a + b for a, b in zip(at, (-5, 0, 2))), smooth=True)


def hanged(seed, rope=110):
    """Origin at the branch. The body is about 170 long and starts where the rope ends."""
    p, rng = Part(f"Hanged{seed}"), random.Random(seed + 800)
    sway = rng.uniform(-5, 5)
    p.add(shapes.tube([(0, 0, 4), (0, sway * 0.4, -rope * 0.5), (0, sway, -rope)], [2.4, 2.2, 2.2], 5), "tent_cloth", tint=(0.85, 0.72, 0.55))
    p.add(shapes.lathe([(10, -3), (14, -3), (14, 3), (10, 3)], 8), "tent_cloth", (0, sway, -rope - 20), (0, 20, 0), tint=(0.85, 0.72, 0.55))
    z = -rope - 24
    at = lambda x, y, d: (x + rng.uniform(-3, 3), sway + y + rng.uniform(-3, 3), z - d)
    joints = {"head": (-7, sway + rng.choice((-8, 8)), z + 9), "neck": (2, sway, z), "hip": at(0, 0, 66), "elbowL": at(3, -24, 34), "elbowR": at(3, 24, 34), "handL": at(-3, -23, 67), "handR": at(-3, 23, 67),
              "kneeL": at(-4, -10, 104), "kneeR": at(-2, 10, 106), "footL": at(4, -9, 143), "footR": at(5, 9, 146)}
    lost = ((), ("footR",), ("handL", "footL"), ("footL", "footR"))[seed % 4]
    body(p, joints, rng, ((0.7, 0.56, 0.5), (0.5, 0.5, 0.6), (0.78, 0.68, 0.56), (0.56, 0.4, 0.38))[seed % 4], sack=seed % 3 == 0, wounds=2, lost=lost)
    if seed % 2:
        guts(p, (-12, sway, z - 58), 74, rng)
    return p


def impaled(seed, height=250):
    """A stake with a man on it."""
    p, rng = Part(f"Impaled{seed}"), random.Random(seed + 830)
    limb(p, [(0, 0, -10), (0, 0, height * 0.6), (2, 0, height), (0, 0, height + 34)], [9, 7.5, 6, 0.8], 7, tint=OLD_WOOD, rng=rng)
    z, side = height * 0.56, rng.choice((-1, 1))
    at = lambda x, y, d: (x + rng.uniform(-4, 4), y + rng.uniform(-4, 4), z + d)
    joints = {"head": (-22, side * 8, z + 74), "neck": (-6, 0, z + 62), "hip": (0, 0, z), "elbowL": at(-8, -30, 34), "elbowR": at(-8, 30, 36), "handL": at(-20, -34, 0), "handR": at(-16, 36, 4),
              "kneeL": at(-22, -20, -34), "kneeR": at(-20, 20, -36), "footL": at(-8, -22, -76), "footR": at(-6, 22, -78)}
    body(p, joints, rng, ((0.62, 0.5, 0.48), (0.5, 0.5, 0.6), (0.75, 0.62, 0.5))[seed % 3], wounds=2, lost=((), ("handR",), ("footL",))[seed % 3], head=seed % 4 != 3)
    p.add(shapes.rock(15, 13, 12, 6, 0.3, 8, 5), "flesh", (-8, 0, z + 44), smooth=True)
    guts(p, (-10, 0, z + 14), 88, rng)
    p.add(shapes.cylinder(8.6, height * 0.42, 8.8, 7), "cloth", (0, 0, height * 0.12), tint=(0.42, 0.3, 0.3))
    for i in range(5):
        p.add(shapes.rock(16, 13, 10, i + 11, 0.25, 7, 5), "cliff_rock", (math.cos(i * 1.26) * 19, math.sin(i * 1.26) * 19, 3))
    return p


def corpse_into(p, at, rng, yaw=0.0, seat=False, drape=False, lost=(), head=True, cloth=None):
    """Somebody lying on their back, sitting against something, or hanging over it."""
    r = lambda k=5: rng.uniform(-k, k)
    if seat:
        joints = {"head": (-10, 6, 74), "neck": (0, 0, 58), "hip": (-8, 0, 8), "elbowL": (-14, -27, 34), "elbowR": (-8, 28, 32), "handL": (-32, -30, 8), "handR": (-26, 34, 6), "kneeL": (-48, -15, 22), "kneeR": (-44, 17, 10), "footL": (-80, -17, 5), "footR": (-80, 24, 5)}
    elif drape:
        joints = {"head": (-34, 6, -30), "neck": (-22, 0, -16), "hip": (22, 0, 14), "elbowL": (-32, -28, -28), "elbowR": (-32, 28, -28), "handL": (-38, -30, -58), "handR": (-40, 32, -56), "kneeL": (52, -12, 0), "kneeR": (54, 12, -2), "footL": (62, -12, -36), "footR": (62, 14, -38)}
    else:
        joints = {"head": (74, r(10), 13), "neck": (56, 0, 13), "hip": (-6, 0, 13), "elbowL": (38, -36 + r(), 8), "elbowR": (52, 38 + r(), 8), "handL": (12 + r(14), -50 + r(), 6), "handR": (78 + r(14), 56 + r(), 6), "kneeL": (-44, -18 + r(), 16), "kneeR": (-40, 22 + r(), 10), "footL": (-80, -20 + r(10), 7), "footR": (-74, 34 + r(10), 7)}
    joints = {k: tuple(a + b for a, b in zip(shapes.rotate(v, (0, 0, yaw)), at)) for k, v in joints.items()}
    body(p, joints, rng, cloth or rng.choice(((0.7, 0.56, 0.5), (0.5, 0.5, 0.6), (0.78, 0.68, 0.56))), wounds=0, lost=lost, head=head)
    belly = tuple(a + (b - a) * 0.6 for a, b in zip(joints["neck"], joints["hip"]))
    p.add(shapes.rock(15, 15, 9, rng.randrange(999), 0.3, 9, 5), "flesh", (belly[0], belly[1], belly[2] + 13), smooth=True)


def corpse(seed):
    p, rng = Part(f"Corpse{seed}"), random.Random(seed + 860)
    corpse_into(p, (0, 0, 0), rng, 0, lost=((), ("footL",), ("handR", "footR"), ("handL",))[seed % 4], head=seed % 4 != 2)
    # It was opened, and something pulled
    points = [(4 - k * 7, 24 + k * 6 + 8 * math.sin(k * 1.4), 6 + 5 * (k == 0)) for k in range(9)]
    p.add(shapes.tube(points, [3] + [5.2, 4.2] * 3 + [4, 1.5], 7), "guts", smooth=True)
    for i in range(3):
        p.add(shapes.tube([(20 + i * 9, -13, 17), (20 + i * 9, -4, 30), (22 + i * 9, 6, 31)], [2, 2, 1.2], 5), "bone", smooth=True)
    return p


def body_heap(seed):
    """What the camp was swept together into."""
    p, rng = Part(f"BodyHeap{seed}"), random.Random(seed + 880)
    for i, (x, y, z, yaw) in enumerate(((0, -40, 0, 20), (10, 45, 0, 160), (-20, 5, 24, 80), (15, -10, 40, 250), (-8, 28, 56, 335))):
        corpse_into(p, (x, y, z), rng, yaw + rng.uniform(-20, 20), lost=("handL",) if i % 2 else ("footR",), head=i != 3)
    for i in range(5):
        a = i * 1.3
        severed_head(p, (-62 + 12 * math.sin(a * 2), -80 + i * 38, 0), rng, 0.95, rng.uniform(-60, 60), rng.uniform(-25, 40))
    return p


def flayed_rack(seed=1):
    """A frame with a hide stretched on it. The hide has hands."""
    p, rng = Part("FlayedRack"), random.Random(seed + 890)
    for y in (-62, 62):
        limb(p, [(0, y, -8), (8, y, 195)], [7, 6], 7, tint=OLD_WOOD, rng=rng)
    for z in (24, 178):
        limb(p, [(4, -78, z), (4, 78, z)], [5.5, 5.5], 7, tint=OLD_WOOD, rng=rng)
    outline = [(-12, 168), (12, 168), (16, 150), (52, 164), (54, 150), (28, 120), (24, 84), (40, 34), (26, 32), (0, 70), (-26, 32), (-40, 34), (-24, 84), (-28, 120), (-54, 150), (-52, 164), (-16, 150)]
    centre = (0, 105)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        tri = [(-3, *centre), (-3, *a), (-3, *b)]
        for order in (1, -1):
            p.face(tri[::order], [(0, 0)] * 3, "skin", [(1.0, 0.62, 0.55), (0.75, 0.3, 0.28), (0.75, 0.3, 0.28)][::order])
    for y, z in ((-52, 164), (52, 164), (-40, 34), (40, 34), (-12, 168), (12, 168)):
        far = (4, 62 * (1 if y > 0 else -1), z) if abs(y) > 20 else (4, y, 178)
        p.add(shapes.tube([(-3, y, z), far], [1.4, 1.4], 4), "tent_cloth", tint=(0.8, 0.7, 0.55))
    p.add(shapes.rock(24, 40, 10, 4, 0.3, 9, 5), "flesh", (-8, 0, 3), smooth=True)
    return p


def hanging_tree(seed, height=620, bodies=3):
    """A dead tree with long level arms towards the sides, and those who hang from them."""
    p, rng = Part(f"HangingTree{seed}"), random.Random(seed + 330)
    trunk, _ = curve((0, 0, -20), (0, 0, 1), height * 0.86, 6, rng, 0.12, (0, 0, 0.1))
    limb(p, trunk, [height * r for r in (0.08, 0.055, 0.047, 0.043, 0.038, 0.03, 0.018)], 10, rough=0.2, rng=rng, tint=PALE)
    flat_roots(p, 7, height * 0.3, height * 0.03, rng, PALE, rise=height * 0.08)
    for i in range(bodies):
        side = 1 if i % 2 else -1
        start, reach = trunk[4 if i < 2 else 5], height * (0.42 if i < 2 else 0.3)
        arm, end = curve(start, (-0.25, side, 0.2), reach, 5, rng, 0.14, (0, 0, -0.03))
        limb(p, arm, [height * r for r in (0.034, 0.028, 0.024, 0.019, 0.013, 0.006)], 7, rough=0.16, rng=rng, tint=PALE)
        for k in (2, 3, 4):
            twig, _ = curve(arm[k], (rng.uniform(-0.5, 0.5), side * 0.6, 0.9), height * 0.17, 4, rng, 0.3)
            limb(p, twig, [height * 0.013 * (1 - 0.2 * q) for q in range(5)], 5, rng=rng, tint=PALE)
        merge(p, hanged(seed * 3 + i, 60 + 45 * (i % 3)), arm[4], rng.uniform(-25, 25))
    for i in range(5):
        twig, _ = curve(trunk[-1 - i % 2], (rng.uniform(-0.7, 0.7), rng.uniform(-1, 1), 0.8), height * 0.24, 4, rng, 0.3)
        limb(p, twig, [height * 0.016 * (1 - 0.2 * q) for q in range(5)], 6, rng=rng, tint=PALE)
    return p


def great_oak():
    """The dead oak of the grove. A hollow trunk with a mouth towards the camera, and arms for the hanged."""
    p, rng = Part("Oak"), random.Random(99)
    tint = (0.92, 0.8, 0.82)
    trunk = [(0, 0, -30), (10, 5, 70), (22, -8, 200), (30, 6, 330), (24, 24, 450), (10, 10, 560)]
    limb(p, trunk, [250, 176, 146, 138, 150, 120], 16, tint=tint, rough=0.13, rng=rng, shade=lambda z: 0.75 + 0.25 * min(1, max(0, z / 300)))
    flat_roots(p, 13, 560, 40, rng, tint, rise=120)
    # The mouth: a deep split with torn lips, dark at the rim and red in the throat. What glows in it is not fire.
    lips = [(-190, -6, 62), (-176, -58, 120), (-164, -82, 205), (-152, -62, 300), (-146, -4, 366), (-152, 60, 296), (-166, 86, 200), (-180, 60, 116)]
    throat = (-150, 2, 196)
    for a, b in zip(lips, lips[1:] + lips[:1]):
        inner = [tuple(t + (q - t) * 0.36 for q, t in zip(w, throat)) for w in (a, b)]
        dark, red = (0.06, 0.04, 0.05), (0.34, 0.1, 0.1)
        p.face([b, inner[1], inner[0], a], [(0, 0)] * 4, "cloth", [dark, red, red, dark])
        p.face([inner[1], throat, inner[0]], [(0, 0)] * 3, "crystal", [(0.5, 0.5, 0.5)] * 3)
        limb(p, [a, tuple((q + w) / 2 + rng.uniform(-9, 3) for q, w in zip(a, b)), b], [19, 24, 19], 7, tint=(0.8, 0.64, 0.64), rough=0.2, rng=rng)
    for i in range(14):
        x, y, z = lips[i % 8]
        reach = shapes._normal(shapes._sub(throat, (x, y, z)))
        root = (x - 12, y + rng.uniform(-22, 22), z)
        p.add(shapes.tube([root, tuple(q + d * rng.uniform(40, 74) - 10 * (k == 0) for k, (q, d) in enumerate(zip(root, reach)))], [9, 0], 6), "bone", tint=(0.9, 0.78, 0.66))
    # A tongue of roots and men that hangs out of it
    for i in range(5):
        y = -34 + i * 17
        path = [(-158, y, 120), (-205, y * 1.2, 96), (-226, y * 1.5, 48), (-262 - 14 * (i % 2), y * 2.1, 10), (-330 - 22 * (i % 3), y * 2.8, -4)]
        p.add(shapes.tube(path, [13, 14, 12, 10, 3], 7), "flesh" if i % 2 else "guts", tint=(0.75, 0.6, 0.6), smooth=True)
    for y, z, turn in ((-26, 104, 15), (30, 96, -20)):
        severed_head(p, (-204, y, z), rng, 1.15, turn, 20)
    # Two knots above it look down
    for y in (-66, 74):
        limb(p, [(-118, y, 430), (-150, y * 0.98, 424)], [44, 33], 9, tint=(0.7, 0.56, 0.58), rough=0.15, rng=rng)
        p.add(shapes.ball(8, 22, 14, 9, 6), "crystal", (-150, y * 0.98, 422), (18 if y > 0 else -18, 0, 0))
    hooks = []

    def arm(start, direction, length, radius, depth):
        points, end = curve(start, direction, length, 6, rng, 0.2, (0, 0, -0.02))
        limb(p, points, [radius * (1 - 0.14 * k) for k in range(7)], 9 if depth == 2 else 6, tint=tint, rough=0.15, rng=rng)
        if depth == 2:
            hooks.extend(points[3:6:2])
        if depth:
            for k in (3, 4, 5, 6):
                bent = (end[0] + rng.uniform(-0.6, 0.6), end[1] + rng.uniform(-0.8, 0.8), rng.uniform(-0.05, 0.8))
                arm(points[k], bent, length * rng.uniform(0.36, 0.55), radius * (1 - 0.14 * k) * 0.66, depth - 1)

    for y, z, length in ((-1, 0.36, 640), (1, 0.32, 660), (-0.75, 0.95, 520), (0.7, 1.0, 540)):
        arm((8, y * 60, 520 if z < 0.5 else 560), (-0.42 if z < 0.5 else 0.1, y, z), length, 62 if z < 0.5 else 52, 2)
    arm((10, 0, 560), (0.3, 0.1, 1), 420, 50, 1)
    for i, at in enumerate(hooks):
        merge(p, hanged(20 + i, 50 + 38 * (i * 2 % 5)), at, rng.uniform(-30, 30))
    return p
