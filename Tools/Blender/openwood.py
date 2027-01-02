"""The open forest around the composed places. Plain Python, no bpy.

A place used to be a lane: its clearings, and then a wall. Here the forest itself is ground that can be walked on. Everything is in the
numbers of the world, so that two neighbours agree on it: walk() is the distance to where nobody can go, and each piece of forest
belongs to the place whose clearings are nearer. The places ask level() and shade() for their ground, and plant() fills what is theirs
with trees that have trunks to walk into, glades, undergrowth, and small scenes to come across.

To open another place: add it to AT, give its stage a CLEARINGS function or an edge(), put what nobody can walk on into closed(),
and call walls(), plant() and floors() in its build as blackwood.py and wildsford.py do.
"""

import atexit
import functools
import hashlib
import importlib
import json
import math
import os
import pickle
import random
import tempfile
import time
from pathlib import Path

import growth
import kit
import kit_forest as forest
import kit_ground
import terrain

_ROWS = json.loads((Path(__file__).resolve().parents[2] / "Content" / "Data" / "World_BloodForest.json").read_text(encoding="utf-8"))


def place(name):
    """Where the origin of a stage is in the world: At in the file of the world, and nowhere else."""
    return tuple(next(r["At"] for r in _ROWS if r["Stage"].lower() == name))


AT = {name: place(name) for name in ("blackwood", "wildsford", "wildsroad", "wildshill", "redford", "gallowsgate", "wildsmoor", "wildsridge", "wildsheath", "wildsfoot", "wildsmeadow")}
# Places between walls. The open forest keeps this far away from them, unless a clearing leads to their mouths
SHUT = {name: place(name) for name in ("wildswall", "wildscastle", "bloodaltar", "courtyard")}
LEAN = {"wildshill": 500, "wildsmoor": 1700, "blackwood": 500, "wildsmeadow": -600, "wildsfoot": -800, "redford": -500}  # It takes more than its half from its neighbours, or four places would be in sight in its middle
HILLS = 500
REACH = 1750

# Open land that no clearing is near enough to: (half width, points). It joins what would stay apart, and most of the wild places are made of it.
TRAILS = [(620, [(2900, 8100), (2500, 9700), (2900, 11300), (3900, 12700)]),
          # From where the player wakes up the land is wide to every side: below the camp to the meadow, and over the first step to the moor
          (1500, [(-800, -600), (-1700, 3200), (-400, 6800)]), (1300, [(1800, -1700), (3700, -1900), (4700, 1200), (5800, 3600)]),
          # The Red Ford: the wood beyond the small arm, the island behind the village, the land up to the old road, and the way around the lair
          (1050, [(1700, 17300), (1500, 19400), (1700, 21300)]), (800, [(3350, 24650), (1900, 24600)]),
          (1300, [(9100, 18200), (8900, 21000), (8800, 25300)]), (1000, [(6500, 30200), (6500, 32500), (7100, 34000)]),
          # The field of the siege, below the outer wall
          (1800, [(8300, 43600), (8250, 46500), (8500, 49000)]),
          # The high moor, and up to it from the Blackwood
          (3600, [(15000, 4200), (15000, 11200)]), (3800, [(23500, 3600), (23500, 11200)]), (2000, [(19000, 5000), (19000, 11000)]), (1300, [(9600, 7600), (13000, 7600)]), (1000, [(7500, 7900), (9600, 7600)]), (1000, [(5800, 3600), (11800, 3600)]),
          # The ridge, the mouth of the courtyard, and the way behind the castle
          (1300, [(28200, 7600), (31000, 7600)]), (1800, [(32200, 7200), (32400, 19000)]), (1100, [(32600, 8000), (36600, 9200)]), (2000, [(33400, 19000), (39200, 23800)]), (1300, [(40200, 24000), (40200, 39500)]),
          (1500, [(39800, 39500), (37200, 44500)]),
          # The windy heath: from the gallows hill, out of the Gallows Gate, around the lake, up and under the altar
          (1400, [(17200, 39500), (17800, 45000)]), (1600, [(17800, 45500), (17600, 52000)]), (800, [(14200, 52400), (17200, 52000)]), (2400, [(22300, 45600), (22500, 52500)]), (1300, [(25200, 44800), (31000, 45500)]),
          (1200, [(25000, 52400), (31000, 51400)]), (2300, [(31000, 46500), (31500, 51000)]), (2100, [(33500, 48400), (37800, 45500)]),
          # The foot of the mountain
          (1500, [(21500, 17600), (20900, 23000)]), (2200, [(20900, 23600), (20900, 31000), (20400, 39000)]), (1700, [(18600, 23600), (18600, 26600)]), (1100, [(22200, 15800), (25400, 15700)]), (1500, [(20500, 38500), (21000, 44000)]),
          # The low meadow: from the Blackwood down to the red falls, and along below the Red Ford to the gallows
          (1400, [(-400, 6800), (-1200, 11000), (-3800, 15000)]), (1600, [(-3800, 15000), (-3800, 30000)]), (2000, [(-3600, 30000), (500, 33500)]), (2200, [(500, 33500), (2200, 40200)]),
          (900, [(0, 15000), (2200, 15000)]), (900, [(-3000, 20500), (900, 20500)]), (1100, [(3000, 35200), (6400, 35600)])]

# Heaps of stones on open land where four places would be in sight: (x, y, radius)
HEAPS = [(17020, 14000, 380), (7700, 33890, 300)]

SUN = (1.0, 0.52, 0.15)
MOON, SPORE, LAMP, FIRE = (0.42, 0.58, 1.0), (0.12, 1.0, 0.66), (1.0, 0.62, 0.28), (1.0, 0.42, 0.1)


# The light of the open land. Found on 2027-01-02 by measuring docs/art/target.jpg (Tools/Test/picture.py) and trying looks in the game
# (Tools/Test/looks.py): one warm and low sun that falls in patches through leaves, shadows that are dark and have no colour of their own,
# and quiet colours. Before, everything was lit by a strong blue moon and a blue light without shadows, and nothing stood out.
CALM = {"Exposure": 0.3, "Fill": 0.27, "Sky": 2.0, "SkyColor": [0.6, 0.78, 1.0], "FillColor": [0.6, 0.78, 1.0], "Moon": 42.0, "MoonPitch": -33, "MoonColor": [1.0, 0.64, 0.34], "MoonShafts": 4.0,
        "Canopy": 0.95, "CanopySize": 900.0, "CanopyOpen": 0.25, "Haze": 0.013, "HazeColor": [0.036, 0.03, 0.028],
        "LightShafts": 9.0, "Bloom": 1.9, "LensFlare": 0.0, "Vignette": 0.55, "Halos": 2.0, "Motes": 3.0, "MoteColor": [1.0, 0.86, 0.5], "Saturation": 0.84, "Contrast": 1.18,
        "ShadowTint": [0.97, 1.0, 1.1], "LightTint": [1.05, 1.0, 0.92]}


def _wave(x, y, size, turn=0.0):
    """Soft noise from -1 to 1 whose hills are about `size` wide."""
    a, b = (x * math.cos(turn) - y * math.sin(turn)) / size, (x * math.sin(turn) + y * math.cos(turn)) / size
    return 0.5 * (math.sin(a * 3.1 + 1.3 * math.sin(b * 2.3 + 0.7)) + math.sin(b * 2.9 + 1.1 * math.sin(a * 2.1 + 2.0)))


def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _segment(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


@functools.lru_cache(maxsize=None)
def _module(name):
    return importlib.import_module(name)


@functools.lru_cache(maxsize=None)
def _near(name, x, y):
    """Distance to the clearings of a place, negative in them."""
    at = AT.get(name) or SHUT[name]
    low, high = _around(name)
    away = math.hypot(max(low[0] - x, 0, x - high[0]), max(low[1] - y, 0, y - high[1]))
    # Far from a place nobody needs to know it exactly
    return away + 60 if away > 3600 else _module(name).edge(x - at[0], y - at[1])


@functools.lru_cache(maxsize=None)
def _around(name):
    """The rectangle around the clearings of a place, in the numbers of the world."""
    at, module = AT.get(name) or SHUT[name], _module(name)
    boxes = getattr(module, "CLEARINGS", None) or module.FLOORS
    if not isinstance(boxes[0], (list, tuple)):
        boxes = [boxes[i:i + 4] for i in range(0, len(boxes), 4)]
    return (min(b[0] for b in boxes) + at[0], min(b[1] for b in boxes) + at[1]), (max(b[2] for b in boxes) + at[0], max(b[3] for b in boxes) + at[1])


def _trail(x, y):
    """Distance to the nearest of the trails, negative on it."""
    best = 1e6
    for half, points, low, high in _TRAILS:
        if low[0] - 2600 < x < high[0] + 2600 and low[1] - 2600 < y < high[1] + 2600:
            best = min(best, min(_segment(x, y, a, b) for a, b in zip(points, points[1:])) - half)
    return best


_TRAILS = [(half, points, [min(p[k] for p in points) - half for k in (0, 1)], [max(p[k] for p in points) + half for k in (0, 1)]) for half, points in TRAILS]


GRID = 80.0


class _Nodes(dict):
    """Keeps what was worked out about the land in the folder for temporary files, for the next run. Any change of the land begins a new one."""

    def __init__(self):
        super().__init__()
        shapes = [[repr(getattr(_module(name), key, None)) for key in ("CLEARINGS", "ROOMS", "WAYS", "WATER", "PITS", "DITCH", "RIVER", "CENTRE")]
                  + [repr(getattr(getattr(_module(name), "FIELD", None), key, None)) for key in ("rooms", "ways", "arms", "pools", "pits", "water_from")] for name in (*AT, *SHUT)]
        grid = terrain.grid().tobytes()
        text = Path(__file__).read_bytes() + (Path(__file__).with_name("terrain.py")).read_bytes() + repr((AT, SHUT, shapes)).encode()
        self.path = Path(tempfile.gettempdir()) / f"gravemage_land_{hashlib.md5(text + grid).hexdigest()}.pickle"
        self.old = 0
        try:
            self.update(pickle.loads(self.path.read_bytes()))
            self.old = len(self)
        except (OSError, pickle.PickleError, EOFError):
            for other in self.path.parent.glob("gravemage_land_*.pickle"):
                if time.time() - other.stat().st_mtime > 86400:
                    other.unlink(missing_ok=True)
        atexit.register(self.keep)

    def keep(self):
        if len(self) < self.old + 2000:
            return
        try:
            self.update(pickle.loads(self.path.read_bytes()))
        except (OSError, pickle.PickleError, EOFError):
            pass
        own = self.path.with_suffix(f".{os.getpid()}")
        try:
            own.write_bytes(pickle.dumps(dict(self), 5))
            own.replace(self.path)
        except OSError:
            own.unlink(missing_ok=True)  # Somebody reads it just now. The next run keeps it


@functools.lru_cache(maxsize=1)
def _nodes():
    return _Nodes()


def _node(i, j):
    nodes = _nodes()
    if (i, j) not in nodes:
        nodes[i, j] = _work_out(i, j)
    return nodes[i, j]


def _work_out(i, j):
    """All that is slow to find out about a corner of the grid that lies over the world: the distance to each place, and to the open forest."""
    x, y = i * GRID, j * GRID
    nears = [_near(name, x, y) for name in AT]
    return (*nears, max(min(min(nears) - REACH - 380 * _wave(x, y, 2600), _trail(x, y) - 90 * _wave(x, y, 700)), closed(x, y)))


@functools.lru_cache(maxsize=400000)
def _read(x, y):
    """The same at any point, between four corners."""
    u, v = x / GRID, y / GRID
    i, j = math.floor(u), math.floor(v)
    u, v = u - i, v - j
    return [(a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v for a, b, c, d in zip(_node(i, j), _node(i + 1, j), _node(i, j + 1), _node(i + 1, j + 1))]


_ORDER = {name: k for k, name in enumerate(AT)}


def near(name, x, y):
    """Distance to the clearings of a place, negative in them. Exact where it is small."""
    if name in SHUT:
        return _near(name, x, y)
    far = _read(x, y)[_ORDER[name]]
    return far if far > 260 else _near(name, x, y)


def owner(x, y):
    return min(AT, key=lambda name: near(name, x, y) - LEAN.get(name, 0))


def closed(x, y):
    """How deep inside something where nobody walks, negative outside of it: water, the gorge, the grove, the hills of the shut places."""
    wood = _module("blackwood")
    deep = [1700 - math.hypot(x - 5250, y - 9250), min(x - 4500, 10300 - x, y - 9500 - 420 * _wave(x, y, 1500), 12350 + 420 * _wave(x, y, 1700) - y)]
    for name, at in AT.items():
        field = getattr(_module(name), "FIELD", None)
        if not field or _near(name, x, y) > 3500:
            continue
        fx, fy = x - at[0], y - at[1]
        deep.append(270 - field.water(fx, fy))
        if field.pools:
            deep.append(95 - field.pool(fx, fy))
        if field.pits:
            deep.append(95 - field.pit(fx, fy))
    # The Red Ford: its arms, and the lair of the Broodmother
    ford = _module("redford")
    fx, fy = x - AT["redford"][0], y - AT["redford"][1]
    if -5000 < fx < 8600 and -1600 < fy < 15000:
        deep.append(min(270 - ford.water(fx, fy), fy + 1600))  # It begins softly: a step would leave a gap in the walls
        deep.append(1560 - math.hypot(fx - ford.CENTRE[0], fy - ford.CENTRE[1]))
        deep.append(min(1150 - fx, fy - 9000, fx + 2600, 14600 - fy))  # Beyond the last arm the land falls to the low meadow
    # The Gallows Gate: the ditch and the wall, the barbican, the slope of the hanged, and what was dug into the field
    gate = _module("gallowsgate")
    gx, gy = x - AT["gallowsgate"][0], y - AT["gallowsgate"][1]
    if gx > -6000 and gy > -1400:
        deep += [min(gx - 1300, 3900 - gx, gy + 1100, 3500 - gy), min(gx - 2520, 4350 - gx, gy - 3300), min(gy - 9480, 4350 - gx), 95 - gate.pit(gx, gy)]
        deep.append(150 - gate.ditch(gx, gy))
    if 5200 < x < 10300 and 8500 < y < 13200:
        deep.append(min(900 - abs(wood.river_side(x, y)), y - 8500, 10300 - x))  # Softly, a step would leave a gap in the walls
    deep += [HILLS - near(name, x, y) for name in SHUT]
    deep.append(950 - math.hypot((x - 15700) * 0.85, y - 30700))  # A thick wood between the old road and the gallows hill: in it four places would be in sight
    deep.append(650 - math.hypot(x - 18700, (y - 33300) * 0.6))  # And thorns below the rock, for the same reason
    deep += [r - math.hypot(x - a, y - b) for a, b, r in HEAPS]
    deep.append(-terrain.rock(x, y))
    deep.append(terrain.under_castle(x, y))
    deep.append(min(x - 26900, 30000 - x, y - 12500, 17200 - y))  # Beside the way up to the wall, or the ridge would be the fourth place in sight
    # The Red Courtyard with its walls, its cliffs and what stands behind it
    deep.append(min(x - 35700, y - 10500, 15900 - y))
    # The edge of the world
    deep += [x - 41900, -5700 - x, y - 54800]
    return max(deep)


def wild(x, y):
    """Distance to the open forest alone, without the clearings."""
    return _read(x, y)[-1]


@functools.lru_cache(maxsize=None)
def walk(x, y):
    """Distance to the ground that can be walked on, negative on it."""
    clearing = min(near(name, x, y) for name in AT)
    return clearing if clearing < 22 else min(clearing, wild(x, y))


def is_open(x, y):
    """Forest that can be walked on, outside of the clearings."""
    return walk(x, y) <= 0


def glade(x, y):
    """1 in the middle of a glade, 0 where the trees are thick."""
    return smooth(-0.1, 0.55, _wave(x + 900, y - 400, 2100, 0.6))


def shade(name, x, y, value):
    """The brightness of the ground at a point of a place. value is what it has in a lane."""
    X, Y = x + AT[name][0], y + AT[name][1]
    if near(name, X, Y) <= 0:
        return value
    wood = 0.62 + 0.2 * glade(X, Y) + 0.05 * _wave(X, Y, 520)
    return value + (wood - value) * smooth(0, 420, near(name, X, Y)) * (1 - smooth(-60, 300, walk(X, Y)))


def mine(name, x, y, over=0.0):
    """Whether this place draws the forest here. over lets it reach a little into its neighbour."""
    X, Y = x + AT[name][0], y + AT[name][1]
    here = near(name, X, Y) - LEAN.get(name, 0)
    return all(here <= near(other, X, Y) - LEAN.get(other, 0) + over for other in AT if other != name)


def under(name, x, y):
    """Where two places both have ground, the one that does not own it lies a little lower."""
    return 0.0 if mine(name, x, y) else -4.0


# Cliffs

def high(name, x, y):
    """How high the land is here, in the numbers of a place. Stages are made as if it were flat, and lift() raises them at the end."""
    at = AT.get(name) or SHUT[name]
    return terrain.height(x + at[0], y + at[1])


def _part_from_neighbours(s, name):
    """Between walls and open land every point belongs to one of them, to the one whose ways are nearer, or two grounds would lie over each other.
    What a place has on the other's land is taken away. Where a way leads from one into the other, both have ground, and the open one lies lower."""
    ax, ay = AT.get(name) or SHUT[name]
    shut, others = name in SHUT, [name] if name in SHUT else list(SHUT)
    walls = [_around(n) for n in others]

    @functools.lru_cache(maxsize=None)
    def theirs(x, y):
        """Above 0 on the land of the other kind."""
        X, Y = x + ax, y + ay
        if all(low[0] - 4000 > X or X > high[0] + 4000 or low[1] - 4000 > Y or Y > high[1] + 4000 for low, high in walls):
            return -1e6
        between = min(_near(n, X, Y) for n in others)
        open_land = walk(X, Y)
        if (between if shut else open_land) < 30:
            return -1e6  # A way of its own
        return (between - open_land if shut else open_land - between) - 100

    away = lambda x, y: theirs(round(x / 40) * 40, round(y / 40) * 40) > 0
    beside = [n for n in (SHUT if shut else AT) if n != name]

    @functools.lru_cache(maxsize=None)
    def next_door(x, y, rock):
        """On the floor of another place, which always draws its own, and not on a way of this one."""
        X, Y = x + ax, y + ay
        if shut and walk(X, Y) < -40 and _near(name, X, Y) > 30:
            return True
        return any(_near(n, X, Y) < (20 if shut else -4 if rock else -60) for n in beside) and _near(name, X, Y) > 0

    for p in s.parts:
        earth = p.name.startswith("Ground")
        middles = [(sum(p.verts[k][0] for k in f) / len(f), sum(p.verts[k][1] for k in f) / len(f)) for f in p.faces]
        keep = [i for i, (x, y) in enumerate(middles) if not away(x, y) and not (earth and next_door(round(x / 20) * 20, round(y / 20) * 20, p.materials[i] in ("cliff_rock", "grove_rock")))]
        if len(keep) < len(p.faces):
            if hasattr(p, "sway"):
                p.sway = {n: p.sway[i] for n, i in enumerate(keep) if i in p.sway}
            for key in ("faces", "uvs", "colors", "materials", "smooth"):
                values = getattr(p, key)
                setattr(p, key, [values[i] for i in keep])
        if not shut and p.name.startswith(("Ground", "Road", "Peat")):
            for i, (x, y, z) in enumerate(p.verts):
                if any(low[0] - 100 < x + ax < high[0] + 100 and low[1] - 100 < y + ay < high[1] + 100 and _near(n, round(x + ax), round(y + ay)) < 60 for n, (low, high) in zip(others, walls)):
                    p.verts[i] = (x, y, z - 5)
    s.parts[:] = [p for p in s.parts if p.faces]
    kept = []
    for thing in s.instances:
        if thing.get("many"):
            rows = [thing["many"][i:i + 6] for i in range(0, len(thing["many"]), 6)]
            rows = [r for r in rows if not away(r[0], r[1])]
            if rows:
                kept.append({**thing, "at": rows[0][:3], "yaw": rows[0][3], "scale": rows[0][4], "many": [c for r in rows for c in r]})
        elif not away(*thing["at"][:2]):
            kept.append(thing)
    s.instances[:] = kept


def lift(s, name):
    """Raises everything in a finished stage onto the land. The last step of every build()."""
    _part_from_neighbours(s, name)
    for part in s.parts:
        known = {}
        for i, (x, y, z) in enumerate(part.verts):
            if (x, y) not in known:
                known[x, y] = high(name, x, y)
            part.verts[i] = (x, y, z + known[x, y])
    for thing in s.instances:
        x, y, z = thing["at"]
        # What is broad stands on the lowest ground below it, or its foot would hang in the air
        reach = 0 if thing.get("many") else 45 * thing["scale"]
        foot = min(high(name, x + a * reach, y + b * reach) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) if reach else high(name, x, y)
        thing["at"] = [x, y, round(z + foot, 1)]
        if thing.get("many"):
            many = thing["many"]
            for i in range(0, len(many), 6):
                many[i + 2] = round(many[i + 2] + high(name, many[i], many[i + 1]), 1)
    for thing in s.lights + s.fx:
        x, y, z = thing["at"]
        thing["at"] = [x, y, round(z + high(name, x, y), 1)]
        if thing.get("toward"):
            x, y, z = thing["toward"]
            thing["toward"] = [x, y, round(z + high(name, x, y), 1)]


class Rock:
    """The steep pieces of a grid of ground, as rock. ground(x, y) is the land of the place without the height that lift() adds."""

    def __init__(self, name, ground, step):
        self.name, self.ground, self.step = name, ground, step
        self.top, self.rise = functools.lru_cache(maxsize=None)(self._top), functools.lru_cache(maxsize=None)(self._rise)

    def _top(self, i, j):
        x, y = i * self.step, j * self.step
        return self.ground(x, y) + high(self.name, x, y)

    def _rise(self, i, j):
        """Rise over run of a piece of ground, as terrain.steep() measures it: what is drawn as rock is what nobody can walk on."""
        a, b, c, d = self.top(i, j), self.top(i + 1, j), self.top(i, j + 1), self.top(i + 1, j + 1)
        return math.hypot(b + d - a - c, c + d - a - b) / 2 / self.step

    def steep(self, i, j):
        """Rock is one wall: it has no holes, and a single steep piece is no rock."""
        near = sum(self.rise(a, b) > 0.6 for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)))
        return self.rise(i, j) > 0.6 and near > 0 or self.rise(i, j) > 1.1 or near > 1 or near == 1 and self.rise(i, j) > 0.52

    def _lean(self, i, j):
        dx, dy = (self.top(i + 1, j) - self.top(i - 1, j)) / (2 * self.step), (self.top(i, j + 1) - self.top(i, j - 1)) / (2 * self.step)
        size = math.sqrt(dx * dx + dy * dy + 1)
        return -dx / size, -dy / size, 1 / size

    def lay(self, part, i, j, tone):
        """True when this piece is rock, which is then in the part."""
        if not self.steep(i, j):
            return False
        corners, size = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)], kit.TILE["cliff_rock"]
        crag(part, [(a * self.step, b * self.step, self.top(a, b)) for a, b in corners], lambda q: ((q[0] + q[1]) / size, q[2] / size), tone, self.name, [self._lean(*c) for c in corners])
        return True


def brooks(s, name, planter=None):
    """The water of the brooks, which runs down with their beds, and room for it."""
    ax, ay = AT[name]
    water = None
    for index, (points, half, _) in enumerate(terrain.BROOKS):
        half = half * 100 + 260
        way = []
        for (a, b), (c, d) in zip(points, points[1:]):
            steps = max(1, round(math.hypot(c - a, d - b) / 0.9))
            way += [((a + (c - a) * i / steps) * 100, (b + (d - b) * i / steps) * 100) for i in range(steps)]
        rows, run = [], 0.0
        for i in range(1, len(way) - 1):
            (x0, y0), (x, y), (x1, y1) = way[max(0, i - 4)], way[i], way[min(len(way) - 1, i + 4)]
            size = math.hypot(x1 - x0, y1 - y0) or 1.0
            nx, ny = -(y1 - y0) / size, (x1 - x0) / size
            run += math.hypot(x - way[i - 1][0], y - way[i - 1][1])
            level = min(terrain.height(x, y), terrain.bed(index, x, y)) + terrain.WATER
            rows.append([(x + nx * half * k, y + ny * half * k, level, k, run) for k in (-1, 0, 1)])
        for above, below in zip(rows, rows[1:]):
            x, y = above[1][0], above[1][1]
            if owner(x, y) != name or walk(x, y) > 1500 or any(math.hypot((x / 100 - a) / c, (y / 100 - b) / d) < 0.9 for a, b, c, d in terrain.LAKES):
                continue
            water = water or s.part("Brook")
            if planter:
                planter.taken.append((x - ax, y - ay, 300))
            for k in (0, 1):
                quad = [above[k], above[k + 1], below[k + 1], below[k]]
                # lift() adds the height of the ground again
                flat = [(p[0] - ax, p[1] - ay, p[2] - terrain.height(p[0], p[1])) for p in quad]
                a, b = [flat[1][m] - flat[0][m] for m in (0, 1)], [flat[2][m] - flat[0][m] for m in (0, 1)]
                lie = [(p[3] * half / 560, p[4] / 560) for p in quad]
                if a[0] * b[1] - a[1] * b[0] < 0:
                    flat, lie = flat[::-1], lie[::-1]
                water.face(flat, lie, "brook_water")


def crag(part, quad, lie, tone, name=None, normals=None):
    """A steep piece of ground as rock that broke along its beds: blocks with open joints, as kit_nature.ledge() has them for every place of the land.
    They only stand out of the slope, and the flat piece stays behind them, so that no gap opens towards a neighbour that is not rock."""
    # With a name it is the rock of a terrace: shaped as it will stand, and given to the stage without the height that lift() adds
    drop = (lambda q: (q[0], q[1], q[2] - high(name, q[0], q[1]))) if name else (lambda q: q)
    part.face([drop(q) for q in quad], [lie(q) for q in quad], "cliff_rock", [tone(q[0], q[1]) for q in quad], False)
    a, b = [quad[2][k] - quad[0][k] for k in range(3)], [quad[3][k] - quad[1][k] for k in range(3)]
    normal = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    size = math.copysign(math.sqrt(sum(c * c for c in normal)) or 1.0, normal[2] or 1.0)
    # normals are those of the land at the four corners. Neighbours share them, so that no cleft opens between two pieces
    normals = normals or [[c / size for c in normal]] * 4
    import kit_nature  # here, because it builds on the kits below this one
    n, corners, points, lights = 8, quad, {}, {}
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = i / n, j / n
            a = [corners[0][k] + (corners[1][k] - corners[0][k]) * u for k in range(3)]
            b = [corners[3][k] + (corners[2][k] - corners[3][k]) * u for k in range(3)]
            x, y, z = (a[k] + (b[k] - a[k]) * v for k in range(3))
            # The same on both sides of a border, because it depends on the place in the land alone
            ax, ay = place(name) if name else (0, 0)
            out, lights[i, j] = kit_nature.ledge(round(x + ax, 1), round(y + ay, 1), round(z, 1))
            lean = [(normals[0][k] * (1 - u) + normals[1][k] * u) * (1 - v) + (normals[3][k] * (1 - u) + normals[2][k] * u) * v for k in range(3)]
            points[i, j] = tuple(c + n_ * out for c, n_ in zip((x, y, z), lean))
    size, order = kit.TILE["grove_rock"], {q: k for k, q in enumerate(points)}
    faces = [tuple(order[q] for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))) for i in range(n) for j in range(n)]
    spots = list(points.values())

    def lie_on(f):
        # The painting comes from the side that a piece looks to, or it would be drawn out into hair on a gentle slope
        u, v = ((1, 2), (0, 2), (0, 1))[kit._main_axis([spots[k] for k in f])]
        return [(spots[k][u] / size, spots[k][v] / size) for k in f]

    growth.put(part, [drop(q) for q in spots], faces, "grove_rock", [lie_on(f) for f in faces], [tuple(0.95 * c * lights[w] for c in tone(q[0], q[1])) for w, q in points.items()], 30)


# Earth

GROUND = "clearing_ground"  # Earth, litter and moss blended by their heights. clearing.py says what its corners carry, blackwood.py declares it
_rough, _fine, _drift = (kit_ground.Noise(seed) for seed in (4101, 4102, 4103))  # Those of clearing.py, so that the two meet without a seam


_break, _wide = kit_ground.Noise(4104), kit_ground.Noise(4105)


def settle(X, Y, litter, moss, light):
    """No part of the land is one even carpet: moss and fallen leaves lie in patches with bare earth between them, and the ground stays darker than
    what stands on it, also where the low sun falls. For every place, in the numbers of the world."""
    patch, drift = _break(X, Y, 150), _wide(X, Y, 520)
    hold = lambda amount, place: amount * (0.1 + 0.9 * smooth(0.44, 0.6, place + 0.2 * (amount - 0.5)))
    moss = hold(moss, 0.55 * patch + 0.45 * drift)
    litter = hold(litter, 0.55 * (1 - patch) + 0.45 * _break(X + 4000, Y, 260)) * (1 - 0.5 * moss)
    return litter, moss, light * (0.68 - 0.18 * moss + 0.14 * (_wide(X + 900, Y - 2100, 340) - 0.5))


@functools.lru_cache(maxsize=None)
def soil(X, Y):
    """((litter, moss, how light), wet) at a point of the world. The reasons are those of the clearing: leaves lie in drifts and under trees,
    moss grows at water and at the foot of rock, and where something rises the ground is dark."""
    drift, patch, green = _drift(X, Y, 330), _fine(X + 300, Y - 200, 120), patches(X, Y)
    rock, brook = terrain.rock(X, Y), terrain.brook(X, Y)
    litter = max(0.95 * smooth(0.44, 0.66, drift), 0.7 * (1 - glade(X, Y))) * (0.66 + 0.6 * patch) + 0.2 * smooth(0.5, 0.75, patch)
    shore, foot = 1 - smooth(60, 420, brook), 1 - smooth(40, 330, rock)
    moss = max(0.66 * smooth(0.58, 0.78, _drift(X + 3000, Y, 250)), 0.85 * shore, 0.7 * foot, 0.5 * smooth(0.7, 1.0, green)) * (0.6 + 0.6 * _fine(X - 700, Y + 100, 80))
    light = (0.86 + 0.24 * _rough(X + 50, Y, 380)) * (1 - 0.3 * foot)
    water = max(0.9 * (1 - smooth(-40, 130, brook)), 0.8 * smooth(0.76, 0.84, _rough(X, Y + 5000, 430)) * smooth(0.3, 0.6, glade(X, Y)))
    return settle(X, Y, min(1.0, litter * (1 - 0.6 * shore)), min(1.0, moss), light), 0.5 + 0.5 * water


def earth(part, name, quad, tone):
    """A piece of open ground. tone(x, y) is how bright it is, as for every other surface. quad is in the numbers of the place."""
    ax, ay, size = *place(name), 720
    found = [soil(q[0] + ax, q[1] + ay) for q in quad]
    part.__dict__.setdefault("sway", {})[len(part.faces)] = [1 - wet for _, wet in found]  # build_stage.py writes 1 - sway into the alpha
    part.face(quad, [(q[1] / size, -q[0] / size) for q in quad], GROUND, [(litter, moss, min(1.0, light * 1.12 * tone(q[0], q[1])[0])) for ((litter, moss, light), _), q in zip(found, quad)], True)


# Walls and floors

def _cells(name, size):
    """The cells of the forest of a place as {(i, j): distance to what can be walked on}, in the numbers of the place."""
    ax, ay = AT[name]
    cells = {(i, j) for x0, y0, x1, y1 in _reaches(name) for i in range(int(x0 // size), int(x1 // size) + 1) for j in range(int(y0 // size), int(y1 // size) + 1)}
    result = {}
    @functools.lru_cache(maxsize=None)
    def nothing(a, b):
        """Whether a whole square of 4.8 m is too far away from all that can be walked on."""
        return walk((a + 0.5) * 480 + ax, (b + 0.5) * 480 + ay) > 900

    for i, j in sorted(cells):
        x, y = (i + 0.5) * size, (j + 0.5) * size
        if nothing(x // 480, y // 480):
            continue
        far = walk(x + ax, y + ay)
        if far < 300 and mine(name, x, y, size * 1.5):  # Further away there is neither a wall nor a floor
            result[i, j] = far
    return result


def _boxes(cells):
    """Cells joined into long boxes of cells: [(i0, i1, j0, j1)]."""
    left, result = set(cells), []
    for i, j in sorted(cells):
        if (i, j) not in left:
            continue
        b = j
        while (i, b) in left:
            b += 1
        a = i + 1
        while all((a, k) in left for k in range(j, b)):
            a += 1
        left -= {(p, q) for p in range(i, a) for q in range(j, b)}
        result.append((i, a, j, b))
    return result


@functools.lru_cache(maxsize=None)
def _reaches(name):
    """Rectangles that together hold everything around the clearings of a place that the open land may reach."""
    floors, (ax, ay) = _module(name).CLEARINGS, AT[name]
    grow = REACH + 1300 + max(0, LEAN.get(name, 0)) + 600
    boxes = [(f[0] - grow, f[1] - grow, f[2] + grow, f[3] + grow) for f in floors]
    for half, points, low, high in _TRAILS:
        along = [(a + (c - a) * k / 8 + dx, b + (d - b) * k / 8 + dy) for (a, b), (c, d) in zip(points, points[1:]) for k in range(9) for dx, dy in ((0, 0), (half, 0), (-half, 0), (0, half), (0, -half))]
        if any(owner(*p) == name for p in along):
            boxes.append((low[0] - ax - 500, low[1] - ay - 500, high[0] - ax + 500, high[1] - ay + 500))
    return boxes


def _box(name):
    """One rectangle around all of them."""
    boxes = _reaches(name)
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


class Room:
    """What is taken, in squares, so that a full forest is asked as quickly as an empty one. For the planters of the places."""

    SIZE = 500
    MOST_TREES = 9  # In a square of 17.5 m. The camera sees a little more than three of them, and may see 40 trees

    def crowded(self, x, y):
        """Whether the forest is full here. Otherwise the tree that is asked for is counted."""
        grid, square = self.__dict__.setdefault("_trees", {}), (x // 1750, y // 1750)
        grid[square] = grid.get(square, 0) + 1
        return grid[square] > self.MOST_TREES

    def free(self, x, y, radius):
        squares, known = self.__dict__.setdefault("_squares", ({}, [0]))
        for a, b, r in self.taken[known[0]:]:
            for i in range(int((a - r) // self.SIZE), int((a + r) // self.SIZE) + 1):
                for j in range(int((b - r) // self.SIZE), int((b + r) // self.SIZE) + 1):
                    squares.setdefault((i, j), []).append((a, b, r))
        known[0] = len(self.taken)
        return not any((x - a) ** 2 + (y - b) ** 2 <= (radius + r) ** 2 for i in range(int((x - radius) // self.SIZE), int((x + radius) // self.SIZE) + 1)
                       for j in range(int((y - radius) // self.SIZE), int((y + radius) // self.SIZE) + 1) for a, b, r in squares.get((i, j), ()))


def walls(s, name):
    """Invisible walls around everything that can be walked on."""
    size, (ax, ay) = 80, AT[name]
    # Not across the ways into the places that are still lanes
    way = lambda i, j: any(near(other, (i + 0.5) * size + ax, (j + 0.5) * size + ay) < 60 for other in SHUT)
    for i0, i1, j0, j1 in _boxes({(i, j) for (i, j), d in _cells(name, size).items() if 22 < d < 190 and not way(i, j)}):
        s.block(i0 * size, i1 * size, j0 * size, j1 * size)
    s.forest_walls = len(s.blockers)  # They come first. openwood_walls.py replaces them
    import kit_clearing as props
    for X, Y, r in HEAPS:
        if mine(name, X - ax, Y - ay):
            s.put(props.boulders(1), (X - ax, Y - ay, -20), 40, 2.6)
            for k in range(7):
                a = math.tau * k / 7
                s.put(props.boulders(1 + k % 3), (X - ax + math.cos(a) * r * 0.68, Y - ay + math.sin(a) * r * 0.68, -14), 51 * k, 1.5 + 0.2 * (k % 3))


def floors(name):
    """The forest as rectangles, for the game: where somebody may stand, and what is near."""
    size = 400
    boxes = _boxes({c for c, d in _cells(name, size).items() if d < 240})
    return [[i0 * size - 20, j0 * size - 20, i1 * size + 20, j1 * size + 20] for i0, i1, j0, j1 in boxes if (i1 - i0) * (j1 - j0) > 1]


def solid(s, name):
    """Walls around what was composed for the edge of a lane and now stands in the open land. Call it before plant()."""
    sizes, count, (ax, ay) = {}, 0, AT[name]
    for place in list(s.instances):
        x, y, z = place["at"]
        if place.get("many") or near(name, x + ax, y + ay) < 0 or walk(x + ax, y + ay) > 60:
            continue
        key = place["mesh"], round(place["yaw"] / 10)
        if key not in sizes:
            verts, c, w = s.props[place["mesh"]].verts, math.cos(math.radians(place["yaw"])), math.sin(math.radians(place["yaw"]))
            foot = [v for v in verts if -20 < v[2] < 90] if max(v[2] for v in verts) > 75 else []
            xs, ys = sorted(v[0] * c - v[1] * w for v in foot), sorted(v[0] * w + v[1] * c for v in foot)
            cut = lambda q: (q[int(len(q) * 0.1)], q[int(len(q) * 0.9)])
            sizes[key] = (*cut(xs), *cut(ys)) if foot else None
        box, k = sizes[key], place["scale"]
        if not box or max(box[1] - box[0], box[3] - box[2]) < 16 or any(b["min"][0] <= x <= b["max"][0] and b["min"][1] <= y <= b["max"][1] for b in s.blockers):
            continue
        s.block(x + box[0] * k, x + box[1] * k, y + box[2] * k, y + box[3] * k)
        count += 1
    print(f"Made solid in {name}: {count}")


def level(X, Y, radius, most=0.24):
    """Whether what is composed for a flat floor may stand here, in the numbers of the world."""
    heights = [terrain.height(X + radius * a, Y + radius * b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    return max(heights) - min(heights) < 2 * radius * most


# What is found in the glades

class Scene:
    """Places things around a middle. Everything that stands in the way gets a wall of its own."""

    def __init__(self, s, planter, x, y, rng):
        self.s, self.planter, self.x, self.y, self.rng = s, planter, x, y, rng

    def put(self, prop, dx, dy, yaw=0.0, scale=1.0, block=0, z=0.0):
        self.s.put(prop, (self.x + dx, self.y + dy, z), yaw, scale)
        if block:
            bx, by = block if isinstance(block, tuple) else (block, block)
            self.s.block(self.x + dx - bx, self.x + dx + bx, self.y + dy - by, self.y + dy + by)

    def light(self, dx, dy, z, color, candelas, radius, flicker=0.0):
        self.s.light((self.x + dx, self.y + dy, z), color, candelas, radius, flicker)

    def lamp(self, dx, dy, yaw=0.0, kind=1):
        a = math.radians(yaw)
        self.put(forest.lantern_post(kind), dx, dy, yaw, 1.0, 18)
        self.light(dx - 58 * math.cos(a) - 14, dy - 58 * math.sin(a), 160, LAMP, 11, 750, 0.12)

    def around(self, count, radius, start=0.0):
        for i in range(count):
            a = math.tau * i / count + start + self.rng.uniform(-0.12, 0.12)
            r = radius * self.rng.uniform(0.92, 1.08)
            yield r * math.cos(a), r * math.sin(a), math.degrees(a)


def evening_sun(c, sun=(2700, -1520, 1750), falls=(-700, 395, 0), cone=13.5):
    """The last light of the day, low from up the screen. Grass would show the camera its dark side there, so little of it grows in the light."""
    c.s.__dict__.setdefault("worn", []).extend((c.x + falls[0] * t, c.y + falls[1] * t, 330) for t in (0.3, 0.7, 1.1))
    c.s.light((c.x + sun[0], c.y + sun[1], sun[2]), SUN, 72000, 7500, 0.0, True, "sun")
    c.s.lights[-1].update({"toward": [c.x + falls[0], c.y + falls[1], 0], "cone": cone})


def evening_gate(c):
    """A gate of the old abbey with the last sun of the evening behind it, and the long shadows that it throws."""
    import kit_ruins as ruins
    yaw = c.rng.uniform(-5, 5)
    c.put(ruins.great_arch(1), 0, 0, yaw)
    for low, high in ((-560, -172), (172, 292), (450, 560)):
        c.s.block(c.x - 62, c.x + 62, c.y + low, c.y + high)
    for dx, dy, turn, kind in ((210, -760, 24, 1), (190, 800, -22, 2)):
        c.put(ruins.ruin_wall(kind), dx, dy, turn, 1.0, (70, 190))
    c.put(ruins.broken_pillar(1), 420, -250, 10, 1.0, 58)
    c.put(ruins.broken_pillar(2, 150), 470, 260, 40, 1.0, 58)
    c.planter.taken += [(c.x, c.y + d, 190) for d in (-700, -450, -200, 0, 200, 450, 700)]
    sun, falls = (2700, -1520, 1750), (-700, 395, 0)
    for k in range(1, 11):
        t = k / 13
        c.planter.taken.append((c.x + falls[0] + (sun[0] - falls[0]) * t, c.y + falls[1] + (sun[1] - falls[1]) * t, 250))
    evening_sun(c, sun, falls)
    c.light(330, -60, 170, SUN, 20, 900)
    c.light(-330, 190, 120, SUN, 9, 760)
    c.s.effect("mist", (c.x - 120, c.y + 40, 90), 420, (0.9, 0.6, 0.3))


def old_garden(c):
    """Somebody fenced a piece of the forest in. The gate is open."""
    import kit_ruins as ruins
    for dx, dy, turn, kind, block in ((260, -170, 0, 1, (16, 165)), (260, 170, 0, 2, (16, 165)), (95, -345, 90, 1, (165, 16)), (95, 345, 90, 2, (165, 16))):
        c.put(ruins.fence(kind), dx, dy, turn, 1.0, block)
    c.put(forest.stump(1), 60, 120, 0, 1.3, 36)
    c.put(forest.bush(2, 120), 150, -190, 10, 1.1)
    c.put(forest.bush(1), 130, 210, -12, 1.2)
    c.put(kit.candles(2), 10, 110, 0)
    c.light(30, 90, 110, LAMP, 20, 820, 0.1)
    c.light(0, 0, 430, MOON, 20, 1000)


def stone_circle(c):
    import kit_river as river
    for i, (dx, dy, _) in enumerate(c.around(7, 340)):
        if i == 3:
            c.put(river.fallen_stone(2), dx, dy, 20, block=(40, 130))
        else:
            c.put(river.menhir(1 + i % 2, 300 + 60 * (i % 2), victim=False) if dx > -120 else river.broken_stone(1 + i % 2), dx, dy, c.rng.uniform(-14, 14), 0.9, 38)
    for dx, dy in ((-60, 30), (40, -80), (90, 70)):
        c.put(river.wisp(), dx, dy, z=c.rng.uniform(70, 130))
    c.light(0, 0, 140, SPORE, 34, 900)
    c.light(-60, 0, 430, MOON, 24, 1000)


def mushroom_ring(c):
    for i, (dx, dy, _) in enumerate(c.around(11, 250)):
        c.put(forest.mushrooms(1 + i % 2, 22 + 8 * (i % 2)), dx, dy, c.rng.uniform(0, 360), c.rng.uniform(1.0, 1.6))
    for dx, dy, size in ((230, -150, 1.25), (290, 110, 1.0), (170, 210, 0.7)):
        c.put(forest.great_mushroom(1 + int(size * 4) % 2), dx, dy, c.rng.uniform(-30, 30), size, 30)
    c.light(150, 0, 120, SPORE, 44, 980)
    c.s.effect("mist", (c.x, c.y, 40), 520, (0.16, 0.5, 0.4))


def fallen_giant(c):
    c.put(forest.fallen_log(7, 420), 60, 0, c.rng.uniform(-16, 16), 1.55, (60, 300))
    c.put(forest.stump(1), 80, -430, 30, 1.7, 46)
    for i, (dx, dy, _) in enumerate(c.around(6, 190)):
        c.put(forest.mushrooms(1 + i % 2), dx * 0.5 - 60, dy * 1.5, i * 60, c.rng.uniform(0.9, 1.4))
    c.light(-80, 60, 110, SPORE, 20, 700)
    c.light(0, 0, 420, MOON, 26, 1000)


def graves(c):
    for i, (dx, dy) in enumerate(((120, -190), (150, 20), (110, 220), (-60, -120), (-40, 130))):
        c.put(forest.cairn(1 + i % 2), dx, dy, c.rng.uniform(-12, 12), c.rng.uniform(0.9, 1.1), 40)
        if i % 2 == 0:
            c.put(kit.candles(1 + i % 3), dx - 70, dy + 20, i * 50)
    c.lamp(210, -90, 0, 2)
    c.light(40, 0, 70, LAMP, 9, 620, 0.14)
    c.light(0, 0, 420, MOON, 18, 900)


def silent_saint(c):
    import kit_wilds as wilds
    c.put(wilds.saint(1 + c.rng.randint(0, 1), 430), 90, 0, c.rng.uniform(-10, 10), 1.0, 60)
    for i, (dx, dy, _) in enumerate(c.around(7, 130)):
        if dx < 60:
            c.put(kit.candles(1 + i % 3), dx, dy, i * 47)
    c.light(-50, 0, 80, LAMP, 15, 760, 0.12)
    c.light(40, 0, 470, MOON, 24, 1000)


def lantern_tree(c):
    """Somebody hangs a light into it for everyone who did not come home."""
    c.put(forest.bare_tree(4, 660), 60, 0, c.rng.uniform(-40, 40), 1.15, 34)
    c.planter.taken.append((c.x + 60, c.y, 150))
    for dx, dy, z in ((-60, -170, 210), (-30, 150, 250), (-80, 40, 300), (30, -90, 340), (40, 230, 190)):
        c.put(kit.lantern(), dx + 40, dy, c.rng.uniform(-30, 30), 1.0, z=z)
    c.put(kit.candles(2), -90, 30, 20)
    c.light(-60, 0, 230, LAMP, 30, 1100, 0.1)


def gate_of_stone(c):
    import kit_river as river
    c.put(river.trilithon(1), 90, 0, c.rng.uniform(-8, 8))
    for dy in (-185, 185):
        c.s.block(c.x + 50, c.x + 130, c.y + dy - 60, c.y + dy + 60)
    c.put(river.broken_stone(2), -180, -240, 30, 1.0, 36)
    c.put(river.broken_stone(1), -140, 260, 70, 0.9, 34)
    for dx, dy in ((60, 0), (30, 60)):
        c.put(river.wisp(), dx, dy, z=c.rng.uniform(110, 170))
    c.light(40, 0, 150, SPORE, 36, 880)


def last_camp(c):
    """A hunter's fire that still burns. Nobody sits at it."""
    c.put(forest.tent(4, "torn"), 200, 70, 8, 1.0, (110, 110))
    c.put(forest.campfire(), -40, 0, 0)
    c.s.block(c.x - 75, c.x - 5, c.y - 35, c.y + 35)
    c.s.effect("flame", (c.x - 40, c.y, 16), 130, (1.0, 0.5, 0.12))
    c.light(-70, 0, 90, FIRE, 24, 950, 0.25)
    c.put(forest.fallen_log(1), -60, -210, 86, 0.8, (110, 30))
    c.put(kit.crate(), 90, -150, 24, 0.9, 38)
    c.put(kit.barrel(), 130, -95, 0, 0.9, 32)


SCENES = (evening_gate, stone_circle, old_garden, lantern_tree, evening_gate, mushroom_ring, graves, last_camp, silent_saint, fallen_giant, gate_of_stone)


# Planting

def patches(x, y):
    """How green the open ground is, from 0.45 to 1, in large soft patches. World numbers."""
    return 0.45 + 0.55 * smooth(-0.25, 0.4, _wave(x - 300, y + 700, 1300, 2.0))


@functools.lru_cache(maxsize=None)
def camps(name):
    """Where monsters may stand in a place, and its watchfires, from the file of the world: nothing bright or high grows there.
    The spots are found after a stage was written, so a stage whose walls have changed is written twice."""
    rows = json.loads((Path(__file__).resolve().parents[2] / "Content" / "Data" / "World_BloodForest.json").read_text())
    row = next(r for r in rows if r["Id"].lower() == name)
    spots = row.get("Spots", [])
    return [(spots[i], spots[i + 1]) for i in range(0, len(spots), 2)] + [tuple(f["At"]) for f in row["Watchfires"]]


def finds(name):
    """The fires, chests and shrines of a place, which the game puts down: nothing stands on them."""
    row = next(r for r in _ROWS if r["Stage"].lower() == name)
    return [tuple(e["At"]) for key in ("Watchfires", "Chests", "Shrines") for e in row.get(key, [])]


def soft(red=False):
    """What grows knee-high: red only where the land is red, or the eye finds no monster between red and green."""
    import kit_wonders as wonders
    return [forest.bush(1), forest.bush(2, 120), forest.shrub(1), forest.shrub(2, 75)] if red else [wonders.juniper(1), wonders.juniper(2, 105), wonders.juniper(3, 55), wonders.juniper(4, 70)]


def never(x, y):
    return False


def islands(s, name, planter, seed, kinds, paved, apart=1050, red=never):
    """Breaks up the wide clearings: a tree with what grows at its foot, a heap of rocks, a piece of the old abbey, a light in the grass.
    paved(x, y) is 1 on a road."""
    import kit_ruins as ruins
    rng, done = random.Random(seed), []
    ax, ay = AT[name]
    boxes = _module(name).CLEARINGS
    rocks = [(forest.boulder(1, 78), 46), (forest.boulder(2, 55), 34)]
    for _ in range(9000):
        x0, y0, x1, y1 = rng.choice(boxes)
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if near(name, x + ax, y + ay) > -210 or paved(x, y) > 0.02 or any((x - a) ** 2 + (y - b) ** 2 < apart ** 2 for a, b in done) or not planter.free(x, y, 170):
            continue
        done.append((x, y))
        scene, dice, greens = Scene(s, planter, x, y, rng), rng.random(), soft(red(x, y))
        if dice < 0.5:
            tree, *_ = kinds(x, y, rng.random())
            size = rng.uniform(0.95, 1.35)
            scene.put(tree, 0, 0, rng.uniform(-22, 22) if "RedTree" in tree.name else rng.uniform(0, 360), size, 26 * size)
            scene.put(rng.choice(greens), -70, rng.uniform(-90, 90), rng.uniform(-20, 20), rng.uniform(0.8, 1.2))
            if rng.random() < 0.5:
                rock, half = rng.choice(rocks)
                scene.put(rock, rng.uniform(-60, 60), rng.choice((-120, 120)), rng.uniform(0, 360), 0.9, half * 0.9, -6)
            else:
                scene.put(forest.mushrooms(1), -40, rng.choice((-80, 80)), 0, 1.3)
                scene.light(-70, 0, 70, SPORE, 12, 520)
        elif dice < 0.72:
            for dx, dy, size in ((0, 0, 1.5), (-70, 95, 0.9), (40, -105, 1.1)):
                rock, half = rng.choice(rocks)
                scene.put(rock, dx, dy, rng.uniform(0, 360), size, half * size, -8)
            scene.put(rng.choice(greens), -95, -50, 0, 1.1)
        elif dice < 0.86:
            scene.put(ruins.ruin_wall(rng.randint(1, 2), 420), 0, 0, rng.uniform(-14, 14), 0.9, (38, 190))
            scene.put(rng.choice(greens), -75, rng.uniform(-120, 120), 0, 1.1)
            planter.taken += [(x, y - 130, 110), (x, y + 130, 110)]
        else:
            scene.put(forest.great_mushroom(rng.randint(1, 2)), 0, 0, rng.uniform(-30, 30), rng.uniform(0.7, 1.15), 28)
            scene.put(forest.mushrooms(2, 30), -50, 80, 40, 1.2)
            scene.light(-90, 0, 105, SPORE, 26, 880)
        planter.taken.append((x, y, 180))
    print(f"Islands of {name}: {len(done)}")



def courts(s, planter, seed, floors, edge, free, scenes, most, apart=1150):
    """Scenes on the ground of a place that stays between its walls. Each leaves a way around it. free(x, y) says where one may be."""
    rng, done, order = random.Random(seed), [], list(scenes)
    for _ in range(6000):
        x0, y0, x1, y1 = rng.choice(floors)
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if len(done) >= most or edge(x, y) > -330 or not free(x, y) or any(math.dist((x, y), d) < apart for d in done) or not planter.free(x, y, 200):
            continue
        if any(edge(x + 340 * math.cos(a), y + 340 * math.sin(a)) > 10 for a in (k * math.pi / 4 for k in range(8))):
            continue
        order.append(order.pop(0))
        order[-1](Scene(s, planter, x, y, rng))
        planter.taken.append((x, y, 250))
        done.append((x, y))
    print(f"Scenes between the walls: {[(round(x), round(y)) for x, y in done]}")


def scree(s, name, planter, seed):
    """Boulders along the foot and the edge of every rock, which would otherwise begin and end along the grid of the ground."""
    import kit_clearing as props
    rng, count, done, (ax, ay) = random.Random(seed), 0, set(), AT[name]
    stones = [props.boulders(k) for k in (1, 2, 3)]
    for x0, y0, x1, y1 in _reaches(name):
        for i in range(int(x0 // 130), int(x1 // 130) + 1):
            for j in range(int(y0 // 130), int(y1 // 130) + 1):
                if (i, j) in done:
                    continue
                done.add((i, j))
                x, y = (i + rng.random()) * 130, (j + rng.random()) * 130
                far = terrain.rock(x + ax, y + ay)
                if not -100 < far < 95 or walk(x + ax, y + ay) > 420 or not mine(name, x, y) or near(name, x + ax, y + ay) < 40 or terrain.brook(x + ax, y + ay) < 60:
                    continue
                size = rng.uniform(0.65, 1.35)
                if rng.random() < 0.8 and planter.put(rng.choice(stones), x, y, 26 * size, rng.uniform(0, 360), size, 16 * size if far > 0 else -24):  # crag() stands out of the ground
                    count += 1
                    if far > 0:
                        s.block(x - 48 * size, x + 48 * size, y - 48 * size, y + 48 * size)
    print(f"Boulders along the rock of {name}: {count}")


def sunny(s, name, x, y):
    """Whether the evening sun may fall here: no more than two in reach, and none that a neighbour does not know of."""
    X, Y = x + AT[name][0], y + AT[name][1]
    suns = [math.dist(l["toward"][:2], (x, y)) for l in s.lights if l["tag"] == "sun"]
    return min(suns, default=1e6) > 3200 and sum(d < 6500 for d in suns) < 2 and all(near(other, X, Y) - near(name, X, Y) > 1600 for other in AT if other != name)


def plant(s, name, planter, seed, kinds, keep=(), scenes=None, landmarks=(), red=never, apart=1750):
    """Fills the forest of a place. kinds(x, y, dice) gives (tree, its radius in the crown) for a point of the place.
    keep are (x, y, radius) that stay free, such as fires and chests. scenes are what is found here instead of SCENES.
    landmarks are (scene, x, y, radius), seen from far: each stands where it is put, with the view onto it kept free."""
    rng = random.Random(seed)
    ax, ay = AT[name]
    x0, y0, x1, y1 = _box(name)
    planter.taken += list(keep)
    here = lambda x, y: mine(name, x, y)
    counts = {"scenes": 0, "trees": 0, "undergrowth": 0}
    scree(s, name, planter, seed + 500)

    # The scenes first: each needs room, and lies far from the next one. The clearings have their own.
    spots, order = [], list(scenes or SCENES)
    rng.shuffle(order)
    for scene, x, y, radius in landmarks:
        if radius and (walk(x + ax, y + ay) > -250 or not planter.free(x, y, radius * 0.6) or not here(x, y)):
            print(f"PROBLEM the landmark {scene.__name__} of {name} at {x}, {y} stands in something else, or not on open ground")
        scene(Scene(s, planter, x, y, rng))
        spots.append((x, y))
        planter.taken += [(x, y, radius)] * (radius > 0) + [(x - far, y, 300) for far in range(radius, radius + 1500, 250)]
    for _ in range(5000):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not here(x, y) or walk(x + ax, y + ay) > -470 or near(name, x + ax, y + ay) < 620 or not planter.free(x, y, 430) or not level(x + ax, y + ay, 300):
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < apart ** 2 for a, b in spots):
            continue
        if getattr(order[0], "sun", order[0] is evening_gate) and not sunny(s, name, x, y):
            order.insert(2, order.pop(0))
        scene = order.pop(0)
        order.append(scene)
        spots.append((x, y))
        scene(Scene(s, planter, x, y, rng))
        # Nothing tall stands down the screen from it
        planter.taken += [(x, y, 440), (x - 420, y, 330), (x - 800, y, 260)]
        counts["scenes"] += 1

    for _ in range(42000):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not here(x, y) or walk(x + ax, y + ay) > -35 or near(name, x + ax, y + ay) < 170:
            continue
        light = glade(x + ax, y + ay)
        if rng.random() < 0.82 * light:
            continue
        tree, radius, tall, half, low = kinds(x, y, rng.random())
        scale = rng.uniform(0.8, 1.3)
        if planter.put(tree, x, y, radius * (1.0 + 1.1 * light), rng.uniform(-22, 22) if "RedTree" in tree.name else rng.uniform(0, 360), scale, tall=tall, half=half, low=low):
            side = 24 * scale
            s.block(x - side, x + side, y - side, y + side)
            counts["trees"] += 1

    rocks = [(forest.boulder(1, 78), 46), (forest.boulder(2, 55), 34)]
    low = [forest.stump(1), forest.fallen_log(1), forest.roots(1), forest.mushrooms(1), forest.mushrooms(2, 30)]
    for _ in range(26000):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not here(x, y) or walk(x + ax, y + ay) > -30 or near(name, x + ax, y + ay) < 120:
            continue
        # In drifts, with free ground between them
        if _wave(x + ax, y + ay, 800, 1.1) < rng.uniform(-0.25, 0.9):
            continue
        dice = rng.random()
        if dice < 0.2:
            rock, half = rng.choice(rocks)
            size = rng.uniform(0.8, 1.7)
            if planter.put(rock, x, y, 70 * size, rng.uniform(0, 360), size, 8, 110, 60):
                s.block(x - half * size, x + half * size, y - half * size, y + half * size)
                counts["undergrowth"] += 1
        elif dice < 0.78:
            counts["undergrowth"] += planter.put(rng.choice(soft(red(x, y))), x, y, 62, rng.uniform(-22, 22), rng.uniform(0.8, 1.5), 4, 110, 60)
        else:
            counts["undergrowth"] += planter.put(rng.choice(low), x, y, 80, rng.uniform(0, 360), rng.uniform(0.8, 1.3), 1, 70, 60)
    s.finds = spots
    for x, y in spots[len(landmarks)::2]:
        s.effect("mist", (x - 300, y + 300, 90), 640, (0.26, 0.38, 0.6))
    print(f"Open forest of {name}: {counts}")
