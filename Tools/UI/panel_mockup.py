"""The bag and the merging table without the engine, from the packed atlases.

    python Tools/UI/panel_mockup.py

Skin repeats Source/RPG/Crafting/RPGPanelSkin.cpp. bag() and merging() repeat the layout of the two panels, in art pixels.
Writes to Tools/UI/preview: bag.png and merging.png at 1920x1080, panel_states.png with everything else.
Prints every text that is wider than its place.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import font
import font_small
import mockup
import pixel as px

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CREAM, MUTED, GREEN, RED, GOLD, OFF = (255, 241, 208), (166, 160, 164), (138, 220, 108), (255, 112, 92), (255, 205, 92), (104, 100, 112)
TONES = {"normal": CREAM, "dim": MUTED, "good": GREEN, "bad": RED, "accent": GOLD, "off": OFF}
RARITY = {"Common": (214, 208, 198), "Uncommon": (128, 220, 122), "Rare": (128, 178, 255), "Epic": (208, 142, 255), "Legendary": (255, 176, 84)}
LINE_COLOUR = (52, 52, 68)
CUTS = {"title": "Title", "heading": "Bold", "value": "Bold", "body": "Text", "small": "Small"}
LINE = {"title": 24, "heading": 14, "value": 14, "body": 13, "small": 11}


class Atlas:
    def __init__(self):
        pixels = np.asarray(Image.open(REPO / "Content/UI/panel_atlas.png").convert("RGBA"))
        data = json.loads((REPO / "Content/UI/panel_atlas.json").read_text())
        self.sprites = {n: pixels[y:y + h, x:x + w] for n, x, y, w, h in data["Sprites"]}
        self.fonts = {cut: {chr(c): (pixels[y:y + h, x:x + w] if w else None, a) for c, x, y, w, h, a in t["Glyphs"]} for cut, t in data["Fonts"].items()}


class Skin:
    """FRPGPanelCanvas and RPGPanelSkin in one. Everything is in art pixels."""

    def __init__(self, atlas, hud):
        self.a, self.hud, self.w, self.h = atlas, hud, hud.w, hud.h
        self.low, hud.c, self.done = (px.blank(hud.w, hud.h) for _ in range(3))
        self.wide = []

    # --- canvas ---
    def raise_(self):
        """The art of the HUD lies above the art of the panels until the next layer."""
        px.paste(self.done, self.low, 0, 0), px.paste(self.done, self.hud.c, 0, 0)
        self.low, self.hud.c = px.blank(self.w, self.h), px.blank(self.w, self.h)

    def sprite(self, name, x, y, tint=(255, 255, 255), alpha=1.0):
        px.paste(self.low, px.tint(self.a.sprites[name], tint, alpha), int(x), int(y))

    def rect(self, x, y, w, h, rgb, alpha=255):
        px.paste(self.low, np.full((h, w, 4), (*rgb, alpha), np.uint8), x, y)

    def nine(self, name, x, y, w, h, b):
        s = self.a.sprites[name]
        sh, sw = s.shape[:2]
        rows = np.concatenate([np.arange(b), np.full(h - 2 * b, sh // 2), np.arange(sh - b, sh)])
        columns = np.concatenate([np.arange(b), np.full(w - 2 * b, sw // 2), np.arange(sw - b, sw)])
        px.paste(self.low, s[rows][:, columns], x, y)

    # --- skin ---
    def window(self, x, y, w, h, title):
        self.rect(x - 2, y + 2, w + 4, h + 2, (0, 0, 0), 90)
        self.nine("window", x, y, w, h, 16)
        self.hud.text(title, x + 20, y + 12, "Title")
        self.rect(x + 20, y + 34, w - 40, 1, LINE_COLOUR)

    def rule(self, x, y, w, h=1):
        self.rect(x, y, w, h, LINE_COLOUR)

    def tooltip(self, x, y, w, h, colour):
        self.raise_()
        self.rect(x - 2, y + 2, w + 4, h + 2, (0, 0, 0), 110)
        self.nine("tooltip", x, y, w, h, 8)
        self.rect(x + 1, y + 1, w - 2, 2, colour)

    def slot(self, x, y, n=36, kind="Empty", hovered=False, marked=False, target=False):
        self.sprite({36: "cell_", 50: "slot_", 90: "large_"}[n] + kind, x, y)
        if marked:
            self.sprite(f"selected_{n}", x - 2, y - 2)
        if hovered:
            self.sprite(f"hover_{n}", x - 2, y - 2)
        if target:
            self.sprite(f"target_{n}", x - (1 if n == 36 else 4), y - (1 if n == 36 else 4), CREAM)
        if kind == "Locked":
            self.sprite("padlock", x + (n - 13) // 2, y + (n - 15) // 2 - (4 if n == 50 else 0))

    def ghost(self, x, y, n, name):
        s = 40 if name == "Wand" else 32
        self.sprite("ghost_" + name, x + (n - s) // 2, y + (n - s) // 2)

    def wand(self, x, y, n, wand, alpha=1.0, emblem=True):
        """In a slot of n pixels, like the toolbar: the attack is a round emblem in the upper left corner."""
        size = {36: 32, 50: 40, 90: 80}[n]
        keep, self.hud.c = self.hud.c, px.blank(self.w, self.h)
        # RPGItemArt::DrawWand: the painted wand without the halo of the toolbar.
        parts = [("wand", "core", wand["first"])] if not wand["second"] else [("wandB", "coreB", wand["second"]), ("wandA", "coreA", wand["first"])]
        left, top = x + (n - size) // 2, y + (n - size) // 2
        for body, core, (design, element) in parts:
            if f"{body}_{design}_{size}" not in self.hud.a.places:  # not painted yet
                design = "StaffTwig"
            self.hud.part(f"{body}_{design}_{size}", left, top), self.hud.part(f"{core}_{design}_{element}_{size}", left, top)
        if wand["second"]:
            self.hud.part(f"wire_{size}", left, top)
        if emblem:
            spell = wand["spell"]
            self.hud.sprite(f"spell_{spell}_16" if isinstance(spell, str) else "generic_{}_{}_16".format(*spell), x - 1 if n == 36 else x + 1, y - 1 if n == 36 else y + 1)
        self.hud.c = px.paste(keep, px.tint(self.hud.c, (255, 255, 255), alpha), 0, 0)

    def item(self, x, y, name):
        self.sprite("loot_" + name, x + 2, y + 2)

    def key(self, key, cx, y):
        self.hud.key({"LMB": "mouse_left", "RMB": "mouse_right"}.get(key, key), cx, y)

    def count(self, x, y, count):
        self.hud.text(str(count), x + 33, y + 25, "Bold", CREAM, "right")

    def button(self, x, y, w, h, label, state="ready"):
        self.nine({"ready": "button", "hovered": "button_hover", "pressed": "button_press", "disabled": "button_off"}[state], x, y, w, h, 8)
        self.hud.text(label, x + w // 2, y + (h - 8) // 2 + (state == "pressed"), "Bold", OFF if state == "disabled" else CREAM, "centre")

    def tab(self, x, y, w, h, label, state):
        self.nine("tab_" + state, x, y, w, h, 8)
        self.hud.text(label, x + w // 2, y + (h - 8) // 2, "Bold", {"on": CREAM, "hover": CREAM, "off": MUTED}[state], "centre")

    def scroll_bar(self, x, y, h, fraction, position):
        self.nine("scroll_track", x, y, 6, h, 2)
        n = max(16, round(h * fraction))
        self.nine("scroll_thumb", x, y + round((h - n) * position), 6, n, 2)

    def measure(self, text, style):
        return font_small.measure(self.a.fonts, "Small", text) if style == "small" else font.measure(self.hud.a.fonts, CUTS[style], text)

    def wrap(self, text, style, width):
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and self.measure(trial, style) > width:
                lines, line = lines + [line], word
            else:
                line = trial
        return lines + [line]

    def text(self, text, x, y, style="body", colour="normal", align="left", room=None):
        """Y is the top of the capitals."""
        if not text:
            return
        if room and self.measure(text, style) > room:
            self.wide.append((text, self.measure(text, style), room))
        colour = TONES.get(colour, colour)
        if style == "small":
            font_small.write(self.low, self.a.fonts, "Small", text, x, y, colour, align)
        else:
            self.hud.text(text, x, y, CUTS[style], colour, align)

    def flow(self, parts, x, y, oy):
        """The end of SRPGCraftingPanel::DrawNumbers: over the whole width, and further down beside the button."""
        lines, room = [], max(1, (oy + 338 - y) // 13)
        for text, tone in parts:
            while text:
                first, *rest = self.wrap(text, "body", 364 if y + (len(lines) + 1) * 13 <= oy + 302 else 236)
                lines.append((first, tone))
                text = " ".join(rest)
        if len(lines) > room:
            lines = lines[:room - 2] + [(lines[room - 2][0] + "...", lines[room - 2][1]), ("Point at the wand to read the rest.", "dim")]
        for i, (text, tone) in enumerate(lines):
            self.text(text, x, y + i * 13, "body", tone)

    def hints(self, parts, x, y):
        """Key and what it does, one after the other from the left."""
        for key, what in parts:
            w = 11 if key in ("LMB", "RMB") else max(15, font.measure(self.hud.a.fonts, "Bold", key) + 9)
            if len(key) > 1 and key not in ("LMB", "RMB"):
                self.text(key, x, y + 3, "small")
                w = self.measure(key, "small")
            else:
                self.key(key, x + w // 2, y)
            self.text(what, x + w + 5, y + 3, "small", "dim")
            x += w + 5 + self.measure(what, "small") + 16
        return x


# --- things to show -------------------------------------------------------------------------------------------------

def thing(name, attack, rarity, first, spell, second=None):
    return dict(name=name, attack=attack, rarity=rarity, first=first, spell=spell, second=second)


NAIL = thing("Coffin Nail", "Rain of Nails", "Common", ("WandNail", "Physical"), ("Physical", "Projectile"))
DRUM = thing("Everfrozen Drumstick", "Frost Nova", "Uncommon", ("StaffIcicle", "Frost"), "FrostNova")
RESULT = thing("Unburied Drumstick", "Iron Maiden in Winter", "Rare", ("WandNail", "Physical"), "FrostNova", ("StaffIcicle", "Frost"))
WANDS = [
    thing("Altar Candle", "Fireball", "Common", ("WandCandle", "Fire"), "Fireball"),
    thing("The Red Vow", "Crimson Oath", "Epic", ("WandRedVow", "Physical"), ("Physical", "Projectile")),
    thing("Someone's Spine", "Chain Lightning", "Uncommon", ("StaffSpine", "Lightning"), "ChainLightning"),
    thing("Rotroot, the Weeping Bough", "Grasping Roots", "Legendary", ("StaffRotroot", "Nature"), ("Nature", "GroundArea")),
    NAIL, DRUM,
    thing("Gravedigger's Spade", "Void Rift", "Uncommon", ("WandSpade", "Void"), "VoidRift"),
    thing("Thurible of Warm Ash", "Meteor Storm", "Rare", ("WandThurible", "Fire"), "MeteorStorm"),
    thing("Lantern of Borrowed Souls", "Arcane Shield", "Common", ("StaffLantern", "Arcane"), "ArcaneShield"),
    thing("Hook of the Smiling Abattoir", "Helping Hand", "Uncommon", ("StaffMeatHook", "Physical"), ("Physical", "Projectile")),
    thing("The Tyrant's Good Leg", "Tyrant's Stride", "Legendary", ("StaffTyrantFemur", "Fire"), ("Fire", "Projectile")),
    thing("Repurposed Broom", "Blink", "Common", ("StaffBroom", "Arcane"), "Blink"),
    thing("Jar of Late Visitors", "Corpse Flies", "Common", ("WandFlies", "Nature"), ("Nature", "Projectile")),
    thing("Choirboy's Tuning Fork", "Shrill Note", "Common", ("WandFork", "Arcane"), ("Arcane", "Beam")),
    thing("The Sexton's Straw", "Open Vein", "Uncommon", ("WandStraw", "Physical"), ("Physical", "Beam")),
    thing("Guttering Twig", "Hive of Cinders", "Rare", ("StaffTwig", "Arcane"), "ArcaneBolt", ("WandCandle", "Fire")),
]
KEYS = ("LMB", "RMB", "Q", "E", "R", "F")
TEXTS = {"merge": (("No room for Long Needle.", "bad"), ("Splintering, Thirsty, Held Breath, Marrow Sipper", "accent"),
                   ("Sprays a fan of coffin nails, which bursts into a ring of ice where it hits.", "normal"), ("Enemies that are already slowed crack open and take 60% more.", "accent"), ("Bleeds, slows", "good")),
         "drag": (("Splintering, Long Needle", "accent"), ("Sprays a fan of coffin nails that go through the first body.", "normal"), ("Bleeds", "good"))}


def origin(s, width, height):
    """In the middle of what the player block at the bottom leaves free."""
    return (s.w - width) // 2, max(2, (s.h - 117 - height) // 2)


def tip(s, mx, my, width, rarity, lines):
    """Lines are text, style, colour, and a second text on the right with its colour and an arrow. None is a gap."""
    height = sum(5 if line is None else LINE[line[1]] for line in lines) + 18
    x = mx - width - 8 if mx + 12 + width > s.w - 4 else mx + 12
    y = min(max(my + 6, 4), max(4, s.h - height - 4))
    s.tooltip(x, y, width, height, RARITY[rarity])
    y += 11
    for line in lines:
        if line is None:
            y += 5
            continue
        text, style, colour, *right = line
        s.text(text, x + 10, y, style, colour, room=width - 20 - (40 if right else 0))
        if right:
            s.text(right[0], x + width - 21, y, "value", right[1], "right")
            s.sprite("down" if right[0][0] == "-" else "up", x + width - 18, y + 1, TONES[right[1]])
        y += LINE[style]


def cursor(s, mx, my):
    s.raise_()
    px.paste(s.hud.c, np.asarray(Image.open(REPO / "Content/UI/cursor_x1.png").convert("RGBA")), mx - 12, my - 12)


def bag(s):
    """SRPGInventoryPanel::OnPaint."""
    ox, oy = origin(s, 548, 354)
    s.window(ox, oy, 548, 354, "Bag of Regrettable Things")
    x = ox + 20
    s.text("Worn", x, oy + 45, "heading", "dim")
    for i, (label, row) in enumerate((("Hat", ("HatEyes", "Hat of Too Many Eyes", "Epic")), ("Robe", ("RobeHide", "Beast-Hide Mantle", "Rare")), ("Ring", None))):
        y = oy + 61 + i * 42
        s.slot(x, y, 36, row[2] if row else "Empty")
        s.item(x, y, row[0]) if row else s.ghost(x, y, 36, label)
        lines = s.wrap(row[1] if row else "No " + label.lower(), "body", 122)[:2]
        for k, line in enumerate(lines):
            s.text(line, x + 45, y + (14 if len(lines) == 1 else 8) + k * 13, "body", RARITY[row[2]] if row else "off", room=122)
    s.text("On your keys", x, oy + 195, "heading", "dim")
    for i, wand in enumerate((WANDS[0], WANDS[1], WANDS[2], WANDS[3], None, "Locked")):
        cx, cy = x + i % 3 * 58, oy + 211 + i // 3 * 62
        s.slot(cx, cy, 50, wand if wand == "Locked" else wand["rarity"] if wand else "Empty")
        if isinstance(wand, dict):
            s.wand(cx, cy, 50, wand)
        elif wand:
            s.text("Level 5", cx + 25, cy + 33, "small", "dim", "centre")
        else:
            s.ghost(cx, cy, 50, "Wand")
        s.key(KEYS[i], cx + 25, cy + 42)
    gx, gy = ox + 212, oy + 61
    things = [DRUM, RESULT, WANDS[12], WANDS[7], ("HatPrismHalo", "Legendary", 1), ("RobeQuilt", "Uncommon", 1), ("HatBucket", "Uncommon", 1), ("RingFinger", "Rare", 1),
              ("HealthPotionSmall", "Common", 20), ("HealthPotionMedium", "Uncommon", 12), ("HealthPotionLarge", "Rare", 2), ("ManaPotionSmall", "Common", 17), ("ManaPotionMedium", "Uncommon", 6),
              ("ManaPotionLarge", "Rare", 1), ("RingHourglass", "Epic", 1), ("HatMushroom", "Uncommon", 1),
              ("MatKnuckleBones", "Common", 60), ("MatPickledTongue", "Uncommon", 3), ("MatScreamingTooth", "Rare", 1), ("MatBottledLastWords", "Epic", 1), ("MatSlimeGland", "Common", 99), ("MatStringySinew", "Common", 4),
              ("MatWarmLiver", "Uncommon", 5), ("MatStaringEye", "Uncommon", 7), ("MatBeatingHeart", "Rare", 2), ("HatMotherMaw", "Legendary", 1), ("RobeLastWinter", "Legendary", 1),
              ("RingCopper", "Common", 1), ("RobeBandage", "Uncommon", 1), ("RingRevenantKnuckle", "Legendary", 1), ("RobeApprentice", "Common", 1), ("RingWorm", "Uncommon", 1), ("HatSkull", "Rare", 1),
              ("RobeExecutioner", "Epic", 1)]
    s.text("Carried", gx, oy + 45, "heading", "dim"), s.text(f"{len(things)} of 40", gx + 316, oy + 45, "body", "dim", "right")
    hover = 7
    for i in range(40):
        cx, cy, it = gx + i % 8 * 40, gy + i // 8 * 40, things[i] if i < len(things) else None
        s.slot(cx, cy, 36, "Empty" if not it else it["rarity"] if isinstance(it, dict) else it[1], i == hover)
        if isinstance(it, dict):
            s.wand(cx, cy, 36, it)
        elif it:
            s.item(cx, cy, it[0])
            if it[2] > 1:
                s.count(cx, cy, it[2])
    stats = (("Health", "180"), ("Mana", "145"), ("Regen", "6.5"), ("Power", "42%"), ("Armor", "28"), ("Crit", "18%"), ("Crit dmg", "150%"), ("Haste", "12%"), ("Speed", "620"), ("Luck", "7%"))
    for i, (label, value) in enumerate(stats):
        cx, cy = gx + i % 5 * 66, oy + 273 + i // 5 * 30
        s.text(value, cx, cy, "value", room=62), s.text(label, cx, cy + 12, "small", "dim", room=62)
    s.hints((("LMB", "Wear, drink or equip"), ("Drag", "Onto a key"), ("RMB", "Sell"), ("Shift + RMB", "Sell all"), ("K", "Merge"), ("I", "Close")), ox + 20, oy + 334)
    mx, my = gx + hover * 40 + 26, gy + 24
    tip(s, mx, my, 212, "Rare", [("Ring, Finger Included", "heading", RARITY["Rare"]), ("Rare ring", "small", "dim"), None, ("Buy one, get one attached.", "body", "dim"), None,
        ("+12% Critical chance", "body", "normal", "+12%", "good"), ("+25 Mana", "body", "normal", "+10", "good"), ("+1.5 Mana per second", "body", "normal", "-0.5", "bad"), None,
        ("Compared with Molar Ring", "small", "dim"), ("Sells for 85 gold", "small", "accent")])
    cursor(s, mx, my)


def merging_drag(s):
    merging(s, True)


def merging(s, drag=False):
    """SRPGCraftingPanel::OnPaint. With drag, the second wand is still in the hand of the player."""
    ox, oy = origin(s, 680, 360)
    s.window(ox, oy, 680, 360, "The Joining Table")
    x = ox + 20
    s.text("On your keys", x, oy + 44, "heading", "dim")
    for i, wand in enumerate((WANDS[0], WANDS[1], WANDS[2], WANDS[3], None, "Locked")):
        cx = x + i * 40
        s.slot(cx, oy + 57, 36, wand if wand == "Locked" else wand["rarity"] if wand else "Empty", target=drag and wand != "Locked")
        if isinstance(wand, dict):
            s.wand(cx, oy + 57, 36, wand)
        s.key(KEYS[i], cx + 18, oy + 86)
    s.text("All wands", x, oy + 109, "heading", "dim"), s.text(str(len(WANDS)), x + 236, oy + 109, "body", "dim", "right")
    for i in range(24):
        cx, cy, wand = x + i % 6 * 40, oy + 123 + i // 6 * 40, WANDS[i] if i < len(WANDS) else None
        used = wand is NAIL or (wand is DRUM and not drag)
        s.slot(cx, cy, 36, wand["rarity"] if wand else "Empty", marked=used)
        if wand:
            s.wand(cx, cy, 36, wand, 0.6 if used else 0.3 if drag and wand is DRUM else 1.0)
        if used:
            s.sprite("check", cx + 26, cy - 3)
    s.text("Whispers from your wands", x, oy + 288, "heading", "dim")
    for i, (name, parts) in enumerate((("Hive of Cinders", ("Arcane", "Fire")), ("Cinder Winter", ("Fire", "Frost")), ("Gale of Thorns", ("Nature", "Lightning")))):
        s.text(name, x, oy + 301 + i * 12, "body")
        for k, element in enumerate(parts):
            s.sprite("pip_" + element, x + 236 - (len(parts) - k) * 14 + 2, oy + 299 + i * 12)
    s.rule(ox + 276, oy + 44, 1, 290)

    # Two wands and what they become, each above its own column of numbers.
    left, a, b, r = ox + 296, ox + 442, ox + 524, ox + 612
    s.text("Two become one", left, oy + 44, "heading")
    note = "Put in two wands. Their attacks become one." if drag else "You can take it apart again for free."
    for k, line in enumerate(s.wrap(note, "body", 104)):
        s.text(line, left, oy + 60 + k * 13, "body", "dim", room=104)
    for cx, wand in ((a, NAIL), (b, None if drag else DRUM)):
        s.slot(cx - 25, oy + 85, 50, wand["rarity"] if wand else "Empty", drag and not wand, target=drag)
        s.wand(cx - 25, oy + 85, 50, wand) if wand else s.ghost(cx - 25, oy + 85, 50, "Wand")
        for k, line in enumerate(s.wrap(wand["attack"] if wand else "Empty", "body", 78)[:2]):
            s.text(line, cx, oy + 141 + k * 13, "body", "normal" if wand else "off", "centre", room=78)
    s.slot(r - 45, oy + 45, 90, "Empty" if drag else RESULT["rarity"])
    s.sprite("plus", (a + b) // 2 - 6, oy + 104, OFF if drag else MUTED), s.sprite("becomes", ox + 550, oy + 104, OFF if drag else MUTED)
    if not drag:
        s.wand(r - 45, oy + 45, 90, RESULT, 1.0, False)
        for k, line in enumerate(s.wrap(RESULT["attack"], "heading", 104)[:2]):
            s.text(line, r, oy + 141 + k * 13, "heading", RARITY["Rare"], "centre", room=104)
    rows = (("Damage each", "11", "24", "39", "good"), ("Mana", "9", "22", "26", "bad"), ("Cooldown", "1.0 s", "7.0 s", "5.0 s", "normal"), ("Cast delay", "0.09 s", "0.16 s", "0.10 s", "normal"), ("Critical chance", "+4%", "+0%", "+4%", "normal"))
    y = oy + 170
    s.rule(left - 6, y, 374)
    y += 4
    for i, (label, va, vb, vr, tone) in enumerate(rows):
        if i % 2 == 0:
            s.rect(left - 6, y, 374, 15, (30, 29, 41))
        s.text(label, left, y + 4, "body", "dim"), s.text(va, a, y + 4, "body", "normal", "centre")
        if drag:
            y += 15
            continue
        s.text(vb, b, y + 4, "body", "normal", "centre")
        s.text(vr, r, y + 4, "value", tone, "centre")
        if tone != "normal":
            s.sprite("up" if float(vr.strip("+%s ")) > float(vb.strip("+%s ")) else "down", r + s.measure(vr, "value") // 2 + 4, y + 5, TONES[tone])
        y += 15
    s.flow(((TEXTS["drag"] if drag else TEXTS["merge"])), left, y + 9, oy)
    s.button(ox + 548, oy + 306, 112, 28, "Merge", "disabled" if drag else "hovered")
    s.hints((("LMB", "Put on the table"), ("Drag", "Onto the table or a key"), ("RMB", "On or off your keys"), ("K", "Close")), ox + 20, oy + 340)
    if drag:
        s.raise_()
        s.wand(b - 12, oy + 95, 36, DRUM)
    cursor(s, *((b + 6, oy + 113) if drag else (ox + 640, oy + 328)))


def states(s):
    """Everything that the two windows above do not show."""
    s.window(40, 40, 700, 330, "Every state")
    for i, (label, state) in enumerate((("Bag", "on"), ("Hover", "hover"), ("Spells", "off"))):
        s.tab(60 + i * 84, 90, 80, 22, label, state)
    for i, (label, state) in enumerate((("Normal", "ready"), ("Hover", "hovered"), ("Pressed", "pressed"), ("Disabled", "disabled"))):
        s.button(330 + i * 98, 88, 90, 26, label, state)
    names = list(RARITY) + ["Empty", "Locked"]
    for i, kind in enumerate(names):
        s.slot(60 + i * 44, 136, 36, kind), s.slot(60 + i * 60, 186, 50, kind)
    for i, more in enumerate((dict(hovered=True), dict(kind="Rare", hovered=True), dict(kind="Epic", marked=True), dict(target=True), dict(kind="Uncommon", target=True))):
        s.slot(400 + i * 48, 136, 36, **more), s.slot(490 + i * 0, 186, 50, **dict(more)) if i == 4 else None
    s.slot(560, 186, 50, "Empty", target=True), s.slot(630, 186, 50, "Legendary", hovered=True)
    s.scroll_bar(716, 90, 240, 0.4, 0.3)
    for i, element in enumerate(("Arcane", "Fire", "Frost", "Lightning", "Nature", "Void", "Physical")):
        s.sprite("pip_" + element, 60 + i * 18, 256)
    for i, name in enumerate(("Hat", "Robe", "Ring", "Wand")):
        s.slot(220 + i * 46, 250, 36), s.ghost(220 + i * 46, 250, 36, name)
    s.sprite("up", 430, 262, GREEN), s.sprite("down", 446, 262, RED), s.sprite("check", 466, 260), s.sprite("plus", 490, 258), s.sprite("becomes", 512, 258)
    s.raise_()


def render(atlas, hud_atlas, picture, draw, size):
    hud = mockup.Hud(hud_atlas, *size)
    if hasattr(hud, "player"):  # the bar above the wands
        hud.player()
    hud.slots()
    under = hud.c
    s = Skin(atlas, hud)
    draw(s)
    s.raise_()
    for text, width, room in s.wide:
        print(f"{draw.__name__} {size[1]}: {width} in {room}: {text}")
    hud.c = px.paste(under, s.done, 0, 0)
    return hud.over(picture)


def job(draw):
    atlas, hud_atlas, picture = Atlas(), mockup.Atlas(), mockup.scene()
    name = "panel_states" if draw is states else draw.__name__
    render(atlas, hud_atlas, picture, draw, (1920, 1080)).save(ROOT / "preview" / f"{name}.png", optimize=True)


def main():
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(job, (bag, merging, merging_drag, states)))


if __name__ == "__main__":
    main()
