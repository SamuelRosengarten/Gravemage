"""Writes the upgrade trees of the eight classes and checks them.

    python Tools/Data/make_upgrades.py

Writes Content/Data/Upgrades.json (FRPGUpgradeRow), 40 points for each class of Classes.json, 36 for those in ARTS. Change numbers and names here,
never in the file. A tree is one start and four branches, Life up, Damage right, the class's own down and Speed left, with a way
between neighbouring branches. Each branch has six small nodes, which give 8 to 12 percent or more of something, one larger one, and
three that change how one plays: a perk (ERPGPerk in Core/RPGTypes.h), the strongest at the end. X grows to the right and Y downwards,
neighbours are 1 apart, and every link is straight or at 45 degrees. The own branch of a class in ARTS is another one: six nodes, and
each changes its art by adding to a number of Content/Data/ClassArts.json (FRPGUpgradeRow::Art). The script fails when a node cannot be reached, two nodes or links
collide, an id appears twice, the arrow keys cannot reach a node, a perk or stat is unknown to the game, or a whole tree gives more
than MAX_DAMAGE times the damage.

The points of a node that is gone come back by themselves when a save is loaded. Ids are <Class>_Start and <Class>_<Branch><place>. Saves hold them: keep them stable, or raise the version in Loot/RPGSaveGame.
The screen calls a branch by the DisplayName of its small nodes.
"""

import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "Content" / "Data"

BRANCHES = ("Life", "Damage", "Class", "Speed")  # clockwise from the top
# Out along the branch and to its clockwise side.
FRAMES = {"Life": ((0, -1), (1, 0)), "Damage": ((1, 0), (0, 1)), "Class": ((0, 1), (-1, 0)), "Speed": ((-1, 0), (0, -1))}

# name, out, side, kind, linked to. P, Q and S are the first, second and third small node of the branch.
PLACES = [
    ("A1", 1, 0, "P", ["Start"]),
    ("A2", 2, 0, "S", ["A1"]),
    ("L1", 3, -1, "P", ["A2"]),
    ("R1", 3, 1, "Q", ["A2"]),
    ("N1", 4, -2, "Perk1", ["L1"]),
    ("N2", 4, 2, "Perk2", ["R1"]),
    ("T1", 5, -1, "P", ["N1"]),
    ("T2", 5, 1, "Q", ["N2"]),
    ("N3", 6, 0, "Notable", ["T1", "T2"]),
    ("K", 7, 0, "Perk3", ["N3"]),
]

# The same for a branch that feeds an art. The places that stay have kept their ids.
ART_PLACES = [
    ("A1", 1, 0, "Small", ["Start"]),
    ("A2", 2, 0, "Small", ["A1"]),
    ("N1", 4, -2, "Notable", ["A2"]),
    ("N2", 4, 2, "Notable", ["A2"]),
    ("N3", 6, 0, "Notable", ["N1", "N2"]),
    ("K", 7, 0, "Keystone", ["N3"]),
]

# A small node. Shares are fractions, MoveSpeed is in cm/s, the two regenerations per second. At level 15 health is about 240 and armour 14.
SMALL = {
    "Health": {"MaxHealth": 28}, "Armor": {"Armor": 13}, "Regen": {"HealthRegen": 1.2}, "Flask": {"PotionPower": 0.15}, "Poise": {"Poise": 0.25},
    "Power": {"SpellPower": 0.1}, "Crit": {"CritChance": 0.08, "CritDamage": 0.2}, "Breaking": {"PostureDamage": 0.2},
    "Swift": {"AttackSpeed": 0.08}, "Breath": {"MaxStamina": 0.12}, "Lungs": {"StaminaRegen": 0.14}, "Haste": {"CooldownReduction": 0.08}, "Feet": {"MoveSpeed": 45},
    "Pool": {"MaxMana": 20}, "Flow": {"ManaRegen": 1.8}, "Reach": {"AreaSize": 0.1}, "Thirst": {"LifeSteal": 0.012}, "Wounds": {"AfflictionPower": 0.16},
    "Servants": {"SummonPower": 0.12}, "Luck": {"Luck": 0.12},
}
WHOLE = {"MaxHealth", "Armor", "MaxMana", "MoveSpeed"}

MAX_DAMAGE = 3.0  # everything bought. At the end of the first land about half of the points are there
MAX_NODE = 0.6  # no two nodes closer than this to a link that is not theirs

# The third one of the shared branches is the one closest to the start.
SHARED = {
    "Life": ("Health", "Armor", "Flask"),
    "Damage": ("Power", "Crit", "Breaking"),
    "Speed": ("Swift", "Breath", "Lungs"),
}

# What changes how one plays: name and the sentence on the screen. What they do is in the C++, by the perk.
PERKS = {
    "SecondRoll": ("Second Roll", "The second roll in a row is as good as the first."),
    "StaminaThief": ("Breath Thief", "Your strikes take breath from whoever they hit, and wear them down faster."),
    "LastStand": ("Last Stand", "Once between two fires, a deadly blow leaves you one point of life."),
    "Headsman": ("Headsman", "An execution heals you and gives back stamina."),
    "RedRefill": ("Red Refill", "Every eighth kill puts one more sip into the flask."),
    "QuickSip": ("Quick Sip", "You drink in half the time, and walk on."),
    "Riposte": ("Riposte", "After a perfect dodge, your next blow wears them down three times as much."),
    "Unshaken": ("Unshaken", "While you strike, blows do half the harm and cannot break you."),
    "RollingStrike": ("Rolling Strike", "A strike out of a roll costs no stamina and hits harder."),
    "LongBreath": ("Long Breath", "Stamina comes back almost at once."),
    "FinishersBreath": ("Finisher's Breath", "The third blow of a chain gives back what it cost when it lands."),
    "BloodPrice": ("Blood Price", "Out of stamina, you roll and strike with your life instead."),
    "Cornered": ("Cornered", "Nearly dead, you hit harder and get your breath back twice as fast."),
    "OpeningBlow": ("Opening Blow", "Your first blow against somebody unhurt is half as strong again."),
    "ThickBlood": ("Thick Blood", "Half of your blood stays with you when you die."),
    "CoolHead": ("Cool Head", "A perfect dodge gives back a third of your mana."),
    "Patience": ("Patience", "Stand still for a moment, and the next blow is much harder."),
    "Breaker": ("Breaker", "The weapon's own attack wears them down twice as much."),
    "Encore": ("Encore", "An execution makes the weapon's own attack ready again."),
    "StoneArm": ("Stone Arm", "Blocking costs half the stamina."),
}

# For each class: the name of its own branch and its small nodes there, unless ARTS has them, and for each branch three perks and the larger node. "scale" makes the small
# nodes of the shared branches a little larger or smaller, never less than 8 percent.
CLASSES = {
    "Mage": {
        "scale": {"MaxHealth": 0.9, "Armor": 0.9, "SpellPower": 1.1},
        "Life": ("QuickSip", "ThickBlood", "LastStand", "Bone Ward", {"Armor": 16, "MaxMana": 20}),
        "Damage": ("OpeningBlow", "Patience", "Breaker", "Black Flame", {"SpellPower": 0.14, "AfflictionPower": 0.15}),
        "Speed": ("SecondRoll", "LongBreath", "RollingStrike", "Light Step", {"MoveSpeed": 50, "CooldownReduction": 0.06}),
    },
    "Warrior": {
        "scale": {"MaxHealth": 1.25, "Armor": 1.2},
        "Life": ("Unshaken", "RedRefill", "LastStand", "War Plate", {"Armor": 20, "MaxHealth": 25}),
        "Damage": ("Breaker", "OpeningBlow", "Headsman", "Butcher's Weight", {"SpellPower": 0.14, "PostureDamage": 0.15}),
        "Speed": ("FinishersBreath", "SecondRoll", "LongBreath", "Forced March", {"MoveSpeed": 45, "MaxStamina": 0.1}),
    },
    "Guardian": {
        "scale": {"MaxHealth": 1.15, "Armor": 1.3},
        "Life": ("StoneArm", "QuickSip", "LastStand", "Mending Faith", {"PotionPower": 0.15, "MaxHealth": 30}),
        "Damage": ("Riposte", "Breaker", "Headsman", "Hammer of Vows", {"SpellPower": 0.14, "PostureDamage": 0.2}),
        "Speed": ("FinishersBreath", "RollingStrike", "LongBreath", "Long Watch", {"MoveSpeed": 40, "CooldownReduction": 0.06}),
    },
    "Assassin": {
        "scale": {"MaxHealth": 0.9, "Armor": 0.9, "SpellPower": 0.9, "MoveSpeed": 1.1},
        "Life": ("QuickSip", "ThickBlood", "RedRefill", "Leather and Luck", {"Armor": 16, "Luck": 0.12}),
        "Damage": ("OpeningBlow", "Riposte", "Headsman", "Twin Fangs", {"SpellPower": 0.1, "CritDamage": 0.25}),
        "Speed": ("SecondRoll", "RollingStrike", "FinishersBreath", "Fleet Foot", {"MoveSpeed": 60, "StaminaRegen": 0.1}),
    },
    "Summoner": {
        "branch": "Grave Call", "own": ("Servants", "Pool", "Flow"), "scale": {"MaxHealth": 0.9, "SpellPower": 0.9},
        "Life": ("RedRefill", "ThickBlood", "LastStand", "Bone Fence", {"Armor": 18, "MaxHealth": 20}),
        "Damage": ("Patience", "Breaker", "Encore", "Dirge", {"SpellPower": 0.08, "SummonPower": 0.12}),
        "Class": ("CoolHead", "StaminaThief", "Headsman", "Grave Chorus", {"SummonPower": 0.18, "MaxMana": 20}),
        "Speed": ("SecondRoll", "LongBreath", "QuickSip", "Ritual Habit", {"CooldownReduction": 0.1, "MoveSpeed": 30}),
    },
    "Reaper": {
        "branch": "Harvest", "own": ("Thirst", "Reach", "Wounds"), "scale": {"MaxHealth": 1.1, "SpellPower": 0.9},
        "Life": ("BloodPrice", "RedRefill", "LastStand", "Shroud Cloth", {"Armor": 18, "MaxMana": 15}),
        "Damage": ("Cornered", "OpeningBlow", "Headsman", "Withering", {"SpellPower": 0.12, "AfflictionPower": 0.15}),
        "Class": ("StaminaThief", "Unshaken", "Encore", "Soul Tithe", {"LifeSteal": 0.02, "MaxHealth": 20}),
        "Speed": ("RollingStrike", "FinishersBreath", "LongBreath", "Turning Wheel", {"AttackSpeed": 0.08, "AreaSize": 0.08}),
    },
    "Ranger": {
        "branch": "Snares", "own": ("Wounds", "Reach", "Luck"), "scale": {"MaxHealth": 0.9, "SpellPower": 0.9},
        "Life": ("QuickSip", "ThickBlood", "RedRefill", "Boiled Leather", {"Armor": 18, "MoveSpeed": 25}),
        "Damage": ("OpeningBlow", "Patience", "Breaker", "Broadheads", {"SpellPower": 0.12, "AfflictionPower": 0.12}),
        "Class": ("CoolHead", "Riposte", "Encore", "Barbed Wire", {"AfflictionPower": 0.2, "AreaSize": 0.1}),
        "Speed": ("SecondRoll", "RollingStrike", "LongBreath", "Fox Feet", {"MoveSpeed": 60, "CooldownReduction": 0.05}),
    },
    "Alchemist": {
        "branch": "Brews", "own": ("Reach", "Flask", "Wounds"), "scale": {"MaxHealth": 0.95, "SpellPower": 0.9},
        "Life": ("QuickSip", "RedRefill", "LastStand", "Leather Apron", {"Armor": 18, "MaxHealth": 20}),
        "Damage": ("Breaker", "Riposte", "OpeningBlow", "Double Measure", {"SpellPower": 0.12, "AreaSize": 0.08}),
        "Class": ("Encore", "CoolHead", "StaminaThief", "Thick Brew", {"AfflictionPower": 0.2, "PotionPower": 0.15}),
        "Speed": ("SecondRoll", "ThickBlood", "LongBreath", "Fume Runner", {"MoveSpeed": 50, "CooldownReduction": 0.06}),
    },
}


# What the own branch does to the art, in the order of ART_PLACES: name, the sentence on the screen, and what it adds to which number.
# Every node has to do something on each of the three paths.
ARTS = {
    "Mage": [
        ("Slow Ink", "Sigils stay four seconds longer.", {"SigilSeconds": 4}),
        ("Quick Hand", "You raise the spell of your sigils faster.", {"WindUp": -0.12}),
        ("Firm Grip", "Wounds no longer take a sigil from you.", {"Steadfast": 1}),
        ("Motley", "Three different sigils give back a tenth of your mana.", {"Motley": 0.1}),
        ("Heavy Script", "The spells of your sigils wear them down half as much again.", {"Posture": 0.5}),
        ("Said Twice", "What follows a spell of three sigils follows twice.", {"ThenAgain": 1}),
    ],
    "Warrior": [
        ("Long Grudge", "Your rage stays five seconds longer after the last blow.", {"FadeAfter": 5}),
        ("Open Wounds", "Wounds feed your rage half as much again.", {"GainWound": 60}),
        ("Red Breath", "The third stage of rage gives back all your stamina.", {"Breath": 1}),
        ("Long Arm", "The great blow reaches a quarter further.", {"Reach": 0.25}),
        ("Cinders", "The great blow of the third stage sets them on fire, and a rage that burns down takes everybody around with it.", {"Cinders": 1}),
        ("Embers", "A great blow leaves one stage of rage behind.", {"Leftover": 33}),
    ],
    "Guardian": [
        ("Wide Eye", "You have a little longer to catch a blow.", {"Window": 0.04}),
        ("Light Arm", "Thrusting the shield costs a third less stamina.", {"Breath": -6}),
        ("Long Memory", "Debts last fifteen seconds longer.", {"DebtSeconds": 15}),
        ("Forgiven", "Wounds no longer take a debt from you.", {"Steadfast": 1}),
        ("Shaken", "Each catch wears down everybody close to you.", {"Shock": 18}),
        ("Usury", "A second catch within three seconds counts twice.", {"Usury": 1}),
    ],
    "Assassin": [
        ("Longer Dusk", "The shadow lasts almost a second longer.", {"ShadowSeconds": 0.8}),
        ("Long Stride", "You step behind them from further away.", {"StepReach": 150}),
        ("Clean Hands", "A kill out of the shadow gives back half of your energy.", {"KillPool": 0.5}),
        ("Smoke Screen", "Smoke stays where you vanish, and takes most of the harm off you while you stand in it.", {"Smoke": 1}),
        ("Deep Cut", "The stab bleeds for a long time. Poison out of the shadow bites deeper.", {"Bleed": 1}),
        ("Second Shadow", "One step more before the shadow ends.", {"Steps": 1}),
    ],
}


def rounded(stat, value):
    return int(round(value)) if stat in WHOLE else round(value, 4)


def small_stats(spec, branch, place):
    names = spec["own"] if branch == "Class" else SHARED[branch]
    scale = {} if branch == "Class" else spec["scale"]
    return {stat: rounded(stat, value * scale.get(stat, 1)) for stat, value in SMALL[names["PQS".index(place)]].items()}


def tree(class_id, spec, class_name):
    rows = {}

    def node(name, kind, branch, label, x, y, stats, perk="None"):
        rows[name] = {"Id": f"{class_id}_{name}", "ClassId": class_id, "DisplayName": label, "Kind": kind, "Branch": branch,
                      "X": float(x), "Y": float(y), "Links": [], "Stats": stats}
        if perk != "None":
            rows[name] |= {"DisplayName": PERKS[perk][0], "Perk": perk, "Text": PERKS[perk][1]}

    def link(a, b):
        for one, other in ((a, b), (b, a)):
            if rows[other]["Id"] not in rows[one]["Links"]:
                rows[one]["Links"].append(rows[other]["Id"])

    node("Start", "Start", "", class_name, 0, 0, {})
    for branch in BRANCHES:
        if branch == "Class" and class_id in ARTS:
            (ox, oy), (sx, sy) = FRAMES[branch]
            for (place, out, side, kind, before), (title, text, numbers) in zip(ART_PLACES, ARTS[class_id], strict=True):
                node(branch + place, kind, branch, title, ox * out + sx * side, oy * out + sy * side, {})
                rows[branch + place] |= {"Text": text, "Art": numbers}
                for other in before:
                    link(branch + place, "Start" if other == "Start" else branch + other)
            continue
        label = spec["branch"] if branch == "Class" else branch
        *perks, title, large = spec[branch]
        (ox, oy), (sx, sy) = FRAMES[branch]
        for place, out, side, what, before in PLACES:
            name, x, y = branch + place, ox * out + sx * side, oy * out + sy * side
            if what.startswith("Perk"):
                node(name, "Keystone" if place == "K" else "Notable", branch, "", x, y, {}, perks[int(what[-1]) - 1])
            elif what == "Notable":
                node(name, "Notable", branch, title, x, y, dict(large))
            else:
                node(name, "Small", branch, label, x, y, small_stats(spec, branch, what))
            for other in before:
                link(name, "Start" if other == "Start" else branch + other)
    # From one branch to the next one clockwise, without going back to the start.
    for index, branch in enumerate(BRANCHES):
        link(branch + "N2", BRANCHES[(index + 1) % len(BRANCHES)] + "N1")
    return list(rows.values())


def enum_names(name):
    text = (REPO / "Source/RPG/Core/RPGTypes.h").read_text(encoding="utf-8-sig")
    body = re.search(r"enum class " + name + r" : uint8\s*\{(.*?)\};", text, re.S).group(1)
    return set(re.findall(r"^\s*(\w+)\s*,?\s*$", re.sub(r"/\*.*?\*/|//[^\n]*", "", body, flags=re.S), re.M))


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


def art_problems(class_id, rows):
    """Numbers that the code of the art does not read, in the tree and in ClassArts.json."""
    code = REPO / "Source/RPG/Classes" / f"RPGArt{class_id}.cpp"
    known = {"Cooldown"} | set(re.findall(r'(?:Number|Has)\(TEXT\("(\w+)"\)', code.read_text(encoding="utf-8-sig")))
    arts = [r for r in json.loads((DATA / "ClassArts.json").read_text(encoding="utf-8")) if r["ClassId"] == class_id]
    problems = [f"{r['Id']}: the art does not know {n}" for r in rows + arts for n in r.get("Art", r.get("Numbers", {})) if n not in known]
    if [r["Kind"] for r in arts] != ["Art", "Path", "Path", "Path"]:
        problems.append(f"{class_id}: ClassArts.json needs one art and three paths")
    return problems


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
    stats, perks = enum_names("ERPGStat"), enum_names("ERPGPerk")
    problems += [f"the game does not know the perk {p}" for p in PERKS if p not in perks]
    problems += [f"nothing gives the perk {p}" for p in perks - {"None"} if p not in PERKS]
    for row in classes:
        class_id = row["Id"]
        rows = tree(class_id, CLASSES[class_id], row["DisplayName"])
        found, cost = check(class_id, rows)
        problems += found
        problems += [f"{r['Id']}: unknown stat {s}" for r in rows for s in r["Stats"] if s not in stats]
        own = [r["Perk"] for r in rows if "Perk" in r]
        points, perks_wanted = (36, 9) if class_id in ARTS else (40, 12)
        if len(rows) != points + 1 or len(own) != perks_wanted or len(set(own)) != perks_wanted:
            problems.append(f"{class_id}: {len(rows) - 1} points and {len(set(own))} perks instead of {points} and {perks_wanted}")
        problems += art_problems(class_id, rows) if class_id in ARTS else []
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
