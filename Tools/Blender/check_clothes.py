"""Builds the parts of every worn piece without Blender: the same parts for every hero, only bones that exist, no holes in the lists.

    python Tools/Blender/check_clothes.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import characters
import clothes
from sculpted import Sculpted


def main():
    problems = []
    for robe in clothes.ROBES:
        first = None
        for hero in clothes.BODIES:
            m = Sculpted(robe)
            clothes.build(m, robe, hero)
            known = {b for b, _, _ in characters.sculpture(hero)[0].bones}
            used = {b for i, p in enumerate(m.parts) for w in m.weigh(i, p["verts"]) for b, _ in w}
            if used - known:
                problems.append(f"{robe} on {hero}: unknown bones {sorted(used - known)}")
            shape = [(len(p["verts"]), p["faces"], p["sub"]) for p in m.parts]
            first = first or shape
            if shape != first:
                problems.append(f"{robe} on {hero} has other parts than on {next(iter(clothes.BODIES))}")
        print(f"{robe}: {len(first)} parts")
    for name, (builder, _) in clothes.SMALL.items():
        m = Sculpted(name)
        m.bones = [("root", (0, 0, 0), None)]
        builder(m)
        print(f"{name}: {len(m.parts)} parts")
    for line in problems:
        print("PROBLEM " + line)
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
