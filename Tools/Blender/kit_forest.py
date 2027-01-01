"""The Blackwood's building kit in plain Python (no bpy): trees, thorns, camp and the dead. Continues kit.py.

Centimetres, Z up, +X is up the screen. Props stand on their origin unless noted. Crowns carry leaf cards that face the
camera, which never turns, so red trees, bushes and shrubs may only be placed with a small yaw.
"""

import math
import random

import deadkit
import growth
import kit
import rpg_mesh as shapes
from kit import IRON, OLD_WOOD, Part, bone_stick, skull, stone

kit.TILE.update({"bark_dead": 230, "leaves_red": 250, "forest_floor": 470, "forest_road": 480, "tent_cloth": 300})

CHARRED = (0.34, 0.3, 0.32)
PALE, RUST = (0.9, 0.84, 0.86), (0.75, 0.42, 0.36)


# Building blocks

def limb(part, points, radii, sides=8, material="bark_dead", tint=(1, 1, 1), rough=0.0, rng=random, shade=None):
    """A log, pole or root with the bark on, both ends cut. rough makes it gnarled. sides is what it had before: it gets more."""
    bark = material in ("bark_dead", "bone_wall")
    own = growth.own_rng(points[0], radii)
    sides = max(7, round(sides * 1.45))
    rings = growth.bole(part, growth.path(points, 1 if len(points) > 7 else 2 if len(points) > 3 else 3), radii, sides, (0.11 if bark else 0.05) + rough * 0.3, own, material, tint, (lambda q: shade(q[2])) if shade else None)
    if radii[0] > 2.5:
        growth.put(part, rings[0], [tuple(range(sides - 1, -1, -1))], material, None, [0.6] * sides, None, tint, rng=own)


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
    """A twisted trunk under a crown of blood-red cushions, with sky between them."""
    p, rng = Part(f"RedTree{seed}"), random.Random(seed + 100)
    trunk, _ = curve((0, 0, -20), (0.02, 0.05, 1), height * 0.62, 6, rng, 0.16, (0, 0, 0.12))
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 7 for i in range(7)]
    knots = [(rng.uniform(0.22, 0.6), rng.uniform(0, math.tau), height * rng.uniform(0.02, 0.03)) for _ in range(3)]
    dim = lambda q: 1.0 - 0.5 * max(0.0, q[2] / height)
    growth.bole(p, growth.path(trunk, 4), [height * r for r in (0.058, 0.05, 0.043, 0.04, 0.036, 0.03, 0.022)], 18, 0.17, rng, shade=dim, flare=(height * 0.17, 0.7, feet), knots=knots, moss=0.42)
    for i, a in enumerate(feet):
        growth.root(p, (math.cos(a) * height * 0.05, math.sin(a) * height * 0.05, 0), a, height * rng.uniform(0.13, 0.27), height * rng.uniform(0.017, 0.028), rng, rise=height * 0.05, fork=i % 2 == 0)
    for k in (1, 2):
        a = rng.uniform(2.2, 4.1)
        growth.stub(p, trunk[k], (math.cos(a), math.sin(a), 0.35), height * 0.075, height * 0.016, rng)
    for i in range(3):
        a, t = rng.uniform(2.4, 3.9), 0.9 + i * 0.5
        q = tuple(u + (v - u) * (t % 1) for u, v in zip(trunk[int(t)], trunk[int(t) + 1]))
        growth.shelf(p, (q[0] + math.cos(a) * height * 0.046, q[1] + math.sin(a) * height * 0.046, q[2]), (math.cos(a), math.sin(a)), height * rng.uniform(0.022, 0.034), (0.27, 0.17, 0.13))
    clumps = []
    for i in range(6):
        a = math.tau * (i + rng.uniform(-0.2, 0.2)) / 6
        start = trunk[4 - i % 2]
        points, end = curve(start, (math.cos(a) * 0.8, math.sin(a), 0.75), height * rng.uniform(0.28, 0.36), 4, rng, 0.22)
        growth.bole(p, growth.path(points, 2), [height * r for r in (0.026, 0.018, 0.013, 0.009, 0.005)], 8, 0.14, rng, tint=(0.62, 0.6, 0.6), cap=False)
        clumps.append((points[-1], height * rng.uniform(0.11, 0.135)))
        # Every branch forks once, and carries a smaller cushion lower down
        side = rng.choice((-1, 1))
        fork, _ = curve(points[2], (end[0] - side * end[1] * 0.9, end[1] + side * end[0] * 0.9, 0.35), height * 0.17, 3, rng, 0.2)
        growth.bole(p, growth.path(fork, 2), [height * 0.011, height * 0.007, height * 0.004], 6, 0.1, rng, tint=(0.55, 0.53, 0.53), cap=False)
        clumps.append((fork[-1], height * rng.uniform(0.075, 0.1)))
    for off, r in (((0, 0, 0.2), 0.145), ((-0.07, 0.1, 0.08), 0.12), ((0.02, -0.11, 0.1), 0.115)):
        at = tuple(a + b * height for a, b in zip(trunk[-1], off))
        growth.bole(p, growth.path([trunk[-1], tuple((a + b) / 2 + rng.uniform(-9, 9) for a, b in zip(trunk[-1], at)), at], 3), [height * 0.018, height * 0.011, height * 0.005], 7, 0.1, rng, tint=(0.55, 0.53, 0.53), cap=False)
        clumps.append((at, height * r))
    for at, r in clumps:
        light = 0.5 + 0.5 * growth.smooth((at[2] - height * 0.58) / (height * 0.36))
        growth.clump(p, at, r, rng, light, 0.64, 16 if r > height * 0.105 else 12)
    return p


def bush(seed, height=95):
    p, rng = Part(f"Bush{seed}"), random.Random(seed + 200)
    for i in range(4):
        y = (i - 1.5) * height * 0.42 + rng.uniform(-8, 8)
        r = height * rng.uniform(0.34, 0.5) * (1.1 - abs(i - 1.5) * 0.18)
        growth.clump(p, (rng.uniform(-12, 14), y, r * 0.7), r, rng, 0.95, 0.95, 15, 1.0)
    # Low sprays hide where the cushions touch the ground
    for i in range(7):
        y = (i - 3) * height * 0.27
        growth.bent_card(p, "leaf_spray", (-height * rng.uniform(0.28, 0.42), y, 2), height * rng.uniform(0.34, 0.46), (i - 3) * 9 + rng.uniform(-14, 14), rng.uniform(0, 16), rng.uniform(-20, 20), 0.3, 0.66, 0.2)
    return p


def shrub(seed, height=60):
    """Arching twigs of leaves close to the ground."""
    p, rng = Part(f"Shrub{seed}"), random.Random(seed + 230)
    for i in range(13):
        # The back row stands, the front row hangs over
        row, k = (0, i) if i < 5 else (1, i - 5) if i < 9 else (2, i - 9)
        y = (k - (2 if row == 0 else 1.5)) * height * 0.3 + rng.uniform(-6, 6)
        light = (0.72, 0.9, 1.0)[row]
        growth.bent_card(p, "leaf_spray", ((14, -4, -20)[row], y, 0), height * (1.05, 0.88, 0.62)[row] * rng.uniform(0.88, 1.15), y / height * 62 + rng.uniform(-10, 10), (28, 14, 2)[row] + rng.uniform(-8, 8), rng.uniform(-20, 20), 0.4 * light, light, 0.24, rows=3)
    for i in range(4):
        twig, _ = curve((rng.uniform(-8, 8), rng.uniform(-14, 14), -3), (rng.uniform(-0.5, 0.2), (i - 1.5) * 0.45, 1), height * 0.85, 3, rng, 0.2)
        growth.bole(p, growth.path(twig, 2), [2.2, 1.5, 0.7], 5, 0.0, rng, tint=(0.6, 0.5, 0.5), cap=False)
    return p


def bare_tree(seed, height=560, burnt=False, spread=1.0):
    """Clawing branches without a leaf. Branches fork twice and end in twigs, the lower ones are broken off."""
    p, rng = Part(f"{'Burnt' if burnt else 'Bare'}Tree{seed}"), random.Random(seed + 300)
    tint = CHARRED if burnt else PALE
    lean = rng.uniform(-0.12, 0.12)
    trunk, _ = curve((0, 0, -20), (0, lean, 1), height * 0.7, 7, rng, 0.17, (0, 0, 0.1))
    radii = [height * r for r in (0.055, 0.047, 0.041, 0.036, 0.03, 0.024, 0.017, 0.01)]
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 7 for i in range(7)]
    knots = [(rng.uniform(0.2, 0.7), rng.uniform(1.5, 4.5), height * rng.uniform(0.02, 0.032)) for _ in range(4)]
    growth.bole(p, growth.path(trunk, 4), radii, 18, 0.2, rng, tint=tint, flare=(height * 0.17, 0.75, feet), knots=knots, moss=0.0 if burnt else 0.3)
    for i, a in enumerate(feet):
        growth.root(p, (math.cos(a) * height * 0.048, math.sin(a) * height * 0.048, 0), a, height * rng.uniform(0.14, 0.29), height * rng.uniform(0.017, 0.028), rng, tint, height * 0.05, fork=i % 2 == 0)

    def fork(at, direction, length, radius, depth):
        points, end = curve(at, direction, length, 4, rng, 0.3, (0, 0, 0.1))
        growth.bole(p, growth.path(points, (1, 1, 2)[depth]), [radius * (1 - 0.2 * k) for k in range(4)] + [max(0.5, radius * 0.1)], (4, 6, 9)[depth], (0, 0.1, 0.16)[depth], rng, tint=tint, cap=False)
        if depth:
            for i in range(3 if depth == 2 else 4):
                k = rng.choice((2, 3, 4)) if depth == 2 else 1 + i
                fork(points[k], (end[0] + rng.uniform(-0.9, 0.9), end[1] + rng.uniform(-0.9, 0.9) * spread, end[2] + rng.uniform(-0.25, 0.55)), length * rng.uniform(0.5, 0.75) * (1 if depth == 2 else 0.8), radius * (1 - 0.2 * k) * 0.8 + 0.4, depth - 1)

    for i in range(6):
        a, k = i * 2.4 + rng.uniform(-0.4, 0.4), min(7, 3 + (i * 5) // 6)
        fork(trunk[k], (math.cos(a) * 0.7, math.sin(a) * spread, rng.uniform(0.35, 0.9)), height * rng.uniform(0.26, 0.4) * (1.15 - k * 0.07), radii[k] * 0.62, 2)
    for _ in range(3):
        k, a = rng.choice((1, 2)), rng.uniform(0, math.tau)
        growth.stub(p, trunk[k], (math.cos(a), math.sin(a), 0.3), height * rng.uniform(0.07, 0.1), height * 0.016, rng, tint)
    if not burnt:
        for i in range(3):
            a, t = rng.uniform(2.4, 3.9), 1.0 + i * 0.45
            q = tuple(u + (v - u) * (t % 1) for u, v in zip(trunk[int(t)], trunk[int(t) + 1]))
            growth.shelf(p, (q[0] + math.cos(a) * height * 0.046, q[1] + math.sin(a) * height * 0.046, q[2]), (math.cos(a), math.sin(a)), height * rng.uniform(0.022, 0.036), (0.27, 0.2, 0.16))
    return p


def stump(seed):
    """Felled by wind: one side of the trunk still stands in long splinters."""
    p, rng = Part(f"Stump{seed}"), random.Random(seed + 400)
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 7 for i in range(7)]
    line = growth.path([(0, 0, -12), (0, 0, 12), (2, 1, 40)], 4)
    rings = growth.bole(p, line, [34, 31, 28], 20, 0.16, rng, flare=(40, 0.45, feet), knots=((0.7, 3.4, 8),), moss=0.5, cap=False)
    high = rng.uniform(-0.6, 0.6)
    growth.splinter(p, rings[-1], (0, 0, 1), 28, rng, 0.85, 0.35, lean=lambda i: max(0.0, math.cos(math.tau * i / 20 - high)) ** 2)
    for i, a in enumerate(feet):
        growth.root(p, (math.cos(a) * 28, math.sin(a) * 28, 0), a, rng.uniform(55, 100), rng.uniform(7, 11), rng, rise=13, fork=i % 2 == 0)
    for a, z, size in ((2.7, 20, 13), (3.1, 31, 10), (2.9, 9, 9)):
        growth.shelf(p, (math.cos(a) * 31, math.sin(a) * 31, z), (math.cos(a), math.sin(a)), size, (0.13, 0.42, 0.46), glow="fungus")
    return p


def fallen_log(seed, length=300):
    """Lies along Y, hollow at its ends, with moss on its back and mushrooms at its side."""
    p, rng = Part(f"Log{seed}"), random.Random(seed + 420)
    points = growth.path([(rng.uniform(-7, 7), length * (k / 5 - 0.5), 25 + rng.uniform(-3, 3)) for k in range(6)], 4)
    knots = [(rng.uniform(0.15, 0.85), rng.uniform(0, math.tau), rng.uniform(8, 12)) for _ in range(4)]
    rings = growth.bole(p, points, [29, 28, 27, 25, 24, 21], 18, 0.15, rng, knots=knots, moss=0.3, moss_way=(-0.25, 0, 1), cap=False)
    ahead, back = growth.log_end(points)
    growth.splinter(p, rings[-1], ahead, 21, rng, 1.3, 1.6)
    growth.splinter(p, rings[0][::-1], back, 29, rng, 0.9, 1.6)
    for side, y in ((-1, 0.1), (1, 0.28), (-1, -0.24)):
        branch, _ = curve((side * 12, length * y, 34), (side * 0.5, 0.4, 0.8), 70, 3, rng, 0.25)
        growth.bole(p, growth.path(branch, 3), [9, 7, 5, 1], 8, 0.14, rng, cap=False)
    growth.stub(p, (-14, -length * 0.06, 30), (-0.8, 0.2, 0.5), 30, 6.5, rng)
    for i in range(4):
        growth.shelf(p, (-25, length * (-0.34 + i * 0.07) + rng.uniform(-5, 5), 24 + rng.uniform(-8, 10)), (-1, 0), rng.uniform(8, 13), (0.13, 0.42, 0.46), glow="fungus")
    fungus_cluster(p, (-24, length * 0.08, 20), 4, 15, rng, 0.8)
    return p


def roots(seed, length=320):
    """A web of roots over the paving, along Y. Low enough to run across."""
    p, rng = Part(f"Roots{seed}"), random.Random(seed + 440)
    for i in range(4):
        x, y, points = rng.uniform(-60, 60), -length / 2 + rng.uniform(0, 40), []
        for k in range(9):
            points.append((x, y, 3 + 7 * abs(math.sin(k * 1.3 + i)) - 9 * (k in (0, 8))))
            x, y = x + rng.uniform(-34, 34), y + length / 8 * rng.uniform(0.8, 1.15)
        growth.bole(p, growth.path(points, 3), [(5 + 8 * math.sin(math.pi * (k + 0.7) / 9.4)) for k in range(9)], 9, 0.18, rng, tint=PALE, moss=-0.12, moss_way=(0, 0, 1), cap=False)
        for k in (2, 3, 5, 6):
            a = rng.choice((-1, 1))
            twig, _ = curve(points[k], (a, 0.3, -0.02), rng.uniform(50, 85), 4, rng, 0.25)
            growth.bole(p, growth.path([(q[0], q[1], max(-3, 6 - 2.2 * j)) for j, q in enumerate(twig)], 2), [5.5, 4.4, 3.2, 2, 0.6], 6, 0.12, rng, tint=PALE, cap=False)
    return p


def thorn_limb(p, points, radius, rng, tint=(0.75, 0.62, 0.68), every=2, size=1.0):
    """A bramble as thick as an arm or a tree, with hooked spikes on all sides."""
    count, big = len(points), radius > 14
    radii = [radius * max(0.06, 1 - (k / (count - 1)) ** 1.6) for k in range(count)]
    growth.bole(p, growth.path(points, 3 if big else 2), radii, 14 if radius > 28 else 9 if big else 6, 0.2 if big else 0.12, rng, tint=tint, cap=False)
    for k in range(1, count - 1):
        for _ in range(every):
            forward = shapes._normal(shapes._sub(points[k + 1], points[k - 1]))
            away = shapes._normal(shapes._cross(forward, (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))))
            t = rng.random()
            at = tuple(a + (b - a) * t + w * radii[k] * 0.6 for a, b, w in zip(points[k], points[k + 1], away))
            long = (radii[k] * 1.5 + 9) * rng.uniform(0.9, 1.5) * size
            growth.thorn(p, at, tuple(w + f * 0.5 for w, f in zip(away, forward)), long, max(1.9, radii[k] * 0.22), rng, (0.5, 0.3, 0.28), 6 if big else 4)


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
    for i in range(6):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / 6
        growth.root(p, (points[0][0] + math.cos(a) * height * 0.06, points[0][1] + math.sin(a) * height * 0.06, 0), a, height * rng.uniform(0.18, 0.32), height * rng.uniform(0.018, 0.03), rng, (0.75, 0.62, 0.68), height * 0.045, fork=i % 2 == 0)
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
        stem = growth.path([(x, y, at[2] - 2), (x + bend[0] * 0.3, y + bend[1] * 0.3, at[2] + h * 0.5), (x + bend[0], y + bend[1], at[2] + h)], 2)
        growth.bole(p, stem, [s * 0.3, s * 0.19, s * 0.16], 7, 0.05, rng, "bone", (0.42, 0.58, 0.6), lambda q: 0.45 + 0.55 * growth.clamp((q[2] - at[2]) / h), cap=False)
        growth.cap(p, (x + bend[0], y + bend[1], at[2] + h - s * 0.06), s, s * 0.72, rng, (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)), 12, gills=False, spots=5)


def mushrooms(seed, size=22):
    p, rng = Part(f"Mushrooms{seed}"), random.Random(seed + 600)
    fungus_cluster(p, (0, 0, 0), 9, size, rng)
    return p


def great_mushroom(seed, height=190):
    """As tall as a man, with a veil around its stem and light in its gills. It has eaten somebody."""
    p, rng = Part(f"GreatMushroom{seed}"), random.Random(seed + 620)
    top, tilt = (-4, 6, height * 0.84), (rng.uniform(-8, 8), -8, 0)
    pale, teal = (0.34, 0.44, 0.48), (0.045, 0.34, 0.4)
    growth.bole(p, growth.path([(0, 0, -8), (4, 4, height * 0.3), (0, 8, height * 0.6), top], 4), [33, 22, 17, 16, 20], 16, 0.09, rng, "bone", pale, lambda q: 0.4 + 0.6 * growth.clamp(q[2] / (height * 0.7)), flare=(height * 0.16, 0.3, [i * 1.26 for i in range(5)]), cap=False)
    # The veil: a torn skirt below the cap
    n, z = 22, height * 0.68
    edge = [rng.uniform(0.75, 1.3) for _ in range(n)]
    verts = [(math.cos(math.tau * i / n) * r - 1, math.sin(math.tau * i / n) * r + 7, z + d * (edge[i] if k == 2 else 1)) for k, (r, d) in enumerate(((16, 5), (27, -3), (33, -17))) for i in range(n)]
    growth.put(p, verts, [(k * n + n + i, k * n + n + (i + 1) % n, k * n + (i + 1) % n, k * n + i) for k in range(2) for i in range(n)], "bone", None, [0.7] * n + [1.0] * n + [1.3] * n, None, pale, rng=rng)
    growth.cap(p, top, 95, 58, rng, tilt, 30, teal, True, 13)
    for i in range(18):
        a = math.tau * i / 18
        x, y, drop = math.cos(a) * 80 - 4, math.sin(a) * 80 + 6, rng.uniform(16, 50)
        z = height * 0.84 - 6 + shapes.rotate((x, y, 0), tilt)[2]
        growth.solid(p, shapes.tube([(x, y, z), (x * 1.01, y * 1.01, z - drop * 0.6), (x, y, z - drop)], [1.5, 0.9, 1.6], 5), "fungus", tint=(0.8, 0.8, 0.8), sharp=None, rng=rng)
    for i in range(5):
        a = i * 1.26 + 0.3
        growth.root(p, (math.cos(a) * 24, math.sin(a) * 24, 0), a, rng.uniform(40, 62), 6, rng, (0.6, 0.66, 0.7), 8, 6, 2, False)
    fungus_cluster(p, (-42, 28, 0), 6, 17, rng)
    skull(p, (-44, -30, 0), 1.2, 20, 8)
    return p


def merge(part, other, at=(0, 0, 0), yaw=0.0):
    """Puts a finished prop into another one. Corners that faces share stay shared, or the dead would lose their smoothness."""
    start = len(part.verts)
    part.verts.extend(tuple(a + b for a, b in zip(shapes.rotate(v, (0, 0, yaw)), at)) for v in other.verts)
    part.faces.extend(tuple(i + start for i in f) for f in other.faces)
    for key in ("uvs", "colors", "materials", "smooth"):
        getattr(part, key).extend(getattr(other, key))


# The camp

def sheet(p, corners, rng, rows=6, columns=7, sag=9, holes=0.0, tint=(1, 1, 1), hem=0.0, edge_burn=0.0):
    """Canvas between four corners (top left, top right, bottom right, bottom left), seen from both sides."""
    growth.cloth(p, corners, rng, rows * 2, columns * 2, sag, holes, tint, hem, edge_burn)


def tent(seed, state="torn", length=270, width=250, height=205):
    """A ridge tent, open towards -X. state is torn, burnt or fallen."""
    p, rng = Part(f"Tent{state.title()}{seed}"), random.Random(seed + 700)
    burnt, fallen = state == "burnt", state == "fallen"
    wood = CHARRED if burnt else OLD_WOOD
    tint = (0.55, 0.5, 0.52) if burnt else (1, 1, 1) if seed % 2 else (0.86, 0.72, 0.68)
    half, back = width / 2, length
    front_top, back_top = (0, 0, height), (back, rng.uniform(-10, 10), height * (0.3 if fallen else 0.93))

    def pole(a, b, r=5):
        middle = tuple((q + w) / 2 + rng.uniform(-3, 3) for q, w in zip(a, b))
        growth.round_wood(p, growth.path([a, middle, b], 3), [r, r * 0.92, r * 0.75], 8, rng, wood, knots=((rng.uniform(0.3, 0.7), rng.uniform(0, 6), 3),))

    for x, top in ((0, front_top), (back, back_top)):
        for side in (-1, 1):
            if not (fallen and x):
                over = 1.12 + rng.uniform(0, 0.08)
                foot = (x, side * half, 0)
                pole(foot, tuple(f + (t - f) * over for f, t in zip(foot, (top[0], top[1], top[2]))))
        if not (fallen and x):
            growth.lashing(p, top, 8, rng, (0, 90, 0), 4, 1.7)
    pole(tuple(a + (a - b) * 0.08 for a, b in zip(front_top, back_top)), tuple(b + (b - a) * 0.06 for a, b in zip(front_top, back_top)), 6)
    holes = {"torn": 0.12, "burnt": 0.42, "fallen": 0.1}[state]
    burn = 0.0 if state == "torn" else 0.4 if burnt else 0.1
    for side in (-1, 1):
        corners = [front_top, back_top, (back, side * half, 3), (0, side * half, 3)]
        sheet(p, corners if side < 0 else [corners[1], corners[0], corners[3], corners[2]], rng, 7, 9, 13, holes, tint, 14, burn)
    if not burnt:
        # The back wall, and one flap of the door that still hangs
        sheet(p, [back_top, back_top, (back, half, 3), (back, -half, 3)], rng, 4, 4, 0, 0.05, tuple(c * 0.7 for c in tint))
        sheet(p, [(-2, -4, height - 6), (-2, 2, height - 6), (-14, -half * 0.36, 6), (-26, -half * 1.02, 6)], rng, 6, 3, 5, 0.0, tint, 12)
    for side in (-1, 1):
        for x in (0, back):
            peg = (x + (-46 if x == 0 else 46), side * (half + 48), 0)
            if rng.random() < 0.8:
                a = (x, side * half * 0.5, height * 0.5)
                line = [tuple(q + (w - q) * t - (9 * math.sin(math.pi * t) if k == 2 else 0) for k, (q, w) in enumerate(zip(a, peg))) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
                growth.solid(p, shapes.tube(line, [1.3] * 6, 5), "tent_cloth", tint=(0.66, 0.56, 0.46), sharp=None, rng=rng)
            lean = (0, 14 if x else -14, 0)
            growth.solid(p, shapes.lathe([(0, 0), (2.5, 0), (3.4, 17), (4.3, 20), (3.6, 23), (0, 24)], 7), "wood_planks", (peg[0], peg[1], -4), lean, OLD_WOOD, rng=rng)
    bedroll(p, (70, half * 0.36, 0), rng)
    return p


def bedroll(p, at, rng):
    """A blanket that somebody slept under, and a rolled one for the head."""
    fold, yaw = growth.noise(rng, 26), rng.uniform(-14, 14)
    verts, faces = shapes.ball(1, 1, 1, 22, 9)
    flat = lambda q, e: math.copysign(abs(q) ** e, q)
    verts = [(flat(x, 0.45) * 65, flat(y, 0.5) * 28, flat(z, 0.7) * (5.5 + 2.6 * fold((x * 65, y * 28, 0)))) for x, y, z in verts]
    growth.solid(p, (verts, faces), "tent_cloth", (at[0], at[1], 5), (0, 0, yaw), RUST, None, None, rng)
    roll = [(13 * (1 + 0.1 * math.cos(3 * k)), y) for k, y in enumerate((-25, -24, -14, -11, 0, 11, 14, 24, 25))]
    roll = [(0, -23)] + [(r * (0.72 if k in (0, 8) else 0.82 if k in (3, 5) else 1), y) for k, (r, y) in enumerate(roll)] + [(0, 23)]
    growth.solid(p, shapes.lathe(roll, 14), "tent_cloth", (at[0] + 58, at[1], 13), (90, 0, 0), (0.8, 0.76, 0.76), None, 50, rng)


def wagon_wheel(p, at, radius, rot, tint=OLD_WOOD, missing=0):
    """In the X-Z plane before it is turned: felloes and spokes of wood, a tyre and a hub of iron."""
    rng = random.Random(round(radius * 7 + at[0] + at[1] * 3) + missing)
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, rot), at))
    whole, parts = math.tau * (12 - missing) / 12, 24 - 2 * missing

    def ring(inner, outer, half, material, color, wear):
        verts, faces = [], []
        for i in range(parts + (1 if missing else 0)):
            a = whole * i / parts
            r0, r1 = inner + rng.uniform(-wear, wear), outer + rng.uniform(-wear, wear)
            verts += [(math.cos(a) * r, y, math.sin(a) * r) for r, y in ((r0, -half), (r1, -half), (r1, half), (r0, half))]
        n = len(verts) // 4
        for i in range(parts):
            j = (i + 1) % n
            faces += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * j + (k + 1) % 4, 4 * j + k) for k in range(4)]
        if missing:
            faces += [(3, 2, 1, 0), tuple(4 * n - 4 + k for k in range(4))]
        growth.put(p, [place(v) for v in verts], faces, material, None, None, 40, color, rng=rng)

    ring(radius - 6, radius + 5, 5, "wood_planks", tint, 0.5)
    ring(radius + 4.4, radius + 6.4, 4.2, "iron", IRON, 0.2)
    for i in range(10):
        a = math.tau * (i + 0.4) / 10
        if a < whole - 0.1:
            c, d = math.cos(a), math.sin(a)
            spoke = shapes.tube([(c * r * radius, 0, d * r * radius) for r in (0.14, 0.34, 0.6, 0.92)], [4.4, 3.2, 2.6, 3.4], 6)
            growth.put(p, [place(v) for v in spoke[0]], spoke[1], "wood_planks", None, None, 50, tint, rng=rng)
    hub = shapes.lathe([(0, -13), (4, -13), (6, -10), (9, -6), (9, 6), (6, 10), (4, 13), (0, 13)], 12)
    growth.put(p, [place(shapes.rotate(v, (90, 0, 0))) for v in hub[0]], hub[1], "iron", None, None, 40, IRON, rng=rng)


def cart():
    """Lost a wheel and came down on its corner. Along Y, about 330 long with its shafts."""
    p, rng = Part("Cart"), random.Random(71)
    tilt = (11, -5, 0)
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), (0, 0, 52)))

    def put(size, offset, tint=OLD_WOOD, rot=(0, 0, 0), material="wood_planks"):
        growth.plank(p, size, offset, rot, rng, tint, material, place=place)

    for i in range(6):
        put((20, 230 + rng.uniform(-8, 8), 7), (-55 + i * 22, rng.uniform(-3, 3), rng.uniform(-0.8, 0.8)))
    for x in (-66, 66):
        for z in (17, 38):
            whole = z < 20 or x > 0
            put((6, 230 if whole else 150, 17), (x, 0 if whole else 36, z), (0.75, 0.62, 0.58), (rng.uniform(-1, 1), 0, 0))
        for y in (-108, 0, 108):
            put((9, 9, 62), (x * 1.04, y, 22))
            put((10.5, 13, 5), (x * 1.04, y, 6), IRON, material="iron")
            nails(p, x, y, place, rng)
    for z in (13, 35):
        put((126, 6, 20), (0, 113, z), (0.75, 0.62, 0.58))
    for x in (-34, 34):
        growth.round_wood(p, [place(q) for q in growth.path([(x, -100, -4), (x * 1.05, -200, -11), (x * 0.95, -282, -19)], 4)], [5.4, 4.8, 3.6], 8, rng, OLD_WOOD)
    put((170, 11, 11), (0, 20, -10))
    wagon_wheel(p, (84, 22, 46), 46, (0, 12, 90))
    wagon_wheel(p, (-128, 74, 9), 46, (90, 6, 20), missing=2)
    # What it carried
    for x, y, s in ((-24, 70, 1.0), (22, 82, 0.9), (4, 40, 1.05)):
        sack(p, place((x, y, 4)), 22 * s, 30 * s, rng, (0.86, 0.72, 0.6), (11, rng.uniform(-18, 18), rng.uniform(0, 360)))
    corpse_into(p, (-30, -30, 62), rng, 74, seat=True)
    return p


def nails(p, x, y, place, rng):
    for z in (16, 38):
        growth.nails(p, [place((x * 1.04 + (4.6 if x > 0 else -4.6), y, z))], rng, 2.0, way=(0, 90 if x > 0 else -90, 0))


def sack(p, at, radius, height, rng, tint, rot=(0, 0, 0)):
    """Stands on its origin, slumped and tied."""
    lump, sides = growth.noise(rng, radius), 14
    rows = ((0, 0), (0.8, 0), (1.05, 0.12), (1.08, 0.36), (0.9, 0.66), (0.5, 0.86), (0.24, 0.94), (0.3, 1.06), (0.42, 1.16), (0, 1.1))
    verts, faces = shapes.lathe([(r * radius, z * height) for r, z in rows], sides)
    verts = [tuple(c * (1 + 0.1 * lump(v)) for c in v) for v in verts]
    growth.solid(p, (verts, faces), "tent_cloth", at, rot, tint, lambda v: 0.5 + 0.5 * growth.smooth(v[2] / height * 1.6), None, rng)


def campfire(pot=True):
    """Ring of stones, burning logs, and what is left of a meal. Flame and light come from the stage."""
    p, rng = Part("Campfire" if pot else "Firepit"), random.Random(72)
    for i in range(12):
        a = math.tau * (i + rng.uniform(-0.15, 0.15)) / 12
        s = rng.uniform(0.85, 1.15)
        growth.small_stone(p, (math.cos(a) * 51, math.sin(a) * 51, 6), (13 * s, 16 * s, 11 * s), rng, tint=(0.8, 0.74, 0.74), yaw=math.degrees(a))
    ash = growth.noise(rng, 14)
    verts, faces = shapes.lathe([(46, -2), (42, 2), (30, 5), (14, 8), (0, 9)], 18)
    growth.solid(p, ([(x, y, z + 1.6 * ash((x, y, z))) for x, y, z in verts], faces), "bark_dead", tint=(0.2, 0.17, 0.18), sharp=None, rng=rng)
    for i in range(7):
        a = math.tau * i / 7 + 0.3
        foot, top = (math.cos(a) * 44, math.sin(a) * 44, 7), (math.cos(a + 0.2) * 5, math.sin(a + 0.2) * 5, 30 + rng.uniform(-3, 5))
        rings = growth.bole(p, growth.path([foot, top], 5), [7.5, 7, 5.5], 9, 0.18, rng, tint=CHARRED, cap=False, shade=lambda q: growth.clamp(math.hypot(q[0], q[1]) / 34, 0.25, 1.0))
        growth.splinter(p, rings[0][::-1], shapes._sub(foot, top), 7, rng, 0.5, 0.3, (0.7, 0.66, 0.66))
    for i in range(22):
        a, r = rng.uniform(0, math.tau), 32 * math.sqrt(rng.random())
        s = rng.uniform(3, 7.5)
        growth.solid(p, shapes.rock(s, s * 0.9, s * 0.7, i, 0.25, 6, 4), "lamp" if i % 3 else "bark_dead", (math.cos(a) * r, math.sin(a) * r, 8 + rng.uniform(0, 4) + (32 - r) * 0.1), (0, 0, rng.uniform(0, 360)), (1, 0.4, 0.15) if i % 3 else (0.3, 0.26, 0.28), rng=rng)
    if pot:
        for side in (-1, 1):
            for lean in (-1, 1):
                growth.round_wood(p, growth.path([(lean * 22, side * 72, -3), (lean * 9 + rng.uniform(-2, 2), side * 72, 62), (-lean * 5, side * 72, 132)], 3), [3.8, 3.3, 2.6], 7, rng, CHARRED)
            growth.lashing(p, (0, side * 72, 121), 4.6, rng, (0, 0, 0), 4, 1.3)
        growth.solid(p, shapes.tube([(0, -88, 123), (0, -40, 121.5), (0, 0, 121), (0, 40, 121.5), (0, 88, 123)], [2.8] * 5, 8), "iron", tint=IRON, rng=rng)
        # Nobody was cooking soup
        for y, r in ((-20, 13), (8, 15), (32, 12)):
            lump = growth.noise(rng, r * 0.8)
            verts, faces = shapes.ball(r * 0.9, r * 1.1, r, 14, 9)
            growth.solid(p, ([tuple(c * (1 + 0.14 * lump(v)) for c in v) for v in verts], faces), "flesh", (0, y, 121), tint=(0.8, 0.55, 0.5), sharp=None, rng=rng, shade=lambda v, r=r: 0.5 + 0.5 * growth.clamp(0.5 + v[2] / r))
        deadkit.arm(p, (4, 8, 118), (-12, 26, 122), (-17, 30, 98), 1)
    return p


def well():
    p, rng = Part("Well"), random.Random(73)
    for level in range(4):
        for i in range(13):
            a = math.tau * (i + 0.5 * (level % 2) + rng.uniform(-0.05, 0.05)) / 13
            out = 72 + (4 if level == 3 else 0) + rng.uniform(-2, 2)
            growth.ashlar(p, (31 if level == 3 else 27, rng.uniform(33, 37), 20.5), (math.cos(a) * out, math.sin(a) * out, 10 + level * 20.5), (rng.uniform(-2, 2), rng.uniform(-2, 2), math.degrees(a)), rng, tint=(0.66, 0.8, 0.62) if rng.random() < 0.16 else (0.9, 0.86, 0.9), shade=lambda v, k=level: 0.62 + 0.12 * k)
    for i in range(9):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / 9
        growth.small_stone(p, (math.cos(a) * 95, math.sin(a) * 95, 1), (13, 11, 8), rng, tint=(0.8, 0.8, 0.8), sides=8, rings=6)
    p.add(shapes.cylinder(62, 2, 62, 20), "blood_water", (0, 0, 58))
    for side in (-1, 1):
        growth.plank(p, (14, 14, 222), (0, side * 84, 104), (0, 0, 0), rng, OLD_WOOD)
        growth.plank(p, (10, 10, 74), (0, side * 62, 188), (side * 42, 0, 0), rng, OLD_WOOD)
        growth.plank(p, (70, 9, 9), (0, side * 84, 206), (0, 0, 0), rng, OLD_WOOD)
        growth.nails(p, [(-7.5, side * 84, z) for z in (203, 209)], rng, 2, way=(0, -90, 0))
    growth.round_wood(p, growth.path([(0, -98, 168), (0, 98, 168)], 6), [6.5, 6.5], 12, rng, OLD_WOOD)
    # Rope on the drum, and a crank
    for i in range(7):
        growth.lashing(p, (0, -15 + i * 5, 168), 7 + (i % 2), rng, (90, 0, 0), 1, 2.4, (0.7, 0.6, 0.5))
    growth.solid(p, shapes.tube([(0, 96, 168), (0, 108, 168), (-5, 110, 150), (-10, 111, 138), (-10, 128, 138)], [2.4] * 5, 7), "iron", tint=IRON, sharp=None, rng=rng)
    for side in (-1, 1):
        for i in range(9):
            if (side, i) not in ((-1, 2), (-1, 3), (1, 7)):
                y = -96 + i * 24
                growth.plank(p, (104 + rng.uniform(-9, 7), 23, 5), (side * 40, y, 226 + rng.uniform(-2, 2)), (rng.uniform(-3, 3), side * 38, rng.uniform(-2, 2)), rng, (0.6, 0.48, 0.46))
    growth.plank(p, (13, 222, 7), (0, 0, 259), (0, 0, 0), rng, (0.5, 0.42, 0.42))
    # The rope still holds what was drawn up last
    growth.solid(p, shapes.tube([(0, 0, 162), (0.8, 0, 142), (0, 0, 122)], [1.9] * 3, 7), "tent_cloth", tint=(0.8, 0.7, 0.55), sharp=None, rng=rng)
    growth.solid(p, shapes.lathe([(0, 0), (14, 0), (15, 1.5), (19, 27), (19, 28.5), (17, 28.5), (15, 6), (0, 6)], 18), "wood_planks", (0, 0, 92), tint=(0.8, 0.5, 0.45), rng=rng)
    for z, r in ((97, 16.2), (113, 18.7)):
        growth.solid(p, shapes.lathe([(r - 1, -1.8), (r + 0.8, -1.8), (r + 1.1, 1.8), (r - 0.8, 1.8)], 18), "iron", (0, 0, z), tint=IRON, rng=rng)
    severed_head(p, (0, 0, 118), rng, 0.9, 10)
    for y, reach in ((-30, 24), (18, 34)):
        deadkit.arm(p, (-58, y, 84), (-82, y + 2, 94), (-94, y + 4, 90 - reach), y > 0)
    return p


def stake(p, points, radius, rng, tint, sides=9, taper=0.94):
    """A young trunk with its bark on, and a point that was cut with an axe. taper: how thick it still is at the top."""
    rings = growth.bole(p, growth.path(points, 4), [radius * 1.06, radius * (1 + taper) / 2, radius * taper], sides, 0.13, rng, tint=tint, cap=False, knots=((rng.uniform(0.2, 0.8), rng.uniform(2, 4), radius * 0.5),))
    way = shapes._normal(shapes._sub(points[-1], points[-2]))
    tip = tuple(c + w * radius * 2.2 * (1 if taper > 0.9 else 1.9 * taper) for c, w in zip(points[-1], way))
    growth.put(p, rings[-1] + [tuple(c * 0.45 + t * 0.55 + rng.uniform(-0.7, 0.7) for c, t in zip(q, tip)) for q in rings[-1]] + [tip],
               [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [(sides + i, sides + (i + 1) % sides, 2 * sides) for i in range(sides)], "wood_planks", None, [0.7] * sides + [1.0] * sides + [0.9], 20, tuple(c * 0.95 for c in tint), rng=rng)


def palisade(seed, width=210):
    """Sharpened stakes along Y, some broken."""
    p, rng = Part(f"Palisade{seed}"), random.Random(seed + 730)
    count = round(width / 27)
    for i in range(count):
        broken = rng.random() < 0.18
        h = rng.uniform(150, 195) * (0.45 if broken else 1)
        y = -width / 2 + width * (i + 0.5) / count
        points = [(0, y, -8), (rng.uniform(-3, 3), y + rng.uniform(-2, 2), h * 0.5), (rng.uniform(-3, 3), y + rng.uniform(-3, 3), h)]
        r = rng.uniform(11.5, 13.5)
        if broken:
            rings = growth.bole(p, growth.path(points, 3), [r, r, r], 11, 0.13, rng, tint=(0.85, 0.72, 0.68), cap=False)
            growth.splinter(p, rings[-1], (0, 0, 1), r, rng, 1.9, 0.3, (0.9, 0.8, 0.78))
        else:
            stake(p, points, r, rng, (0.85, 0.72, 0.68), 11)
            for z in (52, 116):
                growth.lashing(p, (-5, y, z + rng.uniform(-2, 2)), 13, rng, (0, rng.uniform(-14, 14), 0), 2, 1.5)
    for z in (52, 116):
        growth.round_wood(p, growth.path([(-15, -width / 2 - 3, z), (-14, 0, z + rng.uniform(-4, 4)), (-15, width / 2 + 3, z + rng.uniform(-3, 3))], 4), [5.6, 5.2, 4.6], 8, rng, OLD_WOOD)
    return p


def barricade(seed):
    """Crossed stakes on a beam along Y. Stops horses, and stopped somebody."""
    p, rng = Part(f"Barricade{seed}"), random.Random(seed + 740)
    growth.bole(p, growth.path([(0, -112, 46), (0, 0, 48), (0, 112, 44)], 6), [9.5, 9, 8], 11, 0.14, rng, tint=OLD_WOOD, knots=((0.3, 2, 6), (0.7, 3, 5)))
    for i in range(6):
        y, lean = -95 + i * 38, 1 if i % 2 else -1
        stake(p, [(-lean * 46, y, -4), (0, y + 3, 50), (lean * 51, y + 6, 106)], 6.4, rng, (0.74, 0.62, 0.58), 8)
        growth.lashing(p, (0, y + 2, 48), 10.5, rng, (90, 0, rng.uniform(-12, 12)), 3, 1.5)
    if seed % 2:
        corpse_into(p, (-52, 20, 84), rng, 100, drape=True)
    return p


def lantern_post(seed=1):
    """A crooked branch with a lamp. The lamp hangs 58 in front of the post (-X) at Z = 178."""
    p, rng = Part(f"LanternPost{seed}"), random.Random(seed + 750)
    wood = (0.8, 0.68, 0.66)
    growth.bole(p, growth.path([(0, 0, -10), (3, 2, 90), (0, -2, 190), (-18, 0, 226), (-58, 0, 230), (-70, 0, 225)], 5), [9.5, 7.8, 7, 5.6, 4, 2.2], 12, 0.15, rng, tint=wood, moss=0.35, knots=((0.3, 3, 6), (0.52, 2.4, 5)), flare=(26, 0.4, (0.4, 2.3, 4.1)))
    growth.stub(p, (1, -3, 150), (0.2, -1, 0.6), 22, 3.4, rng, wood, 7)
    twig, _ = curve((-4, 0, 208), (0.7, 0.5, 0.9), 40, 3, rng, 0.25)
    growth.bole(p, growth.path(twig, 2), [3.6, 2.4, 0.7], 6, 0.1, rng, tint=wood, cap=False)
    growth.lashing(p, (-58, 0, 230), 4.4, rng, (0, 90, 0), 3, 1.2)
    for i in range(3):
        growth.solid(p, shapes.tube([(0 if i % 2 else math.cos(math.tau * k / 8) * 1.9, math.cos(math.tau * k / 8) * 1.9 if i % 2 else 0, math.sin(math.tau * k / 8) * 3.3) for k in range(9)], [0.75] * 9, 4), "iron", (-58, 0, 224 - i * 4.6), tint=IRON, sharp=None, rng=rng)
    growth.lantern(p, (-58, 0, 179), rng, 1.05)
    for i in range(6):
        a = i * 1.1
        growth.small_stone(p, (math.cos(a) * 17, math.sin(a) * 17, 2), (13, 11, 9), rng, moss=0.15 if i % 2 else 0, sides=9, rings=6)
    return p


def signpost():
    """Two boards with pointed ends on a crooked post. Nobody can read them any more, but the skull helps."""
    p, rng = Part("Signpost"), random.Random(76)
    growth.bole(p, growth.path([(0, 0, -10), (3, 1, 60), (1, -1, 130), (0, 3, 214)], 4), [10.5, 9, 8.4, 7.4], 12, 0.13, rng, tint=(0.8, 0.68, 0.66), flare=(20, 0.3, (0.5, 2.5, 4.4)), knots=((0.3, 3, 6), (0.6, 2.6, 5)))
    for z, yaw, w, tilt in ((184, 10, 108, 4), (150, -14, 92, -5)):
        side = 1 if yaw > 0 else -1
        turn = lambda q, z=z, yaw=yaw, tilt=tilt: tuple(a + b for a, b in zip(shapes.rotate(q, (tilt, 0, yaw)), (-11, 0, z)))
        foot, tip = -w * 0.28, w * 0.76
        # A board of two halves with a crack between them, and an arrowhead
        for k, (low, high) in enumerate(((-13.5, 0.2), (0.9, 13.5))):
            edge = [(foot + rng.uniform(-3, 3), low), (foot + w * 0.3, low + rng.uniform(-0.6, 0.6)), (foot + w * 0.62, low + rng.uniform(-0.6, 0.6)), (tip - 19, low), (tip - 1, 0.5 if k else -0.1),
                    (tip - 19, high), (foot + w * 0.62, high + rng.uniform(-0.6, 0.6)), (foot + w * 0.3, high + rng.uniform(-0.6, 0.6)), (foot + rng.uniform(-3, 3), high)]
            if k:
                edge[4:6] = [(tip - 1, 0.9), (tip - 18, high)]
            n, verts = len(edge), []
            for x, inset in ((-3.4, 1.2), (-2.2, 0), (2.2, 0), (3.4, 1.2)):
                middle = (sum(q[0] for q in edge) / n, (low + high) / 2)
                verts += [turn((x, side * (y + (middle[0] - y) * inset / 30), h + (middle[1] - h) * inset / 9)) for y, h in edge]
            faces = [(r * n + i, r * n + n + i, r * n + n + (i + 1) % n, r * n + (i + 1) % n) for r in range(3) for i in range(n)] + [tuple(range(n)), tuple(range(4 * n - 1, 3 * n - 1, -1))]
            if shapes.signed_volume([shapes._sub(v, verts[0]) for v in verts], faces) < 0:
                faces = [f[::-1] for f in faces]
            tone = rng.uniform(0.88, 1.0)
            tile, du = kit.TILE["wood_planks"], rng.random()
            uvs = [[(verts[i][2] / tile + du, verts[i][1] / tile + du) for i in f] for f in faces]
            growth.put(p, verts, faces, "wood_planks", uvs, None, 32, (0.95 * tone, 0.82 * tone, 0.74 * tone), rng=rng)
        # Letters that somebody cut with a knife
        for i in range(6):
            y, h = side * (foot + 34 + i * w * 0.075), rng.uniform(9, 13)
            cut = growth.moved(shapes.box(0.8, 2.0, h, 0.0), (-3.6, y, rng.uniform(-1, 1)), (rng.choice((-24, 0, 0, 22)), 0, 0))
            growth.put(p, [turn(v) for v in cut[0]], cut[1], "wood_planks", None, None, None, (0.16, 0.12, 0.12), rng=rng)
        growth.nails(p, [turn((-3.4, 0, h)) for h in (-8, 8)], rng, 2.2, way=(0, -90, yaw))
    growth.lashing(p, (1, 1, 167), 9.2, rng, (0, 0, 0), 4, 1.6)
    skull(p, (0, 3, 210), 1.15, 12, 6)
    # A hand that was nailed up to point the way
    deadkit.arm(p, (-15, 40, 184), (-17, 43, 166), (-16, 41, 142), 1)
    growth.nails(p, [(-20, 40, 182)], rng, 3, way=(0, -90, 0))
    return p


def milestone():
    """A worn stone with a rounded head, a sign cut into it, and candles at its foot."""
    p, rng = Part("Milestone"), random.Random(5)
    for level, (size, z) in enumerate((((48, 74, 15), 3), ((38, 62, 11), 14))):
        growth.hewn(p, size, (0, 0, z), (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-3, 3)), rng, tint=(0.84, 0.82, 0.86), wear=1.2, cell=13, chips=3)
    lean = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, (3, -6, 0)), (0, 0, 14)))
    n, rows = 30, []
    rough, fine = growth.noise(rng, 26), growth.noise(rng, 9)
    outline = []
    for i in range(n):
        # A tall arch: straight sides and a half round on top
        t = i / n
        if t < 0.15:
            outline.append((25 * (1 - t / 0.15 * 2), 0.0))
        elif t < 0.36:
            outline.append((-26, 54 * (t - 0.15) / 0.21))
        elif t < 0.79:
            a = math.pi * (1 - (t - 0.36) / 0.43)
            outline.append((26 * math.cos(a), 54 + 25 * math.sin(a)))
        else:
            outline.append((26, 54 * (1 - (t - 0.79) / 0.21)))
    light = []
    for x, inset in ((-15.5, 0.62), (-16, 0.16), (-13, 0.0), (0, -0.02), (13, 0.0), (16, 0.2)):
        for y, z in outline:
            y, z = y * (1 - inset), 36 + (z - 36) * (1 - inset)
            bite = 1 + 0.03 * rough((x, y, z)) - 0.05 * max(0.0, fine((x, y, z)))
            rows.append(lean((x + (1.4 * rough((y, z, 0)) if abs(x) > 14 else 0), y * bite, z * bite)))
            light.append(0.66 + 0.34 * growth.smooth(z / 50))
    faces = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(5) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(5 * n, 6 * n))]
    if shapes.signed_volume(rows, faces) < 0:
        faces = [f[::-1] for f in faces]
    growth.put(p, rows, faces, "wall_trim", None, light, 30, (0.95, 0.94, 0.96), rng=rng)
    # The eye of the circle, and how far it still is
    cut = lambda points, r: growth.solid(p, shapes.tube([lean((-16.2 + 1.4 * rough((y, z, 0)), y, z)) for y, z in points], [r] * len(points), 5), "wall_trim", tint=(0.16, 0.14, 0.17), sharp=None, rng=rng)
    cut([(math.cos(math.tau * k / 14) * 10.5, 53 + math.sin(math.tau * k / 14) * 10.5) for k in range(15)], 1.1)
    cut([(0, 50), (0, 56)], 1.8)
    for k in range(3):
        cut([(-8 + 8 * k, 33), (-8 + 8 * k, 24)], 1.1)
    growth.lay_moss(p, rows, faces, [shapes._normal((0.1 * (v[0]), v[1] / 26, (v[2] - 50) / 26)) for v in rows], 0.1, (0.1, 0.3, 1), 20, rng, 2.2)
    for i in range(4):
        h = rng.uniform(9, 20)
        growth.candle(p, (-27 + rng.uniform(-3, 3), -24 + i * 15, 9), h, 3.6, rng)
    return p


def cairn(seed):
    """A grave of piled stones with a cross of sticks."""
    p, rng = Part(f"Cairn{seed}"), random.Random(seed + 770)
    for i in range(26):
        t = i / 26
        x, y = rng.uniform(-30, 30) * (1 - t * 0.6), rng.uniform(-68, 68) * (1 - t * 0.45)
        s = rng.uniform(0.75, 1.2)
        growth.small_stone(p, (x, y, 4 + t * 24), (18 * s, 15 * s, 10 * s), rng, tint=(0.92, 0.92, 0.95), tilt=(rng.uniform(-12, 12), rng.uniform(-12, 12)), moss=0.05 if i > 18 and i % 2 else 0, sides=9, rings=6)
    lean = rng.uniform(-0.12, 0.12)
    growth.bole(p, growth.path([(6, 58, 4), (5, 58 + lean * 50, 55), (4, 58 + lean * 100, 106)], 4), [4.4, 4, 3.2], 8, 0.14, rng, tint=(0.8, 0.7, 0.68))
    growth.bole(p, growth.path([(1, 34 + lean * 80, 80), (-1, 58 + lean * 80, 83), (1, 84 + lean * 80, 85)], 4), [3.4, 3.6, 2.8], 8, 0.14, rng, tint=(0.8, 0.7, 0.68))
    growth.lashing(p, (2, 58 + lean * 80, 83), 5.2, rng, (38, 0, 0), 3, 1.3)
    growth.lashing(p, (2, 58 + lean * 80, 83), 5.2, rng, (-38, 0, 0), 3, 1.3)
    return p


def kerb(seed, length=240):
    """Edge stones of the old road, along Y, half sunk, with moss in the joints."""
    p, rng, own = Part(f"Kerb{seed}"), random.Random(seed + 780), random.Random(seed + 7800)
    y = -length / 2
    while y < length / 2 - 20:
        w = rng.uniform(34, 66)
        if rng.random() < 0.78:
            at, rot = (rng.uniform(-6, 6), y + w / 2, rng.uniform(-3, 6)), (rng.uniform(-8, 8), rng.uniform(-10, 10), rng.uniform(-9, 9))
            growth.hewn(p, (31, w - 1, 32), (at[0], at[1], at[2] + 3), rot, own, tint=(0.86, 0.84, 0.92), wear=1.5, cell=12, chips=3, shade=lambda q: 0.7 + 0.3 * growth.smooth(q[2] / 20 + 0.6))
            if own.random() < 0.7:
                growth.lump(p, (at[0] - 8, y + w - 1, 1), (9, 7, 7), own, "bark_leaves", growth.MOSS, 9, 6, 0.3)
        else:
            for _ in range(3):
                growth.broken_stone(p, (17, 21, 12), (own.uniform(-16, 16), y + own.uniform(8, w - 8), 1), (own.uniform(-20, 20), own.uniform(-20, 20), own.uniform(0, 360)), own, tint=(0.8, 0.78, 0.86), sides=9, rings=6)
        y += w
    return p


def boulder(seed, size=80):
    """A split stone with moss on its shoulders, and two smaller ones that lean on it."""
    p, rng = Part(f"Boulder{seed}"), random.Random(seed + 790)
    for i, (x, y, s) in enumerate(((0, 0, 1.0), (-0.5, 0.9, 0.55), (0.3, -0.95, 0.45))):
        big = i == 0
        growth.boulder(p, rng, (x * size, y * size, size * s * 0.36), (size * s, size * s * 1.1, size * s * 0.84), 0.2 if big else 0.08, crack=big, sides=24 if big else 16, rings=14 if big else 10)
    return p


# The dead. corpses.py made them and deadkit.py bends them into the poses that are given here.

RAGS = ((0.7, 0.56, 0.5), (0.5, 0.5, 0.6), (0.78, 0.68, 0.56), (0.56, 0.4, 0.38))


def severed_head(p, at, rng, size=1.0, yaw=0.0, lean=0.0, lod=deadkit.NEAR):
    deadkit.head(p, rng.randrange(4), at, yaw, lean, size, lod=lod)


def body(p, joints, rng, cloth=RAGS[0], sack=False, lost=(), head=True, kind=None, **pose):
    """One of the dead from the joints: head, neck, hip, and hand, elbow, knee, foot for L and R. See deadkit.lay()."""
    kind = rng.choice((0, 0, 1, 1, 2, 3)) if kind is None else kind
    return deadkit.lay(p, joints, kind, tint=cloth, sack=sack and head, lost=(*lost, *(() if head else ("head",))), yaw=rng.uniform(-25, 25), lean=rng.uniform(-12, 8), grip=rng.uniform(-15, 35), mirrored=rng.random() < 0.5, **pose)


def guts(p, at, length, rng):
    """What hangs out of somebody, down from `at`."""
    deadkit.piece(p, "hanging", at, deadkit.spin(rng.uniform(-25, 25)), (1.0, 1.0, length / 76))


def hanged(seed, rope=110, kind=None, lod=deadkit.NEAR):
    """Origin at the branch. The body is about 170 long and starts where the rope ends."""
    p, rng = Part(f"Hanged{seed}"), random.Random(seed + 800)
    sway = rng.uniform(-5, 5)
    lean = rng.choice((-1, 1))
    far = lod == deadkit.FAR
    hemp = (0.85, 0.72, 0.55)  # kit_ground.hang() knows a rope by this colour
    line = [(0, 0, 4), (0, sway * 0.4, -rope * 0.5), (2, sway - lean * 3, -rope - 14)]
    z = -rope - 24
    if far:
        p.add(shapes.tube(line, [2.4, 2.2, 2.2], 3), "tent_cloth", tint=hemp)
    else:
        growth.solid(p, shapes.tube(growth.path(line, 4), [2.6, 2.4, 2.5, 2.3, 2.5, 2.3, 2.5, 2.4, 2.6], 7), "tent_cloth", tint=hemp, sharp=None, rng=rng)
        # The noose, its coils, and the end that was left over
        for r, off, turn in ((8.2, 0, 16), (7.8, 3.2, 12)):
            ring = [(math.cos(math.tau * i / 10) * r, math.sin(math.tau * i / 10) * r, 0) for i in range(11)]
            growth.solid(p, shapes.tube(ring, [1.9] * 11, 4), "tent_cloth", (0.5, sway + lean, z + 3 + off), (lean * 14, turn, 0), hemp, None, None, rng)
        for i in range(2):
            growth.lashing(p, (2, sway - lean * (3 + i * 0.3), -rope - 10 + i * 6), 2.6, rng, (0, 0, 0), 1, 1.7, hemp)
        growth.solid(p, shapes.tube([(4, sway - lean * 3, -rope - 9), (7, sway - lean * 9, -rope - 12), (7, sway - lean * 11, -rope - 24), (6, sway - lean * 10, -rope - 31)], [1.7, 1.7, 1.6, 2.2], 5), "tent_cloth", tint=hemp, sharp=None, rng=rng)
    at = lambda x, y, d: (x + rng.uniform(-3, 3), sway + y + rng.uniform(-3, 3), z - d)
    joints = {"head": (-5, sway + lean * 8, z + 12), "neck": (2, sway, z), "hip": at(0, 0, 60), "elbowL": at(5, -25, 37), "elbowR": at(5, 25, 37), "handL": at(-3, -24, 66), "handR": at(-3, 24, 66),
              "kneeL": at(-4, -10, 102), "kneeR": at(-2, 10, 102), "footL": at(4, -9, 141), "footR": at(5, 9, 141)}
    lost = ((), ("footR",), ("handL", "footL"), ("footL", "footR"))[seed % 4]
    if kind is None:
        # Bones would not hang together for long, so there are few of them
        kind = (0, 1, 0, 3, 1, 0, 2, 1, 3)[seed % 9]
    if far:
        kind, lost = (0, 1, 3)[seed % 3], lost if seed % 2 else ()
    belly, _ = body(p, joints, rng, RAGS[seed % 4], sack=seed % 3 == 0 and not far, lost=lost, kind=kind, lod=lod, droop=55)
    if seed % 2 and not far:
        guts(p, (belly[0] + 3, belly[1], belly[2] - 2), 74, rng)
    return p


def impaled(seed, height=250):
    """A stake with a man on it."""
    p, rng = Part(f"Impaled{seed}"), random.Random(seed + 830)
    own = random.Random(seed + 8300)
    stake(p, [(0, 0, -10), (1, own.uniform(-2, 2), height * 0.5), (0, 0, height + 8)], 9.5, own, (0.78, 0.64, 0.6), 12, 0.62)
    z, side = height * 0.56, rng.choice((-1, 1))
    at = lambda x, y, d: (x + rng.uniform(-4, 4), y + rng.uniform(-4, 4), z + d)
    # It went in below and came out between the shoulders, and he sank forward over it
    joints = {"head": (-25, side * 9, z + 66), "neck": (-14, side * 2, z + 56), "hip": (4, 0, z), "elbowL": at(-18, -30, 24), "elbowR": at(-18, 30, 26), "handL": at(-26, -34, -4), "handR": at(-22, 36, -2),
              "kneeL": at(-16, -19, -36), "kneeR": at(-12, 19, -38), "footL": at(-2, -20, -76), "footR": at(0, 20, -78)}
    belly, _ = body(p, joints, rng, RAGS[seed % 3], lost=((), ("handR",), ("footL",))[seed % 3], head=seed % 4 != 3, kind=(1, 0, 3, 0, 1)[seed % 5], droop=45)
    guts(p, (belly[0] + 2, belly[1], belly[2] + 2), 84, rng)
    deadkit.stump(p, (1, 0, z + 62), (0.1, 0, 1), 7)
    # What ran down
    growth.drip(p, lambda q: (0.6, 0), lambda q: 10.4 - 3.4 * q / height, height * 0.56, height * 0.1, own, tint=(0.24, 0.1, 0.1), sides=16, thick=0.8)
    for i in range(7):
        a = math.tau * (i + own.uniform(-0.2, 0.2)) / 7
        growth.small_stone(p, (math.cos(a) * 19, math.sin(a) * 19, 2), (own.uniform(11, 15), own.uniform(9, 12), own.uniform(7, 10)), own, sides=9, rings=6, moss=0.1 if i % 3 == 0 else 0)
    return p


def corpse_into(p, at, rng, yaw=0.0, seat=False, drape=False, lost=(), head=True, cloth=None, prone=False, narrow=False, kind=None, lod=deadkit.NEAR):
    """Somebody lying on their back or face, sitting against something, or hanging over it. narrow ones lie between boards. Returns where the belly is."""
    r = lambda k=5: rng.uniform(-k, k)
    bow = 0.0
    if seat:
        joints = {"head": (-12, 6, 76), "neck": (-2, 0, 62), "hip": (-8, 0, 10), "elbowL": (-14, -27, 34), "elbowR": (-8, 28, 32), "handL": (-32, -30, 8), "handR": (-26, 34, 6), "kneeL": (-46, -15, 24), "kneeR": (-44, 17, 12), "footL": (-80, -17, 7), "footR": (-80, 24, 7)}
        bow = -5.0
    elif drape:
        joints = {"head": (-34, 6, -32), "neck": (-25, 0, -20), "hip": (22, 0, 14), "elbowL": (-32, -28, -32), "elbowR": (-32, 28, -32), "handL": (-38, -30, -60), "handR": (-40, 32, -58), "kneeL": (52, -12, -4), "kneeR": (54, 12, -6), "footL": (64, -12, -42), "footR": (64, 14, -44)}
        bow = -8.0
    else:
        joints = {"head": (74, r(10), 13), "neck": (57, 0, 12), "hip": (-2, 0, 12), "elbowL": (38, -36 + r(), 7), "elbowR": (58, 42 + r(), 7), "handL": (12 + r(14), -50 + r(), 6), "handR": (80 + r(14), 56 + r(), 6), "kneeL": (-42, -18 + r(), 15), "kneeR": (-40, 22 + r(), 9), "footL": (-80, -20 + r(10), 8), "footR": (-76, 34 + r(10), 8)}
        if narrow:
            joints |= {"elbowL": (32, -27, 10), "elbowR": (34, 27, 10), "handL": (6, -20, 20), "handR": (10, 26, 9), "kneeR": (-42, 15, 10), "footL": (-80, -14, 8), "footR": (-80, 17, 8)}
        if prone:
            joints = {k: (x, -y, z) for k, (x, y, z) in joints.items()}
    joints = {k: tuple(a + b for a, b in zip(shapes.rotate(v, (0, 0, yaw)), at)) for k, v in joints.items()}
    return body(p, joints, rng, cloth or rng.choice(RAGS[:3]), lost=lost, head=head, kind=kind, lod=lod, bow=bow, droop=60 if prone or drape else 20)[0]


def corpse(seed):
    """0 and 3 lie on their back, 1 on the face, and 2 was torn in two."""
    p, rng = Part(f"Corpse{seed}"), random.Random(seed + 860)
    look = dict(kind=(1, 0, 3, 2)[seed % 4], cloth=RAGS[(0, 2, 3, 1)[seed % 4]])
    if seed % 4 == 2:
        corpse_into(p, (27, -9, 0), rng, 10, lost=("legs", "handR"), **look)
        corpse_into(p, (-28, 11, 0), rng, -16, lost=("top",), **look)
        deadkit.piece(p, "lying", (10, -4, 0), deadkit.spin(200), 1.0)
        return p
    corpse_into(p, (0, 0, 0), rng, 0, lost=((), ("footL",), (), ("handL",))[seed % 4], prone=seed % 4 == 1, **look)
    if seed % 4 != 3:
        # It was opened, and something pulled
        deadkit.piece(p, "lying", (8, 21, 0), deadkit.spin(-50 - 20 * (seed % 4)), (1.0, 1.0, 1.1))
    return p


def body_heap(seed):
    """What the camp was swept together into."""
    p, rng = Part(f"BodyHeap{seed}"), random.Random(seed + 880)
    for i, (x, y, z, yaw) in enumerate(((0, -40, 0, 20), (10, 45, 0, 160), (-20, 5, 20, 80), (15, -10, 36, 250), (-8, 28, 50, 335))):
        corpse_into(p, (x, y, z), rng, yaw + rng.uniform(-20, 20), lost=(("handL",), (), ("footR",), (), ("handR",))[i], head=i != 3, prone=i in (1, 4), kind=(1, 3, 0, 1, 2)[(i + seed) % 5], lod=deadkit.HEAP)
    for i in range(4):
        a = i * 1.3
        severed_head(p, (-64 + 12 * math.sin(a * 2), -74 + i * 46, 0), rng, 0.95, rng.uniform(-60, 60), rng.uniform(-25, 40), deadkit.HEAP)
    return p


def flayed_rack(seed=1):
    """A frame with a hide stretched on it. The hide has hands."""
    p, rng = Part("FlayedRack"), random.Random(seed + 890)
    wood = (0.82, 0.7, 0.68)
    for side in (-1, 1):
        y = side * 62
        growth.bole(p, growth.path([(0, y, -8), (5, y + rng.uniform(-3, 3), 90), (8, y, 198)], 4), [7.6, 6.6, 5.6], 10, 0.14, rng, tint=wood, knots=((0.35, 3, 4.5), (0.7, 2, 4)))
        growth.bole(p, growth.path([(62, y * 1.1, -4), (34, y * 1.05, 76), (9, y, 150)], 3), [5.4, 4.8, 4.2], 8, 0.14, rng, tint=wood)
        growth.small_stone(p, (4, y + 13, 2), (11, 13, 8), rng, sides=9, rings=6)
        growth.small_stone(p, (-13, y - 4, 2), (10, 9, 7), rng, sides=9, rings=6)
    for z, r in ((24, 5.6), (178, 5.9)):
        growth.bole(p, growth.path([(1, -80, z + 2), (1, 0, z - 2), (1, 80, z + 1)], 4), [r * 1.05, r, r * 0.9], 9, 0.14, rng, tint=wood, knots=((0.3, 3, 4),))
        for side in (-1, 1):
            for turn in (-38, 38):
                growth.lashing(p, (3, side * 62, z), 8.2, rng, (turn, 0, 0), 3, 1.5)
    outline = [(-9, 172), (9, 172), (15, 158), (22, 147), (52, 166), (62, 160), (56, 147), (32, 122), (25, 84), (40, 46), (46, 32), (28, 32), (9, 64), (0, 70), (-9, 64), (-28, 32), (-46, 32), (-40, 46), (-25, 84), (-32, 122), (-56, 147), (-62, 160), (-52, 166), (-22, 147), (-15, 158)]
    smooth_ = growth.path(outline + outline[:1], 2)[:-1]
    n, centre, wave, fray = len(smooth_), (0, 110), growth.noise(rng, 34), growth.noise(rng, 9)
    shares = (0.0, 0.2, 0.42, 0.64, 0.84, 0.95, 1.0)
    verts, light = [], []
    for k, t in enumerate(shares):
        for y, z in smooth_ if k else [centre]:
            y, z = centre[0] + (y - centre[0]) * t, centre[1] + (z - centre[1]) * t
            reach = math.hypot(y / 50, (z - 110) / 70)
            # It sags in the middle and dried in folds that run to the cords. Its rim curls up
            x = -4 - 7 * max(0.0, 1 - reach) + 2.2 * wave((0, y, z)) - 2.6 * (k == 6)
            verts.append((x, y + 1.2 * fray((y, z, 0)) * (k > 4), z + 1.2 * fray((z, y, 0)) * (k > 4)))
            pale = 0.8 + 0.26 * wave((z, y, 9)) - 0.1 * max(0.0, fray((y, z, 5)))
            raw = growth.smooth((t - 0.7) / 0.3)
            light.append(tuple(c * pale * (1 - raw) + d * raw for c, d in zip((0.66, 0.42, 0.34), (0.5, 0.1, 0.1))))
    at = lambda k, i: 0 if k == 0 else 1 + (k - 1) * n + i % n
    faces = [(0, at(1, i + 1), at(1, i)) for i in range(n)] + [(at(k, i), at(k, i + 1), at(k + 1, i + 1), at(k + 1, i)) for k in range(1, 6) for i in range(n)]
    if growth.normal_of([verts[i] for i in faces[0]])[0] > 0:
        faces = [f[::-1] for f in faces]
    growth.put(p, verts, faces, "skin", None, light, None, rng=rng)
    growth.put(p, [(x + 1.6, y, z) for x, y, z in verts], [f[::-1] for f in faces], "flesh", None, [0.6] * len(verts), None, rng=rng)
    # What was a face
    hole = lambda y, z, ry, rz: growth.solid(p, shapes.ball(1.4, ry, rz, 9, 6), "cloth", (-6.5 + 2.2 * wave((0, y, z)), y, z), tint=(0.1, 0.03, 0.03), sharp=None, rng=rng)
    for args in ((-5.5, 160, 3.0, 1.1), (5, 159, 2.6, 1.3), (0.6, 149, 1.7, 4.6), (4, 112, 1.6, 9)):
        hole(*args)
    for y, z in ((-9, 172), (9, 172), (62, 160), (-62, 160), (46, 32), (-46, 32), (28, 32), (-28, 32), (56, 147), (-56, 147), (32, 122), (-32, 122), (25, 84), (-25, 84), (36, 54), (-36, 54), (22, 147), (-22, 147)):
        side, high = (1 if y > 0 else -1), z > 155 and abs(y) < 50
        far = (1, y * 1.3, 177) if high else (1, y * 0.9, 25) if z < 40 else (2, side * 57, z + rng.uniform(-9, 9))
        growth.solid(p, shapes.tube([(-7, y * 0.94, z), (-4, (y + far[1]) / 2, (z + far[2]) / 2 - 0.6), far], [1.3, 1.1, 1.2], 5), "tent_cloth", tint=(0.8, 0.68, 0.52), sharp=None, rng=rng)
        growth.solid(p, shapes.ball(1.2, 2.0, 2.0, 7, 5), "flesh", (-5.5, y * 0.93, z), tint=(0.5, 0.3, 0.3), sharp=None, rng=rng)
    # What was under it
    for x, y, size in ((-6, 4, (21, 30, 10)), (-16, -22, (13, 16, 8)), (-18, 24, (12, 14, 8))):
        growth.lump(p, (x, y, 3), size, rng, tint=(0.3, 0.22, 0.24))
    deadkit.piece(p, "lying", (-20, -8, 6), deadkit.spin(20), 1.1)
    bone_stick(p, (-14, 12, 13), 38, (74, 0, 30))
    bone_stick(p, (-20, -14, 11), 30, (80, 0, -50))
    return p


def claw(p, at, direction, length, radius, rng, tint=PALE, depth=1):
    """A bare branch that wanders upwards and forks. depth 0 is a twig."""
    points, end = curve(at, direction, length, 4, rng, 0.3, (0, 0, 0.1))
    growth.bole(p, growth.path(points, (1, 2, 2)[depth]), [radius * (1 - 0.2 * k) for k in range(4)] + [max(0.5, radius * 0.1)], (4, 7, 9)[depth], (0, 0.1, 0.16)[depth], rng, tint=tint, cap=False)
    if depth:
        for k in (2, 3, 4):
            claw(p, points[k], (end[0] + rng.uniform(-0.9, 0.9), end[1] + rng.uniform(-0.9, 0.9), end[2] + rng.uniform(-0.25, 0.5)), length * rng.uniform(0.4, 0.62), radius * (1 - 0.2 * k) * 0.75 + 0.4, rng, tint, depth - 1)


def hanging_tree(seed, height=620, bodies=3):
    """A dead tree with long level arms towards the sides, and those who hang from them."""
    p, rng = Part(f"HangingTree{seed}"), random.Random(seed + 330)
    trunk, _ = curve((0, 0, -20), (0, 0, 1), height * 0.86, 6, rng, 0.12, (0, 0, 0.1))
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 7 for i in range(7)]
    knots = [(rng.uniform(0.15, 0.55), rng.uniform(1.8, 4.4), height * rng.uniform(0.022, 0.034)) for _ in range(4)]
    growth.bole(p, growth.path(trunk, 4), [height * r for r in (0.066, 0.055, 0.048, 0.044, 0.039, 0.03, 0.016)], 17, 0.2, rng, tint=PALE, flare=(height * 0.17, 0.75, feet), knots=knots, moss=0.25)
    for i, a in enumerate(feet):
        growth.root(p, (math.cos(a) * height * 0.055, math.sin(a) * height * 0.055, 0), a, height * rng.uniform(0.16, 0.31), height * rng.uniform(0.02, 0.031), rng, PALE, height * 0.06, fork=i % 2 == 0)
    for i in range(3):
        a, t = rng.uniform(2.4, 3.9), 0.9 + i * 0.5
        q = tuple(u + (v - u) * (t % 1) for u, v in zip(trunk[int(t)], trunk[int(t) + 1]))
        growth.shelf(p, (q[0] + math.cos(a) * height * 0.05, q[1] + math.sin(a) * height * 0.05, q[2]), (math.cos(a), math.sin(a)), height * rng.uniform(0.022, 0.034), (0.27, 0.2, 0.16))
    for k in (1, 2, 3):
        a = rng.uniform(1.6, 4.7)
        growth.stub(p, trunk[k], (math.cos(a), math.sin(a), 0.3), height * rng.uniform(0.07, 0.1), height * 0.017, rng, PALE)
    # kit_ground.hang() lets the wind take what follows a rope, up to the next piece of bark
    for i in range(bodies):
        side = 1 if i % 2 else -1
        start, reach = trunk[4 if i < 2 else 5], height * (0.42 if i < 2 else 0.3)
        arm, end = curve(start, (-0.25, side, 0.2), reach, 5, rng, 0.14, (0, 0, -0.03))
        radii = [height * r for r in (0.034, 0.028, 0.024, 0.019, 0.013, 0.004)]
        growth.bole(p, growth.path(arm, 2), radii, 10, 0.18, rng, tint=PALE, cap=False, moss=-0.12, moss_way=(0, 0, 1), knots=((rng.uniform(0.25, 0.6), rng.uniform(0, 6), height * 0.016),))
        for k in (2, 3, 4):
            claw(p, arm[k], (rng.uniform(-0.5, 0.5), side * 0.6, 0.9), height * 0.17, radii[k] * 0.62, rng)
        growth.lashing(p, arm[4], radii[4] * 1.1, rng, (90, 0, math.degrees(math.atan2(-(arm[5][0] - arm[3][0]), arm[5][1] - arm[3][1]))), 4, 1.7, (0.78, 0.64, 0.46))
        merge(p, hanged(seed * 3 + i, 60 + 45 * (i % 3), lod=deadkit.HEAP), arm[4], rng.uniform(-25, 25))
    for i in range(5):
        claw(p, trunk[-1 - i % 2], (rng.uniform(-0.7, 0.7), rng.uniform(-1, 1), 0.8), height * 0.24, height * 0.015, rng)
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
