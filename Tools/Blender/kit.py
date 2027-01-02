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
    """Masonry between two points: a painted face, and where the outline is, real stones: a course under the crown, loose cap stones,
    quoins at the ends and a few blocks that stand proud.

    ruin from 0 to 1 eats away the top towards the end of the wall.
    """
    import growth  # It builds on this module

    length = math.dist(start, end)
    yaw = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    origin, own = (start[0], start[1], base), growth.own_rng((*start, base), (*end, height))
    dark = lambda z: 0.62 + 0.38 * min(1.0, max(0.0, (z + height / 2) / 110))
    columns = max(1, round(length / 130))
    width = length / columns

    def lay(size, at, rot, rough=1, crown=False):
        """The crown makes the outline, so its stones are the finer ones."""
        if crown:
            growth.hewn(part, size, at, rot, own, wear=1.2, cell=60, chips=rough)
        else:
            growth.ashlar(part, size, at, rot, own, chips=rough + 1)

    for i in range(columns):
        lost = ruin * height * (i / columns) ** 1.5 * random.uniform(0.6, 1.1)
        h = max(height * 0.25, height - lost)
        x = width * (i + 0.5)
        body = shapes.box(width + 1, thick, h, 0.0)
        part.add(body, material, _place(origin, x, 0, h / 2, yaw), (0, 0, yaw), shift=((x / TILE[material]) % 1, 0.0), shade=dark)
        broken = lost > 20
        stones = max(1, round(width / 62))
        for k in range(stones):
            if random.random() < 0.08 + ruin * 0.5:
                continue
            size = (width / stones - 1.5, thick + random.uniform(8, 18), random.uniform(20, 27))
            at = _place(origin, width * i + width * (k + 0.5) / stones, 0, h + size[2] / 2 - 3, yaw)
            lay(size, at, (random.uniform(-2, 2), random.uniform(-2, 2), yaw + random.uniform(-3, 3)), 3 if broken else 1, True)
        # The course under them, in the bond of the wall
        if h > 90:
            for k in range(stones):
                size = (width / stones - 2, thick + own.uniform(3, 9), 31)
                lay(size, _place(origin, width * i + width * (k + (0.5 if stones > 1 and i % 2 else 0.45)) / stones, 0, h - 18, yaw), (0, 0, yaw + own.uniform(-0.8, 0.8)), 1)
        if crenels and i % 2 == 0 and lost < height * 0.2:
            for level in range(2):
                size = (width * 0.62 - level * 5, thick + 10, 34)
                lay(size, _place(origin, x, 0, h + 36 + level * 33, yaw), (0, 0, yaw + random.uniform(-2, 2)), 1, True)
        for _ in range(2):
            if random.random() < 0.65:
                side = random.choice((-1, 1))
                at = _place(origin, x + random.uniform(-0.4, 0.4) * width, side * thick / 2, random.uniform(0.1, 0.9) * h, yaw)
                lay((random.uniform(34, 56), 14, random.uniform(20, 28)), at, (0, 0, yaw))
    for x in (0, length):
        top = height * (1 - ruin * 0.8 * (x > 0))
        z, flip = 0.0, False
        while z < top - 15:
            size = (62 if flip else 46, thick + (10 if flip else 22), 35)
            lay(size, _place(origin, x, 0, z + 18, yaw), (0, 0, yaw), 1)
            z, flip = z + 36, not flip


def stairs(part, at, width, steps, rise=25, run=34):
    """Climbs towards +X from `at`, which is the middle of the first edge."""
    import growth  # It builds on this module

    own = growth.own_rng(at, (width, steps))
    for i in range(steps):
        height = rise * (i + 1)
        y = -width / 2
        part.add(shapes.box(run, width, height, 0.0), "wall_brick", (at[0] + run * (i + 0.5), at[1], at[2] + height / 2 - 4))
        while y < width / 2 - 10:
            w = min(random.uniform(60, 105), width / 2 - y)
            growth.hewn(part, (run + 6, w - 1.5, 15), (at[0] + run * (i + 0.5) - 2, at[1] + y + w / 2, at[2] + height - 6.5), (0, own.uniform(-0.8, 0.8), 0), own, wear=1.4, cell=50, chips=1)
            y += w


def arch(part, at, radius, thick, yaw=0.0, stones=13, block=44):
    """A half ring of wedge stones standing on `at`, spanning along its local X."""
    import growth  # It builds on this module

    own = growth.own_rng(at, (radius, thick, stones))
    for i in range(stones):
        angle = math.pi * (i + 0.5) / stones
        middle = radius + block / 2
        width, deep = math.pi * middle / stones, block * own.uniform(0.95, 1.08)
        taper = lambda q, w=width, a=angle: shapes.rotate((q[0] * (1 + q[2] / middle), q[1], q[2]), (0, 90 - math.degrees(a), 0))
        local = (math.cos(angle) * middle, 0, math.sin(angle) * middle)
        set_ = lambda q, taper=taper, local=local: tuple(a + b for a, b in zip(at, shapes.rotate(tuple(a + b for a, b in zip(taper(q), local)), (0, 0, yaw))))
        # Wedges: wider outside than inside, and the keystone stands out
        growth.hewn(part, (width - 1.5, thick * own.uniform(1.0, 1.06) * (1.12 if i == stones // 2 else 1), deep), (0, 0, 0), (0, 0, 0), own, wear=1.2, cell=40, chips=1, place=set_)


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
    import growth  # It builds on this module

    p, rng = Part("Barrel"), random.Random(213)
    staves, across = 16, (0.06, 0.5, 0.94)
    tone, lift = [rng.uniform(0.78, 1.0) for _ in range(staves)], [rng.uniform(-1.3, 1.3) for _ in range(staves)]
    rows = ((29, 0), (34.5, 13), (39, 28), (41, 48), (39, 68), (34.5, 83), (30, 97))
    verts, colours, faces, n = [], [], [], staves * 4
    for k, (r, z) in enumerate(rows):
        for i in range(staves):
            for t, deep, shade in ((0.0, 1.6, 0.25), (across[0], 0, 0.9), (across[1], -0.3, 1.0), (across[2], 0, 0.9)):
                a = math.tau * (i + t) / staves
                verts.append((math.cos(a) * (r - deep), math.sin(a) * (r - deep), z + lift[i] * (k == 6)))
                colours.append(shade * tone[i] * (0.62 + 0.38 * min(1, z / 30)))
    faces = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(len(rows) - 1) for i in range(n)]
    growth.put(p, verts, faces, "wood_planks", None, colours, 40, rng=rng)
    verts, faces = shapes.lathe([(0, 91), (27, 91), (27.5, 97), (30, 97)], 24)
    growth.solid(p, (verts, [f[::-1] for f in faces[:-1]]), "wood_planks", tint=(0.72, 0.66, 0.64), rng=rng)
    for z in (9, 25, 71, 87):
        r = 41.6 - ((z - 48) / 48) ** 2 * 11.2
        growth.solid(p, shapes.lathe([(r - 3, z - 3.4), (r + 0.9, z - 3.2), (r + 1.3, z), (r + 0.9, z + 3.2), (r - 3, z + 3.4)], 28), "iron", tint=(0.12, 0.11, 0.13), sharp=50, rng=rng)
        a = 2.6 + z * 0.03
        growth.nails(p, [(math.cos(a) * (r + 1), math.sin(a) * (r + 1), z)], rng, 2, (0.2, 0.19, 0.22), (0, 90, math.degrees(a)))
    return p


def crate():
    """Boards on a frame with a brace across every side, held by nails and iron corners."""
    import growth  # It builds on this module

    p, rng = Part("Crate"), random.Random(222)
    p.add(shapes.box(70, 70, 66, 0.0), "wood_planks", (0, 0, 38), shift=(0, 0), tint=(0.1, 0.09, 0.09))
    for yaw in (0, 90, 180, 270):
        turn = lambda q, yaw=yaw: shapes.rotate(q, (0, 0, yaw))
        for i in range(4):
            tone = rng.uniform(0.8, 1.0)
            growth.plank(p, (5, 74, 16.6), (37 + rng.uniform(-0.6, 0.6), 0, 12.5 + i * 17.6), rng=rng, tint=(tone, tone * 0.96, tone * 0.94), place=turn)
        for side in (-1, 1):
            growth.plank(p, (5, 11, 80), (41, side * 35.5, 40), rng=rng, tint=(0.75, 0.7, 0.7), place=turn)
        for z in (6, 74):
            growth.plank(p, (5, 62, 11), (41, 0, z), rng=rng, tint=(0.8, 0.74, 0.72), place=turn)
        growth.plank(p, (4, 82, 10), (41, 0, 40), (41 if yaw % 180 else -41, 0, 0), rng, (0.72, 0.66, 0.65), place=turn)
        spots = [turn((43.4, y, z)) for y in (-35.5, 35.5) for z in (7, 24, 56, 73)]
        growth.nails(p, spots, rng, 1.8, way=(0, 90, yaw))
    for i in range(4):
        tone = rng.uniform(0.84, 1.0)
        growth.plank(p, (76, 18, 5), (0, -28.5 + i * 19, 76 + rng.uniform(-0.5, 0.5)), rng=rng, tint=(tone, tone * 0.96, tone * 0.94))
    for x in (-34, 34):
        growth.plank(p, (11, 82, 5), (x, 0, 80), rng=rng, tint=(0.78, 0.72, 0.71))
        growth.nails(p, [(x, y, 82.4) for y in (-28, -9, 10, 29)], rng, 1.8)
    return p


def brazier():
    """A basket of iron on three bent legs, full of coals."""
    import growth  # It builds on this module

    p, rng = Part("Brazier"), random.Random(267)
    dark = (0.1, 0.09, 0.12)
    iron = lambda shape, at=(0, 0, 0), rot=(0, 0, 0), sharp=40: growth.solid(p, shape, "iron", at, rot, dark, None, sharp, rng)
    for i in range(3):
        a = math.radians(120 * i + 30)
        c, s = math.cos(a), math.sin(a)
        leg = growth.path([(c * r, s * r, z) for r, z in ((45, 3), (37, 5), (24, 24), (15, 42), (24, 60), (31, 72))], 3)
        iron(shapes.tube(leg, [3.2] + [3.8] * 12 + [3.4, 3.0, 2.8], 7), sharp=None)
        growth.hewn(p, (15, 13, 5), (c * 43, s * 43, 2.5), (0, 0, math.degrees(a)), rng, "iron", dark, 0.5, 30, 0)
        iron(shapes.ball(5.2, 5.2, 5.2, 9, 6), (c * 15, s * 15, 42), sharp=None)
    iron(shapes.lathe([(0, 33), (4, 34), (6, 40), (4, 45), (9, 48), (20, 51), (31, 60), (33, 66), (30, 66), (19, 55), (0, 52)], 20))
    for i in range(12):
        a = math.radians(30 * i)
        c, s = math.cos(a), math.sin(a)
        bar = growth.path([(c * r, s * r, z) for r, z in ((27, 57), (37, 70), (41, 88), (45, 100), (50, 107))], 1)
        iron(shapes.tube(bar, [2.6, 2.6, 2.5, 2.2, 0], 6), sharp=None)
    for r, z, high in ((38.5, 71, 4), (43.5, 92, 5)):
        # Hollow: one looks into the basket
        growth.hoop(p, (0, 0, z), r - 1.6, 4.8, 2 * high, rng, tint=dark)
        for i in range(12):
            a = math.radians(30 * i)
            growth.nails(p, [(math.cos(a) * (r + 3), math.sin(a) * (r + 3), z)], rng, 1.9, (0.17, 0.16, 0.2), (0, 90, math.degrees(a)))
    growth.solid(p, shapes.dome(36, 36, 14, 14, 3), "iron", (0, 0, 64), tint=(0.05, 0.035, 0.04), sharp=None, rng=rng)
    for i in range(21):
        a, r = i * 2.4, 32 * math.sqrt((i + 0.5) / 21)
        s = rng.uniform(7, 11)
        growth.solid(p, shapes.rock(s * 1.15, s, s * 0.8, i, 0.24, 6, 4), "ember" if i % 4 else "iron", (math.cos(a) * r, math.sin(a) * r, 76 - r * 0.16 + rng.uniform(-2, 5)), (rng.uniform(-30, 30), 0, rng.uniform(0, 360)), (1, 1, 1) if i % 4 else (0.05, 0.04, 0.045), sharp=25, rng=rng)
    return p


def lantern():
    """Hangs from a bracket that points towards -X, away from a wall behind it. Origin at the wall."""
    import growth  # It builds on this module

    p, rng = Part("Lantern"), random.Random(285)
    dark = (0.09, 0.08, 0.1)
    growth.hewn(p, (4, 11, 46), (0, 0, -8), (0, 0, 0), rng, "iron", dark, 0.4, 20, 0)
    growth.nails(p, [(-2.2, 0, z) for z in (9, -25)], rng, 2.4, (0.2, 0.19, 0.22), (0, -90, 0))
    bar = lambda points, radii, steps=3: growth.solid(p, shapes.tube(growth.path(points, steps), [growth.along(radii, i / (steps * (len(points) - 1))) for i in range(steps * (len(points) - 1) + 1)], 7), "iron", tint=dark, sharp=None, rng=rng)
    bar([(0, 0, 4), (-16, 0, 11), (-34, 0, 12), (-45, 0, 8), (-47, 0, 1), (-43, 0, -1)], [2.8, 2.6, 2.4, 2, 1.5, 1.2])
    bar([(0, 0, -24), (-10, 0, -16), (-15, 0, -4), (-22, 0, 4), (-27, 0, 11)], [2.4, 2.2, 1.9, 1.7, 1.4])
    bar([(-15, 0, -4), (-19, 0, -7), (-17, 0, -11), (-13, 0, -9)], [1.6, 1.5, 1.3, 0.8], 2)
    growth.lantern(p, (-40, 0, -21), rng, 0.86, dark)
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
    """Broken blocks of a wall, the big ones below, with splinters around them."""
    import growth  # It builds on this module

    p = Part(f"Rubble{seed}")
    rng, own = random.Random(seed), random.Random(seed + 3130)
    for i in range(15):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 75) * rng.uniform(0.4, 1)
        s = rng.uniform(0.5, 1.25) * (1.3 - r / 90)
        at = (math.cos(a) * r, math.sin(a) * r, 9 * s + max(0, 20 - r * 0.5) * rng.random())
        size, rot = (40 * s, 30 * s, 22 * s), (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 360))
        if s > 0.75 and i % 2:
            growth.hewn(p, size, at, rot, own, tint=(0.92, 0.9, 0.92), wear=1.3, cell=14, chips=4)
        else:
            growth.broken_stone(p, tuple(c * 1.1 for c in size), at, rot, own)
    for i in range(12):
        a, r, s = own.uniform(0, 6.28), own.uniform(30, 92), own.uniform(4, 8)
        growth.solid(p, shapes.rock(s, s * 0.8, s * 0.6, seed * 20 + i, 0.25, 6, 4), "wall_trim", (math.cos(a) * r, math.sin(a) * r, s * 0.2), (0, 0, a * 90), (0.8, 0.78, 0.82), sharp=25, rng=own)
    return p


def pine(seed, height=620):
    """Layers of drooping boughs made of needle sprays, around a trunk with flaring roots. See growth.py."""
    import growth  # It builds on this module

    p = Part(f"Pine{seed}")
    growth.pine(p, random.Random(seed), height)
    return p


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
    import growth  # It builds on this module

    p, rng = Part("Gibbet"), random.Random(360)
    beam = lambda a, b, size, **more: growth.timber(p, a, b, size, rng, OLD_WOOD, **more)
    beam((-4, 0, -6), (4, 0, 336), 24, steps=7)
    beam((6, -20, 318), (6, 138, 318), 19, steps=5)
    beam((5, 6, 250), (5, 74, 311), 14)
    beam((5, 1, 268), (5, -14, 310), 11)
    for a in range(0, 360, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        beam((c * 52, s * 52, 1), (c * 8, s * 8, 40), 14)
        growth.small_stone(p, (c * 24 - s * 22, s * 24 + c * 22, 2), (14, 12, 9), rng, "wall_trim", (0.9, 0.88, 0.92), sides=9, rings=6)
    for z, tilt in ((52, 0), (246, 0), (300, 0)):
        growth.strap(p, (24, 24), (-4 + 8 * z / 340, 0, z), rng)
    growth.strap(p, (19, 19), (6, 102, 318), rng, (90, 0, 0))
    for y, z in ((10, 253), (68, 306)):  # Pegs of the brace
        growth.solid(p, shapes.cylinder(2.3, 20, 2.0, 8), "wood_planks", (-7, y, z), (0, 90, 0), (0.9, 0.78, 0.72), rng=rng)
    x, y, top = 6, 116, 268
    iron = lambda shape, at=(0, 0, 0), sharp=40: growth.solid(p, shape, "iron", at, (0, 0, 0), IRON, None, sharp, rng)
    growth.links(p, (x, y, 312), (x, y, top + 6), rng, 13)
    profile = ((3, top + 6), (9, top + 1), (21, top - 9), (28, top - 24), (30, top - 66), (29, top - 104), (25, top - 120), (16, top - 129))
    for r, z, high in ((9, top + 1, 2.4), (28, top - 24, 3.4), (30.4, top - 66, 3.4), (28.6, top - 106, 3.4)):
        growth.hoop(p, (x, y, z), r - 0.8, 3, 2 * high, rng, tint=IRON, sides=20)
    iron(shapes.lathe([(0, -3), (17, -3), (18, 0), (17, 2), (0, 2)], 18), (x, y, top - 129))
    for i in range(10):
        a = math.tau * i / 10
        bar = growth.path([(x + math.cos(a) * r, y + math.sin(a) * r, z) for r, z in profile], 2)
        iron(shapes.tube(bar, [1.7] * len(bar), 5), sharp=None)
        growth.nails(p, [(x + math.cos(a) * (r + 2.2), y + math.sin(a) * (r + 2.2), z) for r, z in ((28, top - 24), (30.4, top - 66))], rng, 1.6, (0.17, 0.16, 0.19), (0, 90, math.degrees(a)))
    # His legs went through the bars, and then he went
    at = lambda a, b, c: (x + a, y + b, top - 126 + c)
    deadkit.lay(p, {"head": at(-13, 8, 80), "neck": at(-4, 2, 66), "hip": at(6, 0, 10), "elbowL": at(-10, -23, 40), "elbowR": at(-2, 24, 40), "handL": at(-34, -20, 30), "handR": at(-18, 20, 12),
                    "kneeL": at(-34, -12, 15), "kneeR": at(-33, 13, 20), "footL": at(-38, -13, -24), "footR": at(-41, 15, -18)}, 2, deadkit.HEAP, (0.5, 0.42, 0.42), yaw=12, droop=40)
    return p


def spike(seed):
    """A sharpened stake with a head on it, and what dripped down."""
    import growth  # It builds on this module

    p = Part(f"Spike{seed}")
    rng, own = random.Random(seed), random.Random(seed + 3850)
    height = rng.uniform(120, 175)
    bend = own.uniform(-3, 3)
    centre = lambda z: (bend * math.sin(z / height * 3), 0)
    radius = lambda z: 7.2 - 3.2 * z / height
    line = [(*centre(z), z) for z in (height * k / 10 for k in range(11))]
    growth.bole(p, [(0, 0, -6)] + line, [7.4, 6.6, 5.6, 4.6, 4.0], 11, 0.14, own, "wood_planks", (0.55, 0.42, 0.4), knots=((0.3, own.uniform(2, 4), 4), (0.56, own.uniform(2, 4), 3.4)))
    deadkit.head(p, seed, (0, 0, height - 12), rng.uniform(-25, 25), rng.uniform(-6, 14), 1.05)
    growth.drip(p, centre, radius, height - 9, height * 0.36, own, tint=(0.24, 0.1, 0.1), sides=14)
    for i in range(7):
        a = math.tau * i / 7 + own.uniform(-0.3, 0.3)
        growth.broken_stone(p, (own.uniform(18, 25), own.uniform(14, 20), own.uniform(11, 16)), (math.cos(a) * 15, math.sin(a) * 15, 4), (own.uniform(-15, 15), own.uniform(-15, 15), math.degrees(a)), own, tint=(0.9, 0.88, 0.92), sides=9, rings=6)
    return p


def wheel():
    """A breaking wheel on its post, tilted towards the camera."""
    import growth  # It builds on this module

    p, rng = Part("Wheel"), random.Random(398)
    growth.timber(p, (0, 0, -6), (0, 0, 212), 25, rng, OLD_WOOD, steps=5)
    for z in (46, 190):
        growth.strap(p, (25, 25), (0, 0, z), rng)
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        growth.timber(p, (c * 62, s * 62, 1), (c * 8, s * 8, 46), 15, rng, OLD_WOOD)
        growth.small_stone(p, (c * 28 - s * 24, s * 28 + c * 24, 2), (15, 13, 9), rng, "wall_trim", (0.9, 0.88, 0.92), sides=9, rings=6)
    centre, tilt = (-16, 0, 218), (0, -58, 0)
    place = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), centre))

    def ring(inner, outer, half, n, material, color, wear, sharp=40):
        """A hoop that lies flat before it is tilted. The seams of the felloes are dark."""
        verts, light = [], []
        for i in range(n):
            a, r0, r1 = math.tau * i / n, inner + rng.uniform(-wear, wear), outer + rng.uniform(-wear, wear)
            b = (r1 - r0) * 0.16 if wear else 0.4
            verts += [place((math.cos(a) * r, math.sin(a) * r, z)) for r, z in ((r0, half - b), (r0, -half + b), (r0 + b, -half), (r1 - b, -half), (r1, -half + b), (r1, half - b), (r1 - b, half), (r0 + b, half))]
            light += [0.5 if wear and i % 5 == 0 else 1.0] * 8
        growth.put(p, verts, [(8 * i + k, 8 * ((i + 1) % n) + k, 8 * ((i + 1) % n) + (k + 1) % 8, 8 * i + (k + 1) % 8) for i in range(n) for k in range(8)], material, None, light, sharp, color, rng=rng)

    ring(79, 94, 8.5, 40, "wood_planks", OLD_WOOD, 0.5)
    ring(93.4, 96.4, 6.5, 40, "iron", IRON, 0.0)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        growth.nails(p, [place((math.cos(a) * 86.5, math.sin(a) * 86.5, 8.4))], rng, 2.6, (0.18, 0.17, 0.2), tilt)
        a = math.tau * i / 8
        spoke = shapes.tube([(math.cos(a) * r, math.sin(a) * r, 0) for r in (9, 22, 50, 82)], [6.4, 5.4, 4.2, 5.4], 8)
        growth.put(p, [place(v) for v in spoke[0]], spoke[1], "wood_planks", None, None, 50, tuple(c * rng.uniform(0.85, 1) for c in OLD_WOOD), rng=rng)
    hub = shapes.lathe([(0, -15), (11, -15), (13, -12), (17, -9), (17, 8), (13, 11), (11, 15), (6, 17), (0, 17)], 16)
    growth.put(p, [place(v) for v in hub[0]], hub[1], "iron", None, None, 40, IRON, rng=rng)
    # Every limb was broken first, and then braided through the spokes
    at = lambda *q: tuple(a + b for a, b in zip(shapes.rotate(q, tilt), centre))
    deadkit.lay(p, {"head": at(56, 9, 22), "neck": at(42, 0, 21), "hip": at(-16, 0, 20), "elbowL": at(44, -46, 13), "elbowR": at(22, 47, 14), "handL": at(70, -62, -8), "handR": at(46, 74, -6),
                    "kneeL": at(-38, -34, 20), "kneeR": at(-50, 26, 19), "footL": at(-66, -62, -4), "footR": at(-88, 40, -2)}, 1, tint=(0.56, 0.4, 0.38), lost=("handL",), yaw=-15, lean=-10)
    for q in ((30, 33, 9), (-44, -49, 7), (-62, 32, 7)):
        growth.lashing(p, at(*q), 6.5, rng, (0, tilt[1] + 90, 0), 3, 1.4, (0.7, 0.58, 0.44))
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
    """Candles of many nights in one puddle of wax."""
    import growth  # It builds on this module

    p = Part(f"Candles{seed}")
    rng, own = random.Random(seed + 40), random.Random(seed + 4490)
    spots = []
    for i in range(rng.randint(5, 8)):
        a, r, h = rng.uniform(0, math.tau), rng.uniform(3, 24), rng.uniform(9, 30)
        x, y = math.cos(a) * r, math.sin(a) * r
        spots.append((x, y))
        growth.candle(p, (x, y, 0), h, 3.6, own)
    # Where two burned next to each other, their wax ran together
    n, verts = 22, []
    for r, z in ((1.0, -0.4), (0.9, 1.1), (0.6, 1.7)):
        for i in range(n):
            a = math.tau * i / n
            far = max(max(0.0, x * math.cos(a) + y * math.sin(a)) * math.exp(-((x * math.sin(a) - y * math.cos(a)) / 9) ** 2) for x, y in spots) + 8
            verts.append((math.cos(a) * far * r, math.sin(a) * far * r, z))
    growth.put(p, verts, [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))], "wax", None, [0.7] * n + [0.9] * 2 * n, None, rng=own)
    return p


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
