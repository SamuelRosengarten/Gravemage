"""The second generation of what grows and lies in the land: trees, thorn vines, rock, logs, plants and old walls. Plain Python, no bpy.

Every model has three sizes of form: a silhouette, its parts, and wear. What was a pattern on a smooth shape in the older kits is a form
here: bark is plates with furrows between them, rock has beds and joints, and a leaf is a leaf and no hole in a picture. The functions are
called like those of kit_clearing.py and kit_forest.py, stand on Z = 0 and look down the screen (-X), so that any stage can take them over.

Surfaces, painted by Tools/Textures/grove.py and declared in MATERIALS:
    grove_bark, grove_rock, grove_horn, grove_moss    opaque, and no wind: fit for Nanite
    grove_leaf, grove_herb                            two-sided foliage, moved by the wind
Brightness in the corners is painted shade: dark in furrows, joints and below crowns. Names begin like those of the older kits, because
Scenery.json, the crows and the distance steps know things by the beginning of their name.
"""

import functools
import math
import random

import growth
import kit
import rpg_mesh as shapes
from growth import clamp, mix, smooth
from kit import Part

kit.TILE.update({"grove_bark": 300, "grove_rock": 280, "grove_moss": 300})
BARK, ROCK, HORN, MOSS, LEAF, HERB, TIMBER = "grove_bark", "grove_rock", "grove_horn", "grove_moss", "grove_leaf", "grove_herb", "old_timber"
# For MATERIALS of a stage that uses this kit
MATERIALS = {"painted": {BARK: (1.0, 1.0, 0.0), ROCK: (1.0, 1.0, 0.0), HORN: (1.0, 1.0, 0.0), MOSS: (1.0, 1.0, 0.0)}, "foliage": {LEAF: 0.0, HERB: 0.0}}
STEPS = ["RedTreeGrove", "ThornGrove", "BoulderGrove", "BankStoneGrove", "LogGrove", "RootsGrove", "StumpGrove", "RuinWallGrove", "BushGrove"]

# Cells of grove_leaf and grove_herb
LEAVES = {"rust": 0, "wine": 1, "amber": 2, "dry": 3, "dusk": 4, "green": 5, "teal": 6, "straw": 7,
          "gold": 8, "reed": 9, "dead": 10, "red": 11, "twig": 12, "moss": 13, "stalk": 14, "pale": 15,
          "needle": 16, "juniper": 17, "dry needle": 18, "willow": 19, "heather": 20, "cotton": 21, "black": 22}
CELL = 1 / 8  # Of the picture


def cell_of(cell):
    """The lower left corner of a cell."""
    return cell % 8 * CELL, 1 - (cell // 8 + 1) * CELL


def chance(*key):
    """Always the same number from 0 to 1 for the same numbers."""
    a = 2166136261
    for k in key:
        a = (a ^ (int(k) & 0xFFFFFFFF)) * 16777619 & 0xFFFFFFFF
        a ^= a >> 13
    a = a * 0x5BD1E995 & 0xFFFFFFFF
    return ((a ^ a >> 15) & 0xFFFFFF) / 0xFFFFFF


def add(a, b, k=1.0):
    return a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


unit, cross = shapes._normal, shapes._cross


def drop_hidden(verts, faces, keep):
    """Only the faces that keep, and the points they need."""
    index, out, rows = {}, [], []
    for f, k in zip(faces, keep):
        if k:
            rows.append(tuple(index.setdefault(i, len(index)) for i in f))
    for i in index:
        out.append(i)
    return out, rows


# Wood

def limb(p, points, radii, rng, sides=16, steps=3, plate=(13.0, 42.0), deep=0.1, shade=None, tint=(1, 1, 1), lobes=(), knots=(), twist=0.0, bare=None, end=None, lumps=0.07):
    """A trunk, an arm or a root. Its bark is long plates that stand out of their furrows, in columns that wander and part.

    radii are read evenly along the points. plate is the width and length of a plate in cm, deep how far it stands out, as a share of the radius.
    lobes: (angle, strength, height, width) lets the foot run out into roots and the trunk stay fluted above them.
    knots: (t, angle, size) are eyes where an arm broke off. bare(point, t, angle) above 0 is where the bark has come off and pale wood shows.
    Returns its rings, and the directions around each.
    """
    line = growth.path(points, steps)
    bend, count, far = growth.frames(line), len(line), [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + math.dist(a, b))
    length, widest = far[-1] or 1.0, max(radii)
    columns, seed, turn = max(4, round(math.tau * growth.along(radii, 0.3) / plate[0])), rng.randrange(1 << 20), rng.uniform(0, math.tau)
    wander, ripple, body = growth.noise(rng, max(26, widest * 1.5)), growth.noise(rng, 9), growth.noise(rng, widest * 2.2)
    verts, colours, naked, rings, ways = [], [], [], [], []
    for i, (point, (_, side, up)) in enumerate(zip(line, bend)):
        t, base = far[i] / length, growth.along(radii, far[i] / length)
        ring, around = [], []
        for s in range(sides):
            a = math.tau * s / sides
            way = tuple(side[k] * math.cos(a) + up[k] * math.sin(a) for k in range(3))
            spot = add(point, way, base)
            u = a / math.tau * columns + 0.75 * wander(spot) + 0.16 * ripple(spot) + twist * far[i] + turn
            column, fu = math.floor(u) % columns, u % 1.0
            v = far[i] / plate[1] + 7 * chance(seed, column) + 0.22 * ripple(add(spot, (37, 11, 5)))
            row, fv = math.floor(v), v % 1.0
            # How far inside its plate this is, 1 when it is well on top of it
            rim = min(min(fu, 1 - fu) * plate[0], min(fv, 1 - fv) * plate[1] * 0.75)
            on = smooth(rim / (plate[0] * 0.27))
            own = chance(seed, column, row, 3)
            lift, dark = deep * (on * (0.62 + 0.6 * own) - 0.62 + 0.14 * (fv - 0.5)), 0.3 + 0.7 * on * (0.84 + 0.2 * own)
            r = base * (1 + lift + lumps * body(spot))
            bald = bare(spot, t, a) if bare else 0.0
            if bald > 0:
                r, dark = base * (1 - deep * 0.9 + lumps * body(spot)), 0.72 + 0.24 * smooth(bald * 5)
            for angle, strength, high, wide in lobes:
                near = math.exp(-(math.remainder(math.atan2(way[1], way[0]) - angle, math.tau) / wide) ** 2)
                down = math.exp(-max(0.0, spot[2]) / high)
                r += base * strength * near * (down ** 2 + 0.16 * math.exp(-max(0.0, spot[2]) / (high * 4)))
                dark *= 1 - 0.3 * down * (1 - near) / max(1, len(lobes)) * 2
            for where, angle, wide in knots:
                off = math.hypot((t - where) * length, math.remainder(a - angle, math.tau) * base) / wide
                if off < 2.4:
                    # A swollen lip around a hole
                    r += wide * (0.62 * math.exp(-((off - 1) / 0.42) ** 2) - 0.85 * math.exp(-(off / 0.55) ** 2))
                    dark *= mix(0.16, 1.0, smooth((off - 0.35) / 0.5))
            q = add(point, way, max(r, 0.25))
            ring.append(len(verts))
            around.append(way)
            verts.append(q)
            naked.append(bald > 0)
            colours.append(clamp(dark * (shade(q) if shade else 1.0), 0.02, 1.2))
        rings.append(ring)
        ways.append(around)
    size = kit.TILE[BARK]
    repeat, begin = max(1, round(math.tau * widest / size * 2)) / 2, rng.random()
    faces, uvs, wood, wood_uvs = [], [], [], []
    for i in range(count - 1):
        for s in range(sides):
            n = (s + 1) % sides
            f = rings[i][s], rings[i][n], rings[i + 1][n], rings[i + 1][s]
            u0, u1, a, b = begin + repeat * s / sides, begin + repeat * (s + 1) / sides, far[i] / size, far[i + 1] / size
            if sum(naked[k] for k in f) > 2:
                wood.append(f)
                wood_uvs.append([(0.03 + 0.68 * w, z) for w, z in ((s / sides, a), ((s + 1) / sides, a), ((s + 1) / sides, b), (s / sides, b))])
            else:
                faces.append(f)
                uvs.append([(u0, a), (u1, a), (u1, b), (u0, b)])
    if end == "cap" and radii[-1] > 1.2:
        faces.append(tuple(rings[-1]))
        uvs.append([(verts[k][0] / size, verts[k][1] / size) for k in rings[-1]])
    growth.put(p, verts, faces, BARK, uvs, colours, None, tint)
    if wood:
        growth.put(p, verts, wood, TIMBER, wood_uvs, colours, None, (0.95, 0.84, 0.76))
    return [[verts[k] for k in ring] for ring in rings], ways


def broken(p, ring, way, radius, rng, long=1.0, hollow=0.6):
    """Where wood broke: long splinters of pale fibre on one side, and a rotten hollow inside."""
    n, way = len(ring), unit(way)
    middle = tuple(sum(q[k] for q in ring) / n for k in range(3))
    lean = rng.uniform(0, math.tau)
    tall = []
    for i in range(n):
        side = 0.5 + 0.5 * math.cos(math.tau * i / n - lean)
        tall.append(radius * long * (0.08 + 0.75 * side * side * rng.choice((0.4, 0.8, 1.0, 1.35)) + rng.uniform(0, 0.22)))
    inward = lambda t, h: [add(tuple(mix(a, b, t) for a, b in zip(q, middle)), way, h(i)) for i, q in enumerate(ring)]
    rows = [(list(ring), 0.8), (inward(0.05, lambda i: tall[i]), 1.05), (inward(0.2, lambda i: tall[i] * 0.66), 0.95), (inward(0.36, lambda i: -radius * hollow * 0.5), 0.42), (inward(0.62, lambda i: -radius * hollow * rng.uniform(0.9, 1.3)), 0.14), (inward(0.98, lambda i: -radius * hollow * 1.2), 0.05)]
    verts, colours = [q for row, _ in rows for q in row], [c for row, c in rows for _ in row]
    for k in range(len(rows) - 1):
        faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
        uvs = [[(0.03 + 0.68 * i / n, 0.1), (0.03 + 0.68 * (i + 1) / n, 0.1), (0.03 + 0.68 * (i + 1) / n, 0.1 + radius * 0.007), (0.03 + 0.68 * i / n, 0.1 + radius * 0.007)] for i in range(n)]
        growth.put(p, verts, faces, BARK if k == 0 else TIMBER, uvs, colours, 46, (1, 1, 1) if k == 0 else (1.0, 0.9, 0.8))


def crawl(rng, x, y, angle, reach, parts, wander, high, dive=-8.0, lift=0.0):
    """Points of a root over the ground: it rises over what lies below it, dips, and goes under."""
    out, phase, a = [], rng.uniform(0, math.tau), angle
    for k in range(parts + 1):
        t = k / parts
        z = high * (1 - t) ** 0.6 * (0.62 + 0.42 * math.sin(k * 1.9 + phase)) + lift * (1 - t) ** 3
        out.append((x, y, z if k < parts else dive))
        a += rng.uniform(-wander, wander) - 0.3 * (a - angle) * (k > 1)
        x, y = x + math.cos(a) * reach / parts, y + math.sin(a) * reach / parts
    return out


# Leaves

class Foliage:
    """Collects leaves, and hands them over as one surface. A leaf is four triangles folded along its rib, or two for what lies deeper."""

    def __init__(self, material):
        self.material, self.verts, self.faces, self.uvs, self.colours = material, [], [], [], []

    def leaf(self, at, way, face, long, wide, cell, light, fine=True, droop=0.18, fold=0.24, tint=(1, 1, 1), low=None):
        """way is where its tip points, face where its upper side looks. light and low are its brightness at the tip and at the stalk."""
        side = unit(cross(face, way))
        up = cross(way, side)
        low = light * 0.62 if low is None else low
        rows = ((0.0, 0.0), (0.34, 1.0), (0.74, 0.66), (1.0, 0.0)) if fine else ((0.0, 0.0), (0.42, 1.0), (1.0, 0.0))
        start, n = len(self.verts), len(rows)
        u0, v0 = cell_of(cell)
        place = lambda t, s: tuple(at[k] + way[k] * long * t + side[k] * wide * 0.5 * s + up[k] * (abs(s) * fold * wide * 0.5 - droop * long * t * t) for k in range(3))
        uv = lambda t, s: (u0 + CELL * (0.5 + 0.47 * s), v0 + CELL * (0.02 + 0.96 * t))
        bright = lambda t: tuple(c * mix(low, light, t) for c in tint)
        spots = [(t, 0.0) for t, _ in (rows[0], rows[-1])] + [(t, s * w) for t, w in rows[1:-1] for s in (-1, 1)]
        self.verts += [place(*q) for q in spots]
        self.colours += [bright(t) for t, _ in spots]
        flat = [uv(*q) for q in spots]
        for f in (((0, 2, 4, 1), (0, 1, 5, 3)) if fine else ((0, 2, 1), (0, 1, 3))):
            self.faces.append(tuple(start + i for i in f[::-1]))
            self.uvs.append([flat[i] for i in f[::-1]])

    def blade(self, at, way, side, long, wide, cell, light, bow=0.5, parts=3, tint=(1, 1, 1), low=None):
        """Grass: narrow, and bowed over by its own weight."""
        low = light * 0.35 if low is None else low
        (u0, v0), start = cell_of(cell), len(self.verts)
        for k in range(parts + 1):
            t = k / parts
            q = tuple(at[i] + way[i] * long * t * (1 - 0.35 * bow * t) for i in range(3))
            q = (q[0], q[1], q[2] - bow * long * 0.55 * t * t)
            out = (way[0], way[1], 0.0)
            q = add(q, out, bow * long * 0.5 * t * t)
            w = wide * 0.5 * (1 - t ** 1.7) ** 0.8
            for s in ((-1, 1) if k < parts else (0,)):
                self.verts.append(add(q, side, s * w))
                self.colours.append(tuple(c * mix(low, light, t) for c in tint))
        flat = [(u0 + CELL * (0.5 + 0.44 * s), v0 + CELL * (0.02 + 0.96 * k / parts)) for k in range(parts + 1) for s in ((-1, 1) if k < parts else (0,))]
        for k in range(parts):
            f = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) if k < parts - 1 else (2 * k, 2 * k + 1, 2 * k + 2)
            self.faces.append(tuple(start + i for i in f))
            self.uvs.append([flat[i] for i in f])

    def stem(self, points, thick, cell, light):
        """Three sides are enough for what is thinner than a finger."""
        (u0, v0), start, n = cell_of(cell), len(self.verts), len(points)
        for k, (q, (_, side, up)) in enumerate(zip(points, growth.frames(points))):
            r = thick * (1 - 0.75 * k / (n - 1))
            for s in range(3):
                a = math.tau * s / 3
                self.verts.append(tuple(q[i] + (side[i] * math.cos(a) + up[i] * math.sin(a)) * r for i in range(3)))
                self.colours.append((light * (0.5 + 0.5 * k / (n - 1)),) * 3)
        for k in range(n - 1):
            for s in range(3):
                self.faces.append((start + 3 * k + s, start + 3 * k + (s + 1) % 3, start + 3 * k + 3 + (s + 1) % 3, start + 3 * k + 3 + s))
                v, w = v0 + CELL * (0.02 + 0.96 * k / (n - 1)), v0 + CELL * (0.02 + 0.96 * (k + 1) / (n - 1))
                self.uvs.append([(u0 + CELL * (0.2 + 0.2 * s), v), (u0 + CELL * (0.4 + 0.2 * s), v), (u0 + CELL * (0.4 + 0.2 * s), w), (u0 + CELL * (0.2 + 0.2 * s), w)])

    def hand_over(self, p):
        if self.faces:
            growth.put(p, self.verts, self.faces, self.material, self.uvs, self.colours)


def pad(f, at, radius, rng, light=1.0, squash=0.55, count=150, size=19.0, hues=("rust", "wine", "rust", "dry"), tint=(1, 1, 1), lean=(0.0, 0.0)):
    """One cushion of a crown: leaves that lie over each other like shingles, on a lumpy body. Their tips point outwards and hang.
    The top is bright and warm, the underside is almost black, and the rim is loose, so that no outline is round."""
    lump, patch = growth.noise(rng, radius * 0.75), growth.noise(rng, radius * 0.6)
    # Its heart is a dark hull, so that nobody looks through it
    hull, sides = shapes.ball(1, 1, 1, 12, 8)
    start, (u0, v0) = len(f.verts), cell_of(LEAVES[hues[0]])
    for v in hull:
        k = radius * 0.55 * (1 + 0.5 * lump(tuple(c * radius for c in v)))
        f.verts.append((at[0] + v[0] * k + lean[0] * v[2] * radius, at[1] + v[1] * k + lean[1] * v[2] * radius, at[2] + (v[2] * 0.85 - 0.12) * k * squash))
        f.colours.append(tuple(c * light * (0.03 + 0.09 * smooth(0.4 + 0.6 * v[2])) for c in tint))
    for face in sides:
        f.faces.append(tuple(start + i for i in face))
        f.uvs.append([(u0 + CELL * (0.04 + 0.92 * a), v0 + CELL * (0.04 + 0.92 * b)) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))[:len(face)]])
    for i in range(count):
        t = (i + 0.5) / count
        up = 1.0 - 1.7 * t ** 1.42
        flat, a = math.sqrt(max(0.0, 1 - up * up)), i * growth.GOLDEN + rng.uniform(-0.35, 0.35)
        # The camera looks from -X and above: what it never sees is thin
        if math.cos(a) * flat > 0.45 and up < 0.45 and i % 3:
            continue
        way = math.cos(a) * flat, math.sin(a) * flat, up
        deep = i % 6 == 5                                            # Every sixth lies inside, large and dark: the shade between the others
        body = radius * (1 + 0.34 * lump(tuple(c * radius for c in way))) * (0.72 if deep else rng.uniform(0.88, 1.1))
        q = at[0] + way[0] * body + lean[0] * up * radius, at[1] + way[1] * body + lean[1] * up * radius, at[2] + way[2] * body * squash + 0.05 * radius
        out = unit((way[0], way[1], way[2] / squash * 0.8))
        # The tip hangs down along the cushion, and turns a little aside
        hang = (0, 0, -1) if abs(out[2]) < 0.9 else (-1, 0, -0.2)
        along = unit(add(hang, out, -dot(hang, out)))
        turn = rng.gauss(0, 0.62)
        side = cross(out, along)
        tip = unit(add(tuple(c * math.cos(turn) + s * math.sin(turn) for c, s in zip(along, side)), out, rng.uniform(0.0, 0.38)))
        face = unit(add(out, (rng.gauss(0, 0.22), rng.gauss(0, 0.22), 0.25)))
        open_ = smooth(0.46 + 0.54 * up - 0.13 * way[0]) * (0.86 + 0.2 * patch(q))
        bright = light * (0.1 + 0.95 * open_) * rng.uniform(0.74, 1.12) * (0.3 if deep else 1.0)
        long = size * rng.uniform(0.78, 1.24) * (1.5 if deep else 1.0)
        hue = hues[int(chance(i, int(radius), count) * len(hues))] if open_ < 0.86 or i % 7 else "amber"
        f.leaf(q, tip, face, long, long * rng.uniform(0.52, 0.66), LEAVES[hue], clamp(bright, 0.02, 1.0), not deep and up > 0.0 and i % 3 == 0 and count > 300, rng.uniform(0.08, 0.3), tint=tint)


@functools.lru_cache(maxsize=None)
def tree(seed, height=620, thick=44, detail=1.0, leaves=1.0, hues=("rust", "wine", "rust", "dry"), tint=(1, 1, 1), spread=1.0):
    """An old tree of the red wood: a fluted trunk that runs out into its roots, arms with elbows, and a crown of separate cushions with the
    dark of the wood between them. detail 1 is for one that stands alone and in front (about 50,000 triangles at 1, 15,000 at 0.45)."""
    p, rng = Part(f"RedTreeGrove{seed}"), random.Random(seed * 101 + 9)
    h, coarse = height, detail < 0.7
    lean, bow = rng.uniform(-0.10, 0.10), rng.choice((-1, 1))
    trunk = [(0, 0, -26), (2, 2 * bow, h * 0.07), (-7, 9 * bow, h * 0.17), (3, 3 * bow + lean * h * 0.3, h * 0.28), (10, -9 * bow + lean * h * 0.7, h * 0.38), (4, lean * h, h * 0.47)]
    feet = [math.tau * (i + rng.uniform(-0.28, 0.28)) / 7 for i in range(7)]
    strong = [rng.uniform(0.75, 1.5) for _ in feet]
    lobes = [(a, 0.55 * k, h * 0.085, 0.34) for a, k in zip(feet, strong)]
    knots = [(rng.uniform(0.35, 0.5), math.pi / 2 * rng.uniform(0.6, 1.4), thick * 0.3), (rng.uniform(0.62, 0.86), rng.uniform(0, math.tau), thick * 0.24), (rng.uniform(0.3, 0.8), rng.uniform(0, math.tau), thick * 0.2)]
    under = lambda q: (0.46 + 0.54 * smooth(q[2] / 90)) * (1 - 0.62 * smooth((q[2] - h * 0.26) / (h * 0.3)))
    sides = lambda r: max(6, round(math.tau * r / (5.3 if not coarse else 6.8)))
    limb(p, trunk, [thick * 1.06, thick * 0.96, thick * 0.86, thick * 0.82, thick * 0.8, thick * 0.72], rng, sides(thick * 1.25), round(h * 0.094 / (6.4 if not coarse else 9)), (12.5, 46), 0.13, under, lobes=lobes, knots=knots, twist=0.0016 * bow)
    for a, k in zip(feet, strong):
        reach, r = thick * (2.1 + 2.0 * k) * rng.uniform(0.85, 1.15), thick * 0.3 * k ** 0.5
        # It begins inside the flute of the trunk and forks on its way
        line = crawl(rng, math.cos(a) * thick * 0.9, math.sin(a) * thick * 0.9, a, reach, 6, 0.3, r * 0.75, -9, thick * 0.5)
        limb(p, line, [r * 1.35, r * 0.95, r * 0.72, r * 0.5, r * 0.3, r * 0.12], rng, max(7, sides(r)), 4 if not coarse else 2, (9, 34), 0.15, under)
        for _ in range(2 if not coarse else 1):
            at, turn = line[rng.choice((2, 3))], rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)
            fork = crawl(rng, at[0], at[1], a + turn, reach * rng.uniform(0.35, 0.6), 4, 0.35, r * 0.4, -7)
            limb(p, [(at[0], at[1], at[2] - r * 0.2)] + fork[1:], [r * 0.5, r * 0.36, r * 0.22, r * 0.08], rng, 6, 3 if not coarse else 2, (8, 30), 0.14, under)
    # The crown: each arm has an elbow, two or three branches, and cushions at their ends
    tips, top, arms, start = [], trunk[-1], 5, rng.uniform(0, math.tau)
    for i in range(arms + 1):
        last = i == arms
        a = start + math.tau * (i + rng.uniform(-0.2, 0.2)) / arms
        at = add(trunk[-1 if i % 2 or last else -2], (math.cos(a), math.sin(a), 0), thick * 0.2)
        far, rise, r = h * rng.uniform(0.29, 0.38) * spread, h * rng.uniform(0.13, 0.25), thick * rng.uniform(0.42, 0.55)
        if last:
            far, rise, r = h * 0.06, h * 0.34, thick * 0.5
        sway = rng.choice((-1, 1)) * rng.uniform(0.25, 0.6)
        points = [at]
        for t, z in ((0.3, 0.18), (0.55, 0.42), (0.78, 0.86), (1.0, 1.0)):
            b = a + sway * math.sin(t * 2.6)
            points.append((at[0] + math.cos(b) * far * t, at[1] + math.sin(b) * far * t, at[2] + rise * z + rng.uniform(-0.02, 0.02) * h))
        limb(p, points, [r * 1.15, r * 0.86, r * 0.7, r * 0.5, r * 0.3], rng, max(7, sides(r)), 5 if not coarse else 3, (9, 34), 0.13, under, (0.86, 0.82, 0.82))
        tips.append((points[-1], 1.0))
        for k in (1, 2, 3):
            q, b = points[k], a + sway + rng.choice((-1, 1)) * rng.uniform(0.6, 1.25)
            long = h * rng.uniform(0.11, 0.19) * spread
            end = (q[0] + math.cos(b) * long, q[1] + math.sin(b) * long, q[2] + h * rng.uniform(0.02, 0.11))
            half = (mix(q[0], end[0], 0.55) + rng.uniform(-9, 9), mix(q[1], end[1], 0.55) + rng.uniform(-9, 9), mix(q[2], end[2], 0.3))
            limb(p, [q, half, end], [r * 0.5, r * 0.32, r * 0.14], rng, 7 if not coarse else 5, 4 if not coarse else 2, (8, 26), 0.11, under, (0.8, 0.76, 0.76))
            tips.append((end, 0.84))
    # A dead arm that lost its leaves, for the outline
    a, at = start + 0.6, trunk[3]
    dead = [at, add(at, (math.cos(a) * h * 0.1, math.sin(a) * h * 0.1, h * 0.03)), add(at, (math.cos(a + 0.3) * h * 0.18, math.sin(a + 0.3) * h * 0.18, h * 0.015)), add(at, (math.cos(a + 0.2) * h * 0.25, math.sin(a + 0.2) * h * 0.25, h * 0.07))]
    limb(p, dead, [thick * 0.26, thick * 0.19, thick * 0.11, thick * 0.03], rng, 7, 4 if not coarse else 2, (7, 26), 0.12, under)
    # Some fill the middle, where the arms part
    for i in range(4):
        a = start + math.tau * (i + 0.5) / 4
        tips.append(((top[0] + math.cos(a) * h * 0.13 * spread, top[1] + math.sin(a) * h * 0.15 * spread, h * rng.uniform(0.6, 0.72)), 0.95))
    f, spots = Foliage(LEAF), []
    for q, k in sorted(tips, key=lambda q: -q[0][2]):
        q = (q[0], q[1], max(q[2], h * 0.5))
        if all(math.dist(q, o) > h * 0.1 for o, _ in spots):
            spots.append((q, k))
    low, high = min(q[2] for q, _ in spots), max(q[2] for q, _ in spots)
    for q, k in spots:
        # What is lower lies in the shade of what is higher
        light = 0.5 + 0.5 * smooth((q[2] - low) / max(1.0, high - low) * 1.1)
        radius = h * rng.uniform(0.128, 0.168) * k
        pad(f, add(q, (0, 0, radius * 0.16)), radius, rng, light, rng.uniform(0.5, 0.64), round((410 if not coarse else 270) * leaves * k), 20.0 if not coarse else 22.0, hues, tint, (rng.uniform(-0.2, 0.05), rng.uniform(-0.15, 0.15)))
        # Loose sprays hang out of it
        for _ in range(5 if not coarse else 2):
            a = rng.uniform(0, math.tau)
            at = (q[0] + math.cos(a) * radius * 0.9, q[1] + math.sin(a) * radius * 0.95, q[2] - radius * rng.uniform(0.0, 0.3))
            for j in range(6):
                b = a + rng.uniform(-0.7, 0.7)
                f.leaf(add(at, (math.cos(a) * j * 5, math.sin(a) * j * 5, -2.2 * j)), unit((math.cos(b), math.sin(b), -0.7)), unit((-0.3, 0, 1)), 17 if not coarse else 19, 9.5 if not coarse else 11, LEAVES[rng.choice(hues)], light * rng.uniform(0.3, 0.7), not coarse, tint=tint)
    f.hand_over(p)
    return p


# Rock

def solid_rock(rng, sx, sy, sz, sides=40, rings=24, planes=13, bedding=0.3, cracks=2, boxy=0.0, edge=18):
    """A stone that broke along its beds and joints: planes with worn edges, ledges, and clefts that go deep. Returns points, faces and light.
    boxy from 0 to 1 makes it a block. edge is how sharp its edges still are."""
    cuts = []
    for i in range(planes):
        z = mix(-0.5, 0.97, (i + 0.5) / planes)
        a, flat = i * growth.GOLDEN + rng.uniform(-0.6, 0.6), math.sqrt(1 - z * z)
        cuts.append(((math.cos(a) * flat, math.sin(a) * flat, z), rng.uniform(0.64, 0.97) + 0.12 * boxy))
    if boxy:
        tilt = lambda: rng.uniform(-0.09, 0.09)
        for k in range(3):
            for sign in (-1, 1):
                n = [tilt(), tilt(), tilt()]
                n[k] = sign
                cuts.append((unit(n), rng.uniform(0.66, 0.74)))
    bed = unit((rng.uniform(-0.32, 0.32), rng.uniform(-0.32, 0.32), 1))
    beds, seed = rng.uniform(2.6, 4.2), rng.randrange(1 << 20)
    clefts = []
    for _ in range(cracks):
        a = rng.uniform(0, math.pi)
        clefts.append((unit((math.cos(a), math.sin(a), rng.uniform(-0.3, 0.3))), rng.uniform(-0.45, 0.45)))
    wave, rough, fine = growth.noise(rng, 0.8), growth.noise(rng, 0.3), growth.noise(rng, 0.13)
    verts, faces = shapes.ball(1, 1, 1, sides, rings)
    out, light = [], []
    for v in verts:
        v = unit(v)
        total, most = 0.0, 0.0
        for n, d in cuts:
            k = dot(v, n) / d
            if k > 0:
                total += k ** edge
                most = max(most, k)
        r = total ** (-1 / edge)
        ridge = clamp((total / most ** edge - 1) * 1.3)               # 1 where two planes meet
        q = tuple(c * r for c in v)
        s = dot(q, bed) * beds + 0.16 * wave(q)
        k, f = math.floor(s), s % 1.0
        joint = min(f, 1 - f) / beds
        step_ = (chance(seed, k) - 0.5) * 0.15 * bedding * 3
        groove = 1 - smooth(joint / 0.045)
        r *= 1 + step_ - 0.075 * groove * bedding * 3
        shade = 1 - 0.55 * groove * min(1, bedding * 3)
        for n, d in clefts:
            off = abs(dot(q, n) - d + 0.09 * wave(q)) / 0.05
            if off < 1:
                r *= 1 - 0.13 * (1 - off) ** 0.7
                shade *= 0.3 + 0.7 * off
            elif dot(q, n) > d:
                r *= 0.975
        r *= 1 + (0.03 * rough(q) + 0.014 * fine(q)) * min(1.0, 18 / edge) - 0.03 * ridge * max(0.0, rough(q) + 0.3) * 1.6
        out.append((v[0] * r * sx, v[1] * r * sy, v[2] * r * sz))
        light.append(shade * (0.74 + 0.3 * ridge) * (0.3 + 0.7 * smooth(v[2] * 0.75 + 0.62)))
    return out, faces, light


def cover(p, verts, faces, rng, amount=0.5, thick=4.0, way=(-0.1, 0.05, 1.0), tint=(0.66, 0.7, 0.66), size=None, less=None):
    """Moss on what looks up: a cushion that is thick in hollows and ragged at its edge, over the same surface."""
    outward = [[0.0, 0.0, 0.0] for _ in verts]
    for f in faces:
        n = growth.normal_of([verts[i] for i in f])
        for i in f:
            outward[i] = [a + b for a, b in zip(outward[i], n)]
    outward, way = [unit(n) for n in outward], unit(way)
    size = size or thick * 9
    patch, fine = growth.noise(rng, size), growth.noise(rng, size * 0.3)
    lift = [clamp((dot(o, way) - 1.0 + amount) * 1.9 + 0.85 * patch(v) + 0.45 * fine(v) - (less(v) if less else 0), -1, 1) for v, o in zip(verts, outward)]
    keep = [max(lift[i] for i in f) > 0 for f in faces]
    index, kept = drop_hidden(verts, faces, keep)
    if kept:
        top = [add(verts[i], outward[i], lift[i] * thick * (1.15 + 0.5 * fine(verts[i])) if lift[i] > 0 else lift[i] * thick * 0.7) for i in index]
        growth.put(p, top, kept, MOSS, None, [0.3 + 0.7 * smooth(lift[i] * 1.6) for i in index], None, tint, rng=rng)


def stone(p, at, size, rng, moss=0.4, tint=(1, 1, 1), yaw=None, tilt=(0, 0), fine=1.0, boxy=0.0, bedding=0.3, cracks=1, edge=18, planes=13):
    """One stone at a place. size is its half width in x, y and z. A high edge and few planes make it crisp."""
    sides = max(9, round(40 * fine))
    verts, faces, light = solid_rock(rng, *size, sides, max(7, round(24 * fine)), bedding=bedding, cracks=cracks, boxy=boxy, edge=edge, planes=planes)
    own, warm = rng.uniform(0.84, 1.06), rng.uniform(-0.05, 0.05)
    done = growth.moved((verts, faces), at, (*tilt, rng.uniform(0, 360) if yaw is None else yaw))[0]
    growth.put(p, done, faces, ROCK, None, light, 34, (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm)), rng=rng)
    if moss:
        cover(p, done, faces, rng, moss, clamp(min(size) * 0.08, 1.2, 4.5), size=clamp(max(size) * 0.5, 9, 34))


@functools.lru_cache(maxsize=None)
def boulders(seed, size=60):
    """A large stone that has split along its beds, with what fell off it. About 5,000 triangles."""
    p, rng = Part(f"BoulderGrove{seed}"), random.Random(seed * 23 + 4)
    flat = (0.86, 0.66, 1.02)[seed % 3]
    stone(p, (0, 0, size * flat * 0.42), (size, size * 1.18, size * flat), rng, 0.24, (0.86, 0.87, 0.92), cracks=3, bedding=0.34)
    for k in range(5):
        a, s = rng.uniform(1.5, 5.3), size * rng.uniform(0.16, 0.42) * (1.2 if k == 0 else 1.0)
        stone(p, (math.cos(a) * size * 1.12, math.sin(a) * size * 1.3, s * 0.25), (s, s * rng.uniform(1.0, 1.5), s * rng.uniform(0.55, 0.85)), rng, rng.choice((0.0, 0.0, 0.25)), tilt=(rng.uniform(-14, 14), rng.uniform(-14, 14)), fine=0.36 if s > size * 0.25 else 0.26, boxy=rng.choice((0.0, 0.7)))
    return p


def _sheet(p, columns, rows, point, rng, tint, moss, thick, sharp=40):
    """A surface from point(i, j) -> (place, light). It is wound so that it looks down the screen when j runs up."""
    verts, light = [], []
    for j in range(rows + 1):
        for i in range(columns + 1):
            q, l = point(i, j)
            verts.append(q)
            light.append(l)
    wide = columns + 1
    faces = [(j * wide + i, (j + 1) * wide + i, (j + 1) * wide + i + 1, j * wide + i + 1) for j in range(rows) for i in range(columns)]
    faces = [f for f in faces if math.dist(verts[f[0]], verts[f[1]]) > 0.01 or math.dist(verts[f[3]], verts[f[2]]) > 0.01]
    growth.put(p, verts, faces, ROCK, None, light, sharp, tint, rng=rng)
    if moss:
        cover(p, verts, faces, rng, moss, thick, size=46)


@functools.lru_cache(maxsize=None)
def bank(seed, length=480, height=150, depth=170, cell=5.6, rubble=9):
    """A face of bedded rock along Y that looks down the screen: layers of different strength, joints, blocks that came out of it and lie at its foot.
    Its top runs back to the hill behind it, its ends run down into the ground. Set several of them beside each other, a little turned."""
    p, rng = Part(f"BankStoneGrove{seed}"), random.Random(seed * 47 + 2)
    beds, z = [], -66.0
    while z < height + 80:
        high = rng.choice((16, 22, 30, 30, 42, 56)) * rng.uniform(0.85, 1.15)
        y, blocks = -length * 0.62 - rng.uniform(0, 60), []
        while y < length * 0.62:
            wide = rng.uniform(1.1, 3.2) * max(high, 26)
            # Out of the face, turned a little, and sometimes gone
            blocks.append((y, y + wide, rng.uniform(-11, 11) + rng.choice((0, 0, 0, 9, -24)), rng.uniform(-0.1, 0.1), rng.uniform(-0.12, 0.12)))
            y += wide
        beds.append((z, z + high, rng.uniform(-7, 7), blocks))
        z += high
    dip, sway, rough, fine, crest = rng.uniform(-0.09, 0.09), growth.noise(rng, 190), growth.noise(rng, 34), growth.noise(rng, 13), growth.noise(rng, 130)
    columns, rows = round(length / cell), round(height / cell) + 10
    back = 11

    def crown(y):
        t = abs(y) / (length / 2)
        high = height * (1 - smooth((t - 0.2) / 0.8) * 0.98) * (0.86 + 0.24 * crest((0, y, 0)))
        # It ends with a whole bed
        for low, top, _, _ in beds:
            if low <= high < top:
                return low + (top - low) * (0.15 if high - low < (top - low) * 0.5 else 1.0)
        return high

    skyline = functools.lru_cache(maxsize=None)(lambda y: (crown(y - cell * 0.5) + crown(y + cell * 0.5)) / 2)

    def face(y, z):
        """(how far out of the plane, light) of the rock at a place of its face."""
        s = z + dip * y + 2.5 * sway((0, y, z))
        for low, top, out, blocks in beds:
            if low <= s < top:
                for left, right, own, yaw, lean in blocks:
                    if left <= y < right:
                        rim = min(s - low, top - s, (y - left) * 0.9, (right - y) * 0.9)
                        on = smooth(rim / 5.5)
                        return out + own + yaw * (y - (left + right) / 2) + lean * (s - (low + top) / 2) - 13 * (1 - on) ** 1.6, 0.24 + 0.76 * on
        return 0.0, 0.8

    def point(i, j):
        y = (i / columns - 0.5) * length
        top = skyline(y)
        if j <= rows:
            # The rows are level, so that the beds are: above the outline they all lie on it
            z = min(mix(-64, height * 1.14, j / rows), top)
            out, light = face(y, z)
            out += 2.6 * rough((0, y, z)) + 1.5 * fine((0, y, z))
            # It leans back, and its foot is wider
            x = -out + 0.2 * max(0.0, z) + 34 * abs(y / length * 2) ** 3 - 16 * (1 - smooth(z / 40))
            return (x, y + 2 * rough((9, y, z)), z), light * (0.34 + 0.66 * smooth((z + 10) / 70)) * (1.12 if j == rows else 1.0)
        t = (j - rows) / back
        out, _ = face(y, top - 1)
        x = -out * (1 - t) ** 3 + 0.2 * max(0.0, top) + 34 * abs(y / length * 2) ** 3 + depth * t
        lump = 7 * rough((x, y, 0)) + 2 * fine((x, y, 0))
        return (x, y, mix(top, min(top, height * 0.55) - 30, smooth(t)) + lump * min(1, t * 4)), 0.95 - 0.3 * t

    _sheet(p, columns, rows + back, point, rng, (0.8, 0.82, 0.88), 0.2, 4.0, 30)
    for _ in range(rubble):
        y, s = rng.uniform(-0.42, 0.42) * length, rng.uniform(11, 34)
        stone(p, (-rng.uniform(24, 84) - s * 0.5, y, s * 0.24), (s, s * rng.uniform(0.9, 1.6), s * rng.uniform(0.5, 0.85)), rng, rng.choice((0, 0, 0.2)), tilt=(rng.uniform(-22, 22), rng.uniform(-22, 22)), fine=0.34 if s > 20 else 0.26, boxy=rng.choice((0.5, 1.0)), cracks=0)
    return p


@functools.lru_cache(maxsize=None)
def standing_stone(seed, height=190):
    """A slab that somebody set up, long before the abbey."""
    p, rng = Part(f"MenhirGrove{seed}"), random.Random(seed * 29 + 1)
    stone(p, (0, 0, height * 0.4), (height * 0.14, height * 0.25, height * 0.62), rng, 0.3, yaw=rng.uniform(-16, 16), tilt=(rng.uniform(-6, 6), rng.uniform(-7, 3)), boxy=0.8, bedding=0.2, cracks=2)
    for _ in range(5):
        a, s = rng.uniform(0, math.tau), rng.uniform(8, 20)
        stone(p, (math.cos(a) * height * 0.24, math.sin(a) * height * 0.34, s * 0.2), (s, s * 1.3, s * 0.7), rng, 0.3, fine=0.28, cracks=0)
    return p


# Thorns, and wood that lies

def horn(p, at, way, along, long, thick, rng, sides=6, rows=5):
    """A thorn as roses have them: a long foot on its stem, flat at its sides, and hooked back. Dark below, pale at its tip."""
    way, along = unit(way), unit(along)
    side = unit(cross(way, along))
    hook = rng.uniform(0.3, 0.6) * rng.choice((1, 1, -1))
    verts, light, uvs = [], [], []
    for k in range(rows + 1):
        t = k / rows
        middle = add(add(at, way, long * (t - 0.06)), along, hook * long * t * t)
        wide = thick * (1 - t) ** 1.25 * (1 + 1.1 * (1 - t) ** 5)
        for s in range(sides + 1):
            a = math.tau * s / sides
            verts.append(add(add(middle, along, math.cos(a) * wide * (1 + 1.3 * (1 - t) ** 3)), side, math.sin(a) * wide * 0.78))
            light.append(0.5 + 0.55 * smooth(t * 1.5))
            uvs.append((s / sides, 0.01 + 0.96 * t))
    wide = sides + 1
    faces = [(k * wide + s, k * wide + s + 1, (k + 1) * wide + s + 1, (k + 1) * wide + s) for k in range(rows) for s in range(sides)]
    if dot(growth.normal_of([verts[i] for i in faces[0]]), shapes._sub(verts[faces[0][0]], at)) < 0:
        faces = [f[::-1] for f in faces]
    growth.put(p, verts, faces, HORN, [[uvs[i] for i in f] for f in faces], light)


def armed(p, points, radii, rng, sides, steps=3, every=26.0, size=1.0, tint=(0.46, 0.38, 0.43), shade=None):
    """A stem full of thorns: a few long ones, and small ones between them."""
    limb(p, points, radii, rng, sides, steps, (8, 30), 0.13, shade, tint, lumps=0.1)
    line = growth.path(points, steps)
    bend, far, a, due = growth.frames(line), 0.0, rng.uniform(0, math.tau), every * 0.5
    total = sum(math.dist(u, v) for u, v in zip(line, line[1:]))
    for i in range(1, len(line)):
        far += math.dist(line[i - 1], line[i])
        if far < due or i == len(line) - 1:
            continue
        due = far + every * rng.uniform(0.6, 1.3) * (1.2 - 0.6 * far / total)
        a += 2.1 + rng.uniform(-0.5, 0.5)
        ahead, side, up = bend[i]
        way = tuple(side[k] * math.cos(a) + up[k] * math.sin(a) for k in range(3))
        r = growth.along(radii, far / total)
        large = rng.random() < 0.42
        long = (1.9 * r + 17 if large else 0.9 * r + 8) * size * rng.uniform(0.8, 1.2)
        horn(p, add(line[i], way, r * 0.86), way, ahead, long, long * 0.17, rng, 7 if large else 5, 6 if large else 3)
    return line


def curl(at, way, up, size, turns=1.3, parts=11):
    """The end of a tendril that winds itself up."""
    way = unit(way)
    up = unit(add(up, way, -dot(up, way)))
    out = []
    for k in range(1, parts + 1):
        t = k / parts
        a, r = math.tau * turns * t, size * (1 - t) ** 0.8
        # A circle that shrinks, whose middle lies beside the stem
        out.append(add(add(at, way, size * 1.5 * min(1, t * 2.2) ** 0.7 + math.sin(a) * r), up, size * (1 - math.cos(a) * (1 - t) ** 0.8) - size * 0.1))
    return out


@functools.lru_cache(maxsize=None)
def giant_thorn(seed, height=620, lean=0.7):
    """Three or four stems that grew around each other out of one root, as high as a house, bent towards -X. Their thin ends wind themselves up.
    About 15,000 triangles. Placed around a circle it bends inwards when its yaw points out, like the one of kit_forest.py."""
    p, rng = Part(f"ThornGrove{seed}"), random.Random(seed * 53 + 5)
    shade = lambda q: 0.42 + 0.58 * smooth((q[2] + 10) / 130)
    sway = rng.uniform(0, math.tau)
    spine = lambda t: (height * lean * (0.3 * math.sin(math.pi * min(1, t * 1.12)) - 0.8 * t ** 2.5), 46 * math.sin(t * 3.4 + sway) * t ** 0.5 + 24 * t, height * (t ** 0.85) * (1 - 0.1 * t ** 4) - 24)
    for i in range(4):
        thick, last = height * (0.056, 0.042, 0.034, 0.026)[i], (1.0, 0.84, 0.66, 0.95)[i]
        turn, round_, points = math.tau * i / 4 + rng.uniform(-0.3, 0.3), rng.uniform(4.2, 6.0), []
        for k in range(10):
            t = k / 9 * last
            # They lie close below and part above
            off = height * (0.052 + (0.0, 0.2, 0.26, 0.15)[i] * smooth(t * 1.3)) * (0.7 + 0.5 * math.sin(math.pi * t))
            a = turn + round_ * t
            x, y, z = spine(t)
            points.append((x + math.cos(a) * off, y + math.sin(a) * off, z + math.sin(a * 2) * 4))
        ahead = shapes._sub(points[-1], points[-2])
        points += curl(points[-1], ahead, (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.choice((-1, 1))), height * (0.05, 0.085, 0.1, 0.07)[i], rng.uniform(1.1, 1.5), 11)
        armed(p, points, [thick * 1.15, thick, thick * 0.92, thick * 0.8, thick * 0.62, thick * 0.44, thick * 0.24, thick * 0.09], rng, max(7, round(math.tau * thick / 7)), 2, 34, 1.0, shade=shade)
    for i in range(6):
        # Side shoots that arch to the ground or into the air
        t, a = rng.uniform(0.08, 0.72), rng.uniform(0, math.tau)
        at, r = spine(t), height * rng.uniform(0.13, 0.26)
        points = [at] + [(at[0] + math.cos(a) * r * s, at[1] + math.sin(a) * r * s, at[2] + r * (0.9 * s - 1.1 * s * s * rng.uniform(0.5, 1.2))) for s in (0.35, 0.7, 1.0)]
        points += curl(points[-1], shapes._sub(points[-1], points[-2]), (0, 0, 1), r * 0.22, 1.4, 9)
        armed(p, points, [height * 0.017, height * 0.014, height * 0.01, height * 0.006, 0.8], rng, 7, 2, 22, 0.8, shade=shade)
    for i in range(7):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / 7
        r = height * rng.uniform(0.02, 0.034)
        line = crawl(rng, math.cos(a) * height * 0.07, math.sin(a) * height * 0.07, a, height * rng.uniform(0.18, 0.36), 6, 0.32, r, -8, height * 0.05)
        limb(p, line, [r * 1.2, r * 0.9, r * 0.66, r * 0.4, r * 0.14], rng, 8, 3, (8, 30), 0.14, shade, (0.46, 0.38, 0.43))
    return p


@functools.lru_cache(maxsize=None)
def brambles(seed, width=240, height=100):
    """A hedge of loops along Y that nobody walks through. Arches over arches, with curled ends."""
    p, rng = Part(f"BramblesGrove{seed}"), random.Random(seed * 59 + 3)
    shade = lambda q: 0.34 + 0.66 * smooth((q[2] + 6) / (height * 0.7))
    for i in range(9):
        y, reach = -width / 2 + width * (i + rng.random()) / 9, rng.uniform(70, 150) * rng.choice((-1, 1))
        top, side, wave = height * rng.uniform(0.5, 1.15), rng.uniform(-46, 46), rng.uniform(0, math.tau)
        points = [(side + 30 * math.sin(k * 0.8 + wave), y + reach * (k / 7 - 0.5), top * math.sin(math.pi * k / 8) ** 0.8 - 7) for k in range(8)]
        if i % 2:
            points = points[:6] + curl(points[5], shapes._sub(points[5], points[4]), (0, 0, 1), 15, 1.4, 7)
        thick = rng.uniform(4.5, 8.5)
        armed(p, points, [thick, thick * 0.95, thick * 0.8, thick * 0.6, thick * 0.2], rng, 6, 2, 20, 0.75, shade=shade)
    return p


@functools.lru_cache(maxsize=None)
def log(seed, length=330, thick=32):
    """A fallen trunk along Y: broken at one end, rotten and hollow at the other. Its bark has come off in places, moss lies on its back."""
    p, rng = Part(f"LogGrove{seed}"), random.Random(seed * 61 + 8)
    points = [(rng.uniform(-9, 9), length * (k / 5 - 0.5), thick * 0.78 + rng.uniform(-4, 4)) for k in range(6)]
    shade = lambda q: 0.26 + 0.74 * smooth(q[2] / (thick * 1.25))
    patch, where = growth.noise(rng, thick * 2.6), rng.uniform(-0.2, 0.3)
    bare = lambda q, t, a: patch(q) - 0.34 - abs(t - 0.5 - where)
    knots = [(rng.uniform(0.15, 0.85), rng.uniform(0, math.tau), thick * rng.uniform(0.24, 0.36)) for _ in range(4)]
    sides = max(14, round(math.tau * thick / 6))
    rings, ways = limb(p, points, [thick, thick * 0.98, thick * 0.9, thick * 0.86, thick * 0.78], rng, sides, max(3, round(length / 5 / 8)), (11, 40), 0.12, shade, knots=knots, bare=bare)
    broken(p, rings[-1], (0, 1, 0), thick * 0.8, rng, 1.5)
    broken(p, rings[0][::-1], (0, -1, 0), thick, rng, 0.5, 1.5)
    verts, n = [q for ring in rings for q in ring], sides
    faces = [(i * n + s, i * n + (s + 1) % n, (i + 1) * n + (s + 1) % n, (i + 1) * n + s) for i in range(len(rings) - 1) for s in range(n)]
    cover(p, verts, faces, rng, 0.34, thick * 0.11, (-0.25, 0.0, 1), size=thick * 1.5)
    for _ in range(3):
        # Arms that broke off when it fell
        k = rng.randrange(len(rings) // 5, len(rings) * 4 // 5)
        s = rng.randrange(n)
        at, way = rings[k][s], ways[k][s]
        if way[2] < -0.2:
            way = (way[0], way[1], -way[2])
            at = (at[0], at[1], thick * 1.2)
        r, far = thick * rng.uniform(0.18, 0.3), thick * rng.uniform(0.7, 1.9)
        end = add(at, unit(add(way, (0, rng.uniform(-0.6, 0.6), 0.2))), far)
        arm, _ = limb(p, [add(at, way, -thick * 0.3), add(at, way, far * 0.3), end], [r * 1.2, r, r * 0.8], rng, 9, 4, (8, 30), 0.13, shade)
        broken(p, arm[-1], shapes._sub(end, at), r, rng, 1.6)
    return p


@functools.lru_cache(maxsize=None)
def stump(seed, thick=42):
    """What a storm left standing. One side of it still reaches up."""
    p, rng = Part(f"StumpGrove{seed}"), random.Random(seed * 67 + 2)
    feet = [math.tau * (i + rng.uniform(-0.3, 0.3)) / 6 for i in range(6)]
    shade = lambda q: 0.34 + 0.66 * smooth(q[2] / 60)
    rings, _ = limb(p, [(0, 0, -16), (2, 1, 18), (-3, 3, 44), (2, 0, 78)], [thick * 1.05, thick * 0.96, thick * 0.9, thick * 0.9], rng, round(math.tau * thick / 4.6), 6, (11, 36), 0.13, shade, lobes=[(a, 0.5, 34, 0.34) for a in feet], knots=[(0.6, rng.uniform(2, 4), thick * 0.3)])
    broken(p, rings[-1], (0.1, 0.1, 1), thick * 0.9, rng, 1.9, 0.9)
    for a in feet:
        r = thick * rng.uniform(0.24, 0.34)
        limb(p, crawl(rng, math.cos(a) * thick * 0.85, math.sin(a) * thick * 0.85, a, thick * rng.uniform(2.0, 3.4), 5, 0.3, r * 0.7, -8, thick * 0.4), [r * 1.3, r * 0.9, r * 0.6, r * 0.35, r * 0.12], rng, 9, 3, (9, 32), 0.14, shade)
    return p


@functools.lru_cache(maxsize=None)
def roots(seed, length=360, width=150, strands=7, high=20):
    """Roots that cross the ground along Y. Each has its own way; they fork, sink and come up again, and nowhere are they higher than `high`."""
    p, rng = Part(f"RootsGrove{seed}"), random.Random(seed * 71 + 6)
    shade = lambda q: 0.36 + 0.64 * smooth((q[2] + 5) / (high + 8))
    for i in range(strands):
        side = (i + rng.uniform(0.2, 0.8)) / strands * 2 - 1
        x, long, r = side * width * 0.44, length * rng.uniform(0.7, 1.05), rng.uniform(5.0, 10.5)
        a, out, phase = math.pi / 2 - side * 0.3 + rng.uniform(-0.15, 0.15), [], rng.uniform(0, math.tau)
        at, turn = (x, -length / 2 + rng.uniform(0, 60)), a
        for k in range(11):
            t = k / 10
            z = high * (0.34 + 0.55 * math.sin(k * 1.25 + phase)) * math.sin(math.pi * min(1, 0.1 + t)) - r * 0.35
            out.append((at[0], at[1], z if 0 < k < 10 else -r * 1.5))
            turn += rng.uniform(-0.36, 0.36) - 0.3 * (turn - a)
            at = at[0] + math.cos(turn) * long / 10, at[1] + math.sin(turn) * long / 10
        limb(p, out, [r * 1.1, r, r * 0.86, r * 0.7, r * 0.5, r * 0.25], rng, 11, 4, (7, 30), 0.15, shade)
        for k in rng.sample(range(2, 8), 3):
            b, far = a + rng.choice((-1, 1)) * rng.uniform(0.4, 1.0), rng.uniform(60, 130)
            line = crawl(rng, out[k][0], out[k][1], b, far, 5, 0.42, max(2.0, out[k][2] * 0.5), -6)
            limb(p, [add(out[k], (0, 0, -r * 0.3))] + line[1:], [r * 0.5, r * 0.38, r * 0.28, r * 0.16, 0.6], rng, 7, 3, (6, 26), 0.14, shade)
    return p


# What grows on the ground. Real blades and leaves: no layers of cards that are mostly holes

def _blades(f, rng, count, spread, long, wide, hue, light, bow=(0.25, 0.8), parts=3, tint=(1, 1, 1)):
    for i in range(count):
        a, r = i * growth.GOLDEN + rng.uniform(-0.4, 0.4), spread * math.sqrt((i + 0.3) / count)
        out = 0.14 + 0.5 * r / spread + rng.uniform(-0.1, 0.14)
        way = unit((math.cos(a) * out, math.sin(a) * out, 1))
        side = unit((-math.sin(a) + rng.uniform(-0.5, 0.5), math.cos(a) + rng.uniform(-0.5, 0.5), 0))
        size = long * rng.uniform(0.55, 1.15) * (1 - 0.3 * r / spread)
        f.blade((math.cos(a) * r, math.sin(a) * r, -1), way, side, size, wide * rng.uniform(0.7, 1.2), LEAVES[hue if isinstance(hue, str) else rng.choice(hue)], light * rng.uniform(0.7, 1.1), rng.uniform(*bow), parts, tint)


def _frond(f, rng, at, angle, long, rise, pairs, size, hues, light, stem="twig", fold=0.5):
    """A stem that arches, with leaves in pairs that grow shorter towards its end."""
    c, s, points = math.cos(angle), math.sin(angle), []
    for k in range(5):
        t = k / 4
        points.append((at[0] + c * long * t * (0.7 + 0.3 * t), at[1] + s * long * t * (0.7 + 0.3 * t), at[2] + rise * (1.9 * t - 1.25 * t * t)))
    f.stem(points, 1.1, LEAVES[stem], light * 0.8)
    line = growth.path(points, 4)
    for k in range(pairs):
        t = 0.2 + 0.8 * (k + 0.5) / pairs
        i = min(len(line) - 2, round(t * (len(line) - 1)))
        q, ahead = line[i], unit(shapes._sub(line[i + 1], line[i]))
        side = unit(cross((0, 0, 1), ahead))
        length = size * (1.15 - 0.75 * t) * (0.6 + 0.4 * smooth(t * 5)) * rng.uniform(0.85, 1.15)
        for sign in (-1, 1):
            way = unit(add(add(tuple(sign * v for v in side), ahead, fold), (0, 0, 1), rng.uniform(-0.3, 0.12)))
            f.leaf(q, way, unit(add((0, 0, 1), (-0.3, 0, 0))), length, length * 0.42, LEAVES[rng.choice(hues)], light * (0.45 + 0.6 * t) * rng.uniform(0.8, 1.1), False, 0.3)
    f.leaf(line[-1], unit(shapes._sub(line[-1], line[-3])), (-0.2, 0, 1), size * 0.5, size * 0.22, LEAVES[rng.choice(hues)], light, False)


@functools.lru_cache(maxsize=None)
def clump(kind, seed):
    """One growth with a middle, at most 800 triangles: gold, blue, fern, red, stalk, moss and clover as in kit_clearing.py, and bracken, thistle, leaves and twigs."""
    p, rng, f = Part(f"PlantGrove{kind.title().replace(' ', '')}{seed}"), random.Random(seed * 73 + sum(map(ord, kind))), Foliage(HERB)
    if kind == "gold":
        _blades(f, rng, 62, 26, 50, 3.4, ("gold", "gold", "straw", "dead"), 0.9, parts=2)
    elif kind == "blue":
        _blades(f, rng, 48, 24, 44, 4.8, ("reed", "reed", "reed", "teal"), 1.0, (0.4, 1.0))
    elif kind == "fern":
        for i in range(7):
            _frond(f, rng, (0, 0, 0), i * growth.GOLDEN + rng.uniform(-0.2, 0.2), rng.uniform(34, 50), rng.uniform(16, 32), 7, 17, ("green", "green", "teal"), rng.uniform(0.6, 0.9), "moss")
    elif kind == "bracken":
        for i in range(6):
            _frond(f, rng, (0, 0, 0), i * growth.GOLDEN + rng.uniform(-0.2, 0.2), rng.uniform(40, 62), rng.uniform(18, 40), 11, 17, ("dry", "dusk", "straw"), rng.uniform(0.6, 0.9))
    elif kind == "red":
        for i in range(8):
            a = i * growth.GOLDEN + rng.uniform(-0.3, 0.3)
            _frond(f, rng, (math.cos(a) * 6, math.sin(a) * 6, 0), a, rng.uniform(16, 32), rng.uniform(26, 48), 6, 15, ("wine", "dusk", "dusk", "dry"), rng.uniform(0.55, 0.9), fold=0.9)
    elif kind in ("stalk", "thistle"):
        for i in range(8 if kind == "stalk" else 5):
            a, r, high = i * growth.GOLDEN, rng.uniform(4, 22), rng.uniform(44, 76)
            x, y = math.cos(a) * r, math.sin(a) * r
            top = (x + math.cos(a) * 9, y + math.sin(a) * 9, high)
            f.stem([(x, y, -1), (x + 2, y, high * 0.4), (x + math.cos(a) * 4, y + math.sin(a) * 4, high * 0.75), top], 0.9, LEAVES["stalk"], 0.8)
            for j in range(9):
                b = math.tau * j / 9
                way = unit((math.cos(b), math.sin(b), 0.35 if kind == "stalk" else 1.1))
                f.leaf(top, way, (0, 0, 1), rng.uniform(7, 10), 3.0, LEAVES["pale" if kind == "stalk" and j % 3 else "stalk" if kind == "stalk" else "dusk"], rng.uniform(0.5, 0.8), False, 0.4)
        _blades(f, rng, 20, 20, 24, 2.6, ("dead", "reed"), 0.6)
    elif kind == "clover":
        for i in range(26):
            a, r = i * growth.GOLDEN, 30 * math.sqrt((i + 0.4) / 26)
            at = (math.cos(a) * r, math.sin(a) * r, rng.uniform(3, 9) * (1.1 - r / 40))
            turn = rng.uniform(0, math.tau)
            for j in range(3):
                b = turn + math.tau * j / 3
                f.leaf(at, unit((math.cos(b), math.sin(b), 0.1)), (-0.15, 0, 1), rng.uniform(6, 9), 6.5, LEAVES[rng.choice(("green", "green", "teal"))], rng.uniform(0.4, 0.85), False, 0.25)
    elif kind == "moss":
        _blades(f, rng, 48, 32, 15, 3.4, ("moss", "moss", "green"), 0.8, (0.2, 0.6), 2)
        for i in range(12):
            a, r = i * growth.GOLDEN, 28 * math.sqrt((i + 0.4) / 12)
            f.leaf((math.cos(a) * r, math.sin(a) * r, 3), unit((math.cos(a), math.sin(a), 0.3)), (0, 0, 1), 9, 6, LEAVES["moss"], rng.uniform(0.4, 0.8), False, 0.4)
    elif kind in ("tuft", "pale tuft", "red tuft"):
        # The least of them: a dozen blades between the others
        _blades(f, rng, 15, 13, 21, 2.6, {"tuft": ("reed", "moss", "dead"), "pale tuft": ("gold", "dead", "straw"), "red tuft": ("red", "heather", "dead")}[kind], 0.75, (0.3, 0.9), 2)
    elif kind == "leaves":
        # What fell from the trees: flat, curled up at the rim, some on top of others
        for i in range(64):
            a, r = i * growth.GOLDEN + rng.uniform(-0.3, 0.3), 62 * ((i + 0.3) / 64) ** 0.62
            b = rng.uniform(0, math.tau)
            f.leaf((math.cos(a) * r, math.sin(a) * r * 1.2, rng.uniform(0.6, 2.4) + 2.2 * (1 - r / 62)), unit((math.cos(b), math.sin(b), rng.uniform(-0.05, 0.2))), unit((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1)),
                   rng.uniform(9, 15), rng.uniform(5, 7.5), LEAVES[rng.choice(("rust", "wine", "dry", "dry", "dusk", "amber") if i % 9 else ("amber",))], rng.uniform(0.4, 0.95), i % 2 == 0, rng.uniform(-0.25, 0.3), 0.5)
    elif kind == "twigs":
        for i in range(6):
            a, x, y, long = rng.uniform(0, math.tau), rng.uniform(-26, 26), rng.uniform(-30, 30), rng.uniform(26, 62)
            points = [(x + math.cos(a + 0.2 * math.sin(k * 2)) * long * k / 4, y + math.sin(a + 0.2 * math.sin(k * 2)) * long * k / 4, 1.2 + 1.4 * math.sin(k * 1.4)) for k in range(5)]
            f.stem(points, rng.uniform(1.2, 2.2), LEAVES["twig"], 0.9)
            b = a + rng.choice((-1, 1)) * 0.7
            f.stem([points[2], add(points[2], (math.cos(b) * 10, math.sin(b) * 10, 1)), add(points[2], (math.cos(b) * 20, math.sin(b) * 20, 3))], 1.0, LEAVES["twig"], 0.85)
        for i in range(14):
            b = rng.uniform(0, math.tau)
            f.leaf((rng.uniform(-40, 40), rng.uniform(-44, 44), 1.2), unit((math.cos(b), math.sin(b), 0.1)), (0, 0, 1), 11, 6, LEAVES[rng.choice(("dry", "rust", "dusk"))], rng.uniform(0.4, 0.8), False)
    f.hand_over(p)
    return p


@functools.lru_cache(maxsize=None)
def bush(seed, size=70, hues=("wine", "dusk", "dusk", "rust")):
    """A shrub of the red wood: arching stems with the dark between them, and no cushion cut out of paper."""
    p, rng, f = Part(f"BushGrove{seed}"), random.Random(seed * 79 + 4), Foliage(HERB)
    for i in range(4):
        y = (i - 1.5) * size * 0.46
        pad(f, (rng.uniform(-10, 16), y, size * rng.uniform(0.2, 0.42)), size * rng.uniform(0.42, 0.56), rng, 0.72, 0.8, 110, 14.0, hues)
    for i in range(16):
        a = rng.uniform(-2.6, 2.6) + math.pi
        _frond(f, rng, (rng.uniform(-8, 12), rng.uniform(-0.7, 0.7) * size, size * 0.15), a, size * rng.uniform(0.5, 0.85), size * rng.uniform(0.4, 0.95), 7, 14, hues, rng.uniform(0.5, 0.85), fold=0.9)
    f.hand_over(p)
    return p


# Old walls

def quarried(p, size, at, rot, rng, tint=(1, 1, 1), moss=0.0, chips=2, cell=11.0):
    """A hewn stone after some hundred winters: straight sides, edges worn round and nicked, corners knocked off to rough breaks. size is whole."""
    lines = []
    for s in size:
        edge = min(3.6, s * 0.16)
        inner = max(1, round((s - 2 * edge) / cell))
        lines.append([-s / 2, -s / 2 + edge] + [-s / 2 + edge + (s - 2 * edge) * k / inner for k in range(1, inner)] + [s / 2 - edge, s / 2])
    last, index, verts, light = [len(l) - 1 for l in lines], {}, [], []
    nick, rough, hollow = growth.noise(rng, 11), growth.noise(rng, 15), growth.noise(rng, 44)
    cuts = []
    for _ in range(chips):
        corner = [rng.choice((-1, 1)) for _ in range(3)]
        corner[rng.randrange(3)] *= rng.choice((1, 0.7, 0.15))
        way = unit([c / max(s, 30) for c, s in zip(corner, size)])
        cuts.append((way, sum(abs(w) * s / 2 for w, s in zip(way, size)) * rng.uniform(0.7, 0.92)))

    def vertex(key):
        if key not in index:
            q = [lines[k][key[k]] for k in range(3)]
            rim = [k for k in range(3) if key[k] in (0, last[k])]
            if len(rim) > 1:
                wear = 2.0 + 3.4 * max(0.0, 0.35 + nick(q))
                for k in rim:
                    q[k] -= math.copysign(wear * (1.0 if len(rim) == 2 else 1.25) * 0.6, q[k])
                shade = 1.0
            else:
                q[rim[0]] += 1.1 * rough(q) + 2.0 * hollow(q) - 0.6
                shade = 0.84 + 0.08 * rough(q)
            for way, far in cuts:
                over = dot(q, way) - far
                if over > 0:
                    q = [a - b * (over - 1.5 * rough(q)) for a, b in zip(q, way)]
                    shade = 0.96 + 0.12 * rough(q)
            index[key] = len(verts)
            verts.append(tuple(q))
            light.append(shade)
        return index[key]

    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, last[axis]):
            for i in range(last[u]):
                for j in range(last[v]):
                    corners = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        key = [0, 0, 0]
                        key[axis], key[u], key[v] = side, a, b
                        corners.append(vertex(tuple(key)))
                    faces.append(tuple(corners) if side else tuple(reversed(corners)))
    done, own, warm = growth.moved((verts, faces), at, rot)[0], rng.uniform(0.74, 1.06), rng.uniform(-0.06, 0.08)
    growth.put(p, done, faces, ROCK, None, light, 42, (tint[0] * own * (1 + warm), tint[1] * own, tint[2] * own * (1 - warm)), rng=rng)
    if moss > 0:
        cover(p, done, faces, rng, moss, 3.2, size=26)


def masonry(p, rng, y0, y1, top, thick, at=(0.0, 0.0), base=-18.0, moss=0.22, tint=(0.92, 0.88, 0.82), holes=()):
    """Courses of quarried stone along Y, with the dark of the joints between them. top(y) is how high it still stands.
    Each stone has worn edges of its own; some have sunk or come out. Returns the open tops (x, y, z, half)."""
    z, row, laid = base, 0, []
    inside = lambda y, z: not any((z < spring and abs(y - m) < wide) or (z >= spring and math.hypot(y - m, z - spring) < wide) for m, wide, spring in holes)
    while z < 900:
        high, y, found = rng.choice((26, 32, 32, 38, 44)), y0 - rng.uniform(0, 40), False
        while y < y1:
            long = rng.uniform(36, 92)
            a, b = max(y, y0), min(y + long, y1)
            middle, half = (a + b) / 2, (b - a) / 2
            y += long
            if half < 9 or z + high * 0.6 > top(middle) or not all(inside(q, z + high / 2) for q in (a + 4, middle, b - 4)):
                continue
            found = True
            crown = z + high * 1.5 > top(middle)
            loose = (rng.uniform(-4, 4), rng.uniform(-3, 3), rng.uniform(-6, 6)) if crown else (rng.uniform(-0.7, 0.7), rng.uniform(-1.2, 1.2), rng.uniform(-1.6, 1.6))
            out = rng.choice((0, 0, 0, 5, -6, -12 if not crown else 0)) + rng.uniform(-2, 2)
            shade = 0.5 + 0.5 * smooth((z - base) / 130)
            quarried(p, (thick * rng.uniform(0.95, 1.04), 2 * half - 1.4, high - 1.2), (at[0] - out, at[1] + middle, z + high / 2), loose, rng, tuple(c * shade for c in tint), moss if crown or rng.random() < 0.25 else 0, 4 if crown else rng.choice((0, 1, 1, 2)))
            laid.append((middle, half, z + high))
        if not found and z > 60:
            break
        z += high - 1.5
        row += 1
    # What is behind the joints
    steps = max(2, round((y1 - y0) / 30))
    for i in range(steps):
        a, b = mix(y0, y1, i / steps) + (5 if i == 0 else 0), mix(y0, y1, (i + 1) / steps) - (5 if i == steps - 1 else 0)
        high = max([t for m, h, t in laid if m - h < (a + b) / 2 < m + h], default=0) - 14
        if high > 10 and inside((a + b) / 2, high * 0.5) and not holes:
            verts, faces = shapes.box(thick * 0.72, b - a + 2, high - base)
            growth.put(p, [(v[0] + at[0], v[1] + at[1] + (a + b) / 2, v[2] + (high + base) / 2) for v in verts], faces, ROCK, None, [0.1] * len(verts), None, (0.8, 0.8, 0.9), rng=rng)
    return tuple((at[0], at[1] + m, t, h) for m, h, t in laid if not any(abs(o - m) < (h + k) * 0.6 and t < u < t + 60 for o, k, u in laid))


@functools.lru_cache(maxsize=None)
def ruin_wall(seed, length=460, height=230, thick=70):
    """A wall that comes down to one end, with its stones at its foot. Like the one of kit_clearing.py it returns the part and its open tops."""
    p, rng = Part(f"RuinWallGrove{seed}"), random.Random(seed * 83 + 7)
    ragged, way = growth.noise(rng, 100), 1 if seed % 2 else -1
    top = lambda y: max(30.0, height * (0.7 - 0.62 * way * y / length) + 40 * ragged((0, y, 0)))
    tops = masonry(p, rng, -length / 2, length / 2, top, thick)
    for _ in range(9):
        y, s = way * length * rng.uniform(-0.1, 0.52), rng.uniform(13, 27)
        quarried(p, (s * 1.7, s * rng.uniform(1.8, 3.0), s * 1.3), (-rng.uniform(50, 130), y, s * 0.4), (rng.uniform(-26, 26), rng.uniform(-26, 26), rng.uniform(0, 360)), rng, (0.74, 0.72, 0.7), rng.choice((0, 0.24)), 4)
    return p, tops
