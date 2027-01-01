"""The upgrade screen and the class screen without the engine. Run make_tree.py, which calls this.

upgrade() repeats SRPGUpgradeScreen.cpp and classes() repeats SRPGClassScreen.cpp, in units of the panel canvas: keep them alike.
The character in the pictures is made up. Prints every text that is wider than its place.
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

import make_tree
import mockup
import panel_mockup
import pixel as px

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
DATA = REPO / "Content" / "Data"
CREAM, GOLD, GOOD, BAD, DIM, OFF = (255, 241, 208), (255, 205, 92), (138, 220, 108), (255, 112, 92), (166, 160, 164), (104, 100, 112)
STATS = ["MaxHealth", "MaxMana", "ManaRegen", "SpellPower", "CritChance", "CritDamage", "CooldownReduction", "MoveSpeed", "Armor", "Luck",
         "AttackSpeed", "LifeSteal", "AreaSize", "SummonPower", "AfflictionPower", "PotionPower", "HealthRegen"]
NAMES = ["Health", "Mana", "Mana per second", "Damage", "Critical chance", "Critical damage", "Cooldown reduction", "Move speed", "Armor",
         "Luck", "Attack speed", "Life steal", "Size of attacks", "Servant strength", "Bleed, burn, poison", "Potion strength",
         "Health per second"]
PLAIN = {"MaxHealth", "MaxMana", "ManaRegen", "MoveSpeed", "Armor", "HealthRegen"}
BASE = {"MaxHealth": 100, "MaxMana": 100, "ManaRegen": 8, "SpellPower": 1, "CritChance": 0.05, "CritDamage": 1.75, "MoveSpeed": 550}
WEAPONS = {"Wand": "Wands", "Greatsword": "Greatswords", "SwordShield": "Sword and shield", "Dagger": "Daggers", "Bell": "Bells",
           "Scythe": "Scythes", "Bow": "Bows", "Flask": "Flasks"}
KINDS = make_tree.KINDS
OUTWARD = [(0, -1), (1, 0), (0, 1), (-1, 0)]
BRANCHES = ["Life", "Damage", "Class", "Speed"]


def linear(colour):
    """sRGB of 0 to 255 to linear light."""
    c = np.array(colour, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(colour):
    c = np.clip(np.array(colour, float), 0, 1)
    return tuple(int(v) for v in np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5)


def shade(colour, light):
    return srgb(linear(colour) * light)


def number(stat, value, signed=False):
    shown = round(value * (1 if stat in PLAIN else 100), 1)
    text = str(int(round(shown))) if abs(shown - round(shown)) < 0.01 else f"{shown:.1f}"
    return ("+" if signed and shown > 0 else "") + text + ("" if stat in PLAIN else "%")


class Screen:
    """A canvas of the panel art over the game, and the pictures of the tree."""

    def __init__(self, size):
        w, h = size
        painter = max(1, min(max(int(h / 500 + 0.5), 2 if h >= 720 else 1), max(1, w // 640)))
        self.scale = max(1, min(painter, w // 690, h // 445))
        hud = mockup.Hud(mockup.Atlas(), *size)
        hud.scale, hud.w, hud.h = self.scale, w // self.scale, h // self.scale
        hud.c = px.blank(hud.w, hud.h)
        self.w, self.h, self.hud = hud.w, hud.h, hud
        self.s = panel_mockup.Skin(panel_mockup.Atlas(), hud)
        self.atlas = np.asarray(Image.open(REPO / "Content/UI/tree_atlas.png").convert("RGBA"))
        self.emblems = np.asarray(Image.open(REPO / "Content/UI/class_emblems.png").convert("RGBA"))

    def rect(self, x, y, w, h, colour, alpha=1.0):
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, self.w), min(y + h, self.h)
        if x1 > x0 and y1 > y0:
            self.s.rect(x0, y0, x1 - x0, y1 - y0, colour, int(alpha * 255 + 0.5))

    def text(self, text, x, y, style="body", colour=CREAM, align="left", room=None):
        self.s.text(text, x, y, style, tuple(colour), align, room)

    def measure(self, text, style):
        return self.s.measure(text, style)

    def badge(self, x, y, number):
        self.rect(x - 1, y - 1, 11, 13, GOLD)
        self.rect(x, y, 9, 11, (22, 17, 14))
        self.text(str(number), x + 5, y + 2, "small", CREAM, "centre")

    def part(self, column, row, x, y, scale, tint, alpha=1.0, side=make_tree.CELL):
        cell = self.atlas[row * side:(row + 1) * side, column * side:(column + 1) * side]
        picture = px.enlarge(px.tint(cell, tint, alpha), scale)
        px.paste(self.s.low, picture, x - side * scale // 2, y - side * scale // 2)

    def node_part(self, kind, part, x, y, scale, tint=(255, 255, 255), alpha=1.0):
        self.part(KINDS.index(kind), make_tree.ROWS.index(part), x, y, scale, tint, alpha)

    def icon(self, index, x, y, scale, tint):
        self.part(index % make_tree.COLUMNS, make_tree.FIRST_ICON_ROW + index // make_tree.COLUMNS, x, y, scale, tint)

    def emblem(self, index, x, y, tint=(255, 255, 255)):
        cell = self.emblems[:, index * make_tree.EMBLEM:(index + 1) * make_tree.EMBLEM]
        px.paste(self.s.low, px.tint(cell, tint), x - make_tree.EMBLEM // 2, y - make_tree.EMBLEM // 2)

    def save(self, path):
        self.s.raise_()
        for text, width, room in self.s.wide:
            print(f"{path.name}: {width} in {room}: {text}")
        self.hud.c = self.s.done
        self.hud.over(mockup.scene() if self.hud.size == (1920, 1080) else mockup.scene().resize(self.hud.size, Image.NEAREST)).save(
            path, optimize=True)


# --- The upgrade screen ----------------------------------------------------------------------------------------------

class Tree:
    """The rows of one class and a made up character."""

    def __init__(self, class_id, owned, points, level):
        classes = {c["Id"]: c for c in json.loads((DATA / "Classes.json").read_text(encoding="utf-8"))}
        self.cls = classes[class_id]
        self.colour = srgb([self.cls["Color"][k] for k in "RGB"])
        self.rows = [r for r in json.loads((DATA / "Upgrades.json").read_text(encoding="utf-8")) if r["ClassId"] == class_id]
        place = {r["Id"]: i for i, r in enumerate(self.rows)}
        self.links = [[place[x] for x in r["Links"]] for r in self.rows]
        self.places = [(int(r["X"]), int(r["Y"])) for r in self.rows]
        self.extent = max(max(abs(x), abs(y)) for x, y in self.places)
        self.branch = [BRANCHES.index(r["Branch"]) if r["Branch"] else 0 for r in self.rows]
        self.names = [next(r["DisplayName"] for r in self.rows if r["Kind"] == "Small" and r["Branch"] == b) for b in BRANCHES]
        self.points = points
        self.owned = [r["Kind"] == "Start" or r["Id"].split("_", 1)[1] in owned for r in self.rows]
        self.cost = [0 if o else 99 for o in self.owned]
        self.before = [None] * len(self.rows)
        queue = [i for i, o in enumerate(self.owned) if o]
        for here in queue:
            for other in self.links[here]:
                if self.cost[other] == 99:
                    self.cost[other], self.before[other] = self.cost[here] + 1, here
                    queue.append(other)
        self.stats = dict(BASE)
        for stat, value in self.cls["Stats"].items():
            self.stats[stat] = self.stats.get(stat, 0) + value
        for stat, value in (("MaxHealth", 12), ("MaxMana", 6), ("ManaRegen", 0.35), ("SpellPower", 0.06), ("CritChance", 0.003), ("Armor", 1)):
            self.stats[stat] = self.stats.get(stat, 0) + value * (level - 1)
        for row, o in zip(self.rows, self.owned):
            for stat, value in (row["Stats"].items() if o else ()):
                self.stats[stat] = self.stats.get(stat, 0) + value

    def index(self, short):
        return next(i for i, r in enumerate(self.rows) if r["Id"].split("_", 1)[1] == short)

    def colour_of(self, branch):
        return [(232, 84, 96), (246, 196, 72), self.colour, (104, 188, 255)][branch]


def upgrade(path, size, tree, chosen, zoom=0, centre=(0, 0)):
    s = Screen(size)
    chosen = tree.index(chosen)
    rows, owned, cost = tree.rows, tree.owned, tree.cost
    panel = (s.w - 216 - 8, 40, 216, s.h - 46)
    area = (8, 40, panel[0] - 16, panel[3])
    unit = max(16, min(28, (min(area[2], area[3]) - 52) // (2 * tree.extent))) if zoom == 0 else (40, 56)[zoom - 1]
    scale = 1 if zoom < 2 else 2
    pan = (0, 0) if zoom == 0 else centre
    origin = (area[0] + area[2] // 2 - round(pan[0] * unit), area[1] + area[3] // 2 - round(pan[1] * unit))
    point = lambda i: (origin[0] + tree.places[i][0] * unit, origin[1] + tree.places[i][1] * unit)
    goals = sorted((i for i, r in enumerate(rows) if not owned[i] and r["Kind"] in ("Notable", "Keystone")), key=lambda i: cost[i])[:3]
    colour = lambda i: tree.colour if rows[i]["Kind"] == "Start" else tree.colour_of(tree.branch[i])

    s.rect(0, 0, s.w, s.h, (12, 11, 18), 0.96)

    way, i = set(), chosen
    while i is not None and not owned[i]:
        way.add(i)
        i = tree.before[i]

    def line(a, b, width, rgb):
        dx, dy = b[0] - a[0], b[1] - a[1]
        if not dx or not dy:
            s.rect(min(a[0], b[0]) - width // 2, min(a[1], b[1]) - width // 2, abs(dx) + width, abs(dy) + width, rgb)
            return
        for k in range(0, max(abs(dx), abs(dy)) + 1, max(1, width - 1)):
            s.rect(a[0] + (dx > 0) * k - (dx < 0) * k - width // 2, a[1] + (dy > 0) * k - (dy < 0) * k - width // 2, width, width, rgb)

    for i in range(len(rows)):
        for other in tree.links[i]:
            if other < i:
                continue
            both, one = owned[i] and owned[other], owned[i] != owned[other]
            on_way = (i in way and tree.before[i] == other) or (other in way and tree.before[other] == i)
            a, b = point(i), point(other)
            half = (a[0] + int((b[0] - a[0]) / 2), a[1] + int((b[1] - a[1]) / 2))
            width = (3 if both or on_way else 2) * scale
            pick = lambda end: CREAM if on_way else colour(end) if both else shade(colour(end), 0.3) if one else (56, 54, 72)
            line(a, half, width, pick(i))
            line(half, b, width, pick(other))

    s.s.raise_()
    for i, row in enumerate(rows):
        x, y = point(i)
        kind, has, near = row["Kind"], owned[i], not owned[i] and cost[i] == 1
        big = kind in ("Notable", "Keystone")
        branch = colour(i)
        if has:
            s.node_part(kind, "glow", x, y, scale, branch, 0.45)
        elif near and tree.points > 0:
            s.node_part(kind, "glow", x, y, scale, CREAM, 0.85)
        s.node_part(kind, "plate", x, y, scale)
        if has:
            s.node_part(kind, "fill", x, y, scale, shade(branch, 0.55))
        s.node_part(kind, "rim", x, y, scale, branch if has or near else shade(branch, 0.3) if big else (92, 88, 108))
        icon = next((STATS.index(k) for k, v in row["Stats"].items() if v > 0), len(STATS))
        s.icon(icon, x, y, scale, CREAM if has or near else (132, 126, 146))
        if i == chosen:
            s.node_part(kind, "cursor", x, y, scale, GOLD)

    s.s.raise_()
    for branch in range(4):
        spent = sum(owned[i] and tree.branch[i] == branch and rows[i]["Kind"] != "Start" for i in range(len(rows)))
        tip = (origin[0] + OUTWARD[branch][0] * tree.extent * unit, origin[1] + OUTWARD[branch][1] * tree.extent * unit)
        half = 28 * scale // 2
        beside = OUTWARD[branch][0] == 0
        x, y = (tip[0] + half + 8, tip[1] - 9) if beside else (tip[0], tip[1] + half + 16)
        align = "left" if beside else "centre"
        s.text(tree.names[branch], x, y, "heading", tree.colour_of(branch), align)
        s.text(f"{spent} {'point' if spent == 1 else 'points'}", x, y + 12, "small", DIM, align)
    for i, row in enumerate(rows):
        if row["Kind"] not in ("Notable", "Keystone") or zoom == 0:
            continue
        x, y = point(i)
        half = make_tree.SIZES[row["Kind"]] * scale // 2
        above = (row["Kind"] == "Notable" and tree.places[i][0] == 0) if tree.branch[i] == 2 else row["Kind"] == "Keystone"
        y += -half - 11 if above else half + 3
        width = s.measure(row["DisplayName"], "small")
        s.rect(x - width // 2 - 3, y - 2, width + 6, 11, (10, 9, 15), 0.9)
        s.text(row["DisplayName"], x - width // 2, y, "small", tree.colour_of(tree.branch[i]) if owned[i] else CREAM)

    for k, i in enumerate(goals):
        x, y = point(i)
        half = make_tree.SIZES[rows[i]["Kind"]] * scale // 2
        s.badge(x + half - 5, y - half - 5, k + 1)

    s.s.raise_()
    # Header.
    s.rect(0, 0, s.w, 38, (20, 19, 28))
    s.rect(0, 37, s.w, 1, (52, 52, 68))
    s.text("Upgrades", 14, 11, "title")
    name_x = 14 + s.measure("Upgrades", "title") + 12
    s.text(tree.cls["DisplayName"], name_x, 15, "heading", tree.colour)
    hints = [("LMB", "Buy"), ("Drag", "Move"), ("Wheel", "Zoom"), ("Arrows", "Choose"), ("R", "Reset"), ("U", "Close")]
    total = sum((11 if k == "LMB" else 15 if len(k) == 1 else s.measure(k, "small")) + 5 + s.measure(w, "small") + 16 for k, w in hints)
    if s.w - total < name_x + s.measure(tree.cls["DisplayName"], "heading") + 8:
        print(f"{path.name}: the hints run into the class name")
    s.s.hints(hints, s.w - total, 12)

    # Panel.
    px_, py, pw, ph = panel
    x, room = px_ + 12, pw - 24
    s.s.nine("window", px_, py, pw, ph, 16)
    s.text(str(tree.points), x, py + 12, "title", GOLD if tree.points else DIM)
    s.text(f"{'point' if tree.points == 1 else 'points'} to spend", x + s.measure(str(tree.points), "title") + 8, py + 16, "heading",
           CREAM if tree.points else DIM)
    s.text("One for each level and each new boss.", x, py + 34, "small", DIM, room=room)
    s.rect(x, py + 46, pw - 24, 1, (52, 52, 68))

    row = rows[chosen]
    y = py + 56
    s.text(row["DisplayName"], x, y, "heading", colour(chosen), room=room)
    kind = {"Start": "Where the tree begins", "Small": "Small upgrade, {0}", "Notable": "Big upgrade, {0}", "Keystone": "Keystone, {0}"}[row["Kind"]]
    s.text(kind.format(tree.names[tree.branch[chosen]]), x, y + 15, "small", DIM, room=room)
    y += 30
    icons = []
    for stat, value in row["Stats"].items():
        tone = GOOD if value > 0 else BAD
        icons.append((STATS.index(stat), x + 6, y + 6))
        s.text(f"{number(stat, value, True)} {NAMES[STATS.index(stat)]}", x + 18, y + 2, "body", tone, room=room - 18)
        now = tree.stats.get(stat, 0)
        before = f"now {number(stat, now)}"
        s.text(before, x + 18, y + 16, "small", DIM)
        if not owned[chosen]:
            arrow = x + 18 + s.measure(before, "small") + 4
            s.s.sprite("becomes", arrow, y + 13, DIM)
            s.text(number(stat, now + value), arrow + 18, y + 16, "small", tone)
        y += 28
    status = ("Yours." if owned[chosen] else f"{cost[chosen]} points to get here." if cost[chosen] > 1
              else "Click or press Enter to buy." if tree.points else "No points left.")
    s.text(status, x, y + 4, "heading", GOOD if owned[chosen] else GOLD if cost[chosen] == 1 and tree.points else DIM, room=room)

    reset = (px_ + 10, py + ph - 32, 94, 22)
    goal_bottom = reset[1] - 8
    if goals:
        s.text("Next big upgrades", x, goal_bottom - 3 * 15 - 12, "small", DIM)
        if y + 16 > goal_bottom - 3 * 15 - 14:
            print(f"{path.name}: the stats run into the goals")
    for k, i in enumerate(goals):
        top = goal_bottom - (3 - k) * 15
        s.badge(x, top + 2, k + 1)
        s.text(rows[i]["DisplayName"], x + 15, top + 4, "body", tree.colour_of(tree.branch[i]))
        s.text(f"{cost[i]} {'point' if cost[i] == 1 else 'points'}", px_ + pw - 12, top + 4, "small", DIM, "right")
    s.s.button(*reset, "Reset", "ready" if sum(owned) > 1 else "disabled")
    s.s.button(px_ + pw - 104, reset[1], 94, 22, "Close")

    s.s.raise_()
    for icon, ix, iy in icons:
        s.icon(icon, ix, iy, 1, CREAM)
    s.save(path)


# --- The class screen ------------------------------------------------------------------------------------------------

def classes(path, size, levels, playable, marked):
    s = Screen(size)
    rows = json.loads((DATA / "Classes.json").read_text(encoding="utf-8"))
    width = min(200, (s.w - 16 - 3 * 8) // 4)
    height = min(192, (s.h - 50 - 34 - 8) // 2)
    left = (s.w - 4 * width - 3 * 8) // 2
    top = 50 + max(0, (s.h - 50 - 34 - 2 * height - 8) // 2)
    card = lambda i: (left + i % 4 * (width + 8), top + i // 4 * (height + 8))

    s.rect(0, 0, s.w, s.h, (12, 11, 18), 0.96)
    s.text("Choose your class", s.w // 2, 14, "title", CREAM, "centre")
    s.text("Your class decides your weapons. Each class has a save of its own.", s.w // 2, 36, "small", DIM, "centre")
    for i, row in enumerate(rows):
        x, y = card(i)
        centre = x + width // 2
        can = row["Id"] in playable
        colour = srgb([row["Color"][k] for k in "RGB"]) if can else OFF
        if i == marked:
            s.rect(x - 2, y - 2, width + 4, height + 4, colour)
        s.s.nine("tooltip", x, y, width, height, 8)
        s.rect(x + 3, y + 3, width - 6, 72, colour, (0.22 if i == marked else 0.12) if can else 0.05)
        s.rect(x + 1, y + 1, width - 2, 2, colour)
        s.text(row["DisplayName"], centre, y + 80, "title", CREAM if can else OFF, "centre", width - 8)
        s.text(WEAPONS[row["Family"]], centre, y + 101, "small", colour, "centre", width - 8)
        lines = s.s.wrap(row["Description"], "body", width - 16)
        if 116 + 13 * min(3, len(lines)) > height - 26 or len(lines) > 3:
            print(f"{path.name}: the sentence of the {row['Id']} does not fit")
        for k, line in enumerate(lines[:3]):
            s.text(line, centre, y + 116 + k * 13, "body", DIM if can else OFF, "centre")
        label = "Sealed" if not can else f"Continue, level {levels[row['Id']]}" if row["Id"] in levels else "Begin"
        s.s.button(x + 8, y + height - 26, width - 16, 20, label, "disabled" if not can else "hovered" if i == marked else "ready")
    s.s.button(left, s.h - 28, 94, 22, "Back")

    s.s.raise_()
    for i, row in enumerate(rows):
        x, y = card(i)
        s.emblem(i, x + width // 2, y + 40, (255, 255, 255) if row["Id"] in playable else shade((255, 255, 255), 0.09))
    s.save(path)


def main(sizes=None):
    # A warrior of level 13 who has spent nine of twelve points.
    owned = ["LifeA1", "LifeA2", "LifeL1", "LifeN1", "DamageA1", "DamageA2", "DamageR1", "ClassA1", "ClassA2"]
    tree = Tree("Warrior", owned, 3, 13)
    # The classes that CLASSES.md plans first, so that both states of a card show.
    playable = {"Mage", "Warrior", "Guardian", "Assassin"}
    preview = ROOT / "preview"
    shots = [(preview, "", (1920, 1080))]
    if sizes:
        shots += [(Path(sizes), "_900", (1600, 900)), (Path(sizes), "_720", (1280, 720))]
    for folder, suffix, size in shots:
        upgrade(folder / f"tree{suffix}.png", size, tree, "ClassN1")
        upgrade(folder / f"tree_zoom{suffix}.png", size, tree, "DamageK", 1, (4, 0))
        classes(folder / f"classes{suffix}.png", size, {"Mage": 12}, playable, 1)
