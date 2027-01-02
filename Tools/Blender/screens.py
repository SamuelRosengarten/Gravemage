"""Counts what the heaviest screens of the land have to draw, and what stands in them. Builds the stages without Blender, four at a time.

    python Tools/Blender/screens.py [WildsMoor ...] [--write] [--keep counts.pkl]

--write also writes Content/Data/<Stage>.json, as build_layout.py --write does, so that one build is enough. --keep saves the counts for a comparison.
A screen is what the camera sees at its usual zoom in 4K, about 25 m wide and 32 m deep. All of it is counted at the finest step.
"""

import argparse
import collections
import pickle
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

STAGES = ["Blackwood", "WildsFord", "WildsRoad", "WildsHill", "RedFord", "GallowsGate", "WildsMoor", "WildsRidge", "WildsHeath", "WildsFoot", "WildsMeadow", "WildsWall", "WildsCastle"]
CELL, WIDE, DEEP = 300, 2500, 3300


def count(stage, write, out):
    import build_layout
    module = build_layout.load(stage)
    s = module.build()
    data = build_layout.layout(module, s)
    good = build_layout.report(stage, data)
    if write:
        build_layout.write(stage, data)
    size = {name: p.triangles() for name, p in s.props.items()}
    cells, names, plants = collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
    for thing in s.instances:
        rows = [thing["many"][i:i + 2] for i in range(0, len(thing["many"]), 6)] if thing.get("many") else [thing["at"][:2]]
        for x, y in rows:
            key = int(x // CELL), int(y // CELL)
            cells[key] += size[thing["mesh"]]
            names[key][thing["mesh"].rstrip("0123456789")] += size[thing["mesh"]]
            plants[key] += thing["mesh"].startswith("Plant") and not thing["mesh"].startswith(("PlantStones", "PlantClumpLeaves", "PlantClumpTwigs", "PlantGroveLeaves", "PlantGroveTwigs"))
    for part in s.parts:
        for f in part.faces:
            x, y = part.verts[f[0]][:2]
            key = int(x // CELL), int(y // CELL)
            cells[key] += len(f) - 2
            names[key]["ground and parts"] += len(f) - 2
    a, b = round(DEEP / CELL), round(WIDE / CELL)
    views = {(i, j): sum(cells.get((i + p, j + q), 0) for p in range(a) for q in range(b)) for i, j in cells}
    i, j = max(views, key=views.get)
    inside = collections.Counter()
    for p in range(a):
        for q in range(b):
            inside.update(names.get((i + p, j + q), {}))
    row = {"stage": stage, "good": good, "most": views[i, j], "mean": sum(views.values()) / len(views), "at": ((i + 3) * CELL, (j + b // 2) * CELL), "inside": inside.most_common(9), "plants": sum(plants.values()),
           "view_plants": max(sum(plants.get((i + p, j + q), 0) for p in range(a) for q in range(b)) for i, j in cells), "all": sum(cells.values()), "models": size}
    Path(out).write_bytes(pickle.dumps(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--keep")
    parser.add_argument("--one")
    args = parser.parse_args()
    if args.one:
        count(args.stages[0], args.write, args.one)
        return
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        def run(stage):
            out = Path(folder) / f"{stage}.pkl"
            done = subprocess.run([sys.executable, __file__, stage, "--one", str(out)] + ["--write"] * args.write, capture_output=True, text=True)
            if not out.exists():
                print(f"PROBLEM {stage}: {done.stderr[-700:]}", flush=True)
                return None
            return pickle.loads(out.read_bytes())
        rows = [r for r in pool.map(run, args.stages or STAGES) if r]
    for r in sorted(rows, key=lambda r: -r["most"]):
        print(f"{r['stage']}: heaviest {r['most'] / 1e6:.2f} M at {r['at']}, mean {r['mean'] / 1e6:.2f} M, plants {r['plants']}, at most {r['view_plants']} in a screen{'' if r['good'] else ', PROBLEMS'}")
        print("    " + ", ".join(f"{n} {c // 1000}k" for n, c in r["inside"]))
    if args.keep:
        Path(args.keep).write_bytes(pickle.dumps(rows))


if __name__ == "__main__":
    main()
