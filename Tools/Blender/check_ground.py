"""No ground of one place may lie over the floor of another, and no way may be without ground: builds the stages without Blender and measures every triangle of their land.

    python Tools/Blender/check_ground.py [WildsRidge ...]      all of them, four at a time, or only these

The floor of a place is the height of the land (terrain.py). What a neighbour draws there has to lie at it or below, or the player would
stand under it. world.py cannot see this, because it only knows walls and floors. Ends with 1 when something is found.
"""

import collections
import importlib
import pickle
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import openwood
import terrain

EARTH = {"clearing_ground", "forest_floor", "forest_road", "cliff_rock", "grove_rock", "swamp_mud", "rutted_mud", "ground_grass", "floor_flagstone", "blood_water", "brook_water"}
OVER, INSIDE = 3.0, -25.0  # cm over the floor, and how far inside of its edge
CELL = 80  # Of the search for holes


def check(stage):
    name = stage.lower()
    s, (ax, ay) = importlib.import_module(name).build(), openwood.place(name)
    others = [(n, *openwood._around(n)) for n in (*openwood.AT, *openwood.SHUT) if n != name]
    # Its own ways may lead into the floor of another. There both have ground at the same height, and only what stands out of it counts
    found = collections.defaultdict(list)
    for part in s.parts:
        for face, material in zip(part.faces, part.materials):
            if material not in EARTH:
                continue
            points = [part.verts[k] for k in face]
            middle = [sum(p[k] for p in points) / len(points) for k in range(3)]
            for n, low, high in others:
                if not (low[0] < middle[0] + ax < high[0] and low[1] < middle[1] + ay < high[1]):
                    continue
                for p in [middle] + [[a + (m - a) * 0.15 for a, m in zip(q, middle)] for q in points]:
                    X, Y = p[0] + ax, p[1] + ay
                    over = p[2] - terrain.height(X, Y)
                    if over > OVER and inside(n, X, Y):
                        found[n, part.name.rstrip("0123456789_"), material].append((round(over), round(X), round(Y)))
                        break
    for (n, part, material), rows in sorted(found.items()):
        print(f"PROBLEM {stage}: {len(rows)} faces of {part} ({material}) lie over the floor of {n}, the highest by {max(rows)[0]} cm at X {max(rows)[1]} Y {max(rows)[2]}")
    if not found:
        print(f"{stage}: no ground over the floor of another place")
    # Where this place has ground, for the search for holes
    covered = set()
    for part in s.parts:
        for face, material in zip(part.faces, part.materials):
            if material in EARTH or material.endswith(("marble", "slabs", "planks", "mud", "peat", "brick", "trim", "carpet")):
                flat = [(part.verts[k][0] + ax, part.verts[k][1] + ay) for k in face]
                xs, ys = [p[0] for p in flat], [p[1] for p in flat]
                for i in range(int(min(xs) // CELL), int(max(xs) // CELL) + 1):
                    for j in range(int(min(ys) // CELL), int(max(ys) // CELL) + 1):
                        x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                        if (i, j) not in covered:
                            sides = [(c - a) * (y - b) - (d - b) * (x - a) for (a, b), (c, d) in zip(flat, flat[1:] + flat[:1])]
                            if min(sides) >= -1 or max(sides) <= 1:
                                covered.add((i, j))
    cover_of(stage).write_bytes(pickle.dumps(covered))
    return 1 if found else 0


def cover_of(stage):
    return Path(tempfile.gettempdir()) / f"gravemage_ground_{stage}.pickle"


def holes():
    """Places that can be walked on and have no ground from anybody. Needs the pickles of all stages."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Data"))
    import world
    rows = openwood._ROWS
    covered = set().union(*(pickle.loads(cover_of(r["Stage"]).read_bytes()) for r in rows))
    places = [world.Place(r, rows) for r in rows]
    ground = world.Ground(places)
    seen = ground.walk(places[0].point(places[0].stage["encounter"]["start"]))
    found, ford, (ax, ay) = collections.defaultdict(list), openwood._module("redford"), openwood.place("redford")
    for j in range(0, ground.size[1], 2):
        for i in range(0, ground.size[0], 2):
            if seen[j][i]:
                x, y = ground.point((i, j))
                # Boards over the water are models, and no part of the ground
                if (int(x // CELL), int(y // CELL)) not in covered and ford._nearest(x - ax, y - ay, ford.OVER_WATER) > 60:
                    found[min(places, key=lambda p: p.distance(x, y)).id].append((round(x), round(y)))
    for name, points in found.items():
        print(f"PROBLEM {name}: {len(points)} points of 80 cm that can be walked on have no ground, such as {points[:: max(1, len(points) // 4)][:5]}")
    if not found:
        print("No holes in the ground")
    return 1 if found else 0


def inside(n, X, Y):
    if n in openwood.AT:
        return openwood._near(n, X, Y) < INSIDE
    ax, ay = openwood.SHUT[n]
    floors = openwood._module(n).FLOORS
    boxes = floors if isinstance(floors[0], (list, tuple)) else [floors[i:i + 4] for i in range(0, len(floors), 4)]
    return openwood._near(n, X, Y) <= 0 and any(x0 - INSIDE < X - ax < x1 + INSIDE and y0 - INSIDE < Y - ay < y1 + INSIDE for x0, y0, x1, y1 in boxes)


if __name__ == "__main__":
    wanted = sys.argv[1:] or [row["Stage"] for row in openwood._ROWS]
    if len(wanted) == 1:
        sys.exit(check(wanted[0]))

    def run(stage):
        done = subprocess.run([sys.executable, __file__, stage], capture_output=True, text=True)
        lines = [line for line in done.stdout.splitlines() if line.startswith(("PROBLEM " + stage + ":", stage + ": no ground"))]
        print("\n".join(lines or [f"PROBLEM {stage} could not be built: {done.stderr[-300:]}"]), flush=True)
        return done.returncode
    with ThreadPoolExecutor(4) as pool:
        worst = max(pool.map(run, wanted))
    missing = [r["Stage"] for r in openwood._ROWS if not cover_of(r["Stage"]).exists()]
    sys.exit(max(worst, holes()) if not missing else worst)
