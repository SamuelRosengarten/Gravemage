"""Checks Content/Data/Combos.json: names, and that the chain of each class deals what its strike dealt before there were chains.

    python Tools/Data/check_combos.py

One target, no attack speed, and the critical hits of a character without any equipment. Damage from behind is shown on its own.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CRIT = 1 + 0.05 * 0.75
CRIT_DAMAGE = 1.75
# Damage per second of the strikes at commit ea390e3, in parts of StrikePower: every third swing was a third stronger, of a flurry only its last cut.
BEFORE = {"Greatsword": 37 * (2 + 1.35) / 3 / 0.72, "SwordShield": 42 * (2 + 1.35) / 3 / 0.52, "Dagger": 8 * (3 + 3 + 3.35) / 3 / 0.5, "Wand": 11 / 0.28,
          # Never had a strike without a chain: this is what they are meant to deal. Servants, marks, aimed shots and puddles come on top.
          "Bell": 34, "Scythe": 58, "Bow": 51, "Flask": 31}
STRIKES = {"Greatsword": "WideCleave", "SwordShield": "CarvingLesson", "Dagger": "SpoonFlurry", "Wand": "ArcaneBolt",
           "Bell": "SupperTime", "Scythe": "FirstFruits", "Bow": "LuckyShot", "Flask": "SourGrapes"}
LIMIT = 0.10


def names(path, enum):
    body = re.search(r"enum class " + enum + r" : uint8\s*\{(.*?)\};", (ROOT / path).read_text(encoding="utf-8-sig"), re.S).group(1)
    return set(re.findall(r"^\s*(\w+)\s*,?\s*$", re.sub(r"/\*.*?\*/|//[^\n]*", "", body, flags=re.S), re.M))


def main():
    fields = set(re.findall(r"UPROPERTY\([^)]*\) [\w<>:]+ (\w+)", re.search(r"struct RPG_API FRPGBlowRow(.*?)\n\};", (ROOT / "Source/RPG/Magic/RPGCombo.h").read_text(encoding="utf-8-sig"), re.S).group(1)))
    enums = {"Shape": names("Source/RPG/Core/RPGDataRows.h", "ERPGSpellShape")}
    for key in ("Kind", "Weight", "Death"):
        enums[key] = names("Source/RPG/FX/RPGFXBlow.h", "ERPGBlow" + key)
    spells = {row["Id"]: row for row in json.loads((ROOT / "Content/Data/Spells.json").read_text(encoding="utf-8-sig"))}
    bad = 0
    for row in json.loads((ROOT / "Content/Data/Combos.json").read_text(encoding="utf-8")):
        family, strike = row["Family"], spells[STRIKES[row["Family"]]]
        worth = lambda blow: strike["Damage"] * blow["Damage"] * blow.get("Hits", 1) * (CRIT_DAMAGE if blow.get("bCritical") else CRIT)
        for blow in row["Blows"] + [row["DashStrike"]]:
            wrong = [key for key in blow if key not in fields] + [f"{key} {blow[key]}" for key in enums if key in blow and blow[key] not in enums[key]]
            if wrong or blow["WindUp"] >= blow["Time"]:
                bad += 1
                print(f"{family} {blow['Name']}: {', '.join(wrong) or 'the wind-up is longer than the blow'}")
        seconds = sum(blow["Time"] for blow in row["Blows"])
        now, before = sum(map(worth, row["Blows"])) / seconds, BEFORE[family] * CRIT
        # The first blow after slipping through lands in the back.
        behind = (worth(row["Blows"][0]) * strike.get("BackStab", 0) / seconds) if any(blow.get("bThrough") for blow in row["Blows"]) else 0
        change = now / before - 1
        bad += abs(change) > LIMIT or abs((now + behind) / before - 1) > LIMIT
        print(f"{family:12} {before:6.1f} before, {now:6.1f} now ({change:+.1%})" + (f", {now + behind:.1f} with one blow in the back ({(now + behind) / before - 1:+.1%})" if behind else "")
              + f". Chain {seconds:.2f} s, dash strike {worth(row['DashStrike']) / row['DashStrike']['Time']:.1f} per second")
    sys.exit(f"{bad} problems" if bad else 0)


main()
