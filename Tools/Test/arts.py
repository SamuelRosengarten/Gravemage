"""Writes art_<class>.txt: the art of each class with every one of its paths, played by real keys, with the same opening.

    python Tools/Test/arts.py
    Tools/Test/run.ps1 art_mage -Width 3840 -Height 2160

Every line of the log that proves something begins with "Combat: art" or "Art:". rpg.God takes the harm away after every shield was asked, and it
cannot be taken back, so whatever is paid with life comes first.
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
STAND = "30 1300"


class Script:
    def __init__(self, class_id, notes):
        self.time, self.shot, self.class_id = 0.0, 0, class_id
        self.lines = [f"# The art of the {class_id} and its three paths. Written by arts.py. The log must say:"] + [f"#   {n}" for n in notes]
        for wait, command in ((0.5, "fresh"), (3.0, "rpg.Zone Courtyard"), (0.5, f"rpg.Class {class_id}"), (0.1, "rpg.CombatTrace 1"), (0.2, "rpg.XP 3000"),
                              (0.3, "Input.+key Gamepad_RightY 1")):
            self.do(command, wait)

    def do(self, command, wait=0.05):
        self.lines.append(f"{self.time:.2f} {command}")
        self.time += wait

    def note(self, text):
        self.lines.append(f"# {text}")

    def wait(self, seconds):
        self.time += seconds

    def stage(self, enemy, count, distance, wait=0.6):
        self.do("rpg.Kill Enemies", 0.1)
        self.do(f"rpg.Teleport {STAND}", 0.1)
        self.do("rpg.Health 100")
        self.do(f"rpg.Spawn {enemy} {count} {distance}", wait)

    def key(self, name, held=0.06, wait=0.05):
        self.do(f"Input.+key {name} 1", held)
        self.do(f"Input.-key {name}", wait)

    def picture(self, name, wait=0.1):
        self.shot += 1
        self.do(f'shot showui filename="@OUT@/{self.shot:02d}-{name}.png"', wait)

    def path(self, name):
        self.note(name)
        self.do(f"rpg.Art path {name}", 0.2)

    def finish(self):
        self.note("The screen of the paths, and that a path is kept: after the other class the log names it again")
        self.do("rpg.Kill Enemies", 0.3)
        self.do("rpg.ArtPaths", 0.8)
        self.picture("paths", 0.3)
        self.do("rpg.Key Escape", 0.5)
        other = "Warrior" if self.class_id == "Mage" else "Mage"
        self.do(f"rpg.Class {other}", 1.0)
        self.do(f"rpg.Class {self.class_id}", 1.0)
        self.do("rpg.Art show", 0.5)
        self.do("rpg.Class Mage", 1.0)
        self.do("quit")
        name = HERE / f"art_{self.class_id.lower()}.txt"
        name.write_text("\n".join(self.lines) + "\n", encoding="ascii", newline="\n")
        print(name.name, f"{self.time:.0f} s, {self.shot} pictures")


def mage():
    s = Script("Mage", ["Combat: art, Final Word (AAA), 3 sigils        three strikes and the key",
                        "Combat: art, <name of a mixture>, 3 sigils      the candle first, then strikes",
                        "... after MagePlanted the spell goes off later, when somebody steps on it or the key is pressed again",
                        "... after MageWeaver twice within four seconds, after MageInk with 1 sigils and less life"])

    def strikes(seconds):
        s.key("LeftMouseButton", seconds, 0.1)

    def spell(shot, wait=1.5):
        s.picture(f"{shot}-sigils")
        s.key("Q", 0.25, 0.38)
        s.picture(f"{shot}-a", 0.3)
        s.picture(f"{shot}-b", 0.3)
        s.wait(wait)

    s.path("MageInk")
    s.stage("OathVeteran", 1, 560)
    strikes(0.3)
    spell("ink")
    s.path("None")
    s.do("rpg.God")
    s.stage("OathVeteran", 3, 420)
    strikes(1.3)
    spell("three-strikes")
    s.do("rpg.GiveWand WandCandle 1", 0.2)
    s.stage("OathVeteran", 3, 420)
    s.key("RightMouseButton", 0.1, 0.9)
    strikes(0.9)
    spell("mixture")
    s.path("MagePlanted")
    s.stage("OathVeteran", 3, 700)
    strikes(1.3)
    spell("planted", 2.5)
    strikes(1.3)
    spell("planted-again", 0.5)
    s.key("Q", 0.25, 0.2)
    s.picture("set-off", 1.0)
    s.path("MageWeaver")
    s.stage("OathVeteran", 3, 420)
    s.wait(1.5)
    strikes(1.3)
    spell("weaver", 1.0)
    strikes(0.9)
    spell("weaver-again", 1.0)
    s.finish()


def warrior():
    s = Script("Warrior", ["Combat: art, a great blow of stage 1, then 2 and 3", "Combat: art, the rage burns at stage 3        the key is held",
                           "... after WarriorTally a second great blow soon after the first has killed", "... after WarriorPyre it burns at once, and life goes down",
                           "... after WarriorScars some of all life given back"])

    def rage(seconds):
        s.key("LeftMouseButton", seconds, 0.1)

    def blow(shot, wait=1.4):
        s.picture(f"{shot}-rage")
        s.key("Q", 0.25, 0.34)
        s.picture(f"{shot}-raised", 0.3)
        s.picture(f"{shot}-falls", 0.35)
        s.picture(f"{shot}-after")
        s.wait(wait)

    s.do("rpg.Steady 1")
    s.path("WarriorPyre")
    s.stage("OathCaptain", 1, 190)
    s.do("Input.+key LeftMouseButton 1", 4.0)
    s.do("rpg.Health 100")
    s.key("Q", 0.25, 2.5)
    s.picture("pyre", 2.0)
    s.do("Input.-key LeftMouseButton", 0.4)
    blow("pyre-ends")
    s.path("None")
    s.do("rpg.God")
    for name, seconds in (("one", 3.2), ("two", 6.0), ("three", 10.5)):
        s.stage("OathCaptain", 1, 190)
        rage(seconds)
        blow(name)
    s.stage("OathCaptain", 1, 190)
    rage(10.5)
    s.do("Input.+key Q 1", 0.5)
    s.do("Input.-key Q", 0.2)
    s.do("Input.+key LeftMouseButton 1", 1.5)
    s.picture("burns", 7.0)
    s.do("Input.-key LeftMouseButton", 0.3)
    s.picture("burnt-down", 0.5)
    s.path("WarriorTally")
    s.stage("OathCaptain", 1, 190)
    rage(10.5)
    s.stage("TolledDead", 4, 180)
    blow("tally", 0.8)
    blow("tally-again")
    s.path("WarriorScars")
    s.stage("OathCaptain", 1, 190)
    s.do("Input.+key LeftMouseButton 1", 9.0)
    s.do("Input.-key LeftMouseButton", 0.3)
    s.do("rpg.Attack OathCaptain", 0.5)
    blow("scars")
    s.do("rpg.Steady 0")
    s.finish()


def guardian():
    s = Script("Guardian", ["Combat: art, <attack> is caught after 0.NN s, N debts      at least a few times: the key is pressed all the time",
                            "Combat: art, N debts are collected                       after GuardianLedger"])
    s.do("rpg.Upgrade all", 0.3)
    s.do("rpg.God")

    def thrusts(number, shot):
        for index in range(number):
            s.key("Q", 0.25, 0.1)
            if index % 4 == 2:
                s.picture(f"{shot}-{index}", 0.1)
            else:
                s.wait(0.1)
            s.wait(0.72)
            if index % 5 == 4:
                s.do("rpg.Attack All")

    s.stage("Oathbroken", 3, 170)
    s.do("rpg.Attack All")
    thrusts(20, "answer")
    for path in ("GuardianLedger", "GuardianMirror", "GuardianHallow"):
        s.path(path)
        s.stage("Oathbroken", 3, 170)
        s.do("rpg.Attack All")
        thrusts(20, path[8:].lower())
        if path == "GuardianLedger":
            s.do("Input.+key Q 1", 1.15)
            s.picture("collect", 0.1)
            s.picture("collect-after", 0.3)
            s.do("Input.-key Q", 0.5)
    s.finish()


def assassin():
    s = Script("Assassin", ["Combat: art, out of the shadow into the back of ...      after the step behind somebody", "... and OathVeteran is hit again by a finisher stab",
                            "... after AssassinThroat the wounded die of it", "... after AssassinDouble the player is back where it stood, and the other place bursts"])
    s.do("rpg.God")

    def step(shot, strike=True, wait=6.3):
        s.key("Q", 0.25, 0.08)
        s.picture(f"{shot}-step", 0.12)
        if strike:
            s.key("LeftMouseButton", 0.1, 0.1)
            s.picture(f"{shot}-stab", 0.15)
            s.picture(f"{shot}-after", 0.3)
        s.wait(wait)

    s.stage("OathVeteran", 1, 430)
    step("in")
    s.note("Out: walks down the screen, away from them")
    s.stage("OathVeteran", 2, 260)
    s.do("Input.+key S 1", 0.1)
    step("out", False, 0.1)
    s.do("Input.-key S", 6.3)
    s.path("AssassinThroat")
    s.stage("Oathbroken", 4, 400)
    s.do("rpg.Mana 100")
    step("throat", wait=0.6)
    s.do("rpg.Mana 100")
    step("throat-again")
    s.path("AssassinDouble")
    s.stage("OathVeteran", 1, 430)
    step("double", wait=0.2)
    s.key("Q", 0.25, 0.1)
    s.picture("double-back", 6.5)
    s.path("AssassinPlague")
    s.stage("OathVeteran", 2, 430)
    s.key("Q", 0.25, 0.2)
    s.do("Input.+key LeftMouseButton 1", 0.7)
    s.picture("plague", 1.0)
    s.picture("plague-after", 0.3)
    s.do("Input.-key LeftMouseButton", 0.3)
    s.finish()


if __name__ == "__main__":
    mage()
    warrior()
    guardian()
    assassin()
