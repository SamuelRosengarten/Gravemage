"""The open world of a biome: checks Content/Data/World_<Zone>.json, and builds grey stand-ins for the wild land. Needs no Blender.

    python Tools/Data/world.py                      checks that every place can be reached, nothing overlaps and nobody gets out
    python Tools/Data/world.py --stand-ins          also writes the stages in STAND_INS below to Content/Data, as grey boxes
    python Tools/Data/world.py --spot RedFord 900 1500    the free ground nearest to a point of a place, in the numbers of its stage
    python Tools/Data/world.py --spots          also finds new Spots for every place that has none, and writes them into the file of the world

The format is in docs/WORLD.md. Everything in a row of a place is in the numbers of its stage file, only At is in those of the world.
A real stage replaces a stand-in by taking its file: delete its entry in STAND_INS then, or --stand-ins would write over it.
"""

import argparse
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "Content" / "Data"

sys.path.insert(0, str(REPO / "Tools" / "Blender"))
import terrain

CELL, BODY = 40, 42
# Same as in Source/RPG/World/RPGOpenWorldComponent.cpp
MOST_PLACES, IN_SIGHT = 3, 2700
# Same as in RPGCampEncounterComponent.cpp: from a camp to a watchfire, to the next camp, and to a sleeping boss
FROM_FIRE, FROM_CAMP, FROM_BOSS = 1700, 1700, 1500
MOST_SPOTS, SPOT_APART = 24, 1150
MAP_SHAPE = 16 / 9
# From one place to the next, in cm, and the ways that are narrow because a gatehouse, a bridge or the sealed door stands there
MOUTH = 1200
GATES = {("GallowsGate", "WildsHeath"), ("WildsCastle", "BloodAltar")}
# Rise over run: down the screen's far side, at a fire or a chest, and where a camp is
DOWNHILL, FLAT, LEVEL = 0.6, 0.2, 0.34

# Floors of the stand-ins, in the numbers of the world: lowest X and Y, highest X and Y. Everything around them is walled up.
STAND_INS = {}  # All of the biome is composed now


def quads(values):
    return [values[i:i + 4] for i in range(0, len(values), 4)]


def moved(box, at, sign=1):
    return [box[0] + sign * at[0], box[1] + sign * at[1], box[2] + sign * at[0], box[3] + sign * at[1]]


def cut(box, hole):
    """What is left of a box, as boxes."""
    x0, y0, x1, y1 = box
    a, b, c, d = max(x0, hole[0]), max(y0, hole[1]), min(x1, hole[2]), min(y1, hole[3])
    if a >= c or b >= d:
        return [box]
    return [r for r in ([x0, y0, a, y1], [c, y0, x1, y1], [a, y0, c, b], [a, d, c, y1]) if r[2] > r[0] and r[3] > r[1]]


class Place:
    def __init__(self, row, rows):
        self.row, self.id, self.at = row, row["Id"], row["At"]
        self.stage = {k.lower(): v for k, v in json.loads((DATA / f"{row['Stage']}.json").read_text()).items()}
        here = {r["Id"] for r in rows if r["Stage"] in STAND_INS or (DATA / f"{r['Stage']}.json").exists()}
        opens = [o["Area"] for o in row.get("Open", []) if not o.get("To") or o["To"] in here]
        self.opens = [moved(o, self.at) for o in opens]
        self.floors = [moved(f, self.at) for f in quads(self.stage["floors"])] + self.opens
        walls = [[*b["min"], *b["max"]] for b in self.stage["blockers"]]
        for hole in opens:
            walls = [piece for wall in walls for piece in cut(wall, hole)]
        self.walls = [moved(w, self.at) for w in walls]
        every = [moved(f, self.at) for f in quads(self.stage["floors"])]
        self.box = [min(b[0] for b in every), min(b[1] for b in every), max(b[2] for b in every), max(b[3] for b in every)]

    def point(self, at):
        return [at[0] + self.at[0], at[1] + self.at[1]]

    def boss(self):
        """Where the boss is, and the court in which it is fought."""
        fight = self.stage.get("encounter", {})
        if "boss" in fight:
            return self.point(fight["boss"]["at"]), moved(fight["boss"]["court"], self.at)
        if self.stage.get("ritual") and self.row.get("Boss"):
            middle = self.point(self.stage["ritual"])
            return middle, next(f for f in self.floors if f[0] <= middle[0] <= f[2] and f[1] <= middle[1] <= f[3])
        return None

    def distance(self, x, y):
        return min(max(f[0] - x, 0, x - f[2]) ** 2 + max(f[1] - y, 0, y - f[3]) ** 2 for f in self.floors) ** 0.5


class Ground:
    """A grid over the whole world. walls[j][i] is 1 where a body cannot stand, floor[j][i] is 1 on solid ground."""

    def __init__(self, places):
        boxes = [w for p in places for w in p.walls + p.floors]
        self.low = [min(b[k] for b in boxes) - 1000 for k in (0, 1)]
        self.size = [int((max(b[k + 2] for b in boxes) + 1000 - self.low[k]) // CELL) + 1 for k in (0, 1)]
        self.walls = [bytearray(self.size[0]) for _ in range(self.size[1])]
        self.floor = [bytearray(self.size[0]) for _ in range(self.size[1])]
        for p in places:
            for w in p.walls:
                self.fill(self.walls, w, BODY)
            for f in p.floors:
                self.fill(self.floor, f)

    def span(self, box, grow=0):
        first = [max(0, int(-(-(box[k] - grow - self.low[k] - CELL / 2) // CELL))) for k in (0, 1)]
        last = [min(self.size[k] - 1, int((box[k + 2] + grow - self.low[k] - CELL / 2) // CELL)) for k in (0, 1)]
        return first, last

    def fill(self, grid, box, grow=0, value=1):
        (i0, j0), (i1, j1) = self.span(box, grow)
        if i1 >= i0:
            for j in range(j0, j1 + 1):
                grid[j][i0:i1 + 1] = bytes([value]) * (i1 - i0 + 1)

    def cell(self, x, y):
        return int((x - self.low[0]) // CELL), int((y - self.low[1]) // CELL)

    def point(self, cell):
        return [self.low[k] + (cell[k] + 0.5) * CELL for k in (0, 1)]

    def walk(self, start, closed=(), on_floor=True):
        """A grid of everything that can be reached. closed are boxes that are shut."""
        shut = [bytearray(row) for row in self.walls]
        for box in closed:
            self.fill(shut, box, BODY)
        seen = [bytearray(self.size[0]) for _ in range(self.size[1])]
        todo = deque([self.cell(*start)])
        seen[todo[0][1]][todo[0][0]] = 1
        while todo:
            i, j = todo.popleft()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < self.size[0] and 0 <= b < self.size[1] and not seen[b][a] and not shut[b][a] and (self.floor[b][a] or not on_floor):
                    seen[b][a] = 1
                    todo.append((a, b))
        return seen

    def reached(self, seen, at, reach=60):
        (i0, j0), (i1, j1) = self.span([at[0], at[1], at[0], at[1]], reach)
        return any(seen[j][i] for j in range(j0, j1 + 1) for i in range(i0, i1 + 1))


def ring(ground, court):
    """The barriers that close a court: the free stretches of its edge. MakeRing in RPGCampEncounterComponent.cpp does the same."""
    thick = 70
    barriers = []
    for side in range(4):
        along = 1 if side < 2 else 0
        line = [court[0] - thick / 2, court[2] + thick / 2, court[1] - thick / 2, court[3] + thick / 2][side]
        run = None
        steps = int((court[along + 2] - court[along]) // 20) + 1
        for step in range(steps + 1):
            t = court[along] + step * 20
            x, y = (line, t) if along else (t, line)
            i, j = ground.cell(x, y)
            free = step < steps and ground.floor[j][i] and not ground.walls[j][i]
            if free and run is None:
                run = t
            elif not free and run is not None:
                low, high = run - 90, t + 90
                barriers.append([line - thick / 2, low, line + thick / 2, high] if along else [low, line - thick / 2, high, line + thick / 2])
                run = None
    return barriers


def round_land(places, ground, seen, zone):
    """What a land that can be walked in circles must not have: a place whose loss cuts it in two, or a mouth that is narrow."""
    problems, size = [], ground.size
    reach = np.array([np.frombuffer(row, np.uint8) for row in seen], bool)
    own = {}
    for p in places:
        mask = [bytearray(size[0]) for _ in range(size[1])]
        for f in p.floors:
            ground.fill(mask, f)
        own[p.id] = np.array([np.frombuffer(row, np.uint8) for row in mask], bool)
    # Trees and carts stand in a mouth, and do not make it narrow: only the walls around the land count
    solid = [bytearray(size[0]) for _ in range(size[1])]
    for p in places:
        for w in p.walls[:p.stage.get("forestwalls", 0)]:
            ground.fill(solid, w)
    wide = np.any(list(own.values()), axis=0) & ~np.array([np.frombuffer(row, np.uint8) for row in solid], bool)
    half, line = MOUTH // 2 // CELL - 1, np.pad(wide, 1).astype(np.int32)
    for axis in (0, 1):  # Squares of the width of a mouth that are free
        total = np.cumsum(line, axis)
        line = (np.take(total, np.clip(np.arange(line.shape[axis]) + half, 0, line.shape[axis] - 1), axis) - np.take(total, np.clip(np.arange(line.shape[axis]) - half - 1, 0, None), axis) == 2 * half + 1).astype(np.int32)
    wide = line[1:-1, 1:-1].astype(bool)
    beside = lambda mask: mask | np.roll(mask, 2, 0) | np.roll(mask, -2, 0) | np.roll(mask, 2, 1) | np.roll(mask, -2, 1)
    touch = {p.id: set() for p in places}
    for i, a in enumerate(places):
        for b in places[i + 1:]:
            meet = beside(own[a.id] & reach) & own[b.id] & reach
            if not meet.any():
                continue
            touch[a.id].add(b.id)
            touch[b.id].add(a.id)
            if not (beside(own[a.id] & wide) & own[b.id] & wide).any() and not {(a.id, b.id), (b.id, a.id)} & GATES:
                j, k = np.argwhere(meet)[0]
                problems.append(f"the mouth between {a.id} and {b.id} at {[round(v) for v in ground.point((k, j))]} is narrower than {MOUTH} cm")
    # Strongholds with a single way in are ends, and no way leads through them
    ends = {p.id for p in places if p.row.get("Boss") and len(touch[p.id]) < 2}
    for lost in places:
        rest = reach & ~own[lost.id]
        others = [p for p in places if p is not lost and p.id not in ends]
        # Filled from the fires of one place along whole runs of cells, row by row, until nothing changes
        seeds = [ground.cell(*others[0].point(f["At"])) for f in others[0].row["Watchfires"]]
        got = np.zeros_like(rest)
        for i, j in seeds:
            got[j - 3:j + 4, i - 3:i + 4] = True
        got &= rest
        labels = (np.cumsum(np.diff(np.pad(rest, ((0, 0), (1, 0))).astype(np.int8), axis=1) == 1, axis=1) + np.arange(size[1])[:, None] * size[0]) * rest
        while True:
            before = got.sum()
            for order in (range(size[1]), range(size[1] - 1, -1, -1)):
                last = np.zeros(size[0], bool)
                for j in order:
                    row = (got[j] | last) & rest[j]
                    if row.any():
                        got[j] = np.isin(labels[j], np.unique(labels[j][row])) & rest[j]
                    last = got[j]
            if got.sum() == before:
                break
        for p in others[1:]:
            if not any(got[j - 3:j + 4, i - 3:i + 4].any() for i, j in (ground.cell(*p.point(f["At"])) for f in p.row["Watchfires"])):
                problems.append(f"without {lost.id} nobody gets from {others[0].id} to {p.id}")
    return problems, [f"{name} leads to {', '.join(sorted(others)) or 'nowhere'}" for name, others in touch.items()]


def heights(places, ground, seen):
    """What the land may not do with its heights."""
    problems, far_side = [], np.gradient(terrain.grid().astype(float), terrain.CELL, axis=0)
    for i, j in np.argwhere(far_side < -DOWNHILL):
        x, y = terrain.LOW[0] + i * terrain.CELL, terrain.LOW[1] + j * terrain.CELL
        if min(p.distance(x, y) for p in places) < 600:
            problems.append(f"at X {x} Y {y} the land falls with {-far_side[i, j]:.2f} away from the camera")
            break
    # Clearings are ways even where the land is rock: none of them may lead over it
    steep, found = terrain._steepness(), {}
    for i, j in np.argwhere(steep > terrain.STEEPEST + 0.12):
        x, y = terrain.LOW[0] + int(i) * terrain.CELL, terrain.LOW[1] + int(j) * terrain.CELL
        a, b = ground.cell(x, y)
        if 0 <= a < ground.size[0] and 0 <= b < ground.size[1] and seen[b][a]:
            found.setdefault((x // 1500, y // 1500), (x, y, float(steep[i, j])))
    problems += [f"at X {x} Y {y} a way leads over rock, {slope:.2f} steep" for x, y, slope in found.values()]
    for p in places:
        named = [(e["Id"], e["At"], FLAT) for key in ("Watchfires", "Chests", "Shrines") for e in p.row.get(key, [])] + [(f"the spot {at}", at, LEVEL) for at in pairs(p.row.get("Spots", []))]
        for name, at, most in named:
            slope = terrain.steep(*p.point(at))
            if slope > most:
                problems.append(f"{name} in {p.id} lies on a slope of {slope:.2f}")
        boss = p.boss()
        if boss and p.row.get("Boss"):
            x0, y0, x1, y1 = boss[1]
            levels = [terrain.height(x0 + (x1 - x0) * a / 8, y0 + (y1 - y0) * b / 8) for a in range(9) for b in range(9)]
            if max(levels) - min(levels) > 60:
                problems.append(f"the ring of {p.id} is not level: {min(levels):.0f} to {max(levels):.0f} cm")
    for points, _, _ in terrain.BROOKS:
        lowest = None
        for (a, b), (c, d) in zip(points, points[1:]):
            for k in range(10):
                x, y = (a + (c - a) * k / 10) * 100, (b + (d - b) * k / 10) * 100
                if any(((x / 100 - p) / r) ** 2 + ((y / 100 - q) / s) ** 2 < 2.3 for p, q, r, s in terrain.LAKES):
                    continue
                z = terrain.height(x, y)
                if lowest is not None and z > lowest + 45:
                    problems.append(f"the brook runs uphill at X {x:.0f} Y {y:.0f}, by {z - lowest:.0f} cm")
                    lowest = z
                lowest = z if lowest is None else min(lowest, z)
    return problems


def check(zone, rows):
    problems, notes = [], []
    say = problems.append
    missing = [r["Id"] for r in rows if not (DATA / f"{r['Stage']}.json").exists()]
    for name in missing:
        notes.append(f"{name} has no stage yet and is left out")
    places = [Place(r, rows) for r in rows if r["Id"] not in missing]
    by_id = {p.id: p for p in places}

    ids = [x for r in rows for x in [r["Id"]] + [e["Id"] for key in ("Watchfires", "Chests", "Shrines") for e in r.get(key, [])]]
    for name in sorted({i for i in ids if ids.count(i) > 1}):
        say(f"the id {name} is used twice")
    tables = {t["Id"] for t in json.loads((DATA / "LootTables.json").read_text())}
    enemies = {e["Id"] for e in json.loads((DATA / "Enemies.json").read_text())}
    for r in rows:
        if not 1 <= r["LevelMin"] <= r["LevelMax"]:
            say(f"{r['Id']}: the levels are wrong")
        for chest in r.get("Chests", []):
            if chest["Loot"] not in tables:
                say(f"{chest['Id']}: there is no loot table {chest['Loot']}")
        if not 1 <= len(r.get("Watchfires", [])) <= 3:
            say(f"{r['Id']} has {len(r.get('Watchfires', []))} watchfires, it should have one to three")
    for r in rows:
        for pack in r.get("Packs", []):
            for name in pack["Enemies"]:
                if name not in enemies:
                    say(f"{r['Id']}: there is no enemy {name}")
    fires = [p.point(f["At"]) for p in places for f in p.row["Watchfires"]]
    for p in places:
        points = [p.point(at) for at in pairs(p.row.get("Spots", []))]
        for at in points:
            if min(far(at, f) for f in fires) < FROM_FIRE:
                say(f"{p.id}: the spot {[round(at[k] - p.at[k]) for k in (0, 1)]} is too close to a watchfire")
        if points and not p.row.get("Packs") and not p.stage.get("encounter", {}).get("fights"):
            say(f"{p.id} has spots, but nobody to put there: it needs Packs")

    for index, a in enumerate(places):
        for b in places[index + 1:]:
            # A corridor may reach through the gate of its neighbour, and no further. Two places with open forest share their border.
            if a.stage.get("open") and b.stage.get("open"):
                continue
            over = max(min(min(f[2], g[2]) - max(f[0], g[0]), min(f[3], g[3]) - max(f[1], g[1])) for f in a.floors for g in b.floors)
            if over > 700:
                say(f"{a.id} and {b.id} overlap by {over:.0f} cm")

    area = zone["MapArea"]
    shape = (area[3] - area[1]) / (area[2] - area[0])
    if abs(shape / MAP_SHAPE - 1) > 0.01:
        say(f"MapArea has the shape {shape:.3f}, the picture of the map {MAP_SHAPE:.3f}")
    for p in places:
        if p.box[0] < area[0] or p.box[1] < area[1] or p.box[2] > area[2] or p.box[3] > area[3]:
            say(f"{p.id} is not on the map")

    ground = Ground(places)
    first = places[0]
    start = first.point(first.stage["encounter"]["start"])
    doors = [moved(p.row["Door"], p.at) for p in places if p.row.get("Door")]
    seen = ground.walk(start)
    shut = ground.walk(start, doors)
    for p in places:
        before = len(problems)
        for key in ("Watchfires", "Chests", "Shrines"):
            for entry in p.row.get(key, []):
                if not ground.reached(seen, p.point(entry["At"])):
                    say(f"{entry['Id']} in {p.id} cannot be reached")
        for at in pairs(p.row.get("Spots", [])):
            if not ground.reached(seen, p.point(at)):
                say(f"the spot {at} in {p.id} cannot be reached")
        boss = p.boss()
        if boss and p.row.get("Boss"):
            at, court = boss
            if not ground.reached(seen, at, 300):
                say(f"the boss of {p.id} cannot be reached")
            big = p.row["Boss"] == zone["BossId"]
            if big == bool(ground.reached(shut, at, 300)):
                say(f"the boss of {p.id} should {'not ' if big else ''}be reached while the door is closed")
            inside = ground.walk(at, ring(ground, court))
            out = next((ground.point((i, j)) for j in range(ground.size[1]) for i in range(ground.size[0]) if inside[j][i]
                        and not (court[0] - 150 <= ground.point((i, j))[0] <= court[2] + 150 and court[1] - 150 <= ground.point((i, j))[1] <= court[3] + 150)), None)
            if out:
                say(f"the ring of {p.id} leaves a way out at {out}, {ring(ground, court)}")
        if not any(seen[j][i] for f in p.floors for (a, b) in [ground.span(f)] for j in range(a[1], b[1] + 1) for i in range(a[0], b[0] + 1)):
            say(f"{p.id} cannot be reached at all")
        if len(problems) == before:
            notes.append(f"{p.id}: {len(p.floors)} floors, {len(p.walls)} walls, box {[round(v) for v in p.box]}")

    loose = ground.walk(start, on_floor=False)
    lost, crowd = None, None
    for j in range(ground.size[1]):
        for i in range(ground.size[0]):
            if lost is None and loose[j][i] and i % 4 == 0 and not ground.floor[j][i]:
                x, y = ground.point((i, j))
                if min(p.distance(x, y) for p in places) > 250:
                    lost = (x, y)
    reach = np.array([np.frombuffer(row, np.uint8) for row in seen], bool)
    xs, ys = (ground.low[k] + (np.arange(ground.size[k]) + 0.5) * CELL for k in (0, 1))
    away = np.full((len(places), *reach.shape), 1e9, np.float32)
    for k, p in enumerate(places):
        for f in p.floors:
            np.minimum(away[k], np.hypot(np.maximum(np.maximum(f[0] - xs, xs - f[2]), 0)[None], np.maximum(np.maximum(f[1] - ys, ys - f[3]), 0)[:, None]), out=away[k])
    order = np.argsort(away, 0)[:MOST_PLACES + 1]
    fourth = np.where(reach, np.take_along_axis(away, order[MOST_PLACES:], 0)[0], 1e9)
    if fourth.min() < IN_SIGHT - 20:
        j, i = np.unravel_index(fourth.argmin(), fourth.shape)
        crowd = (fourth[j, i], *ground.point((i, j)), [places[k].id for k in order[:, j, i]])
    if lost:
        say(f"the player can get out of the world at X {lost[0]:.0f} Y {lost[1]:.0f}")
    if crowd:
        say(f"at X {crowd[1]:.0f} Y {crowd[2]:.0f} four places are in sight, the last {crowd[0]:.0f} cm away: {', '.join(crowd[3])}")
    more, ways = round_land(places, ground, seen, zone)
    return problems + more + heights(places, ground, seen), notes + ways


def far(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def find_spots(places, ground, seen):
    """For each place without them: open ground with room for a camp, away from fires and bosses, spread as far as it goes."""
    fires = [p.point(f["At"]) for p in places for f in p.row["Watchfires"]]
    lairs = [boss for p in places if p.row.get("Boss") for boss in [p.boss()] if boss]
    found = {}
    for p in places:
        if p.row.get("Spots") or not (p.row.get("Packs") or p.stage.get("encounter", {}).get("fights")):
            continue
        cells = {(i, j) for f in p.floors for (a, b) in [ground.span(f)] for i in range(a[0], b[0] + 1, 4) for j in range(a[1], b[1] + 1, 4) if seen[j][i]}
        good = []
        # Where much lies about, nobody camps, even if none of it is a wall
        things = [p.point(t["at"]) for t in p.stage.get("instances", []) if not t.get("many")]
        squares = {}
        for x, y in things:
            squares.setdefault((x // 200, y // 200), []).append((x, y))
        crowd = lambda at: sum(far(at, q) < 190 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in squares.get((at[0] // 200 + a, at[1] // 200 + b), ()))
        for i, j in sorted(cells):
            at = ground.point((i, j))
            if crowd(at) > 2:
                continue
            around = [(i + x * 5, j + y * 5) for x in (-1, 0, 1) for y in (-1, 0, 1)]
            room = sum(seen[b][a] for a, b in around)
            if room >= 7 and terrain.steep(*at) < LEVEL * 0.8 and min(far(at, f) for f in fires) >= FROM_FIRE + 50 and all(far(at, b) >= FROM_BOSS for b, _ in lairs):
                good.append((room, at))
        spots = []
        while good and len(spots) < MOST_SPOTS:
            # The one furthest from all others, and rather where there is much room.
            best = max(good, key=lambda g: min([far(g[1], s) for s in spots] or [0]) + g[0] * 60)
            if spots and min(far(best[1], s) for s in spots) < SPOT_APART:
                break
            spots.append(best[1])
            good.remove(best)
        found[p.id] = [round(v - p.at[k % 2]) for s in sorted(spots, key=lambda s: s[1]) for k, v in enumerate(s)]
    return found


def pairs(values):
    return [values[i:i + 2] for i in range(0, len(values), 2)]


def stand_in(floors, at, free):
    """A grey stage: dark floors, low walls, a few lamps."""
    step = 100
    free = floors + free
    low = [min(f[k] for f in floors) - 300 for k in (0, 1)]
    high = [max(f[k + 2] for f in floors) + 300 for k in (0, 1)]
    inside = lambda x, y, boxes: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
    boxes = []
    for y in range(int(low[1]), int(high[1]), 20):
        run = None
        for x in range(int(low[0]), int(high[0]) + 20, 20):
            near = inside(x + 10, y + 10, [[f[0] - step, f[1] - step, f[2] + step, f[3] + step] for f in floors])
            solid = x < high[0] and near and not inside(x + 10, y + 10, free)
            if solid and run is None:
                run = x
            elif not solid and run is not None:
                last = next((b for b in boxes if b[0] == run and b[2] == x and b[3] == y), None)
                if last:
                    last[3] = y + 20
                else:
                    boxes.append([run, y, x, y + 20])
                run = None
    lights, here = [], lambda p: [p[0] - at[0], p[1] - at[1]]
    for f in floors:
        if min(f[2] - f[0], f[3] - f[1]) < 900:
            continue
        nx, ny = max(1, round((f[2] - f[0]) / 2600)), max(1, round((f[3] - f[1]) / 2600))
        lights += [{"at": [*here([f[0] + (f[2] - f[0]) * (i + 0.5) / nx, f[1] + (f[3] - f[1]) * (j + 0.5) / ny]), 260], "color": [1.0, 0.6, 0.3], "candelas": 14,
                    "radius": 1300, "flicker": 0.15, "shadows": False, "tag": ""} for i in range(nx) for j in range(ny)]
    return {"grey": True, "parts": [], "instances": [], "lights": lights, "effects": [],
            "blockers": [{"min": moved(b, at, -1)[:2], "max": moved(b, at, -1)[2:]} for b in boxes],
            "camera": {"pitch": 33, "fov": 48, "arm": 2050, "ahead": 110},
            "look": {"Exposure": 0.72, "Fill": 1.5, "Haze": 0.009, "Lamps": 1.9, "LightShafts": 5.0, "Life": [{"Kind": "Mist", "Count": 18}, {"Kind": "Leaves", "Count": 12}]},
            "encounter": {}, "ritual": [], "floors": [v for f in floors for v in moved(f, at, -1)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zone", default="BloodForest")
    parser.add_argument("--stand-ins", action="store_true")
    parser.add_argument("--spots", action="store_true")
    parser.add_argument("--spot", nargs=3, metavar=("PLACE", "X", "Y"))
    args = parser.parse_args()
    rows = json.loads((DATA / f"World_{args.zone}.json").read_text())
    zone = next(z for z in json.loads((DATA / "Zones.json").read_text()) if z["Id"] == args.zone)

    if args.stand_ins:
        real = [Place(r, rows) for r in rows if r["Stage"] not in STAND_INS and (DATA / f"{r['Stage']}.json").exists()]
        for name, floors in STAND_INS.items():
            row = next(r for r in rows if r["Stage"] == name)
            # Open where it meets the floors of the other stand-ins and the openings of the real stages.
            free = [o for p in real for o in p.opens] + [f for other, p in STAND_INS.items() if other != name for f in p]
            stage = stand_in(floors, row["At"], free)
            (DATA / f"{name}.json").write_text(json.dumps(stage, separators=(",", ":")) + "\n")
            print(f"Wrote {name}.json: {len(stage['blockers'])} walls, {len(stage['lights'])} lights")

    if args.spots:
        places = [Place(r, rows) for r in rows if (DATA / f"{r['Stage']}.json").exists()]
        ground = Ground(places)
        found = find_spots(places, ground, ground.walk(places[0].point(places[0].stage["encounter"]["start"])))
        path = DATA / f"World_{args.zone}.json"
        text = path.read_text()
        for name, spots in found.items():
            # The file is written by hand, so only one line is added to it.
            head = text.index(f'"Id": "{name}"')
            line = text.index('"Watchfires": [', head)
            text = text[:line] + f'"Spots": {json.dumps(spots)},\n\t\t' + text[line:]
            print(f"{name}: {len(spots) // 2} spots")
        path.write_text(text)
        rows = json.loads(text)

    if args.spot:
        places = [Place(r, rows) for r in rows if (DATA / f"{r['Stage']}.json").exists()]
        place = next(p for p in places if p.id == args.spot[0])
        ground = Ground(places)
        seen = ground.walk(places[0].point(places[0].stage["encounter"]["start"]))
        x, y = place.point([float(v) for v in args.spot[1:]])
        best = min(((ground.point((i, j)) for j in range(ground.size[1]) for i in range(ground.size[0]) if seen[j][i])), key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)
        print(f"{place.id}: [{best[0] - place.at[0]:.0f}, {best[1] - place.at[1]:.0f}]")
        return

    problems, notes = check(zone, rows)
    print("\n".join(notes + [f"PROBLEM {p}" for p in problems]) if problems else "\n".join(notes + ["No problems found"]))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
