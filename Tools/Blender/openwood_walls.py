"""Writes only the walls and floors of the open places again, after a change in openwood.py. The models stay as they are.

    python Tools/Blender/openwood_walls.py [WildsMoor ...]      all of them, four at a time, or only these

A place without a stage yet gets one with nothing but its walls and floors, so that Tools/Data/world.py can judge the layout first.
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import build_layout
import openwood
from courtyard import Stage

STAGES = {"blackwood": "Blackwood", "wildsford": "WildsFord", "wildsroad": "WildsRoad", "wildshill": "WildsHill", "redford": "RedFord", "gallowsgate": "GallowsGate",
          "wildsmoor": "WildsMoor", "wildsridge": "WildsRidge", "wildsheath": "WildsHeath", "wildsfoot": "WildsFoot", "wildsmeadow": "WildsMeadow"}


def redo(name, stage):
    path, module = build_layout.DATA / f"{stage}.json", build_layout.load(stage)
    empty = {"parts": [], "instances": [], "lights": [], "effects": [], "blockers": [], "camera": module.CAMERA, "look": {}, "encounter": {}, "ritual": [], "floors": [], "open": True, "forestWalls": 0}
    data = json.loads(path.read_text()) if path.exists() else empty
    old = data.get("forestWalls")
    fresh = Stage()
    openwood.walls(fresh, name)
    if old is None:
        raise SystemExit(f"{stage}.json was written before its walls were counted: build the stage once")
    data["blockers"] = fresh.blockers + data["blockers"][old:]
    data["forestWalls"] = len(fresh.blockers)
    data["floors"] = build_layout.floors(module)
    build_layout.write(stage, data)
    print(f"{stage}: {len(fresh.blockers)} walls and {len(data['floors']) // 4} floors")


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(STAGES.values())
    if len(wanted) == 1:
        redo(wanted[0].lower(), wanted[0])
    else:
        with ThreadPoolExecutor(4) as pool:
            codes = list(pool.map(lambda stage: subprocess.call([sys.executable, __file__, stage]), wanted))
        sys.exit(max(codes))
