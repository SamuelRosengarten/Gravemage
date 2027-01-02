"""Finds what the code asks of the altarpiece and the sheets do not have.

    python Tools/UI/check_altar.py

Every name in a call of Carved and its sisters has to be in Content/UI/altar.json, every name of Forged in hud.json, and nothing may be larger
than 2K. Names that are put together at run time are listed in MADE.
"""

import json
import re
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
UI, CODE = REPO / "Content" / "UI", REPO / "Source" / "RPG"
read = lambda name: {r[0] for r in json.loads((UI / name).read_text())["Sprites"]}
data = lambda name: json.loads((REPO / "Content" / "Data" / name).read_text(encoding="utf-8-sig"))
RARITY = ("Empty", "Common", "Uncommon", "Rare", "Epic", "Legendary")
MADE = ([f"{k}_{r}" for k in ("slot", "cell") for r in RARITY] + [f"seal_{r}" for r in RARITY[1:]] + [f"node_{k}_{s}" for k in ("Start", "Small", "Notable", "Keystone") for s in ("far", "near", "own")]
        + [f"flame_{i}" for i in range(8)] + [f"stat_{i}" for i in range(21)] + [f"emblem_{c['Id']}" for c in data("Classes.json")] + [f"tab_{t}" for t in ("Character", "Forge", "Tree", "Map", "Book")])


def main():
    altar, hud, wrong = read("altar.json"), read("hud.json"), []
    bosses = {p["Boss"] for p in data("World_BloodForest.json") if p.get("Boss")}
    visual = {e["Id"]: e.get("VisualId", e["Id"]) for e in data("Enemies.json")}
    wrong += [f"altar.json has no {n}" for n in MADE + [f"face_{visual[b]}" for b in bosses] if n not in altar]
    for path in sorted(CODE.rglob("*.cpp")):
        text = path.read_text(encoding="utf-8")
        for call, rest in re.findall(r"\b(Carved(?:Centered|Part|Nine|Turned)?|Forged|ForgedLoop)\(([^;]*);", text):
            first = rest.split(",")[0] if "?" not in rest.split(",")[0] else rest.split(",")[0]
            for name in re.findall(r'TEXT\("([A-Za-z_0-9]+)"\)', first):
                have = altar if call.startswith("Carved") else hud
                if name not in have and f"{name}_0" not in have and not name.endswith("_") and name not in ("drop", "plate"):
                    wrong.append(f"{path.relative_to(REPO)}: {call} asks for {name}")
    for path in UI.glob("*"):
        if path.suffix in (".png", ".jpg") and path.name.startswith(("altar", "map_BloodForest_")) and max(Image.open(path).size) > 2048:
            wrong.append(f"{path.name} is larger than 2K")
    tree = json.loads((UI / "altar_tree.json").read_text())["Places"]
    wrong += [f"altar_tree.json has no {r['Id']}" for r in data("Upgrades.json") if r["Id"].split("_", 1)[1] not in tree]
    print("\n".join(wrong) or f"Nothing is missing: {len(altar)} carved sprites")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
