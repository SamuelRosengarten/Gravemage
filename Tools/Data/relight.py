"""Writes the light of the land into its stages again, without building any of them: LOOK of each module, and no false moons.

    python Tools/Data/relight.py [WildsHeath ...]
"""

import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "Blender"))
import build_layout  # noqa: E402

# Rooms and courts with a light of their own
ELSEWHERE = ("BloodAltar",)


def main():
    rows = json.loads((ROOT / "Content" / "Data" / "World_BloodForest.json").read_text(encoding="utf-8-sig"))
    for name in sys.argv[1:] or [r["Stage"] for r in rows if r["Stage"] not in ELSEWHERE]:
        path = ROOT / "Content" / "Data" / f"{name}.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        before = len(data["lights"])
        data["look"] = importlib.import_module(name.lower()).LOOK
        data["lights"] = [light for light in data["lights"] if not build_layout.is_false_moon(light)]
        build_layout.write(name, data)
        print(f"{name}: {before} lights, now {len(data['lights'])}")


if __name__ == "__main__":
    main()
