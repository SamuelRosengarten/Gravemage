"""Writes combat_<class>.txt from Content/Data/Combos.json, so that the pictures are taken when the blows land. Run it after changing a chain.

    python Tools/Test/combat.py
    .\\Tools\\Test\\run.ps1 combat_warrior
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMBOS = {row["Family"]: row for row in json.loads((HERE.parents[1] / "Content/Data/Combos.json").read_text(encoding="utf-8"))}
# Class, family, who dies by a finisher, in which round of the chain, and how
CLASSES = [("Warrior", "Greatsword", "TolledDead", 1, "is crushed"), ("Guardian", "SwordShield", "TolledDead", 1, "loses its head"),
           ("Assassin", "Dagger", "Straggler", 2, "loses its head"), ("Mage", "Wand", "TolledDead", 2, "is cut in two"),
           ("Summoner", "Bell", "Straggler", 2, "is crushed"), ("Reaper", "Scythe", "TolledDead", 1, "is cut in two"),
           ("Ranger", "Bow", "Straggler", 2, "loses its head"), ("Alchemist", "Flask", "Straggler", 2, "is crushed")]
SHOOTS = ("Wand", "Bow", "Flask")
# What the art of a class does: what has to stand there, each press of the key with how long it is held, and what the log has to say. The key is
# pressed through rpg.Art, so it works whatever it is mapped to. Times are seconds after the crowd is there.
ARTS = {
    "Summoner": [("Straggler", 3, 165, [(0.5, "rpg.Kill Enemies"), (1.4, 0.05), (2.2, 0.05), (2.8, "rpg.Spawn Oathbroken 3 420"), (3.4, 0.4), (6.5, 0.05)], "is raised, ... serve | servants are sent | a corpse bursts")],
    "Reaper": [("Oathbroken", 5, 190, [(0.6, "strike 2.9"), (3.8, 1.0), (5.2, "strike 1.7"), (7.4, 0.05)], "the reaper pays ... life | the reaper reaps ... marks")],
    "Ranger": [("OathCaptain", 1, 620, [(0.4, 0.05), (1.2, 1.7), (3.8, 1.7)], "a trap is laid | an aimed shot of ... strikes, sometimes into the weak spot")],
    "Alchemist": [("Oathbroken", 5, 420, [(0.5, "strike 0.5"), (1.5, 0.05), (2.9, 0.05), (4.3, 0.05), (5.7, 0.05)], "a puddle of ... | two puddles react: Firedamp")],
}
PLACE = "30 1300"


def script(name, family, victim, rounds, death):
    combo, far = COMBOS[family], family in SHOOTS
    blows, lines, t = combo["Blows"], [], 0.0

    def at(seconds, command):
        lines.append((round(seconds, 2), command))

    def shot(seconds, label):
        at(seconds, f'shot showui filename="@OUT@/{label}.png"')

    def crowd(seconds, who, count, distance):
        at(seconds, "rpg.Kill Enemies")
        at(seconds + 0.05, f"rpg.Teleport {PLACE}")
        at(seconds + 0.15, f"rpg.Spawn {who} {count} {distance}")

    for seconds, command in ((0, "fresh"), (0.5, "rpg.Zone Courtyard"), (3.5, f"rpg.Class {name}"), (4, "rpg.God"), (4.2, "rpg.CombatTrace 1"),
                             (4.8, "Input.+key Gamepad_RightY 1")):
        at(seconds, command)

    # Every blow of the chain: as it begins, as it lands and as its trail tears
    slow = 0.2
    crowd(5.3, "Oathbroken", 5, 320 if far else 200)
    at(6.1, f"rpg.TimeScale {slow}")
    start, begins = 6.3, 0.0
    at(start, "Input.+key LeftMouseButton 1")
    for index, blow in enumerate(blows):
        for frame, offset in enumerate((-0.03, 0.045, 0.12)):
            shot(start + max(0.05, begins + blow["WindUp"] + offset) / slow, f"{index + 1}-{blow['Name']}-{'abc'[frame]}")
        begins += blow["Time"]
    t = start + (begins - 0.1) / slow
    at(t, "Input.-key LeftMouseButton")

    # A finisher that kills
    slow = 0.35
    crowd(t + 0.4, victim, 3, 260 if far else 165)
    at(t + 1.0, f"rpg.TimeScale {slow}")
    start = t + 1.9
    at(start, "Input.+key LeftMouseButton 1")
    lands = sum(b["Time"] for b in blows) * (rounds - 1) + sum(b["Time"] for b in blows[:-1]) + blows[-1]["WindUp"]
    for frame, offset in enumerate((0.16, 0.34, 0.9)):
        shot(start + (lands + offset) / slow, f"4-kill-{'abc'[frame]}")
    t = start + (lands + 0.2) / slow
    at(t, "Input.-key LeftMouseButton")
    t += 0.9 / slow

    # Dash strike
    slow = 0.3
    crowd(t, "Oathbroken", 6, 480)
    at(t + 0.3, "Input.+key W 1")
    at(t + 0.4, "Input.-key W")
    at(t + 0.6, f"rpg.TimeScale {slow}")
    start = t + 1.0
    at(start, "Input.+key SpaceBar 1")
    at(start + 0.1, "Input.-key SpaceBar")
    at(start + 0.25, "Input.+key LeftMouseButton 1")
    at(start + 0.5, "Input.-key LeftMouseButton")
    for frame, offset in enumerate((0.03, 0.1, 0.18)):
        shot(start + (0.11 + combo["DashStrike"]["WindUp"] + offset) / slow, f"5-{combo['DashStrike']['Name']}-{'abc'[frame]}")
    t = start + 2.6

    # A blow that is dodged at the last moment, and the stronger one after it
    at(t, "rpg.TimeScale 1")
    crowd(t + 0.1, "Oathbroken", 1, 420)
    start = t + 1.6
    at(start, "Input.+key SpaceBar 1")
    at(start + 0.07, "rpg.Wound 0.9")
    at(start + 0.1, "Input.-key SpaceBar")
    shot(start + 0.22, "6-perfect-dodge")
    at(start + 0.9, "Input.+key LeftMouseButton 1")
    at(start + 1.0, "Input.-key LeftMouseButton")
    t = start + 2.2

    # What the same chain does to a small and to a big one, and how long the frames take
    for who, label in (("Slime", "7-small"), ("OathCaptain", "8-big")):
        crowd(t, who, 1, 300 if far else 170)
        at(t + 0.9, "Input.+key LeftMouseButton 1")
        shot(t + 0.9 + sum(b["Time"] for b in blows[:-1]) + blows[-1]["WindUp"] + 0.12, label)
        t += 0.9 + sum(b["Time"] for b in blows) + 0.3
        at(t, "Input.-key LeftMouseButton")
        t += 0.4
    crowd(t, "Oathbroken", 4, 300 if far else 190)
    at(t + 0.9, "rpg.Frames 1")
    at(t + 0.9, "Input.+key LeftMouseButton 1")
    # Pressed over and over, which fills the buffer
    at(t + 5.9, "Input.-key LeftMouseButton")
    for press in range(4):
        at(t + 6.0 + 0.2 * press, "Input.+key LeftMouseButton 1")
        at(t + 6.1 + 0.2 * press, "Input.-key LeftMouseButton")
    at(t + 7.2, "rpg.Frames 0")
    t += 7.5
    for who, count, distance, steps, _ in ARTS.get(name, []):
        crowd(t, who, count, distance)
        for index, (when, what) in enumerate(steps):
            start = t + 0.3 + when
            if isinstance(what, str) and what.startswith("strike"):
                at(start, "Input.+key LeftMouseButton 1")
                at(start + float(what.split()[1]), "Input.-key LeftMouseButton")
                continue
            if isinstance(what, str):
                at(start, what)
                continue
            at(start, "rpg.Art press")
            at(start + what, "rpg.Art release")
            shot(start + what + 0.25, f"9-art-{index}")
        t += 0.3 + steps[-1][0] + 2.2
    at(t, "rpg.Kill Enemies")
    at(t + 0.2, "rpg.Class Mage")
    at(t + 0.9, "quit")
    assert t + 1 < (90 if name in ARTS else 75), (name, t)

    bash = ["#   the blow of Oathbroken is broken off   the bash stops somebody in the wind-up"] if name == "Guardian" else []
    slips = ["#   slipped through, now behind ...   the finisher ends at the back"] if name == "Assassin" else []
    head = [f"# The chain of the {name}, blow by blow. Written by combat.py. Each line of the log that proves something begins with \"Combat:\":",
            *(f"#   blow {i + 1} of {len(blows)}: {b['Name']}, {b['Weight']} {b['Kind']}" for i, b in enumerate(blows)),
            f"#   dash strike: {combo['DashStrike']['Name']}", f"#   <enemy> {death}   the finisher kills", *slips, *bash,
            *(f"#   {says}   the art of the class" for *_, says in ARTS.get(name, [])),
            "#   perfect dodge of Console   and after it: the blow after a perfect dodge is 1.5 times as strong",
            "#   a blow is buffered for ...", "#   ... was moved N cm   far for the Slime (65 health), little for the OathCaptain (2700 health)",
            "# and \"Frames:\" gives the frame times of a fight. The class goes back to Mage at the end."]
    body = [f"{seconds:.2f} {command}" for seconds, command in sorted(lines, key=lambda line: line[0])]
    (HERE / f"combat_{name.lower()}.txt").write_text("\n".join(head + body) + "\n", encoding="ascii", newline="\n")
    print(f"combat_{name.lower()}: {t + 1:.0f} s")


def recoil():
    """A small blast pushes its caster back a step, a big one throws them into a roll, and a dash ends that."""
    lines = [(0, "fresh"), (0.5, "rpg.Zone Courtyard"), (3.5, "rpg.Class Mage"), (4, "rpg.God"), (4.2, "rpg.CombatTrace 1"), (4.8, "Input.+key Gamepad_RightY 1")]
    t = 5.5
    for label, wand, dashes in (("1-step", "WandCandle", False), ("2-roll", "StaffTyrantFemur", False), ("3-dash", "StaffTyrantFemur", True)):
        lines += [(t, "rpg.Kill Enemies"), (t + 0.05, f"rpg.Teleport {PLACE}"), (t + 0.1, "rpg.ResetWands"), (t + 0.15, f"rpg.GiveWand {wand} 1"),
                  (t + 0.25, "rpg.Spawn Oathbroken 5 420"), (t + 0.9, "Input.+key RightMouseButton 1"), (t + 1.05, "Input.-key RightMouseButton")]
        if dashes:
            lines += [(t + 1.35, "Input.+key SpaceBar 1"), (t + 1.45, "Input.-key SpaceBar")]
        for frame, offset in enumerate((1.32, 1.5, 1.7, 2.1)):
            lines.append((t + offset, f'shot showui filename="@OUT@/{label}-{"abcd"[frame]}.png"'))
        t += 3.2
    lines += [(t, "rpg.Kill Enemies"), (t + 0.9, "quit")]
    head = ["# The shock of a big attack throws its own caster back. Written by combat.py. The log must say:", "#   Combat: Fireball pushes its caster back, a step of 95 cm",
            "#   Combat: TyrantStride throws its caster back, a roll of 260 cm, ... of them free   twice, and the second time a dash ends it",
            "#   Combat: the world is struck by ...   for each place where an attack lands, which is what OnWorldStruck says"]
    (HERE / "combat_recoil.txt").write_text("\n".join(head + [f"{s:.2f} {c}" for s, c in sorted(lines, key=lambda line: line[0])]) + "\n", encoding="ascii", newline="\n")
    print(f"combat_recoil: {t + 1:.0f} s")


for each in CLASSES:
    script(*each)
recoil()
