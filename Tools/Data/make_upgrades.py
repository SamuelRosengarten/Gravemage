"""Writes the upgrade trees of the eight classes and checks them.

    python Tools/Data/make_upgrades.py

Writes Content/Data/Upgrades.json (FRPGUpgradeRow), 61 nodes for each class of Classes.json. Change numbers and names here,
never in the file. A tree is one start and four branches, Life up, Damage right, the class's own down and Speed left, joined by
bridges between neighbouring branches. X grows to the right and Y downwards, neighbours are 1 apart, and every link is straight
or at 45 degrees. The script fails when a node cannot be reached, two nodes or links collide, an id appears twice, the arrow keys
cannot reach a node, or a whole tree gives more than MAX_DAMAGE times the damage.

Ids are <Class>_Start, <Class>_<Branch><place> and <Class>_Bridge<Branch><Next branch><place>. Saves hold them: keep them stable.
The screen calls a branch by the DisplayName of its small nodes.
"""

import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "Content" / "Data"

BRANCHES = ("Life", "Damage", "Class", "Speed")  # clockwise from the top
# Out along the branch and to its clockwise side.
FRAMES = {"Life": ((0, -1), (1, 0)), "Damage": ((1, 0), (0, 1)), "Class": ((0, 1), (-1, 0)), "Speed": ((-1, 0), (0, -1))}

# name, out, side, kind, linked to. P, Q and S are the first, second and third stat of the branch.
PLACES = [
    ("A1", 1, 0, "P", ["Start"]),
    ("A2", 2, 0, "S", ["A1"]),
    ("L1", 3, -1, "P", ["A2"]),
    ("R1", 3, 1, "Q", ["A2"]),
    ("N1", 4, -2, "Notable1", ["L1"]),
    ("N2", 4, 2, "Notable2", ["R1"]),
    ("L2", 5, -2, "S", ["N1"]),
    ("R2", 5, 2, "P", ["N2"]),
    ("T1", 6, -1, "P", ["L2"]),
    ("T2", 6, 1, "Q", ["R2"]),
    ("N3", 7, 0, "Notable3", ["T1", "T2"]),
    ("K", 8, 0, "Keystone", ["N3"]),
]

# A small node with a share of 1. Shares are fractions, MoveSpeed is in cm/s, the two regenerations per second.
SMALL = {
    "MaxHealth": 14, "Armor": 5, "HealthRegen": 0.6, "MaxMana": 10, "ManaRegen": 0.6, "SpellPower": 0.03, "CritChance": 0.01,
    "CritDamage": 0.05, "AttackSpeed": 0.02, "CooldownReduction": 0.015, "MoveSpeed": 12, "Luck": 0.02, "LifeSteal": 0.004,
    "AreaSize": 0.03, "SummonPower": 0.04, "AfflictionPower": 0.04, "PotionPower": 0.05,
}
WHOLE = {"MaxHealth", "Armor", "MaxMana", "MoveSpeed"}

MAX_DAMAGE = 2.5  # everything bought: at most about +150 %
MAX_NODE = 0.6  # no two nodes closer than this to a link that is not theirs

# For each class: the name of its own branch, how its small nodes of the shared branches are scaled, and per branch the three
# stats of the small nodes, three notables and one keystone.
SHARED = {
    "Life": ("MaxHealth", "Armor", "HealthRegen"),
    "Damage": ("SpellPower", "CritChance", "CritDamage"),
    "Speed": ("AttackSpeed", "CooldownReduction", "MoveSpeed"),
}

CLASSES = {
    "Mage": {
        "branch": "Arcana",
        "scale": {"MaxHealth": 0.8, "Armor": 0.8},
        "Life": [("Warded Skin", {"MaxHealth": 30, "Armor": 8}), ("Second Breath", {"HealthRegen": 1.5, "MaxHealth": 20}),
                 ("Bone Ward", {"Armor": 12, "MaxMana": 15}), ("Stone Shroud", {"MaxHealth": 120, "Armor": 25, "SpellPower": -0.12})],
        "Damage": [("Cruel Study", {"SpellPower": 0.07, "CritChance": 0.02}), ("Killing Word", {"CritDamage": 0.2, "SpellPower": 0.05}),
                   ("Black Flame", {"SpellPower": 0.07, "AfflictionPower": 0.1}), ("Glass Soul", {"SpellPower": 0.24, "CritDamage": 0.2, "MaxHealth": -60})],
        "Speed": [("Quick Hands", {"AttackSpeed": 0.05, "MoveSpeed": 20}), ("Short Words", {"CooldownReduction": 0.04, "AttackSpeed": 0.03}),
                  ("Light Step", {"MoveSpeed": 35, "CooldownReduction": 0.02}), ("Restless Mind", {"AttackSpeed": 0.12, "CooldownReduction": 0.05, "SpellPower": -0.1})],
        "Class": (("MaxMana", "CooldownReduction", "ManaRegen"),
                  [("Deep Well", {"MaxMana": 30, "ManaRegen": 1.5}), ("Wide Circle", {"AreaSize": 0.1, "SpellPower": 0.04}),
                   ("Clear Mind", {"CooldownReduction": 0.04, "MaxMana": 20}), ("Overflow", {"MaxMana": 90, "ManaRegen": 4, "MaxHealth": -50})]),
    },
    "Warrior": {
        "branch": "Fury",
        "scale": {"MaxHealth": 1.25, "Armor": 1.2, "CritChance": 0.8, "CooldownReduction": 0.8},
        "Life": [("Thick Hide", {"MaxHealth": 45, "Armor": 6}), ("Scar Tissue", {"HealthRegen": 2, "MaxHealth": 25}),
                 ("War Plate", {"Armor": 18, "MaxHealth": 20}), ("Unmoved", {"MaxHealth": 160, "Armor": 20, "MoveSpeed": -60})],
        "Damage": [("Heavy Hand", {"SpellPower": 0.08, "CritDamage": 0.1}), ("Skull Splitter", {"CritDamage": 0.2, "CritChance": 0.02}),
                   ("Butcher's Weight", {"SpellPower": 0.07, "AreaSize": 0.06}), ("Headsman", {"SpellPower": 0.22, "CritDamage": 0.3, "AttackSpeed": -0.1})],
        "Speed": [("Battle Rhythm", {"AttackSpeed": 0.06, "MoveSpeed": 15}), ("Old Drill", {"CooldownReduction": 0.04, "AttackSpeed": 0.02}),
                  ("Forced March", {"MoveSpeed": 40, "MaxHealth": 20}), ("Wild Swings", {"AttackSpeed": 0.15, "MoveSpeed": 40, "Armor": -30})],
        "Class": (("AreaSize", "LifeSteal", "MaxHealth"),
                  [("Long Reach", {"AreaSize": 0.1, "SpellPower": 0.04}), ("Red Thirst", {"LifeSteal": 0.012, "MaxHealth": 20}),
                   ("Wide Arc", {"AreaSize": 0.08, "AttackSpeed": 0.03}), ("Blood Rage", {"SpellPower": 0.12, "LifeSteal": 0.025, "MaxHealth": -80})]),
    },
    "Guardian": {
        "branch": "Bulwark",
        "scale": {"MaxHealth": 1.15, "Armor": 1.4, "HealthRegen": 1.2, "CritChance": 0.8, "CritDamage": 0.8, "MoveSpeed": 0.8},
        "Life": [("Oath Keeper", {"MaxHealth": 40, "HealthRegen": 1}), ("Iron Vigil", {"Armor": 20, "MaxHealth": 15}),
                 ("Mending Faith", {"HealthRegen": 2.2, "PotionPower": 0.1}), ("Bastion", {"MaxHealth": 140, "HealthRegen": 3, "SpellPower": -0.15})],
        "Damage": [("Righteous Weight", {"SpellPower": 0.07, "Armor": 8}), ("Sharp Riposte", {"CritDamage": 0.2, "CritChance": 0.02}),
                   ("Hammer of Vows", {"SpellPower": 0.09, "AreaSize": 0.05}), ("Martyr", {"SpellPower": 0.3, "CritDamage": 0.2, "Armor": -40})],
        "Speed": [("Drilled Guard", {"AttackSpeed": 0.05, "Armor": 6}), ("Ready Shield", {"CooldownReduction": 0.05, "AttackSpeed": 0.02}),
                  ("Long Watch", {"MoveSpeed": 30, "CooldownReduction": 0.02}), ("Crusade", {"MoveSpeed": 90, "AttackSpeed": 0.1, "MaxHealth": -60})],
        "Class": (("Armor", "AreaSize", "HealthRegen"),
                  [("Tower Shield", {"Armor": 22, "MaxHealth": 20}), ("Answering Blow", {"SpellPower": 0.08, "Armor": 8}),
                   ("Standing Stone", {"HealthRegen": 2, "AreaSize": 0.08}), ("Living Wall", {"Armor": 70, "AreaSize": 0.1, "MoveSpeed": -70})]),
    },
    "Assassin": {
        "branch": "Venom",
        "scale": {"MaxHealth": 0.75, "Armor": 0.7, "SpellPower": 0.5, "CritDamage": 0.8, "MoveSpeed": 1.3},
        "Life": [("Slippery", {"MaxHealth": 25, "MoveSpeed": 25}), ("Blood Price", {"LifeSteal": 0.01, "MaxHealth": 15}),
                 ("Leather and Luck", {"Armor": 12, "Luck": 0.05}), ("Ghost Skin", {"MaxHealth": 90, "Armor": 25, "CritDamage": -0.25})],
        "Damage": [("Keen Edge", {"CritChance": 0.02, "CritDamage": 0.08}), ("Throat Cutter", {"CritDamage": 0.15, "SpellPower": 0.03}),
                   ("Twin Fangs", {"SpellPower": 0.05, "AttackSpeed": 0.03}), ("Glass Dagger", {"SpellPower": 0.07, "CritChance": 0.05, "MaxHealth": -50})],
        "Speed": [("Fleet Foot", {"MoveSpeed": 40, "AttackSpeed": 0.03}), ("Vanish", {"CooldownReduction": 0.05, "MoveSpeed": 20}),
                  ("Flurry", {"AttackSpeed": 0.06, "CritChance": 0.01}), ("Never Still", {"MoveSpeed": 100, "AttackSpeed": 0.08, "Armor": -25})],
        "Class": (("AfflictionPower", "CritChance", "CritDamage"),
                  [("Open Vein", {"AfflictionPower": 0.1, "CritChance": 0.01}), ("Backstab", {"CritDamage": 0.12, "CritChance": 0.02}),
                   ("Slow Poison", {"AfflictionPower": 0.1, "LifeSteal": 0.008}), ("Death Mark", {"CritChance": 0.03, "CritDamage": 0.1, "MaxHealth": -60})]),
    },
    "Summoner": {
        "branch": "Grave Call",
        "scale": {"MaxHealth": 0.9, "SpellPower": 0.67, "CritDamage": 0.8},
        "Life": [("Borrowed Ribs", {"MaxHealth": 35, "Armor": 8}), ("Soul Stitch", {"HealthRegen": 1.5, "LifeSteal": 0.006}),
                 ("Bone Fence", {"Armor": 14, "MaxHealth": 20}), ("Lich Heart", {"MaxHealth": 150, "HealthRegen": 2, "MaxMana": -40})],
        "Damage": [("Dirge", {"SpellPower": 0.05, "SummonPower": 0.06}), ("Rotting Touch", {"AfflictionPower": 0.1, "SpellPower": 0.03}),
                   ("Cold Command", {"CritChance": 0.02, "CritDamage": 0.15}), ("Own Hands", {"SpellPower": 0.3, "SummonPower": -0.2})],
        "Speed": [("Fast Tolling", {"AttackSpeed": 0.05, "CooldownReduction": 0.02}), ("Ritual Habit", {"CooldownReduction": 0.05, "MaxMana": 15}),
                  ("Grave Walker", {"MoveSpeed": 40, "Luck": 0.04}), ("Frantic Rites", {"CooldownReduction": 0.08, "AttackSpeed": 0.1, "MaxHealth": -50})],
        "Class": (("SummonPower", "MaxMana", "ManaRegen"),
                  [("Grave Chorus", {"SummonPower": 0.12, "MaxMana": 20}), ("Marrow Bond", {"SummonPower": 0.1, "LifeSteal": 0.008}),
                   ("Long Toll", {"AreaSize": 0.1, "ManaRegen": 1.5}), ("Hollow Master", {"SummonPower": 0.3, "SpellPower": -0.2})]),
    },
    "Reaper": {
        "branch": "Harvest",
        "scale": {"MaxHealth": 1.1, "HealthRegen": 1.2, "CooldownReduction": 0.8, "SpellPower": 0.8, "CritDamage": 0.8},
        "Life": [("Fed Flesh", {"MaxHealth": 40, "LifeSteal": 0.006}), ("Pale Vigor", {"HealthRegen": 1.8, "MaxHealth": 20}),
                 ("Shroud Cloth", {"Armor": 14, "MaxMana": 15}), ("Second Death", {"MaxHealth": 130, "Armor": 20, "LifeSteal": -0.015})],
        "Damage": [("Sharpened Scythe", {"SpellPower": 0.06, "CritChance": 0.02}), ("Last Breath", {"CritDamage": 0.18, "SpellPower": 0.03}),
                   ("Withering", {"SpellPower": 0.05, "AfflictionPower": 0.1}), ("Pale Rider", {"SpellPower": 0.18, "CritDamage": 0.15, "HealthRegen": -2, "MaxHealth": -40})],
        "Speed": [("Gliding Step", {"MoveSpeed": 35, "AttackSpeed": 0.03}), ("Turning Wheel", {"AttackSpeed": 0.06, "AreaSize": 0.04}),
                  ("Restless Dead", {"CooldownReduction": 0.05, "MoveSpeed": 20}), ("Whirlwind", {"AttackSpeed": 0.14, "MoveSpeed": 50, "Armor": -30})],
        "Class": (("LifeSteal", "AreaSize", "HealthRegen"),
                  [("Soul Tithe", {"LifeSteal": 0.012, "MaxHealth": 20}), ("Broad Swathe", {"AreaSize": 0.12, "SpellPower": 0.04}),
                   ("Grave Warmth", {"HealthRegen": 1.5, "LifeSteal": 0.008}), ("Famine", {"LifeSteal": 0.035, "SpellPower": 0.1, "MaxHealth": -80})]),
    },
    "Ranger": {
        "branch": "Snares",
        "scale": {"MaxHealth": 0.9, "SpellPower": 0.67, "MoveSpeed": 1.2},
        "Life": [("Trail Hardened", {"MaxHealth": 30, "MoveSpeed": 20}), ("Field Dressing", {"HealthRegen": 1.5, "PotionPower": 0.1}),
                 ("Boiled Leather", {"Armor": 16, "MaxHealth": 15}), ("Hermit", {"MaxHealth": 110, "HealthRegen": 2.5, "CritDamage": -0.25})],
        "Damage": [("Steady Aim", {"CritChance": 0.02, "CritDamage": 0.08}), ("Heartseeker", {"CritDamage": 0.18, "SpellPower": 0.03}),
                   ("Broadheads", {"SpellPower": 0.06, "AfflictionPower": 0.06}), ("Long Shot", {"SpellPower": 0.1, "CritDamage": 0.2, "MoveSpeed": -60})],
        "Speed": [("Quick Draw", {"AttackSpeed": 0.06, "CritChance": 0.01}), ("Fox Feet", {"MoveSpeed": 45, "CooldownReduction": 0.02}),
                  ("Ready Snares", {"CooldownReduction": 0.05, "AttackSpeed": 0.02}), ("Hunted", {"MoveSpeed": 90, "AttackSpeed": 0.1, "MaxHealth": -45})],
        "Class": (("AfflictionPower", "AreaSize", "Luck"),
                  [("Barbed Wire", {"AfflictionPower": 0.1, "AreaSize": 0.06}), ("Hunter's Eye", {"CritChance": 0.02, "CritDamage": 0.1}),
                   ("Trophy Taker", {"Luck": 0.08, "MoveSpeed": 20}), ("Lone Hunter", {"AreaSize": 0.2, "AfflictionPower": 0.18, "Armor": -25})]),
    },
    "Alchemist": {
        "branch": "Brews",
        "scale": {"MaxHealth": 0.95, "SpellPower": 0.67, "CritChance": 0.8, "CritDamage": 0.8, "AfflictionPower": 0.67},
        "Life": [("Iron Stomach", {"MaxHealth": 35, "PotionPower": 0.1}), ("Slow Drip", {"HealthRegen": 2, "MaxHealth": 15}),
                 ("Leather Apron", {"Armor": 16, "MaxHealth": 15}), ("Embalmed", {"MaxHealth": 130, "Armor": 20, "PotionPower": -0.3})],
        "Damage": [("Caustic", {"AfflictionPower": 0.08, "SpellPower": 0.04}), ("Flash Point", {"CritDamage": 0.2, "CritChance": 0.02}),
                   ("Double Measure", {"SpellPower": 0.07, "AreaSize": 0.05}), ("Unstable", {"SpellPower": 0.2, "CritDamage": 0.2, "MaxHealth": -55})],
        "Speed": [("Quick Pour", {"AttackSpeed": 0.05, "CooldownReduction": 0.02}), ("Ready Satchel", {"CooldownReduction": 0.05, "MaxMana": 15}),
                  ("Fume Runner", {"MoveSpeed": 40, "AreaSize": 0.04}), ("Jittery Tonic", {"AttackSpeed": 0.1, "MoveSpeed": 50, "MaxHealth": -50})],
        "Class": (("AreaSize", "PotionPower", "AfflictionPower"),
                  [("Thick Brew", {"AfflictionPower": 0.1, "AreaSize": 0.06}), ("Strong Tonic", {"PotionPower": 0.2, "MaxHealth": 20}),
                   ("Spreading Stain", {"AreaSize": 0.12, "AfflictionPower": 0.06}), ("Volatile Mix", {"AreaSize": 0.2, "AfflictionPower": 0.12, "PotionPower": -0.35})]),
    },
}


def rounded(stat, value):
    return int(round(value)) if stat in WHOLE else round(value, 4)


def small_stats(spec, branch, place):
    stats = spec["Class"][0] if branch == "Class" else SHARED[branch]
    stat = stats["PQS".index(place)]
    return {stat: rounded(stat, SMALL[stat] * (1 if branch == "Class" else spec["scale"].get(stat, 1)))}


def tree(class_id, spec, class_name):
    rows = {}

    def node(name, kind, branch, label, x, y, stats):
        rows[name] = {"Id": f"{class_id}_{name}", "ClassId": class_id, "DisplayName": label, "Kind": kind, "Branch": branch,
                      "X": float(x), "Y": float(y), "Links": [], "Stats": stats}

    def link(a, b):
        for one, other in ((a, b), (b, a)):
            if rows[other]["Id"] not in rows[one]["Links"]:
                rows[one]["Links"].append(rows[other]["Id"])

    node("Start", "Start", "", class_name, 0, 0, {})
    for branch in BRANCHES:
        label = spec["branch"] if branch == "Class" else branch
        special = spec["Class"][1] if branch == "Class" else spec[branch]
        (ox, oy), (sx, sy) = FRAMES[branch]
        for place, out, side, what, before in PLACES:
            name, x, y = branch + place, ox * out + sx * side, oy * out + sy * side
            if what.startswith("Notable"):
                title, stats = special[int(what[-1]) - 1]
                node(name, "Notable", branch, title, x, y, dict(stats))
            elif what == "Keystone":
                title, stats = special[3]
                node(name, "Keystone", branch, title, x, y, dict(stats))
            else:
                node(name, "Small", branch, label, x, y, small_stats(spec, branch, what))
            for other in before:
                link(name, "Start" if other == "Start" else branch + other)

    # Between a branch and the next one clockwise: two steps at 45 degrees and a corner outside them.
    for index, branch in enumerate(BRANCHES):
        following = BRANCHES[(index + 1) % len(BRANCHES)]
        a, b = rows[branch + "R2"], rows[following + "L2"]
        step = ((b["X"] - a["X"]) / 3, (b["Y"] - a["Y"]) / 3)
        points = [(a["X"] + step[0] * k, a["Y"] + step[1] * k) for k in (1, 2)]
        corner = max(((points[0][0], points[1][1]), (points[1][0], points[0][1])), key=lambda p: math.hypot(*p))
        names = [f"Bridge{branch}{following}{k}" for k in (1, 2, 3)]
        for name, side, (x, y) in ((names[0], branch, points[0]), (names[1], following, points[1])):
            label = spec["branch"] if side == "Class" else side
            node(name, "Small", side, label, x, y, small_stats(spec, side, "P" if side == branch else "Q"))
        # The corner leans on luck or on what the class drinks.
        stat = "Luck" if index % 2 == 0 else "PotionPower"
        label = spec["branch"] if branch == "Class" else branch
        node(names[2], "Small", branch, label, *corner, {stat: SMALL[stat]})
        link(branch + "R2", names[0])
        link(names[0], names[1])
        link(names[1], following + "L2")
        link(names[0], names[2])
        link(names[2], names[1])
    return list(rows.values())


# --- Checks ----------------------------------------------------------------------------------------------------------

def distances(rows, by_id):
    """Points needed to own each node."""
    start = next(r for r in rows if r["Kind"] == "Start")
    cost, queue = {start["Id"]: 0}, [start["Id"]]
    while queue:
        here = queue.pop(0)
        for other in by_id[here]["Links"]:
            if other not in cost:
                cost[other] = cost[here] + 1
                queue.append(other)
    return cost


def arrow_target(rows, by_id, here, direction):
    """FindNeighbour of SRPGUpgradeScreen.cpp: the best linked node that way, otherwise the nearest node that way."""
    def best(candidates, cone):
        found, lowest = None, float("inf")
        for row in candidates:
            if row is here:
                continue
            dx, dy = row["X"] - here["X"], row["Y"] - here["Y"]
            length = math.hypot(dx, dy)
            along = (dx * direction[0] + dy * direction[1]) / length
            score = length * (2.5 - 1.5 * along)
            if along > cone and score < lowest - 0.001:
                found, lowest = row["Id"], score
        return found

    return best([by_id[i] for i in here["Links"]], 0.35) or best(rows, 0.6)


def check(class_id, rows):
    by_id = {r["Id"]: r for r in rows}
    problems = []
    cost = distances(rows, by_id)
    problems += [f"{i} cannot be reached" for i in by_id if i not in cost]
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if math.hypot(a["X"] - b["X"], a["Y"] - b["Y"]) < 0.99:
                problems.append(f"{a['Id']} and {b['Id']} overlap")
    for row in rows:
        for other in row["Links"]:
            to = by_id[other]
            dx, dy = to["X"] - row["X"], to["Y"] - row["Y"]
            if not (abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6):
                problems.append(f"{row['Id']} to {other} is neither straight nor at 45 degrees")
            for third in rows:
                if third["Id"] in (row["Id"], other):
                    continue
                t = max(0.0, min(1.0, ((third["X"] - row["X"]) * dx + (third["Y"] - row["Y"]) * dy) / (dx * dx + dy * dy)))
                if math.hypot(row["X"] + dx * t - third["X"], row["Y"] + dy * t - third["Y"]) < MAX_NODE:
                    problems.append(f"the link {row['Id']} to {other} crosses {third['Id']}")
    seen, queue = {rows[0]["Id"]}, [rows[0]["Id"]]
    while queue:
        here = by_id[queue.pop()]
        for direction in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            target = arrow_target(rows, by_id, here, direction)
            if target and target not in seen:
                seen.add(target)
                queue.append(target)
    problems += [f"the arrow keys do not reach {i}" for i in by_id if i not in seen]
    return problems, cost


def totals(rows):
    out = {}
    for row in rows:
        for stat, value in row["Stats"].items():
            out[stat] = out.get(stat, 0) + value
    return out


def damage_factor(stats):
    """Damage with every node owned, against a fresh character: power, crits, speed, cooldowns and half of what only some attacks use."""
    chance = min(1.0, 0.05 + stats.get("CritChance", 0))
    crit = (1 + chance * (1.75 + stats.get("CritDamage", 0) - 1)) / (1 + 0.05 * 0.75)
    own = max(stats.get("AfflictionPower", 0), stats.get("SummonPower", 0))
    return ((1 + stats.get("SpellPower", 0)) * crit * (1 + stats.get("AttackSpeed", 0))
            / (1 - 0.5 * stats.get("CooldownReduction", 0)) * (1 + 0.5 * own))


def main():
    classes = json.loads((DATA / "Classes.json").read_text(encoding="utf-8"))
    assert [c["Id"] for c in classes] == list(CLASSES), "Classes.json and CLASSES name other classes"
    everything, problems = [], []
    for row in classes:
        class_id = row["Id"]
        rows = tree(class_id, CLASSES[class_id], row["DisplayName"])
        found, cost = check(class_id, rows)
        problems += found
        factor = damage_factor(totals(rows))
        if factor > MAX_DAMAGE:
            problems.append(f"{class_id}: the whole tree gives {factor:.2f} times the damage")
        kinds = {k: sum(r["Kind"] == k for r in rows) for k in ("Small", "Notable", "Keystone")}
        print(f"{class_id}: {len(rows)} nodes {kinds}, all of it x{factor:.2f} damage, "
              f"notables from {min(cost[r['Id']] for r in rows if r['Kind'] == 'Notable')} points, "
              f"keystones from {min(cost[r['Id']] for r in rows if r['Kind'] == 'Keystone')}")
        everything += rows
    ids = [r["Id"].lower() for r in everything]  # FName does not see the case
    problems += [f"id {i} appears twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if problems:
        print("\n".join(problems[:40]))
        sys.exit(1)
    lines = ",\n".join("\t" + json.dumps(r, separators=(",", ":")) for r in everything)
    (DATA / "Upgrades.json").write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"{len(everything)} rows, {(DATA / 'Upgrades.json').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
