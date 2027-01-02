"""The nature of the whole land in the quality of the grove: rock, shrubs, dead and living trees, under the names that the older kits gave them.

The functions of kit.py, kit_forest.py, kit_clearing.py, kit_river.py, kit_moor.py, kit_heath.py, kit_wonders.py and kit_ground.py that made
them call these, so that no stage has to be composed again. It is built on grove_kit.py, which has the methods: bark of plates, rock that broke
along its beds, leaves that are leaves. Plain Python, no bpy. Silhouettes are made for a camera that looks down at 36 degrees and for a low sun:
crowns have gaps, dead trees one clear gesture, and rocks large planes with a worn edge.

Whatever is made of grove_bark, grove_rock, grove_horn, grove_moss and old_timber alone is opaque, stands still and is fit for Nanite.
"""

import functools
import math
import random

import grove_kit
import growth
import rpg_mesh as shapes
from grove_kit import BARK, HERB, LEAF, LEAVES, ROCK, Foliage, add, armed, brambles, broken, chance, clump, cover, crawl, cross, curl, dot, limb, pad, stone, unit
from growth import clamp, mix, smooth
from kit import Part

# Models that get two simpler steps for the distance, by the beginning of their name. build_stage.py adds them to those of every stage
STEPS = ["Boulder", "RockRib", "BankStone", "StoneMan", "Menhir", "BrokenStone", "FallenStone", "Cairn", "RedTree", "BareTree", "BurntTree", "Pine", "Willow", "BentTree", "BogOak", "WindThorn", "Thorn", "Brambles", "Juniper", "Bush", "Shrub",
         "Reeds", "Log", "Stump", "Roots", "FallenBranch", "RuinWallGrove"]
COLD = (0.84, 0.85, 0.9)


# Rock

def boulder(seed, size=80):
    """A stone that has split: one large half with planes, two that lean on it, and crumbs at its foot."""
    p, rng = Part(f"Boulder{seed}"), random.Random(seed * 89 + 790)
    flat = (0.8, 0.62, 0.95)[seed % 3]
    stone(p, (0, 0, size * flat * 0.2), (size * 1.06, size * 1.16, size * flat * 1.16), rng, 0.08, COLD, fine=0.76, cracks=2, bedding=0.3, edge=40, planes=10)
    for x, y, s in ((-0.55, 0.92, 0.5), (0.25, -1.0, 0.42)):
        stone(p, (x * size, y * size, size * s * 0.3), (size * s, size * s * 1.25, size * s * 0.8), rng, 0.05, COLD, tilt=(rng.uniform(-14, 14), rng.uniform(-14, 14)), fine=0.46, boxy=0.5, cracks=0, edge=36, planes=8)
    for _ in range(3):
        a, s = rng.uniform(1.4, 5.0), size * rng.uniform(0.1, 0.17)
        stone(p, (math.cos(a) * size * 1.25, math.sin(a) * size * 1.35, s * 0.2), (s, s * 1.3, s * 0.7), rng, 0, COLD, fine=0.24, boxy=0.5, cracks=0)
    return p


@functools.lru_cache(maxsize=None)
def boulders(seed, size=60):
    """The one that stands most often: along every edge of rock. About 2,300 triangles."""
    p, rng = Part(f"BoulderOld{seed}"), random.Random(seed * 23 + 4)
    flat = (0.86, 0.66, 1.02)[seed % 3]
    stone(p, (0, 0, size * flat * 0.2), (size * 1.05, size * 1.22, size * flat * 1.16), rng, 0.08, COLD, fine=0.78, cracks=2, bedding=0.32, edge=40, planes=10)
    for k in range(4):
        a, s = rng.uniform(1.5, 5.3), size * (0.44 if k == 0 else rng.uniform(0.14, 0.3))
        stone(p, (math.cos(a) * size * 1.1, math.sin(a) * size * 1.28, s * 0.25), (s, s * rng.uniform(1.0, 1.5), s * rng.uniform(0.55, 0.85)), rng, 0.06 if k == 0 else 0, COLD, edge=36, planes=8, tilt=(rng.uniform(-14, 14), rng.uniform(-14, 14)), fine=0.4 if k == 0 else 0.25, boxy=0.7 * (k % 2), cracks=0)
    return p


def rib(seed):
    """The bare rock of the ridge comes through the ground: slabs of one bed that all dip the same way, and show the sun their broken edge."""
    p, rng = Part(f"RockRib{seed}"), random.Random(seed * 97 + 2850)
    for i in range(4):
        high = rng.uniform(26, 44)
        stone(p, (-95 + i * 62 + rng.uniform(-12, 12), rng.uniform(-55, 55), high * 0.12), (rng.uniform(46, 70), rng.uniform(100, 165), high), rng, 0.06 if i % 2 else 0, (0.86, 0.87, 0.93), edge=36, yaw=rng.uniform(-10, 10),
              tilt=(rng.uniform(-4, 4), rng.uniform(-15, -7)), fine=0.6, boxy=0.75, bedding=0.42, cracks=2)
    for _ in range(4):
        s = rng.uniform(8, 17)
        stone(p, (-140 + rng.uniform(-30, 30), rng.uniform(-140, 140), s * 0.2), (s, s * 1.4, s * 0.6), rng, 0, (0.86, 0.87, 0.93), fine=0.24, boxy=0.8, cracks=0)
    return p


def bank_stone(seed, size=62):
    """Stones half in the water, which mark the edge. What is below the mark of the last flood is dark and wet."""
    p, rng = Part(f"BankStone{seed}"), random.Random(seed * 41 + 1040)
    for i in range(4):
        s = size * rng.uniform(0.5, 1.0)
        start = len(p.faces)
        stone(p, (rng.uniform(-24, 30), (i - 1.5) * size * 0.82, rng.uniform(-20, -4)), (s * 0.84, s * 1.08, s * 0.68), rng, 0.06, (0.9, 0.9, 0.92), edge=30, fine=0.5 if s > size * 0.7 else 0.36, boxy=0.3, cracks=1)
        for k in range(start, len(p.faces)):
            p.colors[k] = [tuple(c * (0.5 + 0.5 * smooth((p.verts[v][2] + 4) / 16)) for c in colour) for colour, v in zip(p.colors[k], p.faces[k])]
    return p


def stone_man(seed):
    """Flat stones piled up to somebody who waits. Travellers left them, to have company."""
    p, rng, z = Part(f"StoneMan{seed}"), random.Random(seed * 43 + 2860), 0.0
    for k, (wide, high) in enumerate(((42, 32), (35, 27), (38, 20), (30, 25), (60 if seed % 2 else 32, 14), (21, 13), (19, 27))):
        stone(p, (rng.uniform(-4, 4), rng.uniform(-4, 4) + 6 * (seed % 3 - 1) * (k > 3), z + high * 0.45), (wide * 0.9, wide * 1.12, high * 0.72), rng, 0.3 if k in (0, 4) else 0, (0.9, 0.89, 0.92), yaw=rng.uniform(-18, 18),
              tilt=(rng.uniform(-5, 5), rng.uniform(-5, 5)), fine=0.44 if k < 4 else 0.36, boxy=0.45, bedding=0.2, cracks=0)
        z += high * 0.9
    for _ in range(4):
        a, s = rng.uniform(0, math.tau), rng.uniform(8, 15)
        stone(p, (math.cos(a) * 52, math.sin(a) * 56, s * 0.2), (s, s * 1.3, s * 0.6), rng, 0, (0.86, 0.85, 0.88), fine=0.24, boxy=0.5, cracks=0)
    return p


@functools.lru_cache(maxsize=None)
def flat_stone(seed):
    """A stone of an old path, flush with the ground, sunk at one side."""
    p, rng = Part(f"FlatStone{seed}"), random.Random(seed * 47 + 450)
    size = 44 + 4 * (seed % 3)
    stone(p, (0, 0, -3), (size, size * 1.16, 10), rng, 0.1, (0.84, 0.84, 0.88), tilt=(rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)), fine=0.46, boxy=0.2, bedding=0.12, cracks=1)
    return p


@functools.lru_cache(maxsize=None)
def field_stones(seed):
    """Stones that lie in open earth, a few of one size and their crumbs. About 400 triangles."""
    p, rng = Part(f"PlantStones{seed}"), random.Random(seed * 101 + 13)
    for i in range(5):
        a, s = i * growth.GOLDEN + rng.uniform(-0.3, 0.3), (15, 10, 8, 6, 5)[i] * rng.uniform(0.8, 1.2)
        far = (0, 22, 30, 36, 44)[i]
        stone(p, (math.cos(a) * far, math.sin(a) * far, s * 0.12), (s, s * rng.uniform(1.0, 1.5), s * rng.uniform(0.5, 0.8)), rng, 0, (0.8, 0.79, 0.82), tilt=(rng.uniform(-12, 12), rng.uniform(-12, 12)), fine=0.24 if s > 9 else 0.18, boxy=0.5 * (i % 2), cracks=0)
    return p


def standing(p, rng, height, width, thick, lean=0.0, sides=40, rings=30):
    """A raised stone: a slab with a face that somebody chose, split along its grain, one shoulder lost, moss at its foot. Returns front(y, z), the X of its face."""
    lumps, fine, seed = growth.noise(rng, width * 0.7), growth.noise(rng, width * 0.13), rng.randrange(1 << 20)
    rows = ((1.1, -40), (1.06, height * 0.08), (1.0, height * 0.4), (0.96, height * 0.7), (0.84, height * 0.9), (0.62, height))
    slant, lost = rng.choice((-1, 1)) * rng.uniform(0.07, 0.15) * height, rng.choice((-1, 1))
    cuts = [(unit((rng.uniform(-0.2, 0.3), lost, rng.uniform(0.55, 0.9))), 0.42), (unit((rng.uniform(-0.3, 0.2), -lost, rng.uniform(0.8, 1.3))), 0.58), (unit((-1, 0.2 * lost, 0.9)), 0.66)]
    grain = [rng.uniform(-0.4, 0.4) * width for _ in range(3)]
    verts, light = [], []
    for k in range(rings + 1):
        z = mix(-40, height, k / rings)
        (s0, z0), (s1, z1) = next((a, b) for a, b in zip(rows, rows[1:]) if z <= b[1] + 1e-6)
        scale = mix(s0, s1, clamp((z - z0) / (z1 - z0)))
        for i in range(sides):
            a = math.tau * (i + 0.5) / sides
            c, s = math.cos(a), math.sin(a)
            b = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5) * scale
            x, y, shade = c * b * thick / 2, s * b * width / 2, 1.0
            # Beds that lie flat in its sides, and grain that runs up its face
            bed = z / 31 + 0.3 * lumps((x, y, z))
            joint = min(bed % 1, 1 - bed % 1)
            if abs(s) > 0.6:
                y *= 1 - 0.035 * (1 - smooth(joint / 0.16)) + 0.05 * (chance(seed, math.floor(bed), int(s > 0)) - 0.5)
                shade *= 0.6 + 0.4 * smooth(joint / 0.16)
            for g in grain:
                off = abs(y - g - 9 * lumps((3, g, z))) / 3.2
                if off < 1 and z > height * 0.1:
                    x *= 1 - 0.07 * (1 - off)
                    shade *= 0.5 + 0.5 * off
            x *= 1 + 0.07 * lumps((x, y, z)) + 0.02 * fine((x, y, z))
            q = [x, y, z + slant * y / width * smooth(z / height * 2.2 - 1.2)]
            for n, far in cuts:
                over = q[0] / thick * n[0] + q[1] / width * n[1] + (q[2] - height * 0.5) / height * n[2] - far * 0.8
                if over > 0:
                    q = [q[0] - over * n[0] * thick * 0.9, q[1] - over * n[1] * width * 0.9, q[2] - over * n[2] * height * 0.9]
                    shade = 0.98 + 0.05 * fine(q)
            verts.append((q[0], q[1] + lean * q[2] / height, q[2]))
            light.append(shade * (0.4 + 0.6 * smooth((z + 20) / (height * 0.5))))
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(rings) for i in range(sides)]
    last = verts[-sides:]
    middle = tuple(sum(q[k] for q in last) / sides for k in range(3))
    top = len(verts)
    verts += [tuple(mix(c, m, 0.5) + (3 * lumps(q) if k == 2 else 0) for k, (c, m) in enumerate(zip(q, middle))) for q in last] + [middle]
    light += [0.95] * (sides + 1)
    faces += [(top - sides + i, top - sides + (i + 1) % sides, top + (i + 1) % sides, top + i) for i in range(sides)] + [(top + i, top + (i + 1) % sides, top + sides) for i in range(sides)]
    growth.put(p, verts, faces, ROCK, None, light, 30, (0.8, 0.81, 0.87), rng=rng)
    cover(p, verts, faces, rng, 0.3, 3.5, size=24)
    cover(p, verts, faces, rng, 0.8, 3.0, (-0.7, 0.5, 0.3), size=34, less=lambda v: 2.4 * smooth((v[2] + 10) / (height * 0.3)))
    face = [v for v in verts if v[0] < -thick * 0.2]

    def front(y, z):
        near = sorted(((v[1] - y) ** 2 + (v[2] - z) ** 2 + 0.01, v[0]) for v in face)[:4]
        return sum(x / d for d, x in near) / sum(1 / d for d, x in near)

    return front


BED, BLOCK = 66, 175.0  # How high the beds of the rock of the land are, and how wide its blocks


@functools.lru_cache(maxsize=None)
def _corner(bed, i, j):
    return (i + chance(bed, i, j, 1)) * BLOCK, (j + chance(bed, i, j, 2)) * BLOCK


@functools.lru_cache(maxsize=200000)
def ledge(x, y, z):
    """(how far rock stands out of its slope in cm, light) at a place of the land: blocks in beds, with open joints. The same for all neighbours."""
    s = z + 9 * math.sin(x * 0.006 + y * 0.008) + 0.06 * x
    k = math.floor(s / BED)
    edge = lambda n: BED * (n + 0.5 * chance(n, 7))
    while s < edge(k):
        k -= 1
    while s >= edge(k + 1):
        k += 1
    low, high, ci, cj, near = edge(k), edge(k + 1), int(x // BLOCK), int(y // BLOCK), []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            u, v = _corner(k, ci + a, cj + b)
            near.append((math.hypot(x - u, y - v), ci + a, cj + b, u, v))
    near.sort()
    (d, i, j, u, v), far = near[0], near[1][0]
    on = smooth(min(s - low, high - s, (far - d) * 0.55) / 25)
    # Every block has a face of its own, turned a little to one side and leaning
    own = 26 * chance(k, i, j) + 16 * chance(k, 3) + (chance(k, i, j, 4) - 0.5) * 0.24 * (x - u) + (chance(k, i, j, 5) - 0.5) * 0.24 * (y - v) + (chance(k, i, j, 6) - 0.3) * 0.3 * (s - low - 30)
    # At a joint all blocks are equally deep, so that no step is steeper than the grid can draw
    return max(2.0, 9 + (own + 5) * on), 0.3 + 0.7 * on * (0.86 + 0.14 * chance(k, i, j, 8))


# Needles

def spray(f, at, angle, long, wide, droop, light, hue, rng, pairs=6, arch=0.14, rise=0.0):
    """A bough of needles: twigs to both sides of a middle one, each a shape of its own, longest in the lower half, all sloping like a roof."""
    c, s, roll = math.cos(angle), math.sin(angle), rng.uniform(-0.22, 0.22)
    spot = lambda t: (at[0] + c * long * t, at[1] + s * long * t, at[2] + long * (arch * math.sin(math.pi * min(1, t * 1.06)) + rise * t) - droop * t ** 1.7)
    cell, low = LEAVES[hue], light * 0.3
    for k in range(pairs):
        t = (k + 0.35) / pairs
        q, ahead = spot(t), unit(shapes._sub(spot(min(1.0, t + 0.08)), spot(max(0.0, t - 0.04))))
        side = unit((-ahead[1], ahead[0], roll))
        reach = wide * (1.0 - 0.72 * t) * smooth(t * 5 + 0.35) * rng.uniform(0.78, 1.18)
        for sign in (-1, 1):
            way = unit((side[0] * sign + ahead[0] * 0.75, side[1] * sign + ahead[1] * 0.75, sign * side[2] + ahead[2] * 0.75 - 0.26 - rng.uniform(0, 0.16)))
            f.leaf(q, way, (0.0, 0.0, 1.0), reach, reach * 0.29, cell, light * rng.uniform(0.75, 1.1) * (0.55 + 0.45 * t), False, 0.16, 0.3, low=low)
    for a, b in ((0.0, 0.5), (0.42, 1.06)):
        p, q = spot(a), spot(b)
        f.leaf(p, unit(shapes._sub(q, p)), (0.0, 0.0, 1.0), math.dist(p, q) * 1.06, wide * 0.24, cell, light, False, 0.0, 0.2, low=low if a == 0 else light * 0.7)


def _heart(f, rows, light, sides=9, turn=0.0):
    """The dark inside of a crown. rows are (height, radius), and every second corner stands back."""
    start, (u0, v0) = len(f.verts), (LEAVES["black"] % 8 / 8 + 0.03, 1 - (LEAVES["black"] // 8 + 1) / 8 + 0.03)
    for k, (z, r) in enumerate(rows):
        for i in range(sides):
            a = math.tau * (i + 0.5 * (k % 2)) / sides + turn
            m = r * (0.72 if (i + k) % 2 else 1.1)
            f.verts.append((math.cos(a) * m, math.sin(a) * m, z))
            f.colours.append((light,) * 3)
    for k in range(len(rows) - 1):
        for i in range(sides):
            n = (i + 1) % sides
            f.faces.append((start + k * sides + i, start + k * sides + n, start + (k + 1) * sides + n, start + (k + 1) * sides + i))
            f.uvs.append([(u0, v0), (u0 + 0.06, v0), (u0 + 0.06, v0 + 0.06), (u0, v0 + 0.06)])


def _feet(p, rng, count, thick, reach, tint, shade, sides=8, forks=True):
    """Roots that leave a trunk and go under."""
    angles = [math.tau * (i + rng.uniform(-0.3, 0.3)) / count for i in range(count)]
    for i, a in enumerate(angles):
        r, far = thick * rng.uniform(0.28, 0.44), reach * rng.uniform(0.65, 1.25)
        line = crawl(rng, math.cos(a) * thick * 0.85, math.sin(a) * thick * 0.85, a, far, 5, 0.32, r * 0.7, -9, thick * 0.45)
        limb(p, line, [r * 1.3, r * 0.9, r * 0.62, r * 0.38, r * 0.12], rng, sides, 2, (9, 32), 0.14, shade, tint)
        if forks and i % 2 == 0:
            at = line[2]
            limb(p, [(at[0], at[1], at[2] - r * 0.2)] + crawl(rng, at[0], at[1], a + rng.choice((-1, 1)) * 0.8, far * 0.5, 3, 0.3, r * 0.4, -7)[1:], [r * 0.5, r * 0.3, r * 0.1], rng, 5, 2, (8, 30), 0.1, shade, tint)
    return angles


@functools.lru_cache(maxsize=None)
def pine(seed, height):
    """A black fir: whorls of boughs with air between them, some lost, the lowest dead. Its outline is ragged from every side. About 11,000 triangles."""
    p, rng, f = Part(f"Pine{seed}"), random.Random(seed * 103 + 7), Foliage(LEAF)
    thick, lean = height * 0.032, (rng.uniform(-0.02, 0.02) * height, rng.uniform(-0.02, 0.02) * height)
    shade = lambda q: (0.5 + 0.5 * smooth(q[2] / 70)) * (1 - 0.7 * smooth((q[2] / height - 0.12) / 0.16))
    wood = (0.84, 0.8, 0.8)
    feet = _feet(p, rng, 6, thick, height * 0.14, wood, shade, 7)
    limb(p, [(0, 0, -20), (lean[0] * 0.2, -lean[1] * 0.2, height * 0.16), (lean[0] * 0.7, lean[1] * 0.3, height * 0.5), (*lean, height * 0.97)], [thick * 1.05, thick * 0.86, thick * 0.6, thick * 0.34, 1.5], rng, 16, 11, (11, 40), 0.13, shade, wood,
         lobes=[(a, 0.45, height * 0.05, 0.34) for a in feet], knots=[(0.12, math.pi, thick * 0.3)])
    middle = lambda z: (lean[0] * smooth(z / height), lean[1] * smooth(z / height))
    for i in range(6):
        # What died in the shade
        a, z, r = rng.uniform(0, math.tau), height * rng.uniform(0.08, 0.19), height * rng.uniform(0.06, 0.13)
        x, y = middle(z)
        limb(p, [(x, y, z), (x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, z + r * 0.05), (x + math.cos(a + 0.2) * r, y + math.sin(a + 0.2) * r, z - r * 0.22)], [3.4, 2.2, 0.6], rng, 5, 2, (8, 30), 0.1, None, (0.6, 0.58, 0.6))
    reach_at = lambda t: height * (0.262 * (1 - t) ** 0.88 + 0.016)
    _heart(f, [(height * (0.15 + 0.8 * t), reach_at(t) * (0.5 if k % 2 else 0.3)) for k, t in enumerate([i / 10 for i in range(11)])], 0.5)
    z, tier = height * 0.15, 0
    while z < height * 0.93:
        t = (z / height - 0.15) / 0.85
        reach, count = reach_at(t), max(5, round(11 * (1 - 0.48 * t)))
        x, y = middle(z)
        for i in range(count):
            if t < 0.85 and rng.random() < 0.13:
                continue
            a = math.tau * (i + 0.5 * (tier % 2) + rng.uniform(-0.22, 0.22)) / count
            far = reach * rng.choice((0.72, 0.95, 1.0, 1.1, 1.24))
            light = (0.55 + 0.45 * t) * rng.uniform(0.82, 1.06)
            at = (x + math.cos(a) * 3, y + math.sin(a) * 3, z + reach * 0.2 + rng.uniform(-8, 8))
            hue = "dry needle" if t < 0.3 and rng.random() < 0.07 else "needle"
            spray(f, at, a, far, far * 0.5, min(far * rng.uniform(0.42, 0.62), at[2] - 24), light, hue, rng, 10 if t < 0.6 else 7, 0.12)
            # Below it hangs the twig that gets no light
            spray(f, add(at, (math.cos(a) * far * 0.2, math.sin(a) * far * 0.2, -far * 0.08)), a + rng.choice((-1, 1)) * rng.uniform(0.3, 0.55), far * 0.68, far * 0.4, min(far * 0.55, at[2] - 20), light * 0.45, "needle", rng, 6, 0.04)
        z += reach * 0.29 + 13
        tier += 1
    for i in range(5):
        spray(f, (*lean, height * 0.93), math.tau * i / 5, height * 0.035, height * 0.026, height * 0.012, 1.0, "needle", rng, 3, 0.2, 0.7)
    f.leaf((*lean, height * 0.95), (0, 0, 1), (-1, 0, 0), height * 0.07, height * 0.012, LEAVES["needle"], 1.0, False)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def juniper(seed, height=85):
    """A low bush that sprawls: boughs that lie on the ground and turn up at their ends, a few that stand. Blue and grey, with dry ones among them."""
    p, rng, f = Part(f"Juniper{seed}"), random.Random(seed * 107 + 3), Foliage(HERB)
    _heart(f, [(-4, height * 0.5), (height * 0.16, height * 0.46), (height * 0.36, height * 0.24), (height * 0.46, height * 0.04)], 0.5, 8)
    side = rng.uniform(0, math.tau)
    for ring, (count, rise, long, droop, light) in enumerate(((11, 0.05, 1.05, 0.12, 0.62), (9, 0.34, 0.86, 0.3, 0.82), (6, 0.85, 0.62, 0.3, 1.0))):
        for i in range(count):
            a = math.tau * (i + 0.5 * (ring % 2) + rng.uniform(-0.3, 0.3)) / count
            far = height * long * rng.uniform(0.62, 1.2) * (1 + 0.28 * math.cos(a - side))
            spray(f, (math.cos(a) * height * 0.1, math.sin(a) * height * 0.1, height * (0.12 + 0.13 * ring)), a, far, far * 0.46, far * droop, light * rng.uniform(0.8, 1.08), "dry needle" if rng.random() < 0.1 else "juniper", rng, 9, 0.16, rise)
    for i in range(4):
        a = rng.uniform(0, math.tau)
        limb(p, [(0, 0, -5), (math.cos(a) * height * 0.3, math.sin(a) * height * 0.3, height * 0.22), (math.cos(a + 0.3) * height * 0.62, math.sin(a + 0.3) * height * 0.62, height * rng.uniform(0.2, 0.62))], [3.2, 2.2, 0.6], rng, 5, 2, (8, 30), 0.1, None, (0.6, 0.56, 0.58))
    f.hand_over(p)
    return p


def bent_tree(seed, height=430):
    """A pine that has never known a day without wind. It grows to +Y: a flag of flat cushions on one side, and broken stubs on the other."""
    p, rng, f = Part(f"BentTree{seed}"), random.Random(seed * 109 + 2840), Foliage(LEAF)
    wood, far, thick = (0.94, 0.9, 0.9), height * rng.uniform(0.62, 0.84), height * 0.056
    shade = lambda q: 0.55 + 0.45 * smooth(q[2] / 80)
    points = [(0, 0, -18), (5, -height * 0.02, height * 0.2), (-7, far * 0.2, height * 0.46), (3, far * 0.5, height * 0.7), (-4, far * 0.95, height * 0.84), (6, far * 1.35, height * 0.88)]
    feet = _feet(p, rng, 6, thick, height * 0.24, wood, shade)
    limb(p, points, [thick * 1.05, thick * 0.86, thick * 0.7, thick * 0.5, thick * 0.28, 2], rng, 18, 7, (11, 44), 0.14, shade, wood, lobes=[(a, 0.5, height * 0.06, 0.34) for a in feet], knots=[(0.3, 3.0, thick * 0.34)], twist=0.01)
    line = growth.path(points, 6)
    for k, (side, long, lift) in enumerate(((-1, 0.34, 0.02), (1, 0.38, 0.05), (-1, 0.32, 0.08), (1, 0.3, 0.06), (-1, 0.26, 0.05), (1, 0.22, 0.03), (0, 0.2, 0.05))):
        q = line[12 + k * 2]
        a = math.pi / 2 + side * rng.uniform(0.35, 0.8)
        end = (q[0] + math.cos(a) * height * long, q[1] + math.sin(a) * height * long, q[2] + height * lift)
        limb(p, [q, ((q[0] + end[0]) / 2 + 6, (q[1] + end[1]) / 2, (q[2] + end[2]) / 2 - 7), end], [thick * 0.3, thick * 0.2, 1.4], rng, 7, 3, (8, 30), 0.12, None, wood)
        for j in range(20):
            # A flat cushion: boughs around its end, combed by the wind
            b = j * growth.GOLDEN
            r = height * 0.13 * math.sqrt(j / 20)
            at = (end[0] + math.cos(b) * r * 1.2 - math.cos(a) * 14, end[1] + math.sin(b) * r - math.sin(a) * 14, end[2] + height * 0.03 * (1 - j / 20) + 2)
            turn = math.pi / 2 + math.remainder(b - math.pi / 2, math.tau) * 0.5
            spray(f, at, turn, height * rng.uniform(0.11, 0.17), height * 0.085, height * rng.uniform(0.0, 0.05), rng.uniform(0.55, 1.0) * (1 - 0.35 * j / 20), "needle" if j % 6 else "dry needle", rng, 5, 0.1)
    for k in (5, 9, 13, 17):
        q, r = line[k], rng.uniform(4, 7)
        way = unit((rng.uniform(-0.5, 0.5), -1, 0.3))
        rings, _ = limb(p, [q, add(q, way, 30), add(q, way, rng.uniform(44, 74))], [r * 1.3, r, r * 0.8], rng, 7, 2, (8, 30), 0.13, None, wood)
        broken(p, rings[-1], way, r, rng, 1.8)
    f.hand_over(p)
    return p


# Dead wood that still stands

def _twigs(p, rng, at, way, long, r, tint, depth=1):
    """A branch that wanders and ends in a few fingers."""
    side = unit(cross(way, (rng.uniform(-1, 1), rng.uniform(-1, 1), 0.3)))
    bend = rng.uniform(-0.3, 0.3)
    points = [at, add(add(at, way, long * 0.4), side, long * bend * 0.5), add(add(at, way, long * 0.72), side, long * bend * 0.35), add(add(at, way, long), side, long * bend * -0.3)]
    points = [(x, y, z + long * 0.1 * (k / 3) ** 2) for k, (x, y, z) in enumerate(points)]
    limb(p, points, [r, r * 0.72, r * 0.48, max(0.5, r * 0.14)], rng, 7 if depth == 2 else 5 if depth else 3, 3 if depth == 2 else 2 if depth else 1, (8, 30), 0.12 if depth else 0.0, None, tint, lumps=0.05)
    if depth:
        for k, turn in ((1, 1), (2, -1), (2, 1))[:3 if depth == 2 else 2]:
            out = unit(add(add(way, side, turn * rng.uniform(0.5, 1.0)), (0, 0, 1), rng.uniform(0.0, 0.5)))
            _twigs(p, rng, points[k], out, long * rng.uniform(0.45, 0.66), r * 0.52, tint, depth - 1)


def bare_tree(seed, height=560, burnt=False, spread=1.0):
    """A dead tree with one clear gesture that can be read from above: it reaches up with two arms, leans over, or is a broken snag.
    Few branches, each with an elbow, and fingers only at their ends. Burnt ones are black, split and have lost what was thin. About 7,000 triangles."""
    p, rng = Part(f"{'Burnt' if burnt else 'Bare'}Tree{seed}"), random.Random(seed * 113 + 300 + 7 * burnt)
    tint = (0.3, 0.28, 0.3) if burnt else (0.92, 0.9, 0.94)
    thick, kind = height * 0.058, (seed + burnt) % 3
    lean = (0.0, 0.26, -0.08)[kind] * rng.choice((-1, 1)) * height
    shade = lambda q: 0.45 + 0.55 * smooth(q[2] / 90)
    high = height * (0.5, 0.56, 0.66)[kind]
    trunk = [(0, 0, -22), (5, -lean * 0.05, high * 0.2), (-8, lean * 0.16, high * 0.48), (6, lean * 0.5, high * 0.76), (0, lean, high)]
    feet = _feet(p, rng, 7, thick, height * 0.22, tint, shade)
    wound = rng.uniform(2.4, 3.9)
    split = (lambda q, t, a: 0.24 - abs(math.remainder(a - wound, math.tau)) * 0.55 - abs(t - 0.52) * 0.6) if not burnt else None
    rings, _ = limb(p, trunk, [thick * 1.04, thick * 0.84, thick * 0.74, thick * 0.66, thick * 0.56], rng, 24, 7, (12, 46), 0.15, shade, tint, lobes=[(a, 0.5, height * 0.07, 0.34) for a in feet],
                     knots=[(rng.uniform(0.3, 0.5), wound + 0.9, thick * 0.34), (rng.uniform(0.55, 0.8), rng.uniform(0, math.tau), thick * 0.24)], twist=0.006 * rng.choice((-1, 1)), bare=split)
    line = growth.path(trunk, 7)
    if kind == 2:
        broken(p, rings[-1], (0.1, lean / height, 1), thick * 0.56, rng, 2.4, 0.9)
    start = rng.uniform(-0.35, 0.35)
    arms = {0: ((0.97, 1, 0.5, 0.82), (0.97, -1, 0.46, 0.9), (0.86, 0.15, 0.34, 1.1), (0.66, -0.8, 0.36, 0.42), (0.58, 0.9, 0.3, 0.5)),
            1: ((1.0, 0.5, 0.5, 0.6), (1.0, -0.7, 0.4, 0.95), (0.8, 1, 0.42, 0.34), (0.62, -1, 0.3, 0.5), (0.86, 2.4, 0.3, 0.6)),
            2: ((0.72, 1, 0.46, 0.55), (0.56, -1, 0.42, 0.44), (0.88, -0.5, 0.26, 0.8), (0.84, 0.7, 0.24, 0.9))}[kind]
    for k, (t, out, long, rise) in enumerate(arms):
        q = line[min(len(line) - 1, round(t * (len(line) - 1)))]
        # out is to the right of the picture, so that the arms spread across it and not towards the eye
        a = math.pi / 2 * (out if abs(out) <= 1 else 2) + start + rng.uniform(-0.3, 0.3)
        r, far = thick * (0.5 - 0.05 * k), height * long * rng.uniform(0.86, 1.14)
        flat = lambda s, z, turn=0.0: (q[0] + math.cos(a + turn) * far * s, q[1] + math.sin(a + turn) * far * s * spread, q[2] + far * z)
        elbow = rng.choice((-0.5, 0.5))
        points = [q, flat(0.3, rise * 0.1), flat(0.58, rise * 0.34, elbow * 0.5), flat(0.72, rise * 0.72, elbow), flat(0.95, rise, elbow * 0.6)]
        lost = burnt and k % 2 or k == 3 and kind == 0
        if lost:
            points = points[:3]
        ring, _ = limb(p, points, [r * 1.15, r * 0.84, r * 0.66] + ([] if lost else [r * 0.46, r * 0.18]), rng, 10, 4, (9, 34), 0.14, None, tint)
        if lost:
            broken(p, ring[-1], shapes._sub(points[-1], points[-2]), r * 0.66, rng, 2.2)
            continue
        ahead = unit(shapes._sub(points[-1], points[-2]))
        for j, u in ((2, 1), (3, -1), (4, 0.4), (4, -0.5)):
            side = unit((math.cos(a + math.pi / 2), math.sin(a + math.pi / 2), 0.0))
            way = unit(add(add(ahead, side, u * 0.8), (0, 0, 1), 0.35))
            if not (burnt and j == 2):
                _twigs(p, rng, points[j], way, far * rng.uniform(0.3, 0.46), r * (0.36 if j < 4 else 0.2), tint, 2 if j < 4 and not burnt else 1)
    for _ in range(2):
        q, a = line[rng.randrange(8, 18)], rng.uniform(0, math.tau)
        way, r = unit((math.cos(a), math.sin(a), 0.35)), thick * rng.uniform(0.2, 0.3)
        ring, _ = limb(p, [q, add(q, way, thick * 1.2), add(q, way, thick * rng.uniform(1.6, 2.4))], [r * 1.3, r, r * 0.84], rng, 8, 2, (8, 30), 0.14, None, tint)
        broken(p, ring[-1], way, r, rng, 2.0)
    return p


def bog_oak(seed, length=520):
    """A black trunk that the peat gave back, half sunk, along Y, with the plate of its roots standing up at one end."""
    p, rng, tint = Part(f"BogOak{seed}"), random.Random(seed * 127 + 2720), (0.24, 0.21, 0.21)
    shade = lambda q: 0.3 + 0.7 * smooth(q[2] / 46)
    points = [(0, -length / 2, 24), (14, -length * 0.2, 32), (-12, length * 0.16, 24), (4, length / 2, 8)]
    rings, _ = limb(p, points, [46, 39, 31, 21], rng, 26, 13, (13, 60), 0.13, shade, tint, knots=[(0.3, 1.8, 13), (0.62, 2.4, 10)])
    broken(p, rings[-1], shapes._sub(points[-1], points[-2]), 21, rng, 2.0)
    for i in range(9):
        a = math.tau * (i + rng.uniform(-0.25, 0.25)) / 9
        far = rng.uniform(80, 135)
        tip = (math.cos(a) * far, -length / 2 - rng.uniform(24, 70), 26 + math.sin(a) * far * 0.95)
        if tip[2] < -20:
            continue
        mid = (tip[0] * 0.5 + rng.uniform(-12, 12), -length / 2 - 14, 26 + (tip[2] - 26) * 0.56)
        limb(p, [(0, -length / 2 + 16, 25), mid, tip], [20, 11, 2], rng, 9, 4, (9, 30), 0.16, None, tint)
        _twigs(p, rng, mid, unit(shapes._sub(tip, (0, -length / 2, 26))), far * 0.5, 6, tint, 0)
    for k, side in ((0.5, 1), (0.66, -1), (0.8, 1)):
        q = growth.path(points, 8)[round(k * 24)]
        _twigs(p, rng, add(q, (0, 0, 10)), unit((side * 0.6, 0.5, 0.8)), rng.uniform(90, 150), 10, tint, 2)
    return p


@functools.lru_cache(maxsize=None)
def fallen_branch(seed):
    """A whole limb that the wind took, flat on the ground along Y, its dry leaves still around it."""
    p, rng, f = Part(f"FallenBranch{seed}"), random.Random(seed * 131 + 470), Foliage(HERB)
    tint, points = (0.88, 0.84, 0.86), [(0, -112, 7), (rng.uniform(-10, 10), -40, 11), (rng.uniform(-16, 16), 30, 8), (rng.uniform(-20, 20), 104, 5)]
    rings, _ = limb(p, points, [9, 7, 4.6, 1], rng, 9, 5, (8, 34), 0.15, lambda q: 0.5 + 0.5 * smooth(q[2] / 12), tint)
    broken(p, rings[0][::-1], (0, -1, 0), 8, rng, 1.8)
    line = growth.path(points, 4)
    for k, side in ((3, 1), (5, -1), (7, 1), (9, -1)):
        _twigs(p, rng, line[k], unit((side * 0.85, 0.75, -0.02)), rng.uniform(46, 84), 3.4, tint, 1)
    p.verts = [(x, y, min(z, 15 + 0.2 * z)) for x, y, z in p.verts]
    for _ in range(26):
        k, a = rng.randrange(4, 12), rng.uniform(0, math.tau)
        q = line[k]
        f.leaf((q[0] + rng.gauss(0, 32), q[1] + rng.gauss(0, 26), rng.uniform(1, 4)), unit((math.cos(a), math.sin(a), 0.1)), unit((rng.uniform(-0.3, 0.3), 0, 1)), rng.uniform(10, 15), 7, LEAVES[rng.choice(("dry", "rust", "dusk"))], rng.uniform(0.45, 0.9), False)
    f.hand_over(p)
    return p


# Trees with leaves that hang or are combed

@functools.lru_cache(maxsize=None)
def willow(seed, height=620):
    """A short trunk as thick as a hut, limbs that arch out of it, and curtains of twigs with air between them, that end in different heights. About 15,000 triangles."""
    p, rng, f = Part(f"Willow{seed}"), random.Random(seed * 137 + 11), Foliage(LEAF)
    wood, thick, fork = (0.84, 0.82, 0.8), height * 0.07, height * 0.34
    lean = rng.choice((-1, 1)) * height * 0.05
    shade = lambda q: (0.45 + 0.55 * smooth(q[2] / 90)) * (1 - 0.5 * smooth((q[2] - fork) / (height * 0.3)))
    feet = _feet(p, rng, 7, thick, height * 0.2, wood, shade, 9)
    limb(p, [(0, 0, -18), (5, lean * 0.3, fork * 0.4), (-4, lean * 0.8, fork * 0.78), (0, lean, fork * 1.08)], [thick * 1.04, thick * 0.9, thick * 0.84, thick * 0.9], rng, 30, 9, (13, 46), 0.15, shade, wood, lobes=[(a, 0.5, height * 0.06, 0.34) for a in feet],
         knots=[(0.5, 3.0, thick * 0.34), (0.75, 1.4, thick * 0.24)])
    for i in range(8):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / 8
        out, top = height * rng.uniform(0.28, 0.44), height * rng.uniform(0.74, 1.0)
        points = [(0, lean, fork), (math.cos(a) * out * 0.3, lean + math.sin(a) * out * 0.3, fork + (top - fork) * 0.66), (math.cos(a) * out * 0.72, lean + math.sin(a) * out * 0.72, top), (math.cos(a) * out * 1.12, lean + math.sin(a) * out * 1.12, top - height * 0.12)]
        limb(p, points, [thick * 0.48, thick * 0.34, thick * 0.19, 2], rng, 9, 4, (9, 36), 0.13, shade, wood)
        line = growth.path(points, 8)
        for j in range(34):
            # The strands of one limb belong together: a curtain of its own, longest in its middle
            q = line[min(len(line) - 1, 9 + j * 15 // 33)]
            b = a + rng.gauss(0, 0.9)
            at = add(q, (math.cos(b) * rng.uniform(8, 44), math.sin(b) * rng.uniform(8, 44), rng.uniform(-4, 14)))
            long = min((height * rng.uniform(0.2, 0.62)) * (0.7 + 0.5 * math.sin(math.pi * j / 33)), at[2] - rng.uniform(22, 90))
            light, count = rng.uniform(0.55, 1.0) * (0.8 if math.cos(b) > 0.3 else 1.0), max(4, round(long / 17))
            swing = rng.uniform(0.02, 0.14)
            for k in range(count):
                t = k / count
                spot = (at[0] + math.cos(b) * long * swing * math.sin(t * 2.4), at[1] + math.sin(b) * long * swing * math.sin(t * 2.4), at[2] + 9 * (1 - t) - long * t)
                side = b + math.pi / 2 + math.pi * (k % 2) + rng.uniform(-0.6, 0.6)
                f.leaf(spot, unit((math.cos(side) * 0.42, math.sin(side) * 0.42, -1)), unit((math.cos(b), math.sin(b), 0.45)), rng.uniform(22, 32), rng.uniform(5.5, 8), LEAVES["willow" if rng.random() < 0.9 else "straw"], light * (1.0 - 0.4 * t) * rng.uniform(0.85, 1.1), False, 0.1, low=light * (0.7 - 0.3 * t))
        # And over the limb a roof of leaves
        for j in range(84):
            q, b = line[9 + j % 16], rng.uniform(0, math.tau)
            at = add(q, (math.cos(b) * rng.uniform(0, 64), math.sin(b) * rng.uniform(0, 64), rng.uniform(0, 26)))
            f.leaf(at, unit((math.cos(a) * 0.9 + math.cos(b) * 0.7, math.sin(a) * 0.9 + math.sin(b) * 0.7, -0.35)), (0, 0, 1), rng.uniform(24, 34), 9, LEAVES["willow"], rng.uniform(0.7, 1.05), False, 0.3)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def wind_thorn(seed, height=330):
    """A thorn tree that the wind has combed towards +Y: a trunk that lies more than it stands, and one flat crown in three steps."""
    p, rng, f = Part(f"WindThorn{seed}"), random.Random(seed * 139 + 6190), Foliage(LEAF)
    thick, wood = height * 0.07, (0.76, 0.72, 0.74)
    shade = lambda q: 0.5 + 0.5 * smooth(q[2] / 70)
    points = [(0, 0, -14), (7, 4, height * 0.16), (-5, 40, height * 0.34), (4, 104, height * 0.5), (-4, 176, height * 0.6)]
    _feet(p, rng, 6, thick, height * 0.26, wood, shade, 7, False)
    limb(p, points, [thick * 1.1, thick * 0.84, thick * 0.7, thick * 0.5, thick * 0.26], rng, 16, 5, (10, 36), 0.16, shade, wood, knots=[(0.35, 2.6, thick * 0.32)], twist=0.012)
    line = growth.path(points, 6)
    for i, (k, a, far, lift) in enumerate(((11, 70, 0.5, 0.2), (14, 112, 0.46, 0.13), (17, 52, 0.48, 0.12), (19, 124, 0.5, 0.16), (22, 82, 0.5, 0.12), (24, 100, 0.34, 0.06))):
        q, a = line[k], math.radians(a + rng.uniform(-9, 9))
        end = (q[0] + math.cos(a) * height * far * 0.9, q[1] + math.sin(a) * height * far, q[2] + height * lift)
        limb(p, [q, (mix(q[0], end[0], 0.5) + rng.uniform(-9, 9), mix(q[1], end[1], 0.45), mix(q[2], end[2], 0.72)), end], [thick * 0.42, thick * 0.28, 1.6], rng, 7, 3, (8, 28), 0.13, None, wood)
        for j in range(3):
            at = (mix(q[0], end[0], 1 - 0.26 * j) + rng.uniform(-10, 10), mix(q[1], end[1], 1 - 0.26 * j), mix(q[2], end[2], 1 - 0.2 * j) + 8)
            pad(f, at, height * rng.uniform(0.14, 0.19), rng, 0.95 - 0.12 * j, 0.34, 62, 14.0, ("dusk", "heather", "dry", "dusk"), lean=(0, 0.25))
    for k in range(7, 24, 4):
        horn_way = unit((rng.uniform(-1, 1), -0.6, rng.uniform(0.2, 1)))
        _twigs(p, rng, line[k], horn_way, rng.uniform(18, 40), 2.6, wood, 0)
    f.hand_over(p)
    return p


# Those of grove_kit.py, under the names of the land

def named(part, name):
    """The same model with another name. It shares everything with the first."""
    p = Part(name)
    p.__dict__.update({**part.__dict__, "name": name})
    return p


@functools.lru_cache(maxsize=None)
def red_tree(seed, height=560):
    return named(grove_kit.tree(20 + seed, height, height * 0.067, 0.45, 0.85), f"RedTree{seed}")


@functools.lru_cache(maxsize=None)
def old_tree(seed, height=720, thick=54, detail=1.0):
    return named(grove_kit.tree(seed, height, thick, 1.0 if detail > 0.7 else 0.45, spread=1.12 if detail > 0.7 else 1.0), f"RedTreeOld{seed}")


def bush(seed, height=95):
    return named(grove_kit.bush(10 + seed, height * 0.72), f"Bush{seed}")


def thorn(seed, height=620, lean=0.7):
    return named(grove_kit.giant_thorn(seed, height, lean), f"Thorn{seed}")


def hedge(seed, width=240, height=100):
    return named(grove_kit.brambles(seed, width, height), f"Brambles{seed}")


def fallen_log(seed, length=300):
    return named(grove_kit.log(10 + seed, length, 29), f"Log{seed}")


def stump(seed):
    return named(grove_kit.stump(10 + seed, 33), f"Stump{seed}")


def roots(seed, length=320):
    """Low enough to run across."""
    return named(grove_kit.roots(10 + seed, length, 140, 5, 11), f"Roots{seed}")


# The water's edge, and the wet places

@functools.lru_cache(maxsize=None)
def reeds(seed, width=150, height=150):
    """A stand of reeds along Y: blades that lean with each other, broken ones, and brown heads over them. About 900 triangles."""
    p, rng, f = Part(f"Reeds{seed}"), random.Random(seed * 149 + 1000), Foliage(HERB)
    for i in range(round(width * 0.62)):
        x, y = rng.gauss(0, 19), rng.uniform(-0.5, 0.5) * width
        edge = 1 - 0.45 * abs(2 * y / width) ** 2
        a, out = rng.gauss(0.5 * y / width, 0.7) + (math.pi if rng.random() < 0.4 else 0), rng.uniform(0.04, 0.24)
        way = unit((math.cos(a) * out, math.sin(a) * out + 0.05, 1))
        f.blade((x, y, -12), way, unit((rng.uniform(-0.4, 0.4), 1, 0)), height * edge * rng.uniform(0.5, 1.1), rng.uniform(4.5, 7.5), LEAVES[rng.choice(("reed", "reed", "straw", "dead", "gold"))], rng.uniform(0.6, 1.0) * (0.72 if x > 8 else 1.0), rng.uniform(0.08, 0.5), 3)
    for i in range(round(width / 17)):
        x, y, high = rng.gauss(0, 15), rng.uniform(-0.42, 0.42) * width, height * rng.uniform(0.8, 1.16)
        top = (x + rng.uniform(-7, 7), y + rng.uniform(-4, 11), high)
        f.stem([(x, y, -12), (x + 2, y + 1, high * 0.5), top], 1.1, LEAVES["straw"], 0.8)
        for b in (0.0, 2.1, 4.2):
            f.leaf(add(top, (0, 0, -20)), (0, 0, 1), (math.cos(b), math.sin(b), 0), 25, 6.5, LEAVES["twig"], 0.85, False, 0.0, 0.7)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def cotton_grass(seed):
    """White tufts that nod over the wet places, out of a tussock of thin grass."""
    p, rng, f = Part(f"CottonGrass{seed}"), random.Random(seed * 151 + 2830), Foliage(HERB)
    for i in range(44):
        a, r = i * growth.GOLDEN, 21 * math.sqrt((i + 0.3) / 44)
        f.blade((math.cos(a) * r, math.sin(a) * r, -1), unit((math.cos(a) * 0.4, math.sin(a) * 0.4, 1)), unit((-math.sin(a), math.cos(a), 0)), rng.uniform(18, 34), 2.6, LEAVES[rng.choice(("reed", "dead", "heather", "gold"))], rng.uniform(0.5, 0.85), rng.uniform(0.3, 0.9), 2)
    for _ in range(8):
        a, r, h = rng.uniform(0, math.tau), 26 * math.sqrt(rng.random()), rng.uniform(32, 54)
        x, y = math.cos(a) * r, math.sin(a) * r
        tip = (x + rng.uniform(-6, 3), y + rng.uniform(4, 13), h)
        f.stem([(x, y, 0), (x, y + 1, h * 0.6), tip], 0.7, LEAVES["moss"], 0.7)
        for j in range(5):
            b = math.tau * j / 5 + rng.uniform(-0.3, 0.3)
            f.leaf(add(tip, (0, 0, 2)), unit((math.cos(b) * 0.7, math.sin(b) * 0.7 + 0.35, -0.5)), unit((math.cos(b), math.sin(b), 0.6)), rng.uniform(8, 11), 6.5, LEAVES["cotton"], rng.uniform(0.66, 0.9), False, 0.1, 0.5)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def shrub(seed, height=60):
    """Arching twigs of dark red leaves close to the ground."""
    from grove_kit import _frond
    p, rng, f = Part(f"Shrub{seed}"), random.Random(seed * 157 + 230), Foliage(HERB)
    for i in range(13):
        a = i * growth.GOLDEN + rng.uniform(-0.3, 0.3)
        _frond(f, rng, (math.cos(a) * 9, math.sin(a) * 12, 0), a, height * rng.uniform(0.5, 1.0), height * rng.uniform(0.5, 1.0), 7, height * 0.24, ("wine", "dusk", "dusk", "dry"), rng.uniform(0.55, 0.9), fold=0.85)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def leaf_drift(seed):
    """What has fallen from a red tree: leaves that lie in each other's lee, thick in the middle and loose around it. About 340 wide."""
    p, rng, f = Part(f"LeafDrift{seed}"), random.Random(seed * 163 + 410), Foliage(HERB)
    lump = growth.noise(rng, 70)
    for i in range(230):
        a, r = i * growth.GOLDEN + rng.uniform(-0.4, 0.4), 165 * ((i + 0.5) / 230) ** 0.72
        x, y, b = math.cos(a) * r, math.sin(a) * r * 1.12, rng.uniform(0, math.tau)
        if lump((x, y, 0)) < -0.42 + 0.3 * r / 165:
            continue
        f.leaf((x, y, 0.8 + 3.6 * (1 - r / 165) * rng.random()), unit((math.cos(b), math.sin(b), rng.uniform(-0.05, 0.25))), unit((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1)), rng.uniform(12, 18), rng.uniform(6.5, 9),
               LEAVES[rng.choice(("rust", "wine", "dry", "dusk", "dry"))], rng.uniform(0.4, 0.95), i % 4 == 0, rng.uniform(-0.2, 0.3), 0.5)
    f.hand_over(p)
    return p
