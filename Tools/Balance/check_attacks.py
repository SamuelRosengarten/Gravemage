"""Checks that every attack of the enemies is fair, and prints what it costs the player.

    python Tools/Balance/check_attacks.py            only what is wrong, and a table for each kind
    python Tools/Balance/check_attacks.py --quiet    only what is wrong

Reads Content/Data/EnemyAttacks.json, Enemies.json and World_BloodForest.json, the special moves of the bosses from RPGBossCharacter.cpp and the
numbers of the player from the C++. Ends with an error when an attack
  * warns for less than half a second, follow-ups included,
  * can neither be rolled through nor walked out of,
  * kills from full life. A whole chain counts, and a grab with its bite, against the weakest class at the lowest level,
  * or takes another share of life than its kind of blow should: 16 to 37 % an ordinary one, 30 to 64 % a heavy one, 34 to 68 % a grab. The goal is 25, 45 and
    50, in the middle of the levels at which a kind is met.

Life is the mean of all classes that can be played, with the life and armor of their levels and half of what their tree gives by then.
The seconds that somebody lives are those of a player who strikes as long as the stamina lasts, and lands two blows of three. Nobody is executed.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate import ROOT, boss_profile, constant  # noqa: E402

LEAST_WARNING = 0.5
REACTION = 0.3
FRAME = 1 / 60
PLAYER_RADIUS = 38.0
# A little wider since there are eight classes, and five of them wear cloth
WAYS = {"ordinary": (0.16, 0.37), "heavy": (0.30, 0.64), "grab": (0.34, 0.68)}
LANDS = 0.65
HARMLESS = {"Guard", "Feint", "Step", "Call", "Threat"}
DEFAULTS = dict(Shape="Arc", When="Any", Windup=0.7, Hold=0.0, Lunge=0.0, Reach=180.0, Angle=110.0, Width=45.0, Speed=0.0, Count=1, Spread=0.0, Interval=0.4, Delay=0.9,
                Harm=1.0, Posture=0.0, Recovery=0.6, Near=0.0, Far=160.0, Weight=1.0, Follow=None, Phases=[])
BOSSES = ["HollowGrandfather", "Broodmother", "Gatekeeper", "RedRevenant", "BloodWeaver"]
# Chosen so that one of them is no fight: they come out of eggs, many at a time.
SWARM = {"Broodling"}
LIVES = {"OathVeteran": (11, 19), "OathCaptain": (24, 36)}
USUAL_LIFE = (4, 8)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def rows(path):
    return json.loads(read(path))


class Player:
    def __init__(self):
        stats, mage, levels = read("Source/RPG/Core/RPGStatsComponent.cpp"), read("Source/RPG/Player/RPGMageCharacter.cpp"), read("Source/RPG/Loot/RPGProgressionComponent.cpp")
        base = {name: float(value) for name, value in re.findall(r"BaseStats\.Add\(ERPGStat::(\w+), ([\d.]+)f\)", stats)}
        gains = {name: float(value) for name, value in re.findall(r"ERPGStat::(\w+), ([\d.]+)f \* Gained", levels)}
        first = lambda name: float(re.search(name + r"\[\] = \{ ([\d.]+)f", mage).group(1))
        self.walk, self.immune, self.open = base["MoveSpeed"], first("RollImmune"), first("RollOpen")
        self.stamina = [constant(stats, name, "RPGStatsComponent.cpp") for name in ("MostStamina", "StaminaPerSecond", "StaminaPause")]
        tree = {}
        for node in rows("Content/Data/Upgrades.json"):
            for stat, value in node.get("Stats", {}).items():
                tree.setdefault(node["ClassId"], {}).setdefault(stat, 0.0)
                tree[node["ClassId"]][stat] += value
        self.classes = [row for row in rows("Content/Data/Classes.json") if row.get("bPlayable")]
        self.base, self.gains, self.tree = base, gains, tree
        self.combos = {row["Family"]: row["Blows"] for row in rows("Content/Data/Combos.json")}
        self.items = {row["Id"]: row for row in rows("Content/Data/Items.json")}
        self.spells = {row["Id"]: row for row in rows("Content/Data/Spells.json")}

    def stat(self, hero, name, level):
        # Every point of the tree is there at about level 14.
        grown = min(1.0, (level - 1) / 13)
        return self.base.get(name, 0) + hero["Stats"].get(name, 0) + self.gains.get(name, 0) * (level - 1) + 0.5 * grown * self.tree[hero["Id"]].get(name, 0)

    def life(self, hero, level):
        """What an enemy has to deal to kill, armor included."""
        return self.stat(hero, "MaxHealth", level) * (100 + self.stat(hero, "Armor", level)) / 100

    def lives(self, level):
        return [self.life(hero, level) for hero in self.classes]

    def damage(self, level):
        """Per second of the average class: its chain for as long as the stamina lasts, and the attack of its weapon whenever it is ready. Pieces and better weapons add 5 % a level."""
        total = 0.0
        for hero in self.classes:
            strike, skill = (self.spells[self.items[name]["Wand"]["SpellId"]] for name in hero["StartWeapons"])
            chain = self.combos[hero.get("Family", "Wand")]
            crit = 1 + self.stat(hero, "CritChance", level) * (self.stat(hero, "CritDamage", level) - 1)
            harm = sum(strike["Damage"] * b["Damage"] * b.get("Hits", 1) * (self.base["CritDamage"] if b.get("bCritical") else crit) for b in chain)
            seconds, price = sum(b["Time"] for b in chain), sum(b["Stamina"] for b in chain)
            most, back, pause = self.stamina
            strikes = most / price * seconds
            share = strikes / (strikes + pause + most / back)
            shots = skill["Damage"] * (skill["Count"] if skill["Shape"] == "Projectile" else 1) * (0.5 if skill["Shape"] == "Guard" else 1)
            power = self.stat(hero, "SpellPower", level) * (1 + 0.05 * (level - 1))
            total += (harm / seconds * share + crit * shots / (skill["Cooldown"] + 0.3)) * power
        return LANDS * total / len(self.classes)


def places():
    """Of each kind: the lowest level at which it is met with the numbers of its row, and the middle of the levels of the last place where it stands."""
    found = {}
    def add(enemy, levels):
        low, high = found.get(enemy, (99, 0))
        found[enemy] = (min(low, levels[0]), max(high, (levels[0] + levels[1]) // 2))
    for place in rows("Content/Data/World_BloodForest.json"):
        groups = [group for pack in place.get("Packs", []) for group in pack["Enemies"]]
        for wave in rows(f"Content/Data/{place['Stage']}.json").get("encounter", {}).get("waves", []):
            groups += [group["enemy"] for group in wave["groups"]]
        for enemy in groups:
            add(enemy, place["RowLevels"])
        if place.get("Boss"):
            add(place["Boss"], [place["RowLevels"][1]] * 2)
    return found


class Check:
    def __init__(self):
        self.player = Player()
        self.bad = []
        code = read("Source/RPG/Enemies/RPGEnemyCharacter.cpp")
        where = "RPGEnemyCharacter.cpp"
        self.locks, self.body = constant(code, "GlintBefore", where), constant(code, "BaseRadius", where)
        self.grab_share = constant(code, "GrabShare", where)

    def fail(self, who, name, text):
        self.bad.append(f"{who} {name}: {text}")

    def radius(self, enemy):
        return 150.0 if enemy["Id"] == "Broodmother" else self.body * max(0.3, enemy["Scale"])

    def can_roll(self, act, radius):
        """The blow is over before the protection of a roll is."""
        if act["Shape"] == "Charge":
            return 2 * (radius * 1.1 + PLAYER_RADIUS * 0.7) / max(300, act["Speed"]) + FRAME < self.player.immune
        if act["Shape"] == "Shot":
            return 2 * (act["Width"] + PLAYER_RADIUS) / act["Speed"] + FRAME < self.player.immune
        return True

    def can_walk(self, act, radius):
        """Somebody who sees it late gets out of it on foot, from wherever it is begun."""
        seen = act["Windup"] + act["Hold"] - REACTION
        aside = self.player.walk * min(self.locks, seen)
        for step in range(11):
            gap = act["Near"] + (min(act["Far"], act["Reach"] + act["Lunge"]) - act["Near"]) * step / 10
            edge = PLAYER_RADIUS * 0.35
            if act["Shape"] in ("Arc", "Grab", "Ring", "Lane", "Noose"):
                back = act["Reach"] + act["Lunge"] + PLAYER_RADIUS * 0.5 - gap - PLAYER_RADIUS <= self.player.walk * seen
                out = back or (act["Shape"] in ("Lane", "Noose") and act["Width"] + edge <= aside)
            elif act["Shape"] == "Charge":
                out = radius * 1.1 + PLAYER_RADIUS * 0.7 <= aside + self.player.walk * gap / max(300, act["Speed"])
            elif act["Shape"] == "Shot":
                out = act["Width"] + PLAYER_RADIUS <= aside + self.player.walk * gap / act["Speed"]
            elif act["Shape"] == "Leap":
                out = max(act["Width"], radius) + edge <= aside + self.player.walk * act["Interval"]
            else:
                out = act["Width"] + edge <= self.player.walk * (act["Delay"] - REACTION)
            if not out:
                return False
        return True

    def chains(self, act, acts, before=()):
        """Everything that may follow without a pause, as lists of attacks."""
        so_far = before + (act,)
        following = next((a for a in acts if a["Name"] == act["Follow"]), None) if act["Follow"] else None
        if not following or following["Shape"] in HARMLESS:
            return [so_far]
        if following in so_far:
            self.fail(act["Name"], "", "its chain never ends")
            return [so_far]
        return self.chains(following, acts, so_far)

    def check_kind(self, enemy, acts, levels, quiet):
        who, radius, player = enemy["Id"], self.radius(enemy), self.player
        boss = enemy["Behavior"] == "Boss"
        middle = (levels[0] + levels[1]) // 2
        mean = lambda level: sum(player.lives(level)) / len(player.classes)
        if not quiet:
            seconds = enemy["MaxHealth"] / player.damage(middle)
            print(f"\n{who}, level {levels[0]} to {levels[1]}: {enemy['MaxHealth']:.0f} health, lives {seconds:.1f} s, harm {enemy['Damage']:.0f}")
        if not boss and who not in SWARM and levels[1] < 90:
            low, high = LIVES.get(who, USUAL_LIFE)
            seconds = enemy["MaxHealth"] / player.damage(middle)
            if not low <= seconds <= high:
                self.fail(who, "", f"lives {seconds:.1f} s, and should {low} to {high}")
        names = [a["Name"] for a in acts]
        for name in {n for n in names if names.count(n) > 1}:
            self.fail(who, name, "is there twice")
        for act in acts:
            name = act["Name"]
            if act["Follow"] and act["Follow"] not in names:
                self.fail(who, name, f"is followed by {act['Follow']}, which does not exist")
            if act["Shape"] in HARMLESS:
                continue
            if act["Windup"] < LEAST_WARNING:
                self.fail(who, name, f"warns for only {act['Windup']:.2f} s")
            if act["Near"] >= act["Far"] or (act["Shape"] not in ("Drop", "Shot", "Leap") and act["Far"] > act["Reach"] + act["Lunge"] and act["Weight"] > 0):
                self.fail(who, name, "is chosen where it does not reach")
            roll, walk = self.can_roll(act, radius), self.can_walk(act, radius)
            if not roll and not walk:
                self.fail(who, name, "can neither be rolled through nor walked out of")
            if act["Weight"] == 0 and act["Windup"] + act["Hold"] < player.immune + player.open:
                self.fail(who, name, "follows before a roll is over")
            way = "grab" if act["Shape"] in ("Grab", "Noose") else "heavy" if act["Harm"] >= 1.4 else "ordinary"
            shares = [enemy["Damage"] * act["Harm"] / mean(level) for level in levels]
            low, high = WAYS[way]
            # The blows of a chain are weaker, because there are more of them.
            in_chain = act["Weight"] == 0 or act["Follow"]
            if max(shares) > high or (min(shares) < low * (0.6 if in_chain or who in SWARM else 0.8)):
                self.fail(who, name, f"takes {min(shares):.0%} to {max(shares):.0%} of life, and a blow that is {way} should take {low:.0%} to {high:.0%}")
            for chain in self.chains(act, acts):
                harm = enemy["Damage"] * sum(a["Harm"] for a in chain)
                weakest = min(player.lives(levels[0]))
                if harm >= weakest * 0.97:
                    self.fail(who, " > ".join(a["Name"] for a in chain), f"kills from full life, {harm:.0f} of {weakest:.0f}")
            if not quiet:
                print(f"  {name:14}{act['Shape']:8}{act['When'] if act['When'] != 'Any' else '':10} {act['Windup']:.2f}"
                      f"{' + ' + format(act['Hold'], '.2f') if act['Hold'] else '       '}  {min(shares):4.0%} to {max(shares):4.0%}  {'roll' if roll else '    '} {'walk' if walk else '    '}"
                      f"{'  > ' + act['Follow'] if act['Follow'] else ''}")

    def check_moves(self, enemy, moves, acts, level, quiet):
        """The special moves of a boss. What they leave on the ground warns by itself, for Delay seconds."""
        who, player = enemy["Id"], self.player
        after = {"Hazards", "Eruptions", "RootLines", "Bombs", "Webs", "Gallows", "Needles", "Star", "Puppets", "Flood", "Whirl", "Beds"}
        circles = {"Hazards", "Eruptions", "Bombs", "Webs", "Gallows", "Star"}
        for move in moves:
            kind, size = move["Pattern"], move["Size"]
            if kind in ("Summon", "Eggs", "Thorns"):
                continue
            warning = move["Delay"] if kind in after else move["Windup"]
            if warning < LEAST_WARNING or move["Windup"] < LEAST_WARNING:
                self.fail(who, kind, f"warns for only {min(warning, move['Windup']):.2f} s")
            if kind in ("Sweep", "Cleave", "Leap") and move["Repeat"] > 1 and move["Delay"] < player.immune + player.open:
                self.fail(who, kind, "is repeated before a roll is over")
            if kind == "Charge" and move["Repeat"] > 1 and move["Interval"] < LEAST_WARNING:
                self.fail(who, kind, "is repeated without a warning")
            if kind in circles and size + PLAYER_RADIUS * 0.35 > player.walk * (warning - REACTION) and 2 * size > 400:
                self.fail(who, kind, "can neither be rolled through nor walked out of")
            if kind == "Flood" and move["Delay"] < 1.5:
                self.fail(who, kind, "leaves no time to reach a dry place")
            share = enemy["Damage"] * move["Damage"] / (sum(player.lives(level)) / len(player.classes))
            if share > WAYS["heavy"][1]:
                self.fail(who, kind, f"takes {share:.0%} of life")
            if not quiet:
                print(f"  {kind:14}special {'':10} {move['Windup']:.2f}{' + ' + format(move['Delay'], '.2f') if kind in after else '       '}  {share:4.0%}"
                      f"  phases {' '.join(str(p) for p in move['Phases'])}{', opens ' + format(move.get('Open', 0), '.1f') + ' s' if move.get('Open') else ''}")
        for phase in (1, 2, 3):
            names = {a["Name"] for a in acts if a["Shape"] not in HARMLESS and (not a["Phases"] or phase in a["Phases"])} | {m["Pattern"] for m in moves if phase in m["Phases"]}
            if phase == 3 and not quiet:
                print(f"  {len(names)} different attacks in the last phase")
        ever = {a["Name"] for a in acts if a["Shape"] not in HARMLESS} | {m["Pattern"] for m in moves if m["Pattern"] not in ("Eggs", "Thorns", "Beds", "Summon", "Puppets", "Flood")}
        wants = [
            (7 <= len(ever) <= 11, f"has {len(ever)} attacks"),
            (sum(a["Hold"] > 0.2 for a in acts) >= 2, "has fewer than two delayed attacks"),
            (any(len(chain) >= 3 for a in acts for chain in self.chains(a, acts)), "has no chain of three"),
            (any(a["When"] == "Behind" for a in acts), "does not punish those who stand behind it"),
            (any(a["When"] == "Drinks" for a in acts), "does not punish drinking"),
            (any(a["Recovery"] >= 1.2 for a in acts if a["Harm"] >= 1.4 or a["Hold"] > 0.2), "has no opening after a great attack"),
        ]
        for right, text in wants:
            if not right:
                self.fail(who, "", text)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quiet", action="store_true")
    quiet = parser.parse_args().quiet
    check = Check()
    enemies = {row["Id"]: row for row in rows("Content/Data/Enemies.json")}
    attacks = []
    for row in rows("Content/Data/EnemyAttacks.json"):
        unknown = [key for key in row if key not in DEFAULTS and key not in ("Name", "Enemies", "Clip", "Lean", "Twist", "Push", "Cooldown", "FollowChance")]
        if unknown:
            check.fail(row["Name"], "", f"has the unknown keys {', '.join(unknown)}")
        attacks.append({**DEFAULTS, **row})
    for name in sorted({name for act in attacks for name in act["Enemies"]} - set(enemies)):
        check.fail(name, "", "is no row of Enemies.json")
    levels = places()
    code = read("Source/RPG/Enemies/RPGBossCharacter.cpp")
    for enemy in levels:
        if enemy not in enemies:
            check.fail(enemy, "", "stands in a camp, but is no row of Enemies.json")
            continue
        acts = [act for act in attacks if enemy in act["Enemies"]]
        if not acts:
            check.fail(enemy, "", "has no attacks of its own")
        check.check_kind(enemies[enemy], acts, levels[enemy], quiet)
        if enemy in BOSSES:
            check.check_moves(enemies[enemy], boss_profile(code, enemies[enemy])["moves"], acts, levels[enemy][1], quiet)
    print()
    for line in check.bad:
        print(f"WRONG  {line}")
    print(f"{len(attacks)} attacks of {len({n for a in attacks for n in a['Enemies']})} kinds, {len(check.bad)} wrong")
    sys.exit(1 if check.bad else 0)


if __name__ == "__main__":
    main()
