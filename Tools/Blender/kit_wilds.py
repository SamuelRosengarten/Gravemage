"""The wild land between the strongholds, in plain Python (no bpy): the shape of the ground, its walls and planting, the few
landmarks that no other kit has, and what keeps a neighbour's scenery off this land.

A stage lists its FLOORS by hand. They are the walkable ground: what lies between them is an island, a pool or a ruin to
walk around, so that a straight line over one floor never runs into anything (the game leads the way from floor to floor).
Everything else follows from the distance to them, as in blackwood.py.
"""

import functools
import math
import random

import growth as carve
import kit
import kit_forest as forest
import kit_ground
import kit_river as river
import openwood
import rpg_mesh as shapes
import terrain
from blackwood import CRIMSON, FIRE, FLAME, LAMP, MOON, VIEW_SLOPE, _clip, _line, _room, blood, fire, moon, smooth, wobble
from kit_river import WATER_Z

Part, stone = kit.Part, kit.stone

CAMERA = {"pitch": 33, "fov": 48, "arm": 2050, "ahead": 110}
FLOOD_Z = -16.0  # The water that stands in the meadows, shallower than the river

# The walkable ground of the wild places, by hand, in the numbers of each stage: at is its place in the world, holes are the
# openings of the file of the world. They are here because each place, and both neighbouring stages, have to know all of them.
PLACES = {
    "wildsford": {"floors": [
        # The near bank: the way in from the Blackwood, four meadows around two flooded ones, and the way out to the Red Ford
        [5240, -100, 5740, 900], [3900, 700, 6400, 1700], [3500, 1500, 4400, 4400], [4200, 2550, 6100, 3250], [5500, 1500, 6400, 4600],
        [3900, 4200, 6300, 5200], [5000, 5100, 5950, 5850], [5300, 5650, 5680, 6300], [2850, 3800, 3600, 4450],
        # Over the river: the old ford and the fallen bridge
        [6000, 1330, 8250, 1730], [6000, 2640, 8250, 3140],
        # The far bank, around the drowned orchard, and a hollow behind the trees
        [7750, 900, 8900, 4600], [8800, 900, 11000, 2000], [8800, 3100, 11350, 4600], [10300, 1900, 11200, 3300], [10900, 600, 11850, 1300],
        # The toll road, up to the crossroads
        [11000, 2100, 13000, 3800], [12000, 3500, 13600, 6100],
    ], "holes": [[5240, -400, 5740, 100], [5300, 5960, 5680, 6380], [12000, 5950, 13600, 6200]]},
    "wildsroad": {"floors": [
        # From the crossroads into the field of stakes, which has a way on either side
        [0, -100, 1600, 900], [200, 700, 1500, 2200], [100, 2000, 900, 5200], [2100, 2000, 3000, 5200], [600, 2000, 2400, 2700],
        [600, 4500, 2400, 5200], [2900, 3000, 3700, 3600], [400, 5000, 1700, 6500],
        # The chapel: the road past it, the yard before it, its nave, the ways around, and a corner behind it
        [200, 6200, 1300, 8800], [1200, 6200, 3300, 6900], [1200, 6800, 2450, 7950], [2350, 7000, 3150, 7800], [1200, 7900, 2950, 8800],
        [2850, 8300, 3950, 8900], [300, 8600, 1700, 10000],
        # The burnt farm, with a way on either side
        [0, 9800, 1100, 12200], [1900, 9800, 3000, 12200], [800, 9800, 2200, 10400], [800, 11600, 2200, 12200], [300, 12000, 1700, 13400],
        # The place of execution, and on to the gallows hill
        [100, 13100, 3100, 14900], [200, 14700, 1500, 16000], [0, 15800, 1600, 16750],
    ], "holes": [[0, -200, 1600, 100], [0, 16540, 1600, 16840]]},
    "wildshill": {"bridged": True, "floors": [
        # In from the Red Ford, and the field of graves with a way on either side of the great pit
        [980, 0, 1400, 1040], [750, 800, 2000, 2300], [250, 1900, 1250, 3500], [250, 3300, 1550, 4750], [1300, 4200, 2900, 5100],
        [2150, 2900, 3100, 4400], [1700, 1950, 2900, 3000],
        # Down to the Gallows Gate, and the corner where the hangman keeps what he took
        [900, 4600, 1800, 5200], [1000, 5040, 1380, 6240], [200, 4600, 700, 5300], [-250, 5100, 500, 5750],
        # The climb, the old road from the side, and the mound of the wheels with a way around
        [2800, 2000, 4400, 3200], [4000, 140, 5600, 900], [4200, 800, 5200, 2100], [4100, 1900, 4700, 3900], [4600, 1900, 5800, 2500],
        [4600, 3400, 5800, 4100], [5500, 2300, 6200, 3850],
        # The last slope, the turn of the road and the way to the wall
        [6000, 2400, 7300, 3500], [7100, 1900, 8500, 3700], [7400, 3500, 8600, 4900], [7000, 4600, 8200, 5600], [7000, 5500, 8600, 6140],
    ], "holes": [[980, -400, 1400, 100]]},
    "wildswall": {"bridged": True, "floors": [
        # Along the foot of the wall, the drop on the camera's side. The jetty over the bones, and the breach in the wall
        [0, -100, 1600, 700], [200, 600, 1500, 2500], [-200, 2400, 900, 3800], [-850, 2900, -100, 3350], [300, 3700, 1700, 4600],
        [0, 4400, 1500, 5700], [1200, 4900, 2250, 5500], [-100, 5600, 700, 6950], [1150, 5600, 1750, 6950], [0, 6850, 1600, 7900],
        [0, 7800, 1600, 8600],
    ], "holes": []},
    "wildscastle": {"bridged": True, "floors": [
        # In from the Gallows Gate, and the forecourt around the dry fountain
        [0, 2800, 820, 4000], [600, 2700, 1100, 4060], [900, 2300, 1900, 4300], [1600, 1900, 3000, 2950], [2700, 2300, 3800, 4300],
        [1600, 3650, 3000, 4700],
        # From the wall, with the ruined stable beside it
        [1220, 0, 2820, 900], [1300, 700, 2500, 2100], [700, 100, 1350, 800],
        # The burnt market, the barricade of the guard, and on to the Red Courtyard
        [900, 4200, 2000, 5400], [3600, 4100, 4400, 5000], [1900, 4500, 3100, 5500], [2000, 5300, 3150, 6000], [1860, 5900, 3260, 8200],
        # The way to the sealed door, the stairs' yard behind it and the way on to the Blood Altar
        [3600, 2000, 4700, 3000], [4520, 2000, 5520, 3000], [5420, 1400, 6900, 4200], [5900, 4100, 6380, 4780],
    ], "holes": []},
    # The wild land of the round, made for its heights: the same rectangles as in terrain.CLEARINGS
    **{name: {"floors": [[round(v * 100 - openwood.place(name)[k % 2]) for k, v in enumerate(c)] for c in terrain.CLEARINGS[first:last]], "holes": []}
       for name, first, last in (("wildsmoor", 0, 6), ("wildsridge", 6, 13), ("wildsheath", 13, 20), ("wildsfoot", 20, 27), ("wildsmeadow", 27, 34))},
}
for _name, _place in PLACES.items():
    _place["at"] = openwood.place(_name)
PLACES["wildsheath"]["floors"].append([25600 - PLACES["wildsheath"]["at"][0], 34200 - PLACES["wildsheath"]["at"][1], 27200 - PLACES["wildsheath"]["at"][0], 43400 - PLACES["wildsheath"]["at"][1]])  # Down from the castle
PLACES["wildsfoot"]["floors"].append([22400 - PLACES["wildsfoot"]["at"][0], 28700 - PLACES["wildsfoot"]["at"][1], 24000 - PLACES["wildsfoot"]["at"][0], 30150 - PLACES["wildsfoot"]["at"][1]])  # Up to the gate
PLACES["wildsfoot"]["floors"].append([25000 - PLACES["wildsfoot"]["at"][0], 14900 - PLACES["wildsfoot"]["at"][1], 26600 - PLACES["wildsfoot"]["at"][0], 17500 - PLACES["wildsfoot"]["at"][1]])  # Up to the wall


def places_seen_from(name):
    """The floors of the other wild places, as [(rectangles, dx, dy)] for a Field."""
    ax, ay = PLACES[name]["at"]
    return [(p["floors"], ax - p["at"][0], ay - p["at"][1]) for other, p in PLACES.items() if other != name]


def nearest(x, y, shapes_list):
    return min((_room(x, y, r) for r in shapes_list), default=1e6)


def boxed(shapes_list):
    """Every shape with the rectangle around it, so that near() can skip the far ones."""
    result = []
    for r in shapes_list:
        points = r[2] if r[0] == "path" else [(r[1], r[2])] if r[0] == "round" else [(r[1], r[2]), (r[3], r[4])]
        half = r[1] if r[0] == "path" else r[3] if r[0] == "round" else 0
        result.append((min(p[0] for p in points) - half, min(p[1] for p in points) - half, max(p[0] for p in points) + half, max(p[1] for p in points) + half, r))
    return result


def near(x, y, boxes):
    """The same as nearest(), for what boxed() has made."""
    best = 1e6
    for x0, y0, x1, y1, shape in boxes:
        if x0 - x < best and x - x1 < best and y0 - y < best and y - y1 < best:
            best = min(best, _room(x, y, shape))
    return best


def floor_rooms(floors, corner=110):
    """The walkable shape of the floors: a little inside them, with round corners. The ragged edge brings it back to them."""
    return [("room", x0 + 20, y0 + 20, x1 - 20, y1 - 20, min(corner, (x1 - x0 - 40) / 2, (y1 - y0 - 40) / 2)) for x0, y0, x1, y1 in floors]


def seams(floors, reach=240):
    """Floors that only just overlap leave a notch between their round corners, and grass would grow across the way there.
    For each such pair a floor over the seam, which stays inside the two."""
    result = []
    for i, a in enumerate(floors):
        for b in floors[i + 1:]:
            over = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
            wide = [over[2] - over[0], over[3] - over[1]]
            if min(wide) < 0 or max(wide) < 200:
                continue
            across = 0 if wide[0] < wide[1] else 1
            low = max(over[across] - reach, min(a[across], b[across]))
            high = min(over[across + 2] + reach, max(a[across + 2], b[across + 2]))
            box = list(over)
            box[across], box[across + 2] = low, high
            result.append(box)
    return result


class Field:
    """The land of one place, in the numbers of its stage.

    river is [(half width, points)], pools [shape as in blackwood.ROOMS] of standing water, ways [shape] that lead over water,
    others [(module of a neighbouring stage, dx, dy)] with (x + dx, y + dy) being the same point in the neighbour's numbers.
    pits [(depth, shape)] are dry holes in the ground. seen [(floors, dx, dy)] is the walkable ground of neighbours that have no
    ground of their own to ask for. voids [(x0, y0, x1, y1)] are left to a neighbour: off the floors no land is laid there.
    level [(x0, y0, x1, y1)] is where something is built: the land does not rise there.
    """

    def __init__(self, name, ways=(), river_arms=(), pools=(), others=(), water_from=None, pits=(), seen=(), voids=(), level=()):
        self.name, self.floors = name, [list(f) for f in PLACES[name]["floors"]]
        self.wild = places_seen_from(name) + list(seen)
        self.pits, self.voids, self.level = list(pits), list(voids), list(level)
        self.rooms, self.ways = floor_rooms(self.floors), list(ways)
        if PLACES[name].get("bridged"):
            self.rooms += floor_rooms(seams(self.floors), 60)
        self.boxes = boxed(self.rooms)
        self.arms = [("path", *arm) for arm in river_arms]
        self.pools, self.others = list(pools), list(others)
        self.open = name if name in openwood.AT else None  # Its forest can be walked on, see openwood.py
        self.water_from = water_from  # No water of this place before this Y: the neighbour's river lies there, and lower
        self.dry = functools.lru_cache(maxsize=None)(self._dry)
        self.edge = functools.lru_cache(maxsize=None)(self._edge)
        self.water = functools.lru_cache(maxsize=None)(self._water)
        self.theirs = functools.lru_cache(maxsize=None)(self._theirs)
        self.ground = functools.lru_cache(maxsize=None)(self._ground)

    def _dry(self, x, y):
        """Distance to the walkable earth, negative on it."""
        return near(x, y, self.boxes) + 26 * wobble(x, y)

    def _edge(self, x, y):
        """Distance to all walkable ground, with what leads over the water."""
        return min(self.dry(x, y), nearest(x, y, self.ways) + 8 * wobble(x, y)) if self.ways else self.dry(x, y)

    def _water(self, x, y):
        """Distance to the river, negative in it."""
        best = min((_line(x, y, arm[2]) - arm[1] for arm in self.arms), default=1e6)
        if self.water_from is not None:
            best = max(best, self.water_from - y)
        return best + 46 * wobble(x * 0.7, y * 0.7)

    def pool(self, x, y):
        return nearest(x, y, self.pools) + 34 * wobble(x * 1.3 + 50, y * 1.3)

    def void(self, x, y):
        """Whether this is ground that a neighbour draws."""
        return any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in self.voids) and self.dry(x, y) > 0

    def pit(self, x, y):
        """Distance to the nearest pit, negative in it."""
        return min((_room(x, y, shape) for _, shape in self.pits), default=1e6) + 30 * wobble(x * 1.4, y * 1.4 + 70)

    def _theirs(self, x, y):
        """Distance to the walkable ground of the neighbours."""
        return min(min((m.edge(x + dx, y + dy) for m, dx, dy in self.others), default=1e6), self.wild_near(x, y))

    def wild_near(self, x, y):
        return min((math.hypot(max(x0 - x - dx, 0, x + dx - x1), max(y0 - y - dy, 0, y + dy - y1)) for rects, dx, dy in self.wild for x0, y0, x1, y1 in rects), default=1e6)

    def walk(self, x, y):
        """Distance to everything that can be walked on, with the open forest."""
        at = openwood.AT[self.open] if self.open else (0, 0)
        return openwood.walk(x + at[0], y + at[1]) if self.open else self.edge(x, y)

    def mine(self, x, y, over=0.0):
        return not self.open or openwood.mine(self.open, x, y, over)

    def outward(self, x, y, field=None):
        field = field or (lambda a, b: min(self.dry(a, b), max(self.walk(a, b), 0.0))) if self.open else field or self.dry
        dx, dy = field(x + 20, y) - field(x - 20, y), field(x, y + 20) - field(x, y - 20)
        size = math.hypot(dx, dy) or 1.0
        return dx / size, dy / size

    def _ground(self, x, y):
        d = self.dry(x, y)
        if d <= 0:
            return 0.0
        if self.open and self.edge(x, y) > 0:
            d = min(d, self.walk(x, y))
            if d <= 0:
                return openwood.under(self.open, x, y)
        gx, gy = self.outward(x, y)
        hill = 0.88 * gx - 0.47 * gy
        h = d * (0.3 if hill > 0 else 0.45) * hill
        h = 380 * math.tanh(h / 380) + min(1, d / 260) * 24 * wobble(x * 1.7 + 90, y * 1.7)
        w = self.water(x, y)
        h = min(h, 20 + 0.42 * max(0.0, w))
        h += (-200 - h) * smooth(270, -70, w)
        if self.pools:
            h += (-62 - h) * smooth(90, -70, self.pool(x, y))
        for depth, shape in self.pits:
            h += (depth - h) * smooth(90, -90, _room(x, y, shape) + 30 * wobble(x * 1.4, y * 1.4 + 70))
        h = max(h, -1.6 * d) if h < 0 else h
        h = min(h, 0.0) if self.edge(x, y) < 30 or any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in self.level) else h
        # A neighbour's land wins wherever this one is not walked on
        for m, dx, dy in self.others:
            near = m.edge(x + dx, y + dy)
            if near < 1500 and near < d + 200:
                h = min(h, m.ground(x + dx, y + dy) - 16)
        near = self.wild_near(x, y)
        if near < 900:
            h = min(h, 0.45 * near - 16)
        # Two lands over each other must not lie at the very same height
        return h - 3 if near < d else h

    def hides(self, x, y, top, half=30, low=0.0):
        """As in blackwood.py: whether something would stand between the camera and walkable ground, here or next door."""
        if top <= 25:
            return False
        a, b = max(0.0, low) * VIEW_SLOPE * 0.8, top * VIEW_SLOPE
        if min(self.edge(x, y), self.theirs(x, y)) > math.hypot(b, half) + 110:
            return False
        steps = max(2, int((b - a) / 45))
        return any(min(self.edge(px, y + side), self.theirs(px, y + side)) < -55 for i in range(steps + 1) for px in (x + a + (b - a) * i / steps,) for side in (-half, 0, half))


# The ground, the water and the walls

def tiles(s):
    parts = {}

    def part(x, y, name):
        key = f"{name}{int((x + 6000) // 3200)}_{int((y + 6000) // 3200)}"
        if key not in parts:
            parts[key] = s.part(key)
        return parts[key]

    return part


def uv_of(p, size):
    return (p[1] / size, -p[0] / size)


def land(s, field, box, roads=(), reach=2700, step=105, tone_of=1.0, surface=None, paving_of="forest_road", outside=1.0):
    """box (x0, y0, x1, y1) around everything walkable. roads are [(points, half width)] of old paving."""
    part = tiles(s)

    def tone(x, y):
        d, w = field.dry(x, y), wobble(x * 0.35, y * 0.35)
        v = 0.8 + 0.18 * min(1.0, max(0.0, -d) / 260) if d < 0 else 0.76 - 0.34 * min(1.0, d / 460)
        v = openwood.shade(field.open, x, y, v) if field.open else v
        v *= tone_of * (0.94 + 0.06 * w) * (1.0 if d < 0 else outside)
        return (v, v * (0.955 + 0.025 * w), v)

    x0, y0, x1, y1 = box
    far, rock = 2000 if field.open else 0, openwood.Rock(field.name, field.ground, step)
    for i in range(int((x0 - reach - far) // step), int((x1 + reach + far) // step) + 1):
        for j in range(int((y0 - reach - far) // step), int((y1 + reach + far) // step) + 1):
            x, y = i * step, j * step
            middle = field.dry(x + step / 2, y + step / 2)
            if field.open and middle > 0:
                wild = field.walk(x + step / 2, y + step / 2)
                if not field.mine(x, y, 260):
                    continue
                middle = min(middle, wild + 1000)
            if middle > reach or field.void(x + step / 2, y + step / 2):
                continue
            quad = [(q, w, field.ground(q, w)) for q, w in ((x, y), (x + step, y), (x + step, y + step), (x, y + step))]
            if max(q[2] for q in quad) < WATER_Z - 30 and field.water(x, y) < 0:
                continue
            steep = max(q[2] for q in quad) - min(q[2] for q in quad) > step * 0.8
            wet = field.water(x + step / 2, y + step / 2) < 210 or (field.pools and field.pool(x + step / 2, y + step / 2) < 120)
            if field.pits and field.pit(x + step / 2, y + step / 2) < 90:
                steep, wet = False, False  # The sides of a grave are earth, not rock
            material = "cliff_rock" if steep else "swamp_mud" if wet else surface(x + step / 2, y + step / 2) if surface else "forest_floor"
            if not (field.pits and field.pit(x + step / 2, y + step / 2) < 90) and field.water(x, y) > 0 and rock.lay(part(x, y, "Ground"), i, j, tone):
                continue
            if material == "forest_floor" and field.open:
                openwood.earth(part(x, y, "Ground"), field.name, quad, tone)
                continue
            lie = (lambda q: uv_of(q, kit.TILE[material])) if not steep else (lambda q: ((q[0] + q[1]) / kit.TILE[material], q[2] / kit.TILE[material]))
            part(x, y, "Ground").face(quad, [lie(q) for q in quad], material, [tone(q[0], q[1]) for q in quad], True)

    step = 62
    for points, half in roads:
        paving = lambda x, y: max(_line(x, y, points) - half - 46 * wobble(x * 2.3, y * 2.3), field.edge(x, y) + 45)
        seen = set()
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            for i in range(int((min(ax, bx) - half - 120) // step), int((max(ax, bx) + half + 120) // step) + 1):
                for j in range(int((min(ay, by) - half - 120) // step), int((max(ay, by) + half + 120) // step) + 1):
                    if (i, j) in seen:
                        continue
                    seen.add((i, j))
                    x, y = i * step, j * step
                    corners = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]
                    values = [paving(*c) for c in corners]
                    if min(values) < 0 and field.water(x, y) > 30:
                        shape = [(q[0], q[1], 1.3) for q in _clip(corners, values)]
                        if len(shape) > 2:
                            part(x, y, "Road").face(shape, [uv_of(q, kit.TILE[paving_of]) for q in shape], paving_of, [tone(q[0], q[1]) for q in shape])

    step = 240
    for i in range(int((x0 - reach) // step), int((x1 + reach) // step) + 1):
        for j in range(int((y0 - reach) // step), int((y1 + reach) // step) + 1):
            x, y = i * step, j * step
            if field.dry(x + 120, y + 120) > reach + 200:
                continue
            for z, there in ((WATER_Z - 1, field.water), (FLOOD_Z, field.pool if field.pools else None)):
                if there and min(there(x + a, y + b) for a in (0, 120, 240) for b in (0, 120, 240)) < 90:
                    quad = [(x, y, z), (x + step, y, z), (x + step, y + step, z), (x, y + step, z)]
                    part(x, y, "River").face(quad, [(q[1] / 560, -q[0] / 560) for q in quad], "blood_water")


def borders(s, field, box):
    """Invisible walls: cells along the edge, joined into long boxes."""
    if field.open:
        openwood.walls(s, field.open)
        return
    size, runs = 80, {}
    first, last = [int((box[k] - 600) // size) for k in (0, 1)], [int((box[k + 2] + 600) // size) + 1 for k in (0, 1)]
    for i in range(first[0], last[0]):
        row, j = [], first[1]
        while j < last[1]:
            k = j
            while k < last[1] and 22 < field.edge((i + 0.5) * size, (k + 0.5) * size) < 190 and field.theirs((i + 0.5) * size, (k + 0.5) * size) > 60:
                k += 1
            if k > j:
                row.append((j, k))
            j = max(k, j + 1)
        runs[i] = row
    done = set()
    for i, row in runs.items():
        for span in row:
            if (i, span) in done:
                continue
            k = i
            while span in runs.get(k, ()):
                done.add((k, span))
                k += 1
            s.block(i * size, k * size, span[0] * size, span[1] * size)


# Placing things

class Planter(openwood.Room):
    """Every place is tried and kept only if it stands free and hides nothing."""

    def __init__(self, s, field, seed):
        self.s, self.field, self.rng, self.taken = s, field, random.Random(seed), []

    def put(self, prop, x, y, radius, yaw=0.0, scale=1.0, sink=0.0, tall=None, half=30, low=0.0, z=None):
        z = self.field.ground(x, y) - sink if z is None else z
        if self.field.void(x, y) or not self.free(x, y, radius) or (tall and self.field.hides(x, y, z + tall * scale, half * scale, z + low * scale)):
            return False
        if tall and tall >= 450 and self.crowded(x, y):
            return False
        self.taken.append((x, y, radius))
        self.s.put(prop, (x, y, z), yaw, scale)
        return True

    def clear(self, x, y, half=240, reach=900):
        """Keeps the view onto a landmark free: nothing is planted down the screen from it."""
        self.taken += [(x - far, y, half) for far in range(0, reach + 1, 150)]

    def stand(self, prop, x, y, yaw=0.0, scale=1.0, radius=60, block=0, z=None):
        """A prop with its place reserved. block is half the side of the wall around it, or a pair of halves."""
        self.s.put(prop, (x, y, self.field.ground(x, y) if z is None else z), yaw, scale)
        self.taken.append((x, y, radius))
        if block:
            bx, by = block if isinstance(block, tuple) else (block, block)
            self.s.block(x - bx, x + bx, y - by, y + by)

    def lamp(self, x, y, yaw=0.0, kind=1, shadows=False, candelas=11):
        a, z = math.radians(yaw), max(self.field.ground(x, y), WATER_Z - 20)
        self.s.put(forest.lantern_post(kind), (x, y, z), yaw)
        self.s.light((x - 58 * math.cos(a) - 14, y - 58 * math.sin(a), z + 160), LAMP, candelas, 750, 0.12, shadows)
        self.taken.append((x, y, 40))
        if self.field.edge(x, y) < 0:
            self.s.block(x - 18, x + 18, y - 18, y + 18)


def woods(s, planter, box, density, kinds, tries, seed_gap=105):
    """density(x, y) from 0 (open) to 1 (forest), kinds(x, y, dice) -> (prop, radius, tall, half, low) or None."""
    field, rng = planter.field, planter.rng
    x0, y0, x1, y1 = box
    for _ in range(tries):
        far = 2000 if field.open else 0
        x, y = rng.uniform(x0 - 1700 - far, x1 + 2100 + far), rng.uniform(y0 - 1700 - far, y1 + 1700 + far)
        d = field.walk(x, y)
        if not seed_gap < d < 2100 or field.edge(x, y) < seed_gap or not field.mine(x, y) or field.theirs(x, y) < 520 or rng.random() > density(x, y) * (1.0 - d / 2700):
            continue
        if field.water(x, y) < 130 or (field.pools and field.pool(x, y) < 130):
            continue
        prop, radius, tall, half, low = kinds(x, y, rng.random())
        yaw = rng.uniform(-22, 22) if prop.name.startswith(("RedTree", "Bush", "Shrub")) else rng.uniform(0, 360)
        planter.put(prop, x, y, radius, yaw, rng.uniform(0.82, 1.18), tall=tall, half=half, low=low)


def hedges(s, planter, box, tries, stumps=True):
    """What grows and lies along the edge of the walkable ground."""
    field, rng = planter.field, planter.rng
    bushes, shrubs = openwood.soft()[:2], openwood.soft()[2:]
    rocks, briar = [forest.boulder(1, 78), forest.boulder(2, 55)], [forest.brambles(1), forest.brambles(2, 260, 135)]
    wood = [forest.stump(1), forest.fallen_log(1)]
    x0, y0, x1, y1 = box
    for _ in range(tries):
        x, y = rng.uniform(x0 - 400, x1 + 400), rng.uniform(y0 - 400, y1 + 400)
        d = field.edge(x, y)
        if field.open and (not field.mine(x, y) or (d < 320 and wobble(x * 0.45 + 40, y * 0.45) < 0.2)):
            continue  # Wide gaps to walk out through
        if not 8 < d < 320 or field.theirs(x, y) < 140 or field.water(x, y) < 60 or (field.pools and field.pool(x, y) < 60):
            continue
        gx, gy = field.outward(x, y, field.edge)
        yaw, dice = math.degrees(math.atan2(gy, gx)), rng.random()
        if dice < 0.22:
            size = rng.uniform(0.6, 1.2)
            if planter.put(rng.choice(rocks), x, y, 66, rng.uniform(0, 360), size, 6, 80, 60) and field.walk(x, y) < 0:
                s.block(x - 36 * size, x + 36 * size, y - 36 * size, y + 36 * size)
        elif dice < 0.28 and d > 40 and stumps:
            planter.put(rng.choice(wood), x, y, 100, rng.uniform(-40, 40), rng.uniform(0.8, 1.1), 2, 70, 90)
        elif dice < 0.48:
            planter.put(rng.choice(bushes), x, y, 88, rng.uniform(-22, 22), rng.uniform(0.7, 1.3), 6, 95, 80)
        elif dice < 0.62 and field.walk(x, y) > 0:
            planter.put(rng.choice(briar), x, y, 110, yaw + rng.uniform(-14, 14), rng.uniform(0.8, 1.2), 0, 110, 60)
        elif dice < 0.8:
            planter.put(rng.choice(shrubs), x, y, 46, rng.uniform(-22, 22), rng.uniform(0.7, 1.2), 0, 45, 30)


def rim(s, planter, shape_of, box, tries, seed=3):
    """Reeds, posts and pale stones around water. shape_of(x, y) is the distance to it."""
    field, rng = planter.field, random.Random(seed)
    reeds, posts = [river.reeds(1, 140, 130), river.reeds(2, 110, 95), river.reeds(3, 90, 60)], [river.mooring(1, 110), river.mooring(2, 80)]
    stones, wattles = [river.bank_stone(1), river.bank_stone(2, 45)], [river.wattle(1), river.wattle(2, 160)]
    x0, y0, x1, y1 = box
    for _ in range(tries):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        w, d = shape_of(x, y), field.edge(x, y)
        if not -90 < w < 40 or d < 25 or field.theirs(x, y) < 250:
            continue
        dice, z = rng.random(), max(field.ground(x, y), WATER_Z)
        if dice < 0.5:
            prop = rng.choice(reeds)
            planter.put(prop, x, y, 62, rng.uniform(-18, 18), rng.uniform(0.75, 1.15), z=z - 12, tall=130 if prop.name.endswith("1") else 90, half=80)
        elif dice < 0.66:
            planter.put(rng.choice(stones), x, y, 70, rng.uniform(0, 360), rng.uniform(0.7, 1.15), z=z, tall=40)
        elif dice < 0.74:
            planter.put(rng.choice(wattles), x, y, 120, math.degrees(math.atan2(*field.outward(x, y, shape_of)[::-1])), 1.0, z=z - 6, tall=60, half=100)
        elif dice < 0.79:
            planter.put(rng.choice(posts), x, y, 55, rng.uniform(0, 360), 1.0, z=z, tall=120)


FLOWER = {"wildsford": ("aster1", "aster2"), "wildsroad": ("nightshade",), "wildshill": ("thistle2",),
          "wildsmoor": ("aster1",), "wildsridge": ("thistle2",), "wildsheath": ("thistle2",), "wildsfoot": ("nightshade",), "wildsmeadow": ("aster1", "aster2")}
PALE = ("wildshill", "wildsridge", "wildsheath")  # Bare heights under pale grass


def growth(s, field, box, seed, paved=lambda x, y: 0.0, wine=lambda x, y: 0.12):
    """One grass and one hue over the open ground. Flowers only at the edges."""
    accents, shore = ("fern", "thistle", "umbel", "aster", "bramble"), ("reeds", "fern", "toad", "thistle", "reeds")

    def mood(x, y):
        if field.open:
            # One hue for each place, and one flower: dark green below, pale grass on the bare hill
            pale = field.open in PALE
            return kit_ground.Mood(ash=1.0 if pale else 0.0, wine=0.0, murk=0.0 if pale else 1.0, accents=FLOWER[field.open], tone=0.5 if pale else 0.66, trodden=0.9 * paved(x, y),
                                   lush=openwood.patches(x + openwood.AT[field.open][0], y + openwood.AT[field.open][1]))
        return kit_ground.Mood(ash=0.24, wine=wine(x, y), murk=1.0, accents=shore if field.water(x, y) < 330 else accents, tone=0.66, trodden=0.75 * paved(x, y))

    def height(x, y):
        z = field.ground(x, y)
        # Nothing grows on the stones of the bridge and the ford, nor in the water
        if any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in getattr(s, "puddles", ())) or field.void(x, y) or field.pits and field.pit(x, y) < 40 or field.theirs(x, y) < 60 and field.edge(x, y) > 0 or field.water(x, y) < 20 and (field.edge(x, y) > 0 or field.dry(x, y) > 0) or z < FLOOD_Z - 6:
            return None
        return z + (1.3 if field.edge(x, y) < 0 else 0.0)

    if field.open:
        lush = lambda x, y: field.edge(x, y) if field.edge(x, y) < 200 else min(field.edge(x, y), 200 + max(0.0, field.walk(x, y)))
        here = lambda x, y: height(x, y) if field.edge(x, y) < 60 or field.mine(x, y) else None
        kit_ground.strew(s, seed, (box[0] - 2400, box[1] - 2400, box[2] + 2400, box[3] + 2400), lush, here, mood, step=27.0, reach=700.0, camps=openwood.camps(field.open), finds=s.finds)
        return
    kit_ground.strew(s, seed, (box[0] - 500, box[1] - 500, box[2] + 500, box[3] + 500), field.edge, height, mood, reach=700.0)


def box_of(name):
    """The rectangle around the clearings of a place."""
    floors = PLACES[name]["floors"]
    return min(f[0] for f in floors), min(f[1] for f in floors), max(f[2] for f in floors), max(f[3] for f in floors)


def compose(field, seed, kinds, places=(), roads=(), landmarks=(), scenes=None, keep=(), apart=1750, surface=None, paved=lambda x, y: 0.0, hedge=6000, after=()):
    """A whole place of the wild land of the round. Everything is in the numbers of its stage, and flat: lift() raises it at the end.

    places are functions (s, planter) that put down what was composed. landmarks, scenes, kinds and keep are those of openwood.plant().
    roads are [(points, half width)] of old paving, paved(x, y) is 1 on them. after are functions (s, planter) for lights that must not be thinned.
    Fires, chests and shrines of the file of the world stay free by themselves. Nothing tall belongs down the screen from a way.
    """
    from courtyard import Stage
    name, box = field.open, box_of(field.open)
    random.seed(seed)
    s = Stage()
    planter = Planter(s, field, seed + 1)
    land(s, field, box, roads, surface=surface)
    borders(s, field, box)
    planter.taken += [(x, y, 150) for x, y in openwood.finds(name)]
    openwood.brooks(s, name, planter)
    for put in places:
        put(s, planter)
    openwood.plant(s, name, planter, seed + 2, kinds, keep=keep, scenes=scenes, landmarks=landmarks, apart=apart)
    hedges(s, planter, box, hedge)
    thin_lights(s, PLACES[name]["floors"] + openwood.floors(name))
    for put in after:
        put(s, planter)
    kit_ground.hang(s)
    growth(s, field, box, seed + 3, paved)
    openwood.lift(s, name)
    return s


# What a view may cost

# What the camera sees of the ground from about 28 and from 37 m, around a player: from and to up the screen, half its width there
VIEWS = ((-740, 2370, 960, 2150), (-1040, 3160, 1300, 2900))


def seen_from(px, py, at, far):
    low, high, narrow, wide = VIEWS[far]
    x = at[0] - px
    return low <= x <= high and abs(at[1] - py) <= narrow + (wide - narrow) * (x - low) / (high - low)


def thin_lights(s, floors, most=(6, 7), shadows=1):
    """Takes lights away until no view has more than `most` (at 28 and at 37 m) and `shadows` with shadows. The game adds a watchfire.

    The gaps in the crowns go first: they light open ground, which is meant to be dark. The last to go are the large lamps of the
    landmarks. A lamp that loses its light still glows. What is left shines a little wider for it.
    """
    worth = lambda l: l["candelas"] * l["radius"] * (0.25 if tuple(l["color"]) == MOON else 1.0)
    stands = [(x, y) for x0, y0, x1, y1 in floors for x in range(x0, x1 + 1, 200) for y in range(y0, y1 + 1, 200)]
    for far, limit in ((1, most[1]), (0, most[0])):
        for px, py in stands:
            inside = sorted((l for l in s.lights if l["tag"] != "sun" and seen_from(px, py, l["at"], far)), key=worth)
            for l in inside[:max(0, len(inside) - limit)]:
                s.lights.remove(l)
    for px, py in stands:
        casting = sorted((l for l in s.lights if l["shadows"] and l["tag"] != "sun" and seen_from(px, py, l["at"], 1)), key=worth)
        for l in casting[:max(0, len(casting) - shadows)]:
            l["shadows"] = False
    for l in s.lights:
        if l["tag"] != "sun":
            l["radius"], l["candelas"] = round(l["radius"] * 1.25), round(l["candelas"] * 1.35, 1)


# What keeps the neighbours off this land

NEIGHBOURS = {name: openwood.place(name) for name in ("blackwood", "redford", "gallowsgate")}
DOORWAY_AT = {"bloodaltar": openwood.place("bloodaltar")}
# Only these places press on the neighbour (all of them when left out), and these of its parts are masonry that stays whole
PRESSING = {"gallowsgate": ("wildshill", "wildsheath")}
SPARED = {"gallowsgate": ("Gatehouse", "BarbicanWalls", "ChainedKeeper")}


def claims(names=()):
    """The floors of the wild places and the holes that lead into them, in the numbers of the world."""
    return [(x0 + p["at"][0], y0 + p["at"][1], x1 + p["at"][0], y1 + p["at"][1]) for name, p in PLACES.items() if not names or name in names for x0, y0, x1, y1 in p["floors"] + p["holes"]]


# A neighbour of masonry is not pressed down: only what stands inside these boxes (world numbers) is taken out of it
DOORWAYS = {"bloodaltar": [(29680, 30100, 30160, 30780)]}  # The way from the forecourt to the Blood Altar


def _doorway(s, neighbour):
    at_x, at_y = DOORWAY_AT[neighbour]
    boxes = [(x0 - at_x, y0 - at_y, x1 - at_x, y1 - at_y) for x0, y0, x1, y1 in DOORWAYS[neighbour]]
    inside = lambda x, y: any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in boxes)
    for p in s.parts:
        keep = [i for i, f in enumerate(p.faces) if not (max(p.verts[k][2] for k in f) > 24 and inside(sum(p.verts[k][0] for k in f) / len(f), sum(p.verts[k][1] for k in f) / len(f)))]
        if len(keep) < len(p.faces):
            for key in ("faces", "uvs", "colors", "materials", "smooth"):
                values = getattr(p, key)
                setattr(p, key, [values[i] for i in keep])
    s.instances[:] = [i for i in s.instances if i.get("many") or not (i["at"][2] > -30 and inside(i["at"][0], i["at"][1]))]
    return s


def give_way(s, neighbour):
    """For a neighbouring stage, at the end of its build(): takes its land, props and plants off the floors of the wild places.

    Their own walkable ground is not touched: everything removed stood on ground that now belongs to the wild land.
    """
    if neighbour in DOORWAYS:
        return _doorway(s, neighbour)
    ax, ay = NEIGHBOURS[neighbour]
    boxes = [(x0 - ax, y0 - ay, x1 - ax, y1 - ay) for x0, y0, x1, y1 in claims(PRESSING.get(neighbour, ()))]
    low = [min(b[k] for b in boxes) - 900 for k in (0, 1)]
    high = [max(b[k + 2] for b in boxes) + 900 for k in (0, 1)]

    @functools.lru_cache(maxsize=None)
    def out(x, y):
        return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for x0, y0, x1, y1 in boxes)

    def inside(x, y, grow, tall=0.0):
        """Whether it stands on a floor, or so close below one on the screen that its height would cover it."""
        if not (low[0] <= x <= high[0] and low[1] <= y <= high[1]):
            return False
        return any(out(round(x + reach), round(y)) <= grow for reach in (0.0, tall * 0.5, tall, tall * VIEW_SLOPE))

    @functools.lru_cache(maxsize=None)
    def limit(x, y):
        """How high the neighbour's land may stand here. Down the screen of a floor it stays low, or it would cover the way."""
        return min(-14.0 + (0.22 if x < x0 else 0.5) * max(0.0, math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) - 20) for x0, y0, x1, y1 in boxes)

    for p in s.parts:
        if p.name.startswith("River") or p.name in ("Oak", "SleepingBrood") + SPARED.get(neighbour, ()):
            continue
        for i, v in enumerate(p.verts):
            if low[0] <= v[0] <= high[0] and low[1] <= v[1] <= high[1]:
                most = limit(round(v[0]), round(v[1]))
                if v[2] > most:
                    p.verts[i] = (v[0], v[1], most)
    kept, sizes = [], {}
    for place in s.instances:
        name = place["mesh"]
        if name not in sizes:
            verts = s.props[name].verts
            sizes[name] = max(v[2] for v in verts), sorted(math.hypot(v[0], v[1]) for v in verts)[int(len(verts) * 0.9)]
        top, wide = sizes[name]
        if place.get("many"):
            rows = [place["many"][i:i + 6] for i in range(0, len(place["many"]), 6)]
            rows = [r for r in rows if not inside(r[0], r[1], 10)]
            # What is left rides down with the ground
            rows = [[r[0], r[1], min(r[2], limit(round(r[0]), round(r[1])) + 14), *r[3:]] if low[0] <= r[0] <= high[0] and low[1] <= r[1] <= high[1] else r for r in rows]
            if rows:
                kept.append({**place, "at": rows[0][:3], "yaw": rows[0][3], "scale": rows[0][4], "many": [c for r in rows for c in r]})
            continue
        x, y, z = place["at"]
        if low[0] <= x <= high[0] and low[1] <= y <= high[1]:
            z = min(z, limit(round(x), round(y)) + 14)
        if not inside(x, y, wide * place["scale"] * 0.7, max(0.0, z + top * place["scale"]) if top * place["scale"] > 90 else 0.0):
            kept.append({**place, "at": [x, y, z]})
    s.instances[:] = kept
    s.fx[:] = [e for e in s.fx if e["kind"] == "mist" or not inside(e["at"][0], e["at"][1], 0)]
    return s


# The few landmarks that no kit has

def post(p, x, y, z0, z1, thick, tint=forest.OLD_WOOD):
    carve.cut(p, (thick, thick, z1 - z0), "wood_planks", (x, y, (z0 + z1) / 2), (0, 0, 0), tint=tint)


def slab(p, x, y, z, sx, sy, sz, yaw=0.0, tilt=(0, 0), material="wall_trim", shade=1.0):
    carve.cut(p, (sx, sy, sz), material, (x, y, z), (tilt[0], tilt[1], yaw), tint=(shade,) * 3)


def toll_tower():
    """A stone foot, a timber room over it with a lit window, a steep roof and a great lamp. Faces -X. About 700 high."""
    random.seed(811)
    p = Part("TollTower")
    for a, b in (((-140, -140), (140, -140)), ((140, -140), (140, 140)), ((140, 140), (-140, 140)), ((-140, 140), (-140, -140))):
        kit.wall(p, a, b, 270, 46, -20)
    kit.arch(p, (-165, 0, 96), 56, 22, 90, 7, 30)
    p.card("door_wood", (-173, 0, -22), 132, 172)
    for y in (-170, -60, 60, 170):
        post(p, -172, y, 250, 300, 22)
    carve.cut(p, (350, 370, 18), "wood_planks", (0, 0, 300), tint=forest.OLD_WOOD)
    for x in (-130, 130):
        for y in (-140, 0, 140):
            post(p, x, y, 300, 470, 24)
    for k in range(11):
        y = -135 + k * 27
        for x in (-128, 128):
            if not (x < 0 and abs(y) < 50):
                carve.cut(p, (8, 25, 165), "wood_planks", (x, y, 388), tint=forest.OLD_WOOD)
    for k in range(9):
        x = -108 + k * 27
        for y in (-140, 140):
            carve.cut(p, (25, 8, 165), "wood_planks", (x, y, 388), tint=forest.OLD_WOOD)
    p.add(shapes.box(6, 86, 86, 0.0), "lamp", (-122, 0, 392), tint=(0.55, 0.32, 0.16))
    for y in (-46, 0, 46):
        post(p, -130, y, 346, 440, 9)
    for z in (343, 392, 441):
        carve.cut(p, (12, 112, 10), "wood_planks", (-131, 0, z), tint=forest.OLD_WOOD)
    kit.gable_roof(p, (0, 0, 478), 260, 290, 200, 0, 46)
    post(p, 0, 0, 660, 760, 14)
    carve.turned(p, shapes.tube([(-150, 150, 430), (-240, 190, 450)], [8, 6], 7), "wood_planks", tint=forest.OLD_WOOD)
    rng = random.Random(811)
    carve.links(p, (-240, 190, 448), (-240, 190, 418), rng, 12)
    carve.lantern(p, (-240, 190, 360), rng, 1.75)
    flag = [(-184, -165, 268), (-184, -75, 268), (-186, -84, 90), (-186, -126, 130), (-186, -160, 70)]
    p.face(flag, [(0, 0), (0.6, 0), (0.55, 1), (0.3, 0.8), (0, 1)], "tent_cloth", [(0.5, 0.06, 0.06)] * 5)
    return p


def saint(seed=1, height=400):
    """A stone pillar with a hooded saint who lost their face, and a lantern at their feet. Faces -X."""
    random.seed(830 + seed)
    p, rng = Part(f"Saint{seed}"), random.Random(830 + seed)
    for size, z in ((150, 14), (118, 40), (92, 66)):
        # Every step is laid of four stones
        for i in range(4):
            a = math.pi / 2 * i
            carve.ashlar(p, (size / 2 + 6, size / 2 - 7, 28), (math.cos(a) * size / 4 + math.sin(a) * size / 4, math.sin(a) * size / 4 - math.cos(a) * size / 4, z), (rng.uniform(-1, 1), rng.uniform(-1, 1), math.degrees(a)), rng, tint=(0.9, 0.9, 0.92))
    h = height - 150
    courses = max(2, round((h - 82) / 44))
    for i in range(courses):
        each = (h - 82) / courses
        carve.ashlar(p, (55, 55, each - 1), (rng.uniform(-1, 1), rng.uniform(-1, 1), 81 + each * (i + 0.5)), (0, 0, seed % 2 * 2 + rng.uniform(-1.5, 1.5)), rng, "wall_trim", (0.86, 0.85, 0.9))
    for size, z, thick in ((66, h - 1, 9), (78, h + 7, 9), (88, h + 16, 11)):
        carve.ashlar(p, (size, size, thick), (0, 0, z), (0, 0, 0), rng, chips=1, tint=(0.92, 0.92, 0.95))
    # The robe falls in folds that run out at the foot; it is narrow at the knees and wide at the shoulders
    foot, sides, body = h + 20, 36, (0.84, 0.84, 0.9)
    rows = ((38, 0), (35, 6), (31, 24), (28, 48), (27, 68), (30, 86), (30, 97), (24, 106), (15, 112), (13, 118))
    depth, turn = [rng.uniform(0.6, 1.25) for _ in range(9)], rng.uniform(0, 1)
    verts, colours = [], []
    for r, z in rows:
        loose = (1 - z / 118) ** 0.8
        for i in range(sides):
            a = math.tau * i / sides
            fold = math.cos(9 * a + turn + 0.006 * z * math.sin(a * 2)) * depth[i // 4]
            wide = r * (1 + 0.11 * loose * fold)
            verts.append((math.cos(a) * wide * 0.84, math.sin(a) * wide * (1.08 if z > 70 else 0.98), foot + z))
            colours.append((0.74 + 0.26 * min(1, z / 40)) * (1 - 0.22 * loose * max(0, -fold)))
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(len(rows) - 1) for i in range(sides)]
    carve.put(p, verts, faces, "wall_trim", None, colours, None, body, rng=rng)
    # A hood with a deep opening towards -X, and nothing in it
    verts, faces = shapes.ball(21, 20, 25, 22, 16)
    shaped, dark = [], []
    for x, y, z in verts:
        open_ = carve.smooth((-x / 21 - 0.52) / 0.2) * carve.smooth((1.1 - math.hypot(y / 15, (z + 2) / 19)) / 0.3)
        brow = -3.5 * carve.smooth((z - 8) / 12) * (x < 0)
        shaped.append((x + 17 * open_ + brow + (5 if x > 0 and z < 0 else 0), y * (1 + 0.25 * carve.smooth((-z - 8) / 14)), z + 5 * carve.smooth((x + 4) / 20) * (z > 0)))
        dark.append(1 - 0.94 * open_)
    carve.put(p, carve.moved((shaped, faces), (-3, 0, foot + 124), (0, -7, 0))[0], faces, "wall_trim", None, dark, None, body, rng=rng)
    carve.solid(p, shapes.ball(7, 12, 16, 12, 8), "iron", (-12, 0, foot + 121), (0, -7, 0), (0.02, 0.02, 0.025), None, None, rng)
    for side in (-1, 1):
        # Wide sleeves, and hands laid together
        arm = carve.path([(0, side * 29, foot + 96), (-15, side * 31, foot + 78), (-29, side * 17, foot + 72), (-36, side * 7, foot + 80)], 3)
        carve.bole(p, arm, [10, 10.5, 9.5, 8.5], 12, 0.1, rng, "wall_trim", body)
        carve.bole(p, carve.path([(-36, side * 5, foot + 79), (-39, side * 3, foot + 89), (-39, side * 1.6, foot + 100)], 3), [4.2, 3.6, 1.4], 8, 0.03, rng, "wall_trim", (0.95, 0.95, 1.0))
        sleeve = [(-34, side * (9 + 3 * k), foot + 76 - 20 * t * (1 - 0.35 * k)) for t in (0, 0.5, 1) for k in (-1, 0, 1)]
        carve.put(p, sleeve + sleeve, [f for j in range(2) for k in range(2) for f in ((3 * j + k, 3 * j + k + 1, 3 * j + k + 4, 3 * j + k + 3), (9 + 3 * j + k + 3, 9 + 3 * j + k + 4, 9 + 3 * j + k + 1, 9 + 3 * j + k))], "wall_trim", None, None, None, tuple(c * 0.8 for c in body), rng=rng)
    # Beads that hang from the hands
    for i in range(9):
        t = i / 8 - 0.5
        carve.solid(p, shapes.ball(1.9, 1.9, 1.9, 6, 4), "iron", (-41, t * 9, foot + 64 + 62 * t * t), tint=(0.3, 0.26, 0.24), sharp=None, rng=rng)
    carve.solid(p, shapes.tube([(-26, 0, h + 14), (-44, 0, h + 16), (-52, 0, h + 10), (-52, 0, h + 4)], [2.6, 2.4, 2, 1.6], 7), "iron", tint=forest.IRON, sharp=None, rng=rng)
    carve.lantern(p, (-52, 0, h - 33), rng, 0.95)
    for x, y, tall in ((-60, -38, 15), (-64, -24, 9), (-57, 40, 12), (-45, 48, 7)):
        carve.candle(p, (x, y, 27), tall, 3.6, rng)
    for i in range(6):
        a = math.tau * i / 6 + rng.uniform(-0.3, 0.3)
        carve.small_stone(p, (math.cos(a) * 92, math.sin(a) * 92, 1), (13, 11, 8), rng, moss=0.15 if i % 2 else 0, sides=8, rings=6)
    return p


def span(seed, length=480, width=370, arched=True, side_lost=0):
    """A stretch of the old stone bridge along X, top at Z = 0. side_lost is the side (+1 or -1) whose parapet fell."""
    random.seed(850 + seed)
    p = Part(f"StoneSpan{seed}")
    rows, columns = max(2, round(length / 120)), 4
    for i in range(rows):
        for k in range(columns):
            slab(p, -length / 2 + length * (i + 0.5) / rows, -width / 2 + width * (k + 0.5) / columns, -17 + random.uniform(-3, 1), length / rows - 4, width / columns - 4, 30, random.uniform(-1.5, 1.5), shade=random.uniform(0.74, 0.92))
    carve.cut(p, (length, width - 20, 46), "wall_brick", (0, 0, -54))
    for side in (-1, 1):
        y = side * (width / 2 - 12)
        for i in range(round(length / 80)):
            if side == side_lost and random.random() < 0.75 or random.random() < 0.18:
                continue
            slab(p, -length / 2 + 40 + i * 80, y, 14 + random.uniform(-4, 4), 72, 28, 46 + random.uniform(-8, 10), random.uniform(-3, 3), (0, random.uniform(-3, 3)), "wall_brick")
        if arched:
            kit.arch(p, (0, side * (width / 2 - 20), -205), length * 0.33, 34, 0, 11, 40)
    if arched:
        for x in (-length / 2 + 30, length / 2 - 30):
            carve.cut(p, (80, width + 30, 240), "wall_brick", (x, 0, -170))
            for side in (-1, 1):
                carve.turned(p, shapes.rock(46, 60, 120, seed + int(x), 0.10, 12, 8), "cliff_rock", (x, side * (width / 2 + 40), -150))
    return p


def fallen_span(seed, width=300, length=250):
    """A piece of the deck that came down and lies in the water, its top still level enough to cross."""
    random.seed(870 + seed)
    p = Part(f"FallenSpan{seed}")
    slab(p, 0, 0, -30, length, width, 58, material="wall_brick")
    for i in range(3):
        for k in range(3):
            if random.random() < 0.86:
                slab(p, -length / 3 + i * length / 3, -width / 3 + k * width / 3, -3 + random.uniform(-3, 2), length / 3 - 8, width / 3 - 8, 12, random.uniform(-6, 6), shade=random.uniform(0.72, 0.9))
    for _ in range(7):
        a = random.uniform(0, math.tau)
        carve.turned(p, shapes.rock(random.uniform(30, 62), random.uniform(30, 62), random.uniform(24, 44), random.randrange(999), 0.17, 12, 8), "cliff_rock", (math.cos(a) * length * 0.62, math.sin(a) * width * 0.62, -66))
    return p


def wayside(seed=1):
    """A wayside shrine: a post with a little roof, a carved board, and candles that somebody still lights."""
    random.seed(880 + seed)
    p, rng = Part(f"Wayside{seed}"), random.Random(880 + seed)
    for x, y, sx, sy in ((-24, -32, 46, 58), (-24, 29, 46, 56), (24, -28, 46, 64), (25, 34, 46, 50)):
        carve.ashlar(p, (sx, sy, 26), (x, y, 10 + rng.uniform(-1.5, 1.5)), (rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(-2, 2)), rng, tint=(0.84, 0.84, 0.86))
    carve.plank(p, (20, 20, 252), (0, 0, 124), (0, 0, rng.uniform(-3, 3)), rng, forest.OLD_WOOD, steps=5)
    for side in (-1, 1):
        carve.plank(p, (9, 9, 62), (0, side * 27, 196), (side * 46, 0, 0), rng, forest.OLD_WOOD)
        carve.plank(p, (9, 9, 46), (0, side * 18, 42), (side * -40, 0, 0), rng, forest.OLD_WOOD)
    # The box of the picture: boards behind, a frame around it, and a sill
    for i in range(4):
        carve.plank(p, (7, 20, 76), (-11, -31.5 + i * 21, 176), rng=rng, tint=(0.56, 0.46, 0.44))
    for side in (-1, 1):
        carve.plank(p, (13, 8, 84), (-17, side * 42, 176), rng=rng, tint=(0.72, 0.58, 0.52))
        carve.plank(p, (13, 92, 8), (-17, 0, 176 + side * 39), rng=rng, tint=(0.72, 0.58, 0.52))
    carve.plank(p, (22, 100, 5), (-20, 0, 133), rng=rng, tint=(0.72, 0.58, 0.52))
    # A small hooded figure with a halo and open hands
    carve.solid(p, shapes.lathe([(0, 0), (13, 0), (11, 10), (8.5, 26), (9.5, 34), (6, 40), (0, 42)], 16), "wax", (-20, 0, 143), rng=rng, sharp=None, shade=lambda v: 0.5 + 0.5 * carve.clamp(v[2] / 24) - 0.16 * max(0, math.cos(6 * math.atan2(v[1], v[0]))))
    carve.solid(p, shapes.ball(6.2, 6, 7.4, 12, 8), "wax", (-20, 0, 189), sharp=None, rng=rng)
    carve.solid(p, shapes.ball(2.5, 3.6, 4.6, 9, 6), "iron", (-24.6, 0, 188), tint=(0.04, 0.03, 0.04), sharp=None, rng=rng)
    carve.solid(p, shapes.tube([(-15.5, math.cos(math.tau * i / 20) * 13, 190 + math.sin(math.tau * i / 20) * 13) for i in range(21)], [1.2] * 21, 5), "iron", tint=(0.9, 0.66, 0.3), sharp=None, rng=rng)
    for side in (-1, 1):
        carve.solid(p, shapes.tube([(-20, side * 8, 177), (-23, side * 16, 168), (-28, side * 22, 173)], [3.4, 3, 1.8], 7), "wax", tint=(0.9, 0.9, 0.9), sharp=None, rng=rng)
    # Shingles in three rows on each side
    slope = math.degrees(math.atan2(52, 43 + 16))
    for side in (-1, 1):
        for row in range(3):
            for i in range(5):
                if rng.random() < 0.06:
                    continue
                t = (row + 0.5) / 3
                y, z = side * 62 * t, 266 - 54 * t + (2 - row) * 1.5
                green = rng.random() < 0.2
                carve.plank(p, (15, 31, 3.6), (-30 + i * 15.2 + rng.uniform(-1, 1), y, z), (-side * (slope - 5) + rng.uniform(-3, 3), 0, rng.uniform(-3, 3)), rng, (0.5, 0.58, 0.4) if green else tuple(c * rng.uniform(0.8, 1.05) for c in (0.56, 0.46, 0.45)), steps=1)
    carve.plank(p, (86, 9, 7), (0, 0, 270), (0, 0, 0), rng, (0.6, 0.5, 0.48))
    for side in (-1, 1):
        carve.plank(p, (5, 78, 8), (-36, side * 30, 237), (-side * slope, 0, 0), rng, (0.68, 0.56, 0.52))
    for x, y, h in ((-34, -28, 22), (-40, 6, 34), (-30, 34, 16), (-44, 24, 12), (-36, -6, 18), (-41, -38, 9)):
        carve.candle(p, (x, y, 22), h, 4.3, rng)
    for side in (-1, 1):
        carve.candle(p, (-24, side * 30, 135.5), 9 + 3 * side, 2.8, rng)
    for i in range(10):
        a, r = rng.uniform(2.0, 4.3), rng.uniform(58, 100)
        k = rng.uniform(0.6, 1.1)
        carve.small_stone(p, (math.cos(a) * r, math.sin(a) * r, 2), (13 * k, 12 * k, 8 * k), rng, moss=0.15 if i % 3 == 0 else 0, sides=8, rings=6)
    return p


def calvary():
    """The great wayside cross of the pilgrims, on three steps, as high as a house. Faces -X. About 720 high."""
    rng = random.Random(891)
    random.seed(891)
    p = Part("Calvary")
    for i, size in enumerate((330, 250, 180)):
        for k in range(4):
            a = math.pi / 2 * k
            slab(p, math.cos(a) * size / 4, math.sin(a) * size / 4, 18 + i * 34, size / 2 + 6, size - 6, 36, math.degrees(a), shade=0.8 + 0.06 * i)
    carve.cut(p, (64, 64, 400), "wall_brick", (0, 0, 300))
    for z in (108, 500):
        slab(p, 0, 0, z, 96, 96, 24)
    slab(p, 0, 0, 590, 42, 56, 190)
    slab(p, 0, 0, 610, 40, 250, 44)
    carve.turned(p, shapes.tube([(0, math.cos(a) * 74, 610 + math.sin(a) * 74) for a in (math.tau * i / 16 for i in range(17))], [9] * 17, 8), "wall_trim")
    kit.skull(p, (-30, 0, 582), 2.3, 0, 6)
    for i in range(12):
        # Rays of iron around it
        a = math.tau * i / 12
        long = 62 if i % 2 else 50
        carve.turned(p, shapes.tube([(-22, math.cos(a) * 27, 610 + math.sin(a) * 27), (-25, math.cos(a) * long, 610 + math.sin(a) * long)], [3.4, 0], 7), "rusted_iron", tint=(0.7, 0.6, 0.5))
    for side in (-1, 1):
        carve.links(p, (-8, side * 110, 590), (-10, side * 114, 522), rng, 13)
        carve.lantern(p, (-10, side * 114, 476), rng, 1.35)
    forest.merge(p, forest.hanged(7, 40), (-14, 66, 590), 8)
    for i in range(14):
        a, r = rng.uniform(1.7, 4.6), rng.uniform(190, 250)
        h = rng.uniform(8, 30)
        carve.candle(p, (math.cos(a) * r, math.sin(a) * r, 0), h, 4.2, rng)
    return p


def chapel():
    """What the fire left of a chapel, open towards -X: the gable wall with its tall window, two broken sides and the bell tower
    on the +Y corner. The floor is the ground. About 900 wide (Y), 760 deep (X) and 760 high."""
    random.seed(902)
    p = Part("BurntChapel")
    char = (0.4, 0.36, 0.38)
    kit.wall(p, (380, -430), (380, -130), 400, 60, -15, ruin=0.0)
    kit.wall(p, (380, 130), (380, 430), 430, 60, -15, ruin=0.0)
    kit.wall(p, (380, -130), (380, 130), 120, 60, -15)
    kit.arch(p, (380, 0, 390), 118, 56, 90, 13, 44)
    for y in (-130, 130):
        carve.cut(p, (56, 34, 290), "wall_trim", (380, y, 250))
    for y in (-46, 46):
        carve.cut(p, (12, 10, 300), "iron", (380, y, 250), (0, 0, 0), kit.IRON)
    for z in (190, 260, 330):
        carve.cut(p, (10, 250, 8), "iron", (380, 0, z), (0, 0, 0), kit.IRON)
    # The gable stands on both sides of the arch, in steps, as it broke
    own = random.Random(903)
    for row in range(7):
        z = 428 + row * 33
        low, high = -330 + row * 44 + own.uniform(-16, 16), 250 - row * 46 + own.uniform(-16, 16)
        y = low
        while y < high - 24:
            w = min(own.uniform(52, 88), high - y)
            if math.hypot(max(0, abs(y + w / 2) - w * 0.4), z - 390) > 166:
                carve.ashlar(p, (56 + own.uniform(-4, 5), w - 2, 32), (380, y + w / 2, z), (own.uniform(-1.5, 1.5), 0, own.uniform(-2, 2)), own, "wall_trim", (0.74, 0.72, 0.76), 3 if y == low or y + w > high - 30 else 1)
            y += w
    kit.wall(p, (390, -440), (-120, -440), 300, 54, -15, ruin=0.85)
    kit.wall(p, (390, 440), (20, 440), 320, 54, -15, ruin=0.6)
    for a, b in (((250, 450), (250, 640)), ((250, 640), (440, 640)), ((440, 640), (440, 450)), ((440, 450), (250, 450))):
        kit.wall(p, a, b, 620, 40, -15, ruin=0.12)
    kit.arch(p, (228, 545, 470), 40, 22, 90, 7, 24)
    p.add(shapes.box(6, 80, 96, 0.0), "iron", (238, 545, 444), tint=(0.03, 0.02, 0.03))
    carve.turned(p, shapes.lathe([(0, 2), (40, -4), (46, -3), (48, 1), (40, 7), (34, 14), (31, 26), (28, 44), (24, 60), (18, 69), (8, 73), (7, 80), (0, 82)], 20), "rusted_iron", (225, 545, 420), (12, 0, 0), (0.75, 0.66, 0.6))
    for y in (470, 620):
        post(p, 345, y, 600, 800, 16, char)
    carve.turned(p, shapes.tube([(345, 470, 790), (345, 545, 850), (345, 620, 790)], [9, 10, 9], 7), "wood_planks", tint=char)
    for a, b, r in (((370, -300, 360), (-60, -130, 16), 17), ((360, 250, 300), (80, 60, 20), 15), ((200, -420, 240), (150, -90, 14), 14), ((20, 420, 190), (-170, 160, 12), 13)):
        carve.timber(p, a, b, r * 1.8, own, char, wear=1.6, split_end=0.6)
        carve.nails(p, [(b[0] - 6, b[1] + 3, b[2] + r)], own, 3)
    for k in range(38):
        x, y = random.uniform(-200, 340), random.choice((-1, 1)) * random.uniform(280, 520)
        carve.turned(p, shapes.rock(random.uniform(16, 44), random.uniform(16, 44), random.uniform(12, 30), k, 0.2, 9, 6), "wall_brick" if k % 2 else "cliff_rock", (x, y, 4))
    for y in (-210, 210):
        for x in (-100, 60):
            carve.cut(p, (60, 200, 12), "wood_planks", (x + random.uniform(-20, 20), y + random.uniform(-20, 20), 24), (random.uniform(-8, 8), random.uniform(-12, 12), random.uniform(-18, 18)), tint=char)
    slab(p, 270, 0, 30, 90, 200, 62, shade=0.9)
    slab(p, 270, 0, 68, 110, 230, 18)
    return p


# The landmarks of the land below the wall

RAVEN = (0.05, 0.045, 0.06)


def crow(part, at, yaw=0.0, open_wings=False):
    """Sits on its feet at `at` and looks towards its yaw."""
    x, y, z = at
    turned = lambda a, b, c: tuple(q + w for q, w in zip((x, y, z), shapes.rotate((a, b, c), (0, 0, yaw))))
    carve.turned(part, shapes.ball(13, 7, 8, 10, 5), "iron", turned(0, 0, 11), (0, -18, yaw), tint=RAVEN)
    carve.turned(part, shapes.ball(5.5, 5, 5, 9, 4), "iron", turned(11, 0, 20), tint=RAVEN)
    carve.turned(part, shapes.tube([turned(14, 0, 20), turned(23, 0, 17)], [2.4, 0], 7), "bone", tint=(0.5, 0.4, 0.25))
    carve.turned(part, shapes.tube([turned(-9, 0, 9), turned(-25, 0, 5)], [4.5, 0.6], 7), "iron", tint=RAVEN)
    for side in (-1, 1):
        if open_wings:
            wing = [turned(8, side * 5, 16), turned(-6, side * 34, 34), turned(-18, side * 26, 22), turned(-9, side * 5, 12)]
            part.face(wing[::side], [(0, 0), (1, 0), (1, 1), (0, 1)], "iron", [RAVEN] * 4)
            part.face(wing[::-side], [(0, 1), (1, 1), (1, 0), (0, 0)], "iron", [RAVEN] * 4)
        carve.turned(part, shapes.tube([turned(1, side * 3, 5), turned(1, side * 3, 0)], [1.2, 1.2], 7), "iron", tint=(0.15, 0.12, 0.1))


def wheel_mast(seed, height=430, size=1.0):
    """A man broken on a cart wheel and set up on a pole for the crows. The wheel lies flat, tipped towards the camera."""
    p, rng = Part(f"WheelMast{seed}"), random.Random(seed + 900)
    lean = rng.uniform(-6, 6)
    forest.limb(p, [(0, 0, -20), (3, lean, height * 0.5), (0, lean * 1.6, height)], [19 * size, 16 * size, 13 * size], 8, tint=forest.OLD_WOOD, rng=rng)
    top = (0, lean * 1.6, height)
    forest.wagon_wheel(p, (top[0], top[1], top[2] + 6), 112 * size, (62, rng.uniform(-8, 8), rng.uniform(-25, 25)), forest.OLD_WOOD, missing=seed % 3)
    if size > 1.2:
        # The great one carries more than one, and rags that the wind takes
        for side in (-1, 1):
            forest.corpse_into(p, (top[0] - 20, top[1] + side * 110, top[2] - 60), rng, 90 * side, drape=True)
            forest.sheet(p, [(-16, side * 40, height - 30), (-16, side * 130, height - 20), (-24, side * 118, height - 300), (-24, side * 54, height - 250)], rng, 5, 4, 10, 0.3, (0.8, 0.1, 0.1), 14, 0.4)
    forest.corpse_into(p, (top[0] - 6, top[1], top[2] + 18), rng, rng.uniform(-60, 60) + 90 * (seed % 2), drape=True)
    for i in range(rng.randrange(2, 4)):
        a = rng.uniform(0, math.tau)
        crow(p, (math.cos(a) * 92 * size, top[1] + math.sin(a) * 92 * size, height + 18), rng.uniform(0, 360), i == 0)
    for i in range(7):
        a = math.tau * i / 7 + rng.uniform(-0.3, 0.3)
        carve.turned(p, shapes.rock(rng.uniform(16, 30) * size, rng.uniform(16, 28) * size, 14, i + seed * 7, 0.17, 12, 7), "cliff_rock", (math.cos(a) * 38 * size, math.sin(a) * 38 * size, 3))
    return p


def cage_frame():
    """Two masts and a beam, and from it the cages of those who were left to the weather. About 700 high and 640 wide, faces -X."""
    import kit_siege as siege
    p, rng = Part("CageFrame"), random.Random(905)
    for y in (-290, 290):
        forest.limb(p, [(0, y, -20), (4, y * 0.99, 300), (0, y * 0.97, 640)], [24, 20, 16], 8, tint=forest.OLD_WOOD, rng=rng)
        siege.beam(p, (0, y * 0.97, 480), (0, y * 0.62, 590), 18)
        for side in (-1, 1):
            siege.beam(p, (side * 130, y, -10), (0, y, 210), 18)
    siege.beam(p, (0, -340, 616), (0, 340, 622), 28)
    for i, (y, drop) in enumerate(((-190, 110), (-40, 250), (110, 150), (215, 320))):
        forest.merge(p, siege.cage(11 + i, drop), (-4, y, 606), rng.uniform(-25, 25))
    for y in (-250, -110, 30, 180, 300):
        crow(p, (rng.uniform(-6, 6), y, 632), 180 + rng.uniform(-50, 50), y == 30)
    return p


def grave_earth(seed):
    """What was dug out of a grave: a long heap of earth, a spade that was left in it, and here and there a hand."""
    p, rng = Part(f"GraveEarth{seed}"), random.Random(seed + 910)
    for i in range(9):
        y = -130 + i * 32 + rng.uniform(-12, 12)
        s = 1.0 - abs(i - 4) * 0.1
        carve.turned(p, shapes.rock(rng.uniform(48, 74) * s, rng.uniform(40, 60) * s, rng.uniform(34, 52) * s, seed * 31 + i, 0.13, 14, 9), "rutted_mud", (rng.uniform(-18, 18), y, 6), tint=(0.75, 0.66, 0.6))
    for i in range(10):
        carve.turned(p, shapes.rock(9, 10, 7, seed * 17 + i, 0.21, 11, 7), "cliff_rock", (rng.uniform(-90, 90), rng.uniform(-160, 160), 2), tint=(0.8, 0.74, 0.72))
    forest.corpse_into(p, (rng.uniform(-10, 10), 20 * rng.choice((-1, 1)), 18), rng, 90 + rng.uniform(-25, 25), lost=("legs",), cloth=forest.RAGS[seed % 4])
    y = -96 if seed % 2 else 104
    carve.turned(p, shapes.tube([(14, y, 30), (34, y + 20, 160)], [5, 4.5], 8), "wood_planks", tint=forest.OLD_WOOD)
    carve.cut(p, (30, 9, 14), "wood_planks", (36, y + 21, 166), (0, 0, 20), tint=forest.OLD_WOOD)
    carve.cut(p, (40, 8, 46), "rusted_iron", (12, y - 2, 26), (8, 10, 20))
    kit.skull(p, (-66, rng.uniform(-90, 90), 4), 1.1, rng.uniform(-40, 40), 12)
    return p


def hand(p, at, rng, reach=1.0, yaw=0.0, tint=(0.62, 0.58, 0.6)):
    """One cut hand with a piece of the arm, its fingers crooked, standing out of whatever it lies in."""
    x, y, z = at
    to = lambda a, b, c: (x + a * math.cos(yaw) - b * math.sin(yaw), y + a * math.sin(yaw) + b * math.cos(yaw), z + c)
    lean = (rng.uniform(-6, 6), rng.uniform(-6, 6))
    # One skin from the arm over the wrist into the palm, which is flat
    rows = []
    for c, wide, flat in ((-8, 8.4, 1), (21, 5.9, 0.9), (29, 7.9, 0.66), (36, 10.5, 0.5), (42, 10.4, 0.44)):
        bend = min(1.0, max(0.0, (c + 8) / 30)) * (1 - 0.6 * max(0.0, (c - 22) / 20))
        rows.append([to(math.cos(a) * wide * flat + lean[0] * bend, math.sin(a) * wide + lean[1] * bend, c * reach) for a in (math.tau * k / 6 for k in range(6))])
    carve.solid(p, shapes._skin(rows), "skin", tint=tint, sharp=None, rng=rng)
    for i, b in enumerate((-7.5, -2.5, 2.5, 7.5)):
        curl, long = rng.uniform(3, 13), (0.9, 1.05, 1.0, 0.82)[i]
        carve.solid(p, shapes.tube([to(0, b, 39 * reach), to(curl * 0.5, b * 1.25, (40 + 12 * long) * reach), to(curl * 1.4, b * 1.35, (40 + 19 * long) * reach - curl * 0.5)], [2.9, 2.4, 1.2], 4), "skin", tint=tint, sharp=None, rng=rng)
    carve.solid(p, shapes.tube([to(0, 7, 29 * reach), to(5, 16, 38 * reach), to(8, 17, 46 * reach)], [3.4, 2.6, 1.2], 4), "skin", tint=tint, sharp=None, rng=rng)


def hand_fountain():
    """The fountain of the forecourt. No water: it is full of hands to the brim, and a crowned woman without hands stands over them.

    About 620 across and 480 high."""
    p, rng = Part("HandFountain"), random.Random(920)
    sides = 10
    for i in range(sides):
        a = math.tau * (i + 0.5) / sides
        c, s = math.cos(a), math.sin(a)
        wide = 2 * 282 * math.tan(math.pi / sides)
        yaw = math.degrees(a)
        carve.cut(p, (46, wide * 0.98, 84), "wall_trim", (c * 282, s * 282, 36), (0, 0, yaw))
        carve.cut(p, (74, wide * 1.06, 24), "wall_trim", (c * 284, s * 284, 90), (0, 0, yaw), tint=(1.15, 1.12, 1.15))
        carve.cut(p, (62, wide * 1.12, 22), "wall_brick", (c * 300, s * 300, 6), (0, 0, yaw), tint=(0.8,) * 3)
    for k in range(sides * 2):
        a, b = math.tau * k / (sides * 2), math.tau * (k + 1) / (sides * 2)
        quad = [(0, 0, 60), (math.cos(a) * 262, math.sin(a) * 262, 46), (math.cos(b) * 262, math.sin(b) * 262, 46)]
        p.face(quad, [(q[1] / 300, -q[0] / 300) for q in quad], "flesh", [(0.3, 0.22, 0.24)] * 3)
    for k in range(120):
        a, r = rng.uniform(0, math.tau), 250 * math.sqrt(rng.random())
        if r < 70:
            continue
        shade = rng.uniform(0.72, 1.0)
        hand(p, (math.cos(a) * r, math.sin(a) * r, 52 + 26 * (1 - r / 250) + rng.uniform(-8, 10)), rng, rng.uniform(0.75, 1.25), rng.uniform(-1.2, 1.2), (0.66 * shade, 0.6 * shade, 0.6 * shade))
    # Some went over the rim
    for a, r in ((3.4, 326), (3.1, 356), (3.75, 340), (2.6, 318), (4.3, 334)):
        hand(p, (math.cos(a) * r, math.sin(a) * r, 8), rng, 0.6, rng.uniform(0, 6))
    for size, z, high in ((150, 60, 60), (108, 118, 30)):
        carve.cut(p, (size, size, high), "wall_trim", (0, 0, z + high / 2))
    # Her gown falls in folds, her veil lies over her shoulders
    marble, folds = (1.12, 1.1, 1.16), 9
    def draped(profile, sides, deep, squash=1.0, shift=0.0):
        verts, light = [], []
        for r, z in profile:
            for k in range(sides):
                a = math.tau * k / sides
                wave = math.cos(a * folds + shift + 0.5 * math.sin(z * 0.03))
                far = r * (1 + deep(z) * wave)
                verts.append((math.cos(a) * far * squash + (-4 if z > 330 else 0), math.sin(a) * far, z))
                light.append(0.78 + 0.22 * wave * (deep(z) > 0.01) + 0.1 * (deep(z) <= 0.01))
        rows_ = len(profile) - 1
        carve.put(p, verts, [(j_ * sides + k, j_ * sides + (k + 1) % sides, (j_ + 1) * sides + (k + 1) % sides, (j_ + 1) * sides + k) for j_ in range(rows_) for k in range(sides)] + [tuple(range(rows_ * sides, (rows_ + 1) * sides))],
                  "wall_trim", None, light, None, marble, rng=rng)
    draped(carve.path([(58, 148), (47, 185), (36, 235), (27, 268), (31, 300), (35, 322), (20, 340), (11, 350), (10, 364)], 3), 54, lambda z: 0.1 * max(0.0, min(1.0, (275 - z) / 90)), 0.86)
    draped(carve.path([(44, 262), (41, 300), (36, 332), (22, 352), (23, 372), (24, 388), (18, 402), (5, 409)], 2), 36, lambda z: 0.07 * max(0.0, min(1.0, (345 - z) / 60)), 0.8, 1.3)
    carve.turned(p, shapes.ball(16, 14, 20, 14, 10), "wall_trim", (-15, 0, 379), (0, 8, 0), tint=marble, smooth=True)
    for side in (-1, 1):
        carve.turned(p, shapes.ball(2.4, 4, 2.2, 8, 5), "iron", (-29.6, side * 5.6, 382), tint=(0.03, 0.02, 0.03), smooth=True)
        carve.turned(p, shapes.tube([(-29, side * 5.6, 380), (-29.5, side * 6, 370), (-25, side * 6, 360)], [1.4, 1.1, 0.5], 5), "flesh", tint=(0.4, 0.2, 0.2), smooth=True)
    carve.turned(p, shapes.tube([(-30, 0, 384), (-33, 0, 375), (-30, 0, 373)], [1.6, 2.6, 1.4], 7), "wall_trim", tint=marble, smooth=True)
    carve.hoop(p, (-4, 0, 398), 21, 3.5, 7, rng, "rusted_iron", (0.9, 0.75, 0.55), 20)
    for i in range(7):
        a = math.tau * i / 7
        carve.turned(p, shapes.tube([(-4 + math.cos(a) * 23, math.sin(a) * 23, 398), (-4 + math.cos(a) * 31, math.sin(a) * 31, 434)], [4.6, 0], 7), "rusted_iron", tint=(0.9, 0.75, 0.55))
    for side in (-1, 1):
        # Her arms reach out and end at the wrists
        carve.turned(p, shapes.tube([(0, side * 30, 322), (-42, side * 66, 300), (-92, side * 72, 316)], [13, 10, 8.5], 10), "wall_trim", tint=marble, smooth=True)
        carve.turned(p, shapes.ball(9, 9, 5, 10, 4), "flesh", (-96, side * 72, 317), (0, 70, 0), smooth=True)
        carve.turned(p, shapes.tube([(-96, side * 72, 314), (-100, side * 74, 220), (-98, side * 75, 120)], [4.4, 3.2, 1.4], 7), "flesh", tint=(0.8, 0.5, 0.5), smooth=True)
    return p


def coach(seed=1):
    """A coach of somebody of rank, on its side across the stones, the wheels in the air and the door torn off. About 380 long (Y)."""
    import kit_siege as siege
    p, rng = Part(f"Coach{seed}"), random.Random(seed + 930)
    black, gold = (0.34, 0.24, 0.3), (0.95, 0.68, 0.24)
    carve.cut(p, (170, 270, 150), "wood_planks", (0, 0, 82), (0, 0, 0), tint=black)
    carve.cut(p, (140, 220, 40), "wood_planks", (0, 0, 172), tint=black)
    for z in (14, 152):
        for x in (-88, 88):
            carve.cut(p, (8, 280, 9), "rusted_iron", (x, 0, z), tint=gold)
    for y in (-136, -46, 46, 136):
        carve.cut(p, (8, 9, 140), "rusted_iron", (-88, y, 82), tint=gold)
    for y in (-92, 92):
        p.add(shapes.box(5, 64, 70, 0.0), "iron", (-86, y, 96), tint=(0.02, 0.015, 0.02))
        forest.sheet(p, [(-94, y - 32, 130), (-94, y + 30, 130), (-104, y + 20, 26), (-110, y - 38, 40)], rng, 4, 4, 10, 0.25, (0.75, 0.08, 0.1), 16, 0.3)
    carve.turned(p, shapes.lathe([(0, 0), (26, 0), (26, 7), (0, 7)], 15), "rusted_iron", (-92, 0, 84), (0, -90, 0), tint=gold)
    for i in range(5):
        a = -0.9 + i * 0.45
        carve.turned(p, shapes.tube([(-96, math.sin(a) * 26, 96 + math.cos(a) * 24), (-98, math.sin(a) * 40, 100 + math.cos(a) * 44)], [4, 0], 7), "rusted_iron", tint=gold)
    for y in (-118, 118):
        forest.wagon_wheel(p, (96, y, 132), 74, (0, rng.uniform(0, 30), 90), forest.OLD_WOOD, missing=1 if y > 0 else 0)
        forest.wagon_wheel(p, (-128, y * 1.25, 10), 74, (88, 0, rng.uniform(-30, 30)), forest.OLD_WOOD, missing=2)
        siege.beam(p, (-96, y, 24), (110, y, 132), 15)
    for x in (-34, 34):
        siege.beam(p, (x, 138, 40), (x * 0.6 - 30, 320, 8), 12)
    forest.corpse_into(p, (-10, -40, 192), rng, 250, drape=True, cloth=(0.6, 0.12, 0.14))
    forest.corpse_into(p, (-170, 60, 0), rng, 24, cloth=(0.24, 0.2, 0.3))
    for x, y in ((-150, -130), (-200, -40), (-176, 170)):
        carve.cut(p, (54, 40, 30), "door_wood", (x, y, 16), (rng.uniform(-14, 14), 0, rng.uniform(0, 90)))
        for _ in range(7):
            carve.turned(p, shapes.cylinder(5.5, 2.4, 5.5, 10), "rusted_iron", (x + rng.uniform(-45, 45), y + rng.uniform(-45, 45), rng.uniform(0, 3)), tint=gold)
    return p


def stall(seed):
    """What is left of a market stall: posts, a burnt counter, half of its awning and what was for sale. About 260 wide (Y)."""
    p, rng = Part(f"Stall{seed}"), random.Random(seed + 940)
    char, cloth = (0.42, 0.38, 0.4), ((0.85, 0.16, 0.14), (0.3, 0.34, 0.7), (0.8, 0.62, 0.28))[seed % 3]
    for x, y, h in ((-70, -128, 170), (-70, 128, 120 + 50 * (seed % 2)), (70, -128, 250), (70, 128, 244)):
        carve.turned(p, shapes.tube([(x, y, -8), (x + rng.uniform(-8, 8), y + rng.uniform(-8, 8), h)], [8, 6.5], 8), "wood_planks", tint=char)
    carve.cut(p, (60, 260, 12), "wood_planks", (-56, 0, 88), (0, 0, rng.uniform(-3, 3)), tint=char)
    carve.cut(p, (8, 250, 70), "wood_planks", (-80, 0, 46), tint=char)
    forest.sheet(p, [(72, -140, 258), (72, 140, 250), (-84, 118, 150), (-96, -130, 178)], rng, 5, 6, 14, 0.3, cloth, 18, 0.6)
    for i in range(12):
        x, y = -56 + rng.uniform(-22, 22), rng.uniform(-110, 110)
        carve.turned(p, shapes.ball(11, 11, 9, 10, 5), "cloth" if i % 2 else "wax", (x, y, 102), tint=((0.7, 0.3, 0.2), (0.55, 0.5, 0.2), (0.3, 0.45, 0.2))[i % 3], smooth=True)
    for i in range(5):
        carve.cut(p, (rng.uniform(60, 130), 15, 8), "wood_planks", (rng.uniform(-150, -100), rng.uniform(-130, 130), 5), (0, 0, rng.uniform(0, 180)), tint=char)
    carve.turned(p, shapes.lathe([(0, 0), (26, 2), (34, 30), (26, 56), (14, 62), (0, 60)], 15), "roof_tiles", (-130, rng.uniform(-90, 90), 20), (86, 0, rng.uniform(0, 360)), tint=(0.9, 0.7, 0.6))
    return p


def drain():
    """The mouth of the castle's drain: a stone face as wide as a door in the foot of the wall, barred, and it bleeds. Faces -X."""
    import kit_altar as holy
    p, rng = Part("Drain"), random.Random(950)
    kit.arch(p, (0, 0, 120), 128, 62, 90, 13, 54)
    p.add(shapes.box(10, 256, 124, 0.0), "iron", (14, 0, 62), tint=(0.02, 0.008, 0.01))
    carve.turned(p, shapes.ball(12, 128, 128, 16, 9), "iron", (24, 0, 120), tint=(0.02, 0.008, 0.01))
    for y in (-132, 132):
        for k in range(4):
            carve.cut(p, (74, 60, 31), "wall_trim", (-4, y + (6 if y > 0 else -6), 15 + k * 32))
    for y in range(-90, 91, 36):
        carve.turned(p, shapes.tube([(-18, y, 0), (-18, y, 118 + math.sqrt(max(0, 120 ** 2 - y ** 2)))], [5.4, 5.4], 8), "rusted_iron")
    for z in (52, 134):
        carve.cut(p, (9, 236, 11), "rusted_iron", (-22, 0, z))
    # The face above it, that the masons meant to be a lion
    carve.turned(p, shapes.rock(46, 84, 66, 951, 0.08, 17, 11), "wall_trim", (-28, 0, 302), tint=(1.1, 1.05, 1.1), smooth=False)
    for side in (-1, 1):
        carve.turned(p, shapes.ball(12, 17, 12, 11, 6), "iron", (-68, side * 31, 316), tint=(0.03, 0.01, 0.01))
        carve.turned(p, shapes.ball(5, 5, 5, 9, 4), "lamp", (-76, side * 31, 316), tint=(1.0, 0.12, 0.1))
        carve.turned(p, shapes.tube([(-38, side * 62, 344), (-46, side * 118, 372), (-52, side * 128, 430)], [20, 12, 0], 10), "wall_trim", smooth=False)
        carve.turned(p, shapes.tube([(-66, side * 26, 262), (-80, side * 20, 232)], [8, 0], 7), "bone")
    carve.turned(p, shapes.tube([(-76, 0, 276), (-92, 0, 232), (-74, 0, 150), (-56, 0, 40), (-50, 0, 6)], [20, 15, 22, 32, 48], 13), "altar_blood", tint=(1.0, 0.8, 0.8), smooth=True)
    for y in (-70, 44, 96):
        carve.turned(p, shapes.tube([(-30, y, 130), (-34, y + 3, 60), (-36, y, 4)], [6, 9, 15], 8), "altar_blood", tint=(0.9, 0.7, 0.7), smooth=True)
    holy.pool(p, (-150, 0), 120, rng, 3.4, "altar_blood", 0.24, 18)
    return p


def keep_tower(part, at, half, height, rng, windows=()):
    """A square tower of the keep with battlements, loopholes and a few lit windows on the side towards the camera (-X)."""
    import kit_siege as siege
    x, y = at
    corners = ((-half, -half), (-half, half), (half, half), (half, -half))
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        kit.wall(part, (x + a[0], y + a[1]), (x + b[0], y + b[1]), height, 62, -40, crenels=True, ruin=0.0)
    for level in (height * 0.36, height * 0.72):
        carve.cut(part, (half * 2 + 100, half * 2 + 100, 30), "wall_trim", (x, y, level))
    for side in (-1, 1):
        for level, (depth, high) in enumerate(((100, height * 0.5), (66, height * 0.28))):
            carve.cut(part, (depth, 80 - level * 12, high), "wall_brick", (x - half - depth / 2 + 12, y + side * (half - 30), high / 2 - 20 + level * height * 0.22))
    for dy, z in windows:
        part.card("window_stained", (x - half - 38, y + dy, z), 72, 150, 0.0)
        carve.cut(part, (26, 100, 16), "wall_trim", (x - half - 42, y + dy, z - 8))
    for dy, z in ((-half * 0.5, height * 0.52), (half * 0.45, height * 0.55), (0, height * 0.86), (-half * 0.4, height * 0.2)):
        siege.slit(part, (x - half - 32, y + dy, z), 0, 70)
