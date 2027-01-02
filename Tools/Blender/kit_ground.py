"""Life for every stage, in plain Python (no bpy): what grows on the ground and over edges, and what the wind can swing.

A stage calls it at the very end of its build(), because the kits draw from the shared random numbers:

    kit_ground.hang(s)                                   marks ropes and those who hang from them
    kit_ground.strew(s, seed, area, edge, ground, mood)  covers the ground and every edge of stone with plants, pebbles and leaves

edge(x, y) is the distance to the walkable ground, negative on it. ground(x, y) is the height there, or None where nothing grows.
mood(x, y) says what grows at a place, see Mood. The pictures of the plants are drawn by Tools/Textures/plants.py.

The first rule: the floor of a fight is quiet. It is dark and nearly bare, and has one grass and no flowers, so that characters,
loot and warnings stand out. All colour is at its edges.

The others: thick at edges, walls, trees and beside the way, thin and low where people fight, and nothing tall in front of
anything that has to be seen. Colours come in drifts, flowers in groups, and between the clumps the earth stays visible.

Open land (strew with camps) is another matter, after the user could not tell the floor from the monsters: one even, low grass of one
hue, and on it things with a clear shape and a reason, in groups with calm space between them. Never single leaves, pebbles or flowers.
"""

import collections
import functools
import json
import math
import random
from pathlib import Path

import growth
import kit
import kit_forest as forest
import rpg_mesh as shapes

PICTURES = json.loads((Path(__file__).resolve().parents[1] / "Textures" / "out" / "plants.json").read_text())
SHEET, CELL, TEXEL = 1024, 128, 0.95  # Texels of the sheet and of one picture, and the size of a texel in cm
GLOWING = ("ghost", "toad3")
# Two cards fan out, so that the clump has depth. The others are a single picture.
FANNED = ("ash_tall", "ash_mid", "wine_tall", "wine_mid", "murk_tall", "murk_mid", "fern", "reeds", "bramble", "nightshade", "berries")

# The tint that forest.hanged() gives to its ropes. Every rope begins somebody new.
ROPE = (0.85, 0.72, 0.55)
SWING = 260.0  # As Depth in WIND_CODE of Tools/Unreal/import_stage.py
HANGERS = ("HangingTree", "Oak")


def hang(s):
    """Marks how deep every corner of a hanged body is below its branch, for the wind. Returns how many hang.

    build_stage.py writes the marks into the alpha of the vertex colours. 1 is held, as everywhere else.
    """
    count = 0
    for part in [*s.parts, *s.props.values()]:
        if not part.name.startswith(HANGERS):
            continue
        part.sway = {}
        body, roped = [], False
        for i, material in enumerate(part.materials):
            rope = material == "tent_cloth" and all(abs(a - b) < 0.01 for a, b in zip(part.colors[i][0], ROPE))
            if material == "bark_dead" or (rope and not roped):
                count += _swing(part, body)
                body = []
            roped = rope if material != "bark_dead" else False
            if material != "bark_dead" and (rope or body):
                body.append(i)
        count += _swing(part, body)
    return count


def _swing(part, faces):
    if not faces:
        return 0
    top = max(part.verts[k][2] for i in faces for k in part.faces[i])
    for i in faces:
        part.sway[i] = [min(1.0, (top - part.verts[k][2]) / SWING) for k in part.faces[i]]
    return 1


def held(part, face, corner):
    """The alpha of one corner of a face."""
    marks = getattr(part, "sway", {}).get(face)
    return 1.0 - marks[corner] if marks else 1.0


# Models

def height_of(name):
    return (PICTURES[name][3] - PICTURES[name][1]) * TEXEL


@functools.lru_cache(maxsize=None)
def plant(name):
    left, top, right, bottom, kind = PICTURES[name]
    p = kit.Part("Plant" + "".join(w.title() for w in name.split("_")))
    material = "plants_glow" if name.startswith(GLOWING) else "plants"
    middle = left // CELL * CELL + CELL / 2
    low, high = (left - middle) * TEXEL, (right - middle) * TEXEL
    size = (bottom - top) * TEXEL
    u0, u1, v0, v1 = left / SHEET, right / SHEET, 1 - bottom / SHEET, 1 - top / SHEET

    def card(yaw=0.0, lean=14.0, back=0.0, flip=False, scale=1.0, shade=1.0):
        a, b = (-high, -low) if flip else (low, high)
        z0, z1 = (-size, 0.0) if kind == "hang" else (-1.0, size)
        corners = [(0, a * scale, z1 * scale), (0, b * scale, z1 * scale), (0, b * scale, z0 * scale), (0, a * scale, z0 * scale)]
        points = [tuple(q + w for q, w in zip(shapes.rotate(c, (0, lean, yaw)), (back, 0, 0))) for c in corners]
        uvs = [(u1, v1), (u0, v1), (u0, v0), (u1, v0)] if flip else [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
        light = [shade] * 2 + [shade * (0.72 if kind == "hang" else 0.55)] * 2
        p.face(points, uvs, material, [(c, c, c) for c in light])

    if kind == "lie":
        s = CELL / 2 * TEXEL * 1.1
        cell_u, cell_v = left // CELL * CELL / SHEET, 1 - (top // CELL + 1) * CELL / SHEET
        e = CELL / SHEET
        p.face([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [(cell_u, cell_v), (cell_u, cell_v + e), (cell_u + e, cell_v + e), (cell_u + e, cell_v)], material, [(0.9, 0.9, 0.9)] * 4)
    elif kind == "hang":
        card(lean=0.0)
    elif name.startswith(FANNED):
        card(-20, 20, 9, True, 0.92, 0.8)
        card(16, 11, -5)
    else:
        card()
    return p


@functools.lru_cache(maxsize=None)
def pebbles(seed, count=7, size=7.0, spread=42.0):
    """Round stones of many sizes, half sunk."""
    p, rng = kit.Part(f"Pebbles{seed}"), random.Random(seed + 900)
    for i in range(count):
        a, r, s = rng.uniform(0, math.tau), spread * math.sqrt(rng.random()), size * rng.choice((0.4, 0.55, 0.7, 1.0, 1.5))
        tint = rng.choice(((0.9, 0.88, 0.96), (0.7, 0.68, 0.8), (1.0, 0.92, 0.86), (0.62, 0.52, 0.56)))
        p.add(shapes.rock(s, s * rng.uniform(0.8, 1.25), s * 0.66, rng.randrange(10 ** 6), 0.16, 6, 4), "cliff_rock", (math.cos(a) * r, math.sin(a) * r, s * 0.18), (0, 0, rng.uniform(0, 360)), tint=tint, smooth=True)
    return p


@functools.lru_cache(maxsize=None)
def scraps(seed):
    """Small bones and broken twigs."""
    p, rng = kit.Part(f"Scraps{seed}"), random.Random(seed + 950)
    for i in range(5):
        x, y, a = rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, math.tau)
        length = rng.uniform(12, 30)
        b = (x + math.cos(a) * length, y + math.sin(a) * length, rng.uniform(1.5, 5))
        if seed % 2 and i < 3:
            p.add(shapes.tube([(x, y, 2), b], [1.7, 1.4], 4), "bone", smooth=True)
            p.add(shapes.ball(2.6, 2.6, 2.2, 5, 3), "bone", (x, y, 2), smooth=True)
        else:
            p.add(shapes.tube([(x, y, 1.5), ((x + b[0]) / 2 + rng.uniform(-3, 3), (y + b[1]) / 2, 3), b], [1.6, 1.3, 0.6], 4), "wood_planks", tint=(0.6, 0.5, 0.5))
    return p


# What lies on open land, each as one thing with an outline

def _blob(p, rng, radius, high, material, bright, tint=(1, 1, 1), rough=0.2, sides=22):
    """A soft low heap with a wavy rim, dark at its edge."""
    wave = [1 + rough * (math.sin(3 * math.tau * i / sides + seed) + 0.6 * math.sin(5 * math.tau * i / sides + 2 * seed)) * 0.62 for seed in (rng.uniform(0, 6),) for i in range(sides)]
    verts, light = [(0, 0, high)], [bright]
    for share, z, l in ((0.45, high * 0.9, bright), (0.8, high * 0.55, bright * 0.84), (1.0, 0.3, bright * 0.5)):
        for i in range(sides):
            a, r = math.tau * i / sides, radius * share * wave[i]
            verts.append((math.cos(a) * r, math.sin(a) * r * 1.12, z * rng.uniform(0.85, 1.12)))
            light.append(l * rng.uniform(0.92, 1.05))
    faces = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    faces += [(1 + k * sides + i, 1 + (k + 1) * sides + i, 1 + (k + 1) * sides + (i + 1) % sides, 1 + k * sides + (i + 1) % sides) for k in range(2) for i in range(sides)]
    growth.put(p, verts, faces, material, None, light, None, tint, 230, rng=rng)
    return wave


@functools.lru_cache(maxsize=None)
def leaf_drift(seed):
    """What has fallen from a red tree: one carpet, thick in its middle, with loose leaves only around its rim. About 190 wide."""
    import kit_nature  # It builds on the modules below this one
    return kit_nature.leaf_drift(seed)


@functools.lru_cache(maxsize=None)
def moss_cushions(seed):
    """Five or six cushions that have grown together, the largest as wide as a shield."""
    p, rng = kit.Part(f"MossCushions{seed}"), random.Random(seed + 430)
    for i in range(6):
        size, a = (52, 38, 34, 26, 22, 17)[i], i * 2.4 + rng.uniform(-0.3, 0.3)
        far = 0 if i == 0 else 40 + 8 * i
        lumps = growth.noise(rng, size * 0.7)
        verts, faces = shapes.ball(size, size * 1.1, size * 0.24, 14, 8)
        verts = [tuple(c * (1 + 0.12 * lumps(v)) for c in v) for v in verts]
        light = [0.3 + 0.7 * growth.clamp(0.4 + v[2] / (size * 0.5)) for v in verts]
        growth.put(p, [(v[0] + math.cos(a) * far, v[1] + math.sin(a) * far, v[2] + 1) for v in verts], faces, "grove_moss", None, light, None, (0.5, 0.54, 0.47), 190, rng=rng)
    return p


@functools.lru_cache(maxsize=None)
def flat_stone(seed):
    """A stone of an old path, flush with the ground."""
    import kit_nature  # It builds on the modules below this one
    return kit_nature.flat_stone(seed)


@functools.lru_cache(maxsize=None)
def fallen_branch(seed):
    """A whole limb that the wind took, with its twigs. Lies along Y."""
    import kit_nature  # It builds on the modules below this one
    return kit_nature.fallen_branch(seed)


# Fields

def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Noise:
    """Soft random hills from 0 to 1, without a pattern."""

    def __init__(self, seed):
        self.seed, self.table = seed, {}

    def _at(self, i, j):
        if (i, j) not in self.table:
            self.table[(i, j)] = random.Random(i * 73856093 ^ j * 19349663 ^ self.seed * 83492791).random()
        return self.table[(i, j)]

    def __call__(self, x, y, size):
        total, weight = 0.0, 0.0
        for octave, share in ((1, 1.0), (2.3, 0.45)):
            u, v = x / size * octave + octave * 7.3, y / size * octave
            i, j = math.floor(u), math.floor(v)
            a, b = u - i, v - j
            a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
            total += share * ((self._at(i, j) * (1 - a) + self._at(i + 1, j) * a) * (1 - b) + (self._at(i, j + 1) * (1 - a) + self._at(i + 1, j + 1) * a) * b)
            weight += share
        return total / weight


class Lattice:
    """A field that is only measured at the corners of a grid. Between them it is flat, as the ground of the stages is."""

    def __init__(self, field, size):
        self.field, self.size, self.corners = field, size, {}

    def _corner(self, i, j):
        if (i, j) not in self.corners:
            self.corners[(i, j)] = self.field(i * self.size, j * self.size)
        return self.corners[(i, j)]

    def __call__(self, x, y):
        u, v = x / self.size, y / self.size
        i, j = math.floor(u), math.floor(v)
        q = self._corner(i, j), self._corner(i + 1, j), self._corner(i, j + 1), self._corner(i + 1, j + 1)
        if None in q:
            return None
        a, b = u - i, v - j
        return (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[2] * (1 - a) + q[3] * a) * b


STONE = {"cliff_rock", "wall_brick", "wall_trim"}


class Tops:
    """The upper side of everything made of stone or lying wood, as a map of heights with cells of 20 cm."""
    SIZE = 20.0

    def __init__(self, s, ground, reach):
        self.map, self.wood = {}, set()
        for part in s.parts:
            self._add(part, STONE, lambda v: v, ground, reach)
        for place in s.instances:
            part = s.props[place["mesh"]]
            if place.get("many") or not (STONE | {"bark_dead"}) & set(part.materials):
                continue
            x, y, z = place["at"]
            if reach(x, y):
                c, w, k = math.cos(math.radians(place["yaw"])), math.sin(math.radians(place["yaw"])), place["scale"]
                self._add(part, STONE | ({"bark_dead"} if part.name.startswith(("Log", "Stump")) else set()), lambda v: (x + (v[0] * c - v[1] * w) * k, y + (v[0] * w + v[1] * c) * k, z + v[2] * k), ground, reach)

    def _add(self, part, materials, move, ground, reach):
        size = self.SIZE
        for face, material in zip(part.faces, part.materials):
            if material not in materials:
                continue
            q = [move(part.verts[i]) for i in face]
            if not reach(q[0][0], q[0][1]):
                continue
            n = shapes._cross(shapes._sub(q[1], q[0]), shapes._sub(q[2], q[0]))
            if n[2] <= 0.45 * math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2):
                continue
            z = max(v[2] for v in q)
            base = ground(q[0][0], q[0][1])
            if base is not None and z < base + 14:
                continue
            x0, x1, y0, y1 = min(v[0] for v in q), max(v[0] for v in q), min(v[1] for v in q), max(v[1] for v in q)
            for i in range(math.floor(x0 / size + 0.5), max(math.floor(x0 / size + 0.5) + 1, math.floor(x1 / size + 0.5))):
                for j in range(math.floor(y0 / size + 0.5), max(math.floor(y0 / size + 0.5) + 1, math.floor(y1 / size + 0.5))):
                    if self.map.get((i, j), -1e9) < z:
                        self.map[(i, j)] = z

    def at(self, x, y):
        return self.map.get((math.floor(x / self.SIZE), math.floor(y / self.SIZE)))


class Things:
    """Where props stand. Plants gather at their feet and do not grow through them."""
    SIZE = 300

    def __init__(self, s):
        self.cells = collections.defaultdict(list)
        feet = {}
        for place in s.instances:
            name = place["mesh"]
            if name not in feet:
                far = sorted(math.hypot(v[0], v[1]) for v in s.props[name].verts if v[2] < 40)
                feet[name] = far[int(len(far) * 0.8)] if far else 0.0
            if feet[name] > 8:
                self._add(place["at"][0], place["at"][1], feet[name] * place["scale"], 0.5)
        for effect in s.fx:
            if effect["kind"] == "flame":
                self._add(effect["at"][0], effect["at"][1], effect["size"] * 0.5, 1.1)

    def _add(self, x, y, radius, hole):
        i, j = int(x // self.SIZE), int(y // self.SIZE)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                self.cells[(i + a, j + b)].append((x, y, radius, radius * hole))

    def near(self, x, y):
        """From 0 far away to 1 at the foot of something, or None inside of it."""
        best = 0.0
        for a, b, radius, hole in self.cells.get((int(x // self.SIZE), int(y // self.SIZE)), ()):
            far = math.hypot(x - a, y - b)
            if far < hole:
                return None
            best = max(best, 1 - smooth(0, 85, far - radius))
        return best


class Mood:
    """What grows at a place. Weights of the three grasses, the plants that stand between them, and how trodden the ground is."""

    def __init__(self, ash=1.0, wine=0.0, murk=1.0, accents=(), tone=1.0, trodden=0.0, wet=0.0, lush=0.0):
        self.grass = (("ash", ash), ("wine", wine), ("murk", murk))
        self.accents, self.tone, self.trodden, self.wet = accents, tone, trodden, wet
        self.lush = lush  # 1 where grass grows over the open ground as well, and only what is trodden stays bare


def _choose(rng, pairs):
    dice = rng.random() * sum(w for _, w in pairs)
    for value, weight in pairs:
        dice -= weight
        if dice <= 0:
            return value
    return pairs[-1][0]


class Drifts:
    """Cuts the area into patches of about seven metres, large enough to read as one colour from far away. In each one grass and one flower are at home."""
    SIZE = 760.0

    def __init__(self, seed, mood):
        self.seed, self.mood, self.cells = seed, mood, {}

    def _cell(self, i, j):
        if (i, j) not in self.cells:
            rng = random.Random(i * 15485863 ^ j * 32452843 ^ self.seed)
            x, y = (i + rng.random()) * self.SIZE, (j + rng.random()) * self.SIZE
            mood = self.mood(x, y)
            self.cells[(i, j)] = (x, y, _choose(rng, [(name, weight ** 3) for name, weight in mood.grass]), rng.choice(mood.accents) if mood.accents and rng.random() < 0.62 else None, rng.uniform(170, 340))
        return self.cells[(i, j)]

    def __call__(self, x, y):
        i, j = math.floor(x / self.SIZE), math.floor(y / self.SIZE)
        best = min((self._cell(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)), key=lambda c: (x - c[0]) ** 2 + (y - c[1]) ** 2)
        inside = math.hypot(x - best[0], y - best[1]) < best[4]
        return best[2], best[3] if inside else None


# What stands in open land, by its one hue: at the feet of things, and in drifts of its own. The names are those of kit_clearing.CLUMPS
CLUMPS = {"murk": (("blue", "fern", "moss", "clover"), ("blue", "fern", "clover", "bracken", "moss")), "ash": (("gold", "moss", "fern"), ("gold", "stalk", "bracken", "moss")),
          "wine": (("red", "fern", "moss"), ("red", "bracken", "stalk", "red", "moss"))}
TUFTS = {"murk": "tuft", "ash": "pale tuft", "wine": "red tuft"}
CLUMP_ROOM = 46.0  # One clump in a square of this size, where they stand thickest
KINDS = {name: [k for k in PICTURES if k.rstrip("0123456789") == name] for name in {k.rstrip("0123456789") for k in PICTURES}}
# How far up the screen something hides the ground, per centimetre of height
VIEW_SLOPE = 1.4


class Bed:
    """Collects the plants of a stage, as one long list for every model."""

    def __init__(self):
        self.many, self.models = collections.defaultdict(list), {}

    def put(self, model, x, y, z, yaw, scale, tone):
        self.models[model.name] = model
        self.many[model.name].append((round(x), round(y), round(z, 1), round(yaw), round(scale, 2), round(min(2.0, max(0.0, tone)), 2)))

    def hand_over(self, s):
        """An entry of the instances with a list `many` stands for all of them: x, y, z, yaw, scale and tone, one after the other."""
        for name, rows in sorted(self.many.items()):
            s.props.setdefault(name, self.models[name])
            x, y, z, yaw, scale, _ = rows[0]
            s.instances.append({"mesh": name, "at": [x, y, z], "yaw": yaw, "scale": scale, "many": [c for row in rows for c in row]})

    def worst_view(self, width=1950, depth=2700):
        """The most plants and triangles that one picture of the game can show."""
        cells = collections.Counter()
        triangles = collections.Counter()
        for name, rows in self.many.items():
            for row in rows:
                key = (row[0] // 300, row[1] // 300)
                cells[key] += 1
                triangles[key] += self.models[name].triangles()
        a, b = -(-depth // 300), -(-width // 300)
        views = {(i, j): sum(triangles.get((i + p, j + q), 0) for p in range(a) for q in range(b)) for i, j in cells}
        i, j = max(views, key=views.get)
        return sum(cells.get((i + p, j + q), 0) for p in range(a) for q in range(b)), views[(i, j)]


def gather(s, seed, area, edge, ground, mood, bed, things, tops, camps, finds):
    """The groups of open land. Every one is told to `things`, so that the grass stands around it and not in it."""
    rng, done = random.Random(seed + 77), []
    calm = lambda x, y: min((math.hypot(x - a, y - b) for a, b in camps), default=1e6)

    def room(x, y, radius, apart=1.0):
        z = ground(x, y)
        if z is None or abs(z) > 30 or edge(x, y) > 560 or tops.at(x, y) is not None or mood(x, y).trodden > 0.35:
            return None
        if any(ground(x + a * radius, y + b * radius) is None or mood(x + a * radius, y + b * radius).trodden > 0.5 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            return None
        return None if any((x - a) ** 2 + (y - b) ** 2 < (radius + r) ** 2 * apart for a, b, r in done) else z

    def lay(x, y, radius, hole):
        done.append((x, y, radius))
        things._add(x, y, radius * 0.9, hole)

    # Under trees lies what has fallen from them, and at the feet of some stand mushrooms
    for place in list(s.instances):
        name, (x, y, z), k = place["mesh"], place["at"], place["scale"]
        if place.get("many") or not name.startswith(("RedTree", "Pine", "BareTree", "Willow")) or not (area[0] < x < area[2] and area[1] < y < area[3]) or ground(x, y) is None or edge(x, y) > 560:
            continue
        dice = rng.random()
        if name.startswith("RedTree"):
            at = x - 50, y + rng.uniform(-40, 40)
            if room(*at, 120, 0.7) is not None:
                bed.put(leaf_drift(1 + int(dice * 3)), *at, z + 0.6, rng.uniform(0, 360), rng.uniform(1.0, 1.45) * k, 0.8)
                lay(*at, 175 * k, 0.85)
        elif dice < 0.24:
            for i in range(rng.randint(3, 5)):
                a = math.pi + rng.uniform(-1.1, 1.1)
                bed.put(plant(rng.choice(("toad3", "toad3", "ghost3"))), x + math.cos(a) * 62 * k, y + math.sin(a) * 70 * k, z, rng.uniform(-20, 20), rng.uniform(0.8, 1.2), 1.0)
        elif dice < 0.44:
            at = x - rng.uniform(150, 230), y + rng.choice((-1, 1)) * rng.uniform(60, 200)
            if room(*at, 110) is not None and calm(*at) > 380:
                bed.put(fallen_branch(1 + int(dice * 50) % 3), *at, 0, rng.uniform(0, 360), rng.uniform(0.85, 1.25), 0.85)
                lay(*at, 90, 0.35)
    # Old stones lead to what there is to find
    for x, y in finds:
        ways = [(edge(x + math.cos(a) * 1100, y + math.sin(a) * 1100), a) for a in (k * math.tau / 16 for k in range(16))]
        turn = min(ways)[1]
        for i in range(8):
            far = 520 + 118 * i
            a = turn + 0.14 * math.sin(i * 0.9)
            at = x + math.cos(a) * far, y + math.sin(a) * far
            if edge(*at) < -60:
                break
            if room(*at, 50, 0.6) is not None and rng.random() < 0.9:
                bed.put(flat_stone(1 + i % 4), *at, 0, rng.uniform(0, 360), rng.uniform(0.85, 1.15), 0.95)
                lay(*at, 50, 0.95)
    # And one group of one kind in every second square, where there is room
    size = 700
    for i in range(int(area[0] // size), int(area[2] // size) + 1):
        for j in range(int(area[1] // size), int(area[3] // size) + 1):
            x, y = (i + rng.uniform(0.2, 0.8)) * size, (j + rng.uniform(0.2, 0.8)) * size
            dice, kind = rng.random(), rng.random()
            z = room(x, y, 150)
            if dice > 0.85 or z is None:
                continue
            m, inner = mood(x, y), -edge(x, y)
            low = calm(x, y) < 480 or 160 < inner
            if kind < 0.34 or low and kind < 0.6:
                bed.put(moss_cushions(1 + int(dice * 30) % 3), x, y, z, rng.uniform(0, 360), rng.uniform(0.9, 1.4), 0.9)
                lay(x, y, 95, 0.75)
            elif low:
                continue
            elif kind < 0.72:
                import kit_clearing as clearing_kit
                for k in range(rng.randint(3, 5)):
                    r, a = 52 * math.sqrt(k), k * 2.4
                    bed.put(clearing_kit.clump("fern", 1 + k % 3), x + math.cos(a) * r, y + math.sin(a) * r, z, rng.uniform(0, 360), (1.45 - 0.14 * k) * rng.uniform(0.9, 1.1), 0.9)
                lay(x, y, 110, 0.8)
            elif m.accents:
                names = [n for n in PICTURES if (n in m.accents or n.rstrip("0123456789") in m.accents) and height_of(n) < 64]
                for k in range(rng.randint(6, 10) if names else 0):
                    r, a = 27 * math.sqrt(k), k * 2.4 + rng.uniform(-0.2, 0.2)
                    bed.put(plant(rng.choice(names)), x + math.cos(a) * r, y + math.sin(a) * r, z, rng.uniform(-24, 24), rng.uniform(0.8, 1.05), min(1.0, m.tone * 1.25))
                lay(x, y, 105, 0.7)
    return len(done)


def strew(s, seed, area, edge, ground, mood, step=24.0, reach=900.0, grid=115.0, camps=None, finds=()):
    """Covers the area (x0, y0, x1, y1). Prints what the busiest view costs. grid is the size of a cell of the ground's mesh.

    camps makes it open land: [(x, y)] where monsters may stand, so that all stays low and dark there. finds are [(x, y)] worth a path.
    """
    import kit_clearing as clearing_kit  # here, because only open land needs them
    import kit_nature
    edge, ground = Lattice(edge, 50.0), Lattice(ground, grid)
    rng, bed = random.Random(seed), Bed()
    patches, tones, drifts = Noise(seed), Noise(seed + 1), Drifts(seed, mood)
    in_reach = functools.lru_cache(maxsize=None)(lambda i, j: edge(i * 100.0, j * 100.0) < reach + 100)
    reachable = lambda x, y: in_reach(round(x / 100), round(y / 100))
    tops, things = Tops(s, ground, reachable), Things(s)
    if camps is not None:
        print(f"Groups on the ground: {gather(s, seed, area, edge, ground, mood, bed, things, tops, camps, finds)}")
        near_camp = Lattice(lambda x, y: 1 - smooth(260, 560, min((math.hypot(x - a, y - b) for a, b in camps), default=1e6)), 100.0)
        worn = Lattice(lambda x, y: max((1 - smooth(r * 0.6, r * 1.3, math.hypot(x - a, y - b)) for a, b, r in getattr(s, "worn", ())), default=0.0), 100.0)
    tone_at = lambda x, y, m: m.tone + 0.8 * (tones(x, y, 900) - 0.5) + rng.uniform(-0.05, 0.05)

    x0, y0, x1, y1 = area
    for i in range(int((x1 - x0) / step)):
        for j in range(int((y1 - y0) / step)):
            x, y = x0 + (i + rng.random()) * step, y0 + (j + rng.random()) * step
            if not reachable(x, y):
                continue
            d = edge(x, y)
            z = ground(x, y) if d < reach else None
            if z is None or tops.at(x, y) is not None:
                continue
            close = things.near(x, y)
            if close is None:
                continue
            m = mood(x, y)
            if camps is not None:
                # As in the clearing: plants stand at the feet of things and in drifts of one kind, with calm open earth between them
                camp, worn_here = near_camp(x, y), 1 - 0.95 * worn(x, y)
                patch, drift = patches(x, y, 120), tones(x, y, 330)
                wild = (1 - m.trodden) * (1 - 0.8 * camp) * worn_here * (1 - 0.6 * smooth(380, reach, d))
                foot = 0.42 * close * smooth(0.3, 0.55, patch + 0.1) * (1 - 0.7 * m.trodden) * worn_here
                inside_drift = 0.42 * wild * smooth(0.54, 0.68, drift * 0.7 + patch * 0.36) * (0.3 + 0.7 * m.lush)
                hue, dice = drifts(x, y)[0], rng.random()
                if dice < max(foot, inside_drift) * (step / CLUMP_ROOM) ** 2:
                    kind = rng.choice(CLUMPS[hue][0 if foot > inside_drift else 1])
                    size = rng.uniform(0.8, 1.35) * (0.75 if camp > 0.4 else 1.08 - 0.3 * (1 - close) if foot > inside_drift else 1.0)
                    bed.put(clearing_kit.clump(kind, rng.randint(1, 3)), x, y, z, rng.uniform(-28, 28), size, (0.72 + 0.5 * patch + rng.uniform(-0.1, 0.1)) * (1 - 0.15 * camp))
                elif dice > 1 - 0.035 * wild * (0.3 + 0.7 * m.lush):
                    # Between them single tufts, which keep the earth from looking swept
                    bed.put(clearing_kit.clump(TUFTS[hue], rng.randint(1, 3)), x, y, z, rng.uniform(-60, 60), rng.uniform(0.8, 1.3), 0.7 + 0.4 * patch)
                elif dice > 1 - 0.035 * wild * (0.3 + 0.7 * m.lush) - 0.016 * (1 - m.trodden) * smooth(0.5, 0.66, patches(x + 5000, y, 420)):
                    # Stones gather in drifts of their own, and so does what has fallen from the trees
                    bed.put(kit_nature.field_stones(rng.randint(1, 4)), x, y, z - 1.3, rng.uniform(0, 360), rng.uniform(0.7, 1.5), 1)
                elif dice < max(foot, inside_drift) * (step / CLUMP_ROOM) ** 2 + 0.014 * (1 - 0.5 * camp) * smooth(0.5, 0.64, tones(x - 3000, y, 380)):
                    bed.put(clearing_kit.clump(rng.choice(("leaves", "leaves", "twigs")), rng.randint(1, 3)), x, y, z + 0.3, rng.uniform(0, 360), rng.uniform(0.8, 1.2), 0.7 + 0.4 * patch)
                continue
            if d < 0:
                free = 0.95 - (0.8 - 0.5 * m.lush) * smooth(35, 300, -d)
            else:
                free = 1.0 - 0.6 * smooth(380, reach, d)
                if abs(ground(x + 20, y) or z) > abs(z) + 34:
                    free *= 0.35  # Too steep for more than a tuft
            free = max(free * (1 - 0.72 * m.trodden), 0.85 * close * (1 - 0.4 * m.trodden))
            # 0 at the edge of the ground, 1 where people fight
            quiet = smooth(20, 210, -d)
            free *= 1 - (0.72 - 0.55 * m.lush) * quiet
            clump = patches(x, y, 190)
            bare = rng.random()
            if bare > free * smooth(0.3, 0.52, clump + 0.2 * (free - 0.5)):
                # Between the clumps: earth with pebbles, leaves and scraps
                if bare > 0.985 and (d > -140 or rng.random() < 0.2):
                    bed.put(pebbles(rng.randint(1, 4)), x, y, z, rng.uniform(0, 360), rng.uniform(0.6, 1.25), 1)
                elif bare > 0.968 and d > -130:
                    red = m.grass[1][1] > m.grass[0][1]
                    bed.put(plant(rng.choice(("litter1", "litter2", "litter4") if red else ("litter1", "litter3", "litter4"))), x, y, z + rng.uniform(1.6, 2.2), rng.uniform(0, 360), rng.uniform(0.7, 1.15), tone_at(x, y, m))
                elif bare > 0.965 and d > -60:
                    bed.put(scraps(rng.randint(1, 4)), x, y, z, rng.uniform(0, 360), rng.uniform(0.8, 1.2), 1)
                continue
            grass, flower = drifts(x, y)
            if rng.random() < 1.4 * quiet:
                grass, flower = "murk", None
            # What may stand here without hiding feet or the way behind it
            inner = -edge(x + 48 * VIEW_SLOPE, y)
            most = 20 if -d > 150 or m.trodden > 0.8 and close < 0.5 else 50 if -d > 45 or inner > 90 else 130
            dice, name = rng.random(), None
            if flower and dice < 0.24 and height_of(KINDS[flower][-1]) <= max(most, 62 if -d < 130 else 0):
                name = rng.choice([k for k in KINDS[flower] if height_of(k) <= max(most, 62)] or KINDS[flower][-1:])
            elif dice < 0.32 and (close > 0.4 or d > -40):
                name = rng.choice(KINDS["moss"])
            elif dice < 0.35:
                name = rng.choice(KINDS["fern"][:2]) if most >= 50 else None
            if not name:
                if quiet < 0.3 and rng.random() < 0.02:
                    grass = _choose(rng, m.grass)
                size = "low" if most < 40 else rng.choice(("mid", "mid", "low")) if most < 60 else _choose(rng, (("tall", 0.3 + 0.5 * clump), ("mid", 0.42), ("low", 0.2)))
                name = rng.choice(KINDS[f"{grass}_{size}"])
            fade = 0.78 + 0.34 * clump
            bed.put(plant(name), x, y, z, rng.uniform(-24, 24), rng.uniform(0.82, 1.14) * fade, tone_at(x, y, m) * (1 - 0.45 * quiet))
    drape(bed, tops, ground, edge, mood, seed, tone_at, reach)
    bed.hand_over(s)
    plants, triangles = bed.worst_view()
    print(f"Strewn: {sum(map(len, bed.many.values()))} plants of {len(bed.many)} kinds, at most {plants} with {triangles} triangles in a view")


def siege(s, edge, ground, tracks, walls, area=(-900, -1500, 3900, 13100), camps=None, finds=(), patches=None):
    """The plants of the Gallows Gate: pale grass over all of it with beds of red thistles, and ivy along the wall.

    tracks(x, y) is the distance to the mud of the wheels, negative in it. walls are fronts of masonry that look at the camera, as
    (x, y from, y to, z from, z to): ivy climbs over them. The tips stay dark, and where people fight there are calm, trodden patches.
    """
    hill, camp, moat = ("thistle", "bramble", "umbel", "thistle", "lily"), ("thistle", "nightshade", "fern", "berries", "nightshade"), ("fern", "nightshade", "thistle", "ghost", "berries")
    calm = Noise(67)

    def mood(x, y):
        a, b = smooth(3000, 4100, y), smooth(5900, 7000, y)
        yard = smooth(10150, 10400, y)
        quiet = 0.85 * smooth(0.46, 0.6, calm(x, y, 520)) * smooth(90, 230, -edge(x, y))
        mud = 1 - smooth(-10, 75, tracks(x, y))
        if camps is not None:
            return Mood(ash=1.0, wine=0.0, murk=0.0, accents=("thistle2",), tone=0.5, trodden=max(0.95 * mud, 0.7 * yard), lush=patches(x, y))
        return Mood(ash=0.48 - 0.16 * a - 0.14 * b, wine=0.34 - 0.14 * a + 0.1 * yard, murk=0.6 + 0.35 * a + 0.2 * b, accents=hill if a < 0.5 else camp if b < 0.5 else moat,
                    tone=0.56 - 0.04 * a + 0.05 * b, trodden=max(mud, quiet, 0.56 * yard))

    strew(s, 61, area, edge, ground, mood, step=27.0, grid=80.0, reach=1000.0, camps=camps, finds=finds)
    rng, cover, bed = random.Random(68), Noise(69), Bed()
    for x, y0, y1, z0, z1 in walls:
        for _ in range(int((y1 - y0) * (z1 - z0) / 2600)):
            y, z = rng.uniform(y0, y1), z0 + (z1 - z0) * rng.random() ** 0.8
            # It comes up from the ground and down from the edge, and leaves the middle of the wall free in places
            if rng.random() > smooth(0.36, 0.58, cover(y, z * 1.6, 230) + 0.16 * abs(2 * (z - z0) / (z1 - z0) - 1)):
                continue
            name = rng.choice(("ivy1", "ivy2", "ivy2", "drape1", "drape3", "ivy4" if rng.random() < 0.5 else "ivy3", "roots1"))
            long = height_of(name)
            bed.put(plant(name), x - rng.uniform(5, 11), y, max(z, z0 + long * 0.8), rng.uniform(-9, 9), rng.uniform(0.85, 1.3), 0.66 + rng.uniform(-0.2, 0.3) + 0.5 * (cover(y, z, 120) - 0.5))
    bed.hand_over(s)


def drape(bed, tops, ground, edge, mood, seed, tone_at, reach):
    """Moss, ivy and roots over every edge that faces the camera, and tufts on top of walls and stones."""
    rng, patches, size, last = random.Random(seed + 5), Noise(seed + 9), Tops.SIZE, {}
    for (i, j), z in sorted(tops.map.items()):
        x, y = (i + 0.5) * size, (j + 0.5) * size
        if edge(x, y) > reach:
            continue
        base = ground(x, y)
        front = max((v for v in (tops.map.get((i - 1, j)), ground(x - size, y)) if v is not None), default=None)
        drop = z - (front if front is not None else (base if base is not None else z - 300) if base is None or base < z else z)
        cover = patches(x, y, 260)
        m = mood(x, y)
        run = 1
        for side in (-1, 1):
            k = 1
            while k < 4 and abs(tops.map.get((i, j + side * k), -1e9) - z) < 16:
                k += 1
            run += k - 1
        if drop > 24 and run > 1:
            if rng.random() > smooth(0.26, 0.5, cover) or any(abs(z - q) < 30 and abs(x - w) < 60 for w, q in last.get(j, ()) or ()):
                continue
            red = rng.random() < m.grass[1][1] / (sum(w for _, w in m.grass) or 1)
            if drop > 85:
                name = rng.choice(("ivy3", "ivy4", "roots1", "drape1") if red else ("ivy1", "ivy2", "drape1", "drape3", "roots2"))
            else:
                name = rng.choice(("ivy4", "drape2", "roots2") if red else ("drape2", "drape2", "drape3", "ivy2"))
            # Not longer than the wall, and not wider than the stone that carries it
            broad = (PICTURES[name][2] - PICTURES[name][0]) * TEXEL
            scale = min(1.15, max(0.45, drop * 1.05 / height_of(name)), run * size * 1.2 / broad) * rng.uniform(0.86, 1.06)
            bed.put(plant(name), x - size * 0.5 - 5, y, z + 3, rng.uniform(-12, 12), scale, tone_at(x, y, m))
            for near in range(j - 1, j + 3):
                last.setdefault(near, []).append((x, z))
        if rng.random() < 0.34 * smooth(0.3, 0.6, cover) * (1.4 if drop > 24 else 0.8):
            grass = _choose(rng, m.grass)
            name = rng.choice(KINDS["moss"] + KINDS[f"{grass}_low"] * 2 + KINDS[f"{grass}_mid"])
            bed.put(plant(name), x, y, z - 2, rng.uniform(-24, 24), rng.uniform(0.6, 0.95), tone_at(x, y, m))
