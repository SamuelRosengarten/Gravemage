"""The open forest around the composed places. Plain Python, no bpy.

A place used to be a lane: its clearings, and then a wall. Here the forest itself is ground that can be walked on. Everything is in the
numbers of the world, so that two neighbours agree on it: walk() is the distance to where nobody can go, and each piece of forest
belongs to the place whose clearings are nearer. The places ask level() and shade() for their ground, and plant() fills what is theirs
with trees that have trunks to walk into, glades, undergrowth, and small scenes to come across.

To open another place: add it to AT, give its stage a CLEARINGS function or an edge(), put what nobody can walk on into closed(),
and call walls(), plant() and floors() in its build as blackwood.py and wildsford.py do.
"""

import functools
import importlib
import json
import math
import random
from pathlib import Path

import kit
import kit_forest as forest

AT = {"blackwood": (0, 0), "wildsford": (0, 11700), "wildsroad": (12000, 17760), "wildshill": (8000, 34260), "redford": (3740, 18560),
      "gallowsgate": (9190, 41120)}
# Neighbours that are still lanes. Their hills reach this far, and the open forest keeps out of them.
SHUT = {"wildswall": (15000, 40400)}
LEAN = {"wildshill": 500}  # It takes more than its half from its neighbours, or four places would be in sight in its middle
HILLS = 2300
REACH = 1750

# Forest that no clearing is near enough to: (half width, points). It joins what would stay apart.
TRAILS = [(620, [(2900, 8100), (2500, 9700), (2900, 11300), (3900, 12700)]),
          # The Red Ford: the wood beyond the small arm, the island behind the village, the land up to the old road, and the way around the lair
          (1050, [(1700, 17300), (1500, 19400), (1700, 21300)]), (800, [(3350, 24650), (1900, 24600)]),
          (1300, [(9100, 18200), (8900, 21000), (8800, 25300)]), (1000, [(6500, 30200), (6500, 32500), (7100, 34000)]),
          # The field of the siege, below the outer wall
          (1800, [(8300, 43600), (8250, 46500), (8500, 49000)])]

SUN = (1.0, 0.52, 0.15)
MOON, SPORE, LAMP, FIRE = (0.42, 0.58, 1.0), (0.12, 1.0, 0.66), (1.0, 0.62, 0.28), (1.0, 0.42, 0.1)


# The air over the open forest: soft moonlight, glowing mist, and a wide glow around every flame. For LOOK of its stages.
CALM = {"Exposure": 0.8, "Fill": 1.75, "Sky": 4.6, "Moon": 6.8, "MoonColor": [0.5, 0.68, 1.0], "MoonShafts": 4.0, "Haze": 0.009, "HazeColor": [0.018, 0.034, 0.075],
        "LightShafts": 6.0, "Bloom": 2.4, "LensFlare": 0.0, "Vignette": 0.42, "Halos": 2.0, "Motes": 3.0, "MoteColor": [1.0, 0.86, 0.5], "Saturation": 1.22, "Contrast": 1.16,
        "ShadowTint": [0.9, 0.97, 1.18], "LightTint": [1.12, 1.0, 0.85]}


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


@functools.lru_cache(maxsize=None)
def _node(i, j):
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
    return min(AT, key=lambda name: near(name, x, y))


def closed(x, y):
    """How deep inside something where nobody walks, negative outside of it: water, the gorge, the grove, the hills of the shut places."""
    wood = _module("blackwood")
    deep = [1700 - math.hypot(x - 5250, y - 9250), min(x - 4500, y - 9500 - 420 * _wave(x, y, 1500), 12350 + 420 * _wave(x, y, 1700) - y)]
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
        deep.append(min(1150 - fx, fy - 9000))  # Beyond the last arm there is nothing any more
    # The Gallows Gate: the ditch and the wall, the barbican, the slope of the hanged, and what was dug into the field
    gate = _module("gallowsgate")
    gx, gy = x - AT["gallowsgate"][0], y - AT["gallowsgate"][1]
    if gx > -6000 and gy > -1400:
        deep += [min(gx - 1300, gy + 1100), min(gx - 2520, gy - 3300), gy - 9480, 95 - gate.pit(gx, gy)]
        deep[-4] = min(deep[-4], 3500 - gy)
        deep.append(150 - gate.ditch(gx, gy))
    if x > 5200 and 8500 < y < 13200:
        deep.append(900 - abs(wood.river_side(x, y)))
    deep += [HILLS - near(name, x, y) for name in SHUT]
    # The edge of the world
    deep.append(x - 24500)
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

def crag(part, quad, lie, tone):
    """A steep piece of ground as broken rock: sixteen faces with ledges and clefts instead of one flat one. They only stand out of it,
    and the flat one stays behind them, so that no gap opens towards a neighbour that is not rock."""
    part.face(quad, [lie(q) for q in quad], "cliff_rock", [tone(q[0], q[1]) for q in quad], False)
    a, b = [quad[2][k] - quad[0][k] for k in range(3)], [quad[3][k] - quad[1][k] for k in range(3)]
    normal = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    size = math.copysign(math.sqrt(sum(c * c for c in normal)) or 1.0, normal[2] or 1.0)
    normal = [c / size for c in normal]
    n = 4
    corners = quad
    points = {}
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = i / n, j / n
            a = [corners[0][k] + (corners[1][k] - corners[0][k]) * u for k in range(3)]
            b = [corners[3][k] + (corners[2][k] - corners[3][k]) * u for k in range(3)]
            x, y, z = (a[k] + (b[k] - a[k]) * v for k in range(3))
            # The same on both sides of a border, because it depends on the place alone
            rough = math.sin(x * 0.071 + z * 0.043) * math.sin(y * 0.083 - z * 0.051) + 0.6 * math.sin(x * 0.19 + 1.1 * y * 0.17 + z * 0.13)
            ledge = math.sin(z * 0.062 + 0.8 * math.sin(x * 0.011 + y * 0.013)) ** 3
            out = 9 * (rough + 1.6) + 13 * (ledge + 1)
            points[i, j] = tuple(c + n_ * out for c, n_ in zip((x, y, z), normal))
    for i in range(n):
        for j in range(n):
            face = [points[i, j], points[i + 1, j], points[i + 1, j + 1], points[i, j + 1]]
            part.face(face, [lie(q) for q in face], "cliff_rock", [tone(q[0], q[1]) for q in face], False)


# Walls and floors

def _cells(name, size, box):
    """The cells of the forest of a place as {(i, j): distance to what can be walked on}, in the numbers of the place."""
    ax, ay = AT[name]
    result = {}
    for i in range(int(box[0] // size), int(box[2] // size) + 1):
        for j in range(int(box[1] // size), int(box[3] // size) + 1):
            x, y = (i + 0.5) * size, (j + 0.5) * size
            if mine(name, x, y, size * 1.5):
                result[i, j] = walk(x + ax, y + ay)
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


def _box(name):
    """Everything around the clearings of a place that the forest may reach."""
    floors, (ax, ay) = _module(name).CLEARINGS, AT[name]
    grow = REACH + 1300
    boxes = [(f[0] - grow, f[1] - grow, f[2] + grow, f[3] + grow) for f in floors]
    boxes += [(low[0] - ax - 500, low[1] - ay - 500, high[0] - ax + 500, high[1] - ay + 500) for _, points, low, high in _TRAILS if any(owner(*p) == name for p in points)]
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
    size, box, (ax, ay) = 80, _box(name), AT[name]
    # Not across the ways into the places that are still lanes
    way = lambda i, j: any(near(other, (i + 0.5) * size + ax, (j + 0.5) * size + ay) < 60 for other in SHUT)
    for i0, i1, j0, j1 in _boxes({(i, j) for (i, j), d in _cells(name, size, box).items() if 22 < d < 190 and not way(i, j)}):
        s.block(i0 * size, i1 * size, j0 * size, j1 * size)
    s.forest_walls = len(s.blockers)  # They come first. openwood_walls.py replaces them


def floors(name):
    """The forest as rectangles, for the game: where somebody may stand, and what is near."""
    size = 400
    boxes = _boxes({c for c, d in _cells(name, size, _box(name)).items() if d < 240})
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
            scene.put(tree, 0, 0, rng.uniform(-22, 22) if "leaf_spray" in tree.materials else rng.uniform(0, 360), size, 26 * size)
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
        if not here(x, y) or walk(x + ax, y + ay) > -470 or near(name, x + ax, y + ay) < 620 or not planter.free(x, y, 430):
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
        if planter.put(tree, x, y, radius * (1.0 + 1.1 * light), rng.uniform(-22, 22) if "leaf_spray" in tree.materials else rng.uniform(0, 360), scale, tall=tall, half=half, low=low):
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
