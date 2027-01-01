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

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "Content" / "Data"

CELL, BODY = 40, 42
# Same as in Source/RPG/World/RPGOpenWorldComponent.cpp
MOST_PLACES, IN_SIGHT = 3, 2700
# Same as in RPGCampEncounterComponent.cpp: from a camp to a watchfire, to the next camp, and to a sleeping boss
FROM_FIRE, FROM_CAMP, FROM_BOSS = 1700, 1700, 1500
MOST_SPOTS, SPOT_APART = 24, 1150
MAP_SHAPE = 832 / 468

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
            if seen[j][i] and i % 8 == 0 and j % 8 == 0:
                x, y = ground.point((i, j))
                near = sorted((p.distance(x, y), p.id) for p in places)
                if len(near) > MOST_PLACES and near[MOST_PLACES][0] < IN_SIGHT and (crowd is None or near[MOST_PLACES][0] < crowd[0]):
                    crowd = (near[MOST_PLACES][0], x, y, [n for _, n in near[:MOST_PLACES + 1]])
    if lost:
        say(f"the player can get out of the world at X {lost[0]:.0f} Y {lost[1]:.0f}")
    if crowd:
        say(f"at X {crowd[1]:.0f} Y {crowd[2]:.0f} four places are in sight, the last {crowd[0]:.0f} cm away: {', '.join(crowd[3])}")
    return problems, notes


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
        for i, j in sorted(cells):
            at = ground.point((i, j))
            around = [(i + x * 5, j + y * 5) for x in (-1, 0, 1) for y in (-1, 0, 1)]
            room = sum(seen[b][a] for a, b in around)
            if room >= 7 and min(far(at, f) for f in fires) >= FROM_FIRE + 50 and all(far(at, b) >= FROM_BOSS for b, _ in lairs):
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
