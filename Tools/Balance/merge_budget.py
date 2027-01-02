"""Merges greedily and checks that nothing passes the first two rules of docs/POWER.md.

    python Tools/Balance/merge_budget.py                 200 merges for every family and every rank, and every pair and triple of heads once
    python Tools/Balance/merge_budget.py --merges 50 --quick
    python Tools/Balance/merge_budget.py --show Fireball FrostNova      what each bond makes of two attacks

Two ways to measure a weapon, on purpose:
  estimate   the same sums as RPGBond.cpp, which is what the game uses to fit a merged weapon into the rules (its Measure). A change there has to
             be made here as well: the functions have the same names.
  played     the attacks fly, burst and tick on fields of five enemies who stand 120 to 330 cm around the first one, with the numbers read from the
             C++ in Magic/. It knows nothing of the estimate, so it says whether the estimate is right.

Both compare with the best of the heads that are in the weapon, each alone in its own weapon as Items.json has it. That is never more than the
better parent, and because no number comes from a parent it does not matter how often the weapon was merged before.
Left out: blocks and absorbed harm, the chain on the left button (a merge does not touch it), movement, mana, and harm that is wasted on the dead.
"""

import argparse
import itertools
import json
import math
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


# Set by simulate.py --ref: the files of an older commit.
REF = os.environ.get("MERGE_BUDGET_REF", "")


def source(path):
    if REF:
        return subprocess.run(["git", "show", f"{REF}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8-sig")
    return (ROOT / path).read_text(encoding="utf-8-sig")


def rows(name):
    return json.loads(source(f"Content/Data/{name}"))


def constant(text, name):
    found = re.search(r"\b" + name + r"\s*=\s*(-?[\d.]+)f?\s*;", text)
    if not found:
        sys.exit(f"The C++ no longer has the constant {name}. Update Tools/Balance/merge_budget.py.")
    return float(found.group(1))


RULE = {r["Id"]: r["Value"] for r in rows("MergeRules.json")}
BOND = {r["Id"]: r for r in rows("Bonds.json")}
CATALYST = {r["Id"]: r["Traits"] for r in rows("Catalysts.json")}
DEFAULT = dict(Family="Wand", Shape="Projectile", ManaCost=0.0, Cooldown=0.5, CastTime=0.0, Damage=10.0, Range=1500.0, Radius=100.0, Speed=2000.0, Duration=0.0,
               TickInterval=0.25, Count=1, Knockback=0.0, Path="Straight", Pierces=0, Infusions=[], Arc=120.0, Wave=0.0, Execute=0.0, BackStab=0.0, Twist="None", Payloads=[], FanDegrees=9.0,
               Ingredients=[], Element="Arcane")
SPELL = {r["Id"]: dict(DEFAULT, **r) for r in rows("Spells.json")}
FUSION = rows("Fusions.json")
ITEM = {r["Id"]: r for r in rows("Items.json") if r["Type"] == "Staff" and r.get("Wand", {}).get("SpellId") in SPELL}
STRIKES = {ITEM[c["StartWeapons"][0]]["Wand"]["SpellId"] for c in rows("Classes.json") if c.get("StartWeapons") and c["StartWeapons"][0] in ITEM}
FAMILIES = {}
for item in ITEM.values():
    FAMILIES.setdefault(item["Wand"].get("Family", "Wand"), []).append(item["Id"])

FUSE = source("Source/RPG/Crafting/RPGSpellFusion.cpp")
FUSE = {n: constant(FUSE, n) for n in ("ManaDiscount", "SlowestCooldownShare", "OtherCooldownShare", "GiantCooldown", "CarrierDamage", "CarrierDamagePerExtra", "CarrierSize",
                                       "CarrierSizePerExtra", "PayloadDamage", "MaxCarrierWeight", "MaxPayloadWeight", "MinCastTime")}
BELT = source("Source/RPG/Magic/RPGWandBeltComponent.cpp")
BELT = {n: constant(BELT, n) for n in ("SkillRecharge", "GreatStrikeCooldown", "MixLoss")}
HIT = source("Source/RPG/Magic/RPGSpellCombat.cpp")
HIT = {n: constant(HIT, n) for n in ("BurnDamage", "PoisonDamage", "BleedDamage", "ArcDamage", "ArcReach", "ThermalShockScale", "HemorrhageScale", "ExecutionerLife", "ExecutionerScale",
                                     "ChainFalloff", "ReturningFalloff", "SuperconductGrowth", "MaxChainPayloads", "MaxShardRadius", "ShardDamage", "FurrowShardDamage",
                                     "MaxFurrowRadius", "StreamFlashTicks", "PayloadNovaScale")}
SHOT = source("Source/RPG/Magic/RPGSpellProjectile.cpp")
SHOT = {n: constant(SHOT, n) for n in ("EnemyRadius", "PayloadDamage", "EchoDamage", "SplitDamage", "FurrowStep")}
AREA = source("Source/RPG/Magic/RPGSpellGroundArea.cpp")
AREA = {n: constant(AREA, n) for n in ("FieldShotDamage", "FieldPulseDamage", "FieldAreaDamage", "MeteorShardDamage", "MeteorPayloadDamage", "FieldBurstDamage", "AftershockDamage",
                                       "Scatter", "ConvergingScatter", "ConvergencePerEnemy")}
MELEE = source("Source/RPG/Magic/RPGMeleeCombat.cpp")
MELEE = {n: constant(MELEE, n) for n in ("WaveDamage", "LooseReach", "EchoDamage", "AftershockDamage")}
SHELTER = source("Source/RPG/Magic/RPGSpellShelter.cpp")
SHELTER = {n: constant(SHELTER, n) for n in ("ShotDamage", "LashDamage", "EndDamage")}
SHIELD = source("Source/RPG/Magic/RPGSpellShield.cpp")
SHIELD = {n: constant(SHIELD, n) for n in ("ShotDamage", "RevengeDamage", "EndDamage")}


def clamp(x, low, high):
    return max(low, min(high, x))


# --- Fusing, after RPGSpellFusion::Build --------------------------------------------------------------------------------

CARRIERS = ["Blink", "Shield", "Guard", "Leap", "Lunge", "Shelter", "GroundArea", "Mark", "Whirl", "Slam", "Swing", "Projectile", "Beam", "Chain"]
GROWTH = dict(Projectile=1.6, Nova=1.5, GroundArea=1.3, Chain=1.2, Beam=1.4, Blink=2.0, Shield=1.2, Swing=1.5, Slam=1.5, Whirl=1.2, Lunge=1.6, Leap=1.5, Guard=1.4, Shelter=1.2, Mark=1.4)
SIZE = dict(Projectile=0.45, Nova=0.35, GroundArea=0.35, Chain=0.2, Beam=0.7, Blink=0.4, Shield=0.25, Swing=0.0, Slam=0.32, Whirl=0.28, Lunge=0.35, Leap=0.32, Guard=0.0, Shelter=0.25, Mark=0.35)


def rank(shape):
    return CARRIERS.index(shape) if shape in CARRIERS else len(CARRIERS)


def grow(row, copies):
    extra = copies - 1
    if not extra:
        return dict(row)
    out = dict(row, Damage=row["Damage"] * (1 + GROWTH.get(row["Shape"], 0) * extra), Radius=row["Radius"] * (1 + SIZE.get(row["Shape"], 0) * extra))
    if row["Shape"] == "Projectile":
        out["Radius"] = max(out["Radius"], row["Radius"] + 70 * extra)
    if row["Shape"] == "Chain":
        out["Count"] += 3 * extra
    if row["Shape"] == "Swing":
        out["Arc"] = min(360, row["Arc"] + 40 * extra)
    longer = dict(Nova=0.4, Shield=0.35, Whirl=0.2, Guard=0.25, Shelter=0.25).get(row["Shape"], 0)
    out["Duration"] = row["Duration"] * (1 + longer * extra)
    return out


def weight(new, old, power, most):
    return clamp((new / max(0.1, old)) ** power, 1.0, most)


@lru_cache(None)
def fuse(names):
    """names is a sorted tuple."""
    parts = sorted(set(names), key=lambda n: (rank(SPELL[n]["Shape"]), SPELL[n]["Shape"] == "GroundArea" and SPELL[n]["Count"] > 1,
                                             not (SPELL[n]["Shape"] == "Projectile" and SPELL[n]["Path"] == "Furrow"), -SPELL[n]["Damage"], n))
    twist = next((f for f in FUSION if sorted(f["Ingredients"]) == list(names)), None) \
        or next((f for f in FUSION if all(names.count(i) >= f["Ingredients"].count(i) for i in f["Ingredients"])), None) or {}
    extras = len(names) - 1
    lead = SPELL[parts[0]]
    row = grow(lead, names.count(parts[0]))
    row["Id"] = "Fused-" + "+".join(names)
    row["Ingredients"] = list(names)
    infusions = []
    for n in parts:
        for e in [SPELL[n]["Element"]] + SPELL[n]["Infusions"]:
            if e not in infusions:
                infusions.append(e)
    row["Infusions"] = infusions
    row["Twist"] = twist.get("Twist", "None")
    cooldowns = [SPELL[n]["Cooldown"] for n in names]
    slowest = max(cooldowns)
    stream = row["Shape"] == "Beam" and row["Duration"] > 0
    instant = row["Shape"] in ("Blink", "Shield", "Guard", "Lunge", "Shelter")
    row["CastTime"] = 0.0 if instant or stream else max(FUSE["MinCastTime"], *(SPELL[n]["CastTime"] for n in names))
    row["Payloads"] = []
    if len(parts) == 1:
        row["Cooldown"] = slowest * (1 + FUSE["GiantCooldown"] * extras)
        if stream:
            row["Duration"] = row["Cooldown"]
    else:
        row["Cooldown"] = slowest * FUSE["SlowestCooldownShare"] + (sum(cooldowns) - slowest) / extras * FUSE["OtherCooldownShare"]
        w = weight(row["Cooldown"], lead["Cooldown"], 0.5, FUSE["MaxCarrierWeight"])
        row["Damage"] *= (FUSE["CarrierDamage"] + FUSE["CarrierDamagePerExtra"] * (extras - 1)) * (1.0 if stream else w)
        row["Duration"] *= w if stream else 1.0
        size = FUSE["CarrierSize"] + FUSE["CarrierSizePerExtra"] * (extras - 1)
        if row["Shape"] == "Projectile":
            row["Radius"] = max(row["Radius"] * size, row["Radius"] + 40 * (size - 1) / 0.2)
        elif row["Shape"] == "Chain":
            row["Count"] += round((size - 1) * 10)
        elif row["Shape"] == "Beam":
            row["Radius"] *= 1 + (size - 1) * 2
        elif row["Shape"] not in ("Swing", "Guard"):
            row["Radius"] *= size
        for n in parts[1:]:
            power = FUSE["PayloadDamage"] * weight(row["Cooldown"], SPELL[n]["Cooldown"], 0.35, FUSE["MaxPayloadWeight"])
            inner = grow(SPELL[n], names.count(n))
            row["Payloads"].append(dict(inner, Damage=inner["Damage"] * power))
    if stream:
        row["Cooldown"] = max(row["Cooldown"], row["Duration"])
    if twist and row["Shape"] != "Shield":
        row["Damage"] *= twist.get("DamageScale", 1)
    return row


def own_row(name):
    """RPGBondPrivate::GetOwnRow: the strike of a class is done in a big way as the own attack."""
    row = SPELL[name]
    if name not in STRIKES:
        return row
    great = dict(fuse((name, name)))
    great["Cooldown"] = max(great["Cooldown"], BELT["GreatStrikeCooldown"])
    great["Damage"] /= 1 + BELT["MixLoss"]
    great["Id"] = "Great-" + name
    return great


# --- The estimate, after RPGBond.cpp ------------------------------------------------------------------------------------

def count_caught(radius):
    return 1 + 4 * clamp((radius - 80) / 210, 0, 1)


def ticks(row):
    return row["Duration"] / max(0.05, row["TickInterval"])


def count_of_fan(row):
    """How much of it hits somebody at arm's length of a throw, 380 cm away, who is about ten degrees wide to either side."""
    return sum(clamp((11.85 - abs(n - (row["Count"] - 1) / 2) * row["FanDegrees"]) / 4, 0, 1) for n in range(row["Count"]))


def get_use(row):
    shape, caught, number = row["Shape"], count_caught(row["Radius"]), max(1, row["Count"])
    if shape == "Projectile":
        if row["Path"] == "Furrow":
            s, g = 1, caught + 1.3
        elif row["Path"] == "Returning":
            s, g = 2, 2 * min(5, caught + 0.6) * (1.4 if row["Radius"] > 120 else 1)
        else:
            homing = row["Path"] == "Homing"
            s = number if homing else count_of_fan(row)
            g = (number if homing else 1 + 0.8 * (number - 1)) * count_caught(row["Radius"] - 30)
        g += min(0.9, row["Pierces"] * 0.5) * number * (1 + 1.6 * clamp((row["Radius"] - 60) / 90, 0, 1))
    elif shape == "GroundArea":
        if row["Count"] > 1:
            at_random = min(1, ((row["Radius"] + 40) / (1.9 * max(1, row["Radius"]))) ** 2)
            s, g = 1 + (0.5 + 0.5 * at_random) * (number - 1), number * (0.5 * caught + 0.7)
        else:
            s = ticks(row) + 3
            g = s * caught
    elif shape == "Chain":
        s, g = 1, sum(0.9 ** j for j in range(min(4, row["Count"]) + 1))
    elif shape == "Beam":
        s = ticks(row) if row["Duration"] > 0 else 1
        g = s * (1 + min(4, row["Radius"] * 0.022))
    elif shape == "Shield":
        s, g = 0, 0
    elif shape == "Swing":
        s, g = number, number * (1 + 3.2 * clamp(row["Arc"] / 360, 0, 1) * clamp((row["Range"] - 130) / 110, 0, 1.15))
    elif shape in ("Slam", "Leap"):
        s, g = 1, caught + (0.45 * (count_caught(row["Radius"] * row["Wave"]) - caught) if row["Wave"] > 1 else 0)
    elif shape == "Whirl":
        s = ticks(row)
        g = s * caught
    elif shape == "Shelter":
        s = 0.8 * ticks(row)
        g = s * caught
    elif shape == "Lunge":
        s, g = 1, 1 + 1.3 * clamp((row["Range"] - 150) / 350, 0, 1) * row["Radius"] / 85
    elif shape == "Guard":
        s, g = 1, 3.0
    elif shape == "Mark":
        s, g = 1.3, 0.3 + caught
    elif shape in ("Nova", "Blink"):
        s, g = 1, caught
    else:
        s, g = 1, 2.5
    more = row["Damage"] * (1 + max(0, row["Execute"]) * 0.35 + max(0, row["BackStab"]) * 0.25)
    return s * more, g * more


def get_inner_use(row, direct, inside=False):
    """direct: released at somebody who was hit, whom the shards leave alone when he is small. inside: in the middle of the one who is meant."""
    shape = row["Shape"]
    if shape == "Projectile":
        furrow = row["Path"] == "Furrow"
        shards = 3 if furrow else clamp(max(6, row["Count"]), 1, 10)
        each = min(row["Damage"], 36 if furrow else 20) * shards
        caught = count_caught(min(row["Radius"], 130 if furrow else 115))
        found = 1.0 if row["Path"] == "Homing" or not direct else 0.7
        return each * (0.67 if furrow else 0.5) if direct else each, each * found * (caught + 1 if furrow else caught)
    inner = dict(row)
    if shape == "Beam":
        # A cross of four, and all of them go through whoever stands in its middle.
        harm = row["Damage"] * (5 if row["Duration"] > 0 else 1)
        return harm * (4.0 if inside else 2.2), harm * (6.4 if inside else 4.4)
    if shape == "GroundArea":
        inner["Duration"] *= 0.75
        inner["Count"] = max(3, round(row["Count"] * 0.6)) if row["Count"] > 1 else row["Count"]
    elif shape == "Nova":
        inner["Radius"] *= 0.75
    elif shape == "Swing":
        harm = row["Damage"] * math.sqrt(max(1, row["Count"])) * (1 + max(0, row["Execute"]) * 0.35 + max(0, row["BackStab"]) * 0.25)
        return harm, harm * count_caught(row["Range"] * 0.85)
    elif shape == "Blink":
        return 0, 0
    return get_use(inner)


def get_shot_use(row):
    """Fired at the nearest one by something that lasts: up to three, each as strong as it is."""
    if row["Shape"] == "Beam":
        return get_use(dict(row, Duration=0, Damage=row["Damage"] * (5 if row["Duration"] > 0 else 1)))
    return get_use(dict(row, Count=int(clamp(row["Count"], 1, 3)), FanDegrees=1.0))


def inner_interval(inner):
    return clamp(inner["Cooldown"] * 0.4, 0.25, 1.2) if inner["Shape"] == "Projectile" else 1.1 if inner["Shape"] == "Nova" else 0.9


def released(row, inner):
    """What the carrier sets off in one use of it, against one and against five."""
    shape, flies = row["Shape"], inner["Shape"] in ("Projectile", "Beam")
    direct, one, many = False, 0.85, 0.85
    if shape in ("GroundArea", "Whirl", "Shelter", "Shield") and row["Count"] <= 1 and (flies and not (shape in ("Whirl", "Shelter") and inner["Shape"] == "Beam")):
        scale = 0.68
        s, g = get_shot_use(inner)
        times = scale * max(1, row["Duration"] / (0.45 if shape == "Whirl" else max(0.5 if shape == "Shelter" else 0.35, inner_interval(inner))))
        return s * times, g * times
    if shape in ("Swing", "Slam", "Leap", "Lunge", "Guard", "Mark") and inner["Shape"] == "Projectile":
        # From so near that the whole fan hits.
        number = int(clamp(inner["Count"], 1, 6))
        s, g = get_use(dict(inner, Count=number, FanDegrees=1.0))
        return 0.0 if shape == "Lunge" else s * 0.9, g * 0.9
    if shape == "Projectile":
        direct = True
        carriers = clamp(row["Count"], 1, 3)
        if row["Path"] == "Furrow":
            # It is over the one who is meant only now and then, but what hunts or leaps finds its way.
            hunts = inner["Path"] == "Homing" or inner["Shape"] not in ("Projectile", "Beam")
            direct, one, many = False, 0.85 * ((2.6 if inner["Shape"] == "Projectile" else 1.95) if hunts else 1.05 if inner["Shape"] == "Beam" else 0.8), 0.85 * (3 if hunts else 2.3)
        elif row["Path"] == "Returning":
            one, many = 0.85 * (2 if inner["Path"] == "Homing" else 1.6), 0.85 * 2
        else:
            one, many = 0.85 * (carriers if row["Path"] == "Homing" else 1 + 0.6 * (carriers - 1)), 0.85 * carriers * (1 + min(0.9, row["Pierces"] * 0.4))
    elif shape == "GroundArea" and row["Count"] > 1:
        many = 0.75 if inner["Shape"] == "GroundArea" else 0.35 * 0.5 * row["Count"] if inner["Shape"] == "Projectile" else 0.55 * row["Count"] * (0.5 if inner["Shape"] == "Chain" else 0.34)
        one = many * (1.5 if inner["Path"] == "Homing" else 1.2 if inner["Shape"] == "Beam" else 0.95)
    elif shape == "GroundArea":
        one = many = 0.75 if inner["Shape"] == "GroundArea" else 0.45 * max(1, row["Duration"] / inner_interval(inner))
    elif shape == "Chain":
        direct, one, many = True, 0.55, 0.55 * min(4, row["Count"] + 1)
    elif shape == "Beam":
        direct = True
        one = many = row["Duration"] if row["Duration"] > 0 else 0.9
        one *= 1.7 if inner["Shape"] == "Beam" else 1
    elif shape == "Blink":
        one, many = (0.7, 1.2) if inner["Shape"] == "Nova" else (1.0, 1.0)
    elif shape == "Mark":
        one = many = 1.0
    elif shape == "Whirl":
        one = many = 1.0
    elif shape == "Shelter" and inner["Shape"] in ("Lunge", "Swing"):
        one = many = 0.55 * max(1, row["Duration"] / 0.9)
    elif shape in ("Shelter", "Shield"):
        one = many = 1.25
    s, g = get_inner_use(inner, direct, shape in ("Swing", "Slam", "Leap", "Mark"))
    return s * one, g * many


TWIST = dict(Echo=(2, 2), Aftershock=(1.6, 1.6), ThermalShock=(1.5, 1.5), Hemorrhage=(1.4, 1.4), ChainReturns=(1.9, 1.15), Momentum=(1.25, 2.0), Executioner=(1.15, 1.25),
             Vengeance=(1.25, 1.25), HomingShards=(1.25, 1.15), Convergence=(1.2, 1.4), Superconduct=(1, 1.25), RefundOnKill=(1, 1.3), Pierce=(1, 2.4))
TRAIT = dict(Splitting=(1, 1.35), KillEcho=(1, 1.2), Overcharge=(1.1, 1.1), Frenzy=(1.4, 1.4), Echoing=(1.2, 1.2), Piercing=(1, 1.3), Double=(1.3, 1.3))
NO_COPY = {"Blink", "Shield", "Beam", "Whirl", "Lunge", "Leap", "Guard", "Shelter", "Mark"}


def suits(trait, row):
    shelters = row["Shape"] in ("Shield", "Shelter")
    if trait == "Splitting":
        return row["Shape"] == "Projectile" and row["Path"] not in ("Furrow", "Returning")
    if trait == "Piercing":
        return row["Shape"] == "Projectile" and row["Path"] in ("Straight", "Homing")
    if trait == "KillEcho":
        return not shelters and row["Shape"] not in ("Blink", "Guard")
    if trait in ("Echoing", "Double"):
        return row["Shape"] not in NO_COPY
    if trait in ("Leech", "Overcharge", "Keen"):
        return not shelters
    return True


def whole_use(row):
    s, g = get_use(row)
    for inner in row["Payloads"]:
        us, ug = released(row, inner)
        s, g = s + us, g + ug
    wound = 1 + 0.3 * ("Fire" in row["Infusions"]) + 0.45 * ("Nature" in row["Infusions"]) + 0.35 * ("Physical" in row["Infusions"])
    ts, tg = TWIST.get(row["Twist"], (1, 1))
    return s * wound * ts, g * (wound + 0.35 * ("Lightning" in row["Infusions"])) * tg


def critical(row, chance, damage):
    return 1 + clamp(0.05 + 0.1 * ("Arcane" in row["Infusions"]) + chance, 0, 1) * (0.75 + damage)


def get_wait(row, recharge, delay):
    return max(row["Cooldown"] * BELT["SkillRecharge"] * recharge, row["CastTime"] + delay + 0.05)


def crit_of(head, traits):
    stats = ITEM[head].get("Stats", {})
    return stats.get("CritChance", 0) + (RULE["KeenCrit"] if "Keen" in traits else 0), stats.get("CritDamage", 0)


class Weapon:
    """What was decided about a weapon, as in FRPGWandProps."""

    def __init__(self, heads, bond=None, traits=(), graft="ThirdBlow", finish=None):
        self.heads, self.bond, self.traits, self.graft, self.finish = tuple(heads), bond, tuple(traits), graft, finish
        self.base = ITEM[heads[0]]["Wand"]
        self.recharge = self.base.get("Recharge", 1) * (BOND[bond]["Recharge"] if bond else 1)

    def attacks(self):
        return [ITEM[h]["Wand"]["SpellId"] for h in self.heads]

    def plan(self):
        """Its uses: what goes off together with its strength, the seconds until the next, and whether it counts for the press."""
        names, delay = self.attacks(), self.base.get("CastDelay", 0)
        if self.bond == "Fused":
            row = fuse(tuple(sorted(names)))
            return [([(row, 1.0)], get_wait(row, self.recharge, delay))], "turns"
        if self.bond == "Twinned":
            first, second = SPELL[names[0]], SPELL[names[1]]
            slow = dict(first, Cooldown=max(first["Cooldown"], second["Cooldown"]))
            return [([(first, 1.0), (second, BOND["Twinned"]["Second"])], get_wait(slow, self.recharge, delay))], "turns"
        uses = [([(own_row(n), 1.0)], get_wait(own_row(n), self.recharge, delay)) for n in names]
        if self.bond == "Chained":
            return uses, "turns"
        if self.bond == "Grafted":
            rest = max(RULE["GraftRest"], own_row(names[1])["Cooldown"] * BELT["SkillRecharge"])
            return [uses[0], (uses[1][0], rest + (1 if self.graft == "ThirdBlow" else 6))], "beside"
        return uses[:1], "turns"


def harm_of(weapon, use_of):
    """Single, group and press before its Measure. use_of(row) gives the harm of one use against one and against five."""
    plan, how = weapon.plan()
    chance, damage = crit_of(weapon.heads[0], weapon.traits)
    total_s = total_g = seconds = press = single = group = 0.0
    for shots, wait in plan:
        s = g = 0.0
        for row, scale in shots:
            us, ug = use_of(row)
            crit = critical(row, chance, damage)
            for trait in weapon.traits:
                if trait in TRAIT and suits(trait, row):
                    us, ug = us * TRAIT[trait][0], ug * TRAIT[trait][1]
            s, g = s + us * crit * scale, g + ug * crit * scale
        press = max(press, s)
        if how == "turns":
            total_s, total_g, seconds = total_s + s, total_g + g, seconds + wait
        else:
            single, group = single + s / wait, group + g / wait
    return (total_s / seconds, total_g / seconds, press) if how == "turns" else (single, group, press)


@lru_cache(None)
def head_harm(head, way):
    return harm_of(Weapon([head], traits=ITEM[head]["Wand"].get("Traits", [])), WAYS[way])


def measure(weapon):
    """RPGBondPrivate::FitMeasure."""
    best = [max(head_harm(h, "estimate")[i] for h in weapon.heads) for i in range(3)]
    raw = harm_of(weapon, whole_use_cached)
    bond, gain = BOND[weapon.bond], RULE["TraitGain"] * len(weapon.traits)
    skill = 1 + RULE["SkillShare"]
    fused = weapon.bond == "Fused"
    single = RULE["SingleCap"] / skill / (1 + RULE["FusedDoubt" if fused else "Doubt"])
    group = RULE["GroupCap"] / skill / (1 + RULE["FusedDoubt" if fused else "GroupDoubt"])
    m = RULE["MostMeasure"]
    if raw[0] > 0 and best[0] > 0:
        m = min(m, min(bond["Single"] + gain, single) * best[0] / raw[0], RULE["PressCap"] * best[2] / max(0.1, raw[2]))
    if raw[1] > 0 and best[1] > 0:
        m = min(m, min(bond["Group"] + gain, group) * best[1] / raw[1])
    return clamp(m, 0.01, RULE["MostMeasure"]) * (skill if weapon.finish == "Blood" else 1)




USES = {}


def whole_use_cached(row):
    if row["Id"] not in USES:
        USES[row["Id"]] = whole_use(row)
    return USES[row["Id"]]


# --- Played out ---------------------------------------------------------------------------------------------------------

BODY = 40.0
FIELDS = 40


def make_fields():
    dice = random.Random(7)
    fields = []
    for _ in range(FIELDS):
        others = []
        for _ in range(4):
            way, far = dice.uniform(0, 2 * math.pi), dice.uniform(120, 330)
            others.append((math.cos(way) * far, math.sin(way) * far))
        fields.append([(0.0, 0.0)] + others)
    return fields


class Field:
    """One use of an attack against the enemies of one field. Harm is in the units of Spells.json."""

    def __init__(self, enemies, dice, scale_of_hit):
        self.enemies, self.dice, self.harm, self.scale = enemies, dice, [0.0] * len(enemies), scale_of_hit

    def hit(self, index, damage):
        self.harm[index] += damage * self.scale

    def near(self, x, y, radius):
        return [i for i, (ex, ey) in enumerate(self.enemies) if math.hypot(ex - x, ey - y) <= radius + BODY]

    def area(self, x, y, radius, damage, first=None):
        found = set(self.near(x, y, radius)) | ({first} if first is not None else set())
        for i in found:
            self.hit(i, damage)
        return found

    def on_ray(self, x, y, way, far, radius, skip=()):
        out = []
        for i, (ex, ey) in enumerate(self.enemies):
            along = (ex - x) * math.cos(way) + (ey - y) * math.sin(way)
            aside = abs((ex - x) * math.sin(way) - (ey - y) * math.cos(way))
            if i not in skip and 0 <= along <= far and aside <= radius + BODY:
                out.append((along, i))
        return [i for _, i in sorted(out)]

    def nearest(self, x, y, reach, skip=()):
        known = [(math.hypot(ex - x, ey - y), i) for i, (ex, ey) in enumerate(self.enemies) if i not in skip]
        known = [k for k in known if k[0] <= reach + BODY]
        return min(known)[1] if known else None

    def fly(self, row, x, y, way, damage, skip=(), on_hit=None, pierces=0):
        """A projectile that goes straight or hunts."""
        skip, left = set(skip), pierces
        while True:
            i = self.nearest(x, y, row["Range"], skip) if row["Path"] == "Homing" else next(iter(self.on_ray(x, y, way, row["Range"], SHOT["EnemyRadius"], skip)), None)
            if i is None:
                return
            ex, ey = self.enemies[i]
            # It bursts on the near side of the body.
            d = max(1.0, math.hypot(ex - x, ey - y))
            px, py = ex - (ex - x) / d * BODY, ey - (ey - y) / d * BODY
            skip |= self.area(px, py, row["Radius"], damage, i)
            if on_hit:
                on_hit(px, py, i)
            if left <= 0:
                return
            left -= 1

    def furrow(self, row, x, y, way, damage, on_step=None):
        for i in self.on_ray(x, y, way, row["Range"], row["Radius"]):
            self.hit(i, damage)
        if on_step:
            for part in (1 / 6, 1 / 2, 5 / 6):
                on_step(x + math.cos(way) * row["Range"] * part, y + math.sin(way) * row["Range"] * part, None)

    def chain(self, row, first, damage, on_jump=None):
        seen, at, scale = set(), first, 1.0
        returns = row["Twist"] == "ChainReturns"
        fall = HIT["SuperconductGrowth"] if row["Twist"] == "Superconduct" else HIT["ReturningFalloff"] if returns else HIT["ChainFalloff"]
        for jump in range(row["Count"] + 1):
            if at is None:
                return
            seen = {at} if returns else seen | {at}
            self.hit(at, damage * scale)
            x, y = self.enemies[at]
            if on_jump and jump < HIT["MaxChainPayloads"]:
                on_jump(x, y, at)
            scale *= fall
            following = self.nearest(x, y, row["Radius"], seen)
            at = at if following is None and returns else following

    def inner(self, row, scale, x, y, ignored=None, shards=6):
        """RPGSpellCombat::CastAt."""
        shape, damage, dice = row["Shape"], row["Damage"] * scale, self.dice
        if shape == "Projectile":
            furrow = row["Path"] == "Furrow"
            each = min(damage, (HIT["FurrowShardDamage"] if furrow else HIT["ShardDamage"]) * scale)
            number = int(clamp(shards // 2, 1, 3) if furrow else clamp(max(shards, row["Count"]), 1, 10))
            small = dict(row, Radius=min(row["Radius"], HIT["MaxFurrowRadius"] if furrow else HIT["MaxShardRadius"]), Range=min(row["Range"], 650))
            turn = dice.uniform(0, 2 * math.pi)
            for n in range(number):
                way = turn + 2 * math.pi * (n + 0.5) / number
                if furrow:
                    self.furrow(small, x, y, way, each)
                else:
                    # Alone it stands for a boss, who is big enough to catch half of them.
                    skip = () if ignored is None or (len(self.enemies) == 1 and n % 2 == 0) else (ignored,)
                    self.fly(small, x, y, way, each, skip)
        elif shape == "Nova":
            self.area(x, y, row["Radius"] * HIT["PayloadNovaScale"], damage)
        elif shape == "Chain":
            first = self.nearest(x, y, row["Radius"], () if ignored is None else (ignored,))
            self.chain(row, ignored if first is None else first, damage)
        elif shape == "Beam":
            damage *= HIT["StreamFlashTicks"] if row["Duration"] > 0 else 1
            turn = dice.uniform(0, math.pi / 2)
            for n in range(4):
                for i in self.on_ray(x, y, turn + n * math.pi / 2, row["Range"] * 0.6, row["Radius"]):
                    self.hit(i, damage)
        elif shape == "GroundArea":
            self.ground(dict(row, Duration=row["Duration"] * 0.75, Count=max(3, round(row["Count"] * 0.6)) if row["Count"] > 1 else 1, Payloads=[]), x, y, damage)
        elif shape == "Swing":
            self.area(x, y, row["Range"] * MELEE["LooseReach"], damage * math.sqrt(max(1, row["Count"])))
        elif shape in ("Slam", "Leap"):
            if shape == "Leap":
                x, y = self.enemies[dice.randrange(len(self.enemies))]
            self.slam(dict(row, Radius=row["Radius"] * MELEE["LooseReach"]), x, y, damage)
        elif shape == "Whirl":
            self.area(x, y, row["Radius"] * MELEE["LooseReach"], damage * 0.6 * max(1, ticks(row)))
        elif shape == "Lunge":
            prey = self.nearest(x, y, row["Range"], () if ignored is None else (ignored,))
            if prey is not None:
                way = math.atan2(self.enemies[prey][1] - y, self.enemies[prey][0] - x)
                for i in self.on_ray(x, y, way, row["Range"] * MELEE["LooseReach"], row["Radius"]):
                    if i != ignored:
                        self.hit(i, damage)
        elif shape == "Shelter":
            self.area(x, y, row["Radius"] * MELEE["LooseReach"], damage * ticks(row) * 0.6)
        elif shape == "Mark":
            i = dice.randrange(len(self.enemies))
            self.area(*self.enemies[i], row["Radius"], damage)

    def onwards(self, row, scale, x, y, way, ignored=None):
        """RPGMeleeCombat::ReleasePayloads: what flies is thrown on as a fan, each as strong as it is."""
        if row["Shape"] != "Projectile":
            self.inner(row, scale, x, y, ignored)
            return
        number = int(clamp(row["Count"], 1, 6))
        for n in range(number):
            turned, damage = way + math.radians((n - (number - 1) / 2) * row.get("FanDegrees", 9)), row["Damage"] * scale
            if row["Path"] == "Furrow":
                self.furrow(row, x, y, turned, damage)
            else:
                self.fly(row, x, y, turned, damage, () if ignored is None else (ignored,), None, row["Pierces"])

    def shoot(self, row, scale, x, y, reach):
        """RPGSpellCombat::ShootPayload."""
        damage = row["Damage"] * scale
        i = self.nearest(x, y, reach)
        if i is None:
            return
        way = math.atan2(self.enemies[i][1] - y, self.enemies[i][0] - x)
        if row["Shape"] == "Beam":
            for k in self.on_ray(x, y, way, row["Range"], row["Radius"]):
                self.hit(k, damage * (HIT["StreamFlashTicks"] if row["Duration"] > 0 else 1))
            return
        number = int(clamp(row["Count"], 1, 3))
        for n in range(number):
            turned = way + math.radians((n - (number - 1) / 2) * row.get("FanDegrees", 9))
            self.furrow(row, x, y, turned, damage) if row["Path"] == "Furrow" else self.fly(row, x, y, turned, damage)

    def slam(self, row, x, y, damage):
        inside = self.area(x, y, row["Radius"], damage)
        if row["Wave"] > 1:
            for i in self.near(x, y, row["Radius"] * row["Wave"]):
                if i not in inside:
                    self.hit(i, damage * MELEE["WaveDamage"])

    def ground(self, row, x, y, damage):
        if row["Count"] <= 1:
            for _ in range(int(ticks(row))):
                self.area(x, y, row["Radius"], damage)
            burst = AREA["FieldBurstDamage"] * (1 + AREA["ConvergencePerEnemy"] * len(self.near(x, y, row["Radius"])) if row["Twist"] == "Convergence" else 1)
            self.area(x, y, row["Radius"], damage * burst)
            for inner in row["Payloads"]:
                if inner["Shape"] == "GroundArea":
                    self.inner(inner, AREA["FieldAreaDamage"], x, y)
                    continue
                at = 0.35
                while at < row["Duration"]:
                    if inner["Shape"] in ("Projectile", "Beam"):
                        self.shoot(inner, AREA["FieldShotDamage"], x, y, row["Radius"] * 2.2)
                    else:
                        self.inner(inner, AREA["FieldPulseDamage"], x, y)
                    at += inner_interval(inner)
            return
        scatter = row["Radius"] * (AREA["ConvergingScatter"] if row["Twist"] == "Convergence" else AREA["Scatter"])
        for n in range(row["Count"]):
            mx, my = x, y
            if n:
                there = self.near(x, y, scatter)
                if self.dice.random() < 0.5 and there:
                    mx, my = self.enemies[self.dice.choice(there)]
                else:
                    way, far = self.dice.uniform(0, 2 * math.pi), scatter * math.sqrt(self.dice.random())
                    mx, my = x + math.cos(way) * far, y + math.sin(way) * far
            self.area(mx, my, row["Radius"], damage)
            if row["Twist"] == "Aftershock":
                self.area(mx, my, row["Radius"] * 0.8, damage * AREA["AftershockDamage"])
            for inner in row["Payloads"]:
                if inner["Shape"] == "GroundArea":
                    if n == 0:
                        self.inner(inner, AREA["FieldAreaDamage"], x, y)
                elif inner["Shape"] == "Projectile":
                    self.inner(inner, AREA["MeteorShardDamage"], mx, my, None, 3)
                elif n % (2 if inner["Shape"] == "Chain" else 3) == 0:
                    self.inner(inner, AREA["MeteorPayloadDamage"], mx, my)

    def use(self, row):
        """The attack as the player does it, from the left of the first enemy."""
        shape, damage = row["Shape"], row["Damage"]

        def release(scale, shards=6):
            def go(x, y, ignored):
                for inner in row["Payloads"]:
                    self.inner(inner, scale, x, y, ignored, shards)
            return go

        def onwards(scale, x, y, ignored=None, way=0.0):
            for inner in row["Payloads"]:
                self.onwards(inner, scale, x, y, way, ignored)
        if shape == "Projectile":
            x, number = -380.0, row["Count"]
            every = math.ceil(number / min(number, 3))
            for n in range(number):
                way = math.radians((n - (number - 1) / 2) * row.get("FanDegrees", 9) + self.dice.uniform(-2, 2))
                carries = release(SHOT["PayloadDamage"]) if row["Payloads"] and abs(n - number // 2) % every == 0 else None
                if row["Path"] == "Furrow":
                    self.furrow(row, x, 0.0, way, damage, carries)
                elif row["Path"] == "Returning":
                    for there in (0, 1):
                        left = [carries] if carries else []
                        for i in self.on_ray(x, 0.0, way, row["Range"], SHOT["EnemyRadius"]):
                            self.area(*self.enemies[i], row["Radius"] if row["Radius"] > 120 else 0, damage, i)
                            if left and not there:
                                left.pop()(*self.enemies[i], i)
                    if carries:
                        carries(x + math.cos(way) * row["Range"], math.sin(way) * row["Range"], None)
                else:
                    self.fly(row, x, 0.0, way, damage, (), carries, 40 if row["Twist"] == "Pierce" else row["Pierces"])
        elif shape == "GroundArea":
            self.ground(row, 0.0, 0.0, damage)
        elif shape == "Chain":
            self.chain(row, 0, damage, release(0.55, 3) if row["Payloads"] else None)
        elif shape == "Beam":
            hits = self.on_ray(-380.0, 0.0, 0.0, max(row["Range"], 400), row["Radius"])
            times = int(ticks(row)) if row["Duration"] > 0 else 1
            for i in hits:
                self.hit(i, damage * times)
            for _ in range(int(row["Duration"] / 0.5) if row["Duration"] > 0 else 1):
                release(0.5 if row["Duration"] > 0 else 0.9, 3 if row["Duration"] > 0 else 6)(*self.enemies[0], 0)
        elif shape == "Swing":
            hits = [i for i in self.near(-130.0, 0.0, row["Range"]) if i == 0 or abs(math.degrees(math.atan2(self.enemies[i][1], self.enemies[i][0] + 130))) <= row["Arc"] / 2 + 8]
            for i in hits:
                self.hit(i, damage * row["Count"])
            onwards(0.85, 0.0, 0.0)
        elif shape in ("Slam", "Leap"):
            self.slam(row, 0.0, 0.0, damage)
            if row["Twist"] == "Aftershock":
                self.area(0.0, 0.0, row["Radius"] * 0.8, damage * MELEE["AftershockDamage"])
            onwards(0.85, 0.0, 0.0)
        elif shape == "Whirl":
            for i in self.near(-90.0, 0.0, row["Radius"]):
                self.hit(i, damage * ticks(row))
            for inner in row["Payloads"]:
                if inner["Shape"] != "Projectile":
                    self.inner(inner, 1.0, -90.0, 0.0)
                    continue
                at = 0.35
                while at < row["Duration"]:
                    self.shoot(inner, 0.6, -90.0, 0.0, 800)
                    at += 0.45
        elif shape == "Lunge":
            way = self.dice.uniform(-0.2, 0.2)
            for i in {0} | set(self.on_ray(-150.0, 0.0, way, max(row["Range"], 200), row["Radius"])):
                self.hit(i, damage)
            onwards(0.85, max(row["Range"] - 150.0, 60.0) * 0.5, 0.0, 0)
        elif shape in ("Nova", "Blink"):
            self.area(-60.0, 0.0, row["Radius"], damage)
            for inner in row["Payloads"]:
                scale = 0.85 if shape == "Nova" or inner["Shape"] not in ("Nova", "GroundArea") else 0.7 if inner["Shape"] == "Nova" else 0.9
                self.inner(inner, scale, -60.0, 0.0, None, 8 if shape == "Blink" else 6)
                if shape == "Blink" and inner["Shape"] == "Nova":
                    self.inner(inner, 0.7, -460.0, 0.0)
        elif shape == "Guard":
            for i in self.near(-130.0, 0.0, row["Range"]):
                self.hit(i, damage if i == 0 or abs(self.enemies[i][1]) < 200 else 0)
            onwards(0.9, 0.0, 0.0)
        elif shape in ("Shelter", "Shield"):
            own = SHELTER if shape == "Shelter" else SHIELD
            if shape == "Shelter":
                self.area(-60.0, 0.0, row["Radius"], damage * ticks(row) * 0.8)
            for inner in row["Payloads"]:
                lash = shape == "Shelter" and inner["Shape"] in ("Lunge", "Swing")
                if not lash and inner["Shape"] not in (("Projectile",) if shape == "Shelter" else ("Projectile", "Beam")):
                    self.inner(inner, own["EndDamage"], -60.0, 0.0)
                    continue
                at = 0.4
                while at < row["Duration"]:
                    self.inner(inner, own["LashDamage"], -60.0, 0.0) if lash else self.shoot(inner, own["ShotDamage"], -60.0, 0.0, 850)
                    at += max(0.5 if shape == "Shelter" else 0.35, inner_interval(inner))
        elif shape == "Mark":
            # It remembers a third of what its victim suffers, which is about once its own harm.
            self.hit(0, damage * 0.35)
            self.area(0.0, 0.0, row["Radius"], damage)
            onwards(0.9, 0.0, 0.0, None, self.dice.uniform(0, 2 * math.pi))
        else:
            self.area(0.0, 0.0, 150.0, damage)


ALL_FIELDS = make_fields()
PLAYED = {}


def played_use(row):
    if row["Id"] in PLAYED:
        return PLAYED[row["Id"]]
    wound = 1 + HIT["BurnDamage"] * ("Fire" in row["Infusions"]) + HIT["PoisonDamage"] * ("Nature" in row["Infusions"]) + HIT["BleedDamage"] * ("Physical" in row["Infusions"])
    chilled = "Frost" in row["Infusions"] or row["Element"] == "Frost"
    wound *= HIT["ThermalShockScale"] * 0.9 if row["Twist"] == "ThermalShock" and chilled else 1
    wound *= 1 + (HIT["HemorrhageScale"] - 1) * 0.8 if row["Twist"] == "Hemorrhage" else 1
    wound *= 1 + (HIT["ExecutionerScale"] - 1) * HIT["ExecutionerLife"] if row["Twist"] == "Executioner" else 1
    opened = lambda r: dict(r, Damage=r["Damage"] * (1 + r["Execute"] * 0.35 + r["BackStab"] * 0.25))
    row = dict(opened(row), Payloads=[opened(p) for p in row["Payloads"]])
    totals = []
    for crowd in (False, True):
        total = 0.0
        for index, enemies in enumerate(ALL_FIELDS):
            field = Field(enemies if crowd else enemies[:1], random.Random(index), wound)
            field.use(row)
            harm = sum(field.harm)
            if "Lightning" in row["Infusions"] and crowd:
                harm *= 1 + HIT["ArcDamage"] * 0.9 / max(1.0, wound)
            total += harm
        totals.append(total / FIELDS)
    if row["Twist"] == "Echo" and row["Payloads"]:
        totals = [t * (1 + 2 * SHOT["EchoDamage"]) for t in totals]
    if row["Twist"] == "Momentum":
        totals = [t / max(0.5, 1 - 0.35 * hits / max(0.5, row["Cooldown"] * BELT["SkillRecharge"])) for t, hits in zip(totals, (1, 3))]
    PLAYED[row["Id"]] = tuple(totals)
    return PLAYED[row["Id"]]


WAYS = dict(estimate=whole_use_cached, played=played_use)


def ratios(weapon, way):
    """Against the best of its heads alone, for one and for five."""
    best = [max(head_harm(h, way)[i] for h in weapon.heads) for i in range(3)]
    raw, m = harm_of(weapon, WAYS[way]), measure(weapon)
    return [raw[i] * m / best[i] if best[i] > 0 else 0.0 for i in range(3)]


# --- Merging ------------------------------------------------------------------------------------------------------------

MOVES = {"Blink", "Lunge", "Leap", "Guard"}
ALONE = {"Beam", "Whirl", "Shield", "Shelter"}


def allowed(heads, bond):
    names = [SPELL[ITEM[h]["Wand"]["SpellId"]] for h in heads]
    if len(heads) > BOND[bond]["Heads"] or len(heads) < 2:
        return False
    if bond != "Fused" and names[0]["Id"] == names[1]["Id"]:
        return False
    return bond != "Twinned" or not (names[1]["Shape"] in MOVES or names[1]["Shape"] in ALONE and names[1]["Shape"] == names[0]["Shape"])


def strain(weapon, catalyst=False):
    total = sum(RULE["Strain" + t] for t in weapon.traits) + (RULE["StrainCatalyst"] if catalyst else 0)
    return total + (BOND[weapon.bond]["Strain"] + max(0, len(weapon.heads) - 2) * RULE["StrainThirdHead"] if weapon.bond else 0)


RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]


class Owned:
    """A weapon in the bag: heads, traits, what it is worth when melted, and what its making melted. After RPGBond::GetMeltWorth."""

    def __init__(self, weapon, rarity, parents=(), melted=0):
        self.weapon, self.rarity, self.fed = weapon, rarity, 0
        self.melted = min(melted, max(0, sum(p.worth for p in parents) - 1))
        self.worth = sum(p.worth for p in parents) - self.melted if parents else RULE["Melt" + RARITY[rarity]]


def find(family, level, dice):
    head = dice.choice(FAMILIES[family])
    rarity = max(RARITY.index(ITEM[head].get("Rarity", "Common")), dice.choices(range(5), (50, 30, 14, 5, 1))[0])
    traits = list(ITEM[head]["Wand"].get("Traits", []))
    row = SPELL[ITEM[head]["Wand"]["SpellId"]]
    for _ in range(max(0, (0, 1, 1, 2, 3)[rarity] - len(traits))):
        free = [t for t in TRAIT_NAMES if t not in traits and suits(t, row)]
        if free:
            traits.append(dice.choice(free))
    while sum(RULE["Strain" + t] for t in traits) > RULE["BearBase"] + RULE["BearPerRank"]:
        traits.pop()
    return Owned(Weapon([head], traits=traits), rarity)


TRAIT_NAMES = ["ThirdFree", "Splitting", "KillEcho", "Blood", "Overcharge", "Leech", "Frenzy", "Echoing", "Piercing", "Keen", "Double"]


def merges_of(first, second, level, dice, catalyst):
    """Every way to put the two together that a greedy player would look at."""
    a, b = first.weapon, second.weapon
    heads = {h for h in itertools.product(a.heads, b.heads)} | {h[::-1] for h in itertools.product(a.heads, b.heads)}
    heads |= {h + (x,) for h in set(heads) for x in a.heads + b.heads if x not in h}
    pool = list(dict.fromkeys(a.traits + b.traits))
    for bond in BOND:
        for head in heads:
            if not allowed(head, bond):
                continue
            names = [SPELL[ITEM[h]["Wand"]["SpellId"]] for h in head]
            fits = [t for t in pool if any(suits(t, n) for n in names)]
            gift = [t for t in catalyst if t not in fits and any(suits(t, n) for n in names)]
            sets = [()] + [c for k in (1, 2, 3) for c in itertools.combinations(fits + gift[:1], k)]
            for traits in sets:
                for graft in ("ThirdBlow", "Kill") if bond == "Grafted" else ("ThirdBlow",):
                    weapon = Weapon(head, bond, traits, graft, "Blood")
                    if strain(weapon, bool(set(traits) & set(gift))) <= RULE["BearBase"] + RULE["BearPerRank"] * level + RULE["MostOver"]:
                        left = len(a.heads) + len(b.heads) - len(head)
                        yield weapon, int(RULE["LeftHead"] * max(0, left) + RULE["LeftTrait"] * len([t for t in pool if t not in traits]))


def climb(family, level, merges, seed):
    """Merges whatever gets stronger into the same weapon, and uses it as a parent again."""
    dice = random.Random(seed)
    best = find(family, level, dice)
    worst = dict(estimate=[0, 0], played=[0, 0], parent=[0, 0], purse=0)
    score = lambda w, way="estimate": sum(x * m for x, m in zip(harm_of(w, WAYS[way])[:2], (measure(w) if w.bond else 1,) * 2))
    for _ in range(merges):
        other = find(family, level, dice)
        catalyst = dice.choice(list(CATALYST.values())) if dice.random() < 0.2 else []
        options = list(merges_of(best, other, level, dice, catalyst))
        if not options:
            continue
        weapon, melted = max(options, key=lambda o: score(o[0]))
        for way in ("estimate", "played"):
            found = ratios(weapon, way)
            worst[way] = [max(worst[way][i], found[i]) for i in range(2)]
        # The same against the parents as they are, for the letter of the rule.
        made = [x * measure(weapon) for x in harm_of(weapon, whole_use_cached)[:2]]
        olds = [[x * (measure(p.weapon) if p.weapon.bond else 1) for x in harm_of(p.weapon, whole_use_cached)[:2]] for p in (best, other)]
        worst["parent"] = [max(worst["parent"][i], made[i] / max(0.01, olds[0][i], olds[1][i], *(head_harm(h, "estimate")[i] for h in weapon.heads))) for i in range(2)]
        child = Owned(weapon, max(best.rarity, other.rarity), (best, other), melted)
        # Merged and then melted leaves no more marrow than the two would have. Taken apart it gives back what melted, so that leaves nothing at all.
        worst["purse"] = max(worst["purse"], child.melted + child.worth - best.worth - other.worth)
        best = child
    return worst


def check_pairs(family):
    """Every pair and triple of heads, with every bond."""
    heads, single, group = FAMILIES[family], RULE["SingleCap"] + 1e-6, RULE["GroupCap"] + 1e-6
    count, tops, over, off = 0, dict(estimate=[0, 0], played=[0, 0]), [], []
    for head in itertools.chain(itertools.product(heads, repeat=2), itertools.combinations(heads, 3)):
        for bond in BOND:
            if not allowed(head, bond):
                continue
            for graft in ("ThirdBlow", "Kill") if bond == "Grafted" else ("ThirdBlow",):
                weapon = Weapon(head, bond, (), graft, "Blood")
                count += 1
                for way in tops:
                    found = ratios(weapon, way)
                    tops[way] = [max(tops[way][i], found[i]) for i in range(2)]
                    if found[0] > single or found[1] > group:
                        (over if way == "estimate" else off).append((max(found[0] / single, found[1] / group), bond, "+".join(weapon.attacks()), found[:2]))
    return count, tops, over, off


def work(job):
    kind, family, level, merges = job
    return check_pairs(family) if kind == "pairs" else climb(family, level, merges, f"{family}{level}")


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--merges", type=int, default=200)
    options.add_argument("--quick", action="store_true", help="leave out every pair and triple")
    options.add_argument("--jobs", type=int, default=4, help="processes at a time")
    options.add_argument("--show", nargs=2, metavar="ATTACK")
    options = options.parse_args()
    if options.show:
        heads = [next(i for i in ITEM if ITEM[i]["Wand"]["SpellId"] == s or i == s) for s in options.show]
        for h in heads:
            print(f"{h:<18} alone     one {head_harm(h, 'estimate')[0]:6.1f} /s  five {head_harm(h, 'estimate')[1]:6.1f} /s    played {head_harm(h, 'played')[0]:6.1f} {head_harm(h, 'played')[1]:6.1f}")
        for bond in BOND:
            if allowed(heads, bond):
                w = Weapon(heads, bond)
                e, p = ratios(w, "estimate"), ratios(w, "played")
                print(f"{bond:<10} x{measure(w):4.2f}   one {e[0]:4.2f}  five {e[1]:4.2f}   played one {p[0]:4.2f}  five {p[1]:4.2f}   press {e[2]:4.2f}   every {w.plan()[0][0][1]:4.1f} s")
        return 0

    bad = 0
    single, group = RULE["SingleCap"] + 1e-6, RULE["GroupCap"] + 1e-6
    steps = [1 + RULE["RankHarm"] * r for r in range(int(RULE["MostRank"]))]
    print(f"Harm by rank: {'  '.join(f'{s:.2f}' for s in steps)}. Nothing else raises it. Caps: one {RULE['SingleCap']}, five {RULE['GroupCap']}\n")
    jobs = [] if options.quick else [("pairs", family, 0, 0) for family in FAMILIES]
    jobs += [("climb", family, level, options.merges) for family in FAMILIES for level in range(1, int(RULE["MostRank"]) + 1)]
    # A few at a time: somebody may be playing on this machine.
    with ProcessPoolExecutor(max_workers=options.jobs) as pool:
        results = dict(zip(jobs, pool.map(work, jobs)))
    if not options.quick:
        print("Every pair and triple of heads, without traits, best finish")
        for family in FAMILIES:
            count, tops, over, off = results["pairs", family, 0, 0]
            bad += len(over) + len(off)
            print(f"  {family:<12} {count:>5} weapons   estimate {tops['estimate'][0]:.2f} / {tops['estimate'][1]:.2f}   played {tops['played'][0]:.2f} / {tops['played'][1]:.2f}   over the caps: {len(over)}, played {len(off)}")
            for _, bond, what, found in sorted(over + off, reverse=True)[:3]:
                print(f"      {bond} {what}: {found[0]:.2f} / {found[1]:.2f}")
        print()
    print(f"{options.merges} greedy merges, each into the result of the one before")
    for family in FAMILIES:
        for level in range(1, int(RULE["MostRank"]) + 1):
            worst = results["climb", family, level, options.merges]
            fails = [way for way in ("estimate", "played", "parent") if worst[way][0] > single or worst[way][1] > group] + (["marrow"] if worst["purse"] > 0 else [])
            bad += len(fails)
            print(f"  {family:<12} rank {level}   estimate {worst['estimate'][0]:.2f} / {worst['estimate'][1]:.2f}   played {worst['played'][0]:.2f} / {worst['played'][1]:.2f}"
                  f"   better parent {worst['parent'][0]:.2f} / {worst['parent'][1]:.2f}   {'FAILS: ' + ', '.join(fails) if fails else 'ok'}")
    print("\n" + (f"{bad} things pass the rules" if bad else "Nothing passes rules 1 and 2"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
