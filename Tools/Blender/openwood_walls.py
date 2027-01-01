"""Writes only the walls and floors of the open places again, after a change in openwood.py. The models stay as they are.

    python Tools/Blender/openwood_walls.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import build_layout
import openwood
from courtyard import Stage

STAGES = {"blackwood": "Blackwood", "wildsford": "WildsFord", "wildsroad": "WildsRoad", "wildshill": "WildsHill", "redford": "RedFord", "gallowsgate": "GallowsGate"}
for name, stage in STAGES.items():
    path = build_layout.DATA / f"{stage}.json"
    data = json.loads(path.read_text())
    old = data.get("forestWalls")
    fresh = Stage()
    openwood.walls(fresh, name)
    if old is None:
        raise SystemExit(f"{stage}.json was written before its walls were counted: build the stage once")
    data["blockers"] = fresh.blockers + data["blockers"][old:]
    data["forestWalls"] = len(fresh.blockers)
    data["floors"] = build_layout.floors(build_layout.load(stage))
    build_layout.write(stage, data)
    print(f"{stage}: {len(fresh.blockers)} walls and {len(data['floors']) // 4} floors")
