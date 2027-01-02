"""Textured building kit in plain Python (no bpy): masonry, roofs, stairs, props. Centimetres, Z up, +X is up the screen.

A Part collects faces per material. The material name is also the name of the painting in Tools/Textures. Texture
coordinates come from the local shape before it is turned, so that courses of stone follow every wall.
"""

import functools
import math
import random

import deadkit
import rpg_mesh as shapes

# Size in cm that one repeat of each painting covers. Chosen so that a texel is about one pixel of the game's grid.
TILE = {
    "floor_flagstone": 620, "wall_brick": 360, "wall_trim": 240, "roof_tiles": 330, "wood_planks": 170,
    "cliff_rock": 640, "ground_grass": 460, "blood_water": 560, "brook_water": 560, "bark_leaves": 210, "iron": 100,
}


class Part:
    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.uvs, self.colors, self.materials, self.smooth = [], [], [], [], [], []

    def face(self, points, uvs, material, colors=None, smooth=False):
        start = len(self.verts)
        self.verts.extend(points)
        self.faces.append(tuple(range(start, start + len(points))))
        self.uvs.append(uvs)
        self.colors.append(colors or [(1.0, 1.0, 1.0)] * len(points))
        self.materials.append(material)
        self.smooth.append(smooth)

    def add(self, shape, material, at=(0, 0, 0), rot=(0, 0, 0), shift=None, shade=None, tint=(1, 1, 1), smooth=False):
        """shade(z) returns a brightness from the local height. shift moves the painting, random when None."""
        verts, faces = shape
        size = TILE.get(material, 200)
        if shift is None:
            shift = (random.random(), random.random())
        if isinstance(shape, Hewn) and material == "wall_trim":
            import built_parts  # It builds on this module

            tint = tuple(a * b for a, b in zip(tint, built_parts.CASTLE))
            built_parts.block(self, shape.size, at, rot, None, tint, 1 + (shape.wear > 0.1), shade=(lambda q: shade(q[2])) if shade else None, wear=1 + 4 * shape.wear)
            return
        placed = [tuple(a + b for a, b in zip(shapes.rotate(v, rot), at)) for v in verts]
        for face in faces:
            local = [verts[i] for i in face]
            axis = _main_axis(local)
            pick = ((1, 2), (0, 2), (0, 1))[axis]
            uvs = [(p[pick[0]] / size + shift[0], p[pick[1]] / size + shift[1]) for p in local]
            colors = [tuple(c * (shade(p[2]) if shade else 1.0) for c in tint) for p in local]
            self.face([placed[i] for i in face], uvs, material, colors, smooth)

    def card(self, material, at, width, height, yaw=0.0, lean=0.0):
        """One upright picture seen from the front, whose bottom centre is at `at`. Yaw 0 faces the camera."""
        w = width / 2
        corners = [(0, -w, 0), (0, w, 0), (0, w, height), (0, -w, height)]
        points = [tuple(a + b for a, b in zip(shapes.rotate(c, (0, lean, yaw)), at)) for c in corners]
        self.face(points[::-1], [(0, 1), (1, 1), (1, 0), (0, 0)], material)

    def decal(self, material, at, size, yaw=0.0):
        s = size / 2
        points = [tuple(a + b for a, b in zip(shapes.rotate(c, (0, 0, yaw)), at)) for c in ((-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0))]
        self.face(points, [(0, 0), (0, 1), (1, 1), (1, 0)], material)

    def triangles(self):
        return sum(len(f) - 2 for f in self.faces)


def _main_axis(points):
    n = [0.0, 0.0, 0.0]
    for i in range(1, len(points) - 1):
        c = shapes._cross(shapes._sub(points[i], points[0]), shapes._sub(points[i + 1], points[0]))
        n = [a + b for a, b in zip(n, c)]
    return max(range(3), key=lambda k: abs(n[k]))


class Hewn(tuple):
    """The corners and faces of a block, and its size. Part.add() lays a better one where it is made of stone: see built_parts.py."""


def stone(sx, sy, sz, wear=0.05):
    """A block whose corners have been knocked about."""
    verts, faces = shapes.box(sx, sy, sz, 0.09)
    amount = min(sx, sy, sz) * wear
    block = Hewn(([tuple(c + random.uniform(-amount, amount) for c in v) for v in verts], faces))
    block.size, block.wear = (sx, sy, sz), wear
    return block


def grid(width, depth, step, height=lambda x, y: 0.0, keep=lambda x, y: True):
    """A sheet facing up, centred on the origin, without the cells for which keep is false."""
    nx, ny = max(1, round(width / step)), max(1, round(depth / step))
    index, verts, faces = {}, [], []

    def vertex(i, j):
        if (i, j) not in index:
            x, y = -width / 2 + width * i / nx, -depth / 2 + depth * j / ny
            index[(i, j)] = len(verts)
            verts.append((x, y, height(x, y)))
        return index[(i, j)]

    for i in range(nx):
        for j in range(ny):
            if keep(-width / 2 + width * (i + 0.5) / nx, -depth / 2 + depth * (j + 0.5) / ny):
                faces.append((vertex(i, j), vertex(i + 1, j), vertex(i + 1, j + 1), vertex(i, j + 1)))
    return verts, faces


def _place(start, along, across, up, yaw):
    offset = shapes.rotate((along, across, 0), (0, 0, yaw))
    return (start[0] + offset[0], start[1] + offset[1], start[2] + up)


def wall(part, start, end, height, thick=60, base=0.0, crenels=False, ruin=0.0, material="wall_brick", **more):
    """Masonry between two points, laid stone by stone by built_parts.wall(), which takes what is in `more`.

    ruin from 0 to 1 eats away the top towards the end of the wall.
    """
    import built_parts  # It builds on this module

    length = math.dist(start, end)
    columns = max(1, round(length / 130))
    tops = []
    for i in range(columns):
        # What is drawn here from the shared generator and not used was drawn by the older wall. What a stage places afterwards depends on it.
        lost = ruin * height * (i / columns) ** 1.5 * random.uniform(0.6, 1.1)
        tops.append(max(height * 0.25, height - lost))
        for _ in range(max(1, round(length / columns / 62))):
            if random.random() >= 0.08 + ruin * 0.5:
                for _ in range(5):
                    random.random()
        if crenels and i % 2 == 0 and lost < height * 0.2:
            random.random(), random.random()
        for _ in range(2):
            if random.random() < 0.65:
                random.choice((-1, 1))
                for _ in range(4):
                    random.random()
    built_parts.wall(part, start, end, height, thick, base, crenels, ruin, tops, **more)


def stairs(part, at, width, steps, rise=25, run=34):
    """Climbs towards +X from `at`, which is the middle of the first edge."""
    import built_parts  # It builds on this module

    for _ in range(steps):
        random.random(), random.random()
        y = -width / 2
        while y < width / 2 - 10:
            y += min(random.uniform(60, 105), width / 2 - y)
    # What one walks on is measured by its material: see check_ground.py
    for i in range(steps):
        part.add(shapes.box(run, width - 8, 4, 0.0), "wall_brick", (at[0] + run * (i + 0.5), at[1], at[2] + rise * (i + 1) - 13), shift=(0, 0), tint=(0.3, 0.3, 0.3))
    built_parts.steps(part, at, width, steps, rise, run)


def arch(part, at, radius, thick, yaw=0.0, stones=13, block=44):
    """A half ring of wedge stones standing on `at`, spanning along its local X."""
    import built_parts  # It builds on this module

    built_parts.arch(part, at, radius, thick, yaw, stones, block)


def gable_roof(part, at, length, span, rise, yaw=0.0, over=35):
    """Ridge along local X. `at` is the middle of the building at the height of its eaves."""
    import growth  # It builds on this module

    own = growth.own_rng(at, (length, span))
    slope = math.hypot(span / 2 + over, rise * (1 + over / (span / 2)))
    angle = math.degrees(math.atan2(rise, span / 2))
    rows = max(3, round(slope / 34))
    wide = length + 2 * over
    for side in (-1, 1):
        for r in range(rows):
            # Overlapping courses of slates, each lifted a little at its lower edge and ragged there, give the roof a real silhouette.
            count, deep = max(4, round(wide / 24)), slope / rows + 13
            low, high = slope * r / rows - 6, slope * (r + 1) / rows + 7
            shift, extra = (random.random(), r / 9), random.uniform(-8, 8)
            spot = lambda x, d, up: tuple(a + b for a, b in zip(at, shapes.rotate((x, side * (d * math.cos(math.radians(angle)) + up * math.sin(math.radians(angle))), rise - d * math.sin(math.radians(angle)) + 6 + up * math.cos(math.radians(angle))), (0, 0, yaw))))
            verts, light, flat = [], [], []
            for k in range(count):
                drop, lift, tone = own.uniform(-3, 4), own.uniform(0, 2.4), own.uniform(0.9, 1.08)
                x0, x1 = (-(wide + extra) / 2 + (wide + extra) * (k + e) / count for e in (0.02, 0.98))
                middle = (x0 + x1) / 2
                for x, d, up, bright in ((x0, low, 0.5, 0.75), (x1, low, 0.5, 0.75), (x1, high - 7 + drop, 8 + lift, 1.05), (middle, high + drop, 8.6 + lift, 1.12), (x0, high - 7 + drop, 8 + lift, 1.05),
                                         (x1, high - 8 + drop, 1, 0.3), (middle, high - 1 + drop, 1, 0.3), (x0, high - 8 + drop, 1, 0.3)):
                    verts.append(spot(x, d, up))
                    light.append(bright * tone)
                    flat.append((x / TILE["roof_tiles"] + shift[0], -d / TILE["roof_tiles"] + shift[1]))
            faces = [tuple(8 * k + q for q in f) for k in range(count) for f in ((0, 1, 2, 3, 4), (4, 3, 6, 7), (3, 2, 5, 6))]
            if side > 0:
                faces = [f[::-1] for f in faces]
            if growth.normal_of([verts[q] for q in faces[0]])[2] < 0:
                faces = [f[::-1] for f in faces]
            growth.put(part, verts, faces, "roof_tiles", [[flat[q] for q in f] for f in faces], light, 35, rng=own)
            # What one sees from below
            under = [spot(x, d, -1) for x, d in ((-wide / 2, low), (wide / 2, low), (wide / 2, high - 3), (-wide / 2, high - 3))]
            under = under if growth.normal_of(under)[2] < 0 else under[::-1]
            growth.put(part, under, [(0, 1, 2, 3)], "roof_tiles", None, [0.25] * 4, rng=own)
    ridge = max(2, round(wide / 46))
    for i in range(ridge):
        x = -length / 2 - over + wide * (i + 0.5) / ridge
        offset = shapes.rotate((x, 0, rise + 12), (0, 0, yaw))
        growth.hewn(part, (wide / ridge - 2, 27, 21), tuple(a + b for a, b in zip(at, offset)), (0, random.uniform(-4, 4), yaw), own, wear=1.2, cell=40, chips=1)
    for x in (-length / 2, length / 2):
        gable = ([(x, -span / 2, 0), (x, span / 2, 0), (x, 0, rise)], [(0, 1, 2) if x > 0 else (0, 2, 1)])
        part.add(gable, "wall_brick", at, (0, 0, yaw))


def cliff(part, points, height, depth, base=0.0, seed=1, material="cliff_rock"):
    """Stacked, leaning boulders along a line: ledges below, broken crest above."""
    rng = random.Random(seed)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.dist((x0, y0), (x1, y1))
        count = max(1, round(length / 190))
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        for i in range(count):
            t = (i + 0.5) / count
            for level in range(3):
                h = height * (0.52, 0.8, 1.0)[level] * rng.uniform(0.82, 1.15)
                back = depth * (level * 0.42) + rng.uniform(-25, 25)
                x, y = x0 + (x1 - x0) * t + nx * back, y0 + (y1 - y0) * t + ny * back
                shape = shapes.rock(rng.uniform(130, 175), rng.uniform(130, 175), h * 0.62, rng.randrange(10 ** 6), 0.3, 9, 7)
                shade = lambda z, h=h: 0.55 + 0.45 * min(1.0, max(0.0, (z + h * 0.6) / (h * 1.1)))
                part.add(shape, material, (x, y, base + h * 0.42), (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(0, 360)), shade=shade)


# Props. Each stands on its origin.

def barrel():
    """Sixteen staves with joints between them, and hoops with rivets."""
    import built_small  # It builds on this module

    return built_small.barrel()


def crate():
    """Boards on a frame with a brace across every side, held by nails and iron corners."""
    import built_small  # It builds on this module

    return built_small.crate()


def brazier():
    """A basket of iron on three bent legs, full of coals."""
    import built_small  # It builds on this module

    return built_small.brazier()


def lantern():
    """Hangs from a bracket that points towards -X, away from a wall behind it. Origin at the wall."""
    import built_small  # It builds on this module

    return built_small.lantern()


def crystals():
    p = Part("Crystals")
    for size, height, lean, turn in ((21, 128, 5, 10), (15, 88, 27, 60), (14, 76, 30, 180), (13, 70, 32, 285), (9, 46, 46, 120), (9, 42, 50, 235), (8, 36, 55, 340)):
        verts, faces = shapes.gem(size, height, 6)
        low = min(v[2] for v in verts)
        verts = [(v[0], v[1], v[2] - low - height * 0.12) for v in verts]
        p.add((verts, faces), "crystal", (0, 0, 0), (0, lean, turn))
    for i in range(7):
        a = i * 0.9
        p.add(shapes.rock(20, 17, 12, i + 40, 0.3, 7, 5), "cliff_rock", (math.cos(a) * 30, math.sin(a) * 30, 4), tint=(0.8, 0.6, 0.65))
    return p


def rubble(seed):
    """Broken blocks of a wall, the big ones below, with splinters around them."""
    import built_small  # It builds on this module

    return built_small.rubble(seed)


def pine(seed, height=620):
    """Layers of drooping boughs made of needle sprays, around a trunk with flaring roots. See growth.py."""
    import kit_nature  # It builds on the modules below this one
    return kit_nature.pine(seed, height)


# The castle's cruelty. Note that cylinders and cones stand on their origin, while boxes, balls and rocks are centred on it.

IRON, OLD_WOOD = (0.1, 0.09, 0.11), (0.62, 0.52, 0.5)


@functools.lru_cache(maxsize=None)
def _skull(sides=18, rings=13):
    """Corners, faces and brightness of a skull that looks to -X: bowls and bars melted together, with the holes cut out of it."""
    solid = (((1.5, 0, 14.5), (11.5, 9.8, 9.8)), ((-7.2, 0, 15), (4, 7.6, 4.2)), ((-5.5, 0, 5), (6, 5.6, 5.4)), ((-6.6, 6.2, 9), (3.8, 3.2, 2.6)), ((-6.6, -6.2, 9), (3.8, 3.2, 2.6)))
    holes = (((-12, 4.1, 11.4), (5.2, 3.5, 3.5)), ((-12, -4.1, 11.4), (5.2, 3.5, 3.5)), ((-12.6, 0, 7), (3, 1.4, 2.1)))
    middle = (-0.5, 0, 11)

    def deep(q, c, r):
        return math.sqrt(sum(((a - b) / s) ** 2 for a, b, s in zip(q, c, r)))

    def inside(q):
        # A soft sum of the bodies, less the holes
        return sum(math.exp(-7 * (deep(q, c, r) - 1)) for c, r in solid) > 1 and all(deep(q, c, r) > 1 for c, r in holes)

    verts, light = [], []
    for k in range(rings + 1):
        b = math.pi * (k / rings) ** 1.15  # Closer together around the face, which lies at the pole
        for i in range(sides if 0 < k < rings else 1):
            a = math.tau * i / sides
            way = (-math.cos(b), math.sin(b) * math.cos(a), math.sin(b) * math.sin(a))
            far, step = 0.0, 0.25
            while far < 20 and inside(tuple(m + w * (far + step) for m, w in zip(middle, way))):
                far += step
            q = tuple(m + w * far for m, w in zip(middle, way))
            hole = min((deep(q, c, r) for c, r in holes))
            shade = 0.05 if hole < 1.16 else 0.5 if hole < 1.3 else 1.0
            if q[2] < 3.6 and q[0] < -6:
                shade *= 0.55 if i % 2 else 1.1  # Teeth
            verts.append(q)
            light.append(shade * (0.66 + 0.34 * min(1, max(0, q[2] / 12))))
    at = lambda k, i: 0 if k == 0 else len(verts) - 1 if k == rings else 1 + (k - 1) * sides + i % sides
    faces = [(0, at(1, i + 1), at(1, i)) for i in range(sides)] + [(at(rings - 1, i), at(rings - 1, i + 1), at(rings, 0)) for i in range(sides)]
    faces += [(at(k, i), at(k, i + 1), at(k + 1, i + 1), at(k + 1, i)) for k in range(1, rings - 1) for i in range(sides)]
    if shapes.signed_volume(verts, faces) < 0:
        faces = [f[::-1] for f in faces]
    return verts, faces, light


def skull(part, at, size=1.0, yaw=0.0, lean=0.0, roll=0.0, small=False, tint=(1, 1, 1)):
    """Faces -X at yaw 0, towards the camera. small ones have half the corners, for heaps."""
    import growth  # It builds on this module

    verts, faces, light = _skull(13, 9) if small else _skull()
    turn = lambda v: shapes.rotate(shapes.rotate(v, (roll, 0, 0)), (0, lean, yaw))
    growth.put(part, [tuple(a + b for a, b in zip(turn(tuple(c * size for c in v)), at)) for v in verts], faces, "bone", None, light, None, tint)


def bone_stick(part, at, length, rot):
    """A long bone with its two knuckles at either end."""
    import growth  # It builds on this module

    half, rows = length / 2, []
    for z, r, wide in ((-1, 0, 0), (-0.99, 2.4, 1.5), (-0.93, 3.3, 1.6), (-0.84, 2.5, 1.25), (-0.5, 1.9, 1), (0.1, 1.7, 1), (0.6, 1.9, 1), (0.86, 2.6, 1.3), (0.94, 3.4, 1.6), (0.99, 2.4, 1.4), (1, 0, 0)):
        rows.append([(0, 0, z * (half + 2))] if not r else [(math.cos(a) * r * wide * (1 - 0.25 * (wide > 1.2) * (abs(math.cos(a)) < 0.2)), math.sin(a) * r, z * (half + 2)) for a in (math.tau * i / 8 for i in range(8))])
    growth.solid(part, shapes._skin(rows), "bone", at, rot, (1, 1, 1), lambda v: 0.8 + 0.2 * abs(v[2]) / half, None)


def gibbet():
    """A post with an arm, and a cage in which somebody was forgotten."""
    import built_small  # It builds on this module

    return built_small.gibbet()


def spike(seed):
    """A sharpened stake with a head on it, and what dripped down."""
    import built_small  # It builds on this module

    return built_small.spike(seed)


def wheel():
    """A breaking wheel on its post, tilted towards the camera."""
    import built_small  # It builds on this module

    return built_small.wheel()


def banner(seed):
    """Torn cloth on an iron rod. Origin at the wall, at the height of the rod. Hangs in front of it, towards -X."""
    p = Part(f"Banner{seed}")
    rng = random.Random(seed + 90)
    p.add(shapes.tube([(-12, -46, 0), (-12, 46, 0)], [2.6, 2.6], 6), "iron", tint=IRON)
    for y in (-46, 46):
        p.add(shapes.ball(5, 5, 5, 7, 5), "iron", (-12, y, 0), tint=IRON)
    columns, rows = 8, 9
    lengths = [rng.uniform(150, 212) * (0.86 + 0.14 * math.cos((i / columns - 0.5) * 3)) for i in range(columns + 1)]
    point = lambda i, j: (-12 - 5 * math.sin(i * 1.4 + j * 0.35) * (j / rows) - 2, -40 + 80 * i / columns, -lengths[i] * j / rows)
    for i in range(columns):
        for j in range(rows):
            quad = [point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)]
            u, v = (i + 0.5) / columns - 0.5, (j + 0.5) / rows
            # A pale eye in a ring on dark red, the sign of the circle
            ring = math.hypot(u * 80, (v - 0.4) * 190)
            tint = (2.6, 1.9, 1.3) if 19 < ring < 27 or ring < 8 else (1, 1, 1) if j % 9 else (1.7, 1.2, 0.7)
            fade = 0.95 - 0.4 * v
            for order in (1, -1):
                p.face(quad[::order], [(0, 0)] * 4, "cloth", [tuple(c * fade * 0.36 for c in tint)] * 4)
    return p


def candles(seed):
    """Candles of many nights in one puddle of wax."""
    import built_small  # It builds on this module

    return built_small.candles(seed)


def dead_tree(seed, height=430):
    """Black, clawing branches with a few blood-red leaves left."""
    import growth  # It builds on this module

    p = Part(f"DeadTree{seed}")
    rng, own = random.Random(seed + 7), random.Random(seed + 4610)
    wood = (0.3, 0.25, 0.28)
    feet = [math.tau * (i + own.uniform(-0.3, 0.3)) / 6 for i in range(6)]

    def branch(at, direction, length, radius, depth):
        points, radii = [at], [radius]
        for k in range(1, 4):
            direction = [c + rng.uniform(-0.3, 0.3) for c in direction]
            size = math.sqrt(sum(c * c for c in direction))
            direction = [c / size for c in direction]
            at = tuple(a + c * length / 3 for a, c in zip(at, direction))
            points.append(at)
            radii.append(radius * (1 - k * 0.24))
        trunk = depth == 2
        if depth == 0:
            radii[-1] = 0.5
        growth.bole(p, growth.path(points, (3, 4, 6)[depth]), radii, (6, 9, 16)[depth], (0.06, 0.15, 0.2)[depth], own, "wood_planks", wood, flare=(height * 0.17, 0.7, feet) if trunk else None,
                    knots=((0.35, 3, 11), (0.62, 2.2, 8)) if trunk else (), cap=False)
        if depth == 0:
            for _ in range(5):
                c = [q + rng.uniform(-24, 24) for q in points[-1]]
                leaf(c, (rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 360)))
            return
        for _ in range(rng.randint(3, 4)):
            bent = [direction[0] + rng.uniform(-0.95, 0.95), direction[1] + rng.uniform(-0.95, 0.95), direction[2] + rng.uniform(-0.1, 0.5)]
            branch(rng.choice(points[2:]), bent, length * rng.uniform(0.55, 0.75), radius * 0.45, depth - 1)

    def leaf(at, rot):
        """Curled up and dry, seen from both sides."""
        rows = [(-9, 0.6, 0), (-4, 5, 1.6), (2, 6, 3.4), (7, 3.4, 2.6), (11, 0.3, 0)]
        verts = [tuple(a + b for a, b in zip(shapes.rotate((x, y * w, z + (0 if y else -2.2)), rot), at)) for x, w, z in rows for y in (-1, 0, 1)]
        faces = [(3 * k + i, 3 * k + 3 + i, 3 * k + 4 + i, 3 * k + 1 + i) for k in range(4) for i in range(2)]
        light = own.uniform(0.7, 1.05)
        growth.put(p, verts, faces, "cloth", None, None, None, tuple(c * light for c in (0.8, 0.5, 0.5)), rng=own)
        growth.put(p, verts, [f[::-1] for f in faces], "cloth", None, None, None, tuple(c * light for c in (0.5, 0.3, 0.3)), rng=own)

    branch((0, 0, -10), [0.05, 0.05, 1.0], height * 0.62, 24, 2)
    for a in feet:
        growth.root(p, (math.cos(a) * 20, math.sin(a) * 20, 0), a, height * own.uniform(0.14, 0.28), own.uniform(7, 11), own, wood, height * 0.05, fork=False, material="wood_planks")
    return p


# What is left of enemies. About life size, centred on the origin, because they tumble through the air.

def _centred(part):
    low = [min(v[k] for v in part.verts) for k in range(3)]
    high = [max(v[k] for v in part.verts) for k in range(3)]
    part.verts = [tuple(c - (a + b) / 2 for c, a, b in zip(v, low, high)) for v in part.verts]
    return part


def _flesh(part, at, size, seed, tint=(1, 1, 1)):
    part.add(shapes.rock(size * 1.1, size * 0.9, size * 0.75, seed, 0.32, 8, 6), "flesh", at, (0, 0, seed * 37), tint=tint, smooth=True)


def gore_skull():
    p = Part("Skull")
    skull(p, (0, 0, 0), 1.25)
    # Half the scalp and a cheek are still on, and the neck was not cut, it was torn
    p.add(shapes.ball(14.6, 12.6, 9.5, 10, 6), "flesh", (4.5, 3, 21), (10, 14, 0), smooth=True)
    p.add(shapes.ball(4.5, 3.6, 6, 7, 5), "flesh", (-8, 9.5, 9), smooth=True)
    for i, (x, y) in enumerate(((4, 0), (7, 4), (8, -4), (3, -6))):
        p.add(shapes.tube([(x, y, 3), (x + 2, y * 1.3, -5), (x + 1, y * 1.6, -11 - i * 2)], [3.4, 2.4, 1.0], 6), "flesh", tint=(0.8, 0.8, 0.8), smooth=True)
    p.add(shapes.cylinder(3, 13, 2.6, 6), "bone", (6, 0, -4))
    return _centred(p)


def gore_ribs():
    p = Part("Ribs")
    p.add(shapes.tube([(0, 0, -26), (3, 0, -8), (2, 0, 12), (-2, 0, 30)], [3.6, 4, 3.8, 3], 7), "bone", smooth=True)
    for i in range(6):
        z, reach = -16 + i * 8, 19 - abs(i - 2.4) * 2.6
        for side in (-1, 1):
            if (i, side) in ((4, 1), (1, -1)):
                reach *= 0.5
            path = [(1, 0, z), (3, side * reach * 0.8, z + 1), (-9, side * reach, z - 3), (-20, side * reach * 0.62, z - 6)]
            p.add(shapes.tube(path, [2.1, 2.1, 1.8, 1.1], 5), "bone", smooth=True)
    for i, (x, y, z, s) in enumerate(((-3, 6, -9, 9), (-6, -7, 5, 8), (0, 3, 18, 8), (2, -3, -22, 7))):
        _flesh(p, (x, y, z), s, i + 3)
    return _centred(p)


def gore_bone():
    p = Part("Bone")
    bone_stick(p, (0, 0, 0), 40, (0, 0, 0))
    _flesh(p, (0, 0, -16), 6.5, 5)
    p.add(shapes.tube([(0, 0, -20), (3, 2, -27), (2, 5, -33)], [2.6, 1.7, 0.7], 5), "flesh", smooth=True)
    return _centred(p)


def gore_meat():
    p = Part("Meat")
    _flesh(p, (0, 0, 0), 12, 8)
    _flesh(p, (8, 5, 2), 8, 9, (0.8, 0.7, 0.7))
    p.add(shapes.ball(6, 9, 3.4, 8, 5), "fat", (-3, -4, 7), (12, 20, 30), smooth=True)
    p.add(shapes.cylinder(2.4, 19, 2.2, 6), "bone", (-9, 3, 1), (0, 80, 20), smooth=True)
    return _centred(p)


def gore_guts():
    p = Part("Guts")
    points = [(math.cos(i * 0.85) * (15 - i * 0.55), math.sin(i * 0.85) * (13 - i * 0.4), 3 * math.sin(i * 1.7) + i * 0.35) for i in range(17)]
    p.add(shapes.tube(points, [2.2] + [4.3, 3.7] * 7 + [4.0, 1.4], 7), "guts", smooth=True)
    _flesh(p, (2, 0, 3), 7, 12)
    return _centred(p)


def gore_arm():
    p = Part("Arm")
    p.add(shapes.tube([(0, 0, 0), (0, 0, 16), (1, 0, 30)], [5.6, 5.2, 3.6], 8), "skin", smooth=True)
    p.add(shapes.lathe([(0, 0), (6.8, 0), (7.6, 13), (6, 17), (0, 17)], 8), "cloth", (0, 0, 0.5), tint=(0.5, 0.45, 0.5))
    p.add(shapes.box(8, 4.4, 9, 0.2), "skin", (1, 0, 35), smooth=True)
    for i in range(4):
        x, bend = -2.4 + i * 2.2, 0.6 + 0.35 * i
        p.add(shapes.tube([(x, 0, 38), (x, -1.5 * bend, 43), (x + 0.4, -5.4 * bend, 45.5)], [1.4, 1.2, 0.8], 5), "skin", smooth=True)
    p.add(shapes.tube([(5, 0, 33), (8.4, -1.6, 37), (8.8, -3, 40.5)], [1.6, 1.3, 0.8], 5), "skin", smooth=True)
    _flesh(p, (0, 0, -1), 6.4, 15)
    p.add(shapes.cylinder(2.1, 14, 1.9, 6), "bone", (0, 0, -8), smooth=True)
    p.add(shapes.tube([(3, 0, -2), (5, 2, -9), (4, 3, -15)], [1.8, 1.2, 0.5], 5), "flesh", smooth=True)
    return _centred(p)


def gore():
    return [gore_skull(), gore_ribs(), gore_bone(), gore_meat(), gore_guts(), gore_arm()]
