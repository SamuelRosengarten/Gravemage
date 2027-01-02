"""The Gallows Gate, the third area of the game, composed by hand for the game camera. Plain Python, no bpy.

One walk up and to the right: from the stone circle onto the hill of gallows, along the lane of crows, through the camp of the
army that came, past the outer wall with its ditch and its breach, over the drawbridge and into the barbican, where the
Gatekeeper hangs in the chains of his own portcullis. Behind him lies the Red Courtyard. Below the wall, on the camera's side,
lies the open field of the siege, see openwood.py: its trenches, its dead, and a tower that never got to the wall. As in blackwood.py and redford.py
the walkable ground is a union of simple shapes at Z = 0. The hill falls away up the screen as well, so that the camera sees
all who hang there from head to foot. The ground dives into the DITCH, and the drawbridge is a WAY over it.
"""

import functools
import math
import random

import blackwood as wood
import built_camp
import built_parts as built
import kit
import openwood
import kit_forest as forest
import kit_ground
import kit_river as river
import kit_siege as siege
import kit_wonders as wonders
import redford as ford
import rpg_mesh as shapes
import sleepers
from blackwood import CRIMSON, LAMP, MOON, VIEW_SLOPE, blood, moon, smooth, wobble
from courtyard import MAGENTA, Stage, window
from kit_siege import CAME, HELD

# Surfaces that the earlier areas do not have
MATERIALS = {
    "steps": ["BoulderOld", *built_camp.STEPS],
    "painted": {"rutted_mud": (0.85, 1.2, 0.0), "rusted_iron": (0.9, 1.2, 0.0), "scorched_wood": (1.0, 1.3, 0.5)},
    "cutout": {"banner_cloth": 0.0},
    "plain": {},
}

CAMERA = dict(wood.CAMERA)
TORCH, EMBER = (1.0, 0.42, 0.1), (1.0, 0.2, 0.06)
FLAME = wood.FLAME

ROOMS = {
    "arrival": ("path", 235, [(0, -300), (40, 350), (230, 1150)]),
    "hill": ("room", -420, 950, 1000, 3050, 340),
    "lane": ("path", 215, [(560, 2880), (900, 3400), (1420, 3900)]),
    "camp": ("room", 1000, 3750, 2400, 6050, 340),
    "road": ("path", 215, [(1900, 5850), (2130, 6350), (2050, 6950)]),
    "moat": ("room", 1350, 6800, 2600, 8900, 320),
    "approach": ("path", 200, [(2150, 8700), (2450, 9200), (2600, 9620)]),
    "barbican": ("room", 2050, 10250, 3450, 12300, 150),
    "gate": ("path", 160, [(3300, 11300), (4250, 11300)]),
}
WAYS = {"drawbridge": ("path", 150, [(2600, 9600), (2650, 10400)])}
# Where the wagons rolled
TRACK = [(0, -900), (40, 350), (230, 1150), (330, 1800), (430, 2500), (640, 3030), (900, 3400), (1420, 3900), (1640, 4500), (1620, 5350), (1900, 5900), (2130, 6350), (2050, 6950), (1930, 7700), (2000, 8450), (2450, 9200), (2600, 9640)]
DITCH_HALF, DITCH_Z, WATER_Z = 130, -165, -122
DITCH = [(2830, 5750), (2830, 9250), (2800, 9700), (2560, 9990), (1700, 10060), (400, 9900)]
WALL_X, WALL_HIGH, BREACH = 3050, 520, (7560, 8180)
# What was dug into the field: two trenches and the long grave, as (depth, shape)
TRENCHES = [[(-650, 3950), (-420, 4350), (-560, 4800), (-330, 5150)], [(-300, 6150), (-80, 6500), (-260, 6950), (-40, 7300)]]
GRAVE = (-1120, 5900, -560, 6650)
PITS = [(-85, ("path", 72, line)) for line in TRENCHES] + [(-105, ("room", *GRAVE, 130))]
GATE_X, GATE_Y = 3560, 11300
BOSS_AT = (3230, GATE_Y)
AT = openwood.AT["gallowsgate"]
LANDMARKS = [(wonders.lost_tower, -650, 8250, 520), (wonders.long_grave, -840, 6275, 0), (wonders.sunlit_banners, -900, 2700, 520)]

EARTH, OVER = ford._boxed(ROOMS.values()), ford._boxed(WAYS.values())


@functools.lru_cache(maxsize=None)
def dry(x, y):
    """Distance to the walkable earth, negative on it. Between walls its edge is straight."""
    return ford._nearest(x, y, EARTH) + (26 - 18 * smooth(10000, 10300, y)) * wobble(x, y)


@functools.lru_cache(maxsize=None)
def edge(x, y):
    """Distance to all walkable ground, with the boards over the ditch."""
    return min(dry(x, y), ford._nearest(x, y, OVER) + 6 * wobble(x, y))


def outward(x, y, field=None):
    field = field or dry
    dx, dy = field(x + 20, y) - field(x - 20, y), field(x, y + 20) - field(x, y - 20)
    size = math.hypot(dx, dy) or 1.0
    return dx / size, dy / size


def ditch(x, y):
    """Distance to the edge of the ditch, negative in it. Under the breach it is full of stones."""
    full = 210 * math.exp(-((y - sum(BREACH) / 2) / 330) ** 4) if x > 2400 else 0.0
    return wood._line(x, y, DITCH) - DITCH_HALF + full + 16 * wobble(x * 1.3, y * 1.3)


def pit(x, y):
    """Distance to the nearest pit, negative in it."""
    return min(wood._room(x, y, shape) for _, shape in PITS) + 12 * wobble(x * 1.4, y * 1.4 + 70)


def walk(x, y):
    return openwood.walk(x + AT[0], y + AT[1])


@functools.lru_cache(maxsize=None)
def firm(x, y):
    """Distance to all walkable earth, with the open field and the land of the neighbours."""
    X, Y = x + AT[0], y + AT[1]
    return min(dry(x, y), openwood.wild(X, Y), *(openwood.near(name, X, Y) for name in openwood.AT if name != "gallowsgate"))


@functools.lru_cache(maxsize=None)
def ground(x, y):
    if dry(x, y) <= 0:
        return 0.0
    d = firm(x, y)
    if d <= 0:
        return openwood.under("gallowsgate", x, y)
    hole = pit(x, y)
    if hole < 130:
        return min(z * smooth(45, -45, wood._room(x, y, shape) + 12 * wobble(x * 1.4, y * 1.4 + 70)) for z, shape in PITS)
    gx, gy = outward(x, y, firm)
    hill = 0.9 * gx - 0.43 * gy
    camp, yard = smooth(3300, 4300, y), smooth(10120, 10300, y) * smooth(12800, 12450, y)
    if hill > 0:
        h = -(430 - 330 * camp) * math.tanh(d * 0.23 * hill / 430) + 62 * (1 - 0.7 * camp) * smooth(120, 700, d) * wobble(x * 0.45 + 70, y * 0.45)
    else:
        h = 760 * math.tanh(d * 0.62 * hill / 760)
        h += (max(-320.0, -3.2 * max(0.0, d - 60)) - h) * yard
    h += min(1, d / 260) * 18 * wobble(x * 1.7 + 90, y * 1.7)
    if x > WALL_X - 60 and y > 6000:
        h = 0.0
    h += (DITCH_Z - h) * smooth(70, -50, ditch(x, y))
    h = max(h, -1.7 * d) if h < 0 and not yard else h
    return min(h, 0.0) if edge(x, y) < 30 else h


def hides(x, y, top, half=30, low=0.0):
    """As in blackwood.py: whether something would stand between the camera and walkable ground."""
    if top <= 25:
        return False
    a, b = max(0.0, low) * VIEW_SLOPE * 0.8, top * VIEW_SLOPE
    if edge(x, y) > math.hypot(b, half) + 110:
        return False
    steps = max(2, int((b - a) / 45))
    return any(edge(x + a + (b - a) * i / steps, y + side) < -55 for i in range(steps + 1) for side in (-half, 0, half))


def across(x, y, depth=70):
    """Closes the way at this place, from one side of the screen's height to the other."""
    ends = []
    for sign in (-1, 1):
        r = 0
        while edge(x + sign * r, y) < 30:
            r += 10
        ends.append(x + sign * r)
    return [ends[0], y - depth / 2, ends[1], y + depth / 2]


def _fight(room, way_in, way_out, gates, waves):
    _, x0, y0, x1, y1, _ = ROOMS[room]
    return {"trigger": [x0, y0 + 330, x1, y1 - 200], "court": [x0, y0, x1, y1], "barriers": [across(*way_in), across(*way_out)], "gates": [c for g in gates for c in g], "waves": waves}


# FRPGStageLook in Source/RPG/World/RPGStage.h explains the values.
LOOK = {"Exposure": 0.72, "Fill": 1.4, "Moon": 5.4, "MoonPitch": -47, "MoonYaw": 128, "MoonColor": [0.5, 0.69, 1.0], "Sky": 5.0,
        "Haze": 0.009, "HazeColor": [0.018, 0.024, 0.044], "MoonShafts": 3.2, "LightShafts": 5.0, "Lamps": 1.9,
        "Bloom": 1.6, "LensFlare": 0.12, "Vignette": 0.55, "Halos": 1.3, "Motes": 1.5, "MoteColor": [1.0, 0.5, 0.2],
        # A storm that never breaks: ash and sparks fly across the screen, and the hill drips
        "Wind": [20.0, 62.0, 0.0], "Crows": 2.0, "Sparks": 1.5, "Moths": 0.4,
        "Life": [{"Kind": "Ash", "Count": 44, "Opacity": 0.8}, {"Kind": "Mist", "Count": 16}, {"Kind": "Leaves", "Count": 14, "Color": [0.8, 0.6, 0.45]},
                 {"Kind": "Drips", "Count": 6, "Blood": True, "Area": [-1500, -900, 4000, 3900]}, {"Kind": "Drips", "Count": 3, "Blood": True, "Area": [1500, 6200, 4500, 13000]}],
        **openwood.CALM, "MoonColor": [1.0, 0.57, 0.29], "CanopySize": 1000.0, "CanopyOpen": 0.4, "Exposure": 0.5, "Fill": 0.38, "Sky": 2.8}

ENCOUNTER = {
    "start": [10, -120],
    "fights": [
        # The hill: 21, level 5. The crows come from above, and the first two hangmen teach what a noose does.
        _fight("hill", (200, 915), (700, 3090), [(790, 1260), (850, 2420), (640, 2860), (-290, 2150), (-240, 1330), (60, 2850)], [
            wood._wave("Some of them have been cut down. They are looking for who did it.", 4, Straggler=5, CrowSwarm=2),
            wood._wave("The dogs of the camp have learned to eat here.", 5, CarrionHound=5, Straggler=2),
            wood._wave("The hangmen still have rope.", 5, Hangman=2, Oathbroken=3, CrowSwarm=2),
        ]),
        # The siege camp: 25, level 5 to 6.
        _fight("camp", (1290, 3705), (1990, 6095), [(2290, 4260), (2240, 5330), (1960, 5900), (1150, 5500), (1150, 4300), (2050, 3930)], [
            wood._wave("Nobody told this army that the siege is over.", 5, Oathbroken=4, GraveArcher=4),
            wood._wave("Something has gnawed through its chain.", 6, CarrionHound=5, Hangman=2, Straggler=1),
            wood._wave("A veteran counts his men. You are one too many.", 6, OathVeteran=1, Oathbroken=3, GraveArcher=2, CrowSwarm=3),
        ]),
        # Under the breach: 28, level 6 to 7. Both armies.
        _fight("moat", (2060, 6765), (2330, 8965), [(2340, 7860), (2440, 8660), (2440, 7120), (1480, 8500), (1480, 7200), (1900, 8760)], [
            wood._wave("Arrows from the wall. The dead up there have not been relieved.", 6, GraveArcher=4, Oathbroken=4),
            wood._wave("The stones in the breach are moving.", 7, CarrionHound=4, CrowSwarm=3, Hangman=2),
            wood._wave("Those who came and those who held march together now.", 6, OathVeteran=2, Oathbroken=4, GraveArcher=3, Hangman=2),
        ]),
    ],
    "boss": {"enemy": "Gatekeeper", "at": list(BOSS_AT), "trigger": [2150, 10800, 3400, 12000], "court": [2050, 10250, 3450, 12300], "hides": "ChainedKeeper"},
    "exit": [3860, 11130, 4170, 11470],
}


def _floors():
    result = []
    for room in (*ROOMS.values(), *WAYS.values()):
        if room[0] == "room":
            result += [room[1] - 40, room[2] - 40, room[3] + 40, room[4] + 40]
        else:
            r = room[1] + 40
            for a, b in zip(room[2], room[2][1:]):
                result += [min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r]
    return result


CLEARINGS = [_floors()[i:i + 4] for i in range(0, len(_floors()), 4)]


def __getattr__(name):
    """FLOORS are the clearings and the open field around them, made when asked for."""
    if name == "FLOORS":
        return CLEARINGS + openwood.floors("gallowsgate")
    raise AttributeError(name)


# The ground

CHESTS = [(-1900, 8300), (-2350, 3700)]  # Those of the open field, see the file of the world
MUD = [(1650, 4650, 210), (2060, 4300, 190), (1560, 5600, 200), (2260, 5350, 230), (2300, 7850, 260), (1700, 7300, 180), (1800, 8350, 200), (260, 1700, 150), (620, 2250, 170)]


@functools.lru_cache(maxsize=None)
def tracks(x, y):
    """Distance to the mud, negative in it: two ruts that flow together where it was soft, and the places where many stood."""
    if y > 9750:
        return 400.0
    off, soft = wood._line(x, y, TRACK), wobble(x * 2.1, y * 2.1)
    ruts = abs(off - 74) - 27 - 15 * soft
    both = off - 96 - 20 * soft + 190 * smooth(-0.25, 0.35, wobble(x * 0.5 + 31, y * 0.5))
    stood = min(math.hypot(x - a, y - b) - r for a, b, r in MUD) + 48 * soft
    return max(min(ruts, both, stood) + 11 * wobble(x * 7, y * 7), edge(x, y) + 30)


def paving(x, y):
    """Distance to the flagstones of the barbican, of which the edge has been broken up."""
    if y < 9900 or x > 4780:
        return 400.0
    if x > 4260:
        return abs(y - GATE_Y) - 300
    worn = 60 + 70 * wobble(x * 1.9, y * 1.9) if x < 3330 else -30
    return max(dry(x, y) + worn, 390 - math.hypot((x - 2350) * 0.9, y - 11850) + 60 * wobble(x * 2.3, y * 2.3) + 16 * wobble(x * 7, y * 7))


def land(s):
    parts, step = {}, 80

    def part(x, y, name):
        key = f"{name}{int((x + 6000) // 3200)}{int((y + 6000) // 3200)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    def tone(x, y):
        d = dry(x, y)
        v = 0.72 + 0.28 * min(1.0, max(0.0, -d) / 200) if d < 0 else 0.66 - 0.24 * min(1.0, d / 500)
        w = wobble(x * 0.6, y * 0.6)
        v = openwood.shade("gallowsgate", x, y, v) * (0.92 + 0.08 * w)
        return (v, v * (0.96 + 0.03 * w), v)

    @functools.lru_cache(maxsize=None)
    def corner(i, j):
        """Beside the ditch and the drop, corners are moved onto the edge, so that the bank follows it instead of the grid."""
        x, y = i * step, j * step
        d = dry(x, y)
        if abs(d) < 38 and (ditch(x, y) < 300 or (x < 2300 and y > 10100)):
            gx, gy = outward(x, y)
            return x - gx * (d + 1), y - gy * (d + 1), 0.0
        return x, y, ground(x, y)

    uv = lambda p, size: (p[1] / size, -p[0] / size)
    rock = openwood.Rock("gallowsgate", ground, step)
    for i in range(-48, 66):
        for j in range(-28, 182):
            x, y = i * step, j * step
            middle, behind = dry(x + 40, y + 40), x > 3720 and y > 6000 and walk(x + 40, y + 40) > 260
            if firm(x + 40, y + 40) > (700 if x < spine(y) else 2900) or (middle > 0 and not openwood.mine("gallowsgate", x, y, 260)) or (behind and not (abs(y - 7870) < 800 and x < 4700) and not (abs(y - GATE_Y) < 420) and y < 12500):
                continue
            quad = [corner(*c) for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if middle > 60 and ditch(x, y) > 120 and pit(x, y) > 130 and rock.lay(part(x, y, "Ground"), i, j, tone):
                continue
            steep = max(q[2] for q in quad) - min(q[2] for q in quad) > step * 0.85
            material = "cliff_rock" if steep else "forest_floor"
            if material == "forest_floor":
                openwood.earth(part(x, y, "Ground"), "gallowsgate", quad, tone)
                continue
            # On a steep face the painting hangs down it instead of being stretched
            side = 0 if abs(quad[1][2] - quad[0][2]) + abs(quad[2][2] - quad[3][2]) < abs(quad[3][2] - quad[0][2]) + abs(quad[2][2] - quad[1][2]) else 1
            lie = (lambda q, size: (q[side] / size, q[2] / size)) if steep else uv
            part(x, y, "Ground").face(quad, [lie(q, kit.TILE[material]) for q in quad], material, [tone(q[0], q[1]) for q in quad], True)

    def overlay(name, material, field, step, z, rows, columns):
        for i in rows:
            for j in columns:
                x, y = i * step, j * step
                corners = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]
                values = [field(*c) for c in corners]
                if min(values) < 0:
                    shape = [(q[0], q[1], z) for q in wood._clip(corners, values)]
                    if len(shape) > 2:
                        part(x, y, name).face(shape, [uv(q, kit.TILE[material]) for q in shape], material, [tone(q[0], q[1]) for q in shape])

    overlay("Tracks", "rutted_mud", tracks, 32, 1.3, range(-21, 86), range(-18, 308))
    overlay("Paving", "floor_flagstone", paving, 60, 1.3, range(33, 80), range(168, 208))

    for i in range(0, 15):
        for j in range(22, 46):
            x, y, size = i * 220, j * 220, 220
            if ditch(x + 110, y + 110) > 130 or min(ground(x + a, y + b) for a in (0, 110, 220) for b in (0, 110, 220)) > WATER_Z:
                continue
            quad = [(x, y, WATER_Z), (x + size, y, WATER_Z), (x + size, y + size, WATER_Z), (x, y + size, WATER_Z)]
            part(x, y, "Moat").face(quad, [(q[1] / 560, -q[0] / 560) for q in quad], "blood_water")


def spine(y):
    """Roughly where the way runs."""
    line = [(-900, 0), (350, 40), (1150, 250), (2900, 400), (3900, 1420), (5900, 1750), (6900, 2000), (8800, 2050), (9700, 2600), (10400, 2750), (14000, 2750)]
    y = min(13999, max(-900, y))
    (a, p), (b, q) = next(pair for pair in zip(line, line[1:]) if pair[0][0] <= y <= pair[1][0])
    return p + (q - p) * (y - a) / (b - a)


# Filling in

class Planter(wood.Planter):
    """The rules of the Blackwood on the ground of the gate."""

    def put(self, prop, x, y, radius, yaw=0.0, scale=1.0, sink=0.0, tall=None, half=30, low=0.0):
        z = ground(x, y) - sink
        if not self.free(x, y, radius) or (tall and hides(x, y, z + tall * scale, half * scale, z + low * scale)):
            return False
        if tall and tall >= 450 and self.crowded(x, y):
            return False
        self.taken.append((x, y, radius))
        self.s.put(prop, (x, y, z), yaw, scale)
        return True


def stand(s, planter, prop, x, y, yaw=0.0, scale=1.0, radius=60, block=0, z=None):
    """A prop with its place reserved. block is half the side of the wall around it, or its two halves."""
    s.put(prop, (x, y, ground(x, y) if z is None else z), yaw, scale)
    planter.taken.append((x, y, radius))
    if block:
        a, b = block if isinstance(block, tuple) else (block, block)
        s.block(x - a, x + a, y - b, y + b)


def torch(s, planter, x, y, candelas=20, shadows=True, size=92):
    z = ground(x, y)
    s.put(siege.torch(), (x, y, z), (x + y) % 90)
    s.effect("flame", (x - 4, y, z + 146), size, FLAME)
    s.light((x - 32, y, z + 205), TORCH, candelas, 950, 0.24, shadows)
    planter.taken.append((x, y, 34))
    if edge(x, y) < 0:
        s.block(x - 18, x + 18, y - 18, y + 18)


def lamp_post(s, planter, x, y, yaw=0.0, kind=1, shadows=False):
    a, z = math.radians(yaw), ground(x, y)
    s.put(forest.lantern_post(kind), (x, y, z), yaw)
    s.light((x - 58 * math.cos(a) - 14, y - 58 * math.sin(a), z + 160), LAMP, 10, 680, 0.12, shadows)
    planter.taken.append((x, y, 40))
    if edge(x, y) < 0:
        s.block(x - 18, x + 18, y - 18, y + 18)


def growth(s, planter):
    """Rocks, brambles and bushes along the edge, pines and dead trees where the army has left any, and gallows down the whole hill."""
    rng = planter.rng
    rocks, timber = [forest.boulder(1, 78), forest.boulder(2, 55)], [forest.stump(1), forest.stump(3)]
    bushes, shrubs, briar = openwood.soft()[:2], openwood.soft()[2:], [forest.brambles(1), forest.brambles(2, 260, 135)]
    points, volley = [siege.stakes(2), siege.stakes(4, 190)], [siege.arrows(1), siege.arrows(2, 6, 60)]
    for _ in range(15000):
        y = rng.uniform(-1500, 13000)
        x = spine(y) + rng.uniform(-1000, 2600)
        d = edge(x, y)
        if not 24 < d < 1500 or (d > 260 and walk(x, y) < 20) or not openwood.mine("gallowsgate", x, y) or rng.random() < d / 1900 or (x > WALL_X - 190 and 6000 < y < 12440) or ditch(x, y) < 45 or (x > 1900 and 10150 < y < 12440):
            continue
        dice, open_hill = rng.random(), y < 3600
        if dice < 0.25:
            planter.put(rng.choice(rocks), x, y, 64, rng.uniform(0, 360), rng.uniform(0.6, 1.25), 8, 80, 60)
        elif dice < 0.31:
            planter.put(rng.choice(timber), x, y, 72, rng.uniform(0, 360), rng.uniform(0.8, 1.15), 2, 60, 40)
        elif dice < 0.5:
            planter.put(rng.choice(briar), x, y, 96, rng.uniform(0, 360), rng.uniform(0.75, 1.15), 0, 110, 60)
        elif dice < 0.64:
            planter.put(rng.choice(bushes), x, y, 80, rng.uniform(-22, 22), rng.uniform(0.7, 1.15), 6, 95, 80)
        elif dice < 0.72 and not open_hill:
            planter.put(rng.choice(points), x, y, 120, rng.uniform(-24, 24), rng.uniform(0.85, 1.05), 0, 140, 110)
        elif dice < 0.77:
            planter.put(rng.choice(volley), x, y, 60, rng.uniform(-20, 20), 1, 0, 50, 60)
        else:
            planter.put(rng.choice(shrubs), x, y, 42, rng.uniform(-22, 22), rng.uniform(0.7, 1.25), 0, 45, 30)
    bare, pines = [forest.bare_tree(3, 560), forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)], [kit.pine(11, 640), kit.pine(12, 780)]
    for _ in range(5000):
        y = rng.uniform(-1900, 13600)
        x = spine(y) + rng.uniform(-900, 3000)
        d = edge(x, y)
        if not 150 < d < 2700 or walk(x, y) < 120 or not openwood.mine("gallowsgate", x, y) or (x > 1900 and 5900 < y < 12600) or ditch(x, y) < 90 or rng.random() > (0.2 if y < 3500 else 0.34):
            continue
        if d > 900 and rng.random() < 0.6:
            planter.put(rng.choice(pines), x, y, 130, rng.uniform(0, 360), rng.uniform(0.8, 1.15), tall=780, half=130)
        elif rng.random() < 0.3:
            planter.put(rng.choice(bare), x, y, 150, rng.uniform(0, 360), rng.uniform(0.75, 1.1), tall=560, half=120, low=200)


# The places, one after another

def arrival(s, planter):
    put = functools.partial(stand, s, planter)
    # The last stones of the circle, and the way back is shut
    put(river.menhir(4, 380), 330, -430, -6, radius=100)
    put(river.menhir(3, 400), 370, -60, 6, radius=100)
    put(river.broken_stone(1), 290, 210, 10, radius=80)
    put(river.fallen_stone(1), -60, -650, 0, 0.9, radius=170)
    put(forest.barricade(2), 130, -590, 84, radius=90)
    put(siege.gallows_arm(1), 330, 480, -6, radius=100)
    put(siege.gallows_arm(3), 420, 790, 8, radius=100)
    put(siege.gallows_arm(2, far=True), 760, 120, 20, radius=100)
    put(siege.gallows_line(1), 1050, 420, 12, radius=330)
    put(siege.gallows_line(2), 1250, -520, -14, radius=330)
    put(siege.gallows_triple(3, far=True), 900, -900, 20, radius=250)
    put(forest.signpost(), 240, 640, radius=40, block=16)
    put(kit.gibbet(), 270, 980, 20, radius=70)
    for x, y, yaw, kind in ((60, 260, 60, 1), (-60, 720, 200, 3)):
        put(forest.corpse(kind), x, y, yaw)
    put(siege.arrows(1), 120, 560, 0, radius=20)
    lamp_post(s, planter, 262, 60, 0, 1, True)
    torch(s, planter, 395, 1020, 22)
    moon(s, 120, 250, 22)
    moon(s, 1000, 200, 30, 1400, 420)
    blood(s, [(60, 270, 230), (-60, 730, 220), (330, 560, 260), (180, 900, 170), (100, 1010, 150)])


def hill(s, planter):
    put = functools.partial(stand, s, planter)
    put(siege.scaffold(), 1120, 1530, 0, radius=290)
    s.block(975, 1260, 1250, 1830)
    s.block(860, 975, 1290, 1440)
    put(siege.gallows_mast(1), 1130, 2130, 0, radius=200)
    put(siege.gallows_triple(1), 1290, 2680, 14, radius=250)
    put(siege.gallows_arm(3), 1060, 1120, 4, radius=90)
    put(siege.gallows_arm(1), 1040, 2390, -8, radius=90)
    # And behind them all the others, down the slope and into the mist
    rows = ((1680, 1120, 0, 1), (1640, 2050, 1, 2), (1720, 3080, 0, 2), (2180, 700, 1, 3), (2120, 1560, 0, 3), (2230, 2480, 2, 1), (2650, 1050, 0, 1), (2700, 2050, 0, 2), (2620, 2980, 1, 2),
            (3150, 1500, 0, 3), (3180, 2560, 0, 1), (3600, 2050, 0, 2), (1780, 300, 0, 3), (2600, -50, 0, 2), (2250, 3600, 0, 1))
    for i, (x, y, kind, seed) in enumerate(rows):
        prop = siege.gallows_line(seed) if kind == 0 else siege.gallows_triple(2 + seed % 2, far=True) if kind == 1 else siege.gallows_mast(2, far=True)
        put(prop, x, y, (i * 37 % 46) - 23, 0.95 + 0.05 * (i % 4), radius=330 if kind == 0 else 230)
    for x, y, yaw in ((1420, 1900, 10), (1400, 2350, -16), (1500, 1400, 24)):
        put(kit.wheel(), x, y, yaw, radius=90)
    for i, (x, y) in enumerate(((1880, 1700), (1480, 3000), (1950, 2200), (2380, 1250))):
        put(siege.gallows_arm(2, far=True), x, y, i * 29 - 40, 1.05, radius=110)
    # In the court
    put(kit.gibbet(), 905, 2640, 170, radius=70, block=22)
    put(forest.body_heap(1), 830, 1980, 20, radius=120, block=66)
    put(forest.body_heap(2), 780, 2900, 200, radius=120, block=66)
    put(forest.impaled(1), 880, 1190, 10, radius=45, block=14)
    for i, (x, y, yaw) in enumerate(((-260, 1560, 84), (-290, 1720, 96), (-270, 1890, 78), (-130, 1640, 92), (-120, 1810, 100))):
        put(forest.cairn(1 + i % 2), x, y, yaw, radius=80, block=34)
    put(siege.litter(1), 420, 1480, 30, radius=40)
    put(siege.litter(2), 80, 2450, 200, radius=40)
    put(siege.arrows(2, 6, 60), 560, 2560, 0, radius=20)
    for x, y, yaw, kind in ((560, 1330, 100, 0), (250, 2030, 30, 2), (640, 2450, 250, 1), (-180, 2260, 300, 3)):
        put(forest.corpse(kind), x, y, yaw)
    put(forest.barricade(1), -480, 1300, 80, 0.8, radius=95)
    put(forest.barricade(2), -500, 2350, 98, 0.8, radius=95)
    torch(s, planter, 935, 1900, 26)
    torch(s, planter, 950, 1260, 22)
    torch(s, planter, 900, 2780, 24)
    torch(s, planter, -330, 2560, 15, False)
    for x, y in ((1830, 1330), (1900, 2760), (2450, 1800)):
        torch(s, planter, x, y, 34, False, 130)
    moon(s, 350, 1500, 24, 1150)
    moon(s, 300, 2500, 24, 1150)
    moon(s, 1950, 1950, 52, 1900, 560)
    blood(s, [(560, 1340, 240), (250, 2040, 230), (640, 2460, 230), (-180, 2270, 210), (830, 1900, 340), (770, 2850, 320), (890, 1640, 330), (900, 1450, 240), (980, 2130, 380), (400, 1700, 160), (180, 1250, 160)])


def lane(s, planter):
    put = functools.partial(stand, s, planter)
    put(siege.gallows_arm(2), 1000, 3070, -12, radius=90)
    put(siege.gallows_arm(1), 1190, 3330, -6, radius=90)
    put(siege.gallows_arm(3), 1420, 3560, -14, radius=90)
    put(kit.wheel(), 1200, 3080, -18, radius=90)
    put(siege.cage(1), 1560, 3420, 0, radius=60, z=330)
    siege.beam(post := kit.Part("CagePost"), (0, 0, -30), (0, 0, 350), 24)
    siege.beam(post, (0, -130, 334), (0, 26, 334), 18)
    siege.beam(post, (0, -4, 240), (0, -80, 326), 13)
    put(post, 1575, 3540, 0, radius=50, z=0)
    for i, (x, y) in enumerate(((590, 3330), (1010, 3800))):
        put(kit.spike(1 + i), x, y, i * 30 - 10, 0.75, radius=30)
    put(forest.corpse(3), 860, 3330, 130)
    put(forest.corpse(1), 1270, 3770, 20)
    put(siege.wagon(3, "open"), 1560, 3290, 42, radius=200)
    lamp_post(s, planter, 1130, 3240, 20, 1)
    torch(s, planter, 1500, 3690, 22)
    moon(s, 950, 3350, 22, 950)
    blood(s, [(860, 3340, 220), (1270, 3780, 220), (1040, 3130, 260), (1130, 3500, 190), (720, 3080, 170)])


def camp(s, planter):
    put = functools.partial(stand, s, planter)
    put(siege.trebuchet(), 2730, 4220, -8, radius=330)
    put(siege.siege_tower(), 2590, 5330, -6, radius=240)
    s.block(2400, 2760, 5150, 5510)
    for x, y, z, size in siege.TOWER["flames"]:
        s.effect("flame", (2590 + x, 5330 + y, z), size, FLAME)
    for z, size in ((560, 420), (380, 300)):
        s.effect("smoke", (2640, 5350, z), size, (0.34, 0.27, 0.27))
    s.light((2380, 5320, 330), TORCH, 62, 1500, 0.3, True)
    s.light((2500, 5330, 620), EMBER, 40, 1500, 0.2)
    put(forest.tent(1, "torn"), 2530, 4700, -14, 1.05, radius=210)
    put(forest.tent(2, "burnt"), 2560, 5760, 16, radius=200)
    s.light((2590, 4690, 75), LAMP, 9, 420, 0.2)
    s.put(kit.candles(2), (2585, 4690, 0), 20, 1.6)
    put(siege.wagon(1), 2370, 3900, 18, radius=190)
    s.block(2260, 2460, 3750, 4060)
    put(siege.wagon(2, "open"), 2250, 5930, -32, radius=180)
    s.block(2160, 2360, 5800, 6060)
    put(siege.catapult(2, "loaded"), 1960, 4130, 24, radius=190, block=(170, 110))
    put(siege.shot_pile(), 2130, 4390, 10, radius=110, block=80)
    put(siege.stocks(1), 2330, 4960, 5, radius=170, block=(60, 165))
    put(siege.pillory(1), 2280, 4480, -10, radius=70, block=(40, 76))
    put(siege.pillory(2), 2190, 5580, 14, radius=70, block=(40, 76))
    # A fire at which nobody sits any more, and another that has burnt down
    wood.fire(s, 1690, 4760, forest.campfire(), 150, 40)
    planter.taken.append((1690, 4760, 90))
    put(forest.campfire(False), 1330, 5650, 0, radius=80, block=46)
    s.effect("flame", (1326, 5650, 14), 90, FLAME)
    s.light((1305, 5650, 90), TORCH, 13, 700, 0.3)
    put(siege.catapult(3, "broken"), 1420, 4010, 200, 0.8, radius=150, block=(120, 90))
    for x, y, army, seed in ((2440, 4480, CAME, 1), (2430, 5090, CAME, 2), (2300, 3720, CAME, 3), (1880, 3800, CAME, 2), (2120, 5790, CAME, 1)):
        put(siege.banner_pole(seed, army), x, y, (x + y) % 20 - 10, radius=45, block=14 if edge(x, y) < 0 else 0)
    for x, y, yaw in ((1500, 4580, 20), (2210, 4700, 48), (1180, 5150, 8), (1760, 5730, 30)):
        put(kit.crate(), x, y, yaw, radius=55, block=42)
    for x, y in ((1520, 4690), (2240, 4790), (1130, 5050), (1840, 5810), (2010, 5650)):
        put(kit.barrel(), x, y, (x + y) % 90, radius=45, block=36)
    put(siege.litter(3), 1850, 5150, 80, radius=40)
    put(siege.litter(1), 1420, 4300, 10, radius=40)
    put(siege.litter(2), 1500, 5300, 140, radius=40)
    for x, y, yaw, kind in ((1880, 4560, 30, 1), (1280, 4750, 140, 3), (2050, 5330, 290, 2), (1630, 5480, 80, 0)):
        put(forest.corpse(kind), x, y, yaw)
    put(siege.shot(1), 2080, 5060, 0, 1.15, radius=90, block=52)
    for x, y, yaw, kind in ((935, 4200, 84, 2), (915, 4980, 100, 4), (930, 5650, 80, 2)):
        put(forest.barricade(kind), x, y, yaw, 0.75, radius=95)
    # The rest of the army lies farther up
    for i, (x, y, yaw, state) in enumerate(((3020, 4850, 10, "torn"), (3250, 4380, -18, "fallen"), (3060, 3650, 14, "burnt"), (3420, 5050, -8, "torn"), (3350, 3950, 20, "torn"), (3700, 4600, 6, "burnt"), (2750, 3350, -16, "torn"))):
        put(forest.tent(1 + i % 4, state), x, y, yaw, 1.05, radius=200)
    put(siege.trebuchet(2, True), 3350, 5650, 10, radius=330)
    put(siege.gallows_line(1), 3160, 4070, -10, 0.9, radius=300)
    put(siege.wagon(1), 2960, 5100, -24, radius=180)
    for x, y, army, seed in ((2900, 4520, CAME, 1), (2860, 4980, CAME, 3), (3200, 4700, CAME, 2), (2880, 3850, CAME, 2)):
        put(siege.banner_pole(seed, army), x, y, 0, radius=50)
    for x, y in ((2960, 4700), (3180, 5250), (2950, 3520)):
        put(forest.campfire(False), x, y, 0, radius=80)
        s.effect("flame", (x - 4, y, ground(x, y) + 14), 150, FLAME)
        s.light((x - 25, y, ground(x, y) + 120), TORCH, 40, 1200, 0.25)
    moon(s, 1450, 4300, 24, 1150)
    moon(s, 1450, 5350, 24, 1150)
    moon(s, 3000, 4600, 46, 1700, 560)
    blood(s, [(1880, 4570, 230), (1280, 4760, 230), (2050, 5340, 240), (1630, 5490, 220), (2230, 4480, 240), (2270, 4960, 340), (2140, 5580, 220), (1700, 5050, 150), (1930, 4330, 190), (1450, 4950, 160)])


def road(s, planter):
    put = functools.partial(stand, s, planter)
    put(siege.wagon(1), 2440, 6330, 24, radius=190)
    put(siege.gabion(1, 3), 2390, 6640, -12, radius=140)
    put(siege.banner_pole(3, CAME), 2400, 6110, 4, radius=45)
    put(siege.shot(2), 2000, 6560, 0, 0.9, radius=80, block=42)
    put(forest.corpse(2), 2170, 6420, 30)
    put(siege.arrows(1), 2060, 6280, 0, radius=20)
    put(siege.litter(3), 2120, 6780, 200, 0.9, radius=40)
    torch(s, planter, 2350, 6480, 22)
    moon(s, 2050, 6350, 22, 950)
    blood(s, [(2170, 6430, 230), (2050, 6750, 180), (1950, 6150, 160)])


def outer_wall(s, planter):
    """The wall that two thousand men ran against, and the hole that one stone made."""
    put = functools.partial(stand, s, planter)
    w, rng = s.part("OuterWall"), random.Random(21)
    x, (south, north) = WALL_X + 45, BREACH
    # The fire behind the breach has blackened its edges, and below the hanged it has run down the stones
    hung = lambda start: [(abs(y - start), 470, 110, "blood") for y in (6900, 7390, 8480, 8890, 9430) if (y < south) == (start < south)]
    kit.wall(w, (x, 6380), (x, south), WALL_HIGH + 175, 90, -175, crenels=True, ruin=0.34, marks=[(south - 6380, 330, 330, "soot"), *hung(6380)])
    kit.wall(w, (x, 9640), (x, north), WALL_HIGH + 175, 90, -175, crenels=True, ruin=0.4, marks=[(9640 - north, 330, 330, "soot"), *hung(9640)])
    siege.round_wall(w, (x + 70, 6230), 210, 620, 16, lambda a: 0.7 + 0.2 * math.sin(math.radians(a * 2)), -175)
    siege.round_wall(w, (x + 70, 9760), 230, 800, 16, None, -175)
    for y in (6650, 7010, 7330, 8430, 8790, 9180):
        built.drawn(3)
        built.buttress(w, (WALL_X + 12, y, -175), [(100, 116, 250), (70, 102, 130), (42, 88, 60)])
    for y in (6830, 7180, 8610, 8990, 9400):
        siege.slit(w, (WALL_X, y, 250), 0, 84)
    # Stones that hit and stayed
    for y, z, size in ((6760, 190, 46), (7420, 320, 52), (8300, 260, 44), (8690, 130, 50), (9330, 330, 46), (7090, 110, 40)):
        w.add(shapes.rock(size, size, size, int(y), 0.1, 10, 8), "cliff_rock", (WALL_X + 8, y, z), tint=(0.95, 0.94, 1.0))
        for k in range(9):
            a, r = math.tau * k / 9 + rng.uniform(-0.2, 0.2), size * rng.uniform(1.1, 1.5)
            w.add(kit.stone(22, rng.uniform(24, 44), rng.uniform(18, 30), 0.16), "wall_trim", (WALL_X - 2, y + math.cos(a) * r, z + math.sin(a) * r), (math.degrees(a) + rng.uniform(-20, 20), rng.uniform(-14, 14), rng.uniform(-14, 14)))
    b = s.part("Breach")
    middle = (south + north) / 2
    siege.rubble_fan(b, (WALL_X + 60, middle, 0), 560, 700, 150, rng, 150)
    for side, y in ((-1, south), (1, north)):
        for k in range(16):
            z = -60 + k * 34
            b.add(kit.stone(rng.uniform(70, 110), rng.uniform(44, 96), 36, 0.14), "wall_trim", (x + rng.uniform(-16, 16), y - side * rng.uniform(-26, 34) * (1 - z / 700), z), (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-14, 14)))
    # Behind it the outer yard still burns
    kit.wall(b, (4150, middle - 700), (4150, middle + 700), 640, 90, ruin=0.3)
    for dy, far, size in ((-190, 3480, 260), (30, 3700, 320), (230, 3430, 220)):
        s.effect("flame", (far, middle + dy, 20), size, FLAME)
        for k in range(4):
            siege.beam(b, (far + rng.uniform(-30, 60), middle + dy + rng.uniform(-130, 130), -10), (far + rng.uniform(0, 90), middle + dy + rng.uniform(-60, 60), rng.uniform(70, 210)), 24, (1, 1, 1), "scorched_wood")
    s.effect("smoke", (3600, middle, 260), 480, (0.36, 0.25, 0.24))
    s.light((3330, middle, 230), EMBER, 95, 1500, 0.25, True)
    s.put(siege.banner_pole(2, HELD), (3400, middle + 60, 30), 6)
    for y, yaw in ((6720, 4), (7200, -6), (8560, 5), (9080, -4)):
        put(siege.ladder(int(y) // 10 % 4), 2860, y, yaw, 1.14, radius=60, z=-165)
    for y, seed in ((6560, 1), (7100, 2), (8700, 1), (9280, 2)):
        s.put(siege.wall_banner(seed, HELD), (WALL_X - 2, y, 372), 0, 0.94)
    for y, seed in ((6900, 1), (7390, 2), (8480, 2), (8890, 3), (9430, 1)):
        s.put(siege.wall_hanged(seed), (WALL_X - 6, y, WALL_HIGH - 12), 0)
    for y in (6490, 7270, 8370, 9170):
        s.put(kit.lantern(), (WALL_X - 4, y, 205))
        s.light((WALL_X - 52, y, 180), LAMP, 12, 620, 0.15)
    for x0, x1, y0, y1 in ((2590, 2700, south + 120, north - 120),):
        s.block(x0, x1, y0, y1)


def moat(s, planter):
    put = functools.partial(stand, s, planter)
    rng = random.Random(22)
    rows = [siege.stakes(i, 230) for i in range(1, 5)]
    for i in range(14):
        y = 6180 + i * 246
        if not BREACH[0] - 90 < y < BREACH[1] + 90 and y < 9300:
            put(rows[i % 4], 2712 + rng.uniform(-10, 10), y, rng.uniform(-7, 7), rng.uniform(0.94, 1.08), radius=70, z=-34)
    for i, y in enumerate((6420, 6870, 7330, 8420, 8830, 9320)):
        s.put(forest.corpse(i % 4), (2835 + rng.uniform(-30, 30), y, WATER_Z - 5), i * 67, 1.05)
        if i % 2:
            s.put(river.reaching(1 + i % 2), (2800, y + 120, WATER_Z + 75), rng.uniform(-20, 20))
    for y in (7000, 8650):
        s.light((2790, y, -70), CRIMSON, 5, 700)
    # Before the breach they died on top of each other
    put(forest.body_heap(1), 2490, 7620, 30, radius=120, block=66)
    put(forest.body_heap(2), 2500, 8130, 170, radius=120, block=66)
    put(siege.fallen_wall(1), 2470, 7870, 12, 0.85, radius=120, block=(70, 90))
    put(siege.mantlet(1), 2320, 7190, 168, radius=120, block=(60, 110))
    put(siege.mantlet(2), 1880, 8560, -8, radius=120, block=(40, 110))
    put(siege.gabion(2), 2380, 8480, 6, radius=110, block=(50, 92))
    put(siege.gabion(1, 3), 1560, 7020, -10, 0.8, radius=130, block=(44, 118))
    put(siege.shot(1), 1930, 7420, 0, 1.2, radius=90, block=54)
    put(siege.shot(2), 1560, 8080, 40, radius=90, block=46)
    put(siege.shot(3), 2230, 8250, 0, 0.8, radius=70, block=36)
    for x, y, yaw, seed in ((1750, 7100, 0, 1), (2100, 7750, 60, 2), (1650, 7750, 190, 3), (2150, 8700, 120, 1), (1500, 8450, 20, 2)):
        put(siege.litter(seed), x, y, yaw, radius=40)
    for x, y in ((2050, 7050), (1750, 7550), (2250, 7480), (1850, 8100), (2350, 8820), (1480, 7500)):
        put(siege.arrows(1 + int(y) % 3), x, y, rng.uniform(-20, 20), radius=20)
    for x, y, yaw, kind in ((2200, 7320, 40, 0), (1700, 7900, 200, 1), (2020, 8350, 320, 3), (1600, 7350, 100, 2), (2300, 8050, 80, 1)):
        put(forest.corpse(kind), x, y, yaw)
    put(siege.banner_pole(1, CAME), 2470, 7010, 6, radius=45, block=14)
    put(siege.banner_pole(3, CAME), 2380, 7450, -8, 0.92, radius=45, block=14)
    put(siege.banner_pole(2, HELD), 2480, 8330, 4, radius=45, block=14)
    for x, y, yaw, kind in ((1270, 7250, 84, 2), (1260, 7950, 98, 4), (1280, 8560, 80, 2)):
        put(forest.barricade(kind), x, y, yaw, 0.75, radius=95)
    torch(s, planter, 2530, 7330, 24)
    torch(s, planter, 2540, 8640, 24)
    torch(s, planter, 1480, 7800, 14, False)
    moon(s, 1850, 7300, 24, 1150)
    moon(s, 1850, 8300, 24, 1150)
    blood(s, [(2200, 7330, 240), (1700, 7910, 230), (2020, 8360, 230), (1600, 7360, 210), (2300, 8060, 240), (2420, 7640, 340), (2420, 8110, 330), (2050, 7700, 190), (1900, 7200, 160), (1800, 8650, 170)])


def drawbridge(s, planter):
    put = functools.partial(stand, s, planter)
    decks = [river.deck(1, 240, 330, 0.14, False), river.deck(2, 240, 330, 0.3, False), river.deck(3, 240, 330, 0.2, False)]
    for i in range(3):
        s.put(decks[i], (2622 + i * 9, 9790 + 228 * i, 2), (-1.5, 1.0, -0.6)[i])
    chains = s.part("BridgeChains")
    for x in (2455, 2800):
        siege.beam(chains, (x, 9735, -40), (x, 9735, 118), 24)
        siege.beam(chains, (x + 6, 10215, -40), (x + 6, 10215, 120 if x < 2600 else 330), 30)
        siege.chain(chains, (x, 9745, 106), (x + 6, 10200, 112 if x < 2600 else 262), 46, 12, (0.34, 0.27, 0.26))
    put(forest.impaled(2), 2870, 9440, -10, radius=45)
    put(forest.impaled(3), 2740, 9230, 14, radius=45)
    put(siege.banner_pole(2, HELD), 2690, 9060, 0, radius=45)
    put(forest.corpse(0), 2420, 9170, 40)
    put(siege.arrows(2), 2540, 9450, 0, radius=20)
    for x, y, yaw in ((2280, 9230, 74), (2400, 9660, 84)):
        put(forest.barricade(2), x - 90, y, yaw, 0.7, radius=90)
    s.put(forest.corpse(2), (2420, 10020, WATER_Z - 5), 70)
    s.put(river.reaching(2), (2880, 9900, WATER_Z + 75), 10)
    torch(s, planter, 2760, 9580, 22)
    s.light((2450, 10000, -60), CRIMSON, 4, 700)
    moon(s, 2450, 9400, 22, 950)
    blood(s, [(2420, 9180, 220), (2600, 9560, 210), (2300, 8960, 170)])


def barbican(s, planter):
    put = functools.partial(stand, s, planter)
    rng = random.Random(23)
    g = s.part("Gatehouse")
    siege.gatehouse(g, (GATE_X, GATE_Y, 0), rng)
    siege.portcullis(g, (GATE_X + 62, GATE_Y, 448), 404, 260, rng)
    w = s.part("BarbicanWalls")
    kit.wall(w, (GATE_X + 20, 10260), (GATE_X + 20, 10700), 620, 90, crenels=True, ruin=0.1)
    kit.wall(w, (GATE_X + 20, 12420), (GATE_X + 20, 11900), 600, 90, crenels=True, ruin=0.35)
    # The sides, whole above and broken below, where they would stand in the way of the eye
    kit.wall(w, (3560, 10205), (2860, 10205), 470, 84, ruin=0.5)
    kit.wall(w, (2440, 10205), (2010, 10205), 84, 76, ruin=0.4)
    kit.wall(w, (3560, 12365), (2700, 12365), 500, 84, ruin=0.72)
    kit.wall(w, (2660, 12365), (2010, 12365), 96, 76, ruin=0.5)
    kit.wall(w, (1985, 10190), (1985, 11060), 74, 62, ruin=0.4)
    kit.wall(w, (1985, 12380), (1985, 11420), 78, 62, ruin=0.45)
    kit.wall(w, (1992, 10170), (1992, 12400), 320, 70, -322)
    for y in (10480, 10950, 11420, 11890, 12340):
        for level in range(3):
            w.add(kit.stone(96 - level * 20, 92 - level * 8, 84, 0.04), "wall_trim", (1946 + level * 8, y, -290 + level * 84))
    for x, y in ((2860, 10205), (2440, 10205)):
        for level in range(9 if x > 2600 else 3):
            w.add(kit.stone(96 - level % 2 * 12, 108 - level % 2 * 12, 38), "wall_trim", (x, y, 19 + level * 37), (0, 0, rng.uniform(-2, 2)))
    kit.wall(w, (3190, 9930), (3190, 10240), 640, 90, -60)
    siege.slit(w, (3145, 10085, 250), 0, 84)
    own = random.Random(312)
    built.loose(w, [(own.choice((2050, 2110, 3380, 3440)) + own.uniform(-20, 20), own.uniform(10330, 12280)) for _ in range(16)] + [(own.uniform(2100, 3400), own.choice((10300, 12270)) + own.uniform(-20, 20)) for _ in range(10)], own)
    siege.rubble_fan(w, (2760, 12330, 0), 330, 330, 110, rng, 46)
    s.block(2420, 2700, 12180, 12420)
    siege.rubble_fan(w, (GATE_X - 70, GATE_Y - 610, 0), 250, 330, 120, rng, 46)
    s.block(3270, 3480, 10560, 10830)
    # He
    he, held = sleepers.sleeper("ChainedKeeper", "Gatekeeper", BOSS_AT)
    s.parts.append(he)
    # The chains that hold him up by the shackles. They are gone with the sleeper: he tears them out of the gate.
    for side, bone in ((1, "fore_l"), (-1, "fore_r")):
        siege.chain(he, held(bone, (34, 176 * side, 204)), (GATE_X + 31, GATE_Y + 120 * side, 543), 16, 17, (0.28, 0.25, 0.28))
    planter.taken.append((*BOSS_AT, 200))
    put(siege.ram(), 3080, 10520, 52, radius=240, block=(150, 130))
    for y, seed, z in ((GATE_Y - 430, 1, 430), (GATE_Y + 430, 2, 440)):
        s.put(siege.wall_banner(seed, HELD), (GATE_X - 160, y, z))
    s.put(siege.wall_hanged(2), (GATE_X - 30, 12140, 560), 0)
    s.put(siege.wall_hanged(1), (GATE_X - 30, 10440, 590), 0)
    for y, seed in ((11985, 1), (10600, 2)):
        s.put(siege.cage(seed, 130), (GATE_X - 95, y, 480), 0)
        siege.beam(w, (GATE_X + 10, y, 486), (GATE_X - 110, y, 490), 15)
    # What he made of both armies
    for x, y, yaw, kind in ((3330, 12020, 40, 1), (3290, 10900, 200, 2)):
        put(forest.body_heap(kind), x, y, yaw, radius=120, block=66)
    for x, y, yaw in ((2330, 10900, 20), (2780, 12060, 200), (2420, 11720, 90)):
        put(siege.litter(1 + int(y) % 3), x, y, yaw, radius=40)
    for x, y, yaw, kind in ((2560, 11000, 40, 0), (2860, 11850, 130, 3), (2300, 11450, 280, 1), (2880, 10850, 20, 2)):
        put(forest.corpse(kind), x, y, yaw)
    put(siege.stocks(2), 3330, 12230, 24, 0.9, radius=130)
    put(siege.banner_pole(1, CAME), 2980, 10290, 6, 0.9, radius=45, block=14)
    put(siege.banner_pole(3, CAME), 2960, 12250, -6, 0.9, radius=45, block=14)
    skulls = [kit.spike(1), kit.spike(2), kit.spike(3)]
    for i, (x, y) in enumerate(((2130, 10480), (2120, 11240), (2140, 11960), (2110, 11700))):
        put(skulls[i % 3], x, y, i * 41 % 50 - 25, 0.62, radius=30)
    fire = kit.brazier()
    for y in (GATE_Y - 240, GATE_Y + 240):
        put(fire, 3345, y, 20, 1.15, radius=70, block=44)
        s.effect("flame", (3341, y, 88), 165, FLAME)
        s.light((3305, y, 190), TORCH, 34, 1150, 0.24, True)
    torch(s, planter, 3010, 12160, 20, False)
    torch(s, planter, 2790, 10350, 20, False)
    torch(s, planter, 2120, 10750, 12, False, 80)
    torch(s, planter, 2120, 11850, 12, False, 80)
    s.light((2830, GATE_Y, 130), CRIMSON, 8, 900)
    # The Red Courtyard is near: its light falls through the gate
    yard = s.part("YardBeyond")
    for side in (-1, 1):
        kit.wall(yard, (4040, GATE_Y + side * 300), (4760, GATE_Y + side * 300), 460, 80)
        s.put(kit.brazier(), (4430, GATE_Y + side * 185, 0), 20)
        s.effect("flame", (4426, GATE_Y + side * 185, 74), 140, (1.0, 0.3, 0.85))
        s.light((4400, GATE_Y + side * 185, 170), MAGENTA, 16, 620, 0.22)
        window(yard, (4700, GATE_Y + side * 130, 120), 104, 190)
        s.put(siege.wall_banner(1, HELD), (4700, GATE_Y + side * 250, 400), 0, 0.8)
    kit.wall(yard, (4750, GATE_Y - 340), (4750, GATE_Y + 340), 760, 90)
    s.light((4080, GATE_Y, 250), MAGENTA, 70, 1400)
    s.effect("mist", (4040, GATE_Y, 90), 420, (0.62, 0.22, 0.5))
    moon(s, 2600, 10900, 28, 1250, 520)
    moon(s, 2600, 11750, 28, 1250, 520)
    blood(s, [(3080, GATE_Y, 440), (2960, 11180, 300), (2980, 11450, 300), (2560, 11010, 230), (2860, 11860, 230), (2300, 11460, 220), (2880, 10860, 220), (3230, 11980, 320), (3190, 10930, 300), (3200, 11640, 280), (2700, 11300, 200), (2480, 11600, 160)])


def trenches(s, planter):
    """Two trenches, from which an army looked at a wall for a year. Boards on their floors, baskets towards the enemy."""
    rng, baskets, rows = random.Random(25), [siege.gabion(1, 3), siege.gabion(2)], [siege.stakes(1, 230), siege.stakes(3, 230)]
    for n, line in enumerate(TRENCHES):
        for i, (x, y, yaw) in enumerate(ford._along(line, 190, 60)):
            s.put(river.duckboard(1 + i % 3, 190, 90), (x, y, -84), yaw - 90)
            s.put(river.wattle(i % 3, 190, 60), (x + 84, y, -58), yaw - 90)
            s.put(baskets[i % 2], (x + 165, y, 0), rng.uniform(-8, 8), 0.85)
            s.block(x + 125, x + 205, y - 80, y + 80)
            if i % 2:
                s.put(rows[i // 2 % 2], (x + 330, y + 40, 0), 180 + rng.uniform(-8, 8), 0.9)
                s.block(x + 295, x + 365, y - 60, y + 140)
            if i % 3 == 1:
                s.put(forest.corpse(i % 4), (x, y, -78), yaw + rng.uniform(-20, 20))
            planter.taken += [(x + 120, y, 250)]
        x, y = line[1]
        s.put(siege.ladder(3, 190), (x - 84, y, -80), 180, 1.0)
        torch(s, planter, x - 150, y + 90, 16, n == 0)
        s.light((x + 10, y + 260, -10), LAMP, 7, 420, 0.2)
        s.put(kit.candles(2), (x + 20, y + 260, -80), 0, 1.2)


def field_of_the_siege(s, planter):
    """The open field below the wall: dead trees, and what two thousand men left behind."""
    rng = planter.rng
    burnt, dead = [forest.bare_tree(1, 520, True), forest.bare_tree(2, 600, True)], [forest.bare_tree(3, 560), forest.bare_tree(4, 660)]
    planter.MOST_TREES = 5
    kind = lambda x, y, dice: (rng.choice(burnt), 130, 560, 120, 200) if dice < 0.7 else (rng.choice(dead), 130, 620, 140, 200)
    openwood.plant(s, "gallowsgate", planter, 76, kind, scenes=wonders.SIEGE, landmarks=LANDMARKS, apart=1350)


def mist(s):
    # It lies in the valley behind the hill, and smoke drifts out of the camp
    for x, y in ((1500, 300), (2000, 1500), (2100, 2700), (2900, 900), (3000, 2200), (1700, 3300)):
        s.effect("mist", (x, y, ground(x, y) + 110), 760, (0.3, 0.38, 0.58))
    for x, y in ((2850, 4100), (3050, 5000), (2700, 5600)):
        s.effect("mist", (x, y, 110), 680, (0.46, 0.34, 0.32))
    for y in (6500, 7100, 8500, 9200):
        s.effect("mist", (2820, y, -60), 560, (0.44, 0.24, 0.3))
    for x, y in ((2250, 10020), (1750, 11000), (1750, 12000)):
        s.effect("mist", (x, y, -110), 640, (0.32, 0.36, 0.52))


def plants(s):
    """Pale grass over the hill and the field, and ivy over every wall."""
    def height(x, y):
        if edge(x, y) > 60 and not openwood.mine("gallowsgate", x, y) or pit(x, y) < 50:
            return None
        if x > WALL_X - 20 and y > 6000 and edge(x, y) > 0 or ditch(x, y) < -30 and dry(x, y) > 0:
            return None
        return ground(x, y)

    south, north = BREACH
    fronts = [(WALL_X, 6420, south - 30, -90, 430), (WALL_X, north + 40, 9560, -90, 430), (GATE_X - 26, 10290, 10660, 0, 420), (GATE_X - 26, 11960, 12340, 0, 420), (1956, 10220, 12340, -270, 40)]
    lush = lambda x, y: edge(x, y) if edge(x, y) < 200 else min(edge(x, y), 200 + max(0.0, walk(x, y)))
    patches = lambda x, y: openwood.patches(x + AT[0], y + AT[1])
    kit_ground.siege(s, lush, height, tracks, fronts, (-3900, -1500, 3900, 13100), openwood.camps("gallowsgate"), s.finds, patches)


def build():
    random.seed(79)
    s = Stage()
    planter = Planter(s, 13)
    land(s)
    openwood.walls(s, "gallowsgate")
    for place in (arrival, hill, lane, camp, road, outer_wall, moat, drawbridge, barbican, trenches):
        place(s, planter)
    # Watchfires, chests and the shrine are placed by the game: nothing grows through them
    planter.taken += [(x, y, 140) for x, y in ((0, 300), (2500, 9700), (900, 1600), (1500, 8300), (2250, 4900), *CHESTS)]
    openwood.solid(s, "gallowsgate")
    field_of_the_siege(s, planter)
    growth(s, planter)
    mist(s)
    import kit_wilds  # here, because it reads this file too
    kit_wilds.thin_lights(s, CLEARINGS + openwood.floors("gallowsgate"))
    kit_ground.hang(s)
    plants(s)
    kit_wilds.give_way(s, "gallowsgate")
    openwood.lift(s, "gallowsgate")
    return s
