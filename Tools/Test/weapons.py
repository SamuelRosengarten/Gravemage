"""Checks the weapons of all classes on paper, without the engine.

    python Tools/Test/weapons.py             problems, then a table of every attack
    python Tools/Test/weapons.py --merged    also the numbers of every pair of the new families

What it checks: every key and every enum value in the weapon files is one that Source/RPG/Core knows (the loader ignores what it does
not know), every id exists, every class can start, every family has a pool of drops, merged attacks can be paid by a new character,
and the twist of a named recipe belongs to a carrier that has code for it.

The table: damage per second and per mana against one enemy and against a crowd, for a player who keeps using the one attack.
Rough on purpose. It is there to compare weapons with each other, not to predict a fight.
"""

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "Source" / "RPG" / "Core"
FUSION = (ROOT / "Source" / "RPG" / "Crafting" / "RPGSpellFusion.cpp").read_text(encoding="utf-8-sig")
HEADERS = "".join((CORE / name).read_text(encoding="utf-8-sig") for name in ("RPGTypes.h", "RPGDataRows.h"))
BASE_MANA = 100
problems = []


def rows(name):
    return {row["Id"]: row for row in json.loads((ROOT / "Content" / "Data" / f"{name}.json").read_text(encoding="utf-8-sig"))}


# --- What the headers know ------------------------------------------------------------------------------------------

def strip_comments(text):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))


def read_enums():
    return {name: [v.strip() for v in body.split(",") if v.strip()]
            for name, body in re.findall(r"enum class (\w+)\s*:\s*uint8\s*\{(.*?)\};", strip_comments(HEADERS), re.S)}


def read_structs():
    found = {}
    for name, body in re.findall(r"struct RPG_API (\w+)\s*\{(.*?)\n\};", strip_comments(HEADERS), re.S):
        found[name] = dict((field, kind.strip()) for kind, field in re.findall(r"UPROPERTY\([^;]*?\"\)\s+([\w<>:, ]+?)\s+(\w+)(?:\s*=[^;]*)?;", body))
    return found


ENUMS, STRUCTS = read_enums(), read_structs()


def check_value(where, kind, value):
    if kind in ENUMS:
        if value not in ENUMS[kind]:
            problems.append(f"{where}: {kind} has no {value}")
    elif kind.startswith("TArray<"):
        for entry in value:
            check_value(where, kind[7:-1].strip(), entry)
    elif kind.startswith("TMap<"):
        key, item = [part.strip() for part in kind[5:-1].split(",")]
        for a, b in value.items():
            check_value(where, key, a)
            check_value(where, item, b)
    elif kind in STRUCTS:
        for field, entry in value.items():
            if field not in STRUCTS[kind]:
                problems.append(f"{where}: {kind} has no {field}")
            else:
                check_value(f"{where}.{field}", STRUCTS[kind][field], entry)
    elif kind in ("float", "int32") and (isinstance(value, bool) or not isinstance(value, (int, float)) or (kind == "int32" and value != int(value))):
        problems.append(f"{where}: {value!r} is not a {kind}")
    elif kind in ("FName", "FString") and not isinstance(value, str):
        problems.append(f"{where}: {value!r} is not a text")


# --- Merging, as in RPGSpellFusion.cpp ------------------------------------------------------------------------------

def constant(name):
    return float(re.search(r"\b" + name + r"\s*=\s*(-?[\d.]+)f?;", FUSION).group(1))


RULE = {name: constant(name) for name in ("ManaDiscount", "MaxManaCost", "SlowestCooldownShare", "OtherCooldownShare", "GiantCooldown", "CarrierDamage",
                                          "PayloadDamage", "MaxCarrierWeight", "MaxPayloadWeight", "MinCastTime")}
RANK = {shape: int(rank) for shape, rank in re.findall(r"case ERPGSpellShape::(\w+): return (\d+);", FUSION)}
INSTANT = ("Blink", "Shield", "Guard", "Lunge", "Shelter")
# The carriers with code for a twist. Twists that live in the hit itself or in the toolbar work everywhere.
TWIST_CARRIERS = {"Echo": ("Projectile", "Slam", "Leap", "Mark"), "Aftershock": ("GroundArea", "Slam", "Leap"), "Vengeance": ("Shield", "Guard"),
                  "DeepFreeze": ("Shield", "Guard"), "Convergence": ("GroundArea",), "Pierce": ("Projectile",)}
# These belong to a part of the attack, which may be the payload.
TWIST_PARTS = {"ChainReturns": "Chain", "Superconduct": "Chain"}


def carrier_key(spell):
    return (RANK.get(spell["Shape"], 14), spell["Shape"] == "GroundArea" and spell["Count"] > 1, spell.get("Path") != "Furrow", -spell["Damage"], spell["Id"])


def merge(a, b):
    """Carrier, payload (or None), cooldown, mana and cast time of two attacks."""
    first, second = sorted((a, b), key=carrier_key)
    slow, quick = max(a["Cooldown"], b["Cooldown"]), min(a["Cooldown"], b["Cooldown"])
    mana = round(min((a["ManaCost"] + b["ManaCost"]) * RULE["ManaDiscount"], RULE["MaxManaCost"]))
    same = a["Id"] == b["Id"]
    cooldown = slow * (1 + RULE["GiantCooldown"]) if same else slow * RULE["SlowestCooldownShare"] + quick * RULE["OtherCooldownShare"]
    cast = 0 if first["Shape"] in INSTANT else max(a["CastTime"], b["CastTime"], RULE["MinCastTime"])
    return first, None if same else second, cooldown, mana, cast


# --- Damage ---------------------------------------------------------------------------------------------------------

AILMENT = {"Fire": 0.30, "Nature": 0.45, "Physical": 0.35}


def crowd(radius):
    """Enemies that an attack of this radius meets in an ordinary fight."""
    return min(6.0, 1 + (radius / 145.0) ** 1.5)


def damage(s):
    """Against one enemy, and against a crowd, for one use."""
    shape, d = s["Shape"], s["Damage"]
    ticks = s["Duration"] / max(0.05, s["TickInterval"])
    if shape == "Swing":
        one = d * s["Count"]
        many = one * crowd(s["Range"] * math.sqrt(s.get("Arc", 120) / 360))
    elif shape in ("Slam", "Leap"):
        one, inner = d, crowd(s["Radius"])
        many = d * (inner + 0.45 * max(0, crowd(s["Radius"] * max(1, s.get("Wave", 0))) - inner))
    elif shape == "Whirl":
        one, many = d * ticks * 0.9, d * ticks * 0.9 * crowd(s["Radius"])
    elif shape == "Lunge":
        one, many = d, d * min(4, 1 + s["Range"] / 330)
    elif shape == "Guard":
        # Without anything stored. Every blow that it stops comes on top.
        one, many = d, d * crowd(s["Range"] * 0.7)
    elif shape == "Shelter":
        one, many = d * ticks * 0.6, d * ticks * 0.6 * crowd(s["Radius"])
    elif shape == "Mark":
        # The prick, the burst, and a third of what an ordinary weapon does to the marked one meanwhile.
        one = d * 1.2 + 0.35 * 45 * s["Duration"] * 0.6
        many = d * 0.2 + (one - d * 0.2) * crowd(s["Radius"])
    elif shape == "Projectile":
        back = 1.8 if s.get("Path") == "Returning" else 1
        shots = s["Count"] if s.get("Path") == "Homing" else 1 + (s["Count"] - 1) * 0.45
        one = d * back * shots
        reach = crowd(s["Radius"]) if s["Radius"] > 60 else 1
        through = 2.2 if back > 1 or s.get("Path") == "Furrow" else 1 + 0.4 * s.get("Pierces", 0)
        many = d * back * s["Count"] * max(reach, through)
    elif shape == "Nova":
        one, many = d, d * crowd(s["Radius"])
    elif shape == "GroundArea" and s["Count"] > 1:
        one, many = d * s["Count"] * 0.35, d * s["Count"] * 0.35 * crowd(s["Radius"] * 1.6)
    elif shape == "GroundArea":
        one = d * (ticks + 3)
        many = one * crowd(s["Radius"])
    elif shape == "Chain":
        one, many = d, sum(d * 0.9 ** i for i in range(min(5, s["Count"] + 1)))
    elif shape == "Beam":
        one = d * max(1, ticks)
        many = one * 2.2
    elif shape == "Blink":
        one, many = d, d * crowd(s["Radius"])
    else:
        return 0, 0
    # Wounds do not stack: one hit in three seconds counts.
    wounds = sum(AILMENT.get(e, 0) for e in s.get("Infusions", []))
    per_use = min(1, max(s["Cooldown"], 0.1) / 3 + 0.4)
    first = d * wounds * per_use
    return one + first, many + first * many / max(one, 1)


def table(spells, items):
    print(f"{'attack':18}{'family':13}{'shape':11}{'cd':>5}{'mana':>6}{'dps 1':>8}{'dps +':>8}{'dpm 1':>8}{'dpm +':>8}{'mana/s':>8}")
    delay = {row["Wand"]["SpellId"]: row["Wand"]["CastDelay"] for row in items.values() if "Wand" in row}
    totals = {}
    for s in sorted(spells.values(), key=lambda s: (ENUMS["ERPGWeaponFamily"].index(s.get("Family", "Wand")), s["Cooldown"])):
        one, many = damage(s)
        every = max(s["Cooldown"], s["CastTime"] + delay.get(s["Id"], 0.1))
        mana = max(0.01, s["ManaCost"])
        family = s.get("Family", "Wand")
        print(f"{s['Id']:18}{family:13}{s['Shape']:11}{s['Cooldown']:5.2f}{s['ManaCost']:6}{one / every:8.0f}{many / every:8.0f}{one / mana:8.1f}{many / mana:8.1f}{mana / every:8.1f}")
        totals.setdefault(family, []).append((one / every, many / every, one / mana, many / mana, mana / every))
    print()
    for family, lines in totals.items():
        print(f"{family:18}{'average of ' + str(len(lines)):29}" + " " * 11 + "".join(f"{sum(v) / len(v):8.1f}" for v in zip(*lines)))


def main():
    spells, items, fusions, drops, classes = (rows(name) for name in ("Spells", "Items", "Fusions", "WandDrops", "Classes"))
    for name, table_rows, kind in (("Spells", spells, "FRPGSpellRow"), ("Items", items, "FRPGItemRow"), ("Fusions", fusions, "FRPGFusionRow"),
                                   ("WandDrops", drops, "FRPGWandDropRow"), ("Classes", classes, "FRPGClassRow")):
        for row in table_rows.values():
            check_value(f"{name}/{row['Id']}", kind, row)

    weapons = {i: row for i, row in items.items() if row["Type"] == "Staff"}
    for i, row in weapons.items():
        attack = spells.get(row["Wand"]["SpellId"])
        if not attack:
            problems.append(f"{i} has no attack")
        elif attack.get("Family", "Wand") != row["Wand"].get("Family", "Wand"):
            problems.append(f"{i} and its attack are of different families")
        for part in ("NameFront", "NameBack"):
            if not row["Wand"].get(part) or len(row["Wand"][part]) > 24:
                problems.append(f"{i}: {part} is empty or longer than 24")
    used = [row["Wand"]["SpellId"] for row in weapons.values()]
    problems.extend(f"no weapon has the attack {s}" for s in spells if s not in used)
    for s in spells.values():
        problems.extend(f"{s['Id']} has no {part}" for part in ("Phrase", "Noun", "Description") if not s.get(part))

    named = {}
    for f in fusions.values():
        parts = [spells.get(i) for i in f["Ingredients"]]
        if None in parts:
            problems.append(f"{f['Id']} names an attack that does not exist")
            continue
        families = {p.get("Family", "Wand") for p in parts}
        if len(families) > 1:
            problems.append(f"{f['Id']} mixes families")
        named.setdefault(families.pop(), []).append(f["Id"])
        key = tuple(sorted(f["Ingredients"]))
        if any(tuple(sorted(o["Ingredients"])) == key and o is not f for o in fusions.values()):
            problems.append(f"{f['Id']} has the same ingredients as another recipe")
        carrier = min(parts, key=carrier_key)
        if carrier["Shape"] not in TWIST_CARRIERS.get(f["Twist"], (carrier["Shape"],)):
            problems.append(f"{f['Id']}: {carrier['Shape']} does nothing with {f['Twist']}")
        if f["Twist"] in TWIST_PARTS and not any(p["Shape"] == TWIST_PARTS[f["Twist"]] for p in parts):
            problems.append(f"{f['Id']}: no part does anything with {f['Twist']}")
        if f["Twist"] == "HomingShards" and not any(p["Shape"] == "Projectile" for p in parts if p is not carrier):
            problems.append(f"{f['Id']}: nothing that could hunt")

    for d in drops.values():
        problems.extend(f"{d['Id']} drops the unknown weapon {i}" for i in d["WandIds"] if i not in weapons)
        if d.get("AddTo") and d["AddTo"] not in drops:
            print(f"note: {d['Id']} waits for a row called {d['AddTo']}")
    pools = {weapons[i]["Wand"].get("Family", "Wand") for d in drops.values() if d.get("bPool") for i in d["WandIds"]}
    for c in classes.values():
        family = c["Family"]
        mine = [i for i, row in weapons.items() if row["Wand"].get("Family", "Wand") == family]
        if not c["bPlayable"]:
            continue
        if len(c["StartWeapons"]) != 2 or any(i not in mine for i in c["StartWeapons"]):
            problems.append(f"{c['Id']} cannot start")
        if family != "Wand" and family not in pools:
            problems.append(f"{c['Id']} finds nothing")
        wealth = BASE_MANA + c["Stats"].get("MaxMana", 0)
        own = [s for s in spells.values() if s.get("Family", "Wand") == family]
        dear = sorted(own, key=lambda s: -s["ManaCost"])[:3]
        triple = min(sum(s["ManaCost"] for s in dear) * RULE["ManaDiscount"], RULE["MaxManaCost"])
        print(f"{c['Id']}: {len(mine)} weapons, {len(named.get(family, []))} recipes, dearest merge {triple:.0f} of {wealth} mana")
        if triple > wealth:
            problems.append(f"{c['Id']} cannot pay for its dearest merge")

    print()
    table(spells, items)
    if "--merged" in sys.argv:
        for family in ENUMS["ERPGWeaponFamily"]:
            own = sorted((s for s in spells.values() if s.get("Family", "Wand") == family and family != "Wand"), key=lambda s: s["Id"])
            for index, a in enumerate(own):
                for b in own[index:]:
                    carrier, payload, cooldown, mana, cast = merge(a, b)
                    recipe = next((f["DisplayName"] for f in fusions.values() if sorted(f["Ingredients"]) == sorted((a["Id"], b["Id"]))), "")
                    print(f"{carrier['Id']} + {payload['Id'] if payload else 'itself'}: cooldown {cooldown:.1f}, mana {mana} {recipe}")
    print()
    print("\n".join(problems) if problems else "No problems.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
