"""The windy heath, the foot of the mountain and the low meadow: their ground, what grows there, and the models that no other kit has. Plain Python, no bpy.

    compose(...)      builds one of the three, as kit_wilds.compose() does, on the ground of the clearing and with grass of its own
    relief(...)       what swells out of the ground and has no edges: barrows, hay, blankets, and the great hart

Props face the camera, -X, and stand on Z = 0.
"""

import functools
import math
import random

import growth as carve
import kit
import kit_altar as holy
import kit_clearing as old
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_siege as siege
import kit_wilds as wilds
import openwood
import rpg_mesh as shapes

Part = kit.Part
GROUND = "clearing_ground"
EARTH = kit.TILE["clearing_earth"]
PALE, ROCK = (0.86, 0.84, 0.86), (0.72, 0.74, 0.82)  # Stone that was cut lately, and stone that was not
MOONLIT = (0.42, 0.35, 1.0)  # The flowers of the meadow
smooth, wave = openwood.smooth, openwood._wave
# Models that get two simpler steps for the distance, for MATERIALS of the three stages
STEPS = ["BoulderOld", "BoneMill", "Barrow", "StrawGuard", "PicketLine", "LongTable", "WindThorn", "FaceScree", "NoseShelf", "MountainSaint", "FairFace", "StepPost", "QuarryCrane", "HalfMade",
         "GreatHart", "Moonbell", "MeadowSleeper", "ShoeRow", "HayRaft", "RedTreeOld", "BoulderOld", "GreatMushroomOld", "MushroomsOld", "LogOld", "StumpOld"]


# The ground

def reground(s, name, own):
    """Gives the earth of a finished land the look of its own place, and that of openwood.soil() towards its neighbours.
    own(x, y) gives (litter, moss, brightness, wetness) from 0 to 1, wetness from -1 (blood) to 1 (water). The rock stays as it is."""
    ax, ay = openwood.AT[name]

    @functools.lru_cache(maxsize=None)
    def paint(x, y):
        X, Y, mine = x + ax, y + ay, own(x, y)
        here = openwood.near(name, X, Y) - openwood.LEAN.get(name, 0)
        inner = smooth(40, 900, min(openwood.near(other, X, Y) - openwood.LEAN.get(other, 0) for other in openwood.AT if other != name) - here)
        if inner >= 1:
            return mine
        (litter, moss, light), wet = openwood.soil(X, Y)
        theirs = litter, moss, light * 0.9 * openwood.shade(name, x, y, 0.8), 2 * wet - 1
        return tuple(a + (b - a) * inner for a, b in zip(theirs, mine))

    for part in s.parts:
        if not part.name.startswith("Ground"):
            continue
        part.sway, known = {}, {}
        for i, material in enumerate(part.materials):
            if material == "cliff_rock":
                continue
            corners = [part.verts[k] for k in part.faces[i]]
            looks = [paint(round(q[0]), round(q[1])) for q in corners]
            part.materials[i], part.smooth[i] = GROUND, True
            part.uvs[i] = [(q[1] / EARTH, -q[0] / EARTH) for q in corners]
            part.colors[i] = [look[:3] for look in looks]
            part.sway[i] = [0.5 - 0.5 * look[3] for look in looks]  # build_stage.py writes 1 - sway into the alpha
            # Neighbours share their corners, so that the light runs over them without an edge
            part.faces[i] = tuple(known.setdefault(tuple(round(c, 1) for c in part.verts[k]), k) for k in part.faces[i])


def compose(field, seed, kinds, paint, mood, places, landmarks=(), scenes=None, apart=1750, hedge=6000, keep=(), water=False, clumps=("fern", "moss")):
    """mood(x, y) is what grows there, see kit_ground.Mood. water says that there is none of the red river here. What stands in puddles is always water."""
    from courtyard import Stage
    name, box = field.open, wilds.box_of(field.open)
    random.seed(seed)
    s = Stage()
    planter = wilds.Planter(s, field, seed + 1)
    planter.MOST_TREES = 5  # It is open land, and trees down the screen from a way would cover it
    wilds.land(s, field, box)
    reground(s, name, paint)
    wilds.borders(s, field, box)
    planter.taken += [(x, y, 170) for x, y in openwood.finds(name)] + [(x, y, 190) for x, y in openwood.camps(name)]  # Camps need calm ground
    openwood.brooks(s, name, planter)
    for put in places:
        put(s, planter)
    openwood.plant(s, name, planter, seed + 2, kinds, keep=keep, scenes=scenes, landmarks=landmarks, apart=apart)
    wilds.hedges(s, planter, box, hedge, False)
    for part in s.parts:
        if part.name.startswith(("River", "Still") if water else "Still"):
            part.materials = ["brook_water"] * len(part.materials)
    wilds.thin_lights(s, wilds.PLACES[name]["floors"] + openwood.floors(name))
    # Grass does not grow through a bed
    s.__dict__.setdefault("puddles", []).extend((*i["at"][:2], 96 * i["scale"]) for i in s.instances if i["mesh"].startswith(("MeadowSleeper", "EmptyBed", "Fawn", "ShoeRow")))
    feet(s, field, planter.rng, clumps)
    kit_ground.hang(s)

    def height(x, y):
        dry = any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in getattr(s, "puddles", ()))
        if dry or field.water(x, y) < 20 or field.pools and field.pool(x, y) < 20 or field.theirs(x, y) < 60 and field.edge(x, y) > 0:
            return None
        return field.ground(x, y) + (1.3 if field.edge(x, y) < 0 else 0.0)

    lush = lambda x, y: field.edge(x, y) if field.edge(x, y) < 200 else min(field.edge(x, y), 200 + max(0.0, field.walk(x, y)))
    here = lambda x, y: height(x, y) if field.edge(x, y) < 60 or field.mine(x, y) else None
    kit_ground.strew(s, seed + 3, (box[0] - 2400, box[1] - 2400, box[2] + 2400, box[3] + 2400), lush, here, mood, step=27.0, reach=700.0, camps=openwood.camps(name), finds=s.finds)
    openwood.lift(s, name)
    return s


def feet(s, field, rng, kinds):
    """Plants around the feet of everything that stands there, as in the clearing: it is what makes a thing belong to its place."""
    bed, known, skip = kit_ground.Bed(), {}, ("Plant", "HewnStep", "HayRaft", "Corpse", "Arrows", "Candles", "Bush", "Shrub", "Juniper", "Reeds", "Moonbell", "MeadowSleeper", "EmptyBed")
    for thing in list(s.instances):
        name, (x, y, z), size = thing["mesh"], thing["at"], thing["scale"]
        if thing.get("many") or name.startswith(skip) or abs(z) > 30 or not field.mine(x, y):
            continue
        if name not in known:
            verts = s.props[name].verts
            low = sorted((v[0], v[1]) for v in verts if -25 < v[2] < 28)[::7]
            known[name] = low if low and max(v[2] for v in verts) > 50 else []
        c, w = math.cos(math.radians(thing["yaw"])), math.sin(math.radians(thing["yaw"]))
        spots = known[name]
        for a, b in rng.sample(spots, min(len(spots), 5 + min(len(spots) // 60, 9))):
            far = math.hypot(a, b) or 1.0
            u, v = a * size * (1 + 16 / far), b * size * (1 + 16 / far)
            p, q = x + u * c - v * w, y + u * w + v * c
            if field.water(p, q) > 60 and not (field.pools and field.pool(p, q) < 30):
                bed.put(old.clump(rng.choice(kinds), rng.randint(1, 3)), p, q, field.ground(p, q) if field.walk(p, q) < 200 else 0, rng.uniform(-28, 28), rng.uniform(0.55, 1.0), rng.uniform(0.62, 1.0))
    bed.hand_over(s)


# What swells out of the ground

def melt(values, soft):
    """The largest of them, with the seams between them filled."""
    top = max(values, default=-1e6)
    return top + soft * math.log(sum(math.exp((v - top) / soft) for v in values)) if top > -1e5 else top


def ball(x, y, z, rx, ry, rz, yaw=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def high(a, b):
        u, v = a - x, b - y
        d = ((u * c + v * s) / rx) ** 2 + ((v * c - u * s) / ry) ** 2
        return z + rz * math.sqrt(1 - d) if d < 1 else -1e6
    return high


def limb(points, radii):
    """A leg or a neck that lies there. points are (x, y, z)."""
    def high(a, b):
        best = -1e6
        for (p, q), (r, t) in zip(zip(points, points[1:]), zip(radii, radii[1:])):
            dx, dy = q[0] - p[0], q[1] - p[1]
            k = min(1.0, max(0.0, ((a - p[0]) * dx + (b - p[1]) * dy) / (dx * dx + dy * dy or 1.0)))
            size = r + (t - r) * k
            d = math.hypot(a - p[0] - dx * k, b - p[1] - dy * k) / size
            if d < 1:
                best = max(best, p[2] + (q[2] - p[2]) * k + size * math.sqrt(1 - d * d))
        return best
    return high


def relief(part, height, box, step, look, low=-14.0):
    """A skin over height(x, y) in box (x0, y0, x1, y1). look(x, y, z, up) gives (material, colour[, wetness]) for a face, up from 0 to 1."""
    x0, y0, x1, y1 = box
    at = functools.lru_cache(maxsize=None)(lambda i, j: height(x0 + i * step, y0 + j * step))
    index = {}

    def corner(i, j):
        if (i, j) not in index:
            index[i, j] = len(part.verts)
            part.verts.append((x0 + i * step, y0 + j * step, max(low, at(i, j))))
        return index[i, j]

    part.__dict__.setdefault("sway", {})
    for i in range(int((x1 - x0) / step)):
        for j in range(int((y1 - y0) / step)):
            spots = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            zs = [max(low, at(*q)) for q in spots]
            if max(zs) <= low + 0.01:
                continue
            x, y, z = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step, sum(zs) / 4
            slope = math.hypot(zs[1] + zs[2] - zs[0] - zs[3], zs[2] + zs[3] - zs[0] - zs[1]) / (2 * step)
            material, color, *wet = look(x, y, z, 1 / math.sqrt(1 + slope * slope))
            size = EARTH if material == GROUND else kit.TILE.get(material, 200)
            if wet or material == GROUND:
                part.sway[len(part.faces)] = [0.5 - 0.5 * (wet[0] if wet else 0.0)] * 4
            part.faces.append(tuple(corner(*q) for q in spots))
            # The painting climbs with the slope instead of being drawn out over it
            across, up = zs[2] + zs[3] - zs[0] - zs[1], zs[1] + zs[2] - zs[0] - zs[3]
            turn = math.copysign(1, across) if abs(across) > abs(up) else 0
            part.uvs.append([((y0 + b * step + turn * h) / size, -(x0 + a * step + (0 if turn else math.copysign(h, up))) / size) for (a, b), h in zip(spots, zs)])
            part.colors.append([color] * 4)
            part.materials.append(material)
            part.smooth.append(True)
    return part


def turf(litter, moss, light):
    return GROUND, (max(0.0, min(1.0, litter)), max(0.0, min(1.0, moss)), max(0.0, min(1.0, light)))


def pole(p, a, b, size, rng, tint=(0.62, 0.52, 0.48)):
    carve.round_wood(p, [a, tuple((q + w) / 2 + rng.uniform(-2, 2) for q, w in zip(a, b)), b], [size, size * 0.95, size * 0.85], 8, rng, tint)


def glow(p, at, size, color, stretch=1.0):
    carve.solid(p, shapes.ball(size, size, size * stretch, 8, 6), "glow_cap", at, tint=color, sharp=None)


# The heath

def _sail(p, hub, turn, long, wide, rng, kind):
    """A lattice, and whatever was left to stretch over it. kind: 0 bare, 1 tent, 2 the banner of the eye, 3 the banner of the sun."""
    a = math.radians(turn)
    to = lambda out, side, x=0.0: (hub[0] + x, hub[1] + math.sin(a) * out + math.cos(a) * side, hub[2] + math.cos(a) * out - math.sin(a) * side)
    carve.timber(p, to(-40, 0), to(long, 0), 17, rng, (0.5, 0.42, 0.4))
    for side in (0.12, 1.0):
        carve.timber(p, to(long * 0.18, wide * side), to(long * 0.97, wide * side), 6, rng, (0.55, 0.47, 0.44))
    for i in range(8):
        out = long * (0.18 + 0.79 * i / 7)
        if kind or rng.random() < 0.8:
            carve.timber(p, to(out, -8), to(out, wide * (1.03 if kind or rng.random() < 0.7 else 0.55)), 6, rng, (0.55, 0.47, 0.44))
    if kind == 1:
        carve.cloth(p, [to(long * 0.2, 8, -9), to(long * 0.2, wide, -9), to(long * 0.95, wide, -9), to(long * 0.95, 8, -9)], rng, 16, 8, 9, 0.34, (0.9, 0.78, 0.7), 40)
    elif kind:
        rows, columns, army = 12, 4, 1 if kind == 2 else 0
        spot = lambda i, j: to(long * (0.2 + 0.74 * j / rows), 6 + (wide - 6) * i / columns, -9 - 8 * math.sin(i * 1.3 + j * 0.8))
        for i in range(columns):
            for j in range(rows):
                quad = [spot(i + u, j + v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                uvs = [(army * 0.5 + (i + u) / columns * 0.5, 1 - (j + v) / rows) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                holy.facing(p, quad, uvs, "banner_cloth", (-1, 0, 0), [(0.8 + 0.2 * math.sin(i * 1.3 + j * 0.8),) * 3] * 4)


@functools.lru_cache(maxsize=None)
def bone_mill():
    """The windmill at the tarn. Its sails wear the tents and banners of the camp, and what it grinds is not corn. Low, so that the camera sees its sails. About 1050 high."""
    random.seed(6110)
    p, rng = Part("BoneMill"), random.Random(6110)
    siege.round_wall(p, (0, 0), 250, 250, 18, None, -30, False)
    # The boarded tower, which has a lean from a hundred years of wind
    high, lean, sides = 400, 24, 14
    ring = lambda t, grow=0.0: [(lean * t + math.cos(math.tau * k / sides) * (232 - 82 * t + grow), math.sin(math.tau * k / sides) * (232 - 82 * t + grow), 220 + high * t) for k in range(sides)]
    for level in range(5):
        low, top = ring(level / 5, 8), ring((level + 1) / 5 + 0.012, 0)
        for k in range(sides):
            n, dark = (k + 1) % sides, rng.uniform(0.62, 0.95)
            quad = [low[k], low[n], top[n], top[k]]
            uvs = [(q[1] / 170 if abs(math.cos(math.tau * (k + 0.5) / sides)) > 0.6 else q[0] / 170, q[2] / 170) for q in quad]
            p.face(quad, uvs, "wood_planks", [(dark * 0.7, dark * 0.62, dark * 0.62)] * 2 + [(dark, dark * 0.92, dark * 0.9)] * 2)
    for k in range(sides):
        carve.timber(p, ring(0)[k], ring(1)[k], 13, rng, (0.42, 0.35, 0.34))
    carve.turned(p, shapes.lathe([(196, 0), (206, 14), (150, 120), (70, 200), (0, 226)], 16), "thatch", (lean, 0, 220 + high - 14), tint=(0.8, 0.72, 0.66), smooth=True)
    for k in range(3):
        carve.cut(p, (20, 30, 96), "wall_trim", (-250, (-62, 62, 0)[k], 52) if k < 2 else (-250, 0, 112), (0, 0, 0) if k < 2 else (90, 0, 0))
    p.add(shapes.box(6, 92, 104, 0.0), "iron", (-246, 0, 46), tint=(0.03, 0.02, 0.02))
    for y, z, w, h in ((0, 330, 44, 62), (74, 480, 34, 48)):
        t = (z - 220) / high
        x = lean * t - math.sqrt(max(1.0, (232 - 82 * t) ** 2 - y * y)) * 0.99
        p.add(shapes.box(8, w, h, 0.0), "lamp", (x - 4, y, z), tint=(1.0, 0.72, 0.42))
        for dy, dz, sy, sz in ((-w / 2, 0, 7, h + 14), (w / 2, 0, 7, h + 14), (0, h / 2, w + 14, 8), (0, -h / 2, w + 20, 9), (0, 0, 4, h)):
            carve.cut(p, (16, sy, sz), "wood_planks", (x - 7, y + dy, z + dz), tint=(0.36, 0.3, 0.3))
    hub = (-226, 0, 575)
    carve.round_wood(p, [(20, 0, 587), (-120, 0, 581), (-256, 0, 573)], [24, 22, 20], 10, rng, (0.4, 0.33, 0.32))
    for turn, kind in ((24, 1), (114, 2), (204, 0), (294, 3)):
        _sail(p, hub, turn, 500, 122, rng, kind)
    # The chute, and the flour
    for y in (-27, 27):
        carve.plank(p, (190, 6, 26), (-318, 150 + y, 86), (0, 24, 0), rng, (0.6, 0.52, 0.48))
    carve.plank(p, (190, 52, 5), (-318, 150, 76), (0, 24, 0), rng, (0.82, 0.78, 0.74))
    heap = [ball(-420, 150, -24, 150, 190, 104), ball(-470, 70, -20, 110, 120, 56), ball(-520, 200, -20, 90, 110, 44)]
    bumps = carve.noise(random.Random(3), 34)
    relief(p, lambda x, y: melt([h(x, y) for h in heap], 9) + 3 * bumps((x, y, 0)), (-640, -70, -260, 350), 15, lambda x, y, z, up: ("wax", tuple(c * (0.62 + 0.3 * up) for c in (0.98, 0.95, 0.92))))
    for i in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(70, 190)
        kit.bone_stick(p, (-420 + math.cos(a) * r, 150 + math.sin(a) * r, 8 + 40 * max(0, 1 - r / 170)), rng.uniform(24, 44), (rng.uniform(-16, 16), 90 + rng.uniform(-20, 20), rng.uniform(0, 360)))
    for i, (x, y, z) in enumerate(((-470, 120, 62), (-388, 214, 50), (-540, 176, 20), (-420, 54, 40))):
        kit.skull(p, (x, y, z), 1.0, rng.uniform(-40, 40), rng.uniform(-10, 20))
    for x, y, size in ((-330, -130, 34), (-356, -190, 30), (-300, -210, 32), (-322, -168, 26)):
        forest.sack(p, (x, y, 44 if size == 26 else 0), size, size * 1.7, rng, (0.95, 0.9, 0.84))
    return p


@functools.lru_cache(maxsize=None)
def barrow(seed, lit=True):
    """The grave of somebody who was a king before there were kings here: a long mound under heather with a door of three stones."""
    p, rng = Part(f"Barrow{seed}"), random.Random(seed * 71 + 6120)
    lumps = carve.noise(rng, 190)
    mound = [ball(150, 0, -60, 330, 560, 330), ball(210, 330, -60, 240, 300, 250), ball(210, -330, -60, 240, 300, 230)]
    door = lambda x, y: max(0.0, 1 - (abs(y) / 120) ** 4) * smooth(70, -40, x)
    high = lambda x, y: (melt([m(x, y) for m in mound], 26) + 10 * lumps((x, y, 0))) * (1 - door(x, y)) - 20 * door(x, y)

    def look(x, y, z, up):
        k = wave(x * 2.1 + seed * 900, y * 2.1, 700)
        return turf(0.55 + 0.5 * k + 0.3 * up, 0.25 - 0.4 * k, 0.34 + 0.5 * up)
    relief(p, high, (-260, -680, 520, 680), 27, look)
    # The door: two stones and one across, and the dark behind them
    for y in (-92, 92):
        old.block(p, (74, 62, 214), (-78, y, 96), (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-6, 6)), rng, 0.35)
        old.rock(p, (-130, y * 2.1, 30), (52, 70, 74), rng, 0.4)
    old.block(p, (104, 292, 62), (-82, 0, 232), (rng.uniform(-3, 3), rng.uniform(-2, 2), 0), rng, 0.5)
    p.add(shapes.box(8, 140, 200, 0.0), "iron", (-34, 0, 92), tint=(0.02, 0.016, 0.02))
    if lit:
        for y, high_ in ((-44, 20), (-30, 11), (38, 26), (50, 14)):
            holy.candle(p, -104 + rng.uniform(-8, 8), y, 0, high_, 3.6)
    for i in range(17):
        a = math.pi * (0.62 + 0.76 * (i + 0.5) / 17) if i < 17 else 0
        x, y = 150 + math.cos(a) * 345, math.sin(a) * 590
        if abs(y) > 190:
            old.rock(p, (x, y, 14), (rng.uniform(26, 40), rng.uniform(34, 52), rng.uniform(26, 44)), rng, rng.uniform(0.1, 0.6))
    return p


@functools.lru_cache(maxsize=None)
def straw_guard(seed):
    """When there were too few left to stand watch, they dressed up posts. 1 is well made, 4 wears a bucket."""
    p, rng = Part(f"StrawGuard{seed}"), random.Random(seed + 6130)
    lean = (2, -5, 7, -11)[seed - 1]
    top = lambda z, y=0.0, x=0.0: (x, y + math.tan(math.radians(lean)) * z, z)
    pole(p, top(-10), top(196), 6, rng)
    pole(p, top(138, -52), top(146, 52), 4.5, rng)
    straw = (0.95, 0.78, 0.5)
    if seed < 4:
        x, y, z = top(70)
        holy.gown(p, [(z - 34, 30, 42, x, y - 3, 5), (z + 20, 24, 34, x, y, 4), (z + 66, 22, 36, x, top(136)[1], 3), (z + 82, 9, 14, x, top(150)[1], 1)], "tent_cloth", 7, 22, ((0.5, 0.62, 0.95), (0.55, 0.58, 0.8), (0.62, 0.56, 0.56))[seed - 1], seed=seed)
        carve.solid(p, shapes.ball(15, 15, 18, 10, 7), "thatch", top(168), tint=straw, sharp=None, rng=rng)
        carve.turned(p, shapes.lathe([(0, 32), (7, 29), (15, 21), (17, 9), (16, 0), (25, -2), (25, 1)][::-1], 16), "iron", top(170), (lean, (8, 16, 24)[seed - 1], 0), tint=(0.42, 0.42, 0.5))
    else:
        carve.turned(p, shapes.lathe([(0, 32), (17, 32), (21, 0), (19, 0), (15, 28), (0, 28)][::-1], 14), "wood_planks", top(172), (lean - 6, 10, 0), tint=(0.8, 0.66, 0.5))
        carve.hoop(p, top(180), 19.6, 1.5, 5, rng, rot=(lean - 6, 10, 0))
        for y in (-7, 7):
            p.add(shapes.ball(2.6, 2.6, 2.6, 7, 5), "iron", top(184, y, -19), tint=(0.02, 0.02, 0.02))
    for y, z in ((-54, 138), (54, 146)):
        for _ in range(7):
            x, b, c = top(z, y)
            carve.solid(p, shapes.tube([(x, b, c), (x + rng.uniform(-9, 9), b + math.copysign(rng.uniform(9, 20), y), c + rng.uniform(-14, 7))], [1.5, 0.7], 4), "thatch", tint=straw, sharp=None, rng=rng)
    if seed < 3:
        siege.shield(p, top(104, -44, -24), (0, -4, 10), siege.CAME, 0.8)
    if seed != 3:
        x, y, z = top(140, 56, -8)
        pole(p, (x, y, 0), (x + 4, y + 4, 246 if seed < 4 else 170), 2.6, rng, (0.7, 0.58, 0.5))
        if seed < 4:
            carve.turned(p, shapes.gem(7, 34, 4), "iron", (x + 4, y + 4, 244), tint=(0.66, 0.66, 0.76))
        else:  # A broom
            for _ in range(16):
                carve.solid(p, shapes.tube([(x + 4, y + 4, 160), (x + 4 + rng.uniform(-13, 13), y + 4 + rng.uniform(-13, 13), rng.uniform(198, 214))], [2.2, 0.8], 4), "thatch", tint=straw, sharp=None, rng=rng)
    return p


def horse_bones(p, at, yaw, rng, tied=None):
    """A horse that lay down at its rope and was not fed. What is left of it, along Y, its head to +Y."""
    turn = lambda q: tuple(a + b for a, b in zip(shapes.rotate(q, (0, 0, yaw)), at))
    bone = lambda points, radii, sides=6: carve.solid(p, shapes.tube([turn(q) for q in carve.path(points, 3)], [carve.along(radii, k / (3 * (len(points) - 1))) for k in range(3 * (len(points) - 1) + 1)], sides), "bone", tint=(0.92, 0.86, 0.76), sharp=None, rng=rng)
    spine = [(18, -92, 34), (10, -50, 46), (2, 0, 48), (0, 46, 50), (-6, 84, 62), (-16, 122, 76), (-24, 146, 62)]
    bone(spine, [5, 5.5, 5.5, 6, 6, 5, 4.5])
    for i in range(9):
        y, big = -38 + i * 10.5, 1 - 0.07 * abs(i - 5)
        for side in (-1, 1):
            bone([(3, y, 47), (3 + side * 30 * big, y + 2, 42), (3 + side * 36 * big, y + 5, 18), (3 + side * 20 * big, y + 7, 2)], [2.2, 2.4, 2.0, 1.2], 5)
    for side in (-1, 1):
        bone([(14, -74, 38), (14 + side * 34, -52, 22), (10 + side * 40, -96, 8), (4 + side * 30, -70, 4)], [6, 4.5, 3.6, 4])
        bone([(-2, 52, 40), (-4 + side * 28, 60, 20), (-22 + side * 24, 30, 7), (-36 + side * 20, 56, 4)], [5.5, 4.2, 3.4, 4])
    # The long skull, with the bridle still on it
    line = [(-24, 146, 60), (-34, 160, 46), (-50, 178, 22), (-58, 188, 9)]
    bone(line, [11, 13, 8.5, 5.5], 9)
    for side in (-7, 7):
        p.add(shapes.ball(3.4, 3.8, 3.8, 7, 5), "iron", turn((-39 + side * 0.9, 163 + side * 0.8, 50)), tint=(0.03, 0.02, 0.02))
    carve.hoop(p, turn((-46, 173, 29)), 9.5, 1.4, 4, rng, "tent_cloth", (0.45, 0.24, 0.16), 12, (36, 32, yaw))
    if tied:
        river.rope(p, turn((-46, 173, 36)), tied, 12, 1.5, (0.72, 0.6, 0.46))


@functools.lru_cache(maxsize=None)
def picket_line(seed):
    """Three horses at one rope, along Y. Nobody untied them."""
    p, rng = Part(f"PicketLine{seed}"), random.Random(seed + 6140)
    for y in (-330, 0, 330):
        pole(p, (40, y, -10), (38, y + rng.uniform(-8, 8), 104), 7, rng)
    for a in (-330, 0):
        river.rope(p, (38, a, 92), (38, a + 330, 92), 16, 2.2, (0.72, 0.6, 0.46))
    for y, x, yaw in ((-250, -70, 14), (20, -92, -12), (250, -60, 22)):
        horse_bones(p, (x, y - 110, 0), yaw, rng, (38, y, 84))
    carve.plank(p, (40, 210, 6), (76, -150, 30), (0, 4, 0), rng)  # An empty trough
    for x in (56, 96):
        carve.plank(p, (6, 210, 34), (x, -150, 42), (0, 0, 0), rng)
    return p


@functools.lru_cache(maxsize=None)
def long_table():
    """Supper in the camp: bread of white flour, a boot in the pot, and four who did not get up again. Along Y."""
    p, rng = Part("LongTable"), random.Random(6150)
    for k, x in enumerate((-31, 0, 31)):
        carve.plank(p, (30, 560, 7), (x, 0, 78), (0, rng.uniform(-1, 1), 0), rng, (0.66, 0.56, 0.5))
    for y in (-225, 0, 225):
        for x in (-34, 34):
            carve.timber(p, (x * 1.15, y, 0), (-x * 0.9, y, 76), 9, rng, (0.5, 0.42, 0.4))
    for x in (-96, 96):
        carve.plank(p, (30, 520, 7), (x, 0, 42), (0, 0, 0), rng, (0.6, 0.5, 0.46))
        for y in (-200, 200):
            carve.cut(p, (22, 14, 40), "wood_planks", (x, y, 20), tint=(0.46, 0.38, 0.36))
    for i, y in enumerate((-220, -130, -40, 60, 150, 235)):
        for x in (-28, 28):
            carve.turned(p, shapes.lathe([(0, 1), (9, 1), (16, 6), (17, 7), (9, 3), (0, 3)], 14), "wood_planks", (x, y, 82), tint=(0.5, 0.4, 0.36), smooth=True)
            if (i * 2 + (x > 0)) % 5:
                carve.solid(p, shapes.ball(8, 11, 6, 9, 6), "wax", (x, y, 90), (0, 0, rng.uniform(0, 180)), (0.95, 0.9, 0.84), sharp=None, rng=rng)
    for y, x in ((-90, 6), (190, -4)):
        holy.candle(p, x, y, 82, 15, 3.4)
    carve.turned(p, shapes.lathe([(0, 0), (22, 1), (29, 14), (27, 30), (23, 32), (23, 28), (0, 26)], 16), "iron", (0, 12, 82), tint=(0.24, 0.23, 0.27), smooth=True)
    boot(p, (-4, 10, 104), 40, rng, (0, 62, 0))
    for x, y, yaw, kind in ((92, -150, 0, 1), (92, 60, 0, 2), (92, 190, 0, 0), (-92, -40, 180, 3)):
        # Sunk forward onto the boards
        side = 1 if x > 0 else -1
        j = {"head": (side * 26, y + 4, 99), "neck": (side * 46, y, 97), "hip": (side * 94, y, 54), "elbowL": (side * 44, y + 32 * side, 88), "elbowR": (side * 40, y - 32 * side, 88), "handL": (side * 12, y + 26 * side, 86), "handR": (side * 8, y - 20 * side, 86),
             "kneeL": (side * 58, y + 13 * side, 50), "kneeR": (side * 58, y - 13 * side, 50), "footL": (side * 62, y + 13 * side, 6), "footR": (side * 70, y - 13 * side, 6)}
        forest.body(p, j, rng, siege.RAGS[1 if kind != 2 else 4], kind=kind)
    return p


def boot(p, at, yaw, rng, tilt=(0, 0, 0), tint=(0.5, 0.33, 0.25), size=1.0):
    """One boot. Its toe points to -X at yaw 0."""
    put = lambda q: tuple(a + b * size for a, b in zip(at, shapes.rotate(shapes.rotate(q, tilt), (0, 0, yaw))))
    shaft = [(4, 0, 32), (4, 0, 20), (2, 0, 9), (-8, 0, 6), (-19, 0, 4.5), (-25, 0, 4)]
    carve.solid(p, shapes.tube([put(q) for q in carve.path(shaft, 2)], [carve.along([7.4, 6.6, 7.4, 6.4, 5.6, 2.6], k / 10) * size for k in range(11)], 10), "tent_cloth", tint=tint, sharp=None, rng=rng)
    carve.solid(p, shapes.ball(6.0 * size, 6.0 * size, 1.2 * size, 9, 4), "iron", put((4, 0, 32.4)), (tilt[0], tilt[1], yaw), (0.03, 0.02, 0.02), rng=rng)


@functools.lru_cache(maxsize=None)
def tally_stone():
    """A standing stone on which somebody counted the days, and then the weeks, and then only scratched."""
    p, rng = Part("TallyStone"), random.Random(6160)
    front = carve.standing(p, rng, 290, 170, 70, 0.05)
    for row in range(9):
        for k in range(9 - row // 2):
            if row > 6 and rng.random() < 0.5:
                continue
            y, z = -62 + k * 15 + rng.uniform(-2, 2) * row, 236 - row * 22 + rng.uniform(-1, 1) * row
            if abs(y) > 70:
                continue
            a, b = (front(y - 1, z - 8) - 1.2, y - 1, z - 8), (front(y + 1, z + 8) - 1.2, y + 1 + rng.uniform(-0.6, 0.6) * row, z + 8)
            carve.solid(p, shapes.tube([a, b], [1.7, 1.3], 4), "bone", tint=(0.95, 0.92, 0.9), sharp=None, rng=rng)
    return p


@functools.lru_cache(maxsize=None)
def messenger():
    """He brought the order. The arrows in his back are those of the camp that waited for it."""
    p, rng = Part("Messenger"), random.Random(6170)
    horse_bones(p, (70, 30, 0), 64, rng)
    forest.corpse_into(p, (-40, -30, 0), rng, 200, prone=True, kind=1, cloth=(0.95, 0.3, 0.28))
    for x, y, lean in ((-48, -24, 12), (-66, -38, -8), (-30, -18, 20), (-58, -12, 2)):
        siege.arrow(p, (x, y, 16), lean, rng.uniform(0, 360), 58, (0.6, 0.74, 1.0))
    # The satchel, and the letter with its seal
    carve.cut(p, (30, 42, 14), "tent_cloth", (-128, -56, 8), (4, 6, 24), (0.5, 0.3, 0.2))
    carve.cut(p, (24, 34, 1.4), "wax", (-150, -96, 4), (4, -8, -18), (1.0, 0.95, 0.84))
    carve.turned(p, shapes.cylinder(5, 2.4, 4, 12), "cloth", (-150, -96, 5), (4, -8, 0), (1.0, 0.16, 0.12))
    return p


@functools.lru_cache(maxsize=None)
def last_guard():
    """The only one in the line who is not made of straw. He still aims."""
    p, rng = Part("LastGuard"), random.Random(6180)
    for y in (-50, 0, 50):
        pole(p, (-20, y, -8), (-24, y + rng.uniform(-6, 6), 78 + rng.uniform(-6, 8)), 7, rng)
    carve.plank(p, (9, 170, 24), (-24, 0, 62), (3, 6, 0), rng)
    carve.plank(p, (9, 160, 22), (-22, 0, 30), (-4, 2, 0), rng)
    j = {"head": (-10, 4, 148), "neck": (0, 0, 134), "hip": (10, 0, 84), "elbowL": (-20, -28, 116), "elbowR": (4, 32, 112), "handL": (-44, -8, 112), "handR": (-22, 10, 110), "kneeL": (-6, -10, 44), "kneeR": (14, 11, 44), "footL": (4, -12, 5), "footR": (22, 14, 5)}
    forest.body(p, j, rng, (0.5, 0.62, 0.95), kind=2)
    carve.turned(p, shapes.lathe([(0, 32), (7, 29), (15, 21), (17, 9), (16, 0), (25, -2), (25, 1)][::-1], 16), "iron", (-12, 4, 152), (0, 10, 0), tint=(0.42, 0.42, 0.5))
    carve.timber(p, (-12, 8, 118), (-84, 0, 104), 6, rng, (0.5, 0.36, 0.3))
    carve.solid(p, shapes.tube(carve.path([(-58, -36, 106), (-76, -18, 107), (-80, 1, 106), (-76, 20, 107), (-58, 38, 106)], 2), [2.4] * 9, 6), "iron", tint=(0.5, 0.5, 0.56), sharp=None, rng=rng)
    return p


@functools.lru_cache(maxsize=None)
def wind_thorn(seed, height=330):
    """A thorn tree that the wind has combed towards +Y. Low and wide, so that it hides little."""
    p, rng = Part(f"WindThorn{seed}"), random.Random(seed + 6190)
    line = carve.path([(0, 0, -12), (6, 12, height * 0.22), (0, 50, height * 0.44), (-6, 120, height * 0.62)], 5)
    thick = height * 0.06
    old.bark(p, [(0, 0, -12), (6, 12, height * 0.22), (0, 50, height * 0.44), (-6, 120, height * 0.62)], [thick * 1.5, thick, thick * 0.8, thick * 0.5], rng, 14, 0.16, 4)
    for i in range(7):
        q = line[6 + i % 8]
        a = math.radians(rng.uniform(40, 140))
        far = height * rng.uniform(0.34, 0.66)
        end = (q[0] + math.cos(a) * far * 0.9, q[1] + math.sin(a) * far, q[2] + height * rng.uniform(0.06, 0.24))
        old.bark(p, [q, tuple((c + d) / 2 + rng.uniform(-14, 14) for c, d in zip(q, end)), end], [thick * 0.5, thick * 0.32, thick * 0.12], rng, 8, 0.14, 3)
        for k in range(2):
            old.mass(p, (end[0], end[1] - far * 0.3 * k, end[2] + 14), height * rng.uniform(0.15, 0.21), rng, 0.8 - 0.14 * k, 0.5, 14, 1.1, (0.86, 0.6, 0.6))
    return p


# The foot of the mountain

def _features(y, z, kind):
    """How far a face stands out at a place of it: y and z from -1 to 1, in parts of its half height."""
    z = z * 0.9 - 0.1
    bell = lambda a, b, u, v: math.exp(-((y - a) / u) ** 2 - ((z - b) / v) ** 2)
    if kind == "hollow":  # They went on and on
        return -0.66 * math.exp(-((y / 0.44) ** 2 + ((z + 0.05) / 0.62) ** 2) ** 2)
    nose = {"great": 1.9, "flat": 0.15, "none": -0.6}.get(kind, 1.0)
    off = 0.16 if kind == "crooked" else 0.0
    out = 0.07 * (bell(-0.24, 0.24, 0.2, 0.07) + bell(0.24, 0.24 + off * 0.7, 0.2, 0.07)) - 0.14 * (bell(-0.25, 0.08, 0.15, 0.1) + bell(0.25, 0.08 + off, 0.15, 0.1))
    out += 0.085 * (bell(-0.25, 0.06, 0.11, 0.055) + bell(0.25, 0.06 + off, 0.11, 0.055))  # Lids: all of them sleep
    if -0.34 < z < 0.3:
        t = (0.3 - z) / 0.56
        out += nose * 0.27 * min(1.0, t) ** 1.2 * math.exp(-((y - off * t) / (0.065 + 0.05 * t)) ** 2) * smooth(-0.34, -0.22, z)
    smile = 0.05 * (abs(y) / 0.2) ** 2 * (1 if kind == "fair" else -1)
    out += 0.07 * (math.exp(-(y / 0.17) ** 2 - ((z + 0.4 - smile) / 0.045) ** 2) + math.exp(-(y / 0.13) ** 2 - ((z + 0.5 - smile) / 0.05) ** 2)) - 0.05 * math.exp(-(y / 0.2) ** 2 - ((z + 0.45 - smile) / 0.018) ** 2)
    if kind == "fair":  # Her hair, parted in the middle
        line = smooth(0.34, 0.44, z + 0.5 * y * y - 0.1 * abs(y))
        out += line * (0.085 + 0.022 * math.sin(46 * abs(y) + 9 * z) - 0.07 * math.exp(-(y / 0.03) ** 2))
    return out + 0.07 * bell(0, -0.74, 0.16, 0.12) + 0.05 * (bell(-0.36, -0.12, 0.16, 0.2) + bell(0.36, -0.12, 0.16, 0.2))


def face(p, at, size, rot, kind, rng, tint=PALE, material="bone", fine=1.0, rough=0.0):
    """A head without a body. size is its half height, kind one of plain, great, flat, none, crooked, hollow and fair."""
    sides, rows = round(40 * fine), round(34 * fine)
    lumps = carve.noise(rng, 0.3)
    verts, colours = [], []
    for j in range(rows + 1):
        z = -math.cos(math.pi * j / rows)
        flat = math.sqrt(max(0.0, 1 - z * z))
        wide = 0.7 * (1 - 0.3 * smooth(-0.15, -1.0, z))
        for i in range(sides):
            # More corners in front than behind
            a = math.tau * i / sides
            a = a - 0.55 * math.sin(a)
            x, y = math.cos(a) * flat * 0.84, math.sin(a) * flat * wide
            front = smooth(0.1, 0.5, math.cos(a)) * flat ** 0.4
            f = _features(y, z, kind) * front if front > 0 else 0.0
            f *= 1.0 if kind == "hollow" else 1.45  # It has to be read from far
            x += f + rough * lumps((x, y, z))
            verts.append(shapes.rotate((-x * size, y * size, z * size), rot))
            colours.append(max(0.16, min(1.1, 0.74 + 2.9 * f if f < 0 else 0.74 + 1.2 * f)) * (0.72 + 0.28 * smooth(-1, 0.4, z)))
    faces = [(j * sides + (i + 1) % sides, j * sides + i, (j + 1) * sides + i, (j + 1) * sides + (i + 1) % sides) for j in range(rows) for i in range(sides)]
    carve.put(p, [tuple(a + b for a, b in zip(v, at)) for v in verts], faces, material, None, colours, None, tint, rng=rng)


SPOILT = ("crooked", "great", "none", "flat", "plain", "hollow")


@functools.lru_cache(maxsize=None)
def scree(seed, width=420):
    """What looks like scree from afar. None of them was right."""
    p, rng = Part(f"FaceScree{seed}"), random.Random(seed + 6200)
    for i in range(round(width / 11)):
        t = rng.random() ** 0.7
        y, x = rng.gauss(0, 0.27) * width, -150 * t + 70
        size = rng.uniform(16, 30) * (0.7 + 0.8 * t)
        z = 86 * (1 - t) * max(0.1, 1 - abs(y) / width * 1.6) + size * 0.35
        if i % 5 < 2:
            face(p, (x, y, z), size * 1.15, (rng.uniform(-50, 50), rng.uniform(15, 75), rng.uniform(-50, 50)), SPOILT[i % 6], rng, tuple(c * rng.uniform(0.62, 0.9) for c in PALE), fine=0.5)
        else:
            old.rock(p, (x, y, z * 0.8), (size, size * 1.2, size * 0.8), rng, 0.05, ROCK, sides=9, rings=6)
    return p


@functools.lru_cache(maxsize=None)
def nose_shelf():
    """A shelf of noses, from the smallest to the largest, to choose from."""
    p, rng = Part("NoseShelf"), random.Random(6210)
    for y in (-170, 170):
        carve.timber(p, (26, y, -6), (22, y, 176), 11, rng, (0.5, 0.42, 0.4))
        carve.timber(p, (-26, y, -6), (18, y, 120), 8, rng, (0.5, 0.42, 0.4))
    for row, z in enumerate((54, 104, 154)):
        carve.plank(p, (40, 372, 6), (0, 0, z), (0, 0, rng.uniform(-1, 1)), rng, (0.62, 0.53, 0.48))
        y, k = -160.0, 0
        while y < 150:
            size = 7 + 3.2 * row + 0.55 * k * (1 + row * 0.5)
            if rng.random() < 0.9:
                yaw = rng.choice((-1, 1)) * rng.uniform(38, 60)
                put = lambda q: tuple(u + w for u, w in zip(shapes.rotate((q[0] * size, q[1] * size, q[2] * size), (0, 0, yaw)), (0, y, z + 3)))
                nose = carve.path([(0.25, 0, 2.3), (-0.2, 0, 1.5), (-0.85, 0, 0.62), (-0.4, 0, 0.36), (0.2, 0, 0.34)], 3)
                carve.solid(p, shapes.tube([put(q) for q in nose], [size * carve.along([0.16, 0.26, 0.4, 0.42, 0.34], k / 12) for k in range(13)], 10), "bone", tint=tuple(c * rng.uniform(0.75, 1.0) for c in PALE), sharp=None, rng=rng)
                for side in (-1, 1):
                    carve.solid(p, shapes.ball(size * 0.34, size * 0.24, size * 0.28, 8, 5), "bone", put((-0.2, side * 0.4, 0.34)), (0, 0, yaw), PALE, sharp=None, rng=rng)
                    p.add(shapes.ball(size * 0.16, size * 0.12, size * 0.1, 7, 4), "iron", put((-0.44, side * 0.34, 0.1)), (0, 0, yaw), tint=(0.03, 0.02, 0.02))
            y += size * 2.3 + 5
            k += 1
    holy.candle(p, -12, 164, 157, 16, 3.4)
    return p


@functools.lru_cache(maxsize=None)
def saint():
    """The saint of the mountain, half out of the rock, with folded hands. They were never told to stop, and her face is a hole by now. About 1250 high."""
    p, rng = Part("MountainSaint"), random.Random(6220)
    random.seed(6220)
    holy.gown(p, [(-60, 330, 440, 90, 0, 20), (160, 290, 390, 80, 0, 26), (420, 240, 330, 70, 0, 24), (640, 220, 330, 70, 0, 16), (760, 190, 310, 76, 0, 9), (840, 130, 190, 80, 0, 5)], "bone", 13, 60, tuple(0.62 * c for c in ROCK), seed=5)
    # The hood, and what is left of the face in it
    hood = [(790, 150, 176, 84, 0, 5), (880, 170, 190, 84, 0, 5), (1010, 176, 186, 92, 0, 4), (1120, 140, 142, 104, 0, 3), (1180, 60, 62, 112, 0, 1), (1190, 4, 4, 114, 0, 0)]
    holy.gown(p, hood, "bone", 9, 48, tuple(0.66 * c for c in ROCK), seed=6, arc=(-142, 142))
    face(p, (8, 0, 985), 172, (0, 12, 0), "hollow", rng, tuple(0.95 * c for c in PALE), fine=1.5, rough=0.016)
    for i in range(70):  # Every stroke is still there
        a, r = rng.uniform(0, math.tau), rng.uniform(0.2, 1.0)
        y, z = math.cos(a) * r * 78, 975 + math.sin(a) * r * 108
        carve.solid(p, shapes.tube([(-132 + 100 * (1 - r), y, z - 11), (-128 + 100 * (1 - r), y + 4, z + 11)], [1.0, 2.6], 4), "bone", tint=(0.3, 0.3, 0.36), sharp=None, rng=rng)
    # Arms, and hands that were finished long ago and are perfect
    for side in (-1, 1):
        holy.gown(p, [(520, 74, 84, -150, side * 216, 9), (600, 84, 90, -90, side * 246, 10), (690, 78, 80, -10, side * 262, 7), (770, 50, 56, 50, side * 236, 3)], "bone", 7, 26, tuple(0.7 * c for c in ROCK), seed=7 + side)
        carve.solid(p, shapes.tube(carve.path([(-168, side * 196, 548), (-226, side * 120, 566), (-262, side * 34, 590)], 3), [62, 60, 56, 50, 44, 38, 34], 14), "bone", tint=tuple(0.74 * c for c in ROCK), sharp=None, rng=rng)
        carve.solid(p, shapes.tube([(-262, side * 20, 580), (-280, side * 17, 640), (-284, side * 15, 690)], [34, 36, 30], 12), "bone", tint=PALE, sharp=None, rng=rng)
        for i in range(4):
            x = -258 - i * 16
            carve.solid(p, shapes.tube([(x, side * 13, 672), (x - 3, side * 11, 722 + (10, 22, 20, 4)[i]), (x - 2, side * 8, 760 + (12, 30, 26, 2)[i])], [10.5, 9.5, 5.5], 9), "bone", tint=PALE, sharp=None, rng=rng)
    # The rock that she has not left yet
    for i in range(34):
        a = rng.uniform(-1, 1)
        y, z = a * 520, rng.uniform(-10, 420) * (0.45 + 0.55 * abs(a))
        size = rng.uniform(60, 120)
        old.rock(p, (40 + rng.uniform(-70, 120) + 90 * (1 - abs(a)) * 0, y if abs(y) > 300 else math.copysign(300 + rng.uniform(0, 160), y), z), (size, size * 1.15, size), rng, 0.12, tuple(0.62 * c for c in ROCK), sides=12, rings=8)
    # The scaffold, with lamps, ladders and nobody
    for side in (-1, 1):
        for x in (-250, -60):
            for y in (430, 560):
                pole(p, (x, side * y, -20), (x + 10, side * (y - 24), 1020), 11, rng, (0.5, 0.42, 0.4))
        for level, z in enumerate((250, 560, 860)):
            for x in (-250, -155, -60):
                carve.plank(p, (86, 210, 9), (x, side * 490, z), (rng.uniform(-2, 2), 0, rng.uniform(-3, 3)), rng, (0.6, 0.51, 0.47))
            for y in (432, 556):
                pole(p, (-290, side * y, z - 12), (-20, side * y, z - 10), 7, rng, (0.5, 0.42, 0.4))
            pole(p, (-256, side * 430, z - 290), (-256, side * 560, z - 20), 6, rng, (0.5, 0.42, 0.4))
            ladder = (-262, side * (462 if level % 2 else 520))
            for dy in (-17, 17):
                pole(p, (ladder[0] - 34, ladder[1] + dy, z - 300), (ladder[0], ladder[1] + dy, z + 34), 4, rng, (0.62, 0.52, 0.46))
            for k in range(9):
                t = k / 9
                pole(p, (ladder[0] - 34 + 34 * t, ladder[1] - 17, z - 284 + 300 * t), (ladder[0] - 34 + 34 * t, ladder[1] + 17, z - 284 + 300 * t), 2.6, rng, (0.62, 0.52, 0.46))
    # The bridge in front of her face, on which they stood
    for x in (-236, -190):
        carve.plank(p, (44, 880, 10), (x, 0, 866), (0, 0, rng.uniform(-0.6, 0.6)), rng, (0.62, 0.53, 0.48))
    for y, z in ((-500, 940), (500, 940), (-150, 884), (180, 884), (-520, 330), (520, 640)):
        carve.lantern(p, (-250, y, z), rng, 1.5)
    return p


@functools.lru_cache(maxsize=None)
def fair_face():
    """The right one. It is not the face of a saint, and he never showed it to anybody. Its maker leans on it."""
    p, rng = Part("FairFace"), random.Random(6230)
    face(p, (40, 0, 92), 122, (0, 32, 0), "fair", rng, (1.0, 0.98, 0.96), fine=1.5)
    for i in range(9):
        old.rock(p, (60 + rng.uniform(-30, 60), -150 + i * 36, 8), (34, 40, 30), rng, 0.55, ROCK, sides=10, rings=7)
    forest.corpse_into(p, (-52, 104, 0), rng, -32, seat=True, kind=3, cloth=forest.RAGS[2])
    pole(p, (-92, 66, 4), (-120, 50, 5), 3, rng)
    carve.cut(p, (14, 9, 9), "iron", (-122, 49, 6), (0, 0, 30), (0.5, 0.5, 0.56))
    for i in range(16):
        a = math.pi * (0.6 + 0.8 * i / 15)
        holy.candle(p, 30 + math.cos(a) * rng.uniform(120, 150), math.sin(a) * rng.uniform(130, 165), 0, rng.uniform(6, 24), 3.4)
    return p


@functools.lru_cache(maxsize=None)
def hewn_step(seed, width=430):
    """One of the steps of the pilgrims, along Y, flush with the ground in its middle. Each was cut by somebody else."""
    p, rng = Part(f"HewnStep{seed}"), random.Random(seed + 6240)
    y = -width / 2
    while y < width / 2 - 20:
        long = min(rng.uniform(64, 128), width / 2 - y)
        if rng.random() < 0.94:
            old.block(p, (rng.uniform(44, 54), long - 4, 34), (rng.uniform(-4, 4), y + long / 2, -10 + rng.uniform(-2.5, 1.5)), (rng.uniform(-2, 2), rng.uniform(-3, 3), rng.uniform(-4, 4)), rng, rng.uniform(0, 0.3), (0.9, 0.9, 0.94))
        y += long
    return p


@functools.lru_cache(maxsize=None)
def step_post(seed):
    """Stands at both sides of a stair: a short pillar with a face that did not become anything else, and lights at its foot."""
    p, rng = Part(f"StepPost{seed}"), random.Random(seed + 6250)
    old.block(p, (62, 62, 30), (0, 0, 10), (0, 0, 4), rng, 0.3)
    old.block(p, (44, 44, 120), (0, 0, 80), (1, 1, rng.uniform(-5, 5)), rng, 0.15)
    old.block(p, (58, 58, 18), (0, 0, 146), (0, 0, 3), rng, 0.2)
    face(p, (0, 0, 190), 40, (0, 26, rng.uniform(-12, 12)), SPOILT[seed % 4], rng, tuple(0.66 * c for c in PALE), fine=0.9)
    for i in range(7):
        holy.candle(p, -44 + rng.uniform(-12, 8), -36 + i * 12, 0, rng.uniform(6, 20), 3.2)
    for i in range(3):
        holy.candle(p, -22, -14 + i * 14, 155, rng.uniform(6, 16), 3.0)
    return p


@functools.lru_cache(maxsize=None)
def quarry_crane():
    """Lifts a block that nobody has asked for. Its arm points to +Y, and the block hangs there with half a face."""
    p, rng = Part("QuarryCrane"), random.Random(6260)
    for a, b in (((-70, -90, -8), (0, 0, 430)), ((90, -60, -8), (0, 0, 430)), ((0, 90, -8), (0, 0, 430))):
        carve.timber(p, a, b, 19, rng, (0.55, 0.46, 0.43))
    carve.timber(p, (0, -150, 350), (0, 330, 560), 17, rng, (0.55, 0.46, 0.43))
    carve.links(p, (0, 312, 548), (0, 312, 292), rng, 15)
    carve.turned(p, shapes.cylinder(26, 110, 26, 14), "wood_planks", (-55, -36, 92), (0, 90, 0), (0.6, 0.5, 0.45))
    river.rope(p, (0, -140, 356), (0, -36, 96), 4, 3, (0.72, 0.6, 0.46))
    old.block(p, (120, 130, 150), (0, 312, 210), (3, 2, 14), rng, 0.0, (0.95, 0.95, 1.0))
    face(p, (-42, 300, 212), 58, (0, 24, 14), "plain", rng, PALE, fine=0.9)
    for side in (-1, 1):
        river.rope(p, (0, 312, 296), (side * 40, 312 + side * 50, 280), 0, 3, (0.72, 0.6, 0.46))
    for i, (x, y) in enumerate(((-40, 180), (40, 440), (110, 250))):
        old.block(p, (88, 104, 70), (x, y, 30), (0, 0, i * 40), rng, 0.1, (0.9, 0.9, 0.96))
    return p


@functools.lru_cache(maxsize=None)
def half_made(seed):
    """A saint that was left in her block: 1 has only hands, 2 only feet, 3 a fine hat."""
    p, rng = Part(f"HalfMade{seed}"), random.Random(seed + 6270)
    high = (230, 190, 250)[seed - 1]
    old.block(p, (110, 120, high), (0, 0, high / 2 - 10), (rng.uniform(-3, 3), rng.uniform(-3, 3), 6), rng, 0.15, (0.9, 0.9, 0.96))
    if seed == 1:
        for side in (-1, 1):
            for i in range(4):
                carve.solid(p, shapes.tube([(-58, side * 9, 120 + i * 9), (-78 - i, side * 8, 146 + i * 5), (-74, side * 5, 170 + i * 3)], [6, 5, 3], 7), "bone", tint=PALE, sharp=None, rng=rng)
    elif seed == 2:
        for side in (-22, 22):
            for i in range(5):
                carve.solid(p, shapes.ball(13 - i, 7.5 - i, 8 - i, 9, 6), "bone", (-64 + abs(i - 1) * 3, side + (i - 2) * 9 * math.copysign(1, side), 12), tint=PALE, sharp=None, rng=rng)
    else:
        face(p, (-20, 0, high + 30), 52, (0, 18, 6), "great", rng, PALE, fine=0.9)
        carve.turned(p, shapes.lathe([(50, 0), (52, 5), (33, 11), (27, 46), (36, 72), (0, 84)], 16), "bone", (2, 0, high + 66), (0, 16, 0), PALE)
    for i in range(8):
        old.rock(p, (rng.uniform(-120, -60), rng.uniform(-90, 90), 5), (11, 15, 9), rng, 0, ROCK, sides=8, rings=5)
    return p


# The meadow

@functools.lru_cache(maxsize=None)
def moonbell(seed, height=120):
    """What grows out of those who lie down here. Bells that hang from a bent stem and give a cool light."""
    p, rng = Part(f"Moonbell{seed}_{height}"), random.Random(seed * 17 + height)
    for i in range(3 if height > 90 else 2):
        a, tall = rng.uniform(0, math.tau), height * (1.0 - 0.24 * i)
        way = (-0.3 + 0.5 * math.cos(a), math.sin(a))
        line = carve.path([(0, 0, -4), (way[0] * tall * 0.05, way[1] * tall * 0.07, tall * 0.5), (way[0] * tall * 0.14, way[1] * tall * 0.2, tall * 0.9), (way[0] * tall * 0.3, way[1] * tall * 0.44, tall), (way[0] * tall * 0.42, way[1] * tall * 0.6, tall * 0.88)], 3)
        thick = 1.2 + height * 0.014
        carve.solid(p, shapes.tube(line, [thick * (1 - 0.6 * k / len(line)) for k in range(len(line))], 6), "glow_cap", tint=(0.05, 0.13, 0.12), sharp=None, rng=rng)
        for k, at in enumerate((line[-1], line[-4], line[-7])):
            size = height * (0.095 - 0.018 * k)
            drop = (at[0], at[1], at[2] - size * 1.9)
            shape = shapes.lathe([(size * 1.12, 0), (size * 0.84, size * 0.5), (size * 0.72, size * 1.1), (size * 0.34, size * 1.7), (0, size * 1.9)], 10)
            carve.solid(p, shape, "glow_cap", drop, (rng.uniform(-14, 14), rng.uniform(-14, 14), 0), MOONLIT, lambda q, s=size: 0.22 + 0.9 * (1 - min(1.0, q[2] / (1.6 * s))) ** 1.5, None, rng)
            glow(p, (drop[0], drop[1], drop[2] + size * 0.1), size * 0.3, (1.0, 0.9, 0.62), 1.3)
    for i in range(5):
        a = math.tau * i / 5 + rng.uniform(-0.4, 0.4)
        long = height * rng.uniform(0.3, 0.46)
        old.card(p, old.PLANTS, (math.cos(a) * 3, math.sin(a) * 3, -2), long, rng.uniform(-30, 30), 30, rng.uniform(-40, 40), 0.3, 0.72, 10 + i % 2, 4)
    return p


def _wound(x, y):
    """1 in the open side of the hart. Its edge is torn."""
    off = 0.2 * math.sin(y * 0.061 + 1.0) + 0.13 * math.sin(y * 0.15 + x * 0.05)
    return math.exp(-(((x + 112) / (84 + 28 * off)) ** 2 + ((y - 20 - 24 * off) / 150) ** 2) ** 2)


def _hart(scale=1.0):
    """The shape of a deer that is curled up, its head brought round to the front. Returns height(x, y) and the same without the wound."""
    k = scale
    parts = [ball(0, 0, 80 * k, 235 * k, 440 * k, 250 * k), ball(-40 * k, 300 * k, 80 * k, 215 * k, 215 * k, 215 * k), ball(10 * k, -300 * k, 90 * k, 190 * k, 190 * k, 235 * k),
             limb([(-20 * k, -400 * k, 220 * k), (-120 * k, -560 * k, 190 * k), (-270 * k, -610 * k, 100 * k), (-380 * k, -560 * k, 62 * k)], [135 * k, 104 * k, 82 * k, 74 * k]),
             limb([(-380 * k, -560 * k, 62 * k), (-470 * k, -470 * k, 44 * k), (-540 * k, -390 * k, 26 * k)], [78 * k, 58 * k, 36 * k]),
             limb([(-180 * k, 330 * k, 50 * k), (-330 * k, 190 * k, 30 * k), (-330 * k, 20 * k, 20 * k), (-345 * k, -90 * k, 14 * k)], [88 * k, 44 * k, 26 * k, 26 * k]),
             limb([(-130 * k, -250 * k, 60 * k), (-290 * k, -150 * k, 30 * k), (-270 * k, -310 * k, 16 * k)], [74 * k, 38 * k, 24 * k])]
    whole = lambda x, y: melt([h(x, y) for h in parts], 14 * k)
    return lambda x, y: whole(x, y) - 84 * k * _wound(x / k, y / k), whole


def _antler(p, root, side, size, rng, lights=True):
    """One beam with its tines, and the lights that were hung into it."""
    to = lambda a, b, c: (root[0] + a * size, root[1] + side * b * size, root[2] + c * size)
    line = carve.path([to(0, 0, 0), to(40, 60, 90), to(70, 170, 190), to(40, 250, 320), to(-20, 250, 450), to(-60, 200, 540)], 4)
    shade = (0.92, 0.84, 0.72)
    carve.bole(p, line, [20 * size, 17 * size, 15 * size, 13 * size, 9 * size, 3 * size], 11, 0.14, rng, "bone", shade)
    for i, (a, b, c) in enumerate(((-110, 10, 120), (-120, 60, 100), (-60, 130, 120), (50, 110, 130), (-100, -60, 90))):
        q = line[3 + i * 3]
        tip = (q[0] + a * size, q[1] + side * b * size, q[2] + c * size)
        carve.bole(p, carve.path([q, tuple((u + w) / 2 + o for u, w, o in zip(q, tip, (-8 * size, 0, -20 * size))), tip], 4), [11 * size, 8 * size, 2 * size], 9, 0.12, rng, "bone", shade)
        if lights and i % 2 == 0:
            river.rope(p, tip, (tip[0], tip[1], tip[2] - 66 * size), 0, 1.4)
            carve.lantern(p, (tip[0], tip[1], tip[2] - 84 * size), rng, 1.25)


@functools.lru_cache(maxsize=None)
def great_hart():
    """It lay down where the creek ends, and it is not quite dead. Grass has come up over it, and something lives in its side. 1150 wide, 740 high."""
    p, rng = Part("GreatHart"), random.Random(6300)
    high, whole = _hart()
    fine, broad = carve.noise(rng, 24), carve.noise(rng, 150)
    bumps = lambda x, y: high(x, y) + 2.6 * fine((x, y, 0))

    def look(x, y, z, up):
        wound = _wound(x, y)
        if wound > 0.34 and z > 96:
            return "flesh", tuple(c * (1.12 - wound) * (1 + 0.4 * fine((x, y, 3))) for c in (0.26, 0.2, 0.26))
        if z > 120 and up * 1.15 + 0.3 * broad((x, y, 0)) + 0.1 * fine((x, y, 9)) > 0.9 and x > -250:
            return turf(0.1, 1.0, 0.5 + 0.4 * up)
        light = (0.45 + 0.6 * up) * (0.86 + 0.16 * broad((y, x, 5))) * (0.62 + 0.38 * smooth(0, 120, z))
        belly = smooth(130, 30, z)
        return "old_bark", (light * (1.42 + 0.3 * belly), light * (1.12 + 0.34 * belly), light * (0.92 + 0.42 * belly))
    relief(p, bumps, (-640, -740, 270, 560), 15, look, -18)
    # Its ribs stand over the hollow like the staves of a boat
    for i in range(8):
        y, short = -112 + i * 37 + rng.uniform(-5, 5), 26 * (i in (2, 6))
        points = [(x, y + 11 * math.sin((x + 240) * 0.021), whole(x, y) + 2) for x in (-246 + 2 * short, -212 + short, -176, -140, -104, -66, -34)]
        carve.bole(p, carve.path([q for q in points if q[2] > 0], 3), [5, 7.5, 9, 9.5, 9, 8, 6], 9, 0.12, rng, "bone", (0.86, 0.76, 0.62), lambda q: 0.5 + 0.5 * smooth(90, 260, q[2]))
    for i, (x, y, size) in enumerate(((-150, -60, 84), (-164, 26, 104), (-140, 96, 78), (-112, 40, 66))):
        forest.merge(p, moonbell(1 + i % 3, size), (x, y, high(x, y) - 2), 60 * i)
    # Ears, the shut eye, and a wet nose
    top = lambda x, y: high(x, y)
    for (x, y), way in (((-330, -640), (-10, -96, 40)), ((-372, -500), (34, 84, 62))):
        z = top(x, y) - 8
        line = carve.path([(x, y, z), (x + way[0] * 0.5, y + way[1] * 0.5, z + way[2] * 0.8), (x + way[0], y + way[1], z + way[2])], 3)
        carve.bole(p, line, [13, 25, 26, 20, 4], 9, 0.05, rng, "old_bark", (1.3, 1.05, 0.9))
    eye = [(-446 + math.cos(a) * 17, -528 + math.sin(a) * 24, 0) for a in (0.4, 1.0, 1.6, 2.2, 2.8, 3.4)]
    carve.solid(p, shapes.tube([(x - 6, y - 4, top(x, y) + 1) for x, y, _ in eye], [1.5, 3.4, 4, 4, 3.4, 1.5], 6), "iron", tint=(0.06, 0.04, 0.05), sharp=None, rng=rng)
    carve.solid(p, shapes.ball(15, 19, 13, 10, 7), "iron", (-566, -372, 34), (0, 0, 40), (0.1, 0.08, 0.1), sharp=None, rng=rng)
    for (x, y), side in (((-338, -588), -1), ((-356, -540), 1)):
        _antler(p, (x, y, top(x, y) - 6), side, 1.0, rng)
    return p


@functools.lru_cache(maxsize=None)
def fawn():
    """Under a blanket that somebody knitted, tucked in on every side."""
    p, rng = Part("Fawn"), random.Random(6310)
    size = 0.16
    high, whole = _hart(size)
    cover = lambda x, y: max(whole(x, y) + 2.4, 1.0) if x > -46 and -56 < y < 82 else -99
    edge = carve.noise(rng, 16)
    relief(p, lambda x, y: whole(x, y), (-104, -122, 50, 96), 4.5, lambda x, y, z, up: ("old_bark", tuple(c * (0.5 + 0.6 * up) * (1.35 if fleck(x, y) else 1.0) for c in (1.7, 1.2, 0.9))), -3)
    stripes = ((0.95, 0.3, 0.28), (1.0, 0.86, 0.62), (0.42, 0.5, 0.86))
    relief(p, lambda x, y: cover(x, y) + 1.2 * edge((x, y, 0)) if (x / 62) ** 2 + ((y - 14) / 84) ** 2 < 1 + 0.1 * edge((x, y, 3)) else -99, (-70, -76, 74, 104), 4.5,
           lambda x, y, z, up: ("tent_cloth", tuple(c * (0.5 + 0.6 * up) for c in stripes[int((y + 200) // 15) % 3])), -3)
    for side in (-1, 1):
        x, y = -56, -92 + side * 7
        carve.bole(p, carve.path([(x, y, high(x, y)), (x + 6, y + side * 9, high(x, y) + 10), (x + 9, y + side * 14, high(x, y) + 17)], 2), [3, 5, 4, 1], 8, 0.05, rng, "old_bark", (1.6, 1.15, 0.9))
    return p


def fleck(x, y):
    """The white spots of a fawn."""
    return math.hypot((x + 300) % 15 - 7, (y + 300 + 7 * (int((x + 300) // 15) % 2)) % 15 - 7) < 3.2


@functools.lru_cache(maxsize=None)
def sleeper(seed):
    """Somebody who lay down in the hay for a little while, with folded hands. Boots stand at the end of the bed. Feet towards the camera."""
    p, rng = Part(f"MeadowSleeper{seed}"), random.Random(seed + 6320)
    lumps = carve.noise(rng, 22)
    bed = ball(0, 0, -16, 124, 82, 27)
    relief(p, lambda x, y: bed(x, y) + 2.4 * lumps((x, y, 0)), (-130, -90, 130, 90), 10, lambda x, y, z, up: ("thatch", tuple(c * (0.7 + 0.5 * up) for c in (1.2, 1.0, 0.64))), -4)
    lie = 9
    j = {"head": (76, 2, 13 + lie), "neck": (58, 0, 11 + lie), "hip": (0, 0, 11 + lie), "elbowL": (34, -28, 9 + lie), "elbowR": (34, 28, 9 + lie), "handL": (20, -5, 23 + lie), "handR": (22, 6, 24 + lie),
         "kneeL": (-42, -10, 12 + lie), "kneeR": (-42, 10, 12 + lie), "footL": (-82, -11, 9 + lie), "footR": (-82, 11, 9 + lie)}
    forest.body(p, j, rng, forest.RAGS[seed % 4], kind=(0, 1, 3, 2)[seed % 4])
    legs = limb([(8, 0, 20), (-44, 0, 18), (-88, 0, 16)], [30, 27, 24])
    tint = ((1.1, 0.5, 0.46), (0.66, 0.8, 1.2), (1.25, 1.08, 0.8), (0.8, 0.98, 0.68))[seed % 4]
    relief(p, lambda x, y: max(legs(x, y) + 2 * lumps((x * 2, y * 2, 4)), 6.5 - 0.05 * abs(y)) if -112 < x < 9 + 5 * lumps((0, y, 1)) and abs(y) < 50 + 6 * lumps((x, 0, 2)) else -99, (-116, -60, 24, 60), 6.5,
           lambda x, y, z, up: ("tent_cloth", tuple(c * (0.52 + 0.55 * up) for c in tint)), -2)
    for side in (-1, 1):
        boot(p, (-138, side * 9, 0), rng.uniform(-5, 5), rng)
    for x, y, k in ((40, 4, 62), (84, -6, 44), (16, -14, 36))[:2 + seed % 2]:
        forest.merge(p, moonbell(1 + (seed + k) % 3, k), (x, y, 24), rng.uniform(0, 360))
    return p


@functools.lru_cache(maxsize=None)
def empty_bed():
    """The same bed without anybody, its blanket turned back. There are no boots yet."""
    p, rng = Part("EmptyBed"), random.Random(6325)
    lumps = carve.noise(rng, 22)
    bed = ball(0, 0, -16, 122, 72, 30)
    relief(p, lambda x, y: bed(x, y) + 2.4 * lumps((x, y, 0)) - 4 * math.exp(-(x / 70) ** 2 - (y / 22) ** 2), (-130, -80, 130, 80), 10, lambda x, y, z, up: ("thatch", tuple(c * (0.66 + 0.44 * up) for c in (1.0, 0.84, 0.56))), -4)
    carve.solid(p, shapes.ball(17, 34, 9, 12, 7), "tent_cloth", (82, 0, 18), tint=(0.98, 0.95, 0.9), sharp=None, rng=rng)
    fold = lambda x, y: (x + 10 - 0.55 * y) / 20
    relief(p, lambda x, y: bed(x, y) + 3.5 + 1.6 * lumps((x * 2, y * 2, 4)) + 7 * math.exp(-fold(x, y) ** 2) if -112 < x < 4 + 0.55 * y and abs(y) < 58 else -99, (-116, -62, 44, 62), 6.5,
           lambda x, y, z, up: ("tent_cloth", tuple(c * (0.52 + 0.55 * up) for c in ((0.98, 0.94, 0.88) if fold(x, y) > -0.9 else (0.74, 0.34, 0.36)))), -3)
    forest.merge(p, moonbell(2, 44), (70, 52, 6), 40)
    return p


@functools.lru_cache(maxsize=None)
def haystack(seed, state="whole"):
    """A cock of hay around a pole. The drowned ones have sunk on one side, and somebody crept into them."""
    p, rng = Part(f"Haystack{seed}{state.title()}"), random.Random(seed + 6330)
    lumps, straw = carve.noise(rng, 46), (1.0, 0.82, 0.52)
    wet = state == "drowned"
    shape = shapes.lathe([(118, -12), (136, 24), (126, 78), (96, 138), (56, 186), (16, 214), (0, 218)], 26)
    squash = 0.72 if wet else 1.0
    verts = [(x * (1 + 0.1 * lumps((x, y, z))), y * (1 + 0.1 * lumps((y, x, z))), z * squash + (0.16 * y if wet else 0)) for x, y, z in shape[0]]
    carve.solid(p, (verts, shape[1]), "thatch", tint=straw, shade=lambda q: 0.42 + 0.58 * smooth(0, 150, q[2]), sharp=None, rng=rng)
    for i in range(54):
        a, t = rng.uniform(math.pi * 0.4, math.pi * 1.6), rng.random()
        r = carve.along([138, 128, 98, 58, 18], t)
        at = (math.cos(a) * r, math.sin(a) * r, 210 * t * squash + (0.16 * math.sin(a) * r if wet else 0))
        out = rng.uniform(12, 30)
        carve.solid(p, shapes.tube([at, (at[0] + math.cos(a) * out, at[1] + math.sin(a) * out, at[2] - rng.uniform(4, 22))], [2.4, 0.7], 4), "thatch", tint=straw, sharp=None, rng=rng)
    pole(p, (0, 0, 150 * squash), (4, 8, 262 * squash), 5, rng)
    if wet:
        # Only the soles look out
        for y in (-15, 12):
            boot(p, (-150, y, 30), 0, rng, (0, -84, 0))
    return p


@functools.lru_cache(maxsize=None)
def raft(seed):
    """Barn doors, boats and hay, tied together by those who wanted to get home with dry feet. 300 along X, 420 along Y, its top at Z = 0."""
    p, rng = Part(f"HayRaft{seed}"), random.Random(seed + 6340)
    y = -205.0
    while y < 200:
        wide = rng.uniform(24, 38)
        carve.plank(p, (rng.uniform(292, 316), wide - 2, 9), (rng.uniform(-6, 6), y + wide / 2, -6 + rng.uniform(-1.5, 1)), (rng.uniform(-1, 1), 0, rng.uniform(-1.4, 1.4)), rng, tuple(c * rng.uniform(0.75, 1.05) for c in (0.62, 0.55, 0.5)))
        y += wide
    for x in (-110, 0, 110):
        pole(p, (x, -212, -20), (x + 6, 212, -22), 10, rng, (0.5, 0.43, 0.4))
    for x, y in ((-118, -190), (112, 184), (-112, 176), (118, -186)):
        pole(p, (x, y, -210), (x, y, 16), 8, rng, (0.42, 0.36, 0.34))
    lumps = carve.noise(rng, 40)
    relief(p, lambda a, b: 2.2 + 1.4 * lumps((a, b, 0)) if lumps((a * 0.6, b * 0.6, 7)) > 0.02 else -99, (-150, -205, 150, 205), 15, lambda a, b, z, up: ("thatch", (0.72, 0.6, 0.4)), -1.5)
    return p


@functools.lru_cache(maxsize=None)
def shoe_row(seed, count=9):
    """Shoes of everyone who went on without them, in pairs, along Y. The last pair is a child's."""
    p, rng = Part(f"ShoeRow{seed}"), random.Random(seed + 6350)
    for i in range(count):
        y, size = (i - count / 2 + 0.5) * 44 + rng.uniform(-3, 3), 0.56 if i == count - 1 else rng.uniform(0.85, 1.1)
        tint = rng.choice(((0.5, 0.33, 0.25), (0.34, 0.28, 0.28), (0.62, 0.44, 0.3), (0.72, 0.24, 0.22)))
        for side in (-1, 1):
            boot(p, (rng.uniform(-3, 3), y + side * 8 * size, 0), rng.uniform(-6, 6), rng, tint=tint, size=size)
        if i % 3 == 1:
            forest.merge(p, moonbell(1 + i % 3, 36), (4, y - 8, 22))
    return p


@functools.lru_cache(maxsize=None)
def scythes(seed):
    """Stuck into the ground in the middle of their work, in the row in which the mowers went. Along Y."""
    p, rng = Part(f"Scythes{seed}"), random.Random(seed + 6360)
    for i in range(4):
        y, lean = (i - 1.5) * 96, rng.uniform(-12, 12)
        foot, top = (0, y, -6), (rng.uniform(-16, 16), y + lean, 168)
        pole(p, foot, top, 3.4, rng, (0.66, 0.55, 0.48))
        pole(p, (2, y + lean * 0.5, 92), (-22, y + lean * 0.5, 96), 2.4, rng, (0.66, 0.55, 0.48))
        line = carve.path([(top[0], top[1], 165), (top[0] - 6, top[1] + 34, 172), (top[0] - 14, top[1] + 66, 158), (top[0] - 20, top[1] + 86, 138)], 3)
        for a, b, u, w in zip(line, line[1:], [9, 9, 9, 8, 8, 7, 6, 4, 2], [9, 9, 8, 8, 7, 6, 4, 2, 0.4]):
            quad = [a, b, (b[0], b[1], b[2] - w), (a[0], a[1], a[2] - u)]
            for way in (-1, 1):
                holy.facing(p, quad, [(q[1] / 100, q[2] / 100) for q in quad], "iron", (way, 0, 0), [(0.72, 0.72, 0.82)] * 2 + [(1.0, 1.0, 1.1)] * 2)
    return p
