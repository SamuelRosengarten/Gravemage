"""Plays the Red Courtyard many times on paper and prints how hard every wave and the boss are.

    python Tools/Balance/simulate.py                    the files as they are now
    python Tools/Balance/simulate.py --ref 2a36962      the files of an older commit, for "before" figures
    python Tools/Balance/simulate.py --runs 200 --seed 3
    python Tools/Balance/simulate.py --class Warrior    or Guardian, Assassin: their weapons and their resource. The Mage without it
    python Tools/Balance/simulate.py --area Blackwood   an area with fights along a path, from a new game
    python Tools/Balance/simulate.py --area RedFord     (or GallowsGate) the areas before it are played first, and their levels, wands and potions kept

An area with a path is read from Content/Data/<Id>.json. While that file does not exist, the waves in PLANNED stand in for it.
Whoever dies there starts the whole fight over, but keeps experience and loot.

Read from the project, never copied here:
  Enemies.json, Zones.json and Courtyard.json (waves, gates), Spells.json, Items.json, LootTables.json and WandDrops.json,
  and from the C++ the boss move tables, attack slots, wave pacing, level curve, level stats and dash. A constant that cannot
  be found stops the program, so that it cannot silently go out of date.
  Wands are the version of one attack each. Until that is merged its data is read with git from the branch in --wands.

Mirrored formulas:
  damage dealt     Damage * SpellPower * (1 + power of the wand) * crit * (1 - resistance)
  damage taken     Damage * 100 / (100 + Armor), after the shield
  mana             regeneration per second, price per cast, no cast without it
  fury, resolve    gained by blows, wounds and blocks after RPGResourceTuning in RPGStatsComponent.cpp, fading out of a fight. Without
                   enough the blow is plain: two thirds of the damage and no payloads
  energy           stands still after an attack and then grows fast
  cooldowns        Cooldown * Recharge per wand, plus cast time and cast delay between any two casts
  enemies          approach, distance bands, attack slots, wind-up, recovery, interval, stagger and knockback
  boss             three phases, move choice, wind-up, steps, pauses, summons, what it keeps when the player dies
  rewards          experience, level-ups that heal, potions and wands by their drop rules, slots that open with levels

Assumptions, none of them measured on a person:
  * Players differ in the numbers of PLAYERS: how often a shot hits, how often a telegraphed attack is dodged, how much of the
    time they shoot, how well they keep their distance, when they drink, how much loot they walk over, how long they rest.
  * The court is an empty rectangle: no pillars to hide behind or get stuck on.
  * Shots hit by chance, not by flight. Areas hit whoever stands inside them.
  * Between two waves the average player merges one spare wand from the bag into the plainest one on the toolbar, the strong
    player two, the weak player one in every other pause. Merged attacks follow the rules of RPGSpellFusion and RPGWandCraft for damage, mana,
    cooldown and size. What a carried attack does is simplified: it hits up to three enemies around the impact.
    Special effects of the named fusions, other than their damage and mana, and the traits of wands are left out.
  * The melee classes walk up to their target and stay there. A guard goes up when somebody near winds up, catches four blows in
    five, and comes down after 1.2 seconds. Backstabs, traits and the steps of a lunge are left out.
  * Nobody changes hats, robes or rings, which make every player a little stronger than shown.
  * Attacks that only the boss drops are not used.
"""

import argparse
import json
import math
import multiprocessing
import random
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEP = 0.05
COURT = (-640.0, 640.0, 620.0, 2640.0)
PLAYER_RADIUS = 38.0


def planned(court, gates, *waves):
    return dict(court=court, gates=gates, waves=[dict(atOnce=most, groups=[dict(enemy=e, count=c) for e, c in groups.items()]) for most, groups in waves])


# Stand-ins for areas whose stage has not been built yet, in the shape of the "encounter" of their file.
PLANNED = {
    "Blackwood": dict(
        fights=[
            planned([-450, 850, 850, 2750], [700, 1330, 640, 2120, -330, 2480, -300, 1130, 330, 2560],
                    (3, dict(Slime=5)), (4, dict(Slime=5, ThornWolf=1)), (4, dict(ThornWolf=2, Slime=2))),
            planned([960, 3480, 2140, 5220], [2030, 4195, 1840, 4640, 1080, 4900, 1090, 3850, 1500, 5080],
                    (3, dict(ThornWolf=4)), (4, dict(Slime=4, SporeShroom=2, ThornWolf=1)), (5, dict(ThornWolf=3, SporeShroom=2, Slime=2))),
            planned([2080, 5980, 3400, 7880], [3250, 6560, 3280, 7300, 2210, 7500, 2200, 6500, 2700, 7740, 3000, 6130],
                    (4, dict(SporeShroom=4, Slime=3)), (5, dict(ThornWolf=5, SporeShroom=2)), (5, dict(Straggler=2, SporeShroom=3, ThornWolf=1, Slime=2))),
        ],
        boss=dict(enemy="HollowGrandfather", at=[5560, 9250], court=[4350, 8350, 6000, 10150])),
}

PLAYERS = {
    #          shots   dodges an attack of     time spent  walking   drinks  loot     rest between
    #          hit     knight archer boss      shooting    away      below   taken    waves, s
    "weak":    dict(aim=0.48, melee=0.42, ranged=0.38, boss=0.52, uptime=0.55, kite=0.40, drink=0.35, loot=0.60, rest=25, react=1.8, merges=0.5),
    "average": dict(aim=0.62, melee=0.60, ranged=0.55, boss=0.68, uptime=0.68, kite=0.58, drink=0.45, loot=0.80, rest=25, react=0.9, merges=1),
    "strong":  dict(aim=0.80, melee=0.82, ranged=0.78, boss=0.85, uptime=0.85, kite=0.80, drink=0.50, loot=0.95, rest=12, react=0.3, merges=2),
}


# --- Reading the project ----------------------------------------------------------------------------------------------

def git_show(ref, path):
    result = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True)
    return result.stdout.decode("utf-8-sig") if result.returncode == 0 else None


class Source:
    def __init__(self, ref, wands):
        self.ref, self.wands = ref, wands

    def text(self, path):
        found = git_show(self.ref, path) if self.ref else (ROOT / path).read_text(encoding="utf-8-sig") if (ROOT / path).exists() else None
        if found is None:
            sys.exit(f"{path} not found" + (f" in {self.ref}" if self.ref else ""))
        return found

    def rows(self, path):
        return {row["Id"]: row for row in json.loads(self.text(path))}

    def wand_text(self, path):
        if self.ref and git_show(self.ref, "Content/Data/WandDrops.json"):
            return self.text(path)
        merged = (ROOT / "Content/Data/WandDrops.json").exists()
        found = (ROOT / path).read_text(encoding="utf-8-sig") if merged else git_show(self.wands, path)
        if found is None:
            sys.exit(f"{path} not found in {self.wands}. Name the branch or commit with the wands: --wands <ref>")
        return found

    def wand_rows(self, name):
        return {row["Id"]: row for row in json.loads(self.wand_text(f"Content/Data/{name}"))}


def constant(text, name, where, default=None):
    found = re.search(r"\b" + name + r"\s*=\s*(-?[\d.]+)f?\s*;", text)
    if not found:
        if default is not None:
            return default
        sys.exit(f"{where} no longer has the constant {name}. Update Tools/Balance/simulate.py.")
    return float(found.group(1))


def boss_profile(text, row):
    """The move table a boss uses: its own, or that of the boss whose model it borrows."""
    for wanted in (row["Id"], row.get("VisualId")):
        found = re.search(r"(\w+)\.BossId = TEXT\(\"" + str(wanted) + r"\"\);(.*?)\};\n", text, re.S)
        if found:
            break
    else:
        sys.exit(f"No move table for {row['Id']}")
    body = found.group(2)
    pause = [1.3, 1.0, 0.65]
    for index, value in re.findall(r"Pause\[(\d)\] = ([\d.]+)f", body):
        pause[int(index)] = float(value)
    moves = []
    for line in re.findall(r"\{ (\.Pattern = [^}]*)\}", body):
        move = dict(Phases="P1 | P2 | P3", Windup=0.8, Count=1, Repeat=1, Interval=0.4, Size=100.0, Speed=0.0, Delay=0.8, Damage=1.0, Cooldown=4.0)
        for key, value in re.findall(r"\.(\w+) = ([^,]+?)\s*(?:,|$)", line):
            move[key] = value if key in ("Pattern", "Phases") else float(value.rstrip("f"))
        move["Phases"] = [int(p) for p in re.findall(r"P(\d)", move["Phases"])]
        moves.append(move)
    if not moves:
        sys.exit(f"Could not read the moves of {row['Id']}")
    minion = re.search(r"MinionId = TEXT\(\"(\w+)\"\)", body)
    egg = re.search(r"EggId = TEXT\(\"(\w+)\"\)", body)
    return dict(minion=minion and minion.group(1), egg=egg and egg.group(1), pause=pause, moves=moves)


class Game:
    def __init__(self, ref, wands, area="Courtyard", hero="Mage"):
        source = Source(ref, wands)
        self.hero = source.rows("Content/Data/Classes.json")[hero]
        self.family = self.hero.get("Family", "Wand")
        where = "Source/RPG/Core/RPGStatsComponent.cpp"
        text = source.text(where)
        # Before these rules existed, every class paid with mana.
        self.resource = self.hero.get("Resource", "Mana") if "FuryPerBlow" in text else "Mana"
        self.pool = {name: constant(text, name, where) for name in ("EnergyPause", "EnergyPauseShare", "EnergySeconds", "FuryPerBlow", "ResolvePerBlow", "ResolvePerBlock", "ResolvePerParry",
            "ExtraHitShare", "MaxExtraHits", "BlowInterval", "FuryPerWound", "MinWoundFury", "MaxWoundFury", "FadeAfter", "FadeSeconds")} if self.resource != "Mana" else {}
        self.enemies = source.rows("Content/Data/Enemies.json")
        zones = source.rows("Content/Data/Zones.json")
        if area not in zones:
            sys.exit(f"Zones.json has no area {area}")
        self.boss_id = zones[area]["BossId"]
        path = f"Content/Data/{area}.json"
        self.planned = area in PLANNED and not (git_show(ref, path) if ref else (ROOT / path).exists())
        encounter = PLANNED[area] if self.planned else json.loads(source.text(path))["encounter"]
        pairs = lambda flat: list(zip(flat[::2], flat[1::2]))
        self.path = "fights" in encounter
        if self.path:
            # Name, waves, gates, court, middle of the court and where the player stands after a death.
            place = lambda c: (tuple((c[0], c[2], c[1], c[3])), ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2), ((c[0] + c[2]) / 2, c[1] + 120))
            self.fights = [dict(waves=f["waves"], gates=pairs(f["gates"]), place=place(f["court"])) for f in encounter["fights"]]
            self.boss_id = encounter["boss"].get("enemy") or self.boss_id
            self.boss_at, self.boss_place = tuple(encounter["boss"]["at"]), place(encounter["boss"]["court"])
        else:
            court = (COURT, (0.0, 1650.0), (0.0, 700.0))
            self.fights = [dict(waves=encounter["waves"], gates=pairs(encounter["gates"]), place=court)]
            self.boss_at, self.boss_place = (30, 1900), court
        missing = {g["enemy"] for f in self.fights for w in f["waves"] for g in w["groups"]} | {self.boss_id}
        if missing - set(self.enemies):
            sys.exit(f"Enemies.json has no row for {', '.join(sorted(missing - set(self.enemies)))}")

        self.spells = source.wand_rows("Spells.json")
        self.items = source.wand_rows("Items.json")
        self.loot = source.wand_rows("LootTables.json")
        self.drops = source.wand_rows("WandDrops.json")
        self.fusions = source.wand_rows("Fusions.json")
        where = "Source/RPG/Crafting/RPGSpellFusion.cpp"
        text = source.wand_text(where)
        self.fuse = {name: constant(text, name, where) for name in ("ManaDiscount", "MaxManaCost", "SlowestCooldownShare", "OtherCooldownShare",
            "GiantCooldown", "CarrierDamage", "CarrierDamagePerExtra", "CarrierSize", "PayloadDamage", "MaxCarrierWeight", "MaxPayloadWeight", "MinCastTime")}
        where = "Source/RPG/Crafting/RPGWandCraft.cpp"
        text = source.wand_text(where)
        self.craft = {name: constant(text, name, where) for name in ("StatShare", "MergePower", "WorseShare")}

        where = "Source/RPG/World/RPGEncounterComponent.cpp"
        text = source.text(where)
        self.pause = constant(text, "PauseBetweenWaves", where)
        self.spawn_interval = constant(text, "SpawnInterval", where)
        self.rise = constant(text, "RiseTime", where)
        self.rest_heal = constant(text, "RestHeal", where)

        where = "Source/RPG/Enemies/RPGEnemySpawnSubsystem.cpp"
        self.slots = int(constant(source.text(where), "MaxSimultaneousAttackers", where))

        where = "Source/RPG/Enemies/RPGEnemyCharacter.cpp"
        text = source.text(where)
        # Before this rule existed, every push lifted its victim off the ground.
        self.lift_from = constant(text, "LiftKnockback", where, 0.0)

        self.enemy_recovery = constant(text, "EnemyRecovery", where, 1.0)

        where = "Source/RPG/Enemies/RPGBossCharacter.cpp"
        text = source.text(where)
        self.boss = boss_profile(text, self.enemies[self.boss_id])
        # Before these rules existed, everyone healed completely when the player died.
        self.boss_recovery = constant(text, "BossRecovery", where, 1.0)
        self.max_minions = int(constant(text, "MaxMinions", where))
        self.boss_leaves_charge = constant(text, "ChargeLength", where)
        self.puppet_feeds = constant(text, "PuppetFeeds", where, 0.0)

        where = "Source/RPG/Player/RPGMageCharacter.cpp"
        self.mercy = constant(source.text(where), "HitMercy", where, 0.0)

        where = "Source/RPG/Loot/RPGProgressionComponent.cpp"
        text = source.text(where)
        curve = re.search(r"return (\d+) \+ (\d+) \* Step \+ (\d+) \* Step \* Step;", text)
        if not curve:
            sys.exit(f"{where}: the level curve has another shape. Update Tools/Balance/simulate.py.")
        self.curve = [int(v) for v in curve.groups()]
        self.per_level = {name: float(value) for name, value in re.findall(r"ERPGStat::(\w+), ([\d.]+)f \* Gained", text)}

        where = "Source/RPG/Core/RPGStatsComponent.cpp"
        self.base = {name: float(value) for name, value in re.findall(r"BaseStats\.Add\(ERPGStat::(\w+), ([\d.]+)f\)", source.text(where))}

    def xp_to_next(self, level):
        a, b, c = self.curve
        return a + b * (level - 1) + c * (level - 1) ** 2


# --- One run ----------------------------------------------------------------------------------------------------------

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
RARITY_POWER = [0.0, 0.12, 0.25, 0.4, 0.6]
SLOT_LEVELS = [1, 1, 2, 3, 4, 5]


class Foe:
    def __init__(self, row, at, minion=False):
        self.row, self.x, self.y, self.minion = row, at[0], at[1], minion
        self.health = row["MaxHealth"]
        self.radius = 34 * row["Scale"]
        self.weight = max(0.6, row["Scale"] ** 2)
        self.state, self.until = "chase", 0.0
        self.next_attack = random.uniform(0.2, 0.7)
        self.next_stagger = 0.0
        self.next_vomit = 0.0
        # Of an egg
        self.hatches, self.brood = None, 0
        self.slow_until = 0.0
        self.ailment = (0.0, 0.0)
        self.home = at


class Wand:
    def __init__(self, spell, stats, props, rarity):
        """stats: what the wand adds to power, crit chance and crit damage. props: cast delay, recharge and price of mana."""
        self.spell, self.stats, self.props, self.rarity = spell, stats, props, rarity
        self.power, self.crit, self.crit_damage = 1 + stats[0], stats[1], stats[2]
        self.mana = spell["ManaCost"] * props[2]
        self.cooldown = spell["Cooldown"] * props[1]
        self.delay = props[0] + spell.get("CastTime", 0)
        self.ready = 0.0


# How a second copy makes an attack grow: damage and size. RPGSpellFusion::Grow
GROWTH = {"Projectile": (1.6, 0.45), "Nova": (1.5, 0.35), "GroundArea": (1.3, 0.35), "Chain": (1.2, 0.2), "Beam": (1.4, 0.7), "Blink": (2.0, 0.4), "Shield": (1.2, 0.25),
          "Swing": (1.5, 0.0), "Slam": (1.5, 0.32), "Whirl": (1.2, 0.28), "Lunge": (1.6, 0.35), "Leap": (1.5, 0.32), "Guard": (1.4, 0.0), "Shelter": (1.2, 0.25), "Mark": (1.4, 0.35)}
CARRIERS = ["Blink", "Shield", "Guard", "Leap", "Lunge", "Shelter", "GroundArea", "Mark", "Whirl", "Slam", "Swing", "Projectile", "Beam", "Chain", "Nova"]


def fuse(game, first, second):
    """The attack of two merged wands, after RPGSpellFusion::Build. None when they hold more than three attacks."""
    rule = game.fuse
    names = sorted(first.get("Ingredients", [first["Id"]]) + second.get("Ingredients", [second["Id"]]))
    if len(names) > 3:
        return None
    parts = sorted({n: game.spells[n] for n in names}.values(),
                   key=lambda s: (CARRIERS.index(s["Shape"]), s["Shape"] == "GroundArea" and s["Count"] > 1, s.get("Path") != "Furrow", -s["Damage"], s["Id"]))
    extras = len(names) - 1
    cooldowns = [game.spells[n]["Cooldown"] for n in names]
    slowest = max(cooldowns)
    twist = next((f for f in game.fusions.values() if sorted(f["Ingredients"]) == names), None) \
        or next((f for f in game.fusions.values() if all(names.count(i) >= f["Ingredients"].count(i) for i in f["Ingredients"])), None) or {}

    def grown(spell):
        damage, size = GROWTH[spell["Shape"]]
        more = names.count(spell["Id"]) - 1
        return dict(spell, Damage=spell["Damage"] * (1 + damage * more), Radius=spell["Radius"] * (1 + size * more))

    row = grown(parts[0])
    row["Id"], row["Ingredients"] = "+".join(names), names
    row["Infusions"] = [e for s in parts for e in [s["Element"]] + s.get("Infusions", [])]
    row["ManaCost"] = min(sum(game.spells[n]["ManaCost"] for n in names) * rule["ManaDiscount"] * twist.get("ManaScale", 1), rule["MaxManaCost"])
    stream = row["Shape"] == "Beam" and row["Duration"] > 0
    row["CastTime"] = 0 if stream or row["Shape"] in ("Blink", "Shield", "Guard", "Lunge", "Shelter") else max([rule["MinCastTime"]] + [s.get("CastTime", 0) for s in parts])
    row["Payloads"] = []
    if len(parts) == 1:
        row["Cooldown"] = slowest * (1 + rule["GiantCooldown"] * extras)
        if stream:
            row["Duration"] = row["Cooldown"]
    else:
        row["Cooldown"] = slowest * rule["SlowestCooldownShare"] + (sum(cooldowns) - slowest) / extras * rule["OtherCooldownShare"]
        weigh = lambda old, power, most: min(most, max(1.0, (row["Cooldown"] / max(0.1, old)) ** power))
        weight = weigh(parts[0]["Cooldown"], 0.5, rule["MaxCarrierWeight"])
        row["Damage"] *= (rule["CarrierDamage"] + rule["CarrierDamagePerExtra"] * (extras - 1)) * (1 if stream else weight)
        row["Duration"] *= weight if stream else 1
        row["Radius"] *= rule["CarrierSize"]
        row["Payloads"] = [(grown(s), rule["PayloadDamage"] * weigh(s["Cooldown"], 0.35, rule["MaxPayloadWeight"])) for s in parts[1:]]
    if stream:
        row["Cooldown"] = max(row["Cooldown"], row["Duration"])
    if row["Shape"] != "Shield":
        row["Damage"] *= twist.get("DamageScale", 1)
    return row


def merge(game, a, b):
    spell = fuse(game, a.spell, b.spell)
    if not spell:
        return None
    rule = game.craft
    stats = [max(x, y) + rule["StatShare"] * min(x, y) for x, y in zip(a.stats, b.stats)]
    stats[0] = min(1.5, stats[0] + rule["MergePower"])
    props = [min(x, y) + rule["WorseShare"] * abs(x - y) for x, y in zip(a.props, b.props)]
    return Wand(spell, stats, props, min(4, max(a.rarity, b.rarity) + (a.rarity == b.rarity)))


class Run:
    def __init__(self, game, skill):
        self.g, self.p = game, skill
        self.t = 0.0
        self.level, self.xp = 1, 0
        self.shield, self.shield_until = 0.0, 0.0
        self.potions = {"HealAmount": [], "ManaAmount": []}
        self.potion_ready = 0.0
        self.belt, self.bag = [None] * 6, []
        self.melee = game.family != "Wand"
        self.belt[0], self.belt[1] = [self.make(name) for name in game.hero["StartWeapons"]]
        self.quiet, self.pause, self.last_blow, self.extra, self.casts, self.plains = 99.0, 0.0, -99.0, 0, 0, 0
        self.guard, self.ward, self.ward_until = None, 0.0, 0.0
        self.kills_left, self.seen = {}, set()
        self.next_cast, self.mercy_until, self.blink_until = 0.0, 0.0, 0.0
        self.next_hold, self.held_until, self.webbed_until = 0.0, 0.0, 0.0
        self.enter(game.fights[0]["place"])
        self.x, self.y = (self.x, self.y) if game.path else (0.0, 900.0)
        self.foes, self.areas = [], []
        self.gate = 0
        self.wand_kills = []
        self.kills = 0
        self.refill()
        self.reset_log()

    def travel(self, game):
        """On to the next area with everything that was won. The way there heals."""
        self.g = game
        self.enter(game.fights[0]["place"])
        self.foes, self.areas, self.gate = [], [], 0
        self.refill()
        self.reset_log()

    def enter(self, place):
        self.court, self.middle, self.start = place
        self.x, self.y = self.start

    def refill(self):
        self.hp = self.stat("MaxHealth")
        self.mana = 0.0 if self.g.resource in ("Fury", "Resolve") else self.stat("MaxMana")

    def build(self, amount):
        self.quiet = 0.0
        self.mana = min(self.stat("MaxMana"), self.mana + amount)

    def landed(self, hits, seconds=0.0):
        """Blows that hit, after URPGStatsComponent::Gain. Seconds is how long a whirl goes on."""
        rule = self.g.pool
        if self.g.resource not in ("Fury", "Resolve") or hits <= 0:
            return
        whole = self.stat("ManaRegen") * rule["FuryPerBlow" if self.g.resource == "Fury" else "ResolvePerBlow"]
        for _ in range(max(1, int(seconds / rule["BlowInterval"]))):
            if seconds or self.t - self.last_blow >= rule["BlowInterval"]:
                self.last_blow, self.extra, spare = self.t, rule["MaxExtraHits"], hits - 1
                self.build(whole)
            else:
                spare = hits
            more = min(spare, self.extra)
            self.extra -= more
            self.build(whole * rule["ExtraHitShare"] * more)

    def reset_log(self):
        self.log = dict(taken=0.0, dealt=0.0, healed=0.0, low=1.0, deaths=0, kills=0, potions=0)

    def stat(self, name):
        return self.g.base[name] + self.g.per_level.get(name, 0.0) * (self.level - 1) + self.g.hero.get("Stats", {}).get(name, 0.0)

    def make(self, item_id, rarity=0):
        item = self.g.items[item_id]
        base = RARITY.index(item["Rarity"])
        rarity = max(rarity, base)
        power = RARITY_POWER[rarity] - RARITY_POWER[base] + (random.uniform(0, 0.05) if rarity > base else 0)
        stats, props = item.get("Stats", {}), item["Wand"]
        return Wand(self.g.spells[props["SpellId"]],
                    [stats.get("SpellPower", 0) + power, stats.get("CritChance", 0) + (0.035 if rarity >= 2 else 0), stats.get("CritDamage", 0)],
                    [props.get("CastDelay", 0), props.get("Recharge", 1), props.get("ManaMultiplier", 1)], rarity)

    def craft(self):
        """The rest between two waves: spare wands go into the plainest ones on the toolbar. The bolt stays as it is."""
        for _ in range(int(self.p["merges"] + random.random())):
            spare = max(self.bag, key=lambda w: w.rarity, default=None)
            if not spare or spare.spell["Shape"] in ("Blink", "Shield"):
                return
            hosts = [s for s in range(1, 6) if self.belt[s] and self.belt[s].spell["Shape"] not in ("Blink", "Shield")]
            for slot in sorted(hosts, key=lambda s: (self.belt[s].rarity, len(self.belt[s].spell.get("Ingredients", [])))):
                merged = merge(self.g, self.belt[slot], spare)
                if merged:
                    self.belt[slot] = merged
                    self.bag.remove(spare)
                    break

    # Rewards

    def gain(self, xp):
        self.xp += xp
        while self.xp >= self.g.xp_to_next(self.level):
            self.xp -= self.g.xp_to_next(self.level)
            self.level += 1
            if self.hp > 0:
                self.hp, self.mana = self.stat("MaxHealth"), self.stat("MaxMana")
            for slot, needed in enumerate(SLOT_LEVELS):
                if needed == self.level and not self.belt[slot] and self.bag:
                    best = max(self.bag, key=lambda w: w.rarity)
                    self.bag.remove(best)
                    self.belt[slot] = best

    def reward(self, foe):
        row = foe.row
        self.log["kills"] += 1
        self.kills += 1
        self.gain(row["XP"])
        table = next((t for t in self.g.loot.values() if row["Id"] in t.get("EnemyIds", [])), None) or self.g.loot.get(row["LootTableId"])
        for entry in table["Entries"] if table else []:
            item = self.g.items.get(entry["ItemId"], {})
            if item.get("Type") == "Potion" and random.random() < entry["Chance"] and random.random() < self.p["loot"]:
                for kind in self.potions:
                    if item.get(kind):
                        self.potions[kind] += [item[kind]] * random.randint(entry["MinCount"], entry["MaxCount"])
        drop = next((d for d in self.g.drops.values() if row["Id"] in d.get("EnemyIds", [])), None) \
            or next((d for d in self.g.drops.values() if row["LootTableId"] in d.get("LootTables", [])), None)
        if not drop:
            return
        left = self.kills_left.get(drop["Id"], drop["FirstKills"]) - 1
        if left <= 0:
            left = random.randint(drop["MinKills"], drop["MaxKills"])
            own = lambda d: [w for w in d.get("WandIds", []) if self.g.items[w]["Wand"].get("Family", "Wand") == self.g.family]
            listed = own(drop) + [w for d in self.g.drops.values() if d.get("AddTo") == drop["Id"] for w in own(d)] \
                or [w for d in self.g.drops.values() if d.get("bPool") for w in own(d)]
            allowed = [w for w in listed if self.g.items[w]["Wand"].get("DropLevel", 1) <= self.level]
            fresh = [w for w in allowed if w not in self.seen] or allowed
            if fresh and random.random() < self.p["loot"] + 0.2:
                pick = random.choice(fresh)
                self.seen.add(pick)
                self.wand_kills.append(self.kills)
                wand = self.make(pick, random.choices(range(5), drop["RarityWeights"])[0])
                free = [s for s, needed in enumerate(SLOT_LEVELS) if needed <= self.level and not self.belt[s]]
                if free:
                    self.belt[free[0]] = wand
                else:
                    self.bag.append(wand)
        self.kills_left[drop["Id"]] = left

    # Damage

    def hurt(self, amount):
        """One enemy attack that was not dodged."""
        if self.t < self.mercy_until or self.hp <= 0:
            return
        if self.guard and random.random() < 0.8:
            parry = self.t - self.guard["since"] <= 0.25
            self.guard["stored"] = min(self.guard["stored"] + amount * (2 if parry else 1), self.guard["most"])
            if self.g.resource == "Resolve":
                self.build(self.stat("ManaRegen") * self.g.pool["ResolvePerParry" if parry else "ResolvePerBlock"])
            elif parry:
                self.mana = min(self.stat("MaxMana"), self.mana + 12)
            return
        amount *= 1 - (self.ward if self.t < self.ward_until else 0)
        if amount <= 0:
            return
        applied = amount * 100 / (100 + self.stat("Armor"))
        if self.g.resource == "Fury":
            rule = self.g.pool
            self.build(self.stat("MaxMana") * min(rule["MaxWoundFury"], max(rule["MinWoundFury"], applied / self.stat("MaxHealth") * rule["FuryPerWound"])))
        absorbed = min(self.shield, applied) if self.t < self.shield_until else 0.0
        self.shield -= absorbed
        self.hp -= applied - absorbed
        self.mercy_until = self.t + self.g.mercy
        self.log["taken"] += applied
        self.log["low"] = min(self.log["low"], max(0.0, self.hp / self.stat("MaxHealth")))

    def strike(self, wand, foe, scale=1.0, knockback=None, element=None):
        if foe.health <= 0:
            return
        spell = wand.spell
        crit = random.random() < self.stat("CritChance") + wand.crit
        amount = spell["Damage"] * (self.stat("SpellPower") + wand.power - 1) * scale
        if crit:
            amount *= self.stat("CritDamage") + wand.crit_damage
        applied = amount * (1 - foe.row.get("Resistances", {}).get(element or spell["Element"], 0))
        self.wound(foe, applied)
        self.hp = min(self.stat("MaxHealth"), self.hp + applied * spell.get("LifeSteal", 0))
        for infusion, share in (("Physical", 0.35), ("Nature", 0.45), ("Fire", 0.3)):
            if infusion in spell.get("Infusions", []):
                foe.ailment = (self.t + 3.0, max(amount * share / 3.0, foe.ailment[0] > self.t and foe.ailment[1] or 0.0))
        if spell["Element"] == "Frost" or "Frost" in spell.get("Infusions", []):
            foe.slow_until = self.t + (spell["Duration"] if spell["Shape"] == "Nova" and spell["Duration"] else 1.6)
        if foe.row["Behavior"] == "Boss":
            return
        push = spell["Knockback"] * (1.35 if crit else 1) if knockback is None else knockback
        self.shove(foe, push, crit or applied >= foe.row["MaxHealth"] * 0.2, applied)

    def wound(self, foe, applied):
        foe.health -= applied
        self.log["dealt"] += applied
        if foe.health <= 0:
            self.reward(foe)

    def shove(self, foe, push, heavy, applied):
        if foe.state == "charge" and not heavy:
            return
        if abs(push) > 50:
            speed = min(1800, abs(push) / foe.weight)
            airborne = 2 * 170 / foe.weight / 980 if abs(push) >= self.g.lift_from else 0.0
            distance = speed * airborne + speed * speed / 2 / 3000
            dx, dy, d = self.towards(foe)
            distance = -min(distance, d - 60) if push > 0 else min(distance, max(0, d - 90))
            foe.x, foe.y = self.inside(foe.x + dx * distance, foe.y + dy * distance)
            if airborne and foe.state == "chase":
                foe.until = max(foe.until, self.t + airborne)
        light = self.t >= foe.next_stagger and (abs(push) > 50 or applied >= foe.row["MaxHealth"] * 0.08)
        if self.g.lift_from and not heavy:
            light = light and foe.state != "windup"
            if foe.weight >= 2 and self.t < foe.next_stagger:
                heavy = False
        if heavy or light:
            length = 0.45 if heavy else 0.25
            foe.state, foe.until = "stagger", self.t + length
            foe.next_stagger = self.t + length + 0.8
            foe.next_attack = max(foe.next_attack, self.t + length + 0.2)

    # Geometry

    def towards(self, foe):
        dx, dy = self.x - foe.x, self.y - foe.y
        d = math.hypot(dx, dy) or 1.0
        return dx / d, dy / d, d

    def inside(self, x, y):
        court = self.court
        return min(court[1], max(court[0], x)), min(court[3], max(court[2], y))

    def near(self, x, y, radius):
        return [f for f in self.foes if f.health > 0 and math.hypot(f.x - x, f.y - y) <= radius + f.radius]

    # The player

    def play(self, dt):
        self.grow(dt)
        self.drink()
        if self.guard and self.t >= self.guard["until"]:
            self.answer()
        alive = [f for f in self.foes if f.health > 0]
        if not alive:
            return
        # Away from whoever is close, along the walls when cornered.
        px = py = 0.0
        for foe in alive:
            dx, dy, d = self.towards(foe)
            if d < 620:
                px, py = px + dx * (620 - d), py + dy * (620 - d)
        px += (self.middle[0] - self.x) * 0.25
        py += (self.middle[1] - self.y) * 0.25
        if self.melee:
            # Up to the one they want to hit, and no further.
            prey = self.prey(alive)
            dx, dy, d = self.towards(prey)
            px, py = (prey.x - self.x, prey.y - self.y) if d - prey.radius > 110 else (0.0, 0.0)
            speed = self.stat("MoveSpeed") * 0.85 * dt * (0.5 if self.guard else 0.0 if self.t < self.held_until else 0.42 if self.t < self.webbed_until else 1.0)
            if d > 1 and (px or py):
                self.x, self.y = self.inside(self.x + px / d * min(speed, d), self.y + py / d * min(speed, d))
            px = py = 0.0
        size = math.hypot(px, py)
        if size > 1:
            speed = self.stat("MoveSpeed") * self.p["kite"] * dt * (0.0 if self.t < self.held_until else 0.42 if self.t < self.webbed_until else 1.0)
            self.x, self.y = self.inside(self.x + px / size * speed, self.y + py / size * speed)
        if self.t >= self.next_cast:
            self.cast(alive)

    def grow(self, dt):
        self.quiet += dt
        kind, rule, most = self.g.resource, self.g.pool, self.stat("MaxMana")
        if kind == "Mana":
            self.mana = min(most, self.mana + self.stat("ManaRegen") * dt)
        elif kind == "Energy":
            if self.quiet > self.pause:
                self.mana = min(most, self.mana + (most / rule["EnergySeconds"] + self.stat("ManaRegen")) * dt)
        elif self.quiet > rule["FadeAfter"]:
            self.mana = max(0.0, self.mana - most / rule["FadeSeconds"] * dt)

    def prey(self, alive):
        return min(alive, key=lambda f: self.towards(f)[2] + (-400 if f.hatches else 0 if f.row["Behavior"] == "Ranged" and not self.melee else 150))

    def front(self, target, reach, arc):
        """Enemies in a cut towards the target."""
        facing = math.atan2(target.y - self.y, target.x - self.x)
        turn = lambda f: abs((math.atan2(f.y - self.y, f.x - self.x) - facing + math.pi) % (2 * math.pi) - math.pi)
        return [f for f in self.near(self.x, self.y, reach) if f is target or math.degrees(turn(f)) <= arc / 2]

    def answer(self):
        """The guard comes down and gives back what it took."""
        guard, self.guard = self.guard, None
        wand = guard["wand"]
        alive = [f for f in self.foes if f.health > 0]
        if alive:
            hit = self.front(self.prey(alive), wand.spell["Range"], wand.spell["Arc"])
            base = wand.spell["Damage"] * (self.stat("SpellPower") + wand.power - 1)
            for foe in hit:
                self.strike(wand, foe, guard["scale"] + guard["stored"] * 2.5 / base)
            self.landed(len(hit))
            if guard["scale"] >= 1:
                self.release_payloads(wand, hit[0]) if hit else None

    def swing(self, wand, target, distance, scale):
        """The attacks of the melee classes. Scale is two thirds for a plain blow."""
        spell, shape = wand.spell, wand.spell["Shape"]
        sure = min(0.97, self.p["aim"] + 0.2)
        seconds, hit = 0.0, []
        if shape == "Swing":
            hit = [f for f in self.front(target, spell["Range"], spell["Arc"]) if random.random() < sure]
            for foe in hit:
                for _ in range(int(spell["Count"])):
                    self.strike(wand, foe, scale)
        elif shape == "Whirl":
            seconds = spell["Duration"]
            hit = self.near(self.x, self.y, spell["Radius"])
            for _ in range(int(seconds / spell["TickInterval"])):
                for foe in hit:
                    if random.random() < 0.8:
                        self.strike(wand, foe, scale)
        elif shape in ("Slam", "Leap", "Lunge"):
            if shape != "Slam":
                dx, dy, d = self.towards(target)
                self.x, self.y = self.inside(target.x + dx * 60, target.y + dy * 60)
            if random.random() < sure:
                hit = self.near(target.x, target.y, spell["Radius"])
            for foe in hit:
                self.strike(wand, foe, scale * (1 + spell.get("Execute", 0) * (1 - max(0, foe.health) / foe.row["MaxHealth"])))
            if spell.get("Wave", 0) > 1 and hit:
                for foe in self.near(target.x, target.y, spell["Radius"] * spell["Wave"]):
                    if foe not in hit:
                        self.strike(wand, foe, scale * 0.5)
        elif shape == "Guard":
            base = spell["Damage"] * (self.stat("SpellPower") + wand.power - 1) * scale
            self.guard = dict(wand=wand, since=self.t, until=self.t + 1.2, stored=0.0, most=base * 5, scale=scale)
            self.next_cast = max(self.next_cast, self.t + 1.25)
            return
        elif shape == "Shelter":
            self.ward, self.ward_until = spell.get("Ward", 0), self.t + spell["Duration"]
            self.areas.append(dict(wand=wand, x=self.x, y=self.y, until=self.ward_until, next=self.t, drops=1))
            return
        elif shape == "Mark":
            for foe in self.near(target.x, target.y, spell["Radius"]):
                self.strike(wand, foe, scale)
        self.landed(len(hit), seconds)
        if hit and scale >= 1:
            self.release_payloads(wand, target)

    def drink(self):
        if self.t < self.potion_ready:
            return
        for kind, value, top, below in (("HealAmount", self.hp, self.stat("MaxHealth"), self.p["drink"]), ("ManaAmount", self.mana, self.stat("MaxMana"), 0.15)):
            stock = self.potions[kind]
            if kind == "ManaAmount" and self.g.resource == "Energy":
                continue
            if stock and value < top * below:
                missing = top - value
                enough = [a for a in stock if a >= missing]
                pick = min(enough) if enough else max(stock)
                stock.remove(pick)
                if kind == "HealAmount":
                    self.hp = min(top, self.hp + pick)
                    self.log["healed"] += pick
                else:
                    self.mana = min(top, self.mana + pick)
                self.log["potions"] += 1
                self.potion_ready = self.t + 1.5
                return

    def cast(self, alive):
        """The dearest attack that is ready and worth it, else the bolt."""
        target = self.prey(alive)
        distance = self.towards(target)[2]
        choice = None
        plain = self.g.resource in ("Fury", "Resolve")
        price = lambda w: min(w.mana, self.stat("MaxMana"))
        short = lambda w: self.mana < price(w)
        # What can be paid first, the dearest of it, and only then plain blows.
        for wand in sorted((w for w in self.belt if w), key=lambda w: (short(w), -w.spell["ManaCost"])):
            spell = wand.spell
            lazy = self.p["react"] if spell["Cooldown"] > 0.75 else 0.0
            if self.t < wand.ready + lazy or short(wand) and not plain:
                continue
            reach = spell["Radius"] if spell["Shape"] == "Nova" else spell["Range"]
            if spell["Shape"] == "Shield":
                usable = self.hp < self.stat("MaxHealth") * 0.8 and self.shield <= 0
            elif spell["Shape"] == "Blink":
                usable = distance < 260
            elif spell["Shape"] == "Guard":
                usable = not self.guard and any(f.state == "windup" and self.towards(f)[2] < 420 for f in alive) or target.row["Behavior"] == "Boss" and distance < 500
            elif spell["Shape"] == "Shelter":
                usable = self.hp < self.stat("MaxHealth") * 0.75 and distance < spell["Radius"]
            elif spell["Shape"] == "Whirl":
                usable = len(self.near(self.x, self.y, spell["Radius"])) >= (1 if target.row["Behavior"] == "Boss" else 2)
            elif spell["Shape"] == "Slam":
                usable = distance - target.radius <= spell["Range"] + spell["Radius"] * 0.6
            elif spell["Shape"] == "Swing":
                usable = distance - target.radius <= spell["Range"]
            else:
                usable = distance <= reach
            if spell["Shape"] in ("Nova", "GroundArea") and not target.row["Behavior"] == "Boss":
                usable = usable and len(self.near(*((self.x, self.y) if spell["Shape"] == "Nova" else (target.x, target.y)), spell["Radius"])) >= 2
            if usable:
                choice = wand
                break
        if not choice:
            self.next_cast = self.t + 0.1
            return
        weak = short(choice)
        self.casts, self.plains = self.casts + 1, self.plains + weak
        if not weak and choice.mana > 0:
            self.mana -= price(choice)
            self.quiet = 0.0
            if self.g.resource == "Energy":
                self.pause = self.g.pool["EnergyPause"] * min(1, price(choice) / (self.stat("MaxMana") * self.g.pool["EnergyPauseShare"]))
        choice.ready = self.t + choice.cooldown
        busy = choice.delay + min(choice.cooldown, 0.3)
        self.next_cast = self.t + busy + busy * (1 / self.p["uptime"] - 1)
        if choice.spell["Shape"] in ("Swing", "Slam", "Whirl", "Leap", "Lunge", "Guard", "Shelter", "Mark"):
            self.swing(choice, target, distance, 2 / 3 if weak else 1.0)
        else:
            before = self.log["dealt"]
            self.release(choice, target, distance, weak)
            self.landed(1 if self.log["dealt"] > before else 0)

    def release(self, wand, target, distance, weak=False):
        if weak:
            wand = Wand(dict(wand.spell, Damage=wand.spell["Damage"] * 2 / 3, Payloads=[]), wand.stats, wand.props, wand.rarity)
        spell, shape = wand.spell, wand.spell["Shape"]
        big = target.row["Behavior"] == "Boss"
        aim = min(0.97, self.p["aim"] + (0.2 if big else 0.0))
        hit = random.random() < aim
        if shape == "Projectile":
            path = spell.get("Path", "Straight")
            if spell["Count"] > 1 and path == "Straight":
                width = math.degrees(2 * (target.radius + 26) / max(distance, 60))
                nails = min(spell["Count"], max(1, round(width / spell.get("FanDegrees", 9))))
                for _ in range(nails):
                    if random.random() < aim:
                        self.strike(wand, target)
            elif path == "Homing":
                for _ in range(spell["Count"]):
                    if random.random() < 0.85:
                        self.strike(wand, target)
            elif path == "Returning":
                for foe in [target] + [f for f in self.near(target.x, target.y, 200) if f is not target][:2]:
                    for _ in range(2):
                        if random.random() < aim:
                            self.strike(wand, foe)
            elif hit or spell["Radius"] >= 120:
                # A miss with a fireball still lands beside them.
                x, y = (target.x, target.y) if hit else (target.x + random.choice((-190, 190)), target.y + random.choice((-150, 150)))
                for foe in self.near(x, y, spell["Radius"] * 0.8):
                    self.strike(wand, foe)
        elif shape == "Nova":
            for foe in self.near(self.x, self.y, spell["Radius"]):
                self.strike(wand, foe)
        elif shape == "Chain":
            struck, scale, at = set(), 1.0, target
            for _ in range(int(spell["Count"]) + 1):
                struck.add(id(at))
                self.strike(wand, at, scale)
                scale *= 0.9
                near = [f for f in self.near(at.x, at.y, spell["Radius"]) if id(f) not in struck]
                if not near:
                    break
                at = min(near, key=lambda f: math.hypot(f.x - at.x, f.y - at.y))
        elif shape == "Beam":
            ticks = int(spell["Duration"] / spell["TickInterval"]) if spell["Duration"] > 0 else 1
            for _ in range(ticks):
                if random.random() < aim:
                    self.strike(wand, target)
        elif shape == "GroundArea":
            self.areas.append(dict(wand=wand, x=target.x, y=target.y, until=self.t + spell["Duration"], next=self.t, drops=int(spell["Count"])))
        elif shape == "Shield":
            self.shield = max(self.shield, spell["Damage"] * (self.stat("SpellPower") + wand.power - 1))
            self.shield_until = self.t + spell["Duration"]
        elif shape == "Blink":
            dx, dy, _ = self.towards(target)
            self.x, self.y = self.inside(self.x + dx * 700, self.y + dy * 700)
            for foe in self.near(self.x, self.y, spell["Radius"]):
                self.strike(wand, foe)
        if hit or spell["Radius"] >= 120:
            self.release_payloads(wand, target)

    def release_payloads(self, wand, target):
        for payload, power in wand.spell.get("Payloads", []):
            if payload["Shape"] == "Shield":
                continue
            ticks = payload["Duration"] / payload["TickInterval"] if payload["Shape"] in ("GroundArea", "Beam") and payload["Count"] == 1 and payload["Duration"] else 1
            # Shards and streams reach one enemy with a part of their strength, blasts everyone near.
            scale = 0.85 * power * (min(ticks, 5) if payload["Shape"] == "Beam" else ticks * 0.6)
            most = 1 if payload["Shape"] in ("Projectile", "Beam") and payload["Radius"] < 120 else 3
            inner = Wand(payload, wand.stats, wand.props, wand.rarity)
            reach = max(200, min(400, payload["Radius"] * 0.75))
            around = sorted(self.near(target.x, target.y, reach), key=lambda f: math.hypot(f.x - target.x, f.y - target.y))
            for foe in around[:most]:
                self.strike(inner, foe, scale, 0)

    def burn_areas(self):
        for area in self.areas[:]:
            wand, spell = area["wand"], area["wand"].spell
            if area["drops"] > 1:
                # Rocks: half of them hunt.
                if self.t >= area["next"]:
                    area["next"] += spell["Duration"] / spell["Count"]
                    near = self.near(area["x"], area["y"], spell["Radius"] * 1.9)
                    if near and random.random() < 0.5:
                        foe = random.choice(near)
                        x, y = foe.x, foe.y
                    else:
                        angle, r = random.uniform(0, 2 * math.pi), spell["Radius"] * 1.9 * math.sqrt(random.random())
                        x, y = area["x"] + math.cos(angle) * r, area["y"] + math.sin(angle) * r
                    for foe in self.near(x, y, spell["Radius"]):
                        self.strike(wand, foe)
            else:
                if self.t >= area["next"]:
                    area["next"] += spell["TickInterval"]
                    for foe in self.near(area["x"], area["y"], spell["Radius"]):
                        self.strike(wand, foe, 1.0, 0)
                        foe.x += (area["x"] - foe.x) * 0.12
                        foe.y += (area["y"] - foe.y) * 0.12
                if self.t >= area["until"]:
                    for foe in self.near(area["x"], area["y"], spell["Radius"]):
                        self.strike(wand, foe, 3.0)
            if self.t >= area["until"]:
                self.areas.remove(area)

    # Enemies

    def act(self, foe, dt):
        row = foe.row
        if foe.ailment[0] > self.t:
            self.wound(foe, foe.ailment[1] * dt)
            if foe.health <= 0:
                return
        slow = 1.0
        if foe.slow_until > self.t:
            slow = 0.75 if row["MaxHealth"] >= 400 else 0.45
            dt *= slow
        if foe.hatches and self.t >= foe.hatches:
            foe.health = 0
            self.foes += [Foe(self.g.enemies[self.g.boss["minion"]], (foe.x + 30 * k, foe.y), True) for k in range(foe.brood)]
            for young in self.foes[-foe.brood:]:
                young.next_attack += self.t
            return
        dx, dy, d = self.towards(foe)
        gap = max(0.0, d - foe.radius - PLAYER_RADIUS)
        if foe.state in ("stagger", "recover", "windup", "charge") and self.t < foe.until:
            return
        if foe.state == "windup":
            self.blow(foe, gap)
            return
        foe.state = "chase"
        if self.t < foe.until:
            return
        behavior, reach = row["Behavior"], row["AttackRange"]
        if row["MoveSpeed"] <= 0:
            return
        ready = self.t >= foe.next_attack
        if row["Id"] == "Drowned" and ready and 130 < gap < 360 and self.t >= foe.next_vomit and self.t >= self.held_until:
            foe.next_vomit = self.t + 6.5
            foe.state, foe.until = "recover", self.t + row["AttackWindup"] + 0.7
            foe.next_attack = foe.until + row["AttackInterval"]
            if random.random() >= self.p["ranged"] + 0.1:
                self.hurt(row["Damage"] * 0.85)
            return
        if ready and gap <= reach * (0.75 if behavior == "Melee" else 0.9):
            busy = sum(1 for f in self.foes if f.health > 0 and f.row["Behavior"] != "Boss" and f.state in ("windup", "charge"))
            if busy < self.g.slots and self.t >= self.held_until:
                foe.state, foe.until = "windup", self.t + row["AttackWindup"] / slow
                return
            foe.next_attack = self.t + random.uniform(0.2, 0.5)
        near, far = {"Ranged": (0.45, 0.85), "Charger": (0.0 if ready else 0.35, 0.8)}.get(behavior, (0.0 if ready else 0.4, 0.6 if ready else 1.2))
        speed = row["MoveSpeed"] * dt
        if gap > reach * far:
            foe.x, foe.y = foe.x + dx * speed, foe.y + dy * speed
        elif gap < reach * near:
            foe.x, foe.y = self.inside(foe.x - dx * speed * 0.8, foe.y - dy * speed * 0.8)
        else:
            foe.x, foe.y = foe.x - dy * speed * 0.4, foe.y + dx * speed * 0.4

    def blow(self, foe, gap):
        row, behavior = foe.row, foe.row["Behavior"]
        if behavior == "Melee":
            # The circle lies in front of the body. Whoever has left it is safe.
            hit = gap <= row["AttackRange"] + 40 and random.random() >= self.p["melee"]
            if hit:
                self.hurt(row["Damage"])
            recover = 0.4
            if row["Id"] == "Drowned":
                # Its arms close. Whoever does not dash out of them is bitten as well. The others wait, and take no hold for a while.
                if hit and self.t >= self.next_hold:
                    self.next_hold = self.t + 0.95 + 5.0
                    self.held_until = self.t + 0.95
                    self.mercy_until = self.t
                    if random.random() >= self.p["melee"]:
                        self.hurt(row["Damage"] * 0.6)
                recover = 0.8
        elif behavior == "Charger":
            if gap <= row["AttackRange"] * 1.35 and random.random() >= self.p["melee"]:
                self.hurt(row["Damage"])
            length = row["AttackRange"] * 1.35
            dx, dy, d = self.towards(foe)
            foe.x, foe.y = self.inside(foe.x + dx * length, foe.y + dy * length)
            recover = 0.6 + length / 1400
        else:
            shots = {"Nature": 3, "Lightning": 2}.get(row["Element"], 1)
            chance = (1 - self.p["ranged"]) * (1.25 if shots > 1 else 1.0)
            if row["Id"] == "Hangman":
                # A noose that catches drags its victim in. Whoever does not dash out of it is strangled as well. The others wait.
                caught = gap <= row["AttackRange"] * 1.12 and random.random() >= self.p["ranged"]
                if caught:
                    self.hurt(row["Damage"])
                if caught and self.t >= self.next_hold:
                    haul = min(1.5, max(0.45, gap / 520 + 0.15))
                    self.next_hold, self.held_until = self.t + haul + 5.0, self.t + haul
                    self.mercy_until = self.t
                    if random.random() >= self.p["melee"]:
                        dx, dy, _ = self.towards(foe)
                        self.x, self.y = self.inside(foe.x + dx * 110, foe.y + dy * 110)
                        self.hurt(row["Damage"] * 0.7)
                foe.state, foe.until = "recover", self.t + (1.5 if caught else 0.6)
                foe.next_attack = self.t + row["AttackInterval"] * random.uniform(0.85, 1.2)
                return
            if gap <= row["AttackRange"] * 1.6 and random.random() < chance:
                self.hurt(row["Damage"])
            recover = 0.35
        foe.state, foe.until = "recover", self.t + recover
        foe.next_attack = self.t + row["AttackInterval"] * random.uniform(0.85, 1.2)

    # Phases of the evening

    def die(self, fight):
        self.log["deaths"] += 1
        self.shield = 0.0
        self.areas.clear()
        self.t += 3.0 + 4.0
        self.x, self.y = self.start
        self.refill()
        self.guard, self.ward_until = None, 0.0
        for foe in self.foes:
            foe.state, foe.until, foe.next_attack = "chase", self.t, self.t + random.uniform(0.2, 0.7)
            if foe.health > 0 and foe.row["Behavior"] != "Boss":
                foe.health = min(foe.row["MaxHealth"], foe.health + foe.row["MaxHealth"] * self.g.enemy_recovery)
                foe.x, foe.y = foe.home
        self.mercy_until = self.t
        fight()

    def tick(self):
        self.t += STEP
        self.play(STEP)
        self.burn_areas()
        for foe in list(self.foes):
            if foe.health > 0 and foe.row["Behavior"] != "Boss":
                self.act(foe, STEP)
        self.foes = [f for f in self.foes if f.health > 0]

    def wave(self, wave, gates):
        """Returns whether it was won, or "lost" when the player died in an area where that starts the fight over."""
        queue = [g["enemy"] for g in wave["groups"] for _ in range(g["count"])]
        random.shuffle(queue)
        cap = wave.get("atOnce", 0) or 999
        start, spawn_at = self.t, self.t
        while queue or self.foes:
            if queue and self.t >= spawn_at and len(self.foes) < cap:
                gate = gates[self.gate % len(gates)]
                self.gate += 1
                self.foes.append(Foe(self.g.enemies[queue.pop()], gate))
                self.foes[-1].next_attack += self.t
                spawn_at = self.t + self.g.spawn_interval
            self.tick()
            if self.hp <= 0:
                self.die(lambda: None)
                if self.g.path:
                    self.foes.clear()
                    return "lost"
            if self.t - start > 900:
                return False
        self.hp = min(self.stat("MaxHealth"), self.hp + self.stat("MaxHealth") * self.g.rest_heal)
        self.areas.clear()
        return True

    def boss(self):
        row, profile = self.g.enemies[self.g.boss_id], self.g.boss
        self.enter(self.g.boss_place) if self.g.path else None
        boss = Foe(row, self.g.boss_at)
        self.foes = [boss]
        phase, move, ready_at, last = 1, None, {}, None
        next_move, start = self.t + 1.2, self.t
        self.thorns, bite = None, 0.0
        self.strung, self.flooded_until, flood_bite, fed = False, 0.0, 0.0, self.t
        while boss.health > 0:
            self.tick()
            if self.t - start > 1200:
                return False
            if self.hp <= 0:
                fraction = boss.health / row["MaxHealth"]
                began = 1.0 if fraction > 0.66 or self.g.boss_recovery >= 1 else 0.66 if fraction > 0.33 else 0.33
                boss.health = row["MaxHealth"] * min(began, fraction + self.g.boss_recovery)
                self.foes = [boss]
                self.die(lambda: None)
                phase, move, ready_at, next_move = 1, None, {}, self.t + 1.2
                self.thorns = None
                self.strung, self.flooded_until = False, 0.0
                continue
            if self.thorns and self.t >= bite:
                # Now and then somebody backs into them.
                bite = self.t + 5.0
                if random.random() < (1 - self.p["boss"]) * 0.4:
                    self.hurt(self.thorns)
            if self.strung and self.t >= fed + 1.0:
                # Everybody on a thread feeds her, but never back into a phase that is over.
                fed = self.t
                top = row["MaxHealth"] * (0.33 if phase == 3 else 0.66 if phase == 2 else 1.0)
                hanging = sum(1 for f in self.foes if f.minion and f.health > 0)
                if boss.health < top:
                    boss.health = min(top, boss.health + row["MaxHealth"] * self.g.puppet_feeds * hanging)
            if self.t < self.flooded_until and self.t >= flood_bite:
                # The lanes wander. Whoever does not go with them stands in it for a moment.
                flood_bite = self.t + 2.0
                if random.random() < (1 - self.p["boss"]) * 0.6:
                    self.hurt(self.flood)
            fraction = boss.health / row["MaxHealth"]
            wanted = 3 if fraction <= 0.33 else 2 if fraction <= 0.66 else 1
            if wanted > phase:
                phase, ready_at = wanted, {}
                move = dict(Pattern="Slam", Windup=1.2, Count=1, Repeat=1, Interval=0.4, Size=430.0, Speed=650.0, Delay=0.8, Damage=0.8, Cooldown=0.0, key=None)
                move["at"], move["step"] = self.t + 1.2, 0
            dx, dy, d = self.towards(boss)
            gap = max(0.0, d - boss.radius - PLAYER_RADIUS)
            if move:
                if self.t >= move["at"]:
                    move = self.boss_step(boss, move, gap, phase)
                    if not move:
                        next_move = self.t + profile["pause"][phase - 1]
                continue
            if self.t >= next_move:
                usable = []
                minions = len(self.foes) - 1
                for key, entry in enumerate(profile["moves"]):
                    if phase not in entry["Phases"] or self.t < ready_at.get(key, 0):
                        continue
                    pattern = entry["Pattern"]
                    if pattern == "Slam" and gap >= entry["Size"] or pattern == "Charge" and gap <= 150 or pattern == "Summon" and minions + entry["Count"] > self.g.max_minions \
                            or pattern == "Eggs" and minions > 1 or pattern == "Sweep" and gap >= entry["Size"] * 1.8 or pattern == "Thorns" and self.thorns \
                            or pattern == "Puppets" and self.strung or self.t < self.flooded_until and pattern not in ("Volley", "Eruptions") or pattern == "Cleave" and gap >= 546 or pattern == "Hooks" and not 180 < gap < 920 or pattern == "Whirl" and gap >= 650:
                        continue
                    usable.append(key)
                if len(usable) > 1 and last in usable:
                    usable.remove(last)
                if usable:
                    last = next((k for k in usable if profile["moves"][k]["Pattern"] in ("Thorns", "Puppets", "Flood")), None) or random.choice(usable)
                    move = dict(profile["moves"][last], key=last, step=0)
                    move["at"] = self.t + move["Windup"]
                    ready_at[last] = self.t + move["Windup"] + move["Cooldown"] + 1.0
                    continue
            if gap > row["AttackRange"] * 0.7:
                speed = row["MoveSpeed"] * (1.35 if phase == 3 else 1.15 if phase == 2 else 1.0) * STEP
                boss.x, boss.y = boss.x + dx * speed, boss.y + dy * speed
        self.foes.clear()
        return True

    def boss_step(self, boss, move, gap, phase):
        """Performs one step and returns the move until its last one is done."""
        pattern, step = move["Pattern"], move["step"]
        damage = boss.row["Damage"] * move["Damage"]
        # It is harder to get out of the way with silk around the feet.
        miss = self.p["boss"] - (0.15 if self.t < self.webbed_until else 0.0)
        steps = move["Count"]
        wait = move["Interval"]
        if pattern == "Slam":
            hit = step == 0 and gap <= move["Size"] and random.random() >= miss
            if hit:
                self.hurt(damage)
            elif move["Speed"] > 0 and random.random() >= miss + 0.12:
                self.hurt(damage * 0.6)
        elif pattern == "Radial":
            steps = move["Repeat"]
            if random.random() < (1 - miss) * 0.6:
                self.hurt(damage)
        elif pattern == "Volley":
            steps = move["Repeat"]
            if random.random() < (1 - miss) * 0.8:
                self.hurt(damage)
        elif pattern == "Charge":
            steps = move["Repeat"]
            wait += self.g.boss_leaves_charge / move["Speed"] * 0.7
            if random.random() >= miss:
                self.hurt(damage)
            dx, dy, d = self.towards(boss)
            run = min(self.g.boss_leaves_charge, d + 250)
            boss.x, boss.y = self.inside(boss.x + dx * run, boss.y + dy * run)
        elif pattern == "Hazards":
            # One in three is aimed, the others are in the way now and then.
            if random.random() < (1 - miss) * (0.7 if step % 3 == 0 else 0.2):
                self.hurt(damage)
        elif pattern == "Sweep":
            steps, wait = move["Repeat"], move["Delay"]
            # Out of the crescent or through it. The second one comes sooner.
            if gap <= move["Size"] * 2 and random.random() >= miss:
                self.hurt(damage)
        elif pattern == "Bombs":
            if random.random() < (1 - miss) * (0.7 if step % 2 == 0 else 0.25):
                self.hurt(damage)
        elif pattern == "Webs":
            if random.random() < (1 - miss) * (0.8 if step == 0 else 0.35):
                self.webbed_until = self.t + 2.5
        elif pattern == "Leap":
            # In the air, then the circle, then its ring
            steps, wait = move["Repeat"], move["Interval"] + move["Delay"]
            dx, dy, d = self.towards(boss)
            run = min(1100.0, max(0.0, d - 120))
            boss.x, boss.y = self.inside(boss.x + dx * run, boss.y + dy * run)
            if random.random() >= miss:
                self.hurt(damage)
            elif random.random() >= miss + 0.12:
                self.hurt(damage * 0.45)
        elif pattern == "Eggs":
            steps = 1
            for index in range(int(move["Count"])):
                angle = random.uniform(0, 2 * math.pi)
                egg = Foe(self.g.enemies[self.g.boss["egg"]], self.inside(boss.x + math.cos(angle) * 400, boss.y + math.sin(angle) * 400), True)
                egg.hatches, egg.brood = self.t + move["Delay"] + 1.2 * index, int(move["Repeat"])
                self.foes.append(egg)
        elif pattern == "Scream":
            steps = move["Repeat"]
            if random.random() < (1 - miss) * 0.55:
                self.hurt(damage)
        elif pattern == "Cleave":
            # Out of the lane to the side. Three lanes next to each other are harder to leave than one.
            steps, wait = move["Repeat"], move["Delay"] + move["Interval"]
            if random.random() >= miss - (0.08 if move["Count"] > 1 else 0.0):
                self.hurt(damage)
        elif pattern == "Hooks":
            steps = 1
            if random.random() < (1 - miss) * (1.0 if move["Count"] > 1 else 0.85):
                self.hurt(damage)
                # Dragged under the axe. There is time to get out again, or to dash on the way.
                haul = min(1.5, max(0.3, gap / 605)) + 0.6
                self.held_until = self.t + haul
                self.mercy_until = self.t
                wait = haul + 0.35
                if random.random() >= miss:
                    self.hurt(boss.row["Damage"] * 1.6)
        elif pattern == "Whirl":
            steps, wait = move["Repeat"], move["Interval"] + (move["Delay"] if step == 0 else 0)
            # Near to him and far away is safe, and every other round that changes.
            if random.random() < (1 - miss) * (0.6 if step == 0 else 0.8):
                self.hurt(damage)
        elif pattern == "Gallows":
            # In a row there is always a gap next to the player.
            if random.random() < (1 - miss) * (0.9 if move["Repeat"] > 1 else 0.7 if step % 2 == 0 else 0.45):
                self.hurt(damage)
        elif pattern == "Thorns":
            steps, self.thorns = 1, damage
        elif pattern == "Needles":
            # The first one is aimed. Once all of them stand, the threads between them cut, and a ring around them leaves less room.
            if random.random() < (1 - miss) * (0.8 if step == 0 else 0.2):
                self.hurt(damage * 0.7)
            if step == steps - 1:
                wait += 1.0
                if random.random() < (1 - miss) * (0.9 if move["Repeat"] > 1 else 0.75):
                    self.mercy_until = self.t
                    self.hurt(damage)
        elif pattern == "Star":
            steps = move["Repeat"]
            if random.random() < (1 - miss) * 0.75:
                self.hurt(damage)
        elif pattern == "Puppets":
            self.strung = True
            if random.random() < (1 - miss) * 0.25:
                self.hurt(damage)
            angle = math.radians(45 + 90 * step)
            foe = Foe(self.g.enemies[self.g.boss["minion"]], self.inside(self.middle[0] + math.cos(angle) * 480, self.middle[1] + math.sin(angle) * 480), True)
            foe.next_attack += self.t + move["Delay"]
            self.foes.append(foe)
        elif pattern == "Flood":
            steps, self.flood, self.flooded_until = 1, damage, self.t + move["Delay"] + move["Count"]
            if random.random() < (1 - miss) * 0.6:
                self.hurt(damage)
        elif pattern == "Eruptions":
            if random.random() < (1 - miss) * 0.55:
                self.hurt(damage)
        elif pattern == "RootLines":
            steps = 1
            if random.random() < (1 - miss) * 0.8:
                self.hurt(damage)
        elif pattern == "Summon":
            steps = 1
            row = self.g.enemies[self.g.boss["minion"]]
            for index in range(int(move["Count"])):
                foe = Foe(row, self.inside(boss.x + random.choice((-250, 250)), boss.y + random.choice((-250, 250))), True)
                foe.next_attack += self.t
                self.foes.append(foe)
        else:
            sys.exit(f"simulate.py does not know the boss pattern {pattern}")
        move["step"] = step + 1
        move["at"] = self.t + wait
        return move if move["step"] < steps else None


# --- Report -----------------------------------------------------------------------------------------------------------

def play(game, skill):
    """The area itself, after the ones that come before it. Only the last one is reported."""
    run = None
    for area in [*game.before, game]:
        if run:
            run.travel(area)
        else:
            run = Run(area, skill)
        result = play_area(area, run, skill)
    return result


def play_area(game, run, skill):
    stages, arrived, killed = [], run.t, run.kills

    def record(name, start, level, done):
        entry = dict(run.log, name=name, time=run.t - start, level=level, end_level=run.level, done=done, health=run.stat("MaxHealth"),
                     potions_left=len(run.potions["HealAmount"]))
        stages.append(entry)
        run.reset_log()

    for number, fight in enumerate(game.fights, 1):
        if game.path:
            run.enter(fight["place"])
        index = 0
        begun, level = run.t, run.level
        while index < len(fight["waves"]):
            if not game.path:
                begun, level = run.t, run.level
            done = run.wave(fight["waves"][index], fight["gates"])
            if done == "lost" and run.t - begun < 1800:
                index = 0
                continue
            if not game.path:
                record(f"wave {index + 1}", begun, level, done)
            index += 1
            last = index == len(fight["waves"])
            if last and game.path:
                record(f"fight {number}", begun, level, done is True)
            # The clock stands still while the table or the bag is open, so a rest is as long as the player likes.
            rest = max(game.rise if last and number == len(game.fights) else game.pause, skill["rest"])
            run.t += rest
            run.craft()
            run.grow(rest)
    start, level = run.t, run.level
    record("boss", start, level, run.boss())
    game.plain_share = run.plains / max(1, run.casts)
    return stages, run.t - arrived, [kill - killed for kill in run.wand_kills if kill > killed]


def journey(ref, wands, area, hero="Mage"):
    """An area, and in `before` those that have to be cleared to get there. Areas that nobody has built yet are skipped."""
    zones = Source(ref, wands).rows("Content/Data/Zones.json")
    path, last = [], area
    # The courtyard keeps its figures for a new game until the two areas in front of it exist.
    while area != "Courtyard" and zones[last].get("OpensAfter"):
        last = zones[last]["OpensAfter"][0]
        path.insert(0, last)
    game = Game(ref, wands, area, hero)
    game.before = [Game(ref, wands, name, hero) for name in path if zones[name].get("BossId") in game.enemies]
    return game


def play_all(job):
    ref, wands, name, runs, seed, area, hero = job
    random.seed(seed)
    game = journey(ref, wands, area, hero)
    results = []
    for _ in range(runs):
        results.append((*play(game, PLAYERS[name]), game.plain_share))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", default="", help="commit to read the enemies, waves and code from. Empty for the files as they are.")
    parser.add_argument("--wands", default="feature/wandcrafting", help="where the wand data is until it is merged")
    parser.add_argument("--area", default="Courtyard", help="id of a composed area in Zones.json")
    parser.add_argument("--class", dest="hero", default="Mage", help="id of a playable class in Classes.json")
    parser.add_argument("--runs", type=int, default=60)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    game = Game(args.ref, args.wands, args.area, args.hero)
    waves = [wave for fight in game.fights for wave in fight["waves"]]
    if game.planned:
        print(f"Content/Data/{args.area}.json does not exist yet: planned waves.")
    print(f"{args.hero} ({game.resource}), {args.area}, {args.ref or 'files as they are'}, {args.runs} runs per player. Times in seconds, medians unless noted.")
    health = [sum(game.enemies[g['enemy']]["MaxHealth"] * g["count"] for g in wave["groups"]) for wave in waves]
    count = [sum(g["count"] for g in wave["groups"]) for wave in waves]
    print(f"Enemies per wave {count}, their health {health}, boss {game.enemies[game.boss_id]['MaxHealth']}, "
          f"{game.slots} may attack at once, boss minions {game.boss['minion']}\n")

    jobs = [(args.ref, args.wands, name, args.runs, args.seed, args.area, args.hero) for name in PLAYERS]
    with multiprocessing.Pool(len(jobs)) as pool:
        results = pool.map(play_all, jobs)
    for name, runs in zip(PLAYERS, results):
        print(f"{name.upper()}")
        print("  stage    level   kills  time to kill  damage/s   hurt   healed  potions   lowest health  deaths/run  died in")
        for index in range(len(runs[0][0])):
            stage = [stages[index] for stages, *_ in runs]
            mid = lambda key: statistics.median(s[key] for s in stage)
            time = mid("time")
            deaths = statistics.mean(s["deaths"] for s in stage)
            died = sum(1 for s in stage if s["deaths"]) / len(stage)
            print(f"  {stage[0]['name']:<8} {mid('level'):.0f} > {mid('end_level'):.0f} {mid('kills'):6.0f} {time:12.0f} {statistics.median(s['dealt'] / max(1, s['time']) for s in stage):10.0f}"
                  f" {mid('taken'):7.0f} {mid('healed'):7.0f} {mid('potions'):8.0f} {100 * mid('low'):13.0f}% {deaths:11.2f} {100 * died:7.0f}%"
                  + ("" if all(s["done"] for s in stage) else f"   NOT FINISHED in {sum(not s['done'] for s in stage)} runs"))
        total = [time for _, time, *_ in runs]
        deaths = [sum(s["deaths"] for s in stages) for stages, *_ in runs]
        ordered = sorted(total)
        print(f"  whole run {statistics.median(total) / 60:.1f} min (shortest tenth {ordered[len(ordered) // 10] / 60:.1f}, longest tenth {ordered[-1 - len(ordered) // 10] / 60:.1f}),"
              f" {statistics.mean(deaths):.1f} deaths, {100 * sum(1 for d in deaths if d == 0) / len(deaths):.0f}% without dying")
        first = [kills[0] if kills else 999 for *_, kills, _ in runs]
        print(f"  first wand picked up after {statistics.median(first):.0f} kills (at most {max(first)}), {statistics.median(len(kills) for *_, kills, _ in runs):.0f} wands found"
              + (f", {100 * statistics.mean(share for *_, share in runs):.0f}% of all blows were plain" if game.resource in ("Fury", "Resolve") else "") + "\n")


if __name__ == "__main__":
    main()
