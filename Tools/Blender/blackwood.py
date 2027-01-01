"""The Blackwood, the first area of the game, composed by hand for the game camera. Plain Python, no bpy.

One walk up and to the right: the arrival on the forest road, the burnt camp, the old road, the red thicket, a narrow
passage, the grove of thorns with its oak, and the ledge over the blood river. The walkable ground is a union of simple
shapes (ROOMS) at Z = 0. Everything else follows from the distance to it: the hill rises up the screen and falls away
down the screen, and blockers, hedges and trees stand along its edge. Nothing that would hide walkable ground is placed.
"""

import functools
import math
import random

import kit
import kit_forest as forest
import kit_ground
import openwood
import rpg_mesh as shapes
import sleepers
from courtyard import Stage

# Surfaces that the courtyard does not have. The other forest areas use them as well.
MATERIALS = {
    "painted": {"bark_dead": (1.0, 1.3, 0.0), "leaves_red": (1.0, 1.0, 0.0), "forest_floor": (1.0, 1.0, 0.0), "forest_road": (0.9, 1.2, 0.0), "tent_cloth": (1.0, 1.0, 0.0)},
    "cutout": {"leaf_spray": 0.0, "decal_blood": 0.0},
    "plain": {"fungus": ((0.06, 0.42, 0.34), 0.35, 0.0, (0.06, 1.0, 0.68), 1.1), "glow_cap": ((1.0, 1.0, 1.0), 0.42, 0.0, (1.0, 1.0, 1.0), 0.85)},
}

CAMERA = {"pitch": 33, "fov": 48, "arm": 2050, "ahead": 110}
VIEW_SLOPE = 1.4  # How far up the screen something hides the ground, per centimetre of height

FIRE, LAMP, MOON, SPORE, CRIMSON = (1.0, 0.42, 0.1), (1.0, 0.6, 0.26), (0.4, 0.56, 1.0), (0.1, 1.0, 0.6), (1.0, 0.05, 0.07)
FLAME = (1.0, 0.5, 0.12)

# Walkable ground: ("path", half width, points) or ("room", x0, y0, x1, y1, corner radius) or ("round", x, y, radius)
ROOMS = {
    "arrival": ("path", 255, [(0, -420), (40, 250), (170, 950)]),
    "camp": ("room", -450, 850, 850, 2750, 330),
    "gallows_lane": ("path", 225, [(560, 2560), (960, 3080), (1420, 3560)]),
    "old_road": ("room", 960, 3480, 2140, 5220, 360),
    "red_lane": ("path", 215, [(1720, 5050), (2160, 5560), (2600, 6120)]),
    "thicket": ("room", 2080, 5980, 3400, 7880, 420),
    "passage": ("path", 195, [(2950, 7700), (3330, 8130), (3830, 8330), (4240, 8760), (4560, 9010)]),
    "grove": ("round", 5250, 9250, 900),
    "ledge": ("path", 250, [(5330, 9950), (5560, 10600), (5480, 11330)]),
}
ROAD = [(-40, -900), (30, 250), (150, 1000), (170, 1750), (420, 2350), (900, 3060), (1400, 3650), (1560, 4400), (1700, 5050), (2160, 5560), (2560, 6150), (2720, 6900), (2900, 7600),
        (3330, 8130), (3830, 8330), (4240, 8760), (4700, 9080)]
RIVER, RIVER_HALF, RIVER_Z = [(9300, 9300), (7650, 10500), (7050, 11700), (6900, 14500)], 470, -430
OAK, BOSS_AT = (6130, 9250), (5560, 9250)


def _segment(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def _line(x, y, points):
    return min(_segment(x, y, a, b) for a, b in zip(points, points[1:]))


def _room(x, y, room):
    kind = room[0]
    if kind == "path":
        return _line(x, y, room[2]) - room[1]
    if kind == "round":
        return math.hypot(x - room[1], y - room[2]) - room[3]
    _, x0, y0, x1, y1, r = room
    dx, dy = abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r


def wobble(x, y):
    return math.sin(x * 0.011 + 1.7) * math.sin(y * 0.0093 + 0.6) + 0.55 * math.sin(x * 0.023 - y * 0.017 + 2.1)


@functools.lru_cache(maxsize=None)
def edge(x, y):
    """Distance to the walkable ground, negative on it."""
    return min(_room(x, y, r) for r in ROOMS.values()) + 26 * wobble(x, y)


def outward(x, y):
    """The direction that leads away from the walkable ground."""
    dx, dy = openwood.walk(x + 20, y) - openwood.walk(x - 20, y), openwood.walk(x, y + 20) - openwood.walk(x, y - 20)
    size = math.hypot(dx, dy) or 1.0
    return dx / size, dy / size


def river_side(x, y):
    """Distance to the middle of the river, negative on this bank."""
    best = min(zip(RIVER, RIVER[1:]), key=lambda s: _segment(x, y, *s))
    (ax, ay), (bx, by) = best
    return math.copysign(_segment(x, y, *best), (bx - ax) * (y - ay) - (by - ay) * (x - ax)) * (1 if (bx - ax) * (0 - ay) - (by - ay) * (0 - ax) < 0 else -1)


def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


@functools.lru_cache(maxsize=None)
def ground(x, y):
    d = openwood.walk(x, y)
    if edge(x, y) <= 0 or d <= 0:
        return openwood.under("blackwood", x, y)
    gx, gy = outward(x, y)
    hill = 0.88 * gx - 0.47 * gy
    h = d * (0.5 if hill > 0 else 0.8) * hill
    h = 950 * math.tanh(h / 950) + min(1, d / 260) * 26 * wobble(x * 1.7 + 90, y * 1.7)
    valley = smooth(9500, 10700, y) * smooth(5000, 5900, x) if x > 4000 else 0.0
    if valley:
        r = river_side(x, y)
        bed = -600 + max(0.0, abs(r) - RIVER_HALF) * (0.62 if r > 0 else 0.5)
        bank = min(0.0, max(-0.95 * d, bed)) if r < 0 else min(900.0, bed)
        h += (bank + 14 * wobble(x * 2, y * 2) * min(1, d / 200) - h) * valley
    return h


def hides(x, y, top, half=30, low=0.0):
    """Whether something from low to top (above Z = 0) at this place would stand between the camera and walkable ground."""
    if top <= 25:
        return False
    a, b = max(0.0, low) * VIEW_SLOPE * 0.8, top * VIEW_SLOPE
    steps = max(2, int((b - a) / 45))
    return any(edge(x + a + (b - a) * i / steps, y + side) < -55 for i in range(steps + 1) for side in (-half, 0, half))


def across(x, y, along, depth=70):
    """A rectangle that closes the way at this place: over all walkable ground beside it, along "x" or "y"."""
    ends = []
    for sign in (-1, 1):
        r = 0
        while (edge(x + sign * r, y) if along == "x" else edge(x, y + sign * r)) < 30:
            r += 10
        ends.append((x if along == "x" else y) + sign * r)
    half = depth / 2
    return [ends[0], y - half, ends[1], y + half] if along == "x" else [x - half, ends[0], x + half, ends[1]]


def _wave(text, at_once, **groups):
    """at_once is how many may be alive together. The rest waits behind the trees."""
    return {"text": text, "atOnce": at_once, "groups": [{"enemy": name, "count": count} for name, count in groups.items()]}


def _fight(room, way_in, way_out, gates, waves):
    _, x0, y0, x1, y1, _ = ROOMS[room]
    return {"trigger": [x0, y0 + 330, x1, y1 - 200], "court": [x0, y0, x1, y1], "barriers": [across(*way_in), across(*way_out)], "gates": [c for g in gates for c in g], "waves": waves}


# FRPGStageLook in Source/RPG/World/RPGStage.h explains the values.
LOOK = {"Exposure": 0.72, "Fill": 1.55, "Moon": 5.2, "MoonPitch": -52, "MoonYaw": 128, "Sky": 5.5,
        "Haze": 0.009, "HazeColor": [0.012, 0.026, 0.05], "MoonShafts": 3.0, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.5, "Vignette": 0.55, "Halos": 1.5, "Motes": 1.6, "MoteColor": [0.75, 1.0, 0.45],
        # Ash over the burnt camp, red leaves and fireflies in the thicket, blood from the branches of the grove
        "Life": [{"Kind": "Mist", "Count": 20}, {"Kind": "Ash", "Count": 46, "Area": [-1500, 300, 1700, 3300]},
                 {"Kind": "Leaves", "Count": 12, "Color": [0.95, 0.62, 0.42], "Area": [-1500, -1500, 9000, 4300]}, {"Kind": "Leaves", "Count": 34, "Area": [0, 4300, 9000, 8300]}, {"Kind": "Leaves", "Count": 16, "Area": [2500, 8300, 9000, 12500]},
                 {"Kind": "Fireflies", "Count": 60, "Color": [0.55, 1.0, 0.8], "Area": [-4000, 3000, 6000, 13000]}, {"Kind": "Fireflies", "Count": 26, "Area": [-4000, -4000, 9000, 4000]},
                 {"Kind": "Drips", "Count": 4, "Area": [-1500, -1500, 9000, 8300]}, {"Kind": "Drips", "Count": 4, "Blood": True, "Area": [3800, 8300, 7000, 10200]}],
        **openwood.CALM}

ENCOUNTER = {
    "start": [0, -120],
    "fights": [
        # The camp: 15, level 1. Nothing shoots, and little is fast.
        _fight("camp", (160, 815, "x"), (640, 2790, "x"), [(700, 1330), (640, 2120), (-330, 2480), (-300, 1130), (330, 2560)], [
            _wave("Something is eating what is left of the camp.", 5, Slime=8),
            _wave("The bodies are moving. They are not alive.", 6, Slime=8, ThornWolf=2),
            _wave("The pack comes back to feed.", 6, ThornWolf=3, Slime=3),
        ]),
        # The old road: 18, level 1 to 2. Wolves charge, the first shrooms shoot.
        _fight("old_road", (1290, 3430, "x"), (1860, 5250, "x"), [(2030, 4195), (1840, 4640), (1080, 4900), (1090, 3850), (1500, 5080)], [
            _wave("Eyes between the trees.", 5, ThornWolf=6),
            _wave("The leaves turn red here. Something breathes in them.", 6, Slime=6, SporeShroom=3, ThornWolf=2),
            _wave("They have followed the blood.", 7, ThornWolf=5, SporeShroom=3, Slime=3),
        ]),
        # The red thicket: 22, level 2 to 3. Two knights who lost their way out of the castle end it.
        _fight("thicket", (2480, 5960, "x"), (3090, 7900, "x"), [(3250, 6560), (3280, 7300), (2210, 7500), (2200, 6500), (2700, 7740), (3000, 6130)], [
            _wave("The thicket has fed well.", 6, SporeShroom=6, Slime=5),
            _wave("Red leaves, red teeth.", 7, ThornWolf=8, SporeShroom=3),
            _wave("Stragglers of the Oathbroken, sent to fetch more bodies.", 7, Straggler=3, SporeShroom=5, ThornWolf=2, Slime=3),
        ]),
    ],
    "boss": {"enemy": "HollowGrandfather", "at": list(BOSS_AT), "trigger": [4750, 8650, 5900, 9850], "court": [4350, 8350, 6000, 10150], "hides": "Oak"},
    "exit": [5200, 11150, 5800, 11560],
}


def _floors():
    """Rectangles that together lie under all walkable ground, as groups of four."""
    result = []
    for room in ROOMS.values():
        if room[0] == "room":
            result += [room[1] - 40, room[2] - 40, room[3] + 40, room[4] + 40]
        elif room[0] == "round":
            result += [room[1] - room[3] - 40, room[2] - room[3] - 40, room[1] + room[3] + 40, room[2] + room[3] + 40]
        else:
            r = room[1] + 40
            for a, b in zip(room[2], room[2][1:]):
                result += [min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r]
    return result


# The composed clearings. Around them lies the open forest of openwood.py.
CLEARINGS = [_floors()[i:i + 4] for i in range(0, len(_floors()), 4)]


def __getattr__(name):
    """FLOORS are the clearings and the forest. Made when asked for, because the forest has to know its neighbours."""
    if name == "FLOORS":
        return [c for f in CLEARINGS + openwood.floors("blackwood") for c in f]
    raise AttributeError(name)


# The ground

def _clip(points, values):
    """The part of a polygon where the value is below zero."""
    result = []
    for i, p in enumerate(points):
        q, a, b = points[i - 1], values[i], values[i - 1]
        if (a < 0) != (b < 0):
            t = b / (b - a)
            result.append(tuple(m + (n - m) * t for m, n in zip(q, p)))
        if a < 0:
            result.append(p)
    return result


def land(s):
    parts, step = {}, 115

    def part(x, y, name):
        key = f"{name}{int((x + 6400) // 3200)}{int((y + 6400) // 3200)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    def tone(x, y):
        d = edge(x, y)
        inside = 0.74 + 0.26 * min(1.0, max(0.0, -d) / 220)
        v = inside if d < 0 else 0.74 - 0.3 * min(1.0, d / 420)
        w = wobble(x * 0.6, y * 0.6)
        v = openwood.shade("blackwood", x, y, v) * (0.92 + 0.08 * w)
        return (v, v * (0.95 + 0.03 * w), v)

    uv = lambda p, size: (p[1] / size, -p[0] / size)
    for i in range(-40, 90):
        for j in range(-40, 128):
            x, y = i * step, j * step
            middle = edge(x + step / 2, y + step / 2)
            wild = openwood.walk(x + step / 2, y + step / 2)
            if min(middle, wild + 1000) > 2700 or (wild > 1000 and ground(x, y) < -500 and y < 9000):
                continue
            if middle > 0 and not openwood.mine("blackwood", x, y, 260):
                continue
            quad = [(q, w, ground(q, w)) for q, w in ((x, y), (x + step, y), (x + step, y + step), (x, y + step))]
            steep = max(q[2] for q in quad) - min(q[2] for q in quad) > step * 0.85
            if steep:
                openwood.crag(part(x, y, "Ground"), quad, lambda q: ((q[0] + q[1]) / kit.TILE["cliff_rock"], q[2] / kit.TILE["cliff_rock"]), tone)
                continue
            material = "forest_floor"
            part(x, y, "Ground").face(quad, [uv(q, kit.TILE[material]) for q in quad], material, [tone(q[0], q[1]) for q in quad], True)

    # Old paving, laid over the earth with a ragged edge
    step = 58
    paving = lambda x, y: max(min(_line(x, y, ROAD) - 118 - 46 * wobble(x * 2.3, y * 2.3), math.hypot(x - 5290, y - 9250) - 560 - 60 * wobble(x * 1.9, y * 1.9)), edge(x, y) + 45)
    for i in range(-16, 104):
        for j in range(-16, 172):
            x, y = i * step, j * step
            if edge(x, y) > 30:
                continue
            corners = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]
            values = [paving(*c) for c in corners]
            if min(values) < 0:
                shape = [(q[0], q[1], 1.3) for q in _clip(corners, values)]
                if len(shape) > 2:
                    part(x, y, "Road").face(shape, [uv(q, kit.TILE["forest_road"]) for q in shape], "forest_road", [tone(q[0], q[1]) for q in shape])

    river = s.part("River")
    verts, faces = kit.grid(5600, 7200, 300)
    for f in faces:
        points = [(verts[i][0] + 7500, verts[i][1] + 12000, RIVER_Z) for i in f]
        if any(abs(river_side(q[0], q[1])) < RIVER_HALF + 700 for q in points):
            river.face(points, [(q[1] / 560, -q[0] / 560) for q in points], "blood_water")


# Filling in. Every place is tried and kept only if it stands free and hides nothing.

class Planter(openwood.Room):
    def __init__(self, s, seed):
        self.s, self.rng, self.taken = s, random.Random(seed), []

    def put(self, prop, x, y, radius, yaw=0.0, scale=1.0, sink=0.0, tall=None, half=30, low=0.0):
        """tall is the height that must not hide the way. Returns whether the prop was placed."""
        z = ground(x, y) - sink
        if not self.free(x, y, radius) or (tall and hides(x, y, z + tall * scale, half * scale, z + low * scale)):
            return False
        if tall and tall >= 450 and self.crowded(x, y):
            return False
        self.taken.append((x, y, radius))
        self.s.put(prop, (x, y, z), yaw, scale)
        return True


def region(x, y):
    """How far the forest has turned, from 0 at the camp to 1 in the thicket."""
    return smooth(2600, 6200, y + (x - 1500) * 0.3)


def thicket_land(x, y):
    """The one piece of the Blackwood where everything is red."""
    return math.hypot(x - 2700, y - 6930) < 1750 + 120 * wobble(x * 0.7, y * 0.7)


def woods(s, planter):
    rng = planter.rng
    pines = [kit.pine(11, 640), kit.pine(12, 780)]
    burnt = [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)]
    bare = [forest.bare_tree(3, 560), forest.bare_tree(4, 660)]
    red = [forest.red_tree(1, 560), forest.red_tree(2, 680), forest.red_tree(3, 480)]
    thorn = [forest.giant_thorn(4, 520), forest.giant_thorn(5, 400)]
    def kinds(x, y, dice):
        turned = region(x, y)
        if dice < 0.14 + 0.1 * (1 - turned):
            return rng.choice(burnt if turned < 0.25 else bare), 110, 520, 120, 200
        if rng.random() < 0.12 + turned * 0.74:
            return rng.choice(red), 150, 680, 230, 180
        return rng.choice(pines), 130, 780, 130, 0

    import kit_wonders as wonders  # here, because it reads this file too
    openwood.plant(s, "blackwood", planter, 71, kinds, landmarks=[(wonders.great_mother, 2700, 10300, 620), (wonders.burning_beacon, 5060, 7000, 420)], red=thicket_land)

    for _ in range(16000):
        x, y = rng.uniform(-4200, 9600), rng.uniform(-4200, 13400)
        d = openwood.walk(x, y)
        if not 105 < d < 1700 or edge(x, y) < 105 or not openwood.mine("blackwood", x, y) or rng.random() < d / 2400 or (d > 520 and ground(x, y) < -260 and y < 9400):
            continue
        z = ground(x, y)
        if y > 9500 and abs(river_side(x, y)) < RIVER_HALF + 90 and z < RIVER_Z + 60:
            continue
        # Nothing tall between the ledge and the river
        if 5900 < x < 7900 and 10350 < y < 12900 and river_side(x, y) < 0:
            continue
        turned, scale = region(x, y), rng.uniform(0.82, 1.18)
        near_grove = math.hypot(x - 5250, y - 9250) < 1500
        dice = rng.random()
        if near_grove and dice < 0.3:
            out = math.degrees(math.atan2(y - 9250, x - 5250))
            planter.put(rng.choice(thorn), x, y, 105, out, scale, tall=470, half=150)
        elif dice < 0.12 + 0.12 * (1 - turned):
            planter.put(rng.choice(burnt if turned < 0.25 else bare), x, y, 105, rng.uniform(0, 360), scale, tall=520, half=120, low=200)
        elif rng.random() < turned * 0.86:
            planter.put(rng.choice(red), x, y, 135, rng.uniform(-22, 22), scale, tall=680, half=230, low=180)
        else:
            planter.put(rng.choice(pines), x, y, 115, rng.uniform(0, 360), scale, tall=780, half=130)


def hedges(s, planter):
    """What grows along the edge of the walkable ground: high up the screen, low down the screen."""
    rng = planter.rng
    greens, reds = openwood.soft(), openwood.soft(True)
    rocks, briar = [forest.boulder(1, 78), forest.boulder(2, 55)], [forest.brambles(1), forest.brambles(2, 260, 135)]
    fungus, wood = [forest.mushrooms(1), forest.mushrooms(2, 30)], [forest.stump(1), forest.fallen_log(1)]
    for _ in range(30000):
        x, y = rng.uniform(-3600, 8600), rng.uniform(-3600, 12900)
        # Dense where the forest ends, and in loose drifts along the clearings, with wide gaps to walk out through
        d, clearing = openwood.walk(x, y), edge(x, y)
        at_end = 8 < d < 330 and clearing > 8
        if not openwood.mine("blackwood", x, y) or not (at_end or (8 < clearing < 300 and wobble(x * 0.45 + 40, y * 0.45) > 0.25)):
            continue
        gx, gy = outward(x, y)
        turned, dice = region(x, y), rng.random()
        yaw = math.degrees(math.atan2(gy, gx))
        if dice < (0.3 if at_end else 0.14):
            size = rng.uniform(0.7, 1.3)
            if planter.put(rng.choice(rocks), x, y, 62, rng.uniform(0, 360), size, 6, 80, 60) and d < 0:
                s.block(x - 36 * size, x + 36 * size, y - 36 * size, y + 36 * size)
        elif dice < 0.36 and d > 40:
            planter.put(rng.choice(wood), x, y, 95, rng.uniform(-40, 40), rng.uniform(0.8, 1.1), 2, 70, 90)
        elif dice < 0.36 + 0.3 * (0.35 + 0.65 * turned):
            planter.put(rng.choice((reds if thicket_land(x, y) else greens)[:2]), x, y, 78, rng.uniform(-22, 22), rng.uniform(0.75, 1.35), 6, 95, 80)
        elif dice < 0.74 and at_end and (turned > 0.45 or rng.random() < 0.3):
            planter.put(rng.choice(briar), x, y, 92, yaw + rng.uniform(-14, 14), rng.uniform(0.8, 1.25), 0, 110, 60)
        elif dice < 0.9:
            planter.put(rng.choice((reds if thicket_land(x, y) else greens)[2:]), x, y, 40, rng.uniform(-22, 22), rng.uniform(0.7, 1.25), 0, 45, 30)
        elif 0.35 < turned and y < 8200 and d < 90:
            if planter.put(rng.choice(fungus), x, y, 48, rng.uniform(0, 360), rng.uniform(0.7, 1.3), 0, 60, 20) and rng.random() < 0.4:
                s.light((x - 40, y, ground(x, y) + 75), SPORE, 3.2, 380)


# The places, one after another. Each has one colour of light, and the moon.

def fire(s, x, y, prop, size=150, candelas=17, z=0.0):
    s.put(prop, (x, y, z), 0)
    s.effect("flame", (x - 4, y, z + 16), size, FLAME)
    s.light((x - 25, y, z + 120), FIRE, candelas, 1000, 0.25, True)
    s.block(x - 48, x + 48, y - 48, y + 48)


def moon(s, x, y, candelas=22, radius=1050, z=430):
    """A gap in the crowns."""
    s.light((x, y, z), MOON, candelas * 2.2, radius * 1.15)


def lamp_post(s, planter, x, y, yaw=0.0, kind=1, shadows=True):
    s.put(forest.lantern_post(kind), (x, y, ground(x, y)), yaw)
    a, z = math.radians(yaw), ground(x, y)
    s.light((x - 58 * math.cos(a) - 14, y - 58 * math.sin(a), z + 160), LAMP, 11, 700, 0.12, shadows)
    planter.taken.append((x, y, 40))
    if edge(x, y) < 0:
        s.block(x - 18, x + 18, y - 18, y + 18)


def stand(s, planter, prop, x, y, yaw=0.0, scale=1.0, radius=60, block=0, z=None):
    """A prop with its place reserved. block is half the side of the wall around it."""
    s.put(prop, (x, y, ground(x, y) if z is None else z), yaw, scale)
    planter.taken.append((x, y, radius))
    if block:
        s.block(x - block, x + block, y - block, y + block)


def blood(s, spots):
    p = next((q for q in s.parts if q.name == "Blood"), None) or s.part("Blood")
    for i, (x, y, size) in enumerate(spots):
        p.decal("decal_blood", (x, y, 2.4 + (len(p.faces) % 7) * 0.12), size, i * 77 % 360)


def arrival(s, planter):
    put = functools.partial(stand, s, planter)
    # The way back is shut
    put(forest.fallen_log(7, 420), 40, -560, 78, radius=150)
    put(forest.barricade(2), -40, -470, 84, radius=90)
    put(forest.hanging_tree(1, 640, 3), 430, 330, radius=150)
    put(forest.signpost(), 275, -60, radius=40, block=16)
    put(forest.corpse(1), 60, 480, 70)
    put(forest.corpse(2), -170, 760, 200)
    put(kit.crate(), 250, 640, 25, radius=60, block=42)
    put(forest.barricade(1), 395, 760, 60, radius=90)
    put(forest.impaled(1), 330, -300, 10, radius=50)
    lamp_post(s, planter, 262, 130, 0)
    openwood.evening_gate(openwood.Scene(s, planter, 560, -420, planter.rng))
    moon(s, 200, 420, 26)
    moon(s, -60, -250, 14, 800)
    blood(s, [(60, 490, 210), (95, 610, 130), (150, 720, 170), (-165, 770, 190), (180, 850, 130), (330, 350, 260)])


def camp(s, planter):
    put = functools.partial(stand, s, planter)
    fire(s, 230, 1760, forest.campfire(), 165, 46)
    fire(s, -270, 2230, forest.campfire(False), 130, 34)
    planter.taken += [(230, 1760, 80), (-270, 2230, 80)]
    # Tents along the upper side. One still burns.
    put(forest.tent(1, "torn"), 700, 1130, -24, radius=210)
    put(forest.tent(2, "burnt"), 745, 1560, 14, radius=200)
    put(forest.tent(3, "torn"), 720, 2010, 38, 1.08, radius=210)
    put(forest.tent(4, "fallen"), 640, 2480, -30, radius=200)
    for x0, x1, y0, y1 in ((660, 900, 1010, 1250), (720, 960, 1430, 1690), (690, 940, 1880, 2140), (630, 860, 2360, 2600)):
        s.block(x0, x1, y0, y1)
    s.effect("flame", (850, 1520, 60), 230, FLAME)
    s.effect("flame", (890, 1610, 30), 170, FLAME)
    s.effect("smoke", (900, 1560, 230), 260, (0.4, 0.36, 0.42))
    s.light((720, 1560, 210), FIRE, 48, 1100, 0.3, True)
    for x, y in ((760, 1110), (775, 2050)):
        # Somebody left a lamp burning inside
        s.light((x, y, 75), LAMP, 9, 420, 0.2)
    put(forest.well(), 410, 2130, 0, radius=110, block=84)
    put(forest.cart(), 330, 1080, -12, radius=170)
    s.block(255, 405, 950, 1200)
    put(forest.body_heap(1), 520, 1790, 12, radius=120, block=70)
    put(forest.flayed_rack(), 610, 1340, -12, radius=90)
    put(forest.hanging_tree(2, 700, 3), 1060, 1800, radius=160)
    put(forest.hanging_tree(3, 620, 2), 1010, 1240, radius=150)
    put(forest.palisade(1), 985, 1420, 4, radius=100)
    put(forest.palisade(2), 1000, 2240, -8, radius=100)
    put(forest.palisade(1), 930, 2560, -24, radius=100)
    put(forest.palisade(2), 905, 900, 30, radius=100)
    for x, y, yaw, kind in ((-120, 1500, 30, 3), (60, 2300, 140, 1), (-330, 1700, 290, 2), (420, 1500, 100, 0)):
        put(forest.corpse(kind), x, y, yaw)
    for x, y, yaw in ((180, 2660, 10), (270, 2690, 50), (-380, 1380, 12), (830, 1330, 30)):
        put(kit.crate(), x, y, yaw, radius=55, block=42)
    for x, y in ((560, 1130), (520, 2330), (-395, 1470), (100, 2700)):
        put(kit.barrel(), x, y, (x + y) % 90, radius=45, block=36)
    for i, (x, y) in enumerate(((790, 2720), (690, 2690), (610, 930), (-60, 960))):
        put(forest.impaled(i + 1), x, y, i * 13 - 20, radius=45, block=14)
    # The lower side: low, broken, and with a view of the dark
    for x, y, yaw, kind in ((-520, 1250, 80, 1), (-540, 1950, 100, 2), (-500, 2560, 70, 1)):
        put(forest.barricade(kind), x, y, yaw, 0.8, radius=95)
    lamp_post(s, planter, 600, 1880, 0, 2)
    lamp_post(s, planter, -60, 2690, -60, 1)
    moon(s, -150, 1250, 20)
    moon(s, 250, 2450, 20)
    blood(s, [(480, 1780, 330), (230, 1600, 200), (-120, 1510, 230), (60, 2310, 220), (-330, 1710, 210), (420, 1500, 200), (330, 2010, 260), (590, 1330, 220), (-40, 2020, 150), (120, 1250, 170), (640, 2700, 240), (-160, 1880, 120)])


def gallows_lane(s, planter):
    put = functools.partial(stand, s, planter)
    for i, (x, y) in enumerate(((1010, 2830), (1120, 2960), (1230, 3090), (1340, 3215))):
        put(forest.impaled(i + 2), x, y, -20 + i * 11, 1.0 + 0.05 * (i % 2), radius=45)
    put(forest.hanging_tree(4, 660, 3), 1560, 3010, radius=150)
    put(forest.roots(1), 960, 3060, 45)
    put(forest.corpse(3), 1150, 3300, 130)
    lamp_post(s, planter, 1300, 3150, 20)
    lamp_post(s, planter, 1480, 3330, 0, 2)
    moon(s, 1150, 3150, 24, 950)
    blood(s, [(1000, 2900, 230), (1140, 3310, 220), (1240, 3180, 210), (840, 2990, 160)])


def old_road(s, planter):
    put = functools.partial(stand, s, planter)
    put(forest.cart(), 1960, 3830, 38, radius=170)
    s.block(1890, 2040, 3710, 3960)
    put(forest.milestone(), 1985, 4330, 8, 1.35, radius=70, block=42)
    s.light((1920, 4325, 60), LAMP, 5, 420, 0.25)
    for x, y, yaw in ((1990, 4500, 80), (2010, 4660, 96), (1960, 4830, 74)):
        put(forest.cairn(1 + int(yaw) % 2), x, y, yaw, radius=80, block=40)
    put(forest.hanging_tree(5, 720, 3), 2330, 4180, radius=160)
    put(forest.hanging_tree(1, 640, 3), 2280, 4980, radius=150)
    put(forest.barricade(3), 1250, 3720, 65, radius=90, block=50)
    put(forest.barricade(4), 1180, 4950, 115, radius=90, block=50)
    for x, y, yaw, kind in ((1420, 4180, 60, 0), (1760, 4060, 200, 3), (1240, 4560, 320, 1), (1800, 4880, 100, 2)):
        put(forest.corpse(kind), x, y, yaw)
    for i, (x, y, yaw) in enumerate(((1520, 3900, 5), (1600, 4620, 170), (1420, 5000, 20), (1850, 5200, 40))):
        put(forest.roots(1 + i % 2, 320 if i % 2 == 0 else 380), x, y, yaw, radius=20)
    for x, y, yaw in ((1230, 4080, 6), (1235, 4330, -8), (1890, 4180, 3), (1860, 4560, -6)):
        put(forest.kerb(1 + int(yaw) % 2), x, y, yaw, radius=20)
    put(forest.stump(3), 1130, 4260, 0, radius=60, block=34)
    put(kit.wheel(), 2130, 4560, -10, 0.95, radius=90)
    put(kit.gibbet(), 2110, 3560, 160, radius=70)
    lamp_post(s, planter, 2010, 4060, 0)
    lamp_post(s, planter, 2000, 5000, -10, 2)
    lamp_post(s, planter, 1100, 3640, 40, 1)
    lamp_post(s, planter, 1050, 4680, 25, 2)
    moon(s, 1500, 4000, 30, 1150)
    moon(s, 1500, 4800, 30, 1150)
    blood(s, [(1420, 4190, 260), (1760, 4070, 220), (1240, 4570, 230), (1800, 4890, 240), (1620, 4400, 150), (1930, 3950, 260), (1330, 3800, 170), (1560, 5030, 170)])


def red_lane(s, planter):
    put = functools.partial(stand, s, planter)
    put(forest.roots(2, 380), 2080, 5480, 40, radius=20)
    put(forest.roots(1), 2420, 5890, 60, radius=20)
    put(forest.great_mushroom(1), 2390, 5480, 0, 0.8, radius=90)
    s.light((2300, 5480, 110), SPORE, 11, 760, 0.0, True)
    put(forest.mushrooms(2, 30), 2110, 5790, 0, radius=50)
    s.light((2100, 5780, 85), SPORE, 5, 520)
    put(forest.corpse(1), 2250, 5700, 250)
    moon(s, 2150, 5600, 20, 900)
    blood(s, [(2250, 5700, 220), (2050, 5420, 150)])


def thicket(s, planter):
    put = functools.partial(stand, s, planter)
    for i, (x, y, scale) in enumerate(((3330, 6420, 1.15), (3400, 7180, 1.35), (3210, 7690, 0.9), (2190, 6240, 0.62), (2130, 7330, 0.6), (3110, 6070, 0.8))):
        put(forest.great_mushroom(1 + i % 2), x, y, i * 40, scale, radius=95 * scale, block=int(44 * scale) if edge(x, y) < 40 else 0)
        s.light((x - 95 * scale, y, 120 * scale), SPORE, 30 * scale, 1000, 0.0, i < 3)
    for i, (x, y) in enumerate(((3260, 6750), (2960, 7810), (2150, 6900), (2380, 7820), (2700, 6060))):
        put(forest.mushrooms(1 + i % 2, 22 if i % 2 == 0 else 30), x, y, i * 60, 1.2, radius=50)
        s.light((x - 30, y, 85), SPORE, 15, 620)
    put(forest.fallen_log(1), 3190, 6960, 12, radius=130, block=40)
    put(forest.flayed_rack(), 3190, 6240, 20, radius=80, block=30)
    put(forest.body_heap(2), 3180, 7420, 200, radius=120, block=70)
    for x, y, yaw, kind in ((2620, 6500, 10, 2), (2420, 7150, 80, 0), (2960, 6750, 215, 3), (2830, 7500, 320, 1)):
        put(forest.corpse(kind), x, y, yaw)
    for i, (x, y, yaw) in enumerate(((2560, 6350, 30), (2800, 7050, 160), (2350, 6750, 100), (3050, 7250, 10), (2600, 7600, 60))):
        put(forest.roots(1 + i % 2, 320 if i % 2 == 0 else 380), x, y, yaw, 1.1, radius=20)
    for x, y in ((3380, 6830), (3340, 7520), (3390, 6180)):
        put(forest.impaled(3), x, y, (x + y) % 40 - 20, radius=45)
    put(forest.stump(3), 2250, 7060, 0, radius=60)
    # The picture that the whole land is measured by: docs/art/target.jpg
    openwood.evening_gate(openwood.Scene(s, planter, 3430, 6400, planter.rng))
    moon(s, 2700, 6500, 26, 1150)
    moon(s, 2700, 7350, 26, 1150)
    blood(s, [(2620, 6510, 250), (2420, 7160, 220), (2950, 6760, 230), (2830, 7510, 250), (3090, 7400, 340), (2700, 7000, 170), (2540, 6800, 130), (3110, 6250, 220)])


def passage(s, planter):
    put = functools.partial(stand, s, planter)
    claws = [forest.giant_thorn(6, 430), forest.giant_thorn(7, 340)]
    for i, (x, y) in enumerate(((3420, 7820), (3640, 8010), (3950, 8080), (4170, 8330))):
        out = math.degrees(math.atan2(outward(x, y)[1], outward(x, y)[0]))
        put(claws[i % 2], x, y, out, 1.0 + 0.1 * (i % 3), radius=80)
    for x, y, yaw in ((3150, 7930, 45), (3560, 8230, 15), (4030, 8540, 50), (4300, 8830, 45)):
        put(forest.roots(1 + int(x) % 2, 320), x, y, yaw, 0.85, radius=20)
    skulls = [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i, (x, y) in enumerate(((3480, 7980), (3880, 8150), (4320, 8590), (4480, 8800))):
        put(skulls[i % 3], x, y, i * 31 - 30, 1.0, radius=30)
    put(forest.corpse(2), 3560, 8250, 40)
    put(forest.corpse(0), 4130, 8640, 220)
    lamp_post(s, planter, 3660, 8120, 0, 1)
    s.light((4080, 8480, 130), CRIMSON, 9, 700, 0.0)
    s.light((4400, 8930, 190), CRIMSON, 13, 850, 0.0, True)
    moon(s, 3300, 8030, 16, 750)
    blood(s, [(3560, 8260, 220), (4130, 8650, 240), (3820, 8330, 160), (4330, 8840, 200)])


def grove(s, planter):
    put = functools.partial(stand, s, planter)
    # The boss himself, asleep. Behind him stand those that grew from his seeds, and bear the same fruit.
    s.parts.append(sleepers.sleeper("Oak", "HollowGrandfather", BOSS_AT)[0])
    planter.taken.append((*BOSS_AT, 300))
    for i, (dx, dy, yaw) in enumerate(((60, -170, 14), (-10, 190, -12))):
        put(forest.hanging_tree(7 + i, 660 + 70 * i, 3), OAK[0] + dx, OAK[1] + dy, yaw, radius=190, block=70)
    s.light((OAK[0] - 330, OAK[1], 190), CRIMSON, 34, 1300, 0.1, True)
    s.light((OAK[0] - 240, OAK[1], 640), CRIMSON, 15, 900)
    # Thorns as high as houses stand around, and bend over the edge
    tall = [forest.giant_thorn(1, 640), forest.giant_thorn(2, 560), forest.giant_thorn(3, 720)]
    small = [forest.giant_thorn(8, 170), forest.giant_thorn(9, 130)]
    for i in range(34):
        a = math.tau * i / 34 + 0.05 * math.sin(i * 5)
        r = 985 + 45 * math.sin(i * 2.3)
        x, y = 5250 + math.cos(a) * r, 9250 + math.sin(a) * r
        if edge(x, y) < 25 or not planter.free(x, y, 40):
            continue
        if not hides(x, y, 520, 60):
            put(tall[i % 3], x, y, math.degrees(a), 0.85 + 0.12 * (i % 4), radius=70)
        elif not hides(x, y, 90, 40):
            put(small[i % 2], x, y, math.degrees(a), 1.0, radius=45)
    wax, skulls = [kit.candles(1), kit.candles(2), kit.candles(3)], [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i in range(10):
        a = math.tau * (i + 0.5) / 10
        x, y = 5250 + math.cos(a) * 700, 9250 + math.sin(a) * 700
        if edge(x, y) < -90 and abs(y - OAK[1]) > 200:
            put(wax[i % 3], x, y, i * 50, 1.3, radius=30)
            s.light((x - 10, y, 60), LAMP, 2.4, 300, 0.25)
            put(skulls[i % 3], x + math.cos(a) * 90, y + math.sin(a) * 90, i * 41 % 50 - 25, 1.0, radius=30)
    put(forest.body_heap(1), 5860, 8960, 40, radius=120, block=70)
    put(forest.body_heap(2), 5870, 9560, 150, radius=120, block=70)
    put(forest.flayed_rack(), 5790, 8720, -28, radius=80, block=30)
    put(forest.flayed_rack(), 5800, 9790, 26, radius=80, block=30)
    for x, y, yaw, kind in ((4800, 9000, 40, 0), (5000, 9700, 130, 3), (5300, 8700, 280, 1), (5450, 9800, 20, 2), (4760, 9430, 200, 3)):
        put(forest.corpse(kind), x, y, yaw)
    for i, (x, y, yaw) in enumerate(((5600, 8900, 60), (5620, 9640, 120), (5050, 8780, 30), (4900, 9620, 150))):
        put(forest.roots(1 + i % 2, 320 if i % 2 == 0 else 380), x, y, yaw, 1.25, radius=20)
    moon(s, 5000, 9250, 40, 1300, 520)
    moon(s, 5350, 8800, 20, 950)
    moon(s, 5350, 9750, 20, 950)
    s.light((4600, 9650, 150), CRIMSON, 9, 700)
    blood(s, [(5880, 9250, 460), (5700, 9130, 330), (5660, 9400, 300), (5820, 8950, 330), (5820, 9560, 330), (4800, 9010, 240), (5000, 9700, 240), (5300, 8710, 220), (5450, 9790, 230), (4760, 9430, 210), (5260, 9330, 200), (5150, 9100, 150)])


def ledge(s, planter):
    """The way out, high over the river of blood."""
    put = functools.partial(stand, s, planter)
    lamp_post(s, planter, 5800, 10330, 0)
    lamp_post(s, planter, 5760, 11230, 0, 2)
    put(forest.hanging_tree(4, 660, 3), 6010, 10650, radius=150)
    put(forest.cairn(1), 5740, 10980, 80, radius=80, block=40)
    put(forest.cairn(2), 5730, 10850, 100, radius=80, block=40)
    put(forest.barricade(1), 5470, 11640, 88, radius=100)
    put(forest.corpse(3), 5480, 10500, 60)
    put(forest.roots(2, 380), 5480, 10250, 80, radius=20)
    moon(s, 5500, 10450, 26, 1000)
    moon(s, 5500, 11150, 26, 1000)
    # Down there: the river, those it carries, and a bridge that no longer crosses
    for x, y, candelas in ((7550, 10750, 60), (7150, 11600, 60), (6950, 12500, 60), (8300, 10150, 60)):
        s.light((x, y, RIVER_Z + 330), CRIMSON, candelas * 2, 1700)
        s.effect("mist", (x, y, RIVER_Z + 60), 700, (0.6, 0.2, 0.28))
    s.light((6900, 11300, 350), MOON, 150, 2000)
    timber = s.part("BrokenBridge")
    rng = random.Random(8)
    for i in range(9):
        x, y = 6560 + i * 105, 11830 + rng.uniform(-8, 8)
        sag = -210 - 16 * i
        for side in (-1, 1):
            forest.limb(timber, [(x, y + side * 95, -640), (x, y + side * 92, sag + 60 + rng.uniform(-12, 20))], [11, 9], 7, tint=forest.OLD_WOOD, rng=rng)
        if i in (3, 6):
            continue
        for k in range(3):
            timber.add(shapes.box(32, 205, 7, 0.08), "wood_planks", (x + k * 35 - 35, y, sag + rng.uniform(-6, 6)), (rng.uniform(-7, 7), rng.uniform(-5, 5), rng.uniform(-6, 6)), tint=forest.OLD_WOOD)
    for i, (x, y) in enumerate(((7450, 10900), (7180, 11350), (7020, 12100), (7300, 11500), (6960, 11650))):
        s.put(forest.corpse(i % 4), (x, y, RIVER_Z - 6), i * 70, 1.1)
    blood(s, [(5480, 10510, 230), (5560, 10250, 200), (5520, 11050, 170)])


def mist(s):
    for x, y in ((-900, 900), (-950, 2000), (400, 3300), (550, 4300), (1300, 5700), (1500, 6900), (2300, 8300), (3700, 9500), (4000, 10200)):
        s.effect("mist", (x, y, ground(x, y) + 120), 700, (0.3, 0.38, 0.6))
    for x, y in ((2500, 6250), (3000, 7600)):
        s.effect("mist", (x, y, 40), 520, (0.2, 0.55, 0.42))
    for x, y in ((3900, 8330), (5800, 9250)):
        s.effect("mist", (x, y, 40), 560, (0.55, 0.2, 0.26))


def thick_middle(x, y):
    """1 in the middle of the thicket, where the roots and the fights have left bare earth."""
    return 1 - smooth(350, 720, math.hypot((x - 2700) * 1.05, (y - 6930) * 0.72))


def growth(s):
    """Dark green grass with bluebells, and only in the thicket all of it red."""

    def mood(x, y):
        red = thicket_land(x, y)
        paved = 1 - smooth(-30, 90, _line(x, y, ROAD) - 118)
        return kit_ground.Mood(ash=0.0, wine=1.0 if red else 0.0, murk=0.0 if red else 1.0, accents=("aster3",) if red else ("ghost",), lush=openwood.patches(x, y), tone=0.66, trodden=0.9 * paved)

    # Nothing grows in the river, and what stands on the road stands on its paving
    height = lambda x, y: None if ground(x, y) < RIVER_Z + 25 or any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in getattr(s, "puddles", ())) else ground(x, y) + (1.3 if edge(x, y) < 0 else 0.0)
    def lush(x, y):
        """The forest floor is as green as the edge of a clearing, all the way to where it ends."""
        clearing = edge(x, y)
        return clearing if clearing < 200 else min(clearing, 200 + max(0.0, openwood.walk(x, y)))

    here = lambda x, y: height(x, y) if edge(x, y) < 60 or openwood.mine("blackwood", x, y) else None
    kit_ground.strew(s, 31, (-3000, -3000, 8200, 13000), lush, here, mood, step=27.0, reach=700.0, camps=openwood.camps("blackwood"), finds=s.finds)


def build():
    random.seed(77)
    s = Stage()
    planter = Planter(s, 5)
    land(s)
    openwood.walls(s, "blackwood")
    for place in (arrival, camp, gallows_lane, old_road, red_lane, thicket, passage, grove, ledge):
        place(s, planter)
    woods(s, planter)
    hedges(s, planter)
    mist(s)
    kit_ground.hang(s)
    growth(s)
    import kit_wilds  # here, because it reads this file too
    kit_wilds.give_way(s, "blackwood")
    return s
