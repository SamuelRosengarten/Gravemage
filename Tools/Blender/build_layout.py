"""Everything about a stage that the game places at run time, without the models. Plain Python, needs no Blender.

    python Tools/Blender/build_layout.py --stage Blackwood            checks that the area can be played
    python Tools/Blender/build_layout.py --stage Blackwood --write    also writes Content/Data/Blackwood.json
    python Tools/Blender/build_layout.py --json Tools/Test/Stages/TestPath.json

A stage is Tools/Blender/<id in lower case>.py with build(), CAMERA and ENCOUNTER. It may also have:

    RITUAL = (x, y)                    middle of the ritual circle
    FLOORS = [[x0, y0, x1, y1]]        solid ground, for areas with a river or an abyss. The rectangles touch at their edges,
                                       every court is one of them, and without them there is ground everywhere
    MATERIALS = {"painted": {name: (roughness scale, normal strength, glow)}, "cutout": {name: glow},
                 "plain": {name: (colour, roughness, metal, glow colour, glow strength)}}
                                       surfaces that the shared ones in Tools/Unreal/import_stage.py do not have
"""

import argparse
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

DATA = HERE.parents[1] / "Content" / "Data"


def load(stage):
    return importlib.import_module(stage.lower())


def flat(values):
    """The game reads lists of numbers, but not lists of lists."""
    return [c for v in values for c in (v if isinstance(v, (list, tuple)) else (v,))]


def floors(module):
    if hasattr(module, "FLOORS"):
        return flat(module.FLOORS)
    return []


def encounter(data):
    data = dict(data)
    flatten = lambda fight: {**fight, **{key: flat(fight[key]) for key in ("gates", "barriers") if key in fight}}
    data = flatten(data)
    if "fights" in data:
        data["fights"] = [flatten(fight) for fight in data["fights"]]
    if "boss" in data:
        data["boss"] = flatten(data["boss"])
    return data


def is_false_moon(light):
    """Blue light without shadows that was hung over the land to brighten it. It is what made everything one blue: see CALM in openwood.py."""
    r, g, b = light["color"]
    return b > r * 1.5 and g > r * 1.2 and g < b * 0.8 and not light["tag"] and not light["flicker"] and not light["shadows"]


def layout(module, stage):
    return {"parts": [p.name for p in stage.parts], "instances": stage.instances, "lights": [light for light in stage.lights if not is_false_moon(light)], "effects": stage.fx,
            "blockers": stage.blockers, "camera": module.CAMERA, "look": getattr(module, "LOOK", {}), "encounter": encounter(module.ENCOUNTER), "ritual": list(getattr(module, "RITUAL", ())),
            "floors": floors(module), **({"open": True, "forestWalls": stage.forest_walls} if hasattr(module, "CLEARINGS") else {})}


def write(name, data):
    path = DATA / f"{name}.json"
    path.write_text(json.dumps(data, separators=(",", ":")))
    return path


# Can it be played? A walk over a grid, with the same rules as the game: Source/RPG/World/RPGPathEncounterComponent.cpp

CELL, BODY = 40, 42


class Ground:
    def __init__(self, data):
        fight = data["encounter"]
        areas = [fight["start"] * 2, fight["exit"]] if fight.get("exit") else [fight["start"] * 2]
        areas += [f["court"] for f in fight["fights"] + [fight["boss"]]]
        self.low = [min(a[k] for a in areas) - 1500 for k in (0, 1)]
        high = [max(a[k + 2] for a in areas) + 1500 for k in (0, 1)]
        self.size = [int((high[k] - self.low[k]) // CELL) + 1 for k in (0, 1)]
        self.walls = set()
        for b in data["blockers"]:
            self.walls |= self.cells([*b["min"], *b["max"]], BODY)
        solid = data.get("floors") or []
        if solid:
            ground = set().union(*(self.cells(solid[i:i + 4]) for i in range(0, len(solid), 4)))
            self.walls |= {(i, j) for i in range(self.size[0]) for j in range(self.size[1])} - ground

    def cells(self, box, grow=0):
        x0, y0, x1, y1 = min(box[0], box[2]) - grow, min(box[1], box[3]) - grow, max(box[0], box[2]) + grow, max(box[1], box[3]) + grow
        first = [max(0, int((v - self.low[k]) // CELL)) for k, v in enumerate((x0, y0))]
        last = [min(self.size[k] - 1, int((v - self.low[k]) // CELL)) for k, v in enumerate((x1, y1))]
        inside = lambda i, j: x0 <= self.low[0] + (i + 0.5) * CELL <= x1 and y0 <= self.low[1] + (j + 0.5) * CELL <= y1
        return {(i, j) for i in range(first[0], last[0] + 1) for j in range(first[1], last[1] + 1) if inside(i, j)}

    def walk(self, start, closed=frozenset()):
        """Every cell that can be reached from any of the cells in start."""
        seen = {c for c in start if c not in self.walls and c not in closed}
        open_cells = list(seen)
        while open_cells:
            i, j = open_cells.pop()
            for c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= c[0] < self.size[0] and 0 <= c[1] < self.size[1] and c not in seen and c not in self.walls and c not in closed:
                    seen.add(c)
                    open_cells.append(c)
        return seen

    def place(self, cell):
        return f"X {self.low[0] + (cell[0] + 0.5) * CELL:.0f} Y {self.low[1] + (cell[1] + 0.5) * CELL:.0f}"


def check(data):
    """What would spoil the area, as a list of sentences. Areas in the older form have their own rules and are not checked."""
    fight = data["encounter"]
    # Open land has no lanes, and its neighbours close it: Tools/Data/world.py judges it
    if "boss" not in fight or data.get("open"):
        return []
    problems = [f"{key} is missing" for key in ("start", "fights", "boss") if key not in fight]
    problems += [f"boss has no {key}" for key in ("at", "trigger", "court") if key not in fight["boss"]]
    problems += [f"fight {i + 1} has no {key}" for i, f in enumerate(fight.get("fights", [])) for key in ("trigger", "court", "barriers", "gates", "waves") if not f.get(key)]
    if problems:
        return problems

    ground = Ground(data)
    barriers = lambda f, grow: set().union(*(ground.cells(f["barriers"][i:i + 4], grow) for i in range(0, len(f.get("barriers", [])), 4)))
    x, y = fight["start"]
    start = ground.cells([x - CELL, y - CELL, x + CELL, y + CELL])
    exit_cells = ground.cells(fight["exit"], BODY) if fight.get("exit") else set()
    reached = ground.walk(start, exit_cells)
    edge = next((c for c in reached if c[0] in (0, ground.size[0] - 1) or c[1] in (0, ground.size[1] - 1)), None)
    if not reached:
        problems.append("the start is inside a blocker")
    elif edge:
        problems.append(f"the player can walk out of the area, for example to {ground.place(edge)}")
    if exit_cells and not ground.walk(start) & ground.cells(fight["exit"]):
        problems.append("the exit cannot be reached")

    fights = [(f"fight {i + 1}", f) for i, f in enumerate(fight["fights"])] + [("the boss fight", fight["boss"])]
    for name, f in fights:
        court, trigger = ground.cells(f["court"]), ground.cells(f["trigger"])
        begins = (court & reached) - barriers(f, 50)
        if not trigger & reached:
            problems.append(f"the trigger of {name} cannot be reached")
        if not begins:
            problems.append(f"{name} never begins: no free spot in its court")
        elif f.get("barriers"):
            outside = ground.walk(begins, barriers(f, BODY) | exit_cells) - ground.cells(f["court"], 150)
            if outside:
                problems.append(f"the barriers of {name} leave a way out at {ground.place(min(outside))}")
        if f is not fight["boss"] and ground.walk(start, trigger) & ground.cells(fight["boss"]["trigger"]):
            problems.append(f"the player can walk around the trigger of {name}")
        gates = f.get("gates", [])
        if len(gates) % 2:
            problems.append(f"the gates of {name} are not pairs")
    at = fight["boss"]["at"]
    if not ground.cells([at[0] - CELL, at[1] - CELL, at[0] + CELL, at[1] + CELL]) & ground.cells(fight["boss"]["court"]) & reached:
        problems.append("the boss stands outside of its court or in a blocker")
    return problems


def report(name, data):
    problems = check(data)
    for problem in problems:
        print(f"PROBLEM {name}: {problem}")
    if not problems:
        print(f"{name}: no problems found")
    return not problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage")
    parser.add_argument("--json")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.json:
        sys.exit(0 if report(Path(args.json).stem, json.loads(Path(args.json).read_text())) else 1)
    if not args.stage:
        parser.error("--stage or --json is needed")
    module = load(args.stage)
    data = layout(module, module.build())
    good = report(args.stage, data)
    if args.write:
        print(f"Wrote {write(args.stage, data)}")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
