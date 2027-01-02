"""The Red Ford, the second area of the game, composed by hand for the game camera. Plain Python, no bpy.

One walk up and to the right: the ledge over the river, the swamp on its bank, stepping stones and sunken boats, the drowned
village, the long timber bridge, the shore where everything is wrapped in silk, and the circle of standing stones with its
nest. Around them lies the open wet land of openwood.py, and more ways over the water: a boardwalk to the western wood, sunken
barges to the far bank, stones to an island, a drowned causeway past a chapel, and a bridge in the silk. As in blackwood.py the
composed ground is a union of simple shapes at Z = 0.
Some of them are WAYS over the water, and carry stones or boards instead of earth. WATER is a union of shapes as well: the
ground dives under WATER_Z there, and the edge of what can be walked on is marked with wattle, stones and reeds.
"""

import functools
import math
import random

import blackwood as wood
import kit
import openwood
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_wonders as wonders
import rpg_mesh as shapes
import sleepers
from blackwood import CRIMSON, FIRE, FLAME, LAMP, MOON, VIEW_SLOPE, blood, moon, smooth, wobble
from courtyard import Stage
from kit_river import WATER_Z

# Surfaces that neither the courtyard nor the Blackwood has.
MATERIALS = {
    "steps": ["BoulderOld"],
    "painted": {"swamp_mud": (0.8, 1.1, 0.0), "wet_planks": (0.8, 1.2, 0.0), "thatch": (1.0, 1.2, 0.0), "egg_skin": (0.8, 0.9, 0.12)},
    "cutout": {"reeds": 0.0, "fish_net": 0.0, "web": 0.0},
    "plain": {"silk": ((0.34, 0.31, 0.34), 0.6, 0.0, (0.0, 0.0, 0.0), 0.0), "wisp": ((0.2, 0.9, 0.35), 0.4, 0.0, (0.15, 1.0, 0.35), 5.0)},
}

CAMERA = dict(wood.CAMERA)

WISP, BROOD = (0.16, 1.0, 0.34), (1.0, 0.3, 0.16)

ROOMS = {
    "ledge": ("path", 235, [(1720, -320), (1690, 330), (1330, 980)]),
    "swamp": ("room", 150, 900, 1450, 2950, 330),
    "islet": ("round", 1470, 4080, 290),
    "village": ("room", 750, 4950, 2050, 7050, 300),
    "causeway": ("path", 200, [(1780, 6850), (2300, 7330), (2590, 7780)]),
    "shore": ("room", 2050, 9620, 3400, 11600, 380),
    "passage": ("path", 195, [(3050, 11400), (3420, 11850), (3900, 12130), (4380, 12560)]),
    "circle": ("round", 5050, 13100, 930),
    "rise": ("path", 240, [(5150, 13850), (5480, 14480), (5440, 15360)]),
}
WAYS = {
    "stones": ("path", 168, [(900, 2820), (990, 3230), (1290, 3620), (1450, 3900)]),
    "boats": ("path", 168, [(1450, 4260), (1240, 4600), (1290, 5050)]),
    "bridge": ("path", 150, [(2590, 7700), (2590, 9700)]),
    # Out into the open land
    "boardwalk": ("path", 150, [(300, 1950), (-700, 1900), (-1560, 1900)]),
    "barges": ("path", 160, [(1850, 5080), (2250, 4860), (3680, 4700)]),
    "island": ("path", 150, [(900, 5900), (100, 5840), (-860, 5880)]),
    "drowned road": ("path", 170, [(5350, 7250), (5250, 8450), (5400, 9800)]),
    "silk bridge": ("path", 155, [(6200, 10800), (7200, 10700), (8480, 10750)]),
}
# Half width and middle line of every arm of the river
WATER = [
    (640, [(3700, -3000), (3150, -900), (2560, 450), (2230, 1500), (2180, 2500), (1750, 3500), (1000, 3950), (-900, 4150), (-3500, 4300)]),
    (330, [(-800, -1500), (-700, 1500), (-560, 3000), (-900, 4150)]),
    (520, [(1750, 3500), (2700, 4600), (2790, 6000), (3080, 7100), (3300, 8600)]),
    (400, [(-200, 4100), (130, 5400), (60, 6600), (500, 7700), (600, 8650)]),
    (760, [(6500, 8300), (4500, 8700), (2600, 8700), (600, 8650), (-1500, 8300), (-4000, 8000)]),
    (640, [(6500, 8300), (7200, 10500), (7250, 12000), (7100, 12800)]),  # It rises here
    (300, [(1000, 8700), (900, 10300), (1300, 11900), (900, 14000)]),
]
AT = openwood.AT["redford"]
CHESTS = [(-1500, 6350), (6050, 3300)]  # Those of the open land, see the file of the world
LANDMARKS = [(wonders.drowned_chapel, 6150, 8560, 0), (wonders.lantern_willow, 5300, 3600, 620), (wonders.great_mother, 2300, 13400, 620)]
CENTRE, BOSS_AT = (5050, 13100), (5440, 13100)


def _boxed(rooms):
    """Every room with the rectangle around it, so that far ones can be skipped."""
    result = []
    for r in rooms:
        if r[0] == "path":
            xs, ys = [p[0] for p in r[2]], [p[1] for p in r[2]]
            box = (min(xs) - r[1], min(ys) - r[1], max(xs) + r[1], max(ys) + r[1])
        else:
            box = r[1:5] if r[0] == "room" else (r[1] - r[3], r[2] - r[3], r[1] + r[3], r[2] + r[3])
        result.append((*box, r))
    return result


def _nearest(x, y, boxed):
    best = math.inf
    for x0, y0, x1, y1, room in boxed:
        if max(x0 - x, x - x1, y0 - y, y - y1) < best:
            best = min(best, wood._room(x, y, room))
    return best


EARTH, OVER_WATER, ARMS = _boxed(ROOMS.values()), _boxed(WAYS.values()), _boxed(("path", *arm) for arm in WATER)


@functools.lru_cache(maxsize=None)
def dry(x, y):
    """Distance to the walkable earth, negative on it."""
    return _nearest(x, y, EARTH) + 26 * wobble(x, y)


@functools.lru_cache(maxsize=None)
def edge(x, y):
    """Distance to all walkable ground, with the stones, boats and boards over the water."""
    return min(dry(x, y), _nearest(x, y, OVER_WATER) + 8 * wobble(x, y))


def outward(x, y, field=edge):
    dx, dy = field(x + 20, y) - field(x - 20, y), field(x, y + 20) - field(x, y - 20)
    size = math.hypot(dx, dy) or 1.0
    return dx / size, dy / size


@functools.lru_cache(maxsize=None)
def water(x, y):
    """Distance to the river, negative in it."""
    return _nearest(x, y, ARMS) + 46 * wobble(x * 0.7, y * 0.7)


@functools.lru_cache(maxsize=None)
def firm(x, y):
    """Distance to all walkable earth, with the open land and that of the neighbours, but without what leads over the water."""
    X, Y = x + AT[0], y + AT[1]
    return min(dry(x, y), openwood.wild(X, Y), *(openwood.near(name, X, Y) for name in openwood.AT if name != "redford"))


@functools.lru_cache(maxsize=None)
def ground(x, y):
    if dry(x, y) <= 0:
        return 0.0
    d = firm(x, y)
    if d <= 0:
        return openwood.under("redford", x, y)
    gx, gy = outward(x, y, firm)
    hill = 0.9 * gx - 0.43 * gy
    h = 620 * math.tanh(d * 0.46 * hill / 620) if hill > 0 else 52 * math.tanh(d * 0.5 * hill / 52)
    w = water(x, y)
    h = min(h, 20 + 0.42 * max(0.0, w)) + min(1, d / 260) * 22 * wobble(x * 1.7 + 90, y * 1.7)
    h += (-200 - h) * smooth(270, -70, w)
    h = max(h, -1.6 * d) if h < 0 else h
    return min(h, 0.0) if edge(x, y) < 30 else h


def walk(x, y):
    return openwood.walk(x + AT[0], y + AT[1])


def hides(x, y, top, half=30, low=0.0):
    """As in blackwood.py: whether something would stand between the camera and walkable ground."""
    if top <= 25:
        return False
    a, b = max(0.0, low) * VIEW_SLOPE * 0.8, top * VIEW_SLOPE
    if edge(x, y) > math.hypot(b, half) + 110:
        return False  # Too far away to reach any
    steps = max(2, int((b - a) / 45))
    return any(edge(x + a + (b - a) * i / steps, y + side) < -55 for i in range(steps + 1) for side in (-half, 0, half))


def across(x, y, along, depth=70):
    ends = []
    for sign in (-1, 1):
        r = 0
        while (edge(x + sign * r, y) if along == "x" else edge(x, y + sign * r)) < 30:
            r += 10
        ends.append((x if along == "x" else y) + sign * r)
    half = depth / 2
    return [ends[0], y - half, ends[1], y + half] if along == "x" else [x - half, ends[0], x + half, ends[1]]


def _fight(room, way_in, way_out, gates, waves):
    _, x0, y0, x1, y1, _ = ROOMS[room]
    return {"trigger": [x0, y0 + 330, x1, y1 - 200], "court": [x0, y0, x1, y1], "barriers": [across(*way_in), across(*way_out)], "gates": [c for g in gates for c in g], "waves": waves}


# FRPGStageLook in Source/RPG/World/RPGStage.h explains the values.
LOOK = {"Exposure": 0.72, "Fill": 1.45, "Moon": 4.6, "MoonPitch": -50, "MoonYaw": 128, "MoonColor": [0.56, 0.74, 1.0], "Sky": 5.0,
        "Haze": 0.009, "HazeColor": [0.03, 0.014, 0.026], "MoonShafts": 2.6, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.7, "LensFlare": 0.12, "Vignette": 0.55, "Halos": 1.5, "Motes": 1.8, "MoteColor": [0.4, 1.0, 0.5],
        # Thick mist on the water, fireflies in the reeds, ash over the village, blood from the stones of the circle
        "Life": [{"Kind": "Mist", "Count": 30}, {"Kind": "Fireflies", "Count": 26, "Color": [0.5, 1.0, 0.6]}, {"Kind": "Ash", "Count": 24, "Opacity": 0.7},
                 {"Kind": "Leaves", "Count": 8}, {"Kind": "Drips", "Count": 5, "Blood": True}],
        **openwood.CALM, "MoonColor": [1.0, 0.55, 0.28], "CanopyOpen": 0.36, "Exposure": 0.5, "Fill": 0.38, "Sky": 2.6}

ENCOUNTER = {
    "start": [1710, -130],
    "fights": [
        # The swamp: 18, level 3. The first of the drowned are slow, and there is room to learn what their hands do.
        _fight("swamp", (1390, 855, "x"), (935, 3000, "x"), [(1250, 2080), (1200, 1540), (290, 1500), (300, 2350), (640, 2790), (1270, 2620)], [
            wood._wave("The reeds part. What stands up in them has been down there for weeks.", 3, Drowned=3, Slime=2),
            wood._wave("The mud gives back what the river left in it.", 4, Slime=4, SporeShroom=2),
            wood._wave("They hold on to whatever they reach.", 5, Drowned=4, SporeShroom=1, Slime=2),
        ]),
        # The drowned village: 22, level 3 to 4. Its people, those who robbed it, and the first of the brood.
        _fight("village", (1275, 4900, "x"), (2030, 7085, "x"), [(1820, 5570), (1900, 6500), (900, 5350), (900, 6350), (1330, 6910), (1500, 5100)], [
            wood._wave("The fishers come home.", 4, Drowned=5, Slime=1),
            wood._wave("Stragglers of the Oathbroken were looting the huts.", 4, Straggler=2, ThornWolf=4),
            wood._wave("Something small and quick runs under the boards.", 6, Broodling=6, Drowned=3, Straggler=1),
        ]),
        # The silk shore: 26, level 4 to 5.
        _fight("shore", (2590, 9560, "x"), (3190, 11645, "x"), [(3240, 10250), (3230, 10950), (2210, 11050), (2200, 10150), (2700, 11440), (3060, 9900)], [
            wood._wave("The silk trembles. They know that you are here.", 6, Broodling=8),
            wood._wave("What was wrapped is not dead yet.", 5, Drowned=4, SporeShroom=3),
            wood._wave("The eggs are opening.", 7, Broodling=7, Drowned=2, ThornWolf=2),
        ]),
    ],
    "boss": {"enemy": "Broodmother", "at": list(BOSS_AT), "trigger": [4600, 12550, 5700, 13700], "court": [4160, 12210, 5940, 13990], "hides": "SleepingBrood"},
    "exit": [5150, 15150, 5750, 15540],
}


def _floors():
    result = []
    for room in (*ROOMS.values(), *WAYS.values()):
        if room[0] == "room":
            result += [room[1] - 40, room[2] - 40, room[3] + 40, room[4] + 40]
        elif room[0] == "round":
            result += [room[1] - room[3] - 40, room[2] - room[3] - 40, room[1] + room[3] + 40, room[2] + room[3] + 40]
        else:
            r = room[1] + 40
            for a, b in zip(room[2], room[2][1:]):
                result += [min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r]
    return result


CLEARINGS = [_floors()[i:i + 4] for i in range(0, len(_floors()), 4)]


def __getattr__(name):
    """FLOORS are the clearings and the open land around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("redford")
    raise AttributeError(name)


# The ground and the river

def region(x, y):
    """How far the brood has spread, from 0 at the village to 1 on the silk shore."""
    return smooth(6800, 10200, y)


def land(s):
    parts, step = {}, 80

    def part(x, y, name):
        key = f"{name}{int((x + 6000) // 3200)}{int((y + 6000) // 3200)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    def tone(x, y):
        d, w = dry(x, y), wobble(x * 0.6, y * 0.6)
        v = 0.7 + 0.3 * min(1.0, max(0.0, -d) / 200) if d < 0 else 0.6 - 0.26 * min(1.0, d / 420)
        v = openwood.shade("redford", x, y, v) * (0.92 + 0.08 * w)
        return (v, v * (0.96 + 0.03 * w), v)

    @functools.lru_cache(maxsize=None)
    def corner(i, j):
        """Corners close to the edge are moved onto it, so that the bank follows it instead of the grid."""
        x, y = i * step, j * step
        d = dry(x, y)
        if abs(d) < 38 and water(x, y) < 330:
            gx, gy = outward(x, y, dry)
            return x - gx * (d + 1), y - gy * (d + 1), 0.0
        return x, y, ground(x, y)

    uv = lambda p, size: (p[1] / size, -p[0] / size)
    rock = openwood.Rock("redford", ground, step)
    for i in range(-62, 118):
        for j in range(-40, 222):
            x, y = i * step, j * step
            if firm(x + step / 2, y + step / 2) > 1700 or (dry(x + step / 2, y + step / 2) > 0 and not openwood.mine("redford", x, y, 260)):
                continue
            quad = [corner(*c) for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if max(q[2] for q in quad) < WATER_Z - 30:
                continue
            steep = max(q[2] for q in quad) - min(q[2] for q in quad) > step * 0.8
            grove = y < 620 - 0.2 * x + 90 * wobble(x, y) or y > 11900 + 160 * wobble(x, y)
            if dry(x, y) > 120 and water(x, y) > 0 and rock.lay(part(x, y, "Ground"), i, j, tone):
                continue
            far = dry(x, y) > 300 and water(x, y) > 430 + 120 * wobble(x * 0.8, y * 0.8)
            material = "cliff_rock" if steep else "forest_floor" if grove or far else "swamp_mud"
            if material == "forest_floor":
                openwood.earth(part(x, y, "Ground"), "redford", quad, tone)
                continue
            # On a steep face the painting hangs down it instead of being stretched
            lie = (lambda q, size: uv(q, size)) if not steep else (lambda q, size: (q[1] / size, q[2] / size)) if abs(quad[1][2] - quad[0][2]) + abs(quad[2][2] - quad[3][2]) > abs(quad[3][2] - quad[0][2]) + abs(quad[2][2] - quad[1][2]) else (lambda q, size: (q[0] / size, q[2] / size))
            part(x, y, "Ground").face(quad, [lie(q, kit.TILE[material]) for q in quad], material, [tone(q[0], q[1]) for q in quad], True)

    # Old paving in the circle and on the way out
    step = 58
    ring = lambda x, y: math.hypot(x - CENTRE[0], y - CENTRE[1])
    paving = lambda x, y: max(min(ring(x, y) - 800 - 50 * wobble(x * 1.9, y * 1.9), wood._line(x, y, [(4380, 12560), (5050, 13100), (5150, 13850), (5480, 14480), (5440, 15360)]) - 120 - 46 * wobble(x * 2.3, y * 2.3)), edge(x, y) + 45)
    for i in range(70, 106):
        for j in range(208, 272):
            x, y = i * step, j * step
            corners = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]
            values = [paving(*c) for c in corners]
            if min(values) < 0:
                shape = [(q[0], q[1], 1.3) for q in wood._clip(corners, values)]
                if len(shape) > 2:
                    part(x, y, "Road").face(shape, [uv(q, kit.TILE["forest_road"]) for q in shape], "forest_road", [tone(q[0], q[1]) for q in shape])

    step = 240
    for i in range(-22, 38):
        for j in range(-12, 64):
            x, y = i * step, j * step
            if water(x + 120, y + 120) > 420 or min(ground(x + a, y + b) for a in (0, 80, 160, 240) for b in (0, 80, 160, 240)) > WATER_Z:
                continue
            quad = [(x, y, WATER_Z), (x + step, y, WATER_Z), (x + step, y + step, WATER_Z), (x, y + step, WATER_Z)]
            part(x, y, "River").face(quad, [(q[1] / 560, -q[0] / 560) for q in quad], "blood_water")


def spine(y):
    """Roughly where the way runs."""
    line = [(-900, 1720), (980, 1330), (2900, 850), (4080, 1450), (5050, 1300), (6900, 1550), (7780, 2590), (9700, 2590), (11500, 2850), (12560, 4380), (13100, 5050), (16200, 5440)]
    y = min(16200, max(-900, y))
    (a, p), (b, q) = next(pair for pair in zip(line, line[1:]) if pair[0][0] <= y <= pair[1][0])
    return p + (q - p) * (y - a) / (b - a)


# Filling in

class Planter(wood.Planter):
    """The rules of the Blackwood on the ground of the ford."""

    def put(self, prop, x, y, radius, yaw=0.0, scale=1.0, sink=0.0, tall=None, half=30, low=0.0, z=None):
        z = ground(x, y) - sink if z is None else z
        if not self.free(x, y, radius) or (tall and hides(x, y, z + tall * scale, half * scale, z + low * scale)):
            return False
        if tall and tall >= 450 and self.crowded(x, y):
            return False
        self.taken.append((x, y, radius))
        self.s.put(prop, (x, y, z), yaw, scale)
        return True


def stand(s, planter, prop, x, y, yaw=0.0, scale=1.0, radius=60, block=0, z=None):
    s.put(prop, (x, y, ground(x, y) if z is None else z), yaw, scale)
    planter.taken.append((x, y, radius))
    if block:
        s.block(x - block, x + block, y - block, y + block)


def lamp_post(s, planter, x, y, yaw=0.0, kind=1, shadows=True):
    a, z = math.radians(yaw), max(ground(x, y), WATER_Z - 20)
    s.put(forest.lantern_post(kind), (x, y, z), yaw)
    s.light((x - 58 * math.cos(a) - 14, y - 58 * math.sin(a), z + 160), LAMP, 11, 700, 0.12, shadows)
    planter.taken.append((x, y, 40))
    if edge(x, y) < 0:
        s.block(x - 18, x + 18, y - 18, y + 18)


def wisp(s, x, y, z=110, scale=1.0, candelas=6):
    s.put(river.wisp(), (x, y, z), 0, 1.35 * scale)
    s.light((x - 12, y, z + 6), WISP, candelas * scale, 560, 0.35)


def glow(s, x, y, candelas=46, z=70, radius=1500):
    """The river's own red light, from below."""
    s.light((x, y, z), CRIMSON, candelas, radius)


def clutch(s, planter, seed, x, y, size, light=0.0, block=0):
    """Eggs, of which the largest is about twice as wide as size. With a light in them they are about to open."""
    kind = seed % 7
    stand(s, planter, river.eggs(kind, 4 + kind % 3, 40), x, y, seed * 40 % 50 - 25, size / 40, radius=size * 2.4, block=block)
    if light:
        s.light((x - size * 1.3, y, ground(x, y) + size * 1.5), BROOD, light, 560, 0.15)


def bank(s, planter):
    """Marks the whole edge towards the water: wattle where people lived, stones where nobody did."""
    walls, stones = [river.wattle(i) for i in range(3)], [river.bank_stone(i) for i in range(3)]
    rng, spots = planter.rng, []
    for i in range(-2, 150):
        for j in range(-8, 390):
            x, y = i * 40 + 20, j * 40 + 20
            d = dry(x, y)
            if abs(d - 14) > 24 or edge(x, y) < 6:
                continue
            gx, gy = outward(x, y, dry)
            x, y = x - gx * (d - 14), y - gy * (d - 14)
            if ground(x + gx * 110, y + gy * 110) < WATER_Z - 5:
                spots.append((round(math.degrees(math.atan2(gy, gx)), 1), x, y))
    kept = []
    for yaw, x, y in sorted(spots, key=lambda q: (q[2] // 400, q[1])):
        built = 1050 < y < 7900
        if all(math.hypot(x - a, y - b) > (184 if built else 150) for a, b in kept) and edge(x, y) > 5:
            kept.append((x, y))
            if built:
                s.put(walls[len(kept) % 3], (x, y, -4), yaw + 180)
            else:
                s.put(stones[len(kept) % 3], (x, y, -6), yaw + rng.uniform(-14, 14), rng.uniform(0.75, 1.0))
            planter.taken.append((x, y, 44))


def growth(s, planter):
    """Reeds and wreckage in the shallows, bushes and rocks on dry land, dead and red trees behind."""
    rng = planter.rng
    tufts = [river.reeds(1), river.reeds(2, 200, 175), river.reeds(3, 130, 110)]
    low = [river.reeds(4, 150, 66), river.reeds(5, 110, 54)]
    posts, hands = [river.mooring(1), river.mooring(2, 90)], [river.reaching(1), river.reaching(2)]
    rocks, wreck = [forest.boulder(1, 78), forest.boulder(2, 55)], [river.wreckage(1), river.wreckage(2)]
    bushes, shrubs = openwood.soft()[:2], openwood.soft()[2:]
    timber, briar = [forest.stump(1), forest.fallen_log(1)], [forest.brambles(1), forest.brambles(2, 260, 135)]
    for _ in range(46000):
        x, y = rng.uniform(-4300, 8200), rng.uniform(-1200, 16200)
        d = edge(x, y)
        if d < 30 or not 0 < walk(x, y) < 900 or not openwood.mine("redford", x, y) or rng.random() < min(d, walk(x, y)) / 1400:
            continue
        z, dice = ground(x, y), rng.random()
        if WATER_Z - 34 < z < -22 and y < 13600:
            if dice < 0.7:
                planter.put(rng.choice(tufts), x, y, 74, rng.uniform(-14, 14), rng.uniform(0.75, 1.25), 0, 150, 70) or planter.put(rng.choice(low), x, y, 60, rng.uniform(-14, 14), rng.uniform(0.8, 1.2), 0, 62, 60)
            elif dice < 0.8:
                planter.put(rng.choice(rocks), x, y, 70, rng.uniform(0, 360), rng.uniform(0.6, 1.1), 10, 80, 60)
        elif z <= WATER_Z - 34 and y < 13600 and firm(x, y) < 210 and wobble(x * 0.8, y * 0.8) > -0.25 and dice < 0.8:
            # Beds of reeds along the banks, with gaps through which the water shows
            planter.put(rng.choice(tufts), x, y, 62, rng.uniform(-14, 14), rng.uniform(0.8, 1.3), 0, 60, 60, z=WATER_Z) or planter.put(rng.choice(low), x, y, 52, rng.uniform(-14, 14), rng.uniform(0.8, 1.2), 0, 20, 50, z=WATER_Z)
        elif z <= WATER_Z - 34 and y < 13600:
            if dice < 0.05:
                planter.put(rng.choice(posts), x, y, 130, rng.uniform(0, 360), 1, 0, 60, 30, z=0)
            elif dice < 0.09:
                planter.put(rng.choice(hands), x, y, 170, rng.uniform(-40, 40), 1.1, z=0)
            elif dice < 0.11 and 7000 < y < 10000:
                planter.put(rng.choice(wreck), x, y, 230, rng.uniform(0, 360), z=0)
            elif dice < 0.125:
                planter.put(forest.corpse(rng.randrange(4)), x, y, 200, rng.uniform(0, 360), 1.05, z=WATER_Z - 8)
        elif d < 420 or walk(x, y) < 260:
            grove = y < 700 or y > 9000 or water(x, y) > 500
            if dice < 0.24:
                planter.put(rng.choice(rocks), x, y, 62, rng.uniform(0, 360), rng.uniform(0.7, 1.3), 6, 80, 60)
            elif dice < 0.3 and d > 45:
                planter.put(rng.choice(timber), x, y, 95, rng.uniform(-40, 40), rng.uniform(0.8, 1.1), 2, 70, 90)
            elif dice < 0.6 and grove:
                planter.put(rng.choice(bushes), x, y, 78, rng.uniform(-22, 22), rng.uniform(0.75, 1.3), 6, 95, 80)
            elif dice < 0.7 and grove:
                planter.put(rng.choice(briar), x, y, 92, rng.uniform(0, 360), rng.uniform(0.8, 1.2), 0, 110, 60)
            elif dice < 0.85:
                planter.put(rng.choice(tufts if not grove else shrubs), x, y, 60, rng.uniform(-14, 14), rng.uniform(0.7, 1.1), 0, 130 if not grove else 45, 60)
            else:
                planter.put(rng.choice(shrubs), x, y, 40, rng.uniform(-22, 22), rng.uniform(0.7, 1.25), 0, 45, 30)


def trees(s, planter):
    """Willows by the water, red and bare trees behind them, and the silk ones where the brood has been."""
    rng = planter.rng
    bare = [forest.bare_tree(3, 560), forest.bare_tree(4, 660), forest.bare_tree(1, 520, True)]
    red = [forest.red_tree(1, 560), forest.red_tree(2, 680), forest.red_tree(3, 480)]
    silk = [river.silk_tree(1), river.silk_tree(2, 520)]
    pines = [kit.pine(11, 640), kit.pine(12, 780)]
    willows = [wonders.willow(1, 620), wonders.willow(2, 520)]

    def kind(x, y, dice):
        near_water, spread = water(x, y) < 950, region(x, y) * (1 - smooth(5200, 6600, x))
        if spread > 0.5 and dice < 0.3:
            return rng.choice(silk), 150, 600, 200, 160
        if dice < (0.5 if near_water else 0.12):
            return rng.choice(willows), 190, 620, 230, 60
        if dice < 0.66:
            return rng.choice(bare), 120, 560, 120, 200
        if dice < 0.86 or near_water:
            return rng.choice(red), 145, 680, 230, 180
        return rng.choice(pines), 130, 780, 130, 0

    openwood.plant(s, "redford", planter, 75, kind, scenes=wonders.WET, landmarks=LANDMARKS)
    for _ in range(14000):
        x, y = rng.uniform(-5000, 9000), rng.uniform(-1700, 16200)
        d, z = walk(x, y), ground(x, y)
        if not 105 < d < 1500 or edge(x, y) < 105 or not openwood.mine("redford", x, y) or rng.random() < d / 2400 or z < WATER_Z + 12 or water(x, y) < 150:
            continue
        tree, radius, tall, half, low = kind(x, y, rng.random())
        planter.put(tree, x, y, radius, rng.uniform(-22, 22), rng.uniform(0.82, 1.18), tall=tall, half=half, low=low)


# The places, one after another

def ledge(s, planter):
    put = functools.partial(stand, s, planter)
    # The way back is shut
    put(forest.fallen_log(7, 420), 1720, -610, 80, radius=150)
    put(forest.barricade(2), 1640, -560, 84, radius=90)
    put(forest.giant_thorn(2, 560), 2060, -420, 25, 0.9, radius=90)
    put(forest.giant_thorn(4, 520), 1390, -640, 200, 0.6, radius=90)
    put(forest.hanging_tree(1, 640, 3), 2090, 40, radius=150)
    put(forest.signpost(), 1930, 330, radius=40)
    put(forest.corpse(1), 1600, 60, 60)
    put(forest.corpse(3), 1420, 700, 190)
    put(forest.roots(1), 1680, 330, 60, radius=20)
    lamp_post(s, planter, 1965, -180, 0)
    lamp_post(s, planter, 1660, 800, 0, 2)
    moon(s, 1700, -150, 22)
    moon(s, 1550, 600, 18, 900)
    glow(s, 2560, 460)
    s.put(river.boat(1), (2330, 700, WATER_Z - 4), -28)
    s.put(forest.corpse(2), (2480, 200, WATER_Z - 6), 30)
    blood(s, [(1600, 60, 230), (1420, 700, 210), (1700, 420, 170), (1560, 620, 150)])


def swamp(s, planter):
    put = functools.partial(stand, s, planter)
    for x, y, yaw in ((1230, 1130, 24), (1110, 1390, 24), (1000, 1660, 16), (930, 1930, 8), (890, 2210, 4), (880, 2480, 2), (900, 2740, -8)):
        put(river.duckboard(1 + (int(y) // 10) % 3), x, y, yaw, radius=20)
    # On the bank: nets that were pulled up full, and what they were hung up on
    put(river.net_catch(1), 1480, 1560, 0, radius=130)
    put(river.net_catch(2, 300), 1490, 2330, 8, radius=130)
    put(river.drying_rack(1), 1390, 1960, 6, radius=130, block=36)
    s.block(1350, 1430, 1850, 2070)
    put(river.drying_rack(2), 1370, 2690, -14, radius=120)
    s.block(1330, 1420, 2590, 2790)
    s.put(river.boat(1), (1760, 1900, WATER_Z - 4), 14)
    s.put(river.boat(2, "wreck"), (1600, 2850, WATER_Z - 22), -38)
    s.put(river.boat(4, "wreck"), (-90, 2050, -34), 20)
    planter.taken += [(1760, 1900, 210), (1600, 2850, 210), (-90, 2050, 200)]
    put(forest.hanging_tree(2, 700, 3), 1590, 1010, radius=160)
    put(forest.body_heap(1), 1310, 1330, 20, radius=120, block=66)
    put(forest.impaled(1), 330, 1130, 10, radius=45, block=14)
    put(forest.impaled(3), 260, 2620, -14, radius=45, block=14)
    for x, y, yaw, kind in ((700, 1350, 30, 3), (520, 2050, 140, 1), (1120, 2350, 250, 2), (480, 2650, 60, 0)):
        put(forest.corpse(kind), x, y, yaw)
    clutch(s, planter, 1, 1330, 2440, 17)
    clutch(s, planter, 2, 250, 1820, 17)
    lamp_post(s, planter, 1430, 1330, 0)
    lamp_post(s, planter, 1330, 2220, 10, 2)
    for x, y, z in ((1660, 1420, 40), (1750, 2250, 30), (120, 1450, 60), (90, 2380, 50)):
        wisp(s, x, y, z)
    moon(s, 850, 1500, 24, 1150)
    moon(s, 800, 2450, 24, 1150)
    glow(s, 1950, 1250)
    glow(s, 1950, 2450)
    blood(s, [(700, 1350, 250), (520, 2050, 230), (1120, 2350, 230), (480, 2650, 230), (1230, 1420, 300), (900, 1700, 150), (1290, 1960, 220), (330, 1500, 160), (1240, 2680, 190)])


def _along(points, spacing, begin=0.0):
    """Places at even distances on a line, with its direction."""
    total, result, at = 0.0, [], begin
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        while at <= total + length:
            t = (at - total) / length
            result.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
            at += spacing
        total += length
    return result


def ford(s, planter):
    put = functools.partial(stand, s, planter)
    stones = [river.step_stone(i) for i in range(4)]
    rng = random.Random(4)
    for i, (x, y, yaw) in enumerate(_along(WAYS["stones"][2], 222, 170)):
        if dry(x, y) < -120:
            continue
        # A large one in every step, and a small one beside it that fills the way
        a, side = math.radians(yaw), (-1) ** i
        s.put(stones[i % 4], (x - math.sin(a) * side * 36, y + math.cos(a) * side * 36, 0), i * 77, 1.0)
        s.put(stones[(i + 2) % 4], (x + math.sin(a) * side * 132 + math.cos(a) * 60, y - math.cos(a) * side * 132 + math.sin(a) * 60, -1), i * 50, 0.5)
    # Two sunken barges and a row of stones between them
    for x, y, yaw, seed in ((1400, 4400, 30, 3), (1258, 4835, -4, 5)):
        s.put(river.boat(seed, "deck", 470, 340), (x, y, 1), yaw)
    s.put(stones[1], (1262, 4600, 0), 20, 1.12)
    s.put(stones[2], (1440, 4170, 0), 80, 1.0)
    put(forest.hanging_tree(4, 660, 3), 1800, 4230, radius=150, z=-30)
    put(forest.cairn(1), 1660, 4060, 82, radius=60, block=36)
    put(forest.corpse(0), 1440, 4110, 40)
    put(river.net_catch(3, 310), 1700, 3830, -20, radius=110)
    clutch(s, planter, 3, 1600, 4230, 18)
    lamp_post(s, planter, 1700, 3990, 0)
    # A lamp on posts in the water shows the way
    for x, y, yaw in ((1240, 3280, 20),):
        s.put(river.mooring(2, 90), (x + 14, y, 0), yaw)
        lamp_post(s, planter, x, y, yaw, 2, False)
    s.put(river.boat(1), (1010, 3760, WATER_Z - 4), 62)
    s.put(river.boat(2, "wreck"), (1880, 3380, WATER_Z - 26), 10)
    s.put(river.roof_wreck(2), (820, 4500, 0), 10)
    planter.taken += [(1010, 3760, 200), (1880, 3380, 200), (820, 4500, 200)]
    for x, y, z in ((1580, 3500, 40), (960, 4240, 20)):
        wisp(s, x, y, z)
    for x, y in ((1500, 3300), (900, 3900), (1750, 4650)):
        glow(s, x, y, 50)
    moon(s, 1250, 3500, 20, 1000)
    moon(s, 1350, 4500, 20, 1000)
    blood(s, [(1440, 4110, 230), (1520, 3960, 170)])


def village(s, planter):
    put = functools.partial(stand, s, planter)
    huts = ((2330, 5290, 1, (7, -3), 4), (2390, 5900, 2, (-12, 5), -8), (2320, 6480, 3, (9, 2), 6), (1330, 7360, 4, (-9, -4), -16))
    for x, y, seed, lean, yaw in huts:
        s.put(river.hut(seed, lean), (x, y, -26), yaw)
        planter.taken.append((x, y, 260))
    for x, y in ((2175, 5350), (2150, 6540)):
        s.put(kit.candles(2), (x, y, 34), 20, 1.4)
        s.light((x - 16, y, 82), LAMP, 9, 520, 0.2)
    wisp(s, 2200, 5830, 105)
    # The lower side: only roofs are left
    s.put(river.roof_wreck(1), (380, 5480, 0), 8)
    s.put(river.roof_wreck(2), (300, 6330, 0), -12)
    s.put(river.roof_wreck(1), (2900, 5560, 10), 30)
    planter.taken += [(380, 5480, 210), (300, 6330, 210), (2900, 5560, 210)]
    for x, y, yaw in ((1290, 5190, 4), (1350, 5450, 14), (1430, 5710, 12), (1470, 5980, 2), (1480, 6250, 4), (1540, 6510, 18), (1690, 6740, 34), (1890, 6930, 44)):
        put(river.duckboard(1 + (int(y) // 10) % 3), x, y, yaw, radius=20)
    fire(s, 1800, 6170, forest.campfire(False), 150, 34)
    planter.taken.append((1800, 6170, 90))
    put(river.drying_rack(1), 1960, 5630, 4, radius=130)
    s.block(1920, 2000, 5520, 5750)
    put(river.drying_rack(3), 1960, 6810, -20, radius=120)
    put(river.net_catch(1), 2110, 5030, 0, radius=120)
    put(river.net_catch(2, 300), 2090, 6090, 0, radius=100)
    put(forest.body_heap(2), 1830, 5330, 20, radius=120, block=66)
    put(forest.flayed_rack(), 1880, 6420, -10, radius=80, block=30)
    for x, y, yaw in ((880, 5180, 20), (1960, 5150, 10), (820, 6780, 40)):
        put(kit.crate(), x, y, yaw, radius=55, block=42)
    for x, y in ((960, 5130), (1960, 5240), (900, 6850), (1990, 6320)):
        put(kit.barrel(), x, y, (x + y) % 90, radius=45, block=36)
    s.put(river.boat(3), (2230, 7010, WATER_Z - 4), 60)
    for x, y, yaw, kind in ((1080, 5500, 40, 1), (1650, 5600, 200, 0), (1100, 6300, 300, 2), (1380, 6700, 120, 3)):
        put(forest.corpse(kind), x, y, yaw)
    clutch(s, planter, 4, 830, 5620, 21)
    clutch(s, planter, 5, 1980, 5960, 22, 4)
    clutch(s, planter, 1, 860, 6560, 19)
    clutch(s, planter, 2, 1560, 7010, 22)
    lamp_post(s, planter, 1980, 6680, 0)
    lamp_post(s, planter, 1720, 5050, 10, 2)
    wisp(s, 520, 6500, 30)
    moon(s, 1350, 5500, 24, 1150)
    moon(s, 1350, 6450, 24, 1150)
    glow(s, 2560, 5600)
    glow(s, 2720, 6950)
    blood(s, [(1080, 5500, 240), (1650, 5600, 240), (1100, 6300, 250), (1380, 6700, 220), (1740, 5360, 320), (1790, 6420, 230), (1300, 6000, 150), (950, 5950, 170)])


def fire(s, x, y, prop, size, candelas):
    wood.fire(s, x, y, prop, size, candelas)


def bridge(s, planter):
    put = functools.partial(stand, s, planter)
    put(forest.impaled(2), 2060, 7440, -12, radius=45)
    put(forest.impaled(4), 2370, 7790, 14, radius=45)
    put(kit.gibbet(), 2890, 7640, 180, radius=80)
    put(forest.corpse(2), 2240, 7300, 40)
    lamp_post(s, planter, 2560, 7420, 0)
    decks = [river.deck(1, broken=0.12, width=350), river.deck(2, broken=0.3, width=350), river.deck(3, broken=0.5, width=350), river.deck(4, broken=0.22, width=350)]
    rails = [river.rail(1), river.rail(2), river.rail(3)]
    rng = random.Random(6)
    for i in range(9):
        y = 7750 + 238 * i
        s.put(decks[(i * 3 + 1) % 4], (2590 + rng.uniform(-4, 4), y, 1), rng.uniform(-1.4, 1.4))
        if i not in (3, 6):
            s.put(rails[i % 3], (2590 + 166, y, 0), rng.uniform(-3, 3))
        if i not in (0, 2, 5):
            s.put(rails[(i + 1) % 3], (2590 - 168, y, 0), 180 + rng.uniform(-3, 3), 0.82)
    # The older bridge beside it, of which only the piles stand
    piles = s.part("OldPiles")
    for i in range(9):
        y = 7800 + i * 210
        for side in (-1, 1):
            if rng.random() < 0.82:
                x = 3270 + side * 120 + rng.uniform(-16, 16) + i * 12
                river.pole(piles, (x, y, -330), (x + rng.uniform(-18, 18), y + rng.uniform(-18, 18), rng.uniform(-40, 130)), 17, rng=rng, rough=0.14)
        if i in (0, 1, 2, 6, 8):
            for k in range(5):
                if rng.random() < 0.7:
                    river.board(piles, (3270 + i * 12, y - 80 + k * 38, 12 + rng.uniform(-12, 8)), 290, 32, 8, (rng.uniform(-9, 9), rng.uniform(-8, 8), 90 + rng.uniform(-9, 9)), rng=rng)
    for x, y, seed in ((3050, 8250, 1), (2150, 8900, 2), (3500, 8950, 2), (1900, 8200, 1)):
        s.put(river.wreckage(seed), (x, y, 0), (x + y) % 180)
    s.put(river.boat(2, "wreck"), (2310, 8560, WATER_Z - 14), 24)
    s.put(river.boat(1), (3080, 9120, WATER_Z - 4), -40)
    planter.taken += [(2310, 8560, 210), (3080, 9120, 210), (3270, 8500, 160)]
    for x, y, kind in ((2210, 8120, 0), (2960, 8620, 3), (3380, 8380, 1), (2120, 9330, 2)):
        s.put(forest.corpse(kind), (x, y, WATER_Z - 7), (x * 3 + y) % 360, 1.1)
    for x, y in ((2820, 8130), (2815, 9080)):
        s.put(river.mooring(1, 120), (x, y, 0), 0)
        lamp_post(s, planter, x + 6, y, 0, 2)
    for x, y, z in ((3130, 8730, 60), (2180, 8390, 0), (3420, 9330, 60)):
        wisp(s, x, y, z)
    for x, y in ((3300, 8250), (3200, 9150), (2000, 8700)):
        glow(s, x, y, 70, 60, 1700)
    moon(s, 2450, 8100, 22, 1050)
    moon(s, 2450, 9250, 22, 1050)
    blood(s, [(2240, 7300, 220), (2590, 7560, 170), (2590, 8290, 170), (2580, 9010, 200)])


def shore(s, planter):
    put = functools.partial(stand, s, planter)
    for i, (x, y, yaw) in enumerate(((3440, 10060, 8), (3490, 11130, -6), (3260, 9680, 26))):
        put(river.web_wall(1 + i, (300, 230, 320)[i], (250, 300, 240)[i]), x, y, yaw, radius=130)
    for x, y, seed in ((3640, 9850, 1), (3540, 10480, 2), (3560, 11470, 1), (3900, 10900, 2)):
        put(river.silk_tree(seed, 600 if seed == 1 else 520), x, y, 0, radius=150)
    for i, (x, y, size, light, wall) in enumerate(((3310, 10420, 36, 9, 60), (3350, 10800, 30, 0, 50), (3270, 11330, 38, 9, 60), (2120, 10520, 30, 7, 44), (2160, 11350, 34, 0, 50), (2960, 9710, 28, 6, 40), (2180, 9850, 25, 0, 36), (2760, 11620, 34, 7, 0), (3330, 10130, 25, 0, 40))):
        clutch(s, planter, 6 + i, x, y, size, light, wall)
    # Those who were kept for later
    wrapped = kit.Part("Wrapped")
    rng = random.Random(9)
    river.cocoon(wrapped, (88, 0, 20), 185, rng, (0, 90, 0))
    for x, y, yaw in ((2450, 10050, 30), (2860, 10900, 140), (2500, 11200, 250), (2980, 10300, 80)):
        put(wrapped, x, y, yaw, radius=60)
    for x, y, yaw, kind in ((2700, 10550, 200, 1), (2350, 10750, 60, 3), (2950, 11250, 310, 2)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.body_heap(1), 3190, 10600, 200, radius=110, block=60)
    for x, y, yaw in ((2610, 9990, 4), (2650, 10280, 10), (2880, 11400, 30)):
        put(river.duckboard(2), x, y, yaw, radius=20)
    for i, (x, y, yaw) in enumerate(((2400, 10350, 60), (2800, 10700, 150), (2650, 11050, 20))):
        put(forest.roots(1 + i % 2, 320 if i % 2 == 0 else 380), x, y, yaw, radius=20)
    lamp_post(s, planter, 2830, 9660, 0)
    wisp(s, 1990, 10180, 60)
    wisp(s, 1980, 11150, 60)
    moon(s, 2700, 10150, 24, 1150)
    moon(s, 2700, 11050, 24, 1150)
    blood(s, [(2700, 10550, 240), (2350, 10750, 230), (2950, 11250, 240), (3080, 10600, 330), (2450, 10050, 170), (2860, 10900, 190), (2560, 10450, 130), (2230, 10250, 170)])


def passage(s, planter):
    put = functools.partial(stand, s, planter)
    for i, (x, y) in enumerate(((3640, 11790), (4000, 11940), (4310, 12090))):
        put(river.menhir((1, 2, 9)[i], 330 + 30 * i), x, y, -8 + 10 * i, radius=95)
    put(river.web_wall(6), 3370, 11650, 28, radius=120)
    for i, (x, y, size, light) in enumerate(((3560, 11660, 34, 8), (3830, 11880, 40, 0), (4160, 12060, 44, 9))):
        clutch(s, planter, 9 + i, x, y, size, light)
    skulls = [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i, (x, y) in enumerate(((3130, 11830), (3480, 12130), (3900, 12350), (4110, 12530))):
        if not hides(x, y, 90, 20):
            put(skulls[i % 3], x, y, i * 31 - 30, 0.7, radius=30)
    put(forest.corpse(0), 3640, 11990, 60)
    put(forest.corpse(2), 4130, 12310, 220)
    s.light((3950, 12200, 190), CRIMSON, 12, 800)
    moon(s, 3400, 11800, 18, 850)
    blood(s, [(3640, 11990, 230), (4130, 12310, 230), (3300, 11720, 150), (4390, 12590, 200)])


def circle(s, planter):
    put = functools.partial(stand, s, planter)
    cx, cy = CENTRE
    # The great stones. On the near side they have fallen, and nothing hides the fight.
    put(river.trilithon(1, 380), 6060, cy, 0, radius=330)
    tall = [river.menhir(i, h) for i, h in ((3, 430), (4, 380), (5, 460), (6, 410), (8, 350))]
    fallen, broken = [river.fallen_stone(1), river.fallen_stone(2, 250)], [river.broken_stone(1), river.broken_stone(2, 70)]
    for i in range(20):
        a = math.tau * (i + 0.5) / 20
        x, y = cx + math.cos(a) * 1030, cy + math.sin(a) * 1030
        if edge(x, y) < 40 or not planter.free(x, y, 60):
            continue
        if not hides(x, y, 430, 70):
            put(tall[i % 5], x, y, 0.42 * ((math.degrees(a) + 180) % 360 - 180), radius=95)
        elif i % 2 and not hides(x, y, 90, 50):
            put(broken[i // 2 % 2], x, y, i * 20 % 40 - 20, radius=80)
        elif not hides(x, y, 60, 60):
            put(fallen[i % 2], x, y, math.degrees(a) + 12, 0.8, radius=120)
    # The nest, and her on it
    s.put(river.nest(), (BOSS_AT[0], BOSS_AT[1], 1), 0)
    s.parts.append(sleepers.sleeper("SleepingBrood", "Broodmother", BOSS_AT)[0])
    planter.taken.append((*BOSS_AT, 380))
    for i, (x, y, size, light) in enumerate(((5840, 12760, 54, 14), (5850, 13440, 58, 14), (5930, 13090, 46, 0), (5600, 12490, 46, 9), (5610, 13740, 48, 9), (5230, 12330, 36, 0), (4960, 13960, 34, 0))):
        clutch(s, planter, 10 + i, x, y, size, light, 62 if x > 5500 else 44)
    s.light((BOSS_AT[0] - 330, cy, 170), CRIMSON, 24, 1200, 0.0, True)
    s.light((5930, cy, 300), CRIMSON, 22, 1100)
    # What is spilled here runs through grooves back into the river
    grooves = s.part("Grooves")
    strip = lambda quad: grooves.face([(x, y, 2.0) for x, y in quad], [(y / 300, -x / 300) for x, y in quad], "blood_water")
    point = lambda r, a: (cx + math.cos(a) * r, cy + math.sin(a) * r)
    for i in range(72):
        a, b = math.tau * i / 72, math.tau * (i + 1) / 72
        if math.dist(point(600, a), BOSS_AT) > 360 and i % 9:
            strip([point(590, a), point(610, a), point(610, b), point(590, b)])
    for i in range(9):
        a = math.tau * i / 9 + 0.35
        if math.dist(point(600, a), BOSS_AT) > 400:
            for k in range(7):
                r0, r1, bend = 200 + k * 88, 200 + (k + 1) * 88, 0.0125
                u, v = a + 0.02 * math.sin(k * 1.7), a + 0.02 * math.sin((k + 1) * 1.7)
                strip([point(r0, u - 9 / r0), point(r1, v - 9 / r1), point(r1, v + 9 / r1), point(r0, u + 9 / r0)])
    wax, skulls = [kit.candles(1), kit.candles(2), kit.candles(3)], [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i in range(9):
        a = math.tau * (i + 0.5) / 9
        x, y = point(735, a)
        if edge(x, y) < -90 and math.dist((x, y), BOSS_AT) > 430 and planter.free(x, y, 30):
            put(wax[i % 3], x, y, i * 50, 1.3, radius=30)
            if i % 2:
                s.light((x - 10, y, 60), LAMP, 4, 420, 0.25)
            put(skulls[i % 3], *point(815, a), i * 41 % 50 - 25, 1.0, radius=30)
    for x, y, yaw, kind in ((4650, 12850, 40, 0), (4800, 13500, 130, 3), (5150, 12620, 280, 1), (5250, 13620, 20, 2)):
        put(forest.corpse(kind), x, y, yaw)
    moon(s, 4800, 13100, 34, 1300, 520)
    glow(s, 6750, 12600, 90, 60, 1800)
    blood(s, [(5250, 13090, 420), (5120, 12930, 300), (5130, 13290, 300), (4650, 12850, 240), (4800, 13500, 240), (5150, 12620, 230), (5250, 13620, 230), (4900, 13130, 200), (5560, 12620, 250), (5560, 13600, 250)])


def rise(s, planter):
    """The way out, towards the gallows."""
    put = functools.partial(stand, s, planter)
    lamp_post(s, planter, 5760, 14420, 0)
    lamp_post(s, planter, 5700, 15240, 0, 2)
    put(forest.signpost(), 5740, 14700, radius=40)
    put(forest.cairn(1), 5700, 14980, 82, radius=80)
    put(forest.barricade(1), 5440, 15640, 88, radius=100)
    put(forest.corpse(3), 5380, 14500, 60)
    put(forest.kerb(1), 5720, 14840, 2, radius=20)
    clutch(s, planter, 1, 5180, 14270, 22)
    moon(s, 5400, 14400, 24, 1000)
    moon(s, 5400, 15150, 24, 1000)
    blood(s, [(5380, 14510, 230), (5450, 14950, 190)])


def crossings(s, planter):
    """The ways out into the open land. Each is what somebody had at hand."""
    rng = random.Random(61)
    deck, stones = [river.deck(i, broken=b, width=320) for i, b in ((5, 0.2), (6, 0.45), (7, 0.1))], [river.step_stone(i) for i in range(4)]
    # The boardwalk to the western wood
    for i, (x, y, yaw) in enumerate(_along(WAYS["boardwalk"][2], 236, 60)):
        s.put(deck[i % 3], (x, y, 1), yaw + 90 + rng.uniform(-2, 2))
        if i % 3 == 1:
            s.put(river.rail(1 + i % 2), (x, y + 158, 0), yaw + 90, 0.85)
    lamp_post(s, planter, -1560, 2130, 0, 2)
    # Barges that somebody sank side by side, and the lamp of the ferry on the far side
    for i, (x, y, yaw) in enumerate(_along(WAYS["barges"][2], 330, 330)):
        if water(x, y) < 240:
            s.put(river.boat(20 + i, "deck", 430, 330), (x, y, 1), yaw + rng.uniform(-7, 7))
    # Stones to the island
    for i, (x, y, yaw) in enumerate(_along(WAYS["island"][2], 205, 160)):
        if firm(x, y) > -40:
            side = 34 * (-1) ** i
            s.put(stones[i % 4], (x, y + side, 0), i * 77, 1.0)
            s.put(stones[(i + 2) % 4], (x + 70, y - side * 3.4, -1), i * 50, 0.5)
    # The drowned road: what stands of its arches
    for i, (x, y, yaw) in enumerate(_along(WAYS["drowned road"][2], 395, 260)):
        if firm(x, y) > -150:
            s.put(wonders.causeway(1 + i % 3), (x, y, 0), yaw + rng.uniform(-3, 3))
    # The bridge in the silk
    for i, (x, y, yaw) in enumerate(_along(WAYS["silk bridge"][2], 238, 120)):
        s.put(deck[(i + 1) % 3], (x, y, 1), yaw + 90 + rng.uniform(-2, 2))
        if i % 3 == 1 and water(x, y) < 0:
            s.put(river.web_wall(2, 300, 230), (x + 30, y + 176, -40), 78 + rng.uniform(-8, 8), 0.9)
    clutch(s, planter, 3, 6420, 10990, 24, 5)
    wisp(s, 7220, 10440, 30)
    glow(s, 7300, 11200, 60)
    glow(s, 4500, 8600, 60, 60, 1700)
    glow(s, 2950, 4300, 46)
    glow(s, -700, 2200, 40)


def mist(s):
    # Fog lies on the water, red where the light comes through it
    for x, y in ((2300, 700), (1950, 1700), (2050, 2700), (1500, 3400), (900, 4050), (2350, 4600), (2600, 5700), (2800, 6800), (200, 5000), (150, 6000), (500, 7300), (3200, 8000), (3300, 9000), (2000, 8300), (1900, 9200), (6700, 12300), (6900, 13200)):
        s.effect("mist", (x, y, WATER_Z + 70), 640, (0.52, 0.24, 0.3))
    for x, y in ((-250, 1300), (-200, 2500), (1500, 10000), (1650, 11200)):
        s.effect("mist", (x, y, 60), 620, (0.24, 0.5, 0.34))
    for x, y in ((3750, 10200), (3800, 11200), (6000, 13100)):
        s.effect("mist", (x, y, 90), 600, (0.5, 0.36, 0.42))


def plants(s):
    """Dark grass with bluebells, and pale grass where the brood has been. None in the river, on boards or under still water."""

    def mood(x, y):
        pale = region(x, y) * (1 - smooth(5900, 6700, x)) > 0.5
        return kit_ground.Mood(ash=1.0 if pale else 0.0, wine=0.0, murk=0.0 if pale else 1.0, accents=("nightshade",) if pale else ("ghost",), tone=0.5 if pale else 0.68, lush=openwood.patches(x + AT[0], y + AT[1]))

    def lush(x, y):
        d = dry(x, y)
        return d if d < 200 else min(d, 200 + max(0.0, walk(x, y)))

    def height(x, y):
        if dry(x, y) > 60 and not openwood.mine("redford", x, y) or water(x, y) < 25 and dry(x, y) > 0 or edge(x, y) < 20 and dry(x, y) > 20 or any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in s.puddles):
            return None
        return ground(x, y)

    kit_ground.strew(s, 53, (-4200, -1200, 8300, 16200), lush, height, mood, step=27.0, reach=700.0, camps=openwood.camps("redford"), finds=s.finds)


def build():
    import kit_wilds  # here, because it reads this file too
    random.seed(78)
    s = Stage()
    planter = Planter(s, 11)
    land(s)
    openwood.walls(s, "redford")
    bank(s, planter)
    for place in (ledge, swamp, ford, village, bridge, shore, passage, circle, rise, crossings):
        place(s, planter)
    # Watchfires, chests and the shrine are placed by the game: nothing grows through them
    planter.taken += [(x, y, 140) for x, y in ((1700, 300), (2600, 8900), (5400, 14700), (300, 2600), (3200, 10500), (900, 6700), *CHESTS)]
    openwood.solid(s, "redford")
    trees(s, planter)
    growth(s, planter)
    mist(s)
    kit_wilds.thin_lights(s, CLEARINGS + openwood.floors("redford"))
    kit_ground.hang(s)
    plants(s)
    kit_wilds.give_way(s, "redford")
    openwood.lift(s, "redford")
    return s
