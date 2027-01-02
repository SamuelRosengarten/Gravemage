"""Fine models for what grows and lies in the land, in plain Python (no bpy): bark, roots, boughs, crowns, cut stone, caps.

kit.py and kit_forest.py build their trees and stones with it. Centimetres, Z up. Surfaces share their corners, so that they are
shaded round; corners are split where two faces meet at more than `sharp` degrees, which keeps cuts and planks crisp.
Colours of corners are brightnesses from 0 to 1 that multiply the painting.
"""

import math
import random

import kit
import rpg_mesh as shapes

kit.TILE.update({"pine_bough": 128})

GOLDEN = math.pi * (3 - math.sqrt(5))
MOSS = (0.95, 0.95, 0.7)


def mix(a, b, t):
    return a + (b - a) * t


def clamp(t, low=0.0, high=1.0):
    return max(low, min(high, t))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def noise(rng, size, layers=4):
    """A soft noise of places, about -1 to 1, whose lumps are about `size` wide."""
    waves = []
    for i in range(layers):
        way = shapes._normal((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        pace = math.tau / (size * 2) * rng.uniform(0.7, 1.5) * (1 if i < layers / 2 else 1.9)
        waves.append((way[0] * pace, way[1] * pace, way[2] * pace, rng.uniform(0, math.tau), 1.0 if i < layers / 2 else 0.55))
    total = sum(w[4] for w in waves) * 0.72
    return lambda p: sum(w * math.sin(a * p[0] + b * p[1] + c * p[2] + d) for a, b, c, d, w in waves) / total


def path(points, steps):
    """A smooth curve through the points, in `steps` equal parts of each stretch."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [tuple(points[-1])]


def along(values, t):
    """Reads a list of numbers at t from 0 to 1."""
    x = clamp(t) * (len(values) - 1)
    i = min(len(values) - 2, int(x))
    return mix(values[i], values[i + 1], x - i)


def frames(points):
    """(forward, side, up) at every point, without a twist."""
    out, side = [], None
    for i in range(len(points)):
        forward = shapes._normal(shapes._sub(points[min(len(points) - 1, i + 1)], points[max(0, i - 1)]))
        if side is None:
            side = shapes._normal(shapes._cross((0.0, 1.0, 0.0) if abs(forward[1]) < 0.9 else (1.0, 0.0, 0.0), forward))
        else:
            dot = sum(a * b for a, b in zip(side, forward))
            side = shapes._normal(tuple(a - b * dot for a, b in zip(side, forward)))
        out.append((forward, side, shapes._cross(forward, side)))
    return out


def normal_of(points):
    n = [0.0, 0.0, 0.0]
    for i in range(1, len(points) - 1):
        c = shapes._cross(shapes._sub(points[i], points[0]), shapes._sub(points[i + 1], points[0]))
        n = [a + b for a, b in zip(n, c)]
    return shapes._normal(n)


def put(part, verts, faces, material, uvs=None, colours=None, sharp=None, tint=(1, 1, 1), size=None, shift=None, rng=random):
    """Adds a surface. uvs: for every face its corners, or None to lay the painting on from the nearest side. colours: one per vertex."""
    if sharp is not None:
        verts, faces, origin = split(verts, faces, sharp)
        colours = [colours[i] for i in origin] if colours else None
    size = size or kit.TILE.get(material, 200)
    shift = shift or (None if uvs else (rng.random(), rng.random()))
    start = len(part.verts)
    part.verts.extend(verts)
    for k, face in enumerate(faces):
        if uvs:
            uv = uvs[k]
        else:
            a, b = ((1, 2), (0, 2), (0, 1))[kit._main_axis([verts[i] for i in face])]
            uv = [(verts[i][a] / size + shift[0], verts[i][b] / size + shift[1]) for i in face]
        part.faces.append(tuple(i + start for i in face))
        part.uvs.append(uv)
        part.colors.append([tuple(t * c for t, c in zip(tint, colours[i])) if isinstance(colours[i], tuple) else tuple(t * colours[i] for t in tint) for i in face] if colours else [tuple(tint)] * len(face))
        part.materials.append(material)
        part.smooth.append(True)


def split(verts, faces, angle):
    """Gives every corner between faces that meet at more than `angle` its own vertex, so that the edge stays crisp."""
    limit, normals, at, edges = math.cos(math.radians(angle)), [normal_of([verts[i] for i in f]) for f in faces], {}, {}
    for k, face in enumerate(faces):
        for i, v in enumerate(face):
            at.setdefault(v, []).append(k)
            w = face[(i + 1) % len(face)]
            edges.setdefault((min(v, w), max(v, w)), []).append(k)
    links = {}
    for (v, w), pair in edges.items():
        if len(pair) == 2 and sum(a * b for a, b in zip(normals[pair[0]], normals[pair[1]])) >= limit:
            links.setdefault(v, []).append(pair)
            links.setdefault(w, []).append(pair)
    out, origin, name = [], [], {}
    for v, around in at.items():
        group = {k: k for k in around}

        def find(k):
            while group[k] != k:
                k = group[k]
            return k

        for a, b in links.get(v, ()):
            group[find(a)] = find(b)
        for k in around:
            root = find(k)
            if (v, root) not in name:
                name[v, root] = len(out)
                out.append(verts[v])
                origin.append(v)
            name[v, k, "of"] = name[v, root]
    return out, [tuple(name[v, k, "of"] for v in face) for k, face in enumerate(faces)], origin


def moved(shape, at=(0, 0, 0), rot=(0, 0, 0)):
    return [tuple(a + b for a, b in zip(shapes.rotate(v, rot), at)) for v in shape[0]], shape[1]


def solid(part, shape, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), shade=None, sharp=38, rng=random, size=None):
    """Like Part.add, but round where the shape is round. shade(point) works before it is placed."""
    colours = [shade(v) for v in shape[0]] if shade else None
    size = size or kit.TILE.get(material, 200)
    shift = (rng.random(), rng.random())
    uvs = []
    for face in shape[1]:
        a, b = ((1, 2), (0, 2), (0, 1))[kit._main_axis([shape[0][i] for i in face])]
        uvs.append([(shape[0][i][a] / size + shift[0], shape[0][i][b] / size + shift[1]) for i in face])
    put(part, *moved(shape, at, rot), material, uvs, colours, sharp, tint)


# Wood

def bole(part, points, radii, sides=10, ridges=0.0, rng=random, material="bark_dead", tint=(1, 1, 1), shade=None, flare=None, knots=(), moss=0.0, moss_way=(-0.35, 0.2, 0.9), cap=True, size=None, waves=None):
    """A trunk, branch or root with ridges of bark. Returns the rings of its surface.

    radii are read evenly along the points. flare: (height, amount, angles) lets the foot run out into roots.
    knots: (t, angle, size) are swellings with a dark eye. moss from 0 to 1 covers what looks to moss_way.
    """
    size, count = size or kit.TILE.get(material, 200), len(points)
    bend = frames(points)
    length, far = 0.0, [0.0]
    for a, b in zip(points, points[1:]):
        length += math.dist(a, b)
        far.append(length)
    lumps, drift = noise(rng, max(radii) * 2.4), noise(rng, max(radii) * 5)
    waves = waves or max(2, round(sides / 3))
    turn = rng.uniform(0, math.tau)
    verts, colours, rings, outward = [], [], [], []
    for i, (point, (_, side, up)) in enumerate(zip(points, bend)):
        t, base, ring = far[i] / length, along(radii, far[i] / length), []
        for s in range(sides):
            a = math.tau * s / sides
            way = tuple(side[k] * math.cos(a) + up[k] * math.sin(a) for k in range(3))
            spot = tuple(point[k] + way[k] * base for k in range(3))
            # Ridges with narrow furrows between them, which wander around the trunk
            furrow = abs(math.sin(waves * a / 2 * 1.0 + turn + 1.3 * drift(spot))) ** 0.7
            r = base * (1 + ridges * (furrow - 0.6) + ridges * 0.7 * lumps(spot))
            dark = 1 - min(0.5, ridges * 3.2) * (1 - furrow)
            if flare and far[i] < flare[0]:
                down = (1 - far[i] / flare[0]) ** 2.2
                around = math.atan2(way[1], way[0])
                lobe = max(math.exp(-((math.remainder(around - q, math.tau)) / 0.3) ** 2) for q in flare[2])
                r += base * flare[1] * down * (0.25 + lobe)
                dark *= 1 - 0.45 * down * (1 - lobe)
            for where, q, wide in knots:
                off = math.hypot((t - where) * length, math.remainder(a - q, math.tau) * base) / wide
                if off < 2:
                    r += wide * 0.5 * math.exp(-off * off * 1.6) * (1 if off > 0.45 else 0.35)
                    dark *= 0.35 if off < 0.45 else 1
            ring.append(len(verts))
            verts.append(tuple(point[k] + way[k] * r for k in range(3)))
            outward.append(way)
            colours.append(dark * (shade(verts[-1]) if shade else 1.0))
        rings.append(ring)
    repeat = max(1, round(math.tau * max(radii) / size * 2)) / 2
    faces, uvs, begin = [], [], rng.random()
    for i in range(count - 1):
        for s in range(sides):
            n = (s + 1) % sides
            faces.append((rings[i][s], rings[i][n], rings[i + 1][n], rings[i + 1][s]))
            u0, u1, a, b = begin + repeat * s / sides, begin + repeat * (s + 1) / sides, far[i] / size, far[i + 1] / size
            uvs.append([(u0, a), (u1, a), (u1, b), (u0, b)])
    bark = len(faces)
    if cap and radii[-1] > 1.5:
        faces.append(tuple(rings[-1]))
        uvs.append([(verts[i][0] / size, verts[i][1] / size) for i in rings[-1]])
    put(part, verts, faces, material, uvs, colours, None, tint)
    if moss:
        lay_moss(part, verts, faces[:bark], outward, moss, moss_way, max(radii), rng)
    return [[verts[i] for i in ring] for ring in rings]


def lay_moss(part, verts, faces, outward, amount, way, scale, rng, thick=0.0, tint=MOSS):
    """A cushion over a surface. Where it is thinner than nothing it dives below, so that its edge is ragged."""
    patch, fine, way = noise(rng, max(14, scale * 1.6)), noise(rng, max(7, scale * 0.5)), shapes._normal(way)
    thick = thick or clamp(scale * 0.16, 1.2, 5)
    lift = [clamp((sum(a * b for a, b in zip(o, way)) - 1.0 + amount) * 2.2 + 0.9 * patch(v) + 0.4 * fine(v), -1, 1) * thick for v, o in zip(verts, outward)]
    index, top, colours, kept = {}, [], [], []
    for face in faces:
        if max(lift[i] for i in face) <= 0:
            continue
        for i in face:
            if i not in index:
                index[i] = len(top)
                top.append(tuple(c + o * lift[i] for c, o in zip(verts[i], outward[i])))
                colours.append(0.45 + 0.55 * clamp(lift[i] / thick))
        kept.append(tuple(index[i] for i in face))
    if kept:
        put(part, top, kept, "bark_leaves", None, colours, None, tint, 150, rng=rng)


def root(part, at, angle, reach, thick, rng, tint=(1, 1, 1), rise=0.0, sides=8, steps=3, fork=True, ridges=0.14, material="bark_dead"):
    """Leaves a trunk, crawls over the ground and dives into it."""
    points, a = [], angle
    for k in range(6):
        t = k / 5
        a += rng.uniform(-0.2, 0.2) * (k > 0)
        points.append((at[0] + math.cos(a) * reach * t, at[1] + math.sin(a) * reach * t, at[2] + rise * (1 - t) ** 3 + thick * (0.3 - 1.3 * t ** 2) + rng.uniform(0, thick * 0.5) * (0 < k < 5)))
    line = path(points, steps)
    bole(part, line, [thick * 1.1, thick * 0.74, thick * 0.52, thick * 0.34, thick * 0.12], sides, ridges, rng, material, tint, cap=False)
    if fork:
        k, side = rng.choice((2, 3)), rng.choice((-1, 1))
        root(part, (points[k][0], points[k][1], points[k][2] - thick * 0.25), a + side * rng.uniform(0.5, 0.9), reach * 0.45, thick * 0.5, rng, tint, 0, max(5, sides - 2), 2, False, ridges, material)


def stub(part, at, way, length, radius, rng, tint=(1, 1, 1), sides=8):
    """A branch that broke off: a few jagged splinters around pale wood."""
    way = shapes._normal(way)
    end = tuple(a + w * length for a, w in zip(at, way))
    rings = bole(part, path([at, tuple(mix(a, b, 0.5) + rng.uniform(-1, 1) for a, b in zip(at, end)), end], 2), [radius * 1.25, radius, radius * 0.92], sides, 0.12, rng, tint=tint, cap=False)
    splinter(part, rings[-1], way, radius, rng, 1.5, 0.4, tint)


def shelf(part, at, outward, size, tint, material="bone", sides=9, glow=None):
    """A bracket of fungus that grows out of a trunk, with rings on its top. glow is the material of its rim."""
    a0 = math.atan2(outward[1], outward[0])
    verts, colours, faces = [], [], []
    for k, (r, z, c) in enumerate(((0.0, 0.34, 0.5), (0.5, 0.3, 0.75), (0.86, 0.14, 0.6), (1.0, 0.0, 1.0), (0.8, -0.12, 0.7), (0.0, -0.3, 0.3))):
        for s in range(sides):
            a = a0 + math.pi * (s / (sides - 1) - 0.5) * 1.15
            wave = 1 + 0.08 * math.sin(s * 2.3 + size)
            verts.append((at[0] + math.cos(a) * r * size * wave - math.cos(a0) * size * 0.2, at[1] + math.sin(a) * r * size * wave - math.sin(a0) * size * 0.2, at[2] + z * size))
            colours.append(c)
    rim = []
    for k in range(5):
        for s in range(sides - 1):
            i = k * sides + s
            (rim if glow and k == 3 else faces).append((i + sides, i + sides + 1, i + 1, i))
    put(part, verts, faces, material, None, colours, 50, tint)
    if rim:
        put(part, verts, rim, glow, None, None, 50)


# Leaves

def bent_card(part, material, at, size, roll, lean, yaw, low, high, sag=0.22, cells=1, cell=0, aspect=1.0, rows=2, root=0.12):
    """A picture that grows from its lower edge at `at`, and whose tip bows over. Like kit_forest.spray, in `rows` stretches.

    Roll 0 grows up, 90 to the right. lean tips it away from the camera. low and high are its brightness at root and tip.
    """
    verts, colours, uvs, faces = [], [], [], []
    for j in range(rows + 1):
        t = j / rows
        z, back = size * (t - root), -sag * size * t * t
        for i, y in enumerate((-0.5, 0.5)):
            corner = (back, y * size * aspect, z)
            verts.append(tuple(a + b for a, b in zip(shapes.rotate(shapes.rotate(corner, (-roll, 0, 0)), (0, lean, yaw)), at)))
            colours.append(mix(low, high, t))
            uvs.append(((cell + i) / cells, t))
    for j in range(rows):
        faces.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1))
    put(part, verts, faces, material, [[uvs[i] for i in f] for f in faces], colours)


def clump(part, at, radius, rng, light=1.0, squash=0.62, sprays=14, size=1.08, mass=0.68, tint=(1, 1, 1)):
    """A cushion of a crown: shingles of leaves over a dark, lumpy heart. light is how much of the moon reaches it."""
    x, y, z = at
    lumps = noise(rng, radius * 0.8)
    verts, faces = shapes.ball(radius * mass, radius * mass * 1.05, radius * mass * squash, 11, 7)
    verts = [tuple(c * (1 + 0.24 * lumps(v)) for c in v) for v in verts]
    dark = [0.06 + 0.5 * light * clamp(0.45 + v[2] / (radius * squash * 1.4)) for v in verts]
    put(part, [(x + v[0], y + v[1], z + v[2]) for v in verts], faces, "leaves_red", None, dark, None, tint, 170, rng=rng)
    for i in range(sprays):
        # A sunflower seen from the camera: the middle comes towards it, the rim makes the outline
        r, a = math.sqrt((i + 0.6) / sprays), i * GOLDEN + rng.uniform(-0.3, 0.3)
        across, up = math.sin(a) * r, math.cos(a) * r
        front = math.sqrt(max(0.0, 1 - r * r))
        place = (x - radius * mass * front * 0.95, y + across * radius * 0.72, z + (up * 0.78 + front * 0.18) * radius * squash)
        roll = math.degrees(math.atan2(across, up + 0.35)) * (0.25 + 0.75 * r) + rng.uniform(-16, 16)
        bright = light * (0.45 + 0.55 * clamp(0.5 + 0.62 * up)) * rng.uniform(0.9, 1.06)
        bent_card(part, "leaf_spray", place, radius * size * rng.uniform(0.85, 1.15), roll, rng.uniform(8, 34) + 26 * max(0, up) * r, rng.uniform(-22, 22), 0.55 * bright, clamp(bright), 0.26)
    # A few behind, for the outline from the sides
    for side in (-1, 1):
        bent_card(part, "leaf_spray", (x + radius * 0.3, y + side * radius * 0.5, z + radius * squash * 0.3), radius * size, side * rng.uniform(30, 65), 30, side * rng.uniform(25, 50), 0.15 * light, 0.5 * light, 0.2)


def bough(part, at, angle, length, width, droop, light, rng, rows=4, sag=0.3, arch=0.12, cell=None):
    """A bough of needles that leaves a trunk, arches and hangs. Its sides droop like a roof."""
    verts, colours, uvs, faces = [], [], [], []
    c, s = math.cos(angle), math.sin(angle)
    cell, twist = rng.randrange(2) if cell is None else cell, rng.uniform(-0.25, 0.25)
    for j in range(rows + 1):
        t = j / rows
        out = length * (t - 0.1 * t * t)
        rise = length * arch * math.sin(math.pi * min(1, t * 1.05)) - droop * t ** 1.6 + length * 0.1 * max(0, t - 0.6) / 0.4
        for i, side in enumerate((-1, 0, 1)):
            off, low = side * width / 2, -abs(side) * width * sag * (0.5 + 0.5 * t) + side * twist * width * t
            verts.append((at[0] + c * out - s * off, at[1] + s * out + c * off, at[2] + rise + low))
            colours.append(light * (0.1 + 0.9 * smooth(t * 1.15) ** 1.3) * (0.9 if side else 1.0))
            uvs.append(((cell + 0.02 + 0.48 * (side + 1)) / 2, t))
    for j in range(rows):
        for i in range(2):
            k = 3 * j + i
            faces.append((k, k + 3, k + 4, k + 1))
    put(part, verts, faces, "pine_bough", [[uvs[i] for i in f] for f in faces], colours)


def pine(part, rng, height):
    """Layer upon layer of drooping boughs around a straight trunk with flaring roots."""
    wood = (0.62, 0.5, 0.48)
    lean = rng.uniform(-0.012, 0.012) * height
    spine = path([(0, 0, -14), (lean * 0.3, -lean * 0.2, height * 0.16), (lean, 0, height * 0.5), (lean * 0.6, lean * 0.4, height * 0.93)], 6)
    feet = [math.tau * (i + rng.uniform(-0.25, 0.25)) / 5 for i in range(5)]
    thick = height * 0.029
    bole(part, spine, [thick, thick * 0.86, thick * 0.62, thick * 0.34, 1.6], 12, 0.13, rng, tint=wood, shade=lambda q: 1.0 - 0.6 * smooth((q[2] / height - 0.1) / 0.2),
         flare=(height * 0.11, 0.75, feet), moss=0.35)
    for a in feet:
        root(part, (math.cos(a) * thick * 0.8, math.sin(a) * thick * 0.8, 0), a, height * rng.uniform(0.1, 0.17), thick * 0.42, rng, wood, thick * 0.9, 7, 2, False)
    for i in range(4):
        a, z = rng.uniform(0, math.tau), height * rng.uniform(0.07, 0.17)
        stub(part, (math.cos(a) * thick * 0.5, math.sin(a) * thick * 0.5, z), (math.cos(a), math.sin(a), rng.uniform(-0.1, 0.3)), rng.uniform(16, 34), 2.6, rng, wood, 5)
    reach_at = lambda f: (1 - f) ** 0.85 * height * 0.27 + 14
    # The dark inside
    core = [(0, height * 0.15)] + [(reach_at(f) * (0.42 if k % 2 else 0.3), height * (0.13 + 0.87 * f) + (0 if k % 2 else 12)) for k, f in enumerate([i / 9 * 0.86 for i in range(10)])] + [(0, height * 0.95)]
    solid(part, shapes.lathe(core, 9), "bark_leaves", tint=(0.2, 0.22, 0.24), sharp=None, rng=rng)
    z, tier = height * 0.13, 0
    while z < height * 0.95:
        f = (z / height - 0.13) / 0.87
        reach = reach_at(f)
        count = max(5, round(9.4 * (1 - f * 0.5)))
        light = 0.62 + 0.38 * f
        for i in range(count):
            a = math.tau * (i + 0.5 * (tier % 2)) / count + rng.uniform(-0.2, 0.2)
            r = reach * rng.uniform(0.84, 1.16)
            start = (math.cos(a) * 3, math.sin(a) * 3, z + reach * 0.2 + rng.uniform(-6, 6))
            droop = min(r * rng.uniform(0.42, 0.6), start[2] - 16)  # The foot of the trunk stays free
            # Below hang the shaded twigs, on top lies the bough, and a young one stands on it
            for side in (-1, 1):
                bough(part, (start[0] + math.cos(a) * r * 0.2, start[1] + math.sin(a) * r * 0.2, start[2] - r * 0.02), a + side * rng.uniform(0.35, 0.6), r * 0.76, r * 0.42, min(r * 0.56, start[2] - 14), light * 0.5, rng, 3, 0.3, 0.05)
            bough(part, start, a, r * 1.06, r * 0.56, droop, light * rng.uniform(0.9, 1.0), rng, 4)
            if i % 2 == tier % 2:
                bough(part, (start[0], start[1], start[2] + 6), a + rng.uniform(-0.3, 0.3), r * 0.55, r * 0.34, r * 0.16, min(1, light * 1.12), rng, 2, 0.2, 0.1)
        z += reach * 0.31 + 13
        tier += 1
    tip = spine[-1]
    for i in range(4):
        bough(part, (tip[0], tip[1], tip[2] - 16), math.tau * i / 4 + 0.4, 30, 20, 12, 1.0, rng, 2, 0.2, 0.3)
    for turn in (0, 60, 120):
        bent_card(part, "pine_bough", (tip[0], tip[1], tip[2] - 22), height * 0.1, 0, 0, turn, 0.6, 1.0, 0.0, 2, turn // 60 % 2, 0.5, 1, 0.0)


# Stone

def cut_stone(rng, sx, sy, sz, planes=9, sides=22, rings=13, rough=0.05, extra=(), flat=0.0):
    """A boulder that frost and time have cut into planes. extra: (normal, distance) cuts of your own, in units of its size."""
    lumps, fine = noise(rng, 1.1), noise(rng, 0.34)
    cuts = list(extra)
    for i in range(planes):
        z = mix(-0.35, 0.95, (i + 0.5) / planes)
        a = i * GOLDEN + rng.uniform(-0.5, 0.5)
        flatness = math.sqrt(1 - z * z)
        cuts.append(((math.cos(a) * flatness, math.sin(a) * flatness, z), rng.uniform(0.66, 0.86)))
    verts, faces = shapes.ball(1, 1, 1, sides, rings)
    out = []
    for v in verts:
        p = tuple(c * (1.05 + 0.1 * lumps(v)) for c in v)
        for _ in range(2):
            for n, far in cuts:
                over = sum(a * b for a, b in zip(p, n)) - far
                if over > 0:
                    p = tuple(a - b * over for a, b in zip(p, n))
        q = 1 + rough * fine(p)
        out.append((p[0] * q * sx, p[1] * q * sy, p[2] * q * sz))
    return out, faces


def boulder(part, rng, at, size, moss=0.5, tint=(1, 1, 1), crack=True, sides=22, rings=13, material="cliff_rock"):
    """One stone, or two halves of one that has split, with moss on its shoulders."""
    if material == "cliff_rock":
        import grove_kit  # It builds on this module
        grove_kit.stone(part, at, size, rng, moss * 0.55, tuple(0.88 * t for t in tint), None, (0, 0), 0.72, 0.0, 0.34, 2 if crack else 1)
        return
    sx, sy, sz = size
    turn = rng.uniform(0, math.tau)
    if crack:
        way = shapes._normal((math.cos(turn) * 0.55, math.sin(turn), rng.uniform(-0.25, 0.25)))
        seam = rng.uniform(0.1, 0.3)
        state = rng.getstate()
        halves = [((way, seam - 0.02),), ((tuple(-c for c in way), -seam - 0.02),)]
    else:
        halves = [()]
    for k, extra in enumerate(halves):
        if crack:
            rng.setstate(state)
        verts, faces = cut_stone(rng, sx, sy, sz, sides=sides, rings=rings, extra=extra)
        if k:
            verts = [(x * 0.97 + way[0] * 3, y * 0.97 + way[1] * 3, z * 0.93 - sz * 0.03) for x, y, z in verts]
        hollow = noise(rng, sx * 0.5)
        shade = lambda v: (0.42 + 0.58 * smooth((v[2] / sz + 0.55) / 1.1)) * (0.94 + 0.08 * hollow(v))
        colours = [shade(v) for v in verts]
        placed = [(x + at[0], y + at[1], z + at[2]) for x, y, z in verts]
        put(part, placed, faces, material, None, colours, 24, tint, rng=rng)
        if moss:
            outward = [[0.0, 0.0, 0.0] for _ in verts]
            for f in faces:
                n = normal_of([verts[i] for i in f])
                for i in f:
                    outward[i] = [a + b for a, b in zip(outward[i], n)]
            lay_moss(part, placed, faces, [shapes._normal(n) for n in outward], moss, (-0.15, 0.1, 1), sx * 0.45, rng, clamp(sx * 0.05, 1.5, 5))


# Broken wood

def splinter(part, rim, way, radius, rng, long=1.2, deep=0.6, tint=(1, 1, 1), lean=None):
    """Ends a log in jagged splinters around pale wood. lean(i) from 0 to 1 says where the long ones stand."""
    n, way = len(rim), shapes._normal(way)
    middle = tuple(sum(q[k] for q in rim) / n for k in range(3))
    tall = [radius * long * (rng.uniform(0.05, 0.5) + (rng.uniform(0.3, 1.0) * lean(i) if lean else rng.uniform(0, 0.6) * (i % 2))) for i in range(n)]
    tips = [tuple(c + w * h for c, w in zip(q, way)) for q, h in zip(rim, tall)]
    inner = [tuple(mix(c, m, 0.24) + w * (h * 0.72 - 1) for c, m, w in zip(q, middle, way)) for q, h in zip(rim, tall)]
    floor = [tuple(mix(c, m, 0.42) - w * radius * deep * rng.uniform(0.7, 1.1) for c, m, w in zip(q, middle, way)) for q in rim]
    heart = tuple(m - w * radius * deep * 1.1 for m, w in zip(middle, way))
    ring = lambda a, b: [(a * n + i, a * n + (i + 1) % n, b * n + (i + 1) % n, b * n + i) for i in range(n)]
    verts = list(rim) + tips + inner + floor + [heart]
    put(part, verts, ring(0, 1), "bark_dead", None, None, 40, tint, rng=rng)
    pale = [1.0] * (2 * n) + [0.85] * n + [0.3] * n + [0.16]
    put(part, verts, ring(1, 2) + ring(2, 3) + [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)], "wood_planks", None, pale, 40, tuple(0.9 * a * b for a, b in zip(tint, (1.0, 0.8, 0.68))), rng=rng)


def log_end(points):
    return shapes._sub(points[-1], points[-2]), shapes._sub(points[0], points[1])


def thorn(part, at, way, length, radius, rng, tint, sides=6):
    """A hooked spike, dark at its foot and pale at its tip."""
    way = shapes._normal(way)
    hook = shapes._normal((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1)))
    spots = [tuple(a + w * length * t + h * length * 0.2 * t * t for a, w, h in zip(at, way, hook)) for t in (-0.1, 0.18, 0.55, 1.0)]
    verts, faces = shapes.tube(spots, [radius * 1.5, radius, radius * 0.55, 0], sides)
    put(part, verts, faces, "bone", None, [0.42] * sides + [0.6] * sides + [0.95] * sides + [1.3], None, tint, rng=rng)


# Fungus

def cap(part, at, radius, rise, rng, tilt=(0, 0, 0), sides=16, tint=(0.025, 0.4, 0.32), gills=True, spots=5):
    """The head of a mushroom: a painted dome with a wavy rim. It glows from within, its gills, its rim and its spots most."""
    wave, turn = [1 + rng.uniform(-0.035, 0.035) for _ in range(sides)], rng.uniform(0, math.tau)
    rows = ((0.0, 1.0, 0.5), (0.28, 0.95, 0.62), (0.55, 0.78, 0.5), (0.78, 0.5, 0.66), (0.93, 0.2, 0.9), (1.0, 0.0, 1.5), (0.97, -0.09, 1.5))
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), at))
    verts, colours, faces = [place((0, 0, rise))], [rows[0][2]], []
    for r, z, light in rows[1:]:
        for s in range(sides):
            a = math.tau * s / sides
            verts.append(place((math.cos(a) * r * radius * wave[s], math.sin(a) * r * radius * wave[s], z * rise + (wave[s] - 1) * 2.2 * radius * r * r)))
            # Darker streaks run down from the crown
            colours.append(light * (0.84 + 0.16 * math.cos(a * round(sides / 3) + turn)))
    spot = lambda row, s: 1 + row * sides + s % sides
    for s in range(sides):
        faces.append((0, spot(0, s), spot(0, s + 1)))
        faces += [(spot(row, s), spot(row + 1, s), spot(row + 1, s + 1), spot(row, s + 1)) for row in range(len(rows) - 2)]
    put(part, verts, faces, "glow_cap", None, colours, None, tint, rng=rng)
    under, low = [], []
    for r, z in ((0.97, -0.09), (0.6, 0.02), (0.18, 0.1)):
        under += [place((math.cos(math.tau * s / sides) * r * radius * (wave[s] if r > 0.9 else 1), math.sin(math.tau * s / sides) * r * radius * (wave[s] if r > 0.9 else 1), z * rise)) for s in range(sides)]
    for row in range(2):
        low += [(row * sides + s, (row + 1) * sides + s, (row + 1) * sides + (s + 1) % sides, row * sides + (s + 1) % sides) for s in range(sides)]
    put(part, under, low, "fungus", None, None, None, (0.55, 0.6, 0.6), rng=rng)
    if gills:
        for s in range(sides * 2):
            a = math.tau * s / (sides * 2)
            c, d = math.cos(a), math.sin(a)
            blade = [place((c * r * radius, d * r * radius, z * rise)) for r, z in ((0.94, -0.1), (0.55, -0.2), (0.2, -0.06), (0.2, 0.1), (0.6, 0.04))]
            put(part, blade + blade, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)], "fungus", None, None, None, rng=rng)
    for i in range(spots):
        r, a = 0.16 + 0.62 * math.sqrt((i + 0.4) / spots), i * GOLDEN + turn + rng.uniform(-0.5, 0.5)
        z = along([1.0, 0.985, 0.93, 0.84, 0.72, 0.54, 0.3, 0.0], r)
        size = radius * rng.choice((0.045, 0.06, 0.08, 0.115))
        dome = shapes.lathe([(size, -size * 0.3), (size * 0.8, size * 0.2), (0, size * 0.36)], 9)
        q = place((math.cos(a) * r * radius, math.sin(a) * r * radius, z * rise))
        put(part, [tuple(a + b for a, b in zip(shapes.rotate(shapes.rotate(v, (-math.sin(a) * r * 55, math.cos(a) * r * 55, 0)), tilt), q)) for v in dome[0]], dome[1], "fungus", None, None, None, rng=rng)


# Worked wood and metal

def plank(part, size, at, rot=(0, 0, 0), rng=random, tint=(1, 1, 1), material="wood_planks", wear=1.0, steps=0, place=None, split_end=0.0, shade=None, shift=None):
    """A beam or board along its longest side, with worn edges, a little warp and uneven ends. place moves every finished point. shift: see Part.add."""
    long = max(range(3), key=lambda k: size[k])
    a, b = [k for k in range(3) if k != long]
    steps = steps or max(1, min(6, round(size[long] / 42)))
    thin = min(size[a], size[b])
    cut, warp = min(thin * 0.2, 2.6) * (0.6 + 0.4 * wear), min(thin * 0.07, 1.6) * wear
    ha, hb = size[a] / 2, size[b] / 2
    outline = ((-ha + cut, -hb), (ha - cut, -hb), (ha, -hb + cut), (ha, hb - cut), (ha - cut, hb), (-ha + cut, hb), (-ha, hb - cut), (-ha, -hb + cut))
    verts, colours = [], []
    for j in range(steps + 1):
        end, off = j in (0, steps), (rng.uniform(-warp, warp), rng.uniform(-warp, warp))
        for u, v in outline:
            q = [0.0] * 3
            q[a], q[b] = u * (0.97 if end else 1) + off[0] + rng.uniform(-warp, warp) * 0.6, v * (0.97 if end else 1) + off[1] + rng.uniform(-warp, warp) * 0.6
            q[long] = size[long] * (j / steps - 0.5) + (rng.uniform(-1, 1) * (1 + split_end * size[long] * 0.05) if end else 0)
            verts.append(tuple(q))
            colours.append((0.74 if end else 1.0) * (shade(q) if shade else 1.0))
    faces = [(8 * j + i, 8 * j + (i + 1) % 8, 8 * j + 8 + (i + 1) % 8, 8 * j + 8 + i) for j in range(steps) for i in range(8)]
    faces += [tuple(range(7, -1, -1)), tuple(range(8 * steps, 8 * steps + 8))]
    if (long, a, b) == (1, 0, 2):  # Its sides run the other way round
        faces = [f[::-1] for f in faces]
    tile, shift = kit.TILE.get(material, 200), shift or (rng.random(), rng.random())
    uvs = []
    for f in faces:
        main = kit._main_axis([verts[i] for i in f])
        # The grain of wood_planks runs up the painting
        u, v = (long, a if main != a else b) if main != long else (a, b)
        uvs.append([(verts[i][v] / tile + shift[0], verts[i][u] / tile + shift[1]) for i in f])
    done = moved((verts, faces), at, rot)[0]
    put(part, [place(q) for q in done] if place else done, faces, material, uvs, colours, 32, tint, rng=rng)


def nails(part, spots, rng, size=1.7, tint=(0.35, 0.33, 0.38), way=(0, 0, 0)):
    for at in spots:
        solid(part, shapes.lathe([(size, 0), (size * 0.8, size * 0.5), (0, size * 0.7)], 6), "iron", at, way, tint, sharp=None, rng=rng)


def round_wood(part, points, radii, sides, rng, tint=(1, 1, 1), material="wood_planks", ridges=0.05, cap=True, **more):
    """A pole. Like bole, but smoother and of worked wood."""
    return bole(part, points, radii, sides, ridges, rng, material, tint, cap=cap, **more)


def lashing(part, at, radius, rng, rot=(0, 0, 0), turns=3, thick=1.5, tint=(0.62, 0.52, 0.42), material="tent_cloth"):
    """Rope that is wound around a pole, around local Z."""
    for k in range(turns):
        z = (k - (turns - 1) / 2) * thick * 1.9
        ring = [(math.cos(math.tau * i / 10) * (radius + thick * 0.3), math.sin(math.tau * i / 10) * (radius + thick * 0.3), z + rng.uniform(-0.4, 0.4)) for i in range(10)]
        verts, faces = [], []
        for i, (x, y, h) in enumerate(ring):
            c, s = x / (radius + thick * 0.3), y / (radius + thick * 0.3)
            verts += [(x + c * thick * p, y + s * thick * p, h + q * thick) for p, q in ((1, 0), (0, 1), (-1, 0), (0, -1))]
            j = (i + 1) % 10
            faces += [(4 * i + a, 4 * j + a, 4 * j + (a + 1) % 4, 4 * i + (a + 1) % 4) for a in range(3)]
        solid(part, (verts, faces), material, at, rot, tint, sharp=None, rng=rng)


def small_stone(part, at, size, rng, material="cliff_rock", tint=(1, 1, 1), yaw=None, tilt=(0, 0), moss=0.0, sides=10, rings=7):
    if material == "cliff_rock":
        import grove_kit  # It builds on this module
        grove_kit.stone(part, at, size, rng, moss * 1.6, tuple(0.9 * t for t in tint), yaw, tilt, max(0.24, sides / 36), 0.35, 0.25, 0)
        return
    verts, faces = cut_stone(rng, *size, planes=7, sides=sides, rings=rings, rough=0.03)
    colours = [0.5 + 0.5 * smooth(v[2] / size[2] + 0.5) for v in verts]
    verts = moved((verts, faces), at, (*tilt, rng.uniform(0, 360) if yaw is None else yaw))[0]
    put(part, verts, faces, material, None, colours, 26, tint, rng=rng)
    if moss:
        lay_moss(part, verts, faces, [shapes._normal(shapes._sub(v, at)) for v in verts], moss, (-0.15, 0.1, 1), size[0] * 0.5, rng)


def ashlar(part, size, at, rot, rng, material="wall_trim", tint=(1, 1, 1), chips=2, shade=None):
    """A hewn block: cut edges, knocked corners and faces that are not quite flat."""
    verts, faces = shapes.box(*size, 0.13)
    less = min(size) * 0.03
    verts = [tuple(c + rng.uniform(-less, less) for c in v) for v in verts]
    for _ in range(chips):
        corner = [rng.choice((-1, 1)) for _ in range(3)]
        way = shapes._normal([c / s for c, s in zip(corner, size)])
        far = sum(abs(w) * s / 2 for w, s in zip(way, size)) * rng.uniform(0.84, 0.93)
        for i, v in enumerate(verts):
            over = sum(a * b for a, b in zip(v, way)) - far
            if over > 0:
                verts[i] = tuple(a - b * over for a, b in zip(v, way))
    tone = rng.uniform(0.86, 1.0)
    solid(part, (verts, faces), material, at, rot, tuple(c * tone for c in tint), shade, 30, rng)


def hewn(part, size, at, rot=(0, 0, 0), rng=random, material="wall_trim", tint=(1, 1, 1), wear=1.0, cell=17, chips=2, shade=None, place=None, sharp=30):
    """A thick block that was cut by hand: rounded, nicked edges, knocked corners and faces that swell a little. For stones that are seen alone."""
    half, edge = [s / 2 for s in size], min(size) * 0.13
    spots = []
    for h in half:
        inner = max(1, min(5, round((2 * h - 2 * edge) / cell)))
        spots.append([-h] + [mix(edge - h, h - edge, i / inner) for i in range(inner + 1)] + [h])
    nick, swell, index, verts, colours = noise(rng, max(size) * 0.16), noise(rng, max(size) * 0.45), {}, [], []
    planes = []
    for _ in range(chips):
        corner = [rng.choice((-1, 1)) for _ in range(3)]
        way = shapes._normal([c / s * rng.uniform(0.7, 1.4) for c, s in zip(corner, size)])
        planes.append((way, sum(abs(w) * h for w, h in zip(way, half)) * rng.uniform(0.8, 0.92)))

    def vertex(key):
        if key not in index:
            q = [spots[k][key[k]] for k in range(3)]
            ends = [k for k in range(3) if key[k] in (0, len(spots[k]) - 1)]
            bite = nick(q)
            for k in ends:
                sign = 1 if q[k] > 0 else -1
                q[k] += sign * (edge * 0.16 * swell(q) if len(ends) == 1 else -edge * (0.34 if len(ends) == 2 else 0.5) * (1 + wear * (0.25 + 0.9 * bite)))
            for way, far in planes:
                over = sum(a * b for a, b in zip(q, way)) - far
                if over > 0:
                    q = [a - b * over for a, b in zip(q, way)]
            index[key] = len(verts)
            verts.append(tuple(q))
            colours.append((1.0 if len(ends) == 1 else 1.1) * (0.96 + 0.05 * bite) * (shade(q) if shade else 1.0))
        return index[key]

    faces = []
    for k in range(3):
        u, v = (k + 1) % 3, (k + 2) % 3
        for side in (0, len(spots[k]) - 1):
            for i in range(len(spots[u]) - 1):
                for j in range(len(spots[v]) - 1):
                    face = []
                    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        key = [0, 0, 0]
                        key[k], key[u], key[v] = side, i + a, j + b
                        face.append(vertex(tuple(key)))
                    faces.append(tuple(face) if side else tuple(reversed(face)))
    tone, tile, shift = rng.uniform(0.88, 1.0), kit.TILE.get(material, 200), (rng.random(), rng.random())
    uvs = []
    for f in faces:
        a, b = ((1, 2), (0, 2), (0, 1))[kit._main_axis([verts[i] for i in f])]
        uvs.append([(verts[i][a] / tile + shift[0], verts[i][b] / tile + shift[1]) for i in f])
    done = moved((verts, faces), at, rot)[0]
    put(part, [place(q) for q in done] if place else done, faces, material, uvs, colours, sharp, tuple(c * tone for c in tint), rng=rng)


def broken_stone(part, size, at, rot, rng, material="wall_trim", tint=(1, 1, 1), sides=11, rings=8):
    """What came off a wall: a block that lost most of its corners."""
    box = [((s, 0, 0), rng.uniform(0.6, 0.72)) for s in (-1, 1)] + [((0, s, 0), rng.uniform(0.6, 0.72)) for s in (-1, 1)] + [((0, 0, s), rng.uniform(0.6, 0.7)) for s in (-1, 1)]
    verts, faces = cut_stone(rng, *(s * 0.72 for s in size), planes=4, sides=sides, rings=rings, rough=0.025, extra=box)
    solid(part, (verts, faces), material, at, rot, tuple(c * rng.uniform(0.86, 1.0) for c in tint), lambda v: 0.8 + 0.2 * smooth(v[2] / size[2] + 0.5), 24, rng)


def timber(part, a, b, size, rng, tint=(1, 1, 1), flat=1.0, **more):
    """A squared beam from a to b with the grain along it. flat makes it a board."""
    d = shapes._sub(b, a)
    rot = (0, math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])), math.degrees(math.atan2(d[1], d[0])))
    long = math.dist(a, b)
    if long <= max(size * flat, size):
        long = max(size * flat, size) + 0.1
    plank(part, (size * flat, size, long), tuple((p + q) / 2 for p, q in zip(a, b)), rot, rng, tint, **more)


WOODS = ("wood_planks", "scorched_wood", "wet_planks", "door_wood", "bark_dead")
METALS = ("iron", "rusted_iron", "gilded_relief", "ember", "lamp", "glass_cast")


def own_rng(at, size):
    """A generator that depends only on the place, so that finer pieces do not change what the prop draws from its own."""
    return random.Random(round(at[0] * 31 + at[1] * 17 + at[2] * 7 + sum(size) * 5))


def cut(part, size, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), shade=None, wear=1.0):
    """A squared piece in the manner of its material: a worn board or beam, a hewn block, or a plate of iron. shade(z) as in Part.add."""
    rng, light = own_rng(at, size), (lambda q: shade(q[2])) if shade else None
    if material in WOODS:
        plank(part, size, at, rot, rng, tint, material, wear, shade=light)
    elif material in METALS or min(size) < 7:
        ashlar(part, size, at, rot, rng, material, tint, 0, light)
    elif min(size) < 15 or max(size) < 76:
        ashlar(part, size, at, rot, rng, material, tint, 2, light)
    else:
        hewn(part, size, at, rot, rng, material, tint, wear, max(20, max(size) / 4), 2, light)


def turned(part, shape, material, at=(0, 0, 0), rot=(0, 0, 0), tint=(1, 1, 1), shade=None, smooth=False):
    """Like Part.add for what is round: shaded round, with crisp edges where it was cut."""
    solid(part, shape, material, at, rot, tint, (lambda q: shade(q[2])) if shade else None, None if smooth else 42, own_rng(at, (len(shape[0]),)))


def board_of(part, outline, thick, rng, place, material="wood_planks", tint=(1, 1, 1), bevel=1.6, size=None):
    """A thick board that was sawn to an outline of (x, z), with worn edges. It lies in the plane Y = 0; place moves every finished point."""
    n, size = len(outline), size or kit.TILE.get(material, 200)
    rows, light = [], []
    for y, inset, bright in ((-thick / 2, bevel, 1.0), (-thick / 2 + bevel, 0, 1.08), (thick / 2 - bevel, 0, 1.08), (thick / 2, bevel, 1.0)):
        for i, (x, z) in enumerate(outline):
            a, b = outline[i - 1], outline[(i + 1) % n]
            d = shapes._normal((b[0] - a[0], b[1] - a[1], 0))
            turn = 1 if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, outline[1:] + outline[:1])) > 0 else -1
            rows.append((x - d[1] * inset * turn, y, z + d[0] * inset * turn))
            light.append(bright)
    faces = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(3) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(3 * n, 4 * n))]
    if shapes.signed_volume(rows, faces) < 0:
        faces = [f[::-1] for f in faces]
    shift = (rng.random(), rng.random())
    uvs = [[((rows[i][0] + (rows[i][1] if k < 3 * n else 0)) / size + shift[0], rows[i][2] / size + shift[1]) for i in f] for k, f in enumerate(faces)]
    put(part, [place(q) for q in rows], faces, material, uvs, light, 35, tint, rng=rng)


def strap(part, size, at, rng, rot=(0, 0, 0), tint=(0.12, 0.11, 0.13), thick=1.6, high=7, place=None):
    """An iron band around a squared beam that stands along local Z. size: the beam's X and Y. Two rivets on every side."""
    x, y = size[0] / 2, size[1] / 2

    def set_(q):
        q = tuple(a + b for a, b in zip(shapes.rotate(q, rot), at))
        return place(q) if place else q

    c = min(x, y) * 0.3
    ring = lambda e, z: [(x + e, -y + c, z), (x + e, y - c, z), (x - c, y + e, z), (-x + c, y + e, z), (-x - e, y - c, z), (-x - e, -y + c, z), (-x + c, -y - e, z), (x - c, -y - e, z)]
    rows = [ring(-0.5, -high / 2), ring(thick, -high / 2), ring(thick, high / 2), ring(-0.5, high / 2)]
    verts = [set_(q) for r in rows for q in r]
    faces = [(8 * k + i, 8 * k + (i + 1) % 8, 8 * k + 8 + (i + 1) % 8, 8 * k + 8 + i) for k in range(3) for i in range(8)]
    put(part, verts, faces, "iron", None, None, 40, tint, rng=rng)
    for s in (-1, 1):
        for shape, offset in (((0, 90, 0), (x + thick, s * y * 0.45, 0)), ((0, -90, 0), (-x - thick, s * y * 0.45, 0))):
            dome = shapes.lathe([(1.5, 0), (1.1, 0.9), (0, 1.2)], 6)
            put(part, [set_(tuple(a + b for a, b in zip(shapes.rotate(v, shape), offset))) for v in dome[0]], dome[1], "iron", None, None, None, tuple(1.5 * c for c in tint), rng=rng)


def hoop(part, at, radius, thick, high, rng, material="iron", tint=(0.1, 0.09, 0.11), sides=24, rot=(0, 0, 0)):
    """A flat band of metal that stands in a ring around local Z, open in its middle. radius is its inside, at its middle."""
    verts = [(math.cos(math.tau * i / sides) * r, math.sin(math.tau * i / sides) * r, z) for r, z in
             ((radius, -high / 2), (radius + thick * 0.8, -high / 2), (radius + thick, 0), (radius + thick * 0.8, high / 2), (radius, high / 2)) for i in range(sides)]
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) % 5 * sides + (i + 1) % sides, (k + 1) % 5 * sides + i) for k in range(5) for i in range(sides)]
    put(part, moved((verts, faces), at, rot)[0], faces, material, None, None, 50, tint, rng=rng)


def links(part, a, b, rng, size=9.0, tint=(0.1, 0.09, 0.11), sag=0.0, thick=0.0, material="iron", sides=4, parts=8):
    """A chain of real rings, every second one turned. size: how long a link is."""
    thick = thick or size * 0.13
    length = math.dist(a, b) * (1 + (sag / max(1.0, math.dist(a, b))) ** 2 * 2.4)
    count = max(2, round(length / (size * 0.74)))
    at = lambda t: tuple(p + (q - p) * t - (sag * math.sin(math.pi * t) if k == 2 else 0) for k, (p, q) in enumerate(zip(a, b)))
    for i in range(count):
        p, q = at(i / count), at((i + 1) / count)
        middle, along_ = tuple((c + d) / 2 for c, d in zip(p, q)), shapes._normal(shapes._sub(q, p))
        side = shapes._normal(shapes._cross(along_, (0.0, 1.0, 0.0) if abs(along_[1]) < 0.8 else (1.0, 0.0, 0.0)))
        if i % 2:
            side = shapes._cross(along_, side)
        other = shapes._cross(along_, side)
        verts, faces = [], []
        for k in range(parts):
            c, s = math.cos(math.tau * k / parts), math.sin(math.tau * k / parts)
            out = tuple(x * c * 0.55 + y * s for x, y in zip(side, along_))
            core = tuple(m + x * size * 0.5 * (c * 0.56) + y * size * 0.5 * (abs(s) ** 0.7) * (1 if s >= 0 else -1) for m, x, y in zip(middle, side, along_))
            out = shapes._normal(out)
            for r in range(sides):
                u, v = math.cos(math.tau * r / sides) * thick, math.sin(math.tau * r / sides) * thick
                verts.append(tuple(m + o * u + w * v for m, o, w in zip(core, out, other)))
        for k in range(parts):
            n = (k + 1) % parts
            faces += [(k * sides + r, k * sides + (r + 1) % sides, n * sides + (r + 1) % sides, n * sides + r) for r in range(sides)]
        put(part, verts, faces, material, None, None, None, tint, rng=rng)


def drip(part, centre, radius, high, low, rng, material="cloth", tint=(0.3, 0.05, 0.05), sides=12, thick=0.5):
    """What ran down a post: it covers the post at `high`, and ends in runs of uneven length. centre(z) is the middle of the post, radius(z) its size."""
    runs = [high - (high - low) * (rng.uniform(0.15, 0.5) if i % 3 else rng.uniform(0.6, 1.0)) for i in range(sides)]
    verts, colours = [], []
    for k, t in enumerate((1.0, 0.8, 0.45, 0.0)):
        for i in range(sides):
            z, a = mix(high + rng.uniform(-3, 3) * (k == 3), runs[i], t), math.tau * i / sides
            r = radius(z) + thick * (0.1 if k in (0, 3) else 1.0)
            x, y = centre(z)
            verts.append((x + math.cos(a) * r, y + math.sin(a) * r, z))
            colours.append((0.75, 1.0, 0.9, 1.0)[k])
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(3) for i in range(sides)]
    put(part, verts, faces, material, None, colours, None, tint, rng=rng)


def lump(part, at, size, rng, material="flesh", tint=(1, 1, 1), sides=12, rings=8, rough=0.2):
    """A soft, wet heap of something, round and dark below."""
    bulge = noise(rng, max(size) * 0.7)
    verts, faces = shapes.ball(*size, sides, rings)
    verts = [tuple(c * (1 + rough * bulge(v)) for c in v) for v in verts]
    solid(part, (verts, faces), material, at, (0, 0, rng.uniform(0, 360)), tint, lambda v: 0.45 + 0.55 * smooth(0.5 + v[2] / size[2] * 0.7), None, rng)


def candle(part, at, height, radius, rng):
    """Wax that has run down, and its flame."""
    sides = 9
    drip = [rng.uniform(0.0, 0.5) for _ in range(sides)]
    rows = []
    for r, z in ((1.5, 0), (1.15, 1.5), (1.0, height * 0.5), (1.0, height * 0.9), (0.92, height), (0.5, height - 1)):
        rows.append([(math.cos(math.tau * s / sides) * radius * (r + drip[s] * (0.3 if 0 < z < height else 0)), math.sin(math.tau * s / sides) * radius * (r + drip[s] * (0.3 if 0 < z < height else 0)), z) for s in range(sides)])
    solid(part, shapes._skin(rows), "wax", at, sharp=None, rng=rng)
    solid(part, shapes.lathe([(0, 0), (1.5, 1.6), (1.1, 4), (0, 8.5)], 7), "lamp", (at[0], at[1], at[2] + height), sharp=None, rng=rng)


def lantern(part, at, rng, size=1.0, tint=(0.1, 0.09, 0.11)):
    """A six-sided lamp of iron and glass, its middle at `at`, with a ring to hang it by. About 40 high."""
    k = size
    at_z = lambda z: (at[0], at[1], at[2] + z * k)
    lathe = lambda rows, sides=6: shapes.lathe([(r * k, z * k) for r, z in rows], sides)
    solid(part, lathe([(0, -13), (6.5, -13), (8, -9), (8.2, 6), (6, 12), (0, 13)], 12), "lamp", at, sharp=None, rng=rng)
    solid(part, lathe([(0, -20), (4, -19), (6, -17), (12, -16), (12.5, -13), (9.5, -12), (0, -12)]), "iron", at, tint=tint, rng=rng)
    solid(part, lathe([(0, 12), (12, 12), (14.5, 11), (14, 14), (8, 19), (5, 24), (3, 26), (3.4, 28), (0, 30)]), "iron", at, tint=tint, rng=rng)
    for i in range(6):
        a = math.tau * i / 6
        solid(part, shapes.tube([(math.cos(a) * 10.6 * k, math.sin(a) * 10.6 * k, -14 * k), (math.cos(a) * 10.9 * k, math.sin(a) * 10.9 * k, 13 * k)], [1.1 * k] * 2, 5), "iron", at, tint=tint, rng=rng)
    solid(part, lathe([(10.4, -1), (11.8, -1), (11.8, 1), (10.4, 1)], 6), "iron", at, tint=tint, rng=rng)
    solid(part, shapes.tube([(0, math.cos(math.tau * i / 10) * 4 * k, math.sin(math.tau * i / 10) * 4 * k) for i in range(11)], [0.9 * k] * 11, 5), "iron", at_z(33), tint=tint, sharp=None, rng=rng)


def cloth(part, corners, rng, rows, columns, sag=9, holes=0.0, tint=(1, 1, 1), hem=0.0, burn=0.0, material="tent_cloth"):
    """Canvas between four corners (top left, top right, bottom right, bottom left) with folds, torn edges and ragged holes."""
    a, b, c, d = corners
    size, shift = kit.TILE[material], (rng.random(), rng.random())
    n = shapes._normal(shapes._cross(shapes._sub(b, a), shapes._sub(d, a)))
    if n == (0.0, 0.0, 0.0):
        n = shapes._normal(shapes._cross(shapes._sub(c, a), shapes._sub(d, a)))
    width, height = max(math.dist(a, b), math.dist(d, c)), max(math.dist(a, d), math.dist(b, c))
    gaps, fray, fold = noise(rng, min(width, height) * 0.27), noise(rng, 9), rng.uniform(0, 9)
    level = 2.0 if holes <= 0 else mix(1.02, 0.1, clamp(holes * 1.6))

    def make(u, v):
        """The place on the canvas, and how far it is from a tear: below 0 it is gone."""
        q = [mix(mix(s, t, u), mix(w, x, u), v) for s, t, w, x in zip(a, b, d, c)]
        folds = 2.6 * math.sin(u * width * 0.085 + fold + 1.6 * math.sin(v * 3)) + 1.5 * math.sin(u * width * 0.19 + v * 4)
        dip = -sag * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 0.9 + 0.1)) + folds * (0.25 + 0.75 * v) * min(1.0, sag / 6 + 0.3)
        flat = (u * width, v * height, 0)
        left = (level - gaps(flat) - 0.18 * fray(flat) - holes * v * 0.5) * 26
        if hem:
            left = min(left, (1 - v) * height - hem * (0.5 + 0.5 * gaps((u * width * 2, 50, 9)) + 0.25 * fray(flat)))
        dark = clamp(0.3 + left / 15, 0.18, 1) * (1 - burn * v) * (0.86 + 0.05 * folds)
        return tuple(q[k] + n[k] * dip for k in range(3)), left, clamp(dark, 0.1, 1.1), (u * width / size + shift[0], -v * height / size + shift[1])

    torn_sheet(part, make, rows, columns, material, tint)


def torn_sheet(part, make, rows, columns, material="tent_cloth", tint=(1, 1, 1)):
    """A sheet that is cut along its tears, seen from both sides. make(u, v) gives its place, how far that is from a tear (below 0: gone),
    its brightness and its texture coordinates."""
    spots = {}
    grid = [[make(i / columns, j / rows) for i in range(columns + 1)] for j in range(rows + 1)]
    verts, shades, uv, faces = [], [], [], []

    def index(key, item):
        if key not in spots:
            spots[key] = len(verts)
            verts.append(item[0])
            shades.append(item[1])
            uv.append(item[2])
        return spots[key]

    for j in range(rows):
        for i in range(columns):
            quad = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                face = []
                for k in range(3):
                    p, q = quad[tri[k]], quad[tri[(k + 1) % 3]]
                    m, w = grid[p[0]][p[1]], grid[q[0]][q[1]]
                    if m[1] >= 0:
                        face.append(index(p, (m[0], m[2], m[3])))
                    if (m[1] >= 0) != (w[1] >= 0):
                        t = m[1] / (m[1] - w[1])
                        face.append(index((min(p, q), max(p, q)), (tuple(mix(s, x, t) for s, x in zip(m[0], w[0])), 0.25, tuple(mix(s, x, t) for s, x in zip(m[3], w[3])))))
                if len(face) > 2:
                    faces.append(tuple(face))
    uvs = [[uv[i] for i in f] for f in faces]
    put(part, verts, faces, material, uvs, shades, None, tint)
    put(part, verts, [f[::-1] for f in faces], material, [u[::-1] for u in uvs], [s * 0.45 for s in shades], None, tint)


def standing(part, rng, height, width, thick, lean=0.0, sides=28, rings=18, material="cliff_rock"):
    """A raised stone: weathered planes, one corner lost, moss at its foot and on its head. Returns front(y, z), the X of its face."""
    if material == "cliff_rock":
        import kit_nature  # It builds on this module
        return kit_nature.standing(part, rng, height, width, thick, lean)
    lumps, fine = noise(rng, width * 0.8), noise(rng, width * 0.17)
    rows = ((1.12, -40), (1.07, height * 0.1), (1.0, height * 0.4), (0.95, height * 0.68), (0.82, height * 0.9), (0.56, height * 1.0))
    slant = rng.choice((-1, 1)) * rng.uniform(0.08, 0.13) * height
    cuts = [(shapes._normal((rng.uniform(-0.25, 0.3), side * 1.0, rng.uniform(0.5, 1.0))), at) for side, at in ((1, rng.uniform(0.5, 0.64)), (-1, rng.uniform(0.62, 0.74)))]
    verts, faces = [], []
    for k in range(rings + 1):
        # Closer together at the top, where the outline is
        z = mix(-40, height, 1 - (1 - k / rings) ** 1.25)
        for (s0, z0), (s1, z1) in zip(rows, rows[1:]):
            if z <= z1:
                break
        scale = mix(s0, s1, clamp((z - z0) / (z1 - z0)))
        for i in range(sides):
            a = math.tau * (i + 0.5) / sides
            c, s = math.cos(a), math.sin(a)
            b = (abs(c) ** 3.4 + abs(s) ** 3.4) ** (-1 / 3.4) * scale
            x, y = c * b * thick / 2, s * b * width / 2
            swell = 1 + 0.06 * lumps((x, y, z)) + 0.022 * fine((x, y, z))
            q = (x * (1 + 0.03 * lumps((x, y, z))) if c < -0.5 else x * swell, y * swell, z + (9 * lumps((y, x, 0)) + slant * y / width) * smooth(z / height * 2.4 - 1.4))
            for n, far in cuts:
                # The shoulders broke off along planes
                over = (q[1] / width * n[1] + (q[2] - height * 0.62) / height * n[2] * 0.9 + q[0] / thick * n[0] * 0.4) - far * 0.72
                if over > 0:
                    q = (q[0], q[1] - over * n[1] * width * 0.8, q[2] - over * n[2] * height * 0.34)
            verts.append((q[0], q[1] + lean * q[2] / height, q[2]))
    for k in range(rings):
        faces += [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for i in range(sides)]
    last = [verts[rings * sides + i] for i in range(sides)]
    middle = tuple(sum(q[k] for q in last) / sides for k in range(3))
    for t in (0.5,):
        verts += [tuple(mix(c, m, t) + (4 * lumps(q) if k == 2 else 0) for k, (c, m) in enumerate(zip(q, middle))) for q in last]
    verts.append((middle[0], middle[1], middle[2] + 5))
    top = (rings + 1) * sides
    faces += [(top - sides + i, top - sides + (i + 1) % sides, top + (i + 1) % sides, top + i) for i in range(sides)] + [(top + i, top + (i + 1) % sides, top + sides) for i in range(sides)]
    faces.append(tuple(range(sides - 1, -1, -1)))
    colours = [(0.4 + 0.6 * smooth(v[2] / (height * 0.6))) * (0.94 + 0.09 * fine(v)) for v in verts]
    put(part, verts, faces, material, None, colours, 27, (1, 0.98, 1), 420, rng=rng)
    outward = [shapes._normal((v[0] / thick, v[1] / width, 0.15 + 1.1 * smooth((v[2] / height - 0.86) / 0.1))) for v in verts]
    # Moss climbs from the ground on the shaded side, and sits on the head
    lay_moss(part, verts, faces, outward, -0.12, (-0.1, 0.3, 1), 40, rng, 3.5)
    foot = [tuple(c * (1.25 - 1.25 * clamp(v[2] / (height * 0.3))) for c in shapes._normal((v[0] / thick, v[1] / width, 0))) for v in verts]
    low = [f for f in faces if max(verts[i][2] for i in f) < height * 0.34]
    lay_moss(part, verts, low, foot, 0.12, (-0.8, 0.6, 0), 40, rng, 3)
    face = [v for v in verts if v[0] < -thick * 0.2]

    def front(y, z):
        near = sorted(((v[1] - y) ** 2 + (v[2] - z) ** 2 + 0.01, v[0]) for v in face)[:4]
        return sum(x / d for d, x in near) / sum(1 / d for d, x in near)

    return front
