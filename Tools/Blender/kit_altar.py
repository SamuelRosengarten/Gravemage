"""The Blood Altar's building kit in plain Python (no bpy): gothic piers and windows, pews and an organ, candles by the hundred,
tombs and walls of bones, blood that runs and falls, the loom, and the one who sleeps in front of it.

Centimetres, Z up, +X is up the screen. Props stand on their origin and face the camera (-X) unless noted. The dead come from
deadkit.py. restone() turns such a body into a statue, or into somebody who is pressed through a cloth.
"""

import math
import random

import deadkit
import growth
import kit
import kit_forest as forest
import kit_siege as siege
import rpg_mesh as shapes
from kit import IRON, Part, skull, stone
from kit_siege import beam, chain, swing

kit.TILE.update({"altar_marble": 640, "bone_wall": 330, "soaked_carpet": 300, "gilded_relief": 170, "altar_blood": 250, "woven_blood": 130})

PEW, GILT, SOOT = (0.62, 0.42, 0.38), (1.15, 1.05, 0.95), (0.5, 0.46, 0.52)
STATUE, THREAD, OLD_BONE = (0.9, 0.86, 0.95), "blood_thread", (0.74, 0.65, 0.54)


# Building blocks

def facing(part, points, uvs, material, toward=(0, 0, 1), colors=None, smooth=False):
    """A face that is turned to the side from which it will be seen."""
    n = shapes._cross(shapes._sub(points[1], points[0]), shapes._sub(points[2], points[0]))
    if sum(a * b for a, b in zip(n, toward)) < 0:
        points, uvs, colors = points[::-1], uvs[::-1], colors[::-1] if colors else None
    part.face(list(points), list(uvs), material, colors, smooth)


def restone(part, first, material="wall_trim", tint=STATUE, size=None):
    """Everything from this face on is made of something else."""
    size = size or kit.TILE[material]
    for i in range(first, len(part.faces)):
        q = [part.verts[k] for k in part.faces[i]]
        a, b = ((1, 2), (0, 2), (0, 1))[kit._main_axis(q)]
        part.materials[i], part.uvs[i] = material, [(v[a] / size, v[b] / size) for v in q]
        part.colors[i] = [tint] * len(q)


def strip(part, points, width, material, z, size=None, across=None, tone=None):
    """A painted band on the floor. Its picture runs along it. across is how much of the picture lies over the width."""
    size = size or kit.TILE[material]
    wide, run = (width / size if across is None else across), 0.0
    sides = []
    for i, p in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        before = shapes._normal((p[0] - a[0], p[1] - a[1], 0)) if i else None
        after = shapes._normal((b[0] - p[0], b[1] - p[1], 0)) if i < len(points) - 1 else None
        d = shapes._normal(tuple(u + v for u, v in zip(before or after, after or before)))
        # Mitred, so that it keeps its width around corners
        m = width / 2 / max(0.5, sum(u * v for u, v in zip(d, before or after)))
        sides.append(((p[0] + d[1] * m, p[1] - d[0] * m), (p[0] - d[1] * m, p[1] + d[0] * m)))
    for i, (p, q) in enumerate(zip(points, points[1:])):
        length, (a, b), (c, d) = math.dist(p[:2], q[:2]), sides[i], sides[i + 1]
        cuts = max(1, round(length / 160))
        for k in range(cuts):
            s, t = k / cuts, (k + 1) / cuts
            at = lambda u, v, w: (u[0] + (v[0] - u[0]) * w, u[1] + (v[1] - u[1]) * w, z)
            quad = [at(a, c, s), at(a, c, t), at(b, d, t), at(b, d, s)]
            light = [(tone(x, y) if tone else 1.0,) * 3 for x, y, _ in quad]
            facing(part, quad, [(0, (run + length * s) / size), (0, (run + length * t) / size), (wide, (run + length * t) / size), (wide, (run + length * s) / size)], material, colors=light)
        run += length


def channel(part, points, width=44, z=1.6):
    """Blood in a gilded groove. It lies flush, so that nobody stumbles over it."""
    strip(part, points, width + 26, "altar_marble", z, tone=lambda x, y: 0.42)
    strip(part, points, width + 14, "gilded_relief", z + 0.7, size=340, tone=lambda x, y: 1.1)
    strip(part, points, width, "altar_blood", z + 1.4)


def pool(part, at, radius, rng, z=3.2, material="altar_blood", rough=0.1, sides=18, rim=False):
    """A round puddle, or a basin that is full to the brim."""
    if rim:
        for r, m, dz in ((radius + 20, "altar_marble", -1.4), (radius + 11, "gilded_relief", -0.7)):
            pool(part, at, r, rng, z + dz, m, 0.0, sides)
    size = kit.TILE[material]
    ring = [(at[0] + math.cos(math.tau * i / sides) * radius * (1 + rng.uniform(-rough, rough)), at[1] + math.sin(math.tau * i / sides) * radius * (1 + rng.uniform(-rough, rough)), z) for i in range(sides)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        tri = [(at[0], at[1], z), a, b]
        facing(part, tri, [(p[1] / size, p[0] / size) for p in tri], material, colors=[(1.0,) * 3] * 3)


def drum(part, at, radius, low, high, sides, material, size=None, tint=(1, 1, 1), arc=(0, 360), dark=0.55, top=None):
    """A round wall whose painting runs around it. radius may be a pair, for below and above."""
    size, (r0, r1) = size or kit.TILE[material], radius if isinstance(radius, tuple) else (radius, radius)
    sides = round(sides * (1.7 if sides < 14 else 1.3))
    rows, a0, a1 = max(1, round((high - low) / 150)), math.radians(arc[0]), math.radians(arc[1])
    place = lambda i, k: (at[0] + math.cos(a0 + (a1 - a0) * i / sides) * (r0 + (r1 - r0) * k / rows), at[1] + math.sin(a0 + (a1 - a0) * i / sides) * (r0 + (r1 - r0) * k / rows), low + (high - low) * k / rows)
    n = sides + 1
    verts = [place(i % sides if arc[1] - arc[0] == 360 else i, k) for k in range(rows + 1) for i in range(n)]
    faces = [(k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i) for k in range(rows) for i in range(sides)]
    uvs = [[((r0 + r1) / 2 * (a1 - a0) * (v % n) / sides / size, verts[v][2] / size) for v in f] for f in faces]
    growth.put(part, verts, faces, material, uvs, [dark + (1 - dark) * min(1.0, k / rows * 1.6) for k in range(rows + 1) for _ in range(n)], None, tint)
    if top:
        ring = [place(i, rows) for i in range(sides)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            tri = [(at[0], at[1], high), a, b]
            facing(part, tri, [(p[1] / kit.TILE[top], p[0] / kit.TILE[top]) for p in tri], top, colors=[tint] * 3)


def gown(part, rings, material, folds=9, columns=36, tint=(1, 1, 1), size=None, seed=0, arc=(0, 360)):
    """Cloth that falls in folds. rings are (z, radius x, radius y, x, y, depth of the folds), from below."""
    size, rng = size or kit.TILE.get(material, 200), random.Random(seed)
    # Twice as many rows and half as many columns again, in a curve through the rings
    rings, columns = growth.path(rings, 2), round(columns * 1.5)
    shift = [rng.uniform(-0.35, 0.35) for _ in range(columns + 1)]
    a0, a1 = math.radians(arc[0]), math.radians(arc[1])
    angle = lambda i: a0 + (a1 - a0) * i / columns

    def point(i, k):
        z, rx, ry, x, y, deep = rings[k]
        wave = math.sin(angle(i) * folds + shift[i % columns] * 0.6 + k * 0.11) * deep + math.sin(angle(i) * 3 + seed) * deep * 0.5
        return (x + math.cos(angle(i)) * (rx + wave), y + math.sin(angle(i)) * (ry + wave), z), wave / max(deep, 1e-6)

    n = columns + 1
    made = [point(i % columns if arc[1] - arc[0] == 360 else i, k) for k in range(len(rings)) for i in range(n)]
    faces = [(k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i) for k in range(len(rings) - 1) for i in range(columns)]
    uvs = [[(angle(v % n) * 190 / size, made[v][0][2] / size) for v in f] for f in faces]
    growth.put(part, [m[0] for m in made], faces, material, uvs, [max(0.25, 0.72 + 0.3 * m[1]) for m in made], None, tint)


def candle(part, x, y, z, high, r=3.0):
    """18 triangles of wax and 16 of fire, because there are hundreds."""
    growth.turned(part, shapes.lathe([(r * 1.15, 0), (r * 0.9, high), (0, high)], 10), "wax", (x, y, z), tint=(1, 0.94, 0.88), smooth=True)
    growth.turned(part, shapes.lathe([(0, 0), (1.9, 3.2), (0, 11)], 10), "lamp", (x, y, z + high + 0.5))


def wax_pool(part, rng, at, count, spread):
    """Candles that stand in what has melted from those before them."""
    for _ in range(3):
        a, r = rng.uniform(0, math.tau), rng.uniform(0, spread * 0.4)
        growth.turned(part, shapes.lathe([(spread * rng.uniform(0.5, 0.8), 0), (spread * 0.36, 3), (0, 3.6)], 14), "wax", (at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, at[2]), tint=(0.8, 0.66, 0.6), smooth=True)
    for i in range(count):
        a, r = i * 2.4, spread * math.sqrt((i + 0.5) / count)
        candle(part, at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, at[2] + 2, rng.uniform(7, 15) + 24 * (1 - r / spread) * rng.random(), rng.uniform(2.4, 4))


# Stone

def pier(seed, height=430, broken=False, rib=True):
    """A bundle of shafts on a stepped foot with a gilded capital. Above it begins the rib of a vault that is gone."""
    p, rng = Part(f"Pier{'Broken' if broken else ''}{seed}"), random.Random(seed + 3000)
    for r, z, h in ((62, 0, 22), (52, 22, 16)):
        growth.turned(p, shapes.lathe([(0, 0), (r - 2, 0), (r, 3), (r, h * 0.55), (r - 2, h * 0.7), (r - 5, h * 0.78), (r - 5, h - 2), (r - 7, h), (0, h)], 24), "wall_trim", (0, 0, z))
    drum(p, (0, 0), 31, 36, height - 52, 8, "wall_trim", dark=0.6)
    for k in range(8):
        a = math.tau * k / 8
        drum(p, (math.cos(a) * 33, math.sin(a) * 33), 9.5, 38, height - (52 if not broken else rng.uniform(10, 90)), 6, "altar_marble", 260, (1.5, 1.35, 1.5), dark=0.6)
    for z in (38, height * 0.46):
        growth.turned(p, shapes.lathe([(40, z), (47, z + 3), (47, z + 11), (40, z + 14)], 18), "gilded_relief", tint=GILT)
    if broken:
        for k in range(7):
            a = rng.uniform(0, math.tau)
            growth.cut(p, (rng.uniform(22, 38), rng.uniform(22, 38), rng.uniform(18, 50)), "wall_trim", (math.cos(a) * 15, math.sin(a) * 15, height - 54 + rng.uniform(-6, 16)), (rng.uniform(-16, 16), rng.uniform(-16, 16), rng.uniform(0, 90)))
        return p
    drum(p, (0, 0), (42, 66), height - 54, height - 10, 12, "gilded_relief", tint=GILT, dark=0.8)
    growth.cut(p, (128, 128, 20), "wall_trim", (0, 0, height))
    if rib:
        for side in (-1, 1):
            count = rng.randint(3, 6)
            for k in range(count):
                a = math.radians(6 + k * 11)
                growth.cut(p, (36, 44, 46), "wall_trim", (-6 * k, side * (30 + 240 * (1 - math.cos(a))), height + 28 + 240 * math.sin(a)), (-side * math.degrees(a) * 0.9, 0, 0))
    return p


def pilaster(part, x, y, height, yaw=0.0, rng=random):
    """Half a pier against a wall."""
    off = lambda a, b, c: tuple(p + q for p, q in zip((x, y, 0), shapes.rotate((a, b, c), (0, 0, yaw))))
    growth.cut(part, (54, 92, 40), "wall_trim", off(-16, 0, 20), (0, 0, yaw))
    growth.cut(part, (30, 66, height - 40), "wall_trim", off(-10, 0, height / 2 + 10), (0, 0, yaw), shade=lambda z: 0.7 + 0.3 * min(1, (z + height / 2) / 160))
    for side in (-1, 0, 1):
        q = off(-26 + 4 * abs(side), side * 23, 0)
        drum(part, q[:2], 10, 40, height - 46, 6, "altar_marble", 260, (1.5, 1.35, 1.5), dark=0.6)
    part.add(shapes.box(56, 96, 34, 0.15), "gilded_relief", off(-18, 0, height - 30), (0, 0, yaw), shift=(0, 0), tint=GILT)
    growth.cut(part, (66, 108, 18), "wall_trim", off(-18, 0, height - 4), (0, 0, yaw))


def lancet(part, at, width, height, kind=0, yaw=0.0):
    """One of the two glass queens and knights in a deep frame of stone. `at` is the middle of its sill, on the wall."""
    off = lambda a, b, c: tuple(p + q for p, q in zip(at, shapes.rotate((a, b, c), (0, 0, yaw))))
    w = width / 2
    quad, u = [off(-7, -w, 0), off(-7, w, 0), off(-7, w, height), off(-7, -w, height)], kind * 0.5
    facing(part, quad, [(u, 0), (u + 0.5, 0), (u + 0.5, 1), (u, 1)], "glass_lancets", shapes.rotate((-1, 0, 0), (0, 0, yaw)))
    spring = height * 0.67
    for side in (-1, 1):
        for k in range(round(spring / 62)):
            growth.cut(part, (30, 24, spring / round(spring / 62) - 2), "wall_trim", off(-12, side * (w + 8), spring * (k + 0.5) / round(spring / 62)), (0, 0, yaw))
        rise, span = height - spring, w + 8
        for k in range(5):
            t0, t1 = math.pi / 2 * k / 5, math.pi / 2 * (k + 1) / 5
            a, b = (side * span * math.cos(t0), spring + rise * math.sin(t0) * 1.04), (side * span * math.cos(t1), spring + rise * math.sin(t1) * 1.04)
            growth.cut(part, (30, 24, math.dist(a, b) + 5), "wall_trim", off(-12, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (-math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])), 0, yaw))
    growth.cut(part, (46, width + 70, 18), "wall_trim", off(-16, 0, -10), (0, 0, yaw))
    part.add(shapes.box(30, width + 44, 20, 0.1), "gilded_relief", off(-12, 0, -28), (0, 0, yaw), shift=(0, 0), tint=GILT)


def glow_on_floor(part, at, width, length, kind, lean=0.0, z=5.0):
    """Where the light of a window lies on the stones. `at` is the middle of its near end, towards the wall."""
    w = width / 2
    quad = [(at[0], at[1] - w, z), (at[0], at[1] + w, z), (at[0] - length, at[1] + w * 1.2 + lean, z), (at[0] - length, at[1] - w * 1.2 + lean, z)]
    facing(part, quad, [(kind * 0.5, 0), (kind * 0.5 + 0.5, 0), (kind * 0.5 + 0.5, 1), (kind * 0.5, 1)], "glass_cast")


def frieze(part, start, end, z, high=26, depth=14, material="gilded_relief", tint=GILT):
    """A moulding along a wall."""
    length, yaw = math.dist(start, end), math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    for k in range(max(1, round(length / 340))):
        n = max(1, round(length / 340))
        t = (k + 0.5) / n
        part.add(shapes.box(length / n, depth, high, 0.12), material, (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, z), (0, 0, yaw), shift=(0, 0), tint=tint)


def balustrade(seed, length=200, broken=False):
    """A low rail of stone along local Y."""
    p, rng = Part(f"Balustrade{'Broken' if broken else ''}{seed}"), random.Random(seed + 3050)
    for side in (-1, 1):
        high = 92 if not broken or side < 0 else rng.uniform(30, 60)
        growth.cut(p, (34, 34, high), "wall_trim", (0, side * (length / 2 - 12), high / 2))
        if high > 80:
            growth.turned(p, shapes.lathe([(0, 92), (20, 92), (22, 98), (11, 108), (0, 122)], 10), "gilded_relief", (0, side * (length / 2 - 12), 0), tint=GILT)
    growth.cut(p, (30, length - 40, 16), "wall_trim", (0, 0, 8))
    count = 5
    for k in range(count):
        y = (k - (count - 1) / 2) * (length - 50) / count
        if broken and k > 1:
            growth.cut(p, (24, 34, 18), "wall_trim", (rng.uniform(-50, 20), y + rng.uniform(-10, 10), 9), (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)))
            continue
        growth.turned(p, shapes.lathe([(9, 14), (5, 24), (10, 42), (5, 60), (9, 72)], 10), "wall_trim", (0, y, 0), smooth=True)
    if not broken:
        growth.cut(p, (32, length - 30, 14), "wall_trim", (0, 0, 78))
    return p


def mourner(seed, height=250):
    """A hooded woman of stone with a bowl that overflows. What is in it is not rain."""
    p, rng = Part(f"Mourner{seed}"), random.Random(seed + 3100)
    growth.cut(p, (104, 104, 34), "wall_trim", (0, 0, 17))
    p.add(shapes.box(84, 84, 18, 0.1), "gilded_relief", (0, 0, 42), shift=(0, 0), tint=GILT)
    s = (height - 50) / 200
    ring = lambda z, rx, ry, x, deep: (50 + z * s, rx * s, ry * s, x * s, 0, deep * s)
    gown(p, [ring(0, 40, 44, 0, 5), ring(30, 32, 35, 0, 4.5), ring(90, 23, 27, -2, 3), ring(130, 24, 31, -3, 2), ring(152, 17, 25, -4, 1.4), ring(163, 11, 13, -6, 0.6)], "wall_trim", 8, 28, STATUE, seed=seed)
    # The hood is open towards the camera, and under it nobody was carved
    gown(p, [ring(154, 17, 20, -5, 1), ring(172, 17, 17, -7, 0.6), ring(190, 13, 13, -6, 0.5), ring(201, 3, 3, -1, 0)], "wall_trim", 5, 16, STATUE, seed=seed + 1, arc=(-130, 130))
    growth.turned(p, shapes.ball(11 * s, 11 * s, 15 * s, 11, 6), "iron", (-5 * s, 0, 50 + 174 * s), tint=(0.03, 0.02, 0.03), smooth=True)
    first = len(p.faces)
    for side in (-1, 1):
        deadkit.arm(p, *((x * s, side * y * s, 50 + z * s) for x, y, z in ((-6, 24, 146), (-16, 31, 118), (-38, 15, 112))), 3)
    restone(p, first)
    at = (-46 * s, 0, 50 + 106 * s)
    growth.turned(p, shapes.lathe([(0, 0), (9, 0), (24, 12), (27, 17), (24, 17), (0, 12)], 18), "gilded_relief", at, tint=GILT)
    pool(p, at[:2], 24, rng, at[2] + 16.5, rough=0.0, sides=10)
    fall(p, (at[0] - 25, at[1], at[2] + 16), 16, at[2] + 12, rng, 14, 0)
    return p


def fall(part, at, width, drop, rng, reach=60, spread=0.5, steps=7):
    """Blood that pours from `at` towards the camera."""
    line = [(at[0] - reach * math.sqrt(k / steps), at[1], at[2] - drop * (k / steps) ** 1.6) for k in range(steps + 1)]
    size, run = kit.TILE["altar_blood"], rng.random()
    for k, (a, b) in enumerate(zip(line, line[1:])):
        w0, w1, step = width / 2 * (1 + spread * k / steps), width / 2 * (1 + spread * (k + 1) / steps), math.dist(a, b)
        for side in (-1, 1):
            # Two halves, folded like something that falls
            quad = [(a[0] - 5, a[1], a[2]), (a[0] + 6, a[1] + side * w0, a[2]), (b[0] + 6, b[1] + side * w1, b[2]), (b[0] - 5, b[1], b[2])]
            facing(part, quad, [(0.5, run), (0.5 + side * w0 / size, run), (0.5 + side * w1 / size, run + step / size * 0.6), (0.5, run + step / size * 0.6)], "altar_blood", (-1, 0, 0.3), smooth=True)
        run += step / size * 0.6
    return line[-1]


def spout(seed, drop=420, size=5.6):
    """A face as large as a door looks out of the wall, and the castle drains through its mouth."""
    p, rng = Part(f"Spout{seed}"), random.Random(seed + 3150)
    for k in range(12):
        a = math.tau * k / 12
        growth.cut(p, (34, 52, 40), "wall_trim", (-8, math.cos(a) * 96, math.sin(a) * 96), (math.degrees(a) + 90, 0, 0))
    first = len(p.faces)
    deadkit.head(p, (2, 1, 2)[seed % 3], (34, 0, -62), 0, -14, size)
    restone(p, first, tint=(0.84, 0.8, 0.9))
    end = fall(p, (-44, 0, -26), 62, drop - 26, rng, 150, 0.6, 10)
    pool(p, end[:2], 84, rng, -drop + 6, rough=0.14, sides=22)
    return p


# Wood, iron and wax

def pew(seed, state="whole"):
    """A bench that looks up the screen, 250 wide. whole, toppled or smashed."""
    p, rng = Part(f"Pew{state.title()}{seed}"), random.Random(seed + 3200)
    first = len(p.faces)
    if state == "smashed":
        for k in range(13):
            a, r, length = rng.uniform(0, math.tau), rng.uniform(0, 80), rng.uniform(50, 150)
            x, y, t = math.cos(a) * r * 0.5, math.sin(a) * r, rng.uniform(-0.5, 0.5) + math.pi / 2
            beam(p, (x - math.cos(t) * length / 2, y - math.sin(t) * length / 2, rng.uniform(3, 10)), (x + math.cos(t) * length / 2, y + math.sin(t) * length / 2, rng.uniform(5, 40)), rng.uniform(9, 24), PEW, flat=0.3)
        return p
    for side in (-1, 1):
        y = side * 122
        curve = growth.path([(30, 40), (27, 50), (12, 53), (2, 62), (-3, 80), (-9, 97), (-19, 105), (-29, 101)], 2)
        outline = [(-27, 0), (-14, 0), (-10, 5), (14, 5), (18, 0), (31, 0)] + [tuple(q) for q in curve]
        growth.board_of(p, outline, 11, growth.own_rng((seed, side, 0), (1,)), lambda q, y=y: (q[0], q[1] + y, q[2]), tint=tuple(1.05 * c for c in PEW), bevel=2)
        growth.board_of(p, [(-18, 16), (20, 16), (20, 36), (-18, 36)], 13.4, growth.own_rng((seed, side, 1), (1,)), lambda q, y=y: (q[0], q[1] + y, q[2]), tint=tuple(0.8 * c for c in PEW), bevel=2)
        growth.turned(p, shapes.lathe([(0, -7), (5, -6), (4, -3), (8, 1), (8.5, 5), (6, 9), (2.5, 12), (2, 15), (0, 17)], 12), "gilded_relief", (-20, y, 110), tint=GILT)
    gap = rng.choice((-1, 0, 1)) if seed % 2 else 9
    for x, z, high, lean in ((6, 46, 30, 88), (-15, 66, 26, 14), (-22, 92, 20, 14)):
        for k in (-1, 0, 1):
            if k != gap or z < 50:
                growth.cut(p, (5, 78, high), "wood_planks", (x, k * 80, z + rng.uniform(-1, 1)), (rng.uniform(-1.5, 1.5), -lean, 0), tint=PEW)
    if state == "toppled":
        p.verts[:] = [(z - 50, y, max(1.0, 30 - x)) for x, y, z in p.verts]
        p.verts[:] = [shapes.rotate(v, (0, 0, 14)) for v in p.verts]
        p.faces[:], p.uvs[:], p.colors[:] = [f for f in p.faces], p.uvs, p.colors
    return p


def candle_bank(seed, width=170):
    """Rows of candles on iron steps. Somebody still lights them."""
    p, rng = Part(f"CandleBank{seed}"), random.Random(seed + 3250)
    for side in (-1, 1):
        beam(p, (26, side * width / 2, 0), (26, side * width / 2, 128), 6, IRON, "iron")
        beam(p, (-40, side * width / 2, 0), (26, side * width / 2, 112), 5, IRON, "iron")
    for row in range(4):
        x, z = -34 + row * 19, 34 + row * 27
        growth.cut(p, (17, width + 8, 4), "rusted_iron", (x, 0, z))
        for k in range(11):
            if rng.random() < 0.86:
                candle(p, x + rng.uniform(-4, 4), (k - 5) * width / 11 + rng.uniform(-3, 3), z + 2, rng.uniform(6, 22))
        for _ in range(5):
            y = rng.uniform(-0.48, 0.48) * width
            growth.turned(p, shapes.lathe([(0, -rng.uniform(8, 20)), (2.4, 0), (0, 1)], 10), "wax", (x - 9, y, z), tint=(0.85, 0.75, 0.68))
    wax_pool(p, rng, (-46, rng.uniform(-40, 40), 0), 7, 22)
    return p


def candle_floor(seed, count=14, spread=38):
    p = Part(f"CandleFloor{seed}")
    wax_pool(p, random.Random(seed + 3300), (0, 0, 0), count, spread)
    return p


def candelabrum(seed, height=185):
    """Seven flames on gilded arms. The flame of the stage is not needed here."""
    p = Part(f"Candelabrum{seed}")
    growth.turned(p, shapes.lathe([(0, 0), (27, 0), (25, 6), (9, 14), (5, 30), (8, 60), (4, 72), (3.6, 84), (6, 90), (3.6, 96), (4, height - 46), (8, height - 40), (8, height - 34), (4, height - 30), (0, height - 24)], 18), "gilded_relief", tint=GILT, smooth=True)
    for k in range(-3, 4):
        y, z = k * 15, height - 20 - abs(k) * 7
        if k:
            growth.turned(p, shapes.tube(growth.path([(0, 0, height - 74 + abs(k) * 4), (0, y * 0.7, height - 74 + abs(k) * 2), (0, y, z - 16), (0, y, z)], 3), [2.4] * 4 + [2.1] * 6, 7), "gilded_relief", tint=GILT)
        growth.turned(p, shapes.lathe([(0, -3), (2.6, -2), (3, 0), (7, 3), (7.4, 4.6), (5.8, 4.2), (0, 3.4)], 12), "gilded_relief", (0, y, z), tint=GILT)
        candle(p, 0, y, z + 3, 17 + (k * k * 7 + seed * 5) % 9)
    return p


def _wheel(p, at, radius, rng, lit=1.0, tilt=(0, 0, 0)):
    """The iron crown of a chandelier."""
    put = lambda q: tuple(a + b for a, b in zip(at, shapes.rotate(q, tilt)))
    for r, z in ((radius, 0), (radius * 0.55, 14)):
        ring = [put((math.cos(math.tau * k / 16) * r, math.sin(math.tau * k / 16) * r, z)) for k in range(17)]
        growth.turned(p, shapes.tube(ring, [4.5] * 17, 7), "rusted_iron")
    for k in range(8):
        a = math.tau * k / 8
        growth.turned(p, shapes.tube([put((0, 0, 20)), put((math.cos(a) * radius, math.sin(a) * radius, 0))], [3, 3], 7), "iron", tint=IRON)
    for k in range(16):
        a = math.tau * k / 16
        x, y, z = put((math.cos(a) * radius, math.sin(a) * radius, 5))
        growth.turned(p, shapes.lathe([(0, 0), (7, 3), (0, 4)], 10), "iron", (x, y, z), tint=IRON)
        if rng.random() < lit:
            candle(p, x, y, z + 3, rng.uniform(9, 20), 3.2)
    return put


def chandelier(seed, drop=320, radius=92):
    """Hangs from its origin."""
    p, rng = Part(f"Chandelier{seed}"), random.Random(seed + 3350)
    _wheel(p, (0, 0, -drop), radius, rng)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        chain(p, (0, 0, -drop + 120), (math.cos(a) * radius, math.sin(a) * radius, -drop + 2), 0, 8)
    chain(p, (0, 0, 0), (0, 0, -drop + 120), 0, 10)
    return p


def fallen_chandelier(seed=1, radius=104):
    """It came down with its chain, and half of it still burns."""
    p, rng = Part("FallenChandelier"), random.Random(seed + 3400)
    put = _wheel(p, (0, 0, 26), radius, rng, 0.62, (9, -8, 0))
    line = [(18, 10, 46), (-30, 70, 20), (30, 132, 5), (96, 150, 5), (120, 80, 5)]
    for a, b in zip(line, line[1:]):
        chain(p, a, b, 0, 10, (0.2, 0.17, 0.19))
    for k in range(6):
        a = rng.uniform(0, math.tau)
        growth.cut(p, (rng.uniform(20, 46), rng.uniform(20, 46), 14), "wall_trim", (math.cos(a) * 110, math.sin(a) * 110, 5), (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(0, 90)))
    deadkit.lay(p, {"head": (78, -18, 16), "neck": (62, -14, 14), "hip": (4, 2, 14), "elbowL": (52, -48, 9), "elbowR": (48, 24, 12), "handL": (84, -62, 7), "handR": (70, 44, 8), "kneeL": (-38, -16, 16), "kneeR": (-36, 22, 10), "footL": (-76, -22, 8), "footR": (-74, 38, 8)}, 1, deadkit.NEAR, (0.5, 0.42, 0.46), droop=60)
    return p


def hooks(seed, drops=(210, 300, 160)):
    """Chains from a bracket in the wall, with hooks. One of them is in use. Origin at the wall, at the height of the bracket."""
    p, rng = Part(f"Hooks{seed}"), random.Random(seed + 3450)
    beam(p, (6, 0, 0), (-92, 0, 0), 14, IRON, "rusted_iron")
    beam(p, (4, 0, -70), (-66, 0, -6), 9, IRON, "rusted_iron")
    for k, drop in enumerate(drops):
        x, y = -34 - 24 * k, rng.uniform(-9, 9)
        first = len(p.faces)
        chain(p, (x, y, -6), (x, y, -drop), 0, 8)
        growth.turned(p, shapes.tube([(x, y, -drop), (x, y, -drop - 15), (x - 9, y, -drop - 24), (x - 17, y, -drop - 15), (x - 17, y, -drop - 7)], [2.6, 2.6, 2.6, 2, 0.6], 7), "iron", tint=IRON)
        if k == seed % len(drops):
            deadkit.piece(p, "hanging", (x - 10, y, -drop - 14), deadkit.spin(rng.uniform(-40, 40)), 1.5)
        swing(p, first, -6)
    return p


def spool(seed, drop=170, thread=330):
    """Somebody who is being unwound: bound head down in woven blood, and the thread runs out of them. Hangs from its origin."""
    p, rng = Part(f"Spool{seed}"), random.Random(seed + 3500)
    first, z = len(p.faces), -drop
    growth.turned(p, shapes.tube([(0, 0, 0), (0, 0, z + 4)], [2.6, 2.6], 7), "woven_blood")
    r = lambda k=6: rng.uniform(-k, k)
    deadkit.lay(p, {"footL": (0, -6, z), "footR": (0, 6, z), "kneeL": (-3, -7, z - 42), "kneeR": (-3, 7, z - 42), "hip": (0, 0, z - 84), "neck": (-2, 0, z - 142), "head": (-5, r(3), z - 158),
                    "elbowL": (-6, -26, z - 156), "elbowR": (-5, 25, z - 158), "handL": (-12 + r(), -30 + r(), z - 184), "handR": (-10 + r(), 24 + r(), z - 186)}, seed, deadkit.HEAP, (0.6, 0.44, 0.44), droop=70, yaw=r(20))
    gown(p, [(z - 128, 17, 23, 0, 0, 1.6), (z - 104, 19, 21, 0, 0, 2.4), (z - 74, 20, 23, 0, 0, 2.6), (z - 38, 14, 18, 0, 0, 2.2), (z - 6, 9, 13, 0, 0, 1.4), (z + 8, 3, 3, 0, 0, 0)], "woven_blood", 6, 16, (2.0, 1.7, 1.7), seed=seed)
    for k in range(5):
        y = z - 18 - k * 25
        ring = [(math.cos(math.tau * i / 10) * (23 - abs(k - 2.6) * 2.4), math.sin(math.tau * i / 10) * (26 - abs(k - 2.6) * 2.2), y + 9 * math.sin(math.tau * i / 10 + k)) for i in range(11)]
        growth.turned(p, shapes.tube(ring, [1.9] * 11, 7), THREAD)
    for k in range(3):
        growth.turned(p, shapes.tube([(-6 + k * 3, -5 + k * 5, z - 168), (-5, -2 + k * 2, z - 168 - thread * 0.5), (-4, k * 2 - 2, z - 168 - thread)], [1.3, 1.0, 1.0], 7), THREAD)
    swing(p, first, 0)
    return p


def organ(seed=1):
    """Pipes like ribs around a hollow. It still breathes. 760 wide."""
    p, rng = Part("Organ"), random.Random(seed + 3550)
    for y, w, h in ((0, 300, 170), (-270, 220, 130), (270, 220, 130)):
        growth.cut(p, (120, w, h), "wood_planks", (0, y, h / 2), tint=PEW)
        p.add(shapes.box(14, w - 26, h - 50, 0.05), "gilded_relief", (-62, y, h / 2 + 6), shift=(0, 0), tint=GILT)
        growth.cut(p, (140, w + 14, 18), "wall_trim", (0, y, h + 4), tint=(0.7, 0.62, 0.66))
    for k in range(-15, 16):
        side, y = abs(k) / 15, k * 24.5
        base = 178 if abs(k) < 6 else 138
        high = (250 + 150 * math.cos((abs(k) - 9.5) / 6 * math.pi / 2) if abs(k) > 3 else 150 + 22 * abs(k)) * rng.uniform(0.96, 1.03)
        r, x = 9.6, -34 - 22 * math.cos(k * 0.52)
        broken = rng.random() < 0.1
        lean = rng.uniform(8, 16) * (1 if k > 0 else -1) if broken else 0
        top = high * (0.6 if broken else 1)
        pipe = shapes.lathe([(3, 0), (r, 26), (r + 0.9, 27), (r + 0.9, 31), (r, 32), (r, top - 11), (r + 1.4, top - 10), (r + 1.4, top - 5), (r, top - 4), (r, top), (r * 0.74, top), (r * 0.7, top - 14)], 10)
        growth.turned(p, pipe, "gilded_relief", (x, y, base), (lean, 0, 0), (1.0, 0.98, 1.0) if k % 3 else (0.72, 0.7, 0.78), lambda z: 0.7 + 0.3 * min(1, z / 160))
        growth.turned(p, shapes.tube([(x - r - 0.5, y - 5, base + 44), (x - r - 1.5, y, base + 50), (x - r - 0.5, y + 5, base + 44)], [1.1] * 3, 5), "gilded_relief", tint=GILT)
        growth.cut(p, (3, 9, 15), "iron", (x - r + 0.5, y, base + 36), tint=(0.02, 0.015, 0.02))
    # Ribs close around it
    for side in (-1, 1):
        for k in range(4):
            path = [(-50 - k * 9, side * (386 + k * 8), 20 + k * 20), (-96, side * (400 - k * 26), 190 + k * 56), (-110, side * (300 - k * 42), 320 + k * 50), (-96, side * (190 - k * 40), 372 + k * 48)]
            line = growth.path(path, 5)
            growth.turned(p, shapes.tube(line, [growth.along([15, 12.5, 12, 10, 8, 2], i / (len(line) - 1)) * (1 + 0.07 * math.sin(i * 2.1 + k)) for i in range(len(line))], 10), "bone", tint=(0.5, 0.42, 0.37), smooth=True)
    # Two rows of keys, and who played them
    for z, x in ((92, -86), (106, -74)):
        p.add(shapes.box(26, 150, 5, 0.1), "bone", (x, 0, z), tint=(0.9, 0.84, 0.76))
    deadkit.lay(p, {"head": (-96, 6, 128), "neck": (-106, 2, 116), "hip": (-150, 0, 62), "elbowL": (-96, -40, 96), "elbowR": (-98, 42, 100), "handL": (-72, -48, 110), "handR": (-70, 34, 112), "kneeL": (-110, -16, 56), "kneeR": (-110, 18, 56), "footL": (-112, -18, 14), "footR": (-114, 22, 14)}, 2, deadkit.NEAR, (0.34, 0.3, 0.36), yaw=180, grip=20, bow=-10)
    growth.cut(p, (50, 150, 12), "wood_planks", (-152, 0, 48), tint=PEW)
    for y in (-60, 60):
        growth.cut(p, (40, 10, 44), "wood_planks", (-152, y, 22), tint=PEW)
    for side in (-1, 1):
        wax_pool(p, rng, (-30, side * 90, 184), 8, 18)
        wax_pool(p, rng, (-40, side * 350, 140), 9, 20)
    return p


# The crypt

def _lying(z, yaw=0.0, arms="crossed"):
    joints = {"head": (74, 0, z + 12), "neck": (57, 0, z + 10), "hip": (-2, 0, z + 10), "elbowL": (30, -26, z + 9), "elbowR": (30, 26, z + 9), "handL": (26, -3, z + 24), "handR": (18, 3, z + 24),
              "kneeL": (-44, -9, z + 9), "kneeR": (-44, 9, z + 9), "footL": (-84, -9, z + 10), "footR": (-84, 9, z + 10)}
    return {k: shapes.rotate(v, (0, 0, yaw)) for k, v in joints.items()}


def sarcophagus(seed, state="shut"):
    """A knight of stone lies on the lid. In the open ones lies another, who is not. Long side across the screen."""
    p, rng = Part(f"Sarcophagus{state.title()}{seed}"), random.Random(seed + 3600)
    growth.cut(p, (132, 252, 18), "wall_trim", (0, 0, 9))
    growth.cut(p, (100, 220, 58), "wall_trim", (0, 0, 46), tint=(0.82, 0.78, 0.86))
    for side in (-1, 1):
        p.add(shapes.box(6, 200, 40, 0.05), "gilded_relief", (side * 51, 0, 46), shift=(0, 0), tint=GILT)
        p.add(shapes.box(80, 6, 40, 0.05), "gilded_relief", (0, side * 111, 46), shift=(0, 0), tint=GILT)
        for s in (-1, 1):
            growth.turned(p, shapes.cylinder(9, 62, 9, 10), "altar_marble", (side * 50, s * 108, 16), tint=(1.5, 1.35, 1.5))
    first = len(p.faces)
    lid = Part("Lid")
    growth.cut(lid, (118, 238, 16), "altar_marble", (0, 0, 8), tint=(1.35, 1.25, 1.35))
    slab = len(lid.faces)
    deadkit.lay(lid, _lying(16, 90), 3, deadkit.HEAP, droop=0)
    # A pillow, and the sword that he holds
    growth.lump(lid, (0, 78, 19), (30, 17, 7), growth.own_rng((seed, 0, 0), (1,)), "wall_trim", rough=0.05)
    growth.cut(lid, (7, 96, 3), "wall_trim", (0, -14, 42))
    growth.cut(lid, (30, 6, 5), "wall_trim", (0, 30, 42))
    restone(lid, slab)
    if state == "open":
        p.add(shapes.box(78, 198, 2, 0.0), "iron", (0, 0, 75), tint=(0.03, 0.02, 0.03))
        pool(p, (0, 0), 44, rng, 77, "altar_blood", 0.16, 14)
        deadkit.lay(p, {"head": (-58, 46, 96), "neck": (-46, 38, 88), "hip": (-4, 0, 76), "elbowL": (-70, 12, 70), "elbowR": (-44, 72, 76), "handL": (-84, 8, 42), "handR": (-72, 92, 58), "kneeL": (14, -36, 78), "kneeR": (26, -26, 78), "footL": (16, -74, 74), "footR": (28, -66, 74)}, 1, deadkit.NEAR, (0.56, 0.5, 0.5), droop=40)
        kit_at, turn = (84, -22, 26), (0, 36, 8)
        lid.verts[:] = [tuple(a + b for a, b in zip(kit_at, shapes.rotate(v, turn))) for v in lid.verts]
    else:
        lid.verts[:] = [(x, y, z + 75) for x, y, z in lid.verts]
    forest.merge(p, lid)
    wax_pool(p, rng, (-60, -96 if seed % 2 else 92, 18), 6, 15)
    return p


def bone_pillar(seed, height=400, broken=False):
    """A pillar of skulls, with real ones around its foot."""
    p, rng = Part(f"BonePillar{'Broken' if broken else ''}{seed}"), random.Random(seed + 3650)
    growth.turned(p, shapes.cylinder(66, 24, 62, 15, 0.2), "wall_trim")
    drum(p, (0, 0), (50, 44), 24, height, 14, "bone_wall", 330 * (1 if seed % 2 else 0.94), dark=0.55, top="bone_wall" if broken else None)
    if not broken:
        growth.turned(p, shapes.cylinder(58, 20, 66, 15, 0.2), "wall_trim", (0, 0, height))
        drum(p, (0, 0), (60, 84), height + 20, height + 90, 14, "bone_wall")
    for k in range(7):
        a = math.tau * k / 7 + rng.uniform(-0.2, 0.2)
        skull(p, (math.cos(a) * 62, math.sin(a) * 62, 20), 1.1, rng.uniform(-60, 60), rng.uniform(-14, 14), small=True, tint=OLD_BONE)
    # Rows of real ones look out of the wall, so that its outline is made of them
    own = random.Random(seed + 3655)
    for share in ((0.3, 0.56, 0.84) if not broken else (0.5, 0.98)):
        z = 24 + (height - 24) * share
        for k in range(11):
            a = math.tau * (k + 0.5 * (share > 0.5)) / 11
            r = 50 - 6 * share - 6
            if own.random() > 0.08:
                skull(p, (math.cos(a) * r, math.sin(a) * r, z - 12 + own.uniform(-2, 2)), own.uniform(1.0, 1.15), math.degrees(a) + 180 + own.uniform(-9, 9), own.uniform(-6, 8), own.uniform(-10, 10), True, OLD_BONE)
    return p


def skull_heap(seed, size=1.0, lit=True):
    """Swept together, and somebody put candles on top."""
    p, rng = Part(f"SkullHeap{seed}"), random.Random(seed + 3700)
    drum(p, (0, 0), (74 * size, 30 * size), 0, 52 * size, 11, "bone_wall", 250, dark=0.5)
    drum(p, (0, 0), (30 * size, 1), 52 * size, 62 * size, 11, "bone_wall", 250, dark=0.9)
    for k in range(26):
        t = rng.random() ** 1.3
        a, r, z = k * 2.4, (80 - 52 * t) * size, 54 * t * size
        yaw, lean, big, roll = rng.uniform(-70, 70), rng.uniform(-25, 25), rng.uniform(1.0, 1.25), rng.uniform(-20, 20)
        skull(p, (math.cos(a) * r, math.sin(a) * r, z - 2), big, yaw, lean, roll, True, OLD_BONE)
    own = random.Random(seed + 3705)
    for k in range(9):
        a, r = own.uniform(0, math.tau), own.uniform(50, 86) * size
        kit.bone_stick(p, (math.cos(a) * r, math.sin(a) * r, 5 + (86 * size - r) * 0.5), own.uniform(34, 50), (own.uniform(66, 88), 0, own.uniform(0, 360)))
    if lit:
        wax_pool(p, rng, (0, 0, 60 * size), 9, 20)
    return p


def niche(part, at, width, height, rng, kind=0, yaw=0.0):
    """A hollow in a wall of bones, and who stands in it."""
    off = lambda a, b, c: tuple(p + q for p, q in zip(at, shapes.rotate((a, b, c), (0, 0, yaw))))
    look = shapes.rotate((-1, 0, 0), (0, 0, yaw))
    ring = [(-width / 2, 0), (width / 2, 0)] + [(math.cos(a) * width / 2, height - width / 2 + math.sin(a) * width / 2) for a in (math.pi * k / 8 for k in range(9))]
    facing(part, [off(-3, y, z) for y, z in ring[:1] + ring[1:]], [(0, 0)] * len(ring), "iron", look, [(0.035, 0.022, 0.03)] * len(ring))
    for side in (-1, 1):
        for k in range(3):
            high = (height - width / 2) / 3
            growth.cut(part, (26, 22, high - 2), "wall_trim", off(-9, side * (width / 2 + 6), high * (k + 0.5)), (0, 0, yaw))
    for k in range(7):
        a = math.pi * (k + 0.5) / 7
        growth.cut(part, (26, math.pi * (width / 2 + 8) / 7, 24), "wall_trim", off(-9, math.cos(a) * (width / 2 + 8), height - width / 2 + math.sin(a) * (width / 2 + 8)), (math.degrees(a) - 90, 0, yaw))
    who = Part("Who")
    if kind == 0:
        deadkit.lay(who, {"head": (-16, 3, 160), "neck": (-12, 0, 147), "hip": (-8, 0, 90), "elbowL": (-18, -22, 118), "elbowR": (-18, 22, 118), "handL": (-32, -4, 126), "handR": (-32, 5, 122), "kneeL": (-12, -10, 48), "kneeR": (-12, 11, 48), "footL": (-10, -12, 8), "footR": (-10, 13, 8)}, 2, deadkit.HEAP, (0.42, 0.34, 0.36), yaw=rng.uniform(-20, 20), lean=-16)
    else:
        forest.corpse_into(who, (4, 0, 4), rng, 0, seat=True, kind=2, lod=deadkit.HEAP, cloth=(0.42, 0.3, 0.32))
    forest.merge(part, who, off(0, 0, 0), yaw)
    wax_pool(part, rng, off(-26, rng.choice((-1, 1)) * width * 0.32, 0), 5, 12)


# The sanctum

def altar():
    """Three steps of black marble, a table that kneeling dead carry, and the last offering. What leaves it runs down to the floor."""
    p, rng = Part("Altar"), random.Random(3750)
    for k, (dx, dy) in enumerate(((300, 620), (236, 530), (176, 444))):
        p.add(shapes.box(dx, dy, 20, 0.14), "altar_marble", (18 * k, 0, 10 + k * 20), tint=(1.5, 1.36, 1.5), shift=(0, 0))
        p.add(shapes.box(6, dy - 8, 7, 0.1), "gilded_relief", (18 * k - dx / 2 - 1, 0, 13 + k * 20), shift=(0, 0), tint=GILT)
    growth.cut(p, (96, 300, 74), "altar_marble", (36, 0, 97), tint=(1.3, 1.16, 1.3))
    p.add(shapes.box(8, 250, 58, 0.06), "gilded_relief", (-14, 0, 98), shift=(0, 0), tint=(1.35, 1.2, 1.0))
    p.add(shapes.box(132, 372, 22, 0.14), "altar_marble", (34, 0, 145), tint=(1.7, 1.45, 1.6), shift=(0.2, 0))
    p.add(shapes.box(138, 378, 7, 0.1), "gilded_relief", (34, 0, 136), shift=(0, 0), tint=GILT)
    for side in (-1, 1):
        # They have carried it since it was built
        first = len(p.faces)
        deadkit.lay(p, {"head": (-36, side * 148, 112), "neck": (-26, side * 146, 104), "hip": (-2, side * 146, 72), "elbowL": (-32, side * 146 - 34, 116), "elbowR": (-32, side * 146 + 34, 116), "handL": (-26, side * 146 - 20, 136), "handR": (-26, side * 146 + 20, 136),
                        "kneeL": (-44, side * 146 - 12, 68), "kneeR": (-44, side * 146 + 12, 68), "footL": (-4, side * 146 - 12, 64), "footR": (-4, side * 146 + 12, 64)}, 2, deadkit.NEAR, droop=60, lean=-20)
        restone(p, first, tint=(1.0, 0.9, 0.95))
        q = Part("Stand")
        forest.merge(q, candelabrum(1, 190))
        forest.merge(p, q, (20, side * 222, 60))
        wax_pool(p, rng, (66, side * 148, 156), 9, 26)
        wax_pool(p, rng, (-82, side * 172, 40), 9, 24)
    deadkit.lay(p, {k: (v[0] + 30, v[1], v[2]) for k, v in {**_lying(155, 90), "handL": (-52, 40, 128), "elbowL": (-36, 42, 158), "head": (-8, 76, 164), "handR": (40, 20, 160), "footL": (-46, -84, 140)}.items()}, 0, deadkit.NEAR, (0.86, 0.82, 0.84), droop=30, yaw=-30)
    deadkit.piece(p, "lying", (20, 14, 166), deadkit.spin(60), 1.2)
    beam(p, (28, 18, 158), (22, 14, 232), 7, (0.9, 0.8, 0.7), "gilded_relief", 0.4)
    beam(p, (24, -4, 212), (24, 34, 212), 6, GILT, "gilded_relief")
    fall(p, (-34, -84, 156), 54, 98, rng, 24, 0.5)
    for k, (z, x, w) in enumerate(((61.5, -58, 76), (41.5, -84, 92), (21.5, -128, 110))):
        strip(p, [(x + 40, -84), (x - 12, -84 + 6 * k)], w, "altar_blood", z)
        fall(p, (x - 10 - 2 * k, -84 + 6 * k, z), w, 20, rng, 10, 0.1, 2)
    return p


def loom(width=620, height=560):
    """Black timber as high as a house, strung with what she has drawn. Out of the finished half press the faces it was made from."""
    p, rng, half = Part("Loom"), random.Random(3800), width / 2
    for side in (-1, 1):
        beam(p, (0, side * half, -10), (0, side * half, height), 46, (0.9, 0.8, 0.8), "scorched_wood")
        beam(p, (70, side * half, 0), (4, side * half, 210), 26, (0.9, 0.8, 0.8), "scorched_wood")
        for z in (70, 250, height - 40):
            p.add(shapes.box(56, 56, 22, 0.1), "gilded_relief", (0, side * half, z), shift=(0, 0), tint=GILT)
        # Each post ends in a great hooked bone
        path = [(0, side * half, height - 10), (-10, side * (half + 46), height + 60), (-30, side * (half + 40), height + 140), (-60, side * (half - 20), height + 190)]
        growth.turned(p, shapes.tube(path, [22, 19, 13, 2], 11), "bone", tint=(0.74, 0.64, 0.58), smooth=True)
        for k in range(4):
            deadkit.head(p, 2 if k % 2 else 1, (-26, side * (half - 8 + 16 * (k % 2)), 104 + k * 34), rng.uniform(-30, 30), 0, 1.2, lod=deadkit.HEAP)
    for z, r in ((height - 62, 25), (96, 21)):
        roll = shapes.cylinder(r, width - 50, r, 12, 0.05)
        p.add(roll, "woven_blood" if z < 200 else "scorched_wood", (0, half - 25, z), (90, 0, 0), smooth=True)
    cloth_top, lines = 292, 46
    for k in range(lines):
        y = -half + 44 + (width - 88) * k / (lines - 1)
        growth.turned(p, shapes.tube([(-16, y, 250), (-20 - 4 * (k % 2), y, height - 60)], [1.5, 1.5], 7), THREAD)
    for z in (380, 412):
        beam(p, (-18, -half + 20, z), (-18, half - 20, z), 9, (1, 0.9, 0.9), "scorched_wood")
    # The cloth, still wet
    nx, nz, faces = 22, 9, [(-180, 170), (-62, 226), (44, 160), (150, 220), (222, 150), (-240, 236)]
    def at(i, k):
        y, z = -half + 42 + (width - 84) * i / nx, 96 + (cloth_top - 96) * k / nz - (16 * math.sin(i * 1.9) * (k == nz))
        bulge = sum(13 * math.exp(-((y - a) ** 2 + (z - b) ** 2) / 1100) for a, b in faces)
        return (-22 - bulge - 5 * math.sin(i * 0.9 + k * 0.4), y, z)
    for i in range(nx):
        for k in range(nz):
            quad = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
            light = 0.95 + 0.25 * math.sin(i * 0.9 + k * 0.4)
            facing(p, quad, [(q[1] / 130, q[2] / 130) for q in quad], "woven_blood", (-1, 0, 0.2), [(light * 1.2,) * 3] * 4, True)
    for y, z in faces:
        first = len(p.faces)
        deadkit.head(p, rng.randrange(2), (-22, y, z - 18), rng.uniform(-16, 16), rng.uniform(0, 24), 1.5, rng.uniform(-14, 14), deadkit.HEAP)
        restone(p, first, "woven_blood", (1.35, 1.15, 1.15), 90)
    for k in range(9):
        y = -half + 60 + (width - 120) * k / 8
        growth.turned(p, shapes.tube([(-24, y, 100), (-40, y + rng.uniform(-8, 8), 46), (-60 - rng.uniform(0, 60), y + rng.uniform(-20, 20), 3)], [1.8, 1.5, 1.2], 7), THREAD)
    return p


def sleeper(at, anchors, threads):
    """Seraphine, the Blood Weaver, asleep. She kneels in a gown that she has woven onto herself and never finished. Her arms are held up
    by the threads that come out of her wrists, her head has sunk, and the needles of her trade stand around it like a saint's rays.

    at is her place on the floor. anchors are places high up on the loom, threads places on the floor, where her blood is tied to.
    The game takes all this away when she wakes, and with it the threads: she has torn them off.
    """
    p, rng, s = Part("SleepingWeaver"), random.Random(3850), 2.35
    body = Part("Body")
    deadkit.lay(body, {"hip": (4, 0, 50), "neck": (-2, 0, 108), "head": (-15, 2, 119), "elbowL": (-8, -43, 118), "elbowR": (-8, 43, 120), "handL": (-14, -62, 146), "handR": (-14, 62, 149),
                       "kneeL": (-34, -14, 12), "kneeR": (-34, 14, 12), "footL": (20, -14, 8), "footR": (20, 14, 8)}, 0, deadkit.NEAR, (0.92, 0.84, 0.86), lost=("legs",), lean=-34, yaw=8, droop=50)
    move = lambda q: (at[0] + q[0] * s, at[1] + q[1] * s, q[2] * s)
    body.verts[:] = [move(v) for v in body.verts]
    forest.merge(p, body)
    x0, y0 = at
    ring = lambda z, rx, ry, x, deep: (z * s, rx * s, ry * s, x0 + x * s, y0, deep * s)
    # The gown lies around her like a pool
    gown(p, [ring(0.6, 104, 112, -8, 13), ring(3, 82, 88, -6, 11), ring(9, 60, 64, -5, 8), ring(22, 42, 44, -4, 5.5), ring(40, 27, 29, 0, 3.4), ring(56, 16.5, 20, 2, 1.8), ring(70, 15, 19, 1, 1.0), ring(86, 16.5, 22, 0, 0.9)], "woven_blood", 13, 64, (1.2, 1.0, 1.05), 150, 5)
    growth.turned(p, shapes.lathe([(17.5 * s, 55 * s), (20 * s, 57 * s), (20 * s, 62 * s), (17.5 * s, 64 * s)], 18), "gilded_relief", (x0 + 2 * s, y0, 0), tint=(1.4, 1.25, 1.05))
    # A mantle of finished cloth over her shoulders, and the veil
    gown(p, [ring(4, 46, 74, 34, 7), ring(30, 24, 47, 24, 4), ring(74, 13, 29, 12, 2), ring(103, 10, 23, 6, 1.2), ring(109, 6, 11, 2, 0.5)], "woven_blood", 7, 26, (0.8, 0.72, 0.82), 110, 9, (-84, 84))
    gown(p, [ring(88, 12, 19, 7, 1.6), ring(106, 10, 13, 0, 1), ring(120, 9.4, 10, -9, 0.5), ring(129, 6, 6.5, -12, 0.3), ring(131.5, 0.5, 0.5, -12, 0)], "woven_blood", 6, 22, (1.9, 1.7, 1.75), 60, 3, (-112, 112))
    # Needles of bone in a gilded ring, seen from the front
    hx, hz = x0 + 2 * s, 126 * s
    halo = [(hx, y0 + math.cos(math.tau * k / 22) * 19 * s, hz + math.sin(math.tau * k / 22) * 19 * s) for k in range(23)]
    growth.turned(p, shapes.tube(halo, [1.3 * s] * 23, 7), "gilded_relief", tint=(1.5, 1.3, 1.05))
    for k in range(17):
        a = math.radians(-34 + 248 * k / 16)
        far = (43 if k % 2 else 32) + 6 * math.sin(a)
        growth.turned(p, shapes.tube([(hx, y0 + math.cos(a) * 15 * s, hz + math.sin(a) * 15 * s), (hx + 2, y0 + math.cos(a) * far * s * 0.8, hz + math.sin(a) * far * s * 0.8), (hx + 4, y0 + math.cos(a) * far * s, hz + math.sin(a) * far * s)], [1.5 * s, 1.0 * s, 0.1], 7), "bone", tint=(1.25, 1.1, 0.95), smooth=True)
    # What holds her
    for i, side in enumerate((-1, 1)):
        wrist = move((-13, side * 60, 142))
        growth.turned(p, shapes.tube([tuple(a + b for a, b in zip(wrist, (math.cos(t) * 10, math.sin(t) * 10, k * 2.2 - 14))) for k, t in enumerate(j * 0.9 for j in range(15))], [1.8] * 15, 7), THREAD)
        mine = [a for a in anchors if (a[1] - y0) * side > 0]
        for k, a in enumerate(mine):
            b = tuple(c + rng.uniform(-5, 5) for c in wrist)
            middle = tuple((u + v) / 2 - (10 + 5 * k if j == 2 else 0) for j, (u, v) in enumerate(zip(a, b)))
            growth.turned(p, shapes.tube([a, middle, b], [1.5, 1.5, 1.5], 7), THREAD)
    for k, (x, y) in enumerate(threads):
        a = math.atan2(y - y0, x - x0)
        start = (x0 + math.cos(a) * 150, y0 + math.sin(a) * 160, 26)
        growth.turned(p, shapes.tube([start, ((start[0] + x) / 2, (start[1] + y) / 2, 9), (x, y, 5)], [3.2, 2.4, 1.8], 7), THREAD)
    # Spindles lie in her lap and around her
    for k in range(7):
        a, r = math.radians(118 + k * 21), rng.uniform(96, 128) * s
        at3 = (x0 + math.cos(a) * r, y0 + math.sin(a) * r, 7)
        growth.turned(p, shapes.lathe([(0, -26), (3, -22), (9, -12), (9, 12), (3, 22), (0, 26)], 10), "woven_blood", at3, (90, 0, rng.uniform(0, 180)), tint=(1.6, 1.3, 1.3), smooth=True)
        growth.turned(p, shapes.tube([(at3[0], at3[1], 8), (at3[0] - 20, at3[1] + rng.uniform(-30, 30), 6)], [1.4, 1.2], 7), THREAD)
    return p
