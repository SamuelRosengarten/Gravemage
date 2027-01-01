"""Textured building kit in plain Python (no bpy): masonry, roofs, stairs, props. Centimetres, Z up, +X is up the screen.

A Part collects faces per material. The material name is also the name of the painting in Tools/Textures. Texture
coordinates come from the local shape before it is turned, so that courses of stone follow every wall.
"""

import math
import random

import deadkit
import rpg_mesh as shapes

# Size in cm that one repeat of each painting covers. Chosen so that a texel is about one pixel of the game's grid.
TILE = {
    "floor_flagstone": 620, "wall_brick": 360, "wall_trim": 240, "roof_tiles": 330, "wood_planks": 170,
    "cliff_rock": 640, "ground_grass": 460, "blood_water": 560, "bark_leaves": 210, "iron": 100,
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


def stone(sx, sy, sz, wear=0.05):
    """A block whose corners have been knocked about."""
    verts, faces = shapes.box(sx, sy, sz, 0.09)
    amount = min(sx, sy, sz) * wear
    return [tuple(c + random.uniform(-amount, amount) for c in v) for v in verts], faces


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


def wall(part, start, end, height, thick=60, base=0.0, crenels=False, ruin=0.0, material="wall_brick"):
    """Masonry between two points, with loose cap stones, quoins at the ends and a few blocks standing proud.

    ruin from 0 to 1 eats away the top towards the end of the wall.
    """
    length = math.dist(start, end)
    yaw = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    origin = (start[0], start[1], base)
    dark = lambda z: 0.62 + 0.38 * min(1.0, max(0.0, (z + height / 2) / 110))
    columns = max(1, round(length / 130))
    width = length / columns
    for i in range(columns):
        lost = ruin * height * (i / columns) ** 1.5 * random.uniform(0.6, 1.1)
        h = max(height * 0.25, height - lost)
        x = width * (i + 0.5)
        body = shapes.box(width + 1, thick, h, 0.0)
        part.add(body, material, _place(origin, x, 0, h / 2, yaw), (0, 0, yaw), shift=((x / TILE[material]) % 1, 0.0), shade=dark)
        stones = max(1, round(width / 62))
        for k in range(stones):
            if random.random() < 0.08 + ruin * 0.5:
                continue
            size = (width / stones - 3, thick + random.uniform(8, 18), random.uniform(20, 27))
            at = _place(origin, width * i + width * (k + 0.5) / stones, 0, h + size[2] / 2 - 3, yaw)
            part.add(stone(*size), "wall_trim", at, (random.uniform(-2, 2), random.uniform(-2, 2), yaw + random.uniform(-3, 3)))
        if crenels and i % 2 == 0 and lost < height * 0.2:
            for level in range(2):
                size = (width * 0.62 - level * 5, thick + 10, 34)
                part.add(stone(*size), "wall_trim", _place(origin, x, 0, h + 36 + level * 33, yaw), (0, 0, yaw + random.uniform(-2, 2)))
        for _ in range(2):
            if random.random() < 0.65:
                side = random.choice((-1, 1))
                at = _place(origin, x + random.uniform(-0.4, 0.4) * width, side * thick / 2, random.uniform(0.1, 0.9) * h, yaw)
                part.add(stone(random.uniform(34, 56), 14, random.uniform(20, 28)), "wall_trim", at, (0, 0, yaw))
    for x in (0, length):
        top = height * (1 - ruin * 0.8 * (x > 0))
        z, flip = 0.0, False
        while z < top - 15:
            size = (62 if flip else 46, thick + (10 if flip else 22), 36)
            part.add(stone(*size), "wall_trim", _place(origin, x, 0, z + 18, yaw), (0, 0, yaw))
            z, flip = z + 36, not flip


def stairs(part, at, width, steps, rise=25, run=34):
    """Climbs towards +X from `at`, which is the middle of the first edge."""
    for i in range(steps):
        height = rise * (i + 1)
        y = -width / 2
        part.add(shapes.box(run, width, height, 0.0), "wall_brick", (at[0] + run * (i + 0.5), at[1], at[2] + height / 2 - 4))
        while y < width / 2 - 10:
            w = min(random.uniform(60, 105), width / 2 - y)
            part.add(stone(run + 6, w - 3, 14, 0.09), "wall_trim", (at[0] + run * (i + 0.5) - 2, at[1] + y + w / 2, at[2] + height - 6))
            y += w


def arch(part, at, radius, thick, yaw=0.0, stones=13, block=44):
    """A half ring of wedge stones standing on `at`, spanning along its local X."""
    for i in range(stones):
        angle = math.pi * (i + 0.5) / stones
        width = math.pi * (radius + block / 2) / stones
        local = (math.cos(angle) * (radius + block / 2), 0, math.sin(angle) * (radius + block / 2))
        offset = shapes.rotate(local, (0, 0, yaw))
        shape = [shapes.rotate(v, (0, 90 - math.degrees(angle), 0)) for v in stone(width - 2, thick, block)[0]], stone(1, 1, 1)[1]
        part.add(shape, "wall_trim", tuple(a + b for a, b in zip(at, offset)), (0, 0, yaw))


def gable_roof(part, at, length, span, rise, yaw=0.0, over=35):
    """Ridge along local X. `at` is the middle of the building at the height of its eaves."""
    slope = math.hypot(span / 2 + over, rise * (1 + over / (span / 2)))
    angle = math.degrees(math.atan2(rise, span / 2))
    rows = max(3, round(slope / 34))
    for side in (-1, 1):
        for r in range(rows):
            # Overlapping courses, each lifted a little at its lower edge, give the roof a real silhouette.
            d = slope * (r + 0.5) / rows
            y = side * (d * math.cos(math.radians(angle)))
            z = rise - d * math.sin(math.radians(angle)) + 6
            offset = shapes.rotate((0, y, z), (0, 0, yaw))
            shape = shapes.box(length + 2 * over + random.uniform(-8, 8), slope / rows + 12, 9, 0.0)
            part.add(shape, "roof_tiles", tuple(a + b for a, b in zip(at, offset)), (-side * (angle - 5), 0, yaw), shift=(random.random(), r / 9))
    ridge = max(2, round((length + 2 * over) / 46))
    for i in range(ridge):
        x = -length / 2 - over + (length + 2 * over) * (i + 0.5) / ridge
        offset = shapes.rotate((x, 0, rise + 12), (0, 0, yaw))
        part.add(stone(42, 26, 20), "wall_trim", tuple(a + b for a, b in zip(at, offset)), (0, random.uniform(-4, 4), yaw))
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
    p = Part("Barrel")
    p.add(shapes.lathe([(0, 0), (30, 0), (39, 26), (41, 48), (39, 70), (30, 96), (0, 96)], 12), "wood_planks", smooth=False)
    for z in (14, 34, 62, 82):
        r = 41.5 - abs(z - 48) * 0.17
        p.add(shapes.lathe([(r - 3, z - 3), (r + 1.5, z - 3), (r + 1.5, z + 3), (r - 3, z + 3)], 12), "iron", tint=(0.12, 0.11, 0.13))
    return p


def crate():
    p = Part("Crate")
    p.add(shapes.box(78, 78, 74, 0.02), "wood_planks", (0, 0, 39))
    for x in (-37, 37):
        for y in (-37, 37):
            p.add(shapes.box(13, 13, 80, 0.06), "wood_planks", (x, y, 40), tint=(0.75, 0.7, 0.7))
    for z in (6, 74):
        for a, b in ((0, 38), (0, -38), (90, 38), (90, -38)):
            at = (0, b, z) if a == 0 else (b, 0, z)
            p.add(shapes.box(80, 11, 12, 0.06), "wood_planks", at, (0, 0, a), tint=(0.8, 0.74, 0.72))
    return p


def brazier():
    p = Part("Brazier")
    dark = (0.1, 0.09, 0.12)
    for i in range(3):
        a = math.radians(120 * i + 30)
        p.add(shapes.tube([(math.cos(a) * 34, math.sin(a) * 34, 0), (math.cos(a) * 14, math.sin(a) * 14, 34), (math.cos(a) * 26, math.sin(a) * 26, 62)], [4, 3.5, 3.5], 6), "iron", tint=dark)
    for i in range(12):
        a = math.radians(30 * i)
        c, s = math.cos(a), math.sin(a)
        p.add(shapes.tube([(c * 16, s * 16, 50), (c * 34, s * 34, 66), (c * 40, s * 40, 92), (c * 46, s * 46, 104)], [2.4, 2.4, 2.4, 1.6], 5), "iron", tint=dark)
    for r, z in ((36, 68), (42, 92)):
        p.add(shapes.lathe([(r - 2, z - 3), (r + 2.5, z - 3), (r + 2.5, z + 3), (r - 2, z + 3)], 14), "iron", tint=dark)
    for i in range(9):
        a, r = random.uniform(0, 6.28), random.uniform(0, 22)
        p.add(shapes.rock(11, 10, 8, i, 0.3, 6, 4), "ember", (math.cos(a) * r, math.sin(a) * r, 74 + random.uniform(-4, 6)))
    return p


def lantern():
    """Hangs from a bracket that points towards -X, away from a wall behind it. Origin at the wall."""
    p = Part("Lantern")
    dark = (0.09, 0.08, 0.1)
    p.add(shapes.tube([(0, 0, 0), (-14, 0, 9), (-32, 0, 10), (-40, 0, 2)], [3, 3, 2.5, 2], 6), "iron", tint=dark)
    p.add(shapes.tube([(0, 0, -26), (-24, 0, 8)], [2.2, 2], 5), "iron", tint=dark)
    p.add(shapes.box(15, 15, 24, 0.05), "lamp", (-40, 0, -24))
    p.add(shapes.cone(15, 13, 6), "iron", (-40, 0, -11), tint=dark)
    p.add(shapes.box(19, 19, 4, 0.05), "iron", (-40, 0, -37), tint=dark)
    for x in (-8, 8):
        for y in (-8, 8):
            p.add(shapes.box(2.6, 2.6, 26, 0.0), "iron", (-40 + x, y, -24), tint=dark)
    return p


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
    p = Part(f"Rubble{seed}")
    rng = random.Random(seed)
    for i in range(15):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 75) * rng.uniform(0.4, 1)
        s = rng.uniform(0.5, 1.25) * (1.3 - r / 90)
        at = (math.cos(a) * r, math.sin(a) * r, 9 * s + max(0, 20 - r * 0.5) * rng.random())
        p.add(stone(38 * s, 28 * s, 20 * s, 0.13), "wall_trim", at, (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 360)))
    return p


def pine(seed, height=620):
    """Crossed boughs around a trunk. Every bough is a drooping textured wedge, for a ragged outline."""
    p = Part(f"Pine{seed}")
    rng = random.Random(seed)
    p.add(shapes.cylinder(17, height * 0.55, 8, 8), "wood_planks", (0, 0, -10), tint=(0.5, 0.42, 0.42))
    z, tier = height * 0.13, 0
    while z < height * 0.97:
        f = (z / height - 0.13) / 0.87
        reach = (1 - f) ** 0.85 * height * 0.27 + 14
        count = max(5, int(11 * (1 - f * 0.5)))
        for i in range(count):
            a = 2 * math.pi * (i + 0.5 * (tier % 2)) / count + rng.uniform(-0.16, 0.16)
            r, w, droop = reach * rng.uniform(0.78, 1.15), reach * rng.uniform(0.3, 0.44), reach * rng.uniform(0.28, 0.5)
            root, mid, tip = (0, 0, z + reach * 0.24), (r * 0.6, 0, z + reach * 0.1), (r, 0, z - droop)
            verts = [root, (mid[0], -w, mid[2] - droop * 0.55), tip, (mid[0], w, mid[2] - droop * 0.55), (mid[0], 0, mid[2] + 9), (mid[0] * 0.7, 0, z - droop * 0.5)]
            faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
            shade = lambda q, z=z, d=droop, s=reach: 0.42 + 0.58 * min(1.0, max(0.0, (q - z + d) / (d + s * 0.3)))
            p.add((verts, faces), "bark_leaves", (0, 0, 0), (0, 0, math.degrees(a)), shade=shade)
        z += reach * 0.36 + 13
        tier += 1
    return p


# The castle's cruelty. Note that cylinders and cones stand on their origin, while boxes, balls and rocks are centred on it.

IRON, OLD_WOOD = (0.1, 0.09, 0.11), (0.62, 0.52, 0.5)


def skull(part, at, size=1.0, yaw=0.0, lean=0.0):
    """Faces -X at yaw 0, towards the camera."""
    def put(shape, material, offset, tint=(1, 1, 1)):
        moved = shapes.rotate(tuple(c * size for c in offset), (0, lean, yaw))
        verts, faces = shape
        part.add(([tuple(c * size for c in v) for v in verts], faces), material, tuple(a + b for a, b in zip(at, moved)), (0, lean, yaw), tint=tint, smooth=True)

    put(shapes.ball(12, 10.5, 11, 10, 7), "bone", (0, 0, 13))
    put(shapes.box(11, 11, 8, 0.2), "bone", (-5, 0, 4))
    for side in (-1, 1):
        put(shapes.ball(3.4, 3.2, 3.6, 7, 5), "iron", (-10.2, side * 4.2, 12.5), (0.02, 0.015, 0.02))
    put(shapes.box(2, 2.6, 3.4, 0.1), "iron", (-11.2, 0, 7.8), (0.02, 0.015, 0.02))


def bone_stick(part, at, length, rot):
    foot = shapes.rotate((0, 0, -length / 2), rot)
    part.add(shapes.cylinder(2.1, length, 2.1, 6), "bone", tuple(a + b for a, b in zip(at, foot)), rot, smooth=True)
    for side in (-1, 1):
        end = shapes.rotate((0, 0, side * length / 2), rot)
        part.add(shapes.ball(3.6, 3.6, 3.0, 6, 4), "bone", tuple(a + b for a, b in zip(at, end)), smooth=True)


def gibbet():
    """A post with an arm, and a cage in which somebody was forgotten."""
    p = Part("Gibbet")
    p.add(shapes.box(22, 22, 330, 0.05), "wood_planks", (0, 0, 165), (0, 1.5, 0), tint=OLD_WOOD)
    p.add(shapes.box(18, 150, 18, 0.05), "wood_planks", (6, 58, 318), tint=OLD_WOOD)
    p.add(shapes.box(13, 86, 13, 0.05), "wood_planks", (5, 34, 284), (42, 0, 0), tint=OLD_WOOD)
    for a in range(0, 360, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.add(shapes.box(46, 15, 15, 0.08), "wood_planks", (c * 22, s * 22, 14), (0, 24, a), tint=OLD_WOOD)
    x, y, top = 6, 116, 268
    for i in range(5):
        p.add(shapes.tube([(x, y, 310 - i * 9), (x, y, 303 - i * 9)], [2.2, 2.2], 5), "iron", tint=IRON)
    for r, z in ((8, top), (27, top - 22), (30, top - 66), (29, top - 112), (20, top - 128)):
        p.add(shapes.lathe([(r - 2, z - 2), (r + 2, z - 2), (r + 2, z + 2), (r - 2, z + 2)], 12), "iron", (x, y, 0), tint=IRON)
    for i in range(9):
        a = math.tau * i / 9
        path = [(x + math.cos(a) * r, y + math.sin(a) * r, z) for r, z in ((8, top), (27, top - 22), (30, top - 66), (29, top - 112), (20, top - 128))]
        p.add(shapes.tube(path, [1.5] * 5, 4), "iron", tint=IRON)
    # His legs went through the bars, and then he went
    at = lambda a, b, c: (x + a, y + b, top - 126 + c)
    deadkit.lay(p, {"head": at(-13, 8, 80), "neck": at(-4, 2, 66), "hip": at(6, 0, 10), "elbowL": at(-10, -23, 40), "elbowR": at(-2, 24, 40), "handL": at(-34, -20, 30), "handR": at(-18, 20, 12),
                    "kneeL": at(-34, -12, 15), "kneeR": at(-33, 13, 20), "footL": at(-38, -13, -24), "footR": at(-41, 15, -18)}, 2, deadkit.HEAP, (0.5, 0.42, 0.42), yaw=12, droop=40)
    return p


def spike(seed):
    """A sharpened stake with a head on it, and what dripped down."""
    p = Part(f"Spike{seed}")
    rng = random.Random(seed)
    height = rng.uniform(120, 175)
    p.add(shapes.cylinder(5.5, height, 2.5, 7), "wood_planks", (0, 0, 0), tint=(0.5, 0.36, 0.36))
    deadkit.head(p, seed, (0, 0, height - 12), rng.uniform(-25, 25), rng.uniform(-6, 14), 1.05)
    p.add(shapes.cylinder(6.4, height * 0.4, 5.5, 7), "cloth", (0, 0, height * 0.5), tint=(0.5, 0.35, 0.35))
    for i in range(5):
        p.add(stone(18, 15, 10, 0.12), "wall_trim", (rng.uniform(-16, 16), rng.uniform(-16, 16), 4), (0, 0, rng.uniform(0, 90)))
    return p


def wheel():
    """A breaking wheel on its post, tilted towards the camera."""
    p = Part("Wheel")
    p.add(shapes.box(24, 24, 210, 0.06), "wood_planks", (0, 0, 105), tint=OLD_WOOD)
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.add(shapes.box(60, 16, 16, 0.08), "wood_planks", (c * 24, s * 24, 18), (0, 30, a), tint=OLD_WOOD)
    centre, tilt = (-16, 0, 218), (0, -58, 0)

    def put(shape, material, offset, rot=(0, 0, 0), tint=OLD_WOOD):
        verts, faces = shape
        turned = [shapes.rotate(tuple(a + b for a, b in zip(shapes.rotate(v, rot), offset)), tilt) for v in verts]
        p.add((turned, faces), material, centre, tint=tint)

    for i in range(14):
        a = math.tau * i / 14
        put(shapes.box(13, 42, 17, 0.08), "wood_planks", (math.cos(a) * 86, math.sin(a) * 86, 0), (0, 0, math.degrees(a)))
    for i in range(8):
        a = math.tau * i / 8
        put(shapes.box(82, 8, 8, 0.05), "wood_planks", (math.cos(a) * 44, math.sin(a) * 44, 0), (0, 0, math.degrees(a)))
    put(shapes.cylinder(15, 26, 15, 10), "iron", (0, 0, -11), tint=IRON)
    # Every limb was broken first, and then braided through the spokes
    at = lambda *q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), centre))
    deadkit.lay(p, {"head": at(56, 9, 22), "neck": at(42, 0, 21), "hip": at(-16, 0, 20), "elbowL": at(44, -46, 13), "elbowR": at(22, 47, 14), "handL": at(70, -62, -8), "handR": at(46, 74, -6),
                    "kneeL": at(-38, -34, 20), "kneeR": at(-50, 26, 19), "footL": at(-66, -62, -4), "footR": at(-88, 40, -2)}, 1, tint=(0.56, 0.4, 0.38), lost=("handL",), yaw=-15, lean=-10)
    return p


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
    p = Part(f"Candles{seed}")
    rng = random.Random(seed + 40)
    for i in range(rng.randint(5, 8)):
        a, r, h = rng.uniform(0, math.tau), rng.uniform(3, 24), rng.uniform(9, 30)
        x, y = math.cos(a) * r, math.sin(a) * r
        p.add(shapes.cylinder(3.6, h, 3.2, 7), "wax", (x, y, 0))
        p.add(shapes.cylinder(6.5, 2.2, 5.5, 8), "wax", (x, y, 0))
        p.add(shapes.ball(1.6, 1.6, 4.2, 6, 5), "lamp", (x, y, h + 4.5))
    return p


def dead_tree(seed, height=430):
    """Black, clawing branches with a few blood-red leaves left."""
    p = Part(f"DeadTree{seed}")
    rng = random.Random(seed + 7)

    def branch(at, direction, length, radius, depth):
        points, radii = [at], [radius]
        for k in range(1, 4):
            direction = [c + rng.uniform(-0.3, 0.3) for c in direction]
            size = math.sqrt(sum(c * c for c in direction))
            direction = [c / size for c in direction]
            at = tuple(a + c * length / 3 for a, c in zip(at, direction))
            points.append(at)
            radii.append(radius * (1 - k * 0.24))
        p.add(shapes.tube(points, radii, 6), "wood_planks", tint=(0.3, 0.25, 0.28))
        if depth == 0:
            for _ in range(5):
                c = [q + rng.uniform(-24, 24) for q in points[-1]]
                p.add(([(0, -7, 0), (9, 0, 3), (0, 7, 0), (-9, 0, -3), (0, 0, 5)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]), "cloth", c, (rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 360)), tint=(0.8, 0.5, 0.5))
            return
        for _ in range(rng.randint(3, 4)):
            bent = [direction[0] + rng.uniform(-0.95, 0.95), direction[1] + rng.uniform(-0.95, 0.95), direction[2] + rng.uniform(-0.1, 0.5)]
            branch(rng.choice(points[2:]), bent, length * rng.uniform(0.55, 0.75), radius * 0.45, depth - 1)

    branch((0, 0, -10), [0.05, 0.05, 1.0], height * 0.62, 24, 2)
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
